"""Render the YouTube catalog alongside the site's article pages."""
from datetime import datetime
from html import escape
import json
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

DOMAIN = 'https://chinabsr.org'
CHANNEL_ID = 'UCAby0igVOOlFjyZ4R_Yk2rQ'
CHANNEL = 'https://www.youtube.com/@Chinabsr'
ID_PATTERN = re.compile(r'[A-Za-z0-9_-]{11}')
DESCRIPTION = '精选救援纪实、公益活动、应急科普、救援训练与志愿者故事，通过视频了解公益救援与志愿服务。'
COPYRIGHT = ('中国蓝天视界（chinaBSR.org）为独立公益科普信息平台，并非蓝天救援队官方网站或官方账号。'
             '本站视频通过 YouTube 官方播放器展示，相关内容及版权归原权利人所有，仅用于公益介绍、知识传播与信息分享。')
UNAVAILABLE = '该视频暂时无法在本站播放，您可以前往 YouTube 观看原视频。'


def watch_path(video):
    return f'/videos/watch/{video["videoId"]}/'


def channel_link(label='关注 YouTube 频道'):
    return f'<a href="{CHANNEL}" target="_blank" rel="noopener">{label}</a>'


def breadcrumbs(*items):
    return {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'name': title, 'item': DOMAIN + path}
            for i, (title, path) in enumerate([('首页', '/'), *items], 1)
        ],
    }


def crumb_trail(title=None):
    current = '蓝天视频' if title is None else f'<a href="/videos/">蓝天视频</a> / <span>{escape(title)}</span>'
    return f'<nav class="video-crumbs" aria-label="面包屑"><a href="/">首页</a> / {current}</nav>'


def image(video, lazy=True):
    return (f'<img src="{escape(video["thumbnail"])}" width="480" height="270" alt=""'
            + (' loading="lazy"' if lazy else '') + '>')


def duration_label(seconds):
    if seconds is None:
        return ''
    minutes, remainder = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours}:{minutes:02}:{remainder:02}' if hours else f'{minutes}:{remainder:02}'


def card(video, heading='h3'):
    keywords = escape(' '.join([video['title'], video['originalTitle'], video['description'], *video['tags']]))
    duration = duration_label(video.get('duration'))
    time = f'<span class="video-duration">{duration}</span>' if duration else ''
    short = ' · 短视频' if video.get('isShort') else ''
    return (
        f'<a class="card video-card" href="{watch_path(video)}" data-category="{escape(video["category"])}"'
        f' data-search="{keywords}" data-date="{escape(video["publishedAt"])}">'
        f'<span class="video-cover">{image(video)}<span class="video-play" aria-hidden="true">▶</span>{time}</span>'
        f'<div><span>{escape(video["category"])}{short}</span>'
        f'<{heading}>{escape(video["title"])}</{heading}><time datetime="{escape(video["publishedAt"])}">'
        f'{video["publishedAt"][:10]}</time></div></a>'
    )


def cards(videos, heading='h3'):
    return '<div class="cards video-grid">' + ''.join(card(video, heading) for video in videos) + '</div>'


