// Galeria: as setas rolam um mapa por vez e o contador acompanha a rolagem
const calmo = matchMedia('(prefers-reduced-motion:reduce)');
const trilho = document.querySelector('.trilho'), slides = [...trilho.children];
const conta = document.querySelector('.conta b'), setas = document.querySelectorAll('.seta');
let atual = 0;
const mostra = i => { atual = i; conta.textContent = i + 1; setas[0].disabled = i === 0; setas[1].disabled = i === slides.length - 1; };
const olho = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) mostra(slides.indexOf(e.target)); }), { root: trilho, threshold: .6 });
slides.forEach(s => olho.observe(s));
setas.forEach(b => b.addEventListener('click', () => {
  const i = Math.max(0, Math.min(slides.length - 1, atual + +b.dataset.d));
  trilho.scrollTo({ left: slides[i].offsetLeft - slides[0].offsetLeft, behavior: calmo.matches ? 'auto' : 'smooth' });
}));
mostra(0);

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
