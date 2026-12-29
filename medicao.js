/* Medição de visitas do portfólio (Google Analytics, pelo contêiner do Tag Manager).
   Nada do Google é carregado e nenhum cookie é gravado antes do aceite no aviso.
   A escolha fica no navegador (localStorage "wl_medicao": "sim" ou "nao") e muda em Preferências de cookies, no rodapé. */
(() => {
  'use strict';
  const ID = 'GTM-N6RJPMRK', GA = 'G-N435MSFZW3', K = 'wl_medicao';
  const aviso = document.getElementById('ck'), pref = document.getElementById('ck-pref');
  let ligado = false, doRodape = false;

  const le = () => { try { return localStorage.getItem(K); } catch (e) { return null; } };
  const grava = v => { try { localStorage.setItem(K, v); return localStorage.getItem(K) === v; } catch (e) { return false; } };
  // Recusa que não pôde ser guardada vale ao menos até fechar a aba
  const recusouAqui = () => { try { return sessionStorage.getItem(K) === 'nao'; } catch (e) { return false; } };
  const marcaRecusa = sim => { try { sim ? sessionStorage.setItem(K, 'nao') : sessionStorage.removeItem(K); } catch (e) {} };
  const aceito = () => le() === 'sim' && !recusouAqui();

  function liga() {
    if (ligado) return;
    ligado = true;
    window['ga-disable-' + GA] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    // Só estatística: publicidade e personalização ficam sempre negadas
    window.gtag('consent', 'default', { analytics_storage: 'granted', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' });
    window.gtag('js', new Date());
    const s = document.createElement('script');
    s.async = true; s.src = 'https://www.googletagmanager.com/gtm.js?id=' + ID;
    document.head.appendChild(s);
    vigiaSecoes();
  }
  function apagaCookies() {
    window['ga-disable-' + GA] = true;
    const p = location.hostname.split('.'), doms = [''];
    for (let i = 0; i < p.length - 1; i++) doms.push('; domain=.' + p.slice(i).join('.'));
    document.cookie.split(';').map(c => c.split('=')[0].trim()).filter(n => /^_ga/.test(n)).forEach(n => doms.forEach(d => { document.cookie = n + '=; Max-Age=0; path=/' + d; }));
  }

  /* Eventos: só saem com a medição aceita */
  const mede = (nome, dados) => { if (ligado && aceito()) window.gtag('event', nome, dados); };
  const posicao = e => e.closest('footer') ? 'rodape' : e.closest('header') ? 'topo' : e.closest('.hero') ? 'abertura' : (e.closest('section[id]') || { id: 'corpo' }).id;
  const destinos = [[/(^|\.)linkedin\.com$/, 'linkedin'], [/(^|\.)lattes\.cnpq\.br$/, 'lattes'], [/(^|\.)youtube\.com$/, 'youtube'], [/^relaxenabica\.com\.br$/, 'relaxe_na_bica'], [/(^|\.)github\.com$/, 'github'], [/(^|\.)fieb\.org\.br$/, 'publicacao_fieb'], [/^doi\.org$/, 'artigo']];
  document.addEventListener('click', ev => {
    const a = ev.target.closest && ev.target.closest('a[href]');
    if (a && a.hostname === location.hostname) {
      const pdf = /\/([\w-]+)\.pdf$/.exec(a.pathname);
      if (pdf) mede('abrir_pdf', { arquivo: pdf[1], tipo: pdf[1].startsWith('pranchas-') ? 'prancha' : 'mapa', posicao: posicao(a) });
    } else if (a) {
      const d = destinos.find(([r]) => r.test(a.hostname));
      if (d && d[1] === 'linkedin') mede('contato_linkedin', { posicao: posicao(a) });
      else if (d) mede('acionar_link', { destino: /licencas-ambientais/.test(a.pathname) ? 'licencas_ambientais' : d[1], arquivo: d[1] === 'publicacao_fieb' ? a.pathname.split('/').pop().slice(0, 90) : undefined, posicao: posicao(a) });
    } else if (ev.target.closest && ev.target.closest('.mais')) mede('ver_mais_mapas', { posicao: 'mapas' });
  }, true);
  document.addEventListener('toggle', ev => {
    const t = ev.target;
    if (t.open && t.matches && t.matches('details[name="perguntas"]')) mede('abrir_pergunta', { pergunta: t.querySelector('summary').textContent.trim().slice(0, 90) });
  }, true);
  // Referência copiada da caixa de citação
  document.addEventListener('copy', () => {
    const c = document.getElementById('cita'), s = getSelection(), p = document.getElementById('cita-peca'), e = document.getElementById('cita-estilo');
    if (c && p && e && s && s.rangeCount && s.getRangeAt(0).intersectsNode(c)) mede('copiar_citacao', { arquivo: p.value.replace('.pdf', ''), estilo: e.value });
  });
  // Seção vista: dois segundos seguidos no meio da tela, uma vez por visita à página
  function vigiaSecoes() {
    const vistas = new Set(), relogios = new Map();
    const o = new IntersectionObserver(es => es.forEach(e => {
      const id = e.target.id;
      clearTimeout(relogios.get(id));
      if (e.isIntersecting && !vistas.has(id)) relogios.set(id, setTimeout(() => { if (document.hidden) return; vistas.add(id); o.unobserve(e.target); mede('ver_secao', { secao: id }); }, 2000));
    }), { rootMargin: '-45% 0px -45% 0px' });
    document.querySelectorAll('main section[id]').forEach(s => o.observe(s));
  }

  /* Aviso */
  const folga = () => { document.body.style.paddingBottom = aviso && !aviso.hidden ? aviso.offsetHeight + 'px' : ''; };
  const mostra = foco => { doRodape = foco; aviso.hidden = false; folga(); if (foco) aviso.focus(); };
  function fecha() {
    const dentro = aviso.contains(document.activeElement);
    aviso.hidden = true; folga();
    if (!dentro) return;
    if (doRodape && pref) { pref.focus(); return; }
    const m = document.getElementById('conteudo');
    if (m) { m.setAttribute('tabindex', '-1'); m.focus({ preventScroll: true }); }
  }
  function escolhe(v) {
    const antes = le(), ok = grava(v);
    fecha();
    if (v === 'sim') { marcaRecusa(false); if (ok) liga(); return; }
    marcaRecusa(!ok);
    if (!ok) { try { localStorage.removeItem(K); } catch (e) {} }
    apagaCookies();
    if (ligado || antes === 'sim') location.reload();
  }
  // A escolha mudou em outra aba ou a página voltou do histórico
  const confere = () => { if (ligado && !aceito()) { apagaCookies(); location.reload(); } };
  addEventListener('storage', e => { if (e.key === K || e.key === null) confere(); });
  addEventListener('pageshow', confere);

  // Sem aceite, limpa também o que o Google possa ter regravado enquanto a página recarregava
  if (aceito()) liga(); else apagaCookies();
  if (!aviso) return;
  document.getElementById('ck-sim').addEventListener('click', () => escolhe('sim'));
  document.getElementById('ck-nao').addEventListener('click', () => escolhe('nao'));
  if (pref) pref.addEventListener('click', () => mostra(true));
  addEventListener('resize', folga);
  if (!['sim', 'nao'].includes(le()) && !recusouAqui()) mostra(false);
})();
