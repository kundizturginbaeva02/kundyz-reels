// Мәтінді орнына сыйдырады, лентаны туралайды, сосын бәрін тексеріп, қателер тізімін қайтарады.
async () => {
  await document.fonts.ready;
  const err = [], $ = q => [...document.querySelectorAll(q)];
  const over = e => e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + (e.dataset.fit === 'h' ? 3 : 999);
  for (const e of $('[data-fit]')) {
    const base = parseFloat(getComputedStyle(e).fontSize); let f = base;
    while (over(e) && f > base * .58) { f -= .5; e.style.fontSize = f + 'px'; }
    if (over(e)) err.push('мәтін сыймайды, қысқартыңыз: «' + e.innerText.replace(/\n/g, ' ') + '»');
  }
  const T = document.querySelector('.title');
  if (T) {
    const W = +T.dataset.w, H = +T.dataset.h, left = T.dataset.j === 'sol', d = [...T.children], n = d[0].children.length;
    d.forEach(x => { x.style.fontSize = '100px'; x.style.width = 'max-content'; });
    const w1 = d[0].offsetWidth / 100, h1 = (n - 1) * 1.02 + .84;
    const fs = Math.min(W / w1, H / h1), sy = Math.min(1.36, H / (h1 * fs));
    if (fs < 74) err.push('тақырып тым ұзын, 2–3 сөзге қысқартыңыз не \\n арқылы екі жолға бөліңіз');
    d.forEach(x => {
      x.style.fontSize = fs + 'px';
      const w = x.offsetWidth, h = x.offsetHeight;
      x.style.transform = `scaleY(${sy})`;
      x.style.left = (left ? 0 : (W - w) / 2) + 'px'; x.style.top = (H - h) / 2 + 'px';
    });
  }
  for (const r of $('.rb')) {
    const s = r.firstElementChild, u = r.dataset.t; let f = 23;
    const unit = document.createElement('span'); unit.textContent = u; r.append(unit);
    while (unit.offsetWidth > 330 && f > 14) { f -= .5; r.style.fontSize = f + 'px'; }
    if (unit.offsetWidth > 345) err.push('лента мәтіні ұзын: «' + u + '»');
    const w = unit.offsetWidth; unit.textContent = u + ' • '; const p = unit.offsetWidth;
    unit.remove(); s.textContent = (u + ' • ').repeat(13);
    s.style.left = (+r.dataset.c - w / 2 - 6 * p) + 'px';
  }
  const S = document.getElementById('s'), W = S.clientWidth, H = S.clientHeight, box = {};
  for (const e of $('.title .t,.script,.sub,.phone,.c,.bot,.btn,.bagha,.bail,.logo .a')) {
    if (e.closest('.rw')) continue;
    const r = e.getBoundingClientRect(), nm = '«' + e.innerText.split('\n').join(' ').slice(0, 40) + '»';
    if (r.left < 8 || r.right > W - 8 || r.top < 0 || r.bottom > H) err.push('кадрдан шығып тұр: ' + nm);
    if (H === 1920 && !e.closest('.logo') && !e.matches('.t') && (r.top < 245 || r.bottom > H - 245)) err.push('Instagram батырмаларының астында қалады: ' + nm);
  }
  const hit = (a, b) => { const p = a.getBoundingClientRect(), q = b.getBoundingClientRect(); return p.left < q.right - 4 && q.left < p.right - 4 && p.top < q.bottom - 4 && q.top < p.bottom - 4; };
  const L = $('.sub,.btn,.bagha,.bail,.bot,#ph,.c').concat($('.logo'));
  for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++)
    if (hit(L[i], L[j])) err.push('қабаттасып тұр: «' + L[i].innerText.slice(0, 25).replace(/\n/g, ' ') + '» мен «' + L[j].innerText.slice(0, 25).replace(/\n/g, ' ') + '»');
  return [...new Set(err)];
}
