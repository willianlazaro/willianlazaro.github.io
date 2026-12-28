// Galeria: passa sozinha, pausa com o mouse em cima, com o foco dentro ou pelo botão
const calmo = matchMedia('(prefers-reduced-motion:reduce)');
const galeria = document.querySelector('.galeria'), trilho = galeria.querySelector('.trilho'), slides = [...trilho.children];
const conta = galeria.querySelector('.conta b'), pontos = [...galeria.querySelectorAll('.pontos button')], pausa = galeria.querySelector('.pausa');
let atual = 0, ligado = !calmo.matches, emCima = false, naTela = false, relogio = 0;
const mostra = i => { atual = i; conta.textContent = i + 1; pontos.forEach((p, k) => k === i ? p.setAttribute('aria-current', 'true') : p.removeAttribute('aria-current')); };
const vai = (i, suave = true) => { i = (i + slides.length) % slides.length; trilho.scrollTo({ left: slides[i].offsetLeft - slides[0].offsetLeft, behavior: suave && !calmo.matches ? 'smooth' : 'auto' }); mostra(i); };
const agenda = () => { clearInterval(relogio); if (ligado && naTela && !emCima && !document.hidden) relogio = setInterval(() => vai(atual + 1), 6000); };
const olho = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) mostra(slides.indexOf(e.target)); }), { root: trilho, threshold: .6 });
slides.forEach(s => olho.observe(s));
new IntersectionObserver(es => { naTela = es[0].isIntersecting; agenda(); }, { threshold: .4 }).observe(galeria);
galeria.addEventListener('mouseenter', () => para(true)); galeria.addEventListener('mouseleave', () => para(false));
galeria.addEventListener('focusin', () => para(true)); galeria.addEventListener('focusout', e => { if (!galeria.contains(e.relatedTarget)) para(false); });
trilho.addEventListener('touchstart', () => para(true), { passive: true }); trilho.addEventListener('touchend', () => setTimeout(() => para(false), 4000), { passive: true });
document.addEventListener('visibilitychange', agenda);
const rotulo = () => { pausa.textContent = ligado ? 'Pausar' : 'Passar sozinho'; pausa.setAttribute('aria-pressed', String(!ligado)); };
pausa.hidden = false; rotulo();
pausa.addEventListener('click', () => { ligado = !ligado; rotulo(); agenda(); });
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

// Data de hoje na citação, no formato da ABNT
{ const d = new Date(), m = ['jan.','fev.','mar.','abr.','maio','jun.','jul.','ago.','set.','out.','nov.','dez.'][d.getMonth()]; document.querySelectorAll('.hoje').forEach(e => { e.textContent = d.getDate() + ' ' + m + ' ' + d.getFullYear(); }); }