class VideoPages:
    def __init__(self, root, articles, page, write):
        self.root, self.articles, self.page, self.write = root, articles, page, write
        records = json.loads((root / 'data/videos.json').read_text())
        seen = set()
        self.details = []
        for video in records:
            video_id = video['videoId']
            if not ID_PATTERN.fullmatch(video_id) or video_id in seen or video['channelId'] != CHANNEL_ID:
                raise ValueError(f'Invalid or duplicate channel video {video_id}')
            seen.add(video_id)
            if video['status'] in ('published', 'retired'):
                self.details.append(video)
                thumb = urlsplit(video['thumbnail'])
                if (thumb.scheme != 'https' or thumb.hostname != 'i.ytimg.com'
                        or not thumb.path.startswith(f'/vi/{video_id}/')):
                    raise ValueError(f'Invalid thumbnail for {video_id}')
                if not video['title'] or not video['description'] or not video['category']:
                    raise ValueError(f'Editorial review incomplete for {video_id}')
                if any(slug not in articles for slug in video['relatedArticles']):
                    raise ValueError(f'Invalid article link for {video_id}')
                if video['status'] == 'published' and video['embeddable'] is not True:
                    raise ValueError(f'Embedding must be confirmed for {video_id}')
        self.visible = sorted(
            (v for v in self.details if v['status'] == 'published'),
            key=lambda v: datetime.fromisoformat(v['publishedAt']), reverse=True,
        )

    def home(self):
        videos = sorted(self.visible, key=lambda v: v.get('featured', False), reverse=True)[:6]
        listing = cards(videos) if videos else '<p>视频正在整理，欢迎访问 YouTube 频道。</p>'
        return ('<section class="home-videos"><div class="video-section-title"><h2>蓝天视频</h2>'
                '<a href="/videos/">查看全部视频</a></div><p class="lead">通过影像记录救援行动、公益服务与'
                f'志愿者故事，了解救援知识，传播公益精神。</p>{listing}<p class="video-links">'
                f'<a href="/videos/">查看更多视频</a>{channel_link()}</p></section>')

    def article_head(self, slug):
        return ('<link rel="stylesheet" href="/assets/videos.css">'
                if any(slug in v["relatedArticles"] for v in self.visible) else "")

    def article_links(self, slug):
        matches = [video for video in self.visible if slug in video['relatedArticles']][:3]
        return '<section class="related"><h2>相关视频</h2>' + cards(matches) + '</section>' if matches else ''

    def build(self):
        output_dates = {'/videos/': max(['2026-11-26', *(self.date(v) for v in self.details)])}
        css = '<link rel="stylesheet" href="/assets/videos.css">'
        script = '<script src="/assets/videos.js" defer></script>'
        filters = ''.join(
            f'<button type="button" data-video-category="{escape(name)}" aria-pressed="false">{escape(name)}</button>'
            for name in sorted({v['category'] for v in self.visible})
        )
        controls = (
            '<div data-video-controls hidden><div class="video-search">'
            '<label>搜索视频<input type="search" placeholder="标题、简介或标签"></label>'
            '<label>排序<select><option value="new">最新发布</option><option value="old">最早发布</option>'
            '</select></label></div><div class="filters" role="group" aria-label="视频分类">'
            '<button type="button" data-video-category="" aria-pressed="true">全部视频</button>'
            f'{filters}</div></div>'
        )
        listing = (
            f'<div data-video-list>{controls}{cards(self.visible, "h2")}'
            '<p data-video-empty role="status" hidden>没有找到符合条件的视频。</p>'
            '<button class="video-more" type="button" hidden>加载更多</button></div>'
            if self.visible else '<p>视频正在整理，欢迎访问 YouTube 频道。</p>'
        )
        body = (f'{crumb_trail()}<h1>蓝天视频</h1><p class="lead">{DESCRIPTION}</p>{listing}'
                f'<p>{channel_link("中国蓝天视界 YouTube 频道")}</p><p class="meta">{COPYRIGHT}</p>')
        og = f'<meta property="og:image" content="{DOMAIN}/assets/china-bsr-avatar.png">'
        self.write('videos/index.html', self.page('蓝天视频', DESCRIPTION, '/videos/', body,
                                                  breadcrumbs(('蓝天视频', '/videos/')), css + script + og))
        channel_body = (
            '<article class="article"><nav aria-label="面包屑"><a href="/">首页</a> / YouTube 频道</nav>'
            '<h1>中国蓝天视界 YouTube 频道</h1><p class="lead">关注中国蓝天视界 YouTube 频道，'
            '了解更多救援纪实、公益活动与应急科普视频。</p>'
            f'<p class="video-links"><a href="/videos/">浏览蓝天视频</a>{channel_link()}</p>'
            f'<p class="meta">{COPYRIGHT}</p></article>'
        )
        self.write('youtube/index.html', self.page('YouTube 频道', DESCRIPTION, '/youtube/', channel_body,
                                                   breadcrumbs(('YouTube 频道', '/youtube/')), css + og))
        known_paths = set()
        for video in self.details:
            path = watch_path(video)
            known_paths.add(video['videoId'])
            if video['status'] == 'published':
                output_dates[path] = self.date(video)
            self.write(path.strip('/') + '/index.html', self.detail(video, css + script))
        obsolete = {p.parent.name for p in (self.root / 'videos/watch').glob('*/index.html')} - known_paths
        if obsolete:
            raise ValueError(f'Keep published URLs as retired records: {sorted(obsolete)}')
        self.video_sitemap()
        return output_dates

    def video_sitemap(self):
        video_ns = 'http://www.google.com/schemas/sitemap-video/1.1'
        root = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9',
                          attrib={'xmlns:video': video_ns})
        for video in self.visible:
            entry = ET.SubElement(root, 'url')
            ET.SubElement(entry, 'loc').text = DOMAIN + watch_path(video)
            ET.SubElement(entry, 'lastmod').text = self.date(video)
            media = ET.SubElement(entry, 'video:video')
            fields = {'thumbnail_loc': video['thumbnail'], 'title': video['title'],
                      'description': video['description'],
                      'player_loc': f'https://www.youtube-nocookie.com/embed/{video["videoId"]}',
                      'publication_date': video['publishedAt']}
            if video.get('duration'):
                fields['duration'] = str(video['duration'])
            for key, value in fields.items():
                ET.SubElement(media, f'video:{key}').text = value
        self.write('video-sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>' +
                   ET.tostring(root, encoding='unicode'))


    @staticmethod
    def date(video):
        return video.get('updatedAt') or video['addedAt']

    def detail(self, video, head):
        path = watch_path(video)
        title = escape(video['title'])
        desc = escape(video['description'])
        thumb = escape(video['thumbnail'])
        head += f'<meta property="og:image" content="{thumb}">'
        ld = [breadcrumbs(('蓝天视频', '/videos/'), (video['title'], path))]
        original = f'https://www.youtube.com/watch?v={video["videoId"]}'
        embed = f'https://www.youtube-nocookie.com/embed/{video["videoId"]}'
        player = f'<p role="status">{UNAVAILABLE}</p>'
        related = ''
        if video['status'] == 'published':
            width, height = video.get('aspectRatio') or (16, 9)
            player = (
                f'<div class="video-player" style="--video-ratio:{int(width)}/{int(height)};'
                f'--video-width:{min(768, max(280, round(600 * width / height)))}px">'
                f'<a class="video-launch" href="{original}" data-embed="{embed}" data-title="{title}"'
                ' target="_blank" rel="noopener" aria-label="加载 YouTube 播放器">'
                f'{image(video, lazy=False)}<span class="video-play" aria-hidden="true">▶</span></a></div>'
                f'<p class="meta" data-player-status role="status">如遇网络或地区限制，请尝试前往 YouTube。</p>'
            )
            obj = {'@context': 'https://schema.org', '@type': 'VideoObject', 'name': video['title'],
                   'description': video['description'], 'thumbnailUrl': video['thumbnail'],
                   'uploadDate': video['publishedAt'], 'embedUrl': embed}
            if video.get('duration') is not None:
                obj['duration'] = f'PT{video["duration"]}S'
            ld.append(obj)
            related = self.detail_links(video)
        else:
            head += '<meta name="robots" content="noindex,follow">'
        date = escape(video['publishedAt'])
        short = ' · 短视频' if video.get('isShort') else ''
        body = (
            f'<article class="article video-detail">{crumb_trail(video["title"])}<h1>{title}</h1>'
            f'<p class="meta"><time datetime="{date}">{date[:10]}</time> · {escape(video["category"])}'
            f'{short} · 来源：{escape(video["sourceName"])}（YouTube）</p>{player}'
            f'<p class="video-links"><a href="{original}" target="_blank" rel="noopener">在 YouTube 观看</a>'
            f'{channel_link()}</p><h2>视频简介</h2><p>{desc}</p>'
            '<p><button class="video-more" type="button" data-video-share hidden>分享视频</button></p>'
            f'{related}<p class="meta">{COPYRIGHT}</p></article>'
        )
        return self.page(video['title'], video['description'], path, body, ld, head)

    def detail_links(self, video):
        matches = [v for v in self.visible if v is not video and (
            v['category'] == video['category'] or set(v['relatedArticles']) & set(video['relatedArticles']))][:3]
        out = '<section class="related"><h2>相关视频</h2>' + cards(matches) + '</section>' if matches else ''
        if video['relatedArticles']:
            links = ''.join(
                f'<li><a href="/news/{slug}/">{escape(self.articles[slug]["title"])}</a></li>'
                for slug in video['relatedArticles']
            )
            out += f'<section class="related"><h2>相关文章</h2><ul>{links}</ul></section>'
        i = self.visible.index(video)
        neighbors = []
        for n, label, direction in [(i - 1, '上一个视频', 'prev'), (i + 1, '下一个视频', 'next')]:
            if 0 <= n < len(self.visible):
                item = self.visible[n]
                neighbors.append(f'<a rel="{direction}" href="{watch_path(item)}">'
                                 f'<small>{label}</small>{escape(item["title"])}</a>')
        return out + '<nav class="story-nav" aria-label="视频翻页">' + ''.join(neighbors) + '</nav>'
