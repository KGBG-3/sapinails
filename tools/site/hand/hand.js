/* ---------- the hand: the opening, choosing a set, and the set machine. Runs inside the home page's own script ---------- */
{
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const FG = ['thumb', 'index', 'middle', 'ring', 'pinky'], IMG = 'img/hand/', BASE = {{BASE}};
  /* mixes only of sets that sit well together */
  const MIX = {{MIX}};
  const NAME = Object.fromEntries($$('.tile').map(t => [t.dataset.set, t.textContent.trim()])), IDS = Object.keys(NAME);
  const upright = matchMedia('(max-width:899.98px) and (orientation:portrait),(max-width:639.98px)');
  const u = (f, id) => `<i class="u ${f}" style="background-image:url(${IMG}up_${id}.webp)"></i>`;
  const now = Object.fromEntries(FG.map(f => [f, BASE])), slots = Object.fromEntries(FG.map(f => [f, $$('.f.' + f)]));

  /* pictures: the hand first, then the rest of the opening, then the shelf, and the machine only when it is near */
  const got = {};
  const load = (k, id) => got[k + id] = got[k + id] || new Promise(done => { const i = new Image(); i.src = `${IMG}${k}_${id}.webp`; (i.decode ? i.decode() : new Promise(r => { i.onload = i.onerror = r; })).then(done, done); });
  const loadAll = k => IDS.reduce((p, id) => p.then(() => load(k, id)), Promise.resolve());

  const paint = (f, id, wait = 0) => {
    now[f] = id;
    for (const s of slots[f]) {
      const old = [...s.children], n = document.createElement('i');
      n.style.backgroundImage = `url(${IMG}on_${id}.webp)`;
      if (reduce()) { s.replaceChildren(n); continue; }
      n.className = 'nin'; n.style.animationDelay = wait + 'ms';
      old.forEach(o => { o.className = 'nout'; o.style.animationDelay = wait + 70 + 'ms'; });
      s.append(n);
      const clear = () => old.forEach(o => o.remove());                  /* only when the new nail is really there, however slow the phone is */
      n.addEventListener('animationend', clear, { once: true }); setTimeout(clear, 4000);
    }
  };
  let ask = 0, busy = false;
  const tell = aloud => {
    const kinds = [...new Set(FG.map(f => now[f]))], id = kinds.length === 1 ? kinds[0] : '', name = id ? NAME[id] : 'מיקס אישי';
    $$('.now').forEach(e => {
      $('b', e).textContent = name; const b = $('button', e); b.hidden = !id;
      if (id) { b.dataset.work = id; $('img', b).src = `${IMG}th_${id}.webp`; }
    });
    $$('.tile').forEach(t => t.setAttribute('aria-pressed', String(t.dataset.set === id)));
    if (!busy) $$('.reel .rs').forEach((e, i) => { e.innerHTML = `<div class="cell">${u(FG[i], now[FG[i]])}</div>`; });
    if (aloud) say('על היד: ' + name);
  };
  const wear = async (id, aloud) => {
    const my = ++ask; await load('on', id); if (my !== ask) return;
    FG.forEach((f, i) => { if (now[f] !== id) paint(f, id, i * 55); });
    tell(aloud);
  };

  /* the opening: a few sets pass over the hand, then the first one comes back and stays */
  let show = reduce() ? [] : {{SHOW}}.concat(BASE);
  const rest = () => { show = []; };
  const step = async () => {
    if (!show.length) return;
    if (reduce()) { rest(); return wear(BASE); }
    if (!document.hidden) await wear(show.shift());
    setTimeout(step, 2300);
  };
  setTimeout(step, 3200);
  const leave = () => { if (scrollY > innerHeight * .45) { removeEventListener('scroll', leave); if (show.length) { rest(); wear(BASE); } } };
  addEventListener('scroll', leave, { passive: true });
  const wake = () => { $('#shelf').classList.remove('later'); loadAll('on'); };
  if (document.readyState === 'complete') wake(); else addEventListener('load', wake);

  /* choosing: a tap, or a finger that slides along the shelf */
  const shelf = $('#tiles');
  shelf.addEventListener('click', e => { const t = e.target.closest('.tile'); if (t) { rest(); wear(t.dataset.set, true); } });
  let drag = null;
  shelf.addEventListener('pointerdown', e => { drag = upright.matches && e.pointerType !== 'mouse' ? { x: e.clientX, on: false } : null; });
  shelf.addEventListener('pointermove', e => {
    if (!drag || (!drag.on && Math.abs(e.clientX - drag.x) < 12)) return;
    drag.on = true;
    const at = document.elementFromPoint(e.clientX, e.clientY), t = at && at.closest('.tile');
    if (t && t.dataset.set !== drag.id) { drag.id = t.dataset.set; rest(); wear(drag.id); }
  });
  for (const n of ['pointerup', 'pointercancel']) addEventListener(n, () => { if (drag && drag.on) setTimeout(tell, 350, true); drag = null; });
  /* on a phone the words beside the hand wait behind the opening: a keyboard that reaches them brings the page to them */
  const dock = $('#sets');
  dock.addEventListener('focusin', e => { if (upright.matches && e.target.matches(':focus-visible') && dock.getBoundingClientRect().top > 90) dock.scrollIntoView({ behavior: 'auto' }); });
  $$('.now button').forEach(b => b.addEventListener('click', () => { rest(); openWork(b.dataset.work); }));

  /* the machine */
  const mach = $('#machine'), spinBtn = $('#spin'), any = a => a[Math.random() * a.length | 0];
  const near = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { near.disconnect(); mach.classList.remove('later'); loadAll('up'); } }, { rootMargin: '1200px 0px' });
  near.observe(mach);
  let spins = 0;
  const draw = () => {
    if (++spins === 2 || (spins > 2 && Math.random() < .28)) { const id = any(IDS); return FG.map(() => id); }
    const g = any(MIX); let r; do r = FG.map(() => any(g)); while (new Set(r).size < 2); return r;
  };
  spinBtn.addEventListener('click', async () => {
    if (busy) return; busy = true; rest(); ask++;
    const r = draw(), reels = $$('.reel');
    spinBtn.setAttribute('aria-disabled', 'true'); $('#rn').textContent = 'מסתובב…'; $('#rp').textContent = '';
    $$('.now').forEach(e => { $('b', e).textContent = 'מסתובב…'; $('button', e).hidden = true; });
    await Promise.all(IDS.map(id => Promise.all([load('on', id), load('up', id)])));
    await Promise.all(reels.map((el, i) => {
      const st = $('.rs', el), h = st.parentElement.clientHeight, f = FG[i], cell = id => `<div class="cell">${u(f, id)}</div>`;
      const end = () => { st.innerHTML = cell(r[i]); if (now[f] !== r[i]) paint(f, r[i]); el.classList.add('hit'); setTimeout(() => el.classList.remove('hit'), 300); };
      if (reduce()) return end();
      const seq = [r[i], ...Array.from({ length: 11 + i * 4 }, () => any(IDS)), now[f]];
      st.innerHTML = seq.map(cell).join('');
      return st.animate([{ transform: `translateY(${-(seq.length - 1) * h}px)`, easing: 'cubic-bezier(.2,.62,.3,1)' }, { transform: 'translateY(9px)', offset: .93, easing: 'ease-out' }, { transform: 'none' }], { duration: 1150 + i * 420 }).finished.then(end);
    }));
    tell(false);
    const kinds = [...new Set(r)], five = kinds.length === 1;
    $('#rn').textContent = five ? NAME[r[0]] : 'מיקס אישי';
    $('#rp').textContent = five ? 'חמש מאותו סט! הוא כבר על היד.' : 'על היד: ' + kinds.map(k => NAME[k]).join(', ') + '.';
    if (five && !reduce()) for (let i = 0; i < 16; i++) {
      const p = document.createElement('i'); p.className = 'petal';
      p.style.cssText = `left:${6 + Math.random() * 88}%;--d:${1.5 + Math.random() * 1.3}s;--dx:${(Math.random() - .5) * 90}px;--r:${(Math.random() - .5) * 700}deg;animation-delay:${Math.random() * .5}s`;
      $('#box').append(p); setTimeout(() => p.remove(), 3500);
    }
    spinBtn.removeAttribute('aria-disabled'); busy = false;
  });

  /* the ribbon always moves. A finger can push it along, and when it lets go the ribbon carries on. It rests when it is off the screen */
  const track = $('#track'), rib = track.parentElement;
  let x = 0, push = 0, from = null, hold = false, last = 0, seen = false;
  rib.addEventListener('pointerdown', e => { from = { x: e.clientX, at: e.timeStamp }; push = 0; });
  rib.addEventListener('pointermove', e => {
    if (!from) return;
    const dx = e.clientX - from.x, dt = Math.max(8, e.timeStamp - from.at);
    x += dx; push = Math.max(-2.5, Math.min(2.5, push * .5 + dx / dt * .5)); from = { x: e.clientX, at: e.timeStamp };
  });
  rib.addEventListener('pointerenter', e => { hold = e.pointerType === 'mouse'; });
  rib.addEventListener('pointerleave', () => { hold = false; });
  for (const n of ['pointerup', 'pointercancel']) addEventListener(n, () => { from = null; });
  const roll = t => {
    const dt = Math.min(50, t - last), w = track.offsetWidth / 4; last = t;          /* the words are in there four times */
    if (!from) { x += ((hold || reduce() ? 0 : -w / 23000) + push) * dt; push *= Math.exp(-dt / 320); if (Math.abs(push) < .002) push = 0; }
    x = (x % w - w) % w; track.style.transform = `translate3d(${x.toFixed(2)}px,0,0)`;
    if (seen) requestAnimationFrame(roll);
  };
  new IntersectionObserver(es => { const on = es[es.length - 1].isIntersecting; if (on && !seen) { seen = true; last = performance.now(); requestAnimationFrame(roll); } seen = on; }).observe(rib);

  /* one booking button at a time: the one on top shows only when no other is on the screen */
  const own = new Set(), ownIO = new IntersectionObserver(es => {
    es.forEach(e => own[e.isIntersecting ? 'add' : 'delete'](e.target)); hdr.classList.toggle('bare', own.size > 0);
  }, { rootMargin: '-72px 0px 0px', threshold: .5 });
  $$('main a.btn[href^="book/"]').forEach(b => ownIO.observe(b));
}
