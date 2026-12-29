{
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
// 나눔지를 받은 횟수를 방문 통계(Clarity)에 남긴다. 어느 나눔지인지는 sheet 꼬리표에 적힌다
document.addEventListener('click', ev => {
  const a = ev.target.closest?.('a[download]');
  if (!a || !window.clarity) return;
  window.clarity('set', 'sheet', a.download.replace(/ 나눔지\.\w+$/, ''));
  window.clarity('event', 'sheet_download');
});
// 화면에 보일 때만 영상을 움직인다
const see = new IntersectionObserver(a => a.forEach(({target: v, isIntersecting: on}) => on && !calm ? v.play().catch(() => {}) : v.pause()));
document.querySelectorAll('video[data-play]').forEach(v => { v.muted = true; see.observe(v); });
// 성전마다 여덟 장면을 이은 영상. 보이면 저절로 재생하고, 작은 그림을 누르면 그 장면부터 보여 준다
const PART = 7.5;
document.querySelectorAll('.tb').forEach(box => {
  const shot = box.querySelector('.shot'), still = shot.querySelector('img'), v = shot.querySelector('video'), btn = shot.querySelector('.hold');
  const [h, r] = box.querySelector('.cap').children, all = [...box.querySelectorAll('.th button')];
  let at = 0, held = calm, wait = 0;
  const mark = k => {
    at = k; const b = all[k], row = b.parentElement;
    all.forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', x === b); });
    h.textContent = b.dataset.t; r.textContent = b.dataset.r;
    row.scrollTo({left: b.offsetLeft - row.offsetLeft - (row.clientWidth - b.offsetWidth) / 2, behavior: calm ? 'auto' : 'smooth'});
  };
  const photo = k => { still.src = all[k].dataset.src; still.alt = all[k].dataset.t; };
  const show = k => {
    mark(k); photo(k);
    if (!v) return;
    // 영상이 늦게 오면 그동안 그 장면의 사진을 보여 준다
    clearTimeout(wait); wait = setTimeout(() => v.classList.remove('on'), v.classList.contains('on') ? 400 : 0);
    v.currentTime = k * PART; held = false; v.play().catch(() => {});
  };
  all.forEach((b, k) => { b.onclick = () => show(k); b.onkeydown = e => { const d = {ArrowRight: 1, ArrowLeft: -1}[e.key], n = d && all[k + d]; if (n) { e.preventDefault(); n.focus({preventScroll: true}); show(k + d); } }; });
  if (!v) return;
  v.muted = true;
  const name = () => { btn.textContent = v.paused ? '재생' : '멈춤'; };
  v.onplay = v.onpause = name;
  v.onplaying = () => { if (!v.seeking) { clearTimeout(wait); v.classList.add('on'); } };
  v.onseeked = () => { if (!v.paused && v.readyState > 2) v.onplaying(); };
  v.ontimeupdate = () => { const k = Math.floor((v.currentTime + .25) / PART) % all.length; if (!v.seeking && k !== at) mark(k); };
  btn.onclick = () => { held = !v.paused; held ? v.pause() : v.play().catch(() => {}); };
  new IntersectionObserver(([x]) => x.isIntersecting ? held || v.play().catch(() => {}) : v.pause(), {threshold: .35}).observe(shot);
});
// 성막 그림에서 고른 물건의 설명만 보여 준다. 영상은 그 물건이 화면에 보일 때 한 번 재생한다
document.querySelectorAll('.things').forEach(box => {
  const all = [...box.querySelectorAll('article')], pins = [...box.querySelectorAll('.plan button')], pick = [...box.querySelectorAll('.pick button')], dots = [...box.querySelectorAll('.plan g')], [back, next] = box.querySelectorAll('.arr button');
  let at = -1, seen = false, first = true;
  const play = () => { const v = all[at].querySelector('video'); if (v && seen && !calm) { v.muted = true; v.onplaying = () => v.classList.add('on'); v.currentTime = 0; v.play().catch(() => {}); } };
  const show = k => {
    if (k === at || !all[k]) return;
    all[at]?.querySelector('video')?.pause(); at = k;
    all.forEach((a, i) => { a.hidden = i !== k; });
    [pins, pick].forEach(row => row.forEach((b, i) => b.setAttribute('aria-pressed', i === k)));
    dots.forEach((g, i) => g.classList.toggle('on', i === k));
    const row = pick[0].parentElement; row.scrollTo({left: pick[k].offsetLeft - (row.clientWidth - pick[k].offsetWidth) / 2, behavior: calm || first ? 'auto' : 'smooth'}); first = false;
    back.disabled = !k; next.disabled = k === all.length - 1; play();
  };
  pick.forEach((b, i) => { b.onclick = () => show(i); });
  pins.forEach((b, i) => { b.onclick = () => { show(i); all[i].scrollIntoView({block: 'nearest', behavior: calm ? 'auto' : 'smooth'}); }; });
  back.onclick = () => show(at - 1); next.onclick = () => show(at + 1);
  const want = () => all.findIndex(a => '#' + a.id === location.hash);
  addEventListener('hashchange', () => { const k = want(); if (k >= 0) { show(k); box.scrollIntoView(); } });
  show(Math.max(0, want())); if (want() >= 0) box.scrollIntoView();
  all.forEach(a => new IntersectionObserver(([x]) => { if (a !== all[at]) return; const was = seen; seen = x.isIntersecting; if (seen && !was) play(); }, {threshold: .3}).observe(a.querySelector('.shot')));
});
}
