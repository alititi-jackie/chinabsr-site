"""Discover YouTube uploads and audit existing records without changing editorial fields."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from video_pages import CHANNEL_ID, ID_PATTERN

CATALOG = ROOT / 'data/videos.json'
AUDIT = ROOT / 'data/video-health.json'
YOUTUBE = 'https://www.youtube.com'
UPLOADS = 'UU' + CHANNEL_ID[2:]
NS = {'atom': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015'}
TODAY = date.today().isoformat()


def fetch(url):
    request = Request(url, headers={'User-Agent': 'ChinaBSR catalog maintenance'})
    with urlopen(request, timeout=15) as response:
        return response.read()


def api(resource, key, **params):
    url = 'https://www.googleapis.com/youtube/v3/' + resource
    return json.loads(fetch(url + '?' + urlencode({**params, 'key': key})))


def save(path, data):
    content = json.dumps(data, ensure_ascii=False, indent=2) + '\n'
    if not path.exists() or path.read_text() != content:
        path.write_text(content)


def rss():
    root = ET.fromstring(fetch(f'{YOUTUBE}/feeds/videos.xml?channel_id={CHANNEL_ID}'))
    if root.findtext('yt:channelId', namespaces=NS) not in (CHANNEL_ID, CHANNEL_ID[2:]):
        raise ValueError('Unexpected RSS channel')
    for entry in root.findall('atom:entry', NS):
        if entry.findtext('yt:channelId', namespaces=NS) != CHANNEL_ID:
            continue
        yield (entry.findtext('yt:videoId', namespaces=NS),
               entry.findtext('atom:title', namespaces=NS),
               entry.findtext('atom:published', namespaces=NS))


def api_details(ids, key):
    details = {}
    for i in range(0, len(ids), 50):
        result = api('videos', key, part='snippet,status,contentDetails', id=','.join(ids[i:i + 50]))
        if not isinstance(result.get('items'), list):
            raise ValueError('Incomplete API response')
        details.update((item['id'], item) for item in result['items'])
    return details


def uploads(key):
    token = ''
    ids = []
    while True:
        result = api('playlistItems', key, part='contentDetails', playlistId=UPLOADS,
                     maxResults=50, pageToken=token)
        ids.extend(item['contentDetails']['videoId'] for item in result['items'])
        token = result.get('nextPageToken')
        if not token:
            return api_details(list(dict.fromkeys(ids)), key)


def endpoint_status(url):
    try:
        response = fetch(url)
        return 200 if response else None
    except HTTPError as error:
        return error.code
    except (URLError, TimeoutError, OSError):
        return None


def embed_status(video_id):
    source = f'{YOUTUBE}/watch?v={video_id}'
    try:
        data = json.loads(fetch(f'{YOUTUBE}/oembed?' + urlencode({'url': source, 'format': 'json'})))
    except HTTPError as error:
        return error.code
    except (URLError, TimeoutError, OSError, ValueError):
        return None
    owner = urlsplit(data.get('author_url', ''))
    if (owner.hostname in ('youtube.com', 'www.youtube.com')
            and owner.path.lower().rstrip('/') in ('/@chinabsr', '/channel/' + CHANNEL_ID.lower())):
        return 200
    return None


def discover(records, key):
    known = {v['videoId'] for v in records}
    if key:
        found = [(i, v['snippet']['title'], v['snippet']['publishedAt'], v['status']['embeddable'])
                 for i, v in uploads(key).items()
                 if v['snippet']['channelId'] == CHANNEL_ID and v['status']['privacyStatus'] == 'public']
    else:
        candidates = [(i, title, published) for i, title, published in rss() if i not in known]
        if any(not i or not ID_PATTERN.fullmatch(i) for i, _, _ in candidates):
            raise ValueError('Invalid RSS video ID')
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = pool.map(embed_status, [item[0] for item in candidates])
            found = [(*item, True if status == 200 else None) for item, status in zip(candidates, results)]
    new = []
    for i, title, published, embeddable in found:
        if i in known:
            continue
        if not ID_PATTERN.fullmatch(i) or not title or not published:
            raise ValueError('Incomplete YouTube record')
        datetime.fromisoformat(published)
        known.add(i)
        new.append(dict(id=i, platform='youtube', videoId=i, title=title, originalTitle=title,
                        description='', sourceName='ChinaBSR 中国蓝天视界', channelId=CHANNEL_ID,
                        sourceUrl=f'{YOUTUBE}/watch?v={i}', thumbnail=f'https://i.ytimg.com/vi/{i}/hqdefault.jpg',
                        category='', tags=[], duration=None, publishedAt=published, addedAt=TODAY,
                        aspectRatio=None, isShort=None, featured=False, embeddable=embeddable,
                        relatedArticles=[], status='pending', lastCheckedAt=TODAY))
    print(f'发现 {len(new)} 条待审核视频（{"Data API" if key else "近期 RSS"}）。')
    return records + new


def audit(records, key):
    visible = [v for v in records if v['status'] == 'published']
    details = api_details([v['videoId'] for v in visible], key) if key else {}
    old = json.loads(AUDIT.read_text()) if AUDIT.exists() else {}
    report = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        checks = pool.map(lambda v: (embed_status(v['videoId']), endpoint_status(v['thumbnail']),
                                    endpoint_status(v['sourceUrl'])), visible)
        for v, (embed, thumb, source) in zip(visible, checks):
            i = v['videoId']
            item = details.get(i)
            regions = item.get('contentDetails', {}).get('regionRestriction', {}) if item else {}
            restriction = (regions.get('blocked') or 'allowed' in regions)
            if key and (not item or item['status']['privacyStatus'] != 'public'):
                issue = 'not_public'
            elif item and not item['status']['embeddable']:
                issue = 'embedding_disabled'
            elif restriction:
                issue = 'region_restricted'
            elif embed in (401, 403, 404) or thumb in (404, 410) or source in (404, 410):
                issue = 'manual_review'
            elif (embed, thumb, source) != (200, 200, 200):
                if i in old:
                    report[i] = old[i]
                print(f'{i}: YouTube 请求未确认，保留旧状态。')
                continue
            else:
                continue
            previous = old.get(i, {})
            count = previous.get('checks', 0) if previous.get('issue') == issue else 0
            if previous.get('date') != TODAY or not count:
                count = min(2, count + 1)
            if count == 2 and previous.get('checks') == 2 and previous.get('issue') == issue:
                report[i] = previous
            else:
                report[i] = {'issue': issue, 'checks': count, 'date': TODAY, 'regions': regions}
            if count >= 2 and issue in ('not_public', 'embedding_disabled'):
                v['status'] = 'retired'
                v['embeddable'] = False
                v['lastCheckedAt'] = TODAY
                v['updatedAt'] = TODAY
            print(f'{i}: {issue} ({count}/2)')
    return records, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=('sync', 'check'))
    args = parser.parse_args()
    key = os.environ.get('YOUTUBE_API_KEY', '').strip()
    try:
        records = json.loads(CATALOG.read_text())
        if args.operation == 'sync':
            save(CATALOG, discover(records, key))
        else:
            records, report = audit(records, key)
            save(CATALOG, records)
            if report or AUDIT.exists():
                save(AUDIT, report)
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, ET.ParseError) as error:
        # The full network error can contain the API URL and its key.
        print(f'YouTube {args.operation} 失败 ({type(error).__name__}'
              f'{f", HTTP {error.code}" if isinstance(error, HTTPError) else ""})。已有站点数据保留。', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
