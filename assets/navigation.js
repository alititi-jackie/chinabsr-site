/* OpenAA UI 0.17.0 shared actions and toast. */
/* Shared behavior; callers retain their own presentation.
   Merge into window.OpenAAUI, never replace or freeze it: sibling
   scripts (e.g. toast.js) register their own members on the same
   object, in any load order. */
window.OpenAAUI = Object.assign(window.OpenAAUI || {}, {
  bindMenu(button, menu, beforeToggle = () => {}) {
    const close = () => { menu.hidden = true; button.setAttribute('aria-expanded','false'); };
    button.addEventListener('click', e => { e.stopPropagation(); const open = menu.hidden; beforeToggle(); menu.hidden = !open; button.setAttribute('aria-expanded', String(open)); });
    menu.addEventListener('click', e => e.stopPropagation());
    document.addEventListener('click', close);
    document.addEventListener('keydown', e => { if (e.key === 'Escape') close(); });
    return close;
  },
  async copyText(value) {
    if (navigator.clipboard && window.isSecureContext) { try { await navigator.clipboard.writeText(value); return true; } catch (_) {} }
    const ta = document.createElement('textarea'); ta.value = value; ta.setAttribute('readonly',''); ta.style.position = 'fixed'; ta.style.top = '-9999px'; document.body.appendChild(ta); ta.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (_) {} ta.remove(); return ok;
  },
  async share(data, notify) {
    if (navigator.share) { try { await navigator.share(data); return; } catch (e) { if (e && e.name === 'AbortError') return; } }
    notify(await this.copyText(data.url));
  }
});

(()=>{if(window.__oaToast)return;window.__oaToast=true;
window.OpenAAUI=window.OpenAAUI||{};
let el=null,timer=0;
function ensure(){if(el)return el;el=document.createElement("div");el.className="oa-toast";el.setAttribute("role","status");el.setAttribute("aria-live","polite");document.body.append(el);return el}
window.OpenAAUI.toast=function(message,ms){const t=ensure();t.textContent=String(message||"");requestAnimationFrame(()=>t.classList.add("oa-toast-show"));if(timer)clearTimeout(timer);timer=setTimeout(()=>{t.classList.remove("oa-toast-show")},ms||2500)};
})();
// Upgrade already-generated pages; new pages use the shared header template.
const headerRow = document.querySelector('header#top .wrap');
if (headerRow && !headerRow.querySelector('.oa-actions')) {
  headerRow.insertAdjacentHTML('beforeend', "<div class=\"oa-actions\" aria-label=\"页面操作\">\n      <div class=\"oa-sites\">\n        <button\n          class=\"oa-icon\"\n          type=\"button\"\n          data-sites-btn\n          aria-label=\"OpenAA 家族站点\"\n          title=\"OpenAA 家族站点\"\n          aria-expanded=\"false\"\n          aria-controls=\"sitesMenu\"\n        >\n          <svg width=\"20\" height=\"20\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\">\n          <rect x=\"3\" y=\"3\" width=\"7\" height=\"7\" rx=\"1.5\"></rect>\n          <rect x=\"14\" y=\"3\" width=\"7\" height=\"7\" rx=\"1.5\"></rect>\n          <rect x=\"14\" y=\"14\" width=\"7\" height=\"7\" rx=\"1.5\"></rect>\n          <rect x=\"3\" y=\"14\" width=\"7\" height=\"7\" rx=\"1.5\"></rect>\n        </svg>\n        </button>\n        <nav class=\"oa-menu\" id=\"sitesMenu\" aria-label=\"OpenAA 家族站点\" hidden>\n          <a href=\"https://openaa.com/\" target=\"_blank\" rel=\"noopener noreferrer\">OpenAA</a><a href=\"https://go.openaa.com/\" target=\"_blank\" rel=\"noopener noreferrer\">Go导航</a><a href=\"https://en.openaa.com/\" target=\"_blank\" rel=\"noopener noreferrer\">EN英语</a><a href=\"https://dmv.openaa.com/\" target=\"_blank\" rel=\"noopener noreferrer\">DMV题库</a><a href=\"https://tools.openaa.com/\" target=\"_blank\" rel=\"noopener noreferrer\">Tools工具</a><a href=\"https://box.openaa.com/\" target=\"_blank\" rel=\"noopener noreferrer\">Box百宝箱</a><a href=\"https://number.openaa.com/\" target=\"_blank\" rel=\"noopener noreferrer\">Number手机靓号</a>\n        </nav>\n      </div>\n      <button class=\"oa-icon\" type=\"button\" data-share aria-label=\"分享当前页面\" title=\"分享当前页面\">\n        <svg width=\"20\" height=\"20\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\">\n          <circle cx=\"18\" cy=\"5\" r=\"3\"></circle>\n          <circle cx=\"6\" cy=\"12\" r=\"3\"></circle>\n          <circle cx=\"18\" cy=\"19\" r=\"3\"></circle>\n          <path d=\"m8.7 10.7 6.6-4.4\"></path>\n          <path d=\"m8.7 13.3 6.6 4.4\"></path>\n        </svg>\n      </button>\n    </div>\n  </div>");
  document.querySelector('.mainnav .nav-actions')?.remove();
  document.getElementById('share-status')?.remove();
}
const siteButton = document.querySelector('[data-sites-btn]');
const siteMenu = document.getElementById('sitesMenu');
if (siteButton && siteMenu) {
  const close = OpenAAUI.bindMenu(siteButton, siteMenu);
  siteMenu.addEventListener('click', event => { if (event.target.closest('a')) close(); });
}
const shareButton = document.querySelector('[data-share]');
if (shareButton) shareButton.addEventListener('click', () => OpenAAUI.share({title: document.title, url: location.href}, ok => OpenAAUI.toast(ok ? '链接已复制' : '复制失败，请手动复制网址')));

