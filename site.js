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

// Referência pronta: a pessoa escolhe a peça e o estilo (ABNT, APA ou Chicago), com a data de acesso de hoje
{ const peca = document.getElementById('cita-peca'), estilo = document.getElementById('cita-estilo'), saida = document.getElementById('cita');
  if (peca && estilo && saida) {
    const d = new Date(), abrev = ['jan.','fev.','mar.','abr.','maio','jun.','jul.','ago.','set.','out.','nov.','dez.'][d.getMonth()];
    const hojeAbnt = d.getDate() + ' ' + abrev + ' ' + d.getFullYear();
    const hoje = d.getDate() + ' de ' + d.toLocaleDateString('pt-BR', { month: 'long' }) + ' de ' + d.getFullYear();
    const monta = () => {
      const o = peca.selectedOptions[0], url = 'https://willianlazaro.github.io/' + o.value, escala = o.dataset.escala, ano = o.dataset.ano || '2026', t = document.createElement(estilo.value === 'abnt' ? 'strong' : 'em');
      t.textContent = o.dataset.titulo;
      const partes = {
        abnt: ['SANTANA, Willian Lázaro Alves Muniz de. ', t, '. Salvador, ' + ano + '. ' + (escala ? '1 mapa, color. Escala ' + escala : '6 pranchas') + '. Disponível em: ' + url + '. Acesso em: ' + hojeAbnt + '.'],
        // Mapa: descrição e escala entre colchetes. Prancha: número do desenho e tipo. Data de acesso só no mapa que é atualizado
        apa: ['Santana, W. L. A. M. de. (' + ano + (escala ? '' : ', ' + o.dataset.emissao) + '). ', t, (escala ? ' [Mapa, escala ' + escala + ']. ' : ' (' + o.dataset.codigo + ') [Desenho técnico]. ') + (o.dataset.muda ? 'Recuperado em ' + hoje + ', de ' : '') + url],
        chicago: ['Santana, Willian Lázaro Alves Muniz de. ', t, '. ' + (escala ? ano + '. Mapa, ' + escala + '. Acessado em ' + hoje + '. ' : o.dataset.codigo + ', ' + o.dataset.rev + '. (' + o.dataset.emissao + ' de 2026). ') + url + '.']
      }[estilo.value];
      saida.replaceChildren(...partes);
    };
    document.querySelectorAll('.seletores,.seletores-dica').forEach(e => { e.hidden = false; });
    peca.addEventListener('change', monta); estilo.addEventListener('change', monta); monta();
  } }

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
