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

// A grade de mapas abre com uma fileira e o botão mostra a seguinte: três por vez no computador, dois no tablet e no celular
{ const itens = [...document.querySelectorAll('.mapas .mapa')], lista = document.querySelector('.mapas');
  if (lista && itens.length > 4) {
    const largo = matchMedia('(min-width:821px)'), medio = matchMedia('(min-width:561px)');
    const botao = document.createElement('button'); botao.type = 'button'; botao.className = 'botao sec mais';
    const guardados = () => itens.filter(i => i.classList.contains('guardado'));
    const rotulo = () => { const n = guardados().length; n ? botao.textContent = 'Ver mais mapas (' + n + ')' : botao.remove(); };
    const abre = n => { const novos = guardados().slice(0, n); novos.forEach(i => i.classList.remove('guardado')); rotulo(); return novos[0]; };
    itens.slice(largo.matches || !medio.matches ? 3 : 4).forEach(i => i.classList.add('guardado')); rotulo(); lista.after(botao);
    botao.addEventListener('click', () => { const primeiro = abre(largo.matches ? 3 : 2); if (primeiro) primeiro.querySelector('a').focus({ preventScroll: true }); });
    const alvo = () => { const e = location.hash && document.querySelector(location.hash); if (e && e.classList.contains('guardado')) { abre(itens.length); e.scrollIntoView(); } };
    alvo(); addEventListener('hashchange', alvo);
  } }