// Match the genealogy site's scroll threshold and floating control.
const floatingNavigation = document.createElement('div');
floatingNavigation.className = 'nav-buttons';
const topButton = document.createElement('button');
topButton.type = 'button';
topButton.hidden = true;
topButton.setAttribute('aria-label', '返回顶部');
topButton.title = '返回顶部';
topButton.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 7-7 7 7"/><path d="M12 19V5"/></svg>';
floatingNavigation.append(topButton);
document.body.append(floatingNavigation);
function updateTopButton() {
  topButton.hidden = window.scrollY <= 900;
}
window.addEventListener('scroll', updateTopButton, {passive:true});
updateTopButton();
topButton.addEventListener('click', () => {
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  window.scrollTo({top:0, behavior:reduceMotion ? 'instant' : 'smooth'});
});

function enablePhotoViewer() {
  if (typeof HTMLDialogElement === 'undefined') return;
  const dialog = document.createElement('dialog');
  dialog.className = 'photo-viewer';
  dialog.setAttribute('aria-label', '查看大图');
  dialog.innerHTML = '<button type="button" class="viewer-close">关闭</button><figure><picture><img alt=""></picture><figcaption></figcaption></figure>';
  document.body.append(dialog);
  const close = dialog.querySelector('button');
  const fullImage = dialog.querySelector('img');
  const caption = dialog.querySelector('figcaption');
  close.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => {
    if (event.target === dialog) dialog.close();
  });

  function openImage(image, credit) {
    fullImage.src = image.currentSrc || image.src;
    fullImage.alt = image.alt;
    fullImage.parentElement.classList.toggle('archive-photo', Boolean(image.closest('.archive-photo, .slides')));
    caption.textContent = credit || image.alt;
    dialog.showModal();
    close.focus();
  }

  function addTrigger(image) {
    const media = image.closest('picture') || image;
    const trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = 'view-image';
    trigger.setAttribute('aria-label', '查看大图：' + image.alt);
    trigger.setAttribute('aria-haspopup', 'dialog');
    media.replaceWith(trigger);
    trigger.append(media);
    trigger.addEventListener('click', () => openImage(image, image.closest('figure')?.querySelector('figcaption')?.textContent));
  }

  for (const link of document.querySelectorAll('a.card:not(.video-card)')) {
    const image = link.querySelector('img');
    if (!image) continue;
    const card = document.createElement('article');
    card.className = link.className;
    const media = image.closest('picture') || image;
    link.replaceWith(card);
    card.append(media, link);
    link.className = 'card-story';
    addTrigger(image);
  }
  document.querySelectorAll('.article figure img').forEach(addTrigger);
  const controls = document.querySelector('.hero .nav');
  if (controls) {
    const trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.textContent = '查看大图';
    trigger.setAttribute('aria-haspopup', 'dialog');
    controls.append(trigger);
    trigger.addEventListener('click', () => {
      const active = document.querySelector('.slides img.active');
      if (active) openImage(active, active.dataset.caption);
    });
  }
}
enablePhotoViewer();
