{
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
// 화면에 보일 때만 영상을 움직인다
const see = new IntersectionObserver(a => a.forEach(({target: v, isIntersecting: on}) => on && !calm ? v.play().catch(() => {}) : v.pause()));
document.querySelectorAll('video[data-play]').forEach(v => { v.muted = true; see.observe(v); });
// 성전 사진 바꿔 보기
document.querySelectorAll('.tb').forEach(box => {
  const shot = box.querySelector('.shot'), [h, r] = box.querySelector('.cap').children, all = [...box.querySelectorAll('.th button')];
  const show = b => {
    all.forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', x === b); });
    const i = new Image(); i.alt = b.dataset.t; i.className = 'in'; i.src = b.dataset.src;
    i.decode().catch(() => {}).then(() => { if (!b.classList.contains('on')) return; [...shot.children].slice(0, -1).forEach(x => x.remove()); shot.append(i); });
    h.textContent = b.dataset.t; r.textContent = b.dataset.r;
    const row = b.parentElement; row.scrollTo({left: b.offsetLeft - row.offsetLeft - (row.clientWidth - b.offsetWidth) / 2, behavior: calm ? 'auto' : 'smooth'});
  };
  all.forEach((b, k) => { b.onclick = () => show(b); b.onkeydown = e => { const d = {ArrowRight: 1, ArrowLeft: -1}[e.key], n = d && all[k + d]; if (n) { e.preventDefault(); n.focus({preventScroll: true}); show(n); } }; });
});
}
