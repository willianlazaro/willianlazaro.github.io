// Menu do celular: fecha ao escolher, ao clicar fora e com Esc, devolvendo o foco
const menu = document.querySelector('.menu');
menu.addEventListener('click', e => { if (e.target.closest('a')) menu.open = false; });
document.addEventListener('click', e => { if (!menu.contains(e.target)) menu.open = false; });
document.addEventListener('keydown', e => { if (e.key === 'Escape' && menu.open) { menu.open = false; menu.querySelector('summary').focus(); } });

// Destaque no menu da seção que está na tela
const elos = [...document.querySelectorAll('.topo nav a[href^="#"]')];
const marca = id => elos.forEach(a => a.getAttribute('href') === '#' + id ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
const secoes = [...new Set(elos.map(a => a.getAttribute('href').slice(1)))].map(id => document.getElementById(id)).filter(Boolean);
let travado = 0;
const vigia = new IntersectionObserver(() => {
  if (Date.now() < travado) return;
  const linha = innerHeight * .35; let achada = null;
  secoes.forEach(s => { const r = s.getBoundingClientRect(); if (r.top <= linha && r.bottom > linha) achada = s; });
  achada ? marca(achada.id) : marca('');
}, { rootMargin: '-35% 0px -64% 0px' });
secoes.forEach(s => vigia.observe(s));
elos.forEach(a => a.addEventListener('click', () => { marca(a.getAttribute('href').slice(1)); travado = Date.now() + 900; }));

// Data de hoje na citação, no formato da ABNT
{ const d = new Date(), m = ['jan.','fev.','mar.','abr.','maio','jun.','jul.','ago.','set.','out.','nov.','dez.'][d.getMonth()]; document.querySelectorAll('.hoje').forEach(e => { e.textContent = d.getDate() + ' ' + m + ' ' + d.getFullYear(); }); }
