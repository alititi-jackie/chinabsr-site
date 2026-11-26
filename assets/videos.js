const videoList = document.querySelector('[data-video-list]');
if (videoList) {
  const controls = videoList.querySelector('[data-video-controls]');
  const search = controls.querySelector('input');
  const sort = controls.querySelector('select');
  const filters = [...controls.querySelectorAll('[data-video-category]')];
  const grid = videoList.querySelector('.video-grid');
  const cards = [...grid.children];
  const more = videoList.querySelector('.video-more');
  const empty = videoList.querySelector('[data-video-empty]');
  const pageSize = 12;
  let visible = pageSize;
  let category = '';

  function render() {
    const words = search.value.trim().toLowerCase().split(/\s+/);
    const ordered = sort.value === 'old' ? [...cards].reverse() : cards;
    let matches = 0;
    for (const card of ordered) {
      const match = (!category || category === card.dataset.category)
        && words.every(word => card.dataset.search.toLowerCase().includes(word));
      card.hidden = !match || ++matches > visible;
      grid.append(card);
    }
    empty.hidden = matches !== 0;
    more.hidden = matches <= visible;
  }

  function reset() {
    visible = pageSize;
    render();
  }

  for (const button of filters) {
    button.addEventListener('click', () => {
      category = button.dataset.videoCategory;
      for (const filter of filters) filter.setAttribute('aria-pressed', String(button === filter));
      reset();
    });
  }
  search.addEventListener('input', reset);
  sort.addEventListener('change', reset);
  more.addEventListener('click', () => {
    visible += pageSize;
    render();
  });
  controls.hidden = false;
  render();
}

const launch = document.querySelector('.video-launch');
if (launch) {
  launch.addEventListener('click', event => {
    if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    const status = document.querySelector('[data-player-status]');
    const iframe = document.createElement('iframe');
    const url = new URL(launch.dataset.embed);
    url.search = new URLSearchParams({autoplay: '0', playsinline: '1', enablejsapi: '1', origin: location.origin});
    iframe.title = launch.dataset.title;
    iframe.allow = 'encrypted-media; picture-in-picture; fullscreen';
    iframe.allowFullscreen = true;
    iframe.referrerPolicy = 'strict-origin-when-cross-origin';
    iframe.src = url.href;
    const timeout = setTimeout(() => {
      status.textContent = '播放器连接较慢。如果无法打开，请尝试前往 YouTube。';
    }, 12000);
    function onMessage(message) {
      if (message.origin !== url.origin || message.source !== iframe.contentWindow) return;
      let data;
      try { data = JSON.parse(message.data); } catch { return; }
      if (data.event === 'onReady' || data.event === 'initialDelivery') {
        clearTimeout(timeout);
        status.textContent = '如遇网络或地区限制，请尝试前往 YouTube。';
      } else if (data.event === 'onError') {
        clearTimeout(timeout);
        status.textContent = '该视频暂时无法在本站播放，您可以前往 YouTube 观看原视频。';
      }
    }
    window.addEventListener('message', onMessage);
    iframe.addEventListener('load', () => {
      for (const payload of [{event: 'listening', id: 'bsr-player'}, {event: 'command', func: 'addEventListener', args: ['onError']}]) {
        iframe.contentWindow.postMessage(JSON.stringify(payload), url.origin);
      }
    });
    launch.replaceWith(iframe);
    iframe.focus();
  });
}
const videoShare = document.querySelector('[data-video-share]');
if (videoShare) {
  videoShare.hidden = false;
  videoShare.addEventListener('click', () => document.getElementById('share').click());
}
