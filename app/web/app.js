/* WARAY · app móvil. Todo el pronóstico viene del servidor (modelo de IA a 3 km); aquí solo se muestra. */
'use strict';
const $ = (s, el = document) => el.querySelector(s);
const LS = {
  get(k, d) { try { const v = localStorage.getItem('waray_' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('waray_' + k, JSON.stringify(v)); } catch (e) { /* sin almacenamiento: seguimos */ } },
};
const idiomaNavegador = () => {
  const n = (navigator.language || 'es').toLowerCase();
  return n.startsWith('qu') ? 'qu_sur' : n.startsWith('ay') ? 'ay' : n.startsWith('en') ? 'en' : n.startsWith('pt') ? 'pt' : n.startsWith('fr') ? 'fr' : n.startsWith('zh') ? 'zh' : 'es';
};
// Selector de idioma en dos grupos: lenguas del Perú y extranjeros (+ las amazónicas que vienen)
function chipsIdiomas() {
  const E = S.est, g = E.grupos_idiomas || { peru: Object.keys(E.idiomas), ext: [] };
  const grupo = (clave, ks) => `<div class="lg-grupo"><div class="lg-tit">${esc(tx(clave))}</div><div class="chips">${ks.map(k =>
    `<button class="chip ${k === S.lang ? 'activo' : ''}" data-l="${k}" lang="${k.slice(0, 2)}">${esc(E.idiomas[k])}</button>`).join('')}</div></div>`;
  const pronto = (E.idiomas_pronto || []).length
    ? `<div class="lg-grupo"><div class="lg-tit">${esc(tx('lg_pronto'))}</div><div class="chips">${E.idiomas_pronto.map(n => `<span class="chip pronto" aria-disabled="true">${esc(n)}</span>`).join('')}</div></div>` : '';
  return grupo('lg_peru', g.peru) + pronto + grupo('lg_ext', g.ext);
}
const S = {
  lang: LS.get('lang', idiomaNavegador()), perfil: LS.get('perfil', 'agri'), loc: LS.get('loc', null), ruta: LS.get('ruta', null),
  T: {}, est: null, datos: null, vista: 'inicio', chat: [], hechos: LS.get('hechos', {}), mapa: null, capa: 'fuego', k: 0,
  ha: LS.get('ha', 1), yo: LS.get('yo', { nombre: '', whatsapp: '' }), mias: LS.get('mias', {}), filtro: null, limpiar: [],
};
// Motion (motion.dev, versión para JavaScript sin React). Si no carga o el usuario pidió menos movimiento, la app funciona igual.
const M = window.Motion || null;
const QUIETO = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
const MOVER = !!M && !QUIETO;
const SUAVE = [0.22, 1, 0.36, 1];
const anima = (el, kf, op) => (MOVER && el ? M.animate(el, kf, op) : null);
// Fotos reales de la Cordillera Blanca: van cambiando solas en la bienvenida y en las cabeceras
// Las fotos con mucho cielo (1, 2, 6, 7, 10) van solo en la bienvenida; las de montaña, lago y valle, dentro de la app
const rutaFoto = n => `/img/fotos/ancash_${String(n).padStart(2, '0')}.jpg`;
const LISTAS = { inicio: [1, 7, 6, 2, 10].map(rutaFoto), cuerpo: [11, 4, 14, 3, 16, 9, 12, 17, 5, 13, 8, 15].map(rutaFoto) };
const F = { i: 0, modo: 'inicio' };
const lista = () => LISTAS[F.modo];
function modoFotos(m) {                                   // cambia de juego de fotos con un fundido (también el fondo de la página)
  F.modo = m; F.i = 0;
  document.querySelectorAll('.fotos-fondo').forEach(c => {
    const [a, b] = c.querySelectorAll('.ff'), on = a.classList.contains('activa') ? a : b, off = on === a ? b : a;
    off.style.backgroundImage = `url('${lista()[0]}')`; off.classList.add('activa'); on.classList.remove('activa');
  });
}
const KUSI = n => `/static/kusi/${n}.png`;
const EXP = { bienvenida: 'Kusi_10_Bienvenida', saludo: 'Kusi_01_Saludo', alerta: 'Kusi_05_Alerta', aviso: 'Kusi_13_Aviso',
  empatica: 'Kusi_06_Empatica', celebrando: 'Kusi_08_Celebrando', listo: 'Kusi_15_Listo', pensando: 'Kusi_03_Pensando',
  explicando: 'Kusi_04_Explicando', sin_conexion: 'Kusi_14_Sin_conexion', pronostico: 'Kusi_12_Pronostico', consultando: 'Kusi_11_Consultando',
  atenta: 'Kusi_02_Atenta', despedida: 'Kusi_09_Despedida', sorpresa: 'Kusi_07_Sorpresa' };
const ICONOS = {
  inicio: '<svg viewBox="0 0 24 24"><path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/></svg>',
  mapa: '<svg viewBox="0 0 24 24"><path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/></svg>',
  rutas: '<svg viewBox="0 0 24 24"><path d="M3 20l6-12 4 7 3-4 5 9z"/><circle cx="17" cy="5" r="2"/></svg>',
  pueblos: '<svg viewBox="0 0 24 24"><path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>',
  siembra: '<svg viewBox="0 0 24 24"><path d="M12 21v-9"/><path d="M12 12C12 7 8 5 4 5c0 4 3 7 8 7z"/><path d="M12 14c0-4 3-7 8-7 0 4-3 7-8 7z"/><path d="M6 21h12"/></svg>',
  vender: '<svg viewBox="0 0 24 24"><path d="M3 9l2-5h14l2 5"/><path d="M4 9v11h16V9"/><path d="M3 9h18"/><path d="M9 20v-6h6v6"/></svg>',
  ajustes: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>',
};

// ------------------------------------------------------------------------------------------ iconos (Lucide, ver iconos.js)
function I(nombre, cls = '') {
  const d = ICO[nombre] || ICO['circle'];
  return `<svg class="i ${cls}" viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`;
}

// ------------------------------------------------------------------------------------------ utilidades
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }
function md(s) { return esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\n\n/g, '<br><br>').replace(/\n/g, '<br>'); }
function tx(k, v = {}) { let s = S.T[k] || k; for (const [a, b] of Object.entries(v)) s = s.split('{' + a + '}').join(b); return s; }
async function api(ruta, cuerpo) {
  const r = await fetch(ruta, cuerpo ? { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(cuerpo) } : {});
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw j;
  if (!cuerpo) S.offline = r.headers.get('x-waray-offline') === '1';   // vino del celular (modo sin internet, sw.js)
  return j;
}
// Leer en voz alta (voz del celular). Solo español e inglés: los navegadores no traen voz en quechua ni aymara.
function puedeLeer() { return 'speechSynthesis' in window && ['es', 'en', 'pt', 'fr', 'zh'].includes(S.lang); }
function leer(texto) {
  const s = window.speechSynthesis; s.cancel();
  const limpio = texto.replace(/\p{Extended_Pictographic}|\uFE0F/gu, '').replace(/(?<=\d)\s*–\s*(?=\d)/g, ' a ').replace(/\s*·\s*/g, ', ').replace(/\.(\s*\.)+/g, '.').replace(/\s+/g, ' ');
  const u = new SpeechSynthesisUtterance(limpio), pre = ['en', 'pt', 'fr', 'zh'].includes(S.lang) ? S.lang : 'es';
  u.lang = { en: 'en-US', pt: 'pt-BR', fr: 'fr-FR', zh: 'zh-CN' }[pre] || 'es-PE'; u.rate = 0.92;
  const v = s.getVoices().filter(x => x.lang.toLowerCase().startsWith(pre));
  u.voice = v.find(x => /PE|419|MX|US|BR|FR|CN/i.test(x.lang)) || v[0] || null;
  s.speak(u);
}
function aviso(txt, ms = 3500) {
  const d = document.createElement('div'); d.className = 'toast'; d.innerHTML = txt.startsWith('<svg') ? txt : esc(txt); document.body.appendChild(d);
  setTimeout(() => d.remove(), ms);
}
function cercano(lat, lon, lista) {
  let mejor = null, dmin = 1e9;
  for (const p of lista) {
    const d = Math.hypot(lat - p.lat, (lon - p.lon) * Math.cos(lat * Math.PI / 180));
    if (d < dmin) { dmin = d; mejor = p; }
  }
  return { ...mejor, km: dmin * 111 };
}
// Rectángulo del Perú: el GPS sirve en todo el país (dentro de la Cordillera Blanca con IA a 3 km; fuera, con el pronóstico general)
function enPeru(l) { return l && l.lat >= -18.4 && l.lat <= 0 && l.lon >= -81.4 && l.lon <= -68.6; }
function dentro(l) { const b = S.est.bbox; return l && l.lat >= b[0] && l.lat <= b[2] && l.lon >= b[1] && l.lon <= b[3]; }
function ubicar() {
  return new Promise(res => {
    if (!navigator.geolocation) return res({ error: 'sin_gps' });
    navigator.geolocation.getCurrentPosition(p => res({ lat: p.coords.latitude, lon: p.coords.longitude }),
      e => res({ error: e.code }), { enableHighAccuracy: true, timeout: 12000, maximumAge: 300000 });
  });
}
function fotosHtml() {
  return `<div class="fotos-fondo" aria-hidden="true"><div class="ff activa" style="background-image:url('${lista()[F.i]}')"></div><div class="ff"></div></div>`;
}
function siguienteFoto() {
  const capas = document.querySelectorAll('.fotos-fondo');
  if (!capas.length || document.hidden) return;
  const j = (F.i + 1) % lista().length, img = new Image();
  img.onload = () => {
    F.i = j;
    capas.forEach(c => {
      const [a, b] = c.querySelectorAll('.ff'), on = a.classList.contains('activa') ? a : b, off = on === a ? b : a;
      off.style.backgroundImage = `url('${lista()[j]}')`; off.classList.add('activa'); on.classList.remove('activa');
    });
    new Image().src = lista()[(j + 1) % lista().length];          // deja lista la siguiente
  };
  img.src = lista()[j];
}
setInterval(siguienteFoto, 8000);
// El título puede empezar con un icono (<svg>…): el icono va tal cual y el texto se escapa
function tituloHtml(t) { const m = /^(<svg[\s\S]*?<\/svg>)([\s\S]*)$/.exec(t); return m ? m[1] + esc(m[2]) : esc(t); }
function cab(titulo, sub = '') {
  return `<header class="vista-cab">${fotosHtml()}<div class="cab-top"><img src="/img/waray_blanco_compacto.png" class="logo" alt="WARAY">
      <button class="btn-vidrio" data-idioma>${I('globe')} ${esc(S.est.idiomas[S.lang].split(' ')[0])}</button></div>
    <h2>${tituloHtml(titulo)}</h2>${sub ? `<div class="cab-sub">${esc(sub)}</div>` : ''}</header>`;
}
function enlazarCab(el) { el.querySelectorAll('[data-idioma]').forEach(b => b.onclick = () => hojaIdioma()); }
// Entrada de cada pantalla: lo de arriba aparece en cascada y lo de abajo al hacer scroll
function animarEntrada(raiz) {
  if (!MOVER || !raiz) return;
  const arriba = [...raiz.querySelectorAll('.vista-cab h2, .vista-cab .cab-sub, .hero .pill-ubic, .hero .ahora, .contenido > :not(.revelar)')].slice(0, 9);
  M.animate(arriba, { opacity: [0, 1], y: [18, 0] }, { duration: 0.5, delay: M.stagger(0.06), ease: SUAVE });
  raiz.querySelectorAll('.revelar').forEach(el => {
    M.inView(el, () => {
      if (el.dataset.visto) return; el.dataset.visto = 1;
      M.animate(el, { opacity: [0, 1], y: [26, 0] }, { duration: 0.55, ease: SUAVE });
      const b = el.querySelector('.barra'); if (b) M.animate(b, { scaleX: [0, 1] }, { duration: 0.8, delay: 0.15, ease: SUAVE });
    }, { margin: '0px 0px -6% 0px' });
  });
}
// La foto de la cabecera se mueve más lento que la página y la temperatura se desvanece al bajar (paralaje)
function paralaje(hero) {
  S.limpiar.forEach(f => { try { f(); } catch (e) { /* nada */ } }); S.limpiar = [];
  if (!MOVER || !hero) return;
  const op = { target: hero, offset: ['start start', 'end start'] };
  const fotos = hero.querySelector('.fotos-fondo'), ahora = hero.querySelector('.ahora');
  if (fotos) S.limpiar.push(M.scroll(M.animate(fotos, { y: [0, 90] }, { ease: 'linear' }), op));
  if (ahora) S.limpiar.push(M.scroll(M.animate(ahora, { y: [0, -24], opacity: [1, 0.15] }, { ease: 'linear' }), op));
}
function contar(el, hasta, fmt = v => Math.round(v) + '°') {
  if (!el) return;
  if (!MOVER) { el.textContent = fmt(hasta); return; }
  M.animate(0, hasta, { duration: 0.9, ease: SUAVE, onUpdate: v => { el.textContent = fmt(v); } });
}
const cap1 = x => String(x).charAt(0).toUpperCase() + String(x).slice(1);
const num = v => (Math.round(v * 100) / 100).toString();
function guardar() { LS.set('lang', S.lang); LS.set('perfil', S.perfil); LS.set('loc', S.loc); LS.set('ruta', S.ruta); }
async function cargarTextos() { S.T = await api('/api/textos?lang=' + S.lang); document.documentElement.lang = S.lang.slice(0, 2); }

// ------------------------------------------------------------------------------------------ bienvenida
const G = { estado: 'buscando', lugar: null };          // estado de la ubicación en la bienvenida

async function detectarUbicacion() {
  G.estado = 'buscando'; pintarGps();
  const r = await ubicar();
  if (r.error !== undefined) { G.estado = 'no'; }
  else if (enPeru(r)) { S.loc = { lat: r.lat, lon: r.lon, gps: true }; G.lugar = cercano(r.lat, r.lon, S.est.lugares).nombre; G.estado = 'ok'; }
  else { const p = S.est.pueblos.find(x => x.nombre === 'Huaraz'); S.loc = { lat: p.lat, lon: p.lon, nombre: p.nombre, gps: false }; G.lugar = p.nombre; G.estado = 'lejos'; }
  pintarGps();
  return G.estado;
}
function opcionesLugares() {
  const por = {}; S.est.lugares.forEach(l => (por[l.region] = por[l.region] || []).push(l));
  return Object.entries(por).map(([r, ls]) => `<optgroup label="${esc(r)}">${ls.map(l => `<option>${esc(l.nombre)}</option>`).join('')}</optgroup>`).join('');
}
function pintarGps() {
  const el = $('#gps'); if (!el) return;
  if (G.estado === 'buscando') el.outerHTML = `<div id="gps" class="gps buscando"><span class="giro"></span><span>${esc(tx('buscando'))}<br><small>${esc(tx('gps_permiso'))}</small></span></div>`;
  else if (G.estado === 'ok') el.outerHTML = `<div id="gps" class="gps ok">${I('map-pin')} <span>${tx('gps_ok', { lugar: '<b>' + esc(G.lugar) + '</b>' }).replace(/\*\*/g, '')}</span></div>`;
  else if (G.estado === 'lejos') el.outerHTML = `<div id="gps" class="gps buscando">${I('compass')} <span>${esc(tx('gps_lejos', { lugar: G.lugar }))}</span></div>`;
  else {
    el.outerHTML = `<div id="gps" class="gps no">${I('map-pin')} <span>${esc(tx('gps_no'))}</span>
      <select id="sel-pueblo"><option value="">—</option>${opcionesLugares()}</select></div>`;
    $('#sel-pueblo').onchange = e => {
      const p = S.est.lugares.find(x => x.nombre === e.target.value);
      if (p) { S.loc = { lat: p.lat, lon: p.lon, nombre: p.nombre, gps: false }; }
    };
  }
}
function pintarBienvenida() {
  const sp = $('#splash');
  sp.innerHTML = fotosHtml() + `
    <div class="marca"><picture><source media="(max-width: 1023px)" srcset="/img/waray_blanco_vertical.png"><img src="/img/waray_blanco_horizontal.png" alt="WARAY · Pronóstico y prevención climática"></picture></div>
    <div class="hoja">
      <div class="kusi-dice"><img src="${KUSI(EXP.bienvenida)}" alt="Kusi"><div class="burbuja">${esc(tx('bienvenida'))}</div></div>
      <div id="gps"></div>
      <div class="paso-titulo">${I('globe')} ${esc(tx('elige_idioma'))}</div>
      <div id="idiomas">${chipsIdiomas()}</div>
      <div class="paso-titulo" style="margin-top:12px">${esc(tx('quien'))}</div>
      <div class="perfiles3">${['agri', 'tur', 'mun'].map(p => `
        <button class="perfil3 ${p === S.perfil ? 'activo' : ''}" data-p="${p}">
          <span class="ico">${{ agri: I('wheat'), tur: I('backpack'), mun: I('landmark') }[p]}</span>
          <b>${esc(tx('p_' + p))}</b></button>`).join('')}</div>
      <div class="perfil-desc" id="perfil-desc">${esc(tx('d_' + S.perfil))}</div>
      <button class="btn-oro" id="empezar">${esc(tx('empezar'))}</button>
    </div>`;
  pintarGps();
  if (MOVER && !S.splashAnimado) {
    S.splashAnimado = true;
    M.animate(sp.querySelector('.marca'), { opacity: [0, 1], y: [-30, 0] }, { duration: 0.9, ease: SUAVE });
    M.animate(sp.querySelector('.hoja'), { y: ['100%', '0%'] }, { type: 'spring', bounce: 0.18, duration: 0.8, delay: 0.15 });
    M.animate(sp.querySelectorAll('.perfil3'), { opacity: [0, 1], scale: [0.85, 1] }, { delay: M.stagger(0.08, { startDelay: 0.55 }), type: 'spring', bounce: 0.35 });
  }
  sp.querySelectorAll('[data-l]').forEach(b => b.onclick = async () => { S.lang = b.dataset.l; await cargarTextos(); pintarBienvenida(); });
  sp.querySelectorAll('[data-p]').forEach(b => b.onclick = () => {
    S.perfil = b.dataset.p; sp.querySelectorAll('[data-p]').forEach(x => x.classList.toggle('activo', x === b));
    anima(b, { scale: [0.92, 1.04, 1] }, { duration: 0.35 });
    $('#perfil-desc').textContent = tx('d_' + S.perfil);
  });
  $('#empezar').onclick = async () => {
    if (S.perfil === 'tur' && S.loc && S.loc.gps) S.ruta = null;
    if (!S.loc) {
      if (G.estado === 'buscando') { aviso(tx('buscando')); return; }
      const p = S.est.pueblos.find(x => x.nombre === 'Carhuaz'); S.loc = { lat: p.lat, lon: p.lon, nombre: p.nombre, gps: false };
    }
    LS.set('listo', true); guardar(); sp.hidden = true; modoFotos('cuerpo'); await iniciarApp();
  };
}

// ------------------------------------------------------------------------------------------ app principal
function puntoActual() {
  if (S.perfil === 'tur') {      // el turista ve su ruta si eligió una; si no, el lugar donde está
    const r = S.ruta && S.est.rutas.find(x => x.nombre === S.ruta);
    if (r) return { lat: r.lat, lon: r.lon, nombre: r.nombre, ruta: true };
    return S.loc || { ...S.est.rutas[0], ruta: true };
  }
  return S.loc || { ...S.est.pueblos.find(x => x.nombre === 'Carhuaz'), gps: false };
}
// [vista, texto, ícono]: el agricultor ve Siembra y Vender; el turista, sus rutas; el municipio, pueblos y mercado
function itemsNav() {
  if (S.perfil === 'tur') return [['inicio', 'nav_inicio', 'inicio'], ['mapa', 'nav_mapa', 'mapa'], ['lista', 'nav_rutas', 'rutas'], ['ajustes', 'nav_ajustes', 'ajustes']];
  if (S.perfil === 'mun') return [['inicio', 'nav_inicio', 'inicio'], ['mapa', 'nav_mapa', 'mapa'], ['lista', 'nav_pueblos', 'pueblos'],
    ['vender', 'nav_mercado', 'vender'], ['ajustes', 'nav_ajustes', 'ajustes']];
  return [['inicio', 'nav_inicio', 'inicio'], ['mapa', 'nav_mapa', 'mapa'], ['siembra', 'nav_siembra', 'siembra'],
    ['vender', 'nav_vender', 'vender'], ['ajustes', 'nav_ajustes', 'ajustes']];
}
function lugarNav() {
  return S.perfil === 'tur' ? (S.ruta || (S.loc && S.loc.nombre) || (S.datos && S.datos.lugar) || '') : ((S.loc && S.loc.nombre) || (S.datos && S.datos.lugar) || '');
}
function refrescarNavLugar() { const el = $('#nav-lugar'); if (el) el.textContent = lugarNav(); }
function pintarNav() {
  const items = itemsNav(), nav = $('#nav'); nav.hidden = false;
  nav.style.setProperty('--n', items.length);
  const rol = tx('p_' + S.perfil), ico = { agri: I('wheat'), tur: I('backpack'), mun: I('landmark') }[S.perfil];
  nav.innerHTML = `<img class="nav-logo" src="/img/waray_blanco_compacto.png" alt="WARAY">` + items.map(([v, k, ico]) => `<button data-v="${v}" class="${S.vista === v ? 'activo' : ''}">${ICONOS[ico]}<span>${esc(tx(k))}</span></button>`).join('') +
    `<div class="nav-pie"><button class="nav-perfil" id="nav-perfil"><span class="ico">${ico}</span><span class="tx"><b>${esc(rol)}</b><small id="nav-lugar">${esc(lugarNav())}</small></span></button>
      <button class="nav-idioma" data-idioma>${I('globe')} ${esc(S.est.idiomas[S.lang])}</button></div>`;
  nav.querySelectorAll('button[data-v]').forEach(b => b.onclick = () => irA(b.dataset.v));
  $('#nav-perfil').onclick = () => irA('ajustes');
  enlazarCab(nav);
  anima(nav.querySelector('.activo svg'), { scale: [0.7, 1.15, 1] }, { duration: 0.4 });
}
const VISTAS = ['inicio', 'mapa', 'lista', 'siembra', 'vender', 'ajustes'];
async function irA(v) {
  if (!itemsNav().some(x => x[0] === v)) v = 'inicio';
  S.vista = v; pintarNav(); document.body.classList.toggle('en-mapa', v === 'mapa');
  for (const id of VISTAS) $('#v-' + id).hidden = id !== v;
  if (v !== 'inicio') paralaje(null);
  window.scrollTo(0, 0);
  if (v === 'inicio') await pintarInicio();
  if (v === 'mapa') { S.revelar = true; await pintarMapa(); }
  if (v === 'lista') await pintarLista();
  if (v === 'siembra') await pintarSiembra();
  if (v === 'vender') await pintarVender();
  if (v === 'ajustes') pintarAjustes();
  animarEntrada($('#v-' + v));
}
async function iniciarApp() {
  $('#principal').hidden = false; $('#kusi-fab').hidden = false;
  $('#kusi-fab').onclick = abrirChat;
  await irA('inicio');
}
function cargando(el) { el.innerHTML = `<div class="cargando"><img src="${KUSI(EXP.pronostico)}" alt=""><span>${esc(tx('cargando'))}</span></div>`; }
function avisoFuente() {
  if (S.offline) return `<div class="aviso">${I('wifi-off')} ${esc(tx('aviso_offline'))}</div>`;
  if (S.perfil !== 'tur' && S.datos && S.datos.general) return `<div class="aviso">${I('earth')} ${esc(tx('nota_general'))}</div>`;
  if (S.est.fuente === 'demo') return `<div class="aviso">${I('wifi-off')} ${esc(tx('aviso_demo', { fecha: S.est.desde.slice(0, 10) }))}</div>`;
  if (S.est.fuente === 'historico') return `<div class="aviso">${I('history')} ${esc(tx('aviso_hist', { fecha: S.est.desde.slice(0, 10) }))}</div>`;
  return '';
}

function heroHtml(d) {
  const tur = S.perfil === 'tur';
  const lugar = tur && S.ruta ? `${I('backpack')} <span>${esc(d.lugar)} · ${I('mountain')} ${d.altitud} m</span> ▾`
    : `${I('map-pin')} <span>${tx('gps_ok', { lugar: esc(d.lugar) }).replace(/\*\*/g, '')} · ${I('mountain')} ${d.altitud} m</span> ▾`;
  return `<header class="hero">${fotosHtml()}
      <div class="hero-top"><img class="logo" src="/img/waray_blanco_compacto.png" alt="WARAY">
        <button class="btn-vidrio" id="btn-idioma">${I('globe')} ${esc(S.est.idiomas[S.lang].split(' ')[0])}</button></div>
      <button class="btn-vidrio pill-ubic" id="btn-ubic">${lugar}</button>
      <div class="ahora"><div class="temp" id="temp-ahora">${d.ahora.T}°</div>
        <div class="info"><div>${d.ahora.noche ? I('moon') : I('sun')} ${esc(tx('ahora'))} · ${esc(d.ahora.hora)}</div>
          <div class="mini"><span>${I('droplets')} ${d.ahora.HR} %</span><span>${I('wind')} ${d.ahora.viento} km/h</span></div></div></div>
    </header>`;
}
async function pintarInicio() {
  const el = $('#v-inicio'); cargando(el);
  if (S.perfil === 'mun') return pintarInicioMunicipio(el);
  const p = puntoActual();
  let d;
  try { d = await api(`/api/punto?lat=${p.lat}&lon=${p.lon}&perfil=${S.perfil}&lang=${S.lang}` + (p.nombre ? '&nombre=' + encodeURIComponent(p.nombre) : '')); }
  catch (e) { el.innerHTML = `<div class="cargando">${esc(e.mensaje || e.error || 'Error')}</div>`; return; }
  S.datos = d; refrescarNavLugar();
  const a = d.alerta;
  const hoy = new Date().toISOString().slice(0, 10);
  el.innerHTML = heroHtml(d) + `<div class="contenido">
    ${avisoFuente()}
    <div class="fila-ap">${a ? `<div class="alerta" style="background:linear-gradient(135deg, ${a.color}, ${a.color}dd)"><div class="ico">${I(a.icono)}</div>
      <div><div class="tit"><i></i>${esc(tx('tus_alertas'))}</div><div class="txt">${esc(a.texto)}</div><div class="det">${esc(a.detalle)}</div>
      <div class="acciones">${puedeLeer() ? `<button class="acc" id="btn-leer">${I('volume-2')} ${esc(tx('escuchar'))}</button>` : ''}
        <a class="acc" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(d.compartir)}">${I('send')} ${esc(tx('avisar'))}</a></div></div></div>` : ''}
    <div class="plan"><img src="${KUSI(EXP[d.kusi.exp] || EXP.pronostico)}" alt="Kusi">
      <div style="flex:1"><div class="t">${esc(d.kusi.saludo)} ${esc(d.kusi.titulo)}</div>
      <ul>${d.kusi.plan.map((x, i) => { const id = hoy + x.texto; return `<li data-id="${esc(id)}" class="${S.hechos[id] ? 'hecho' : ''}"><span class="ck">${I('check')}</span><span>${I(x.icono)} ${esc(x.texto)}</span></li>`; }).join('')}</ul></div></div></div>
    ${S.perfil === 'tur' ? '<div id="rutas-cerca"></div><div id="plan-tur"></div>' : ''}${S.perfil === 'agri' ? '<div id="rep-campo"></div>' : ''}
    <div class="seccion-t">${I('bell')} ${esc(tx('tus_alertas'))}</div>
    <div class="tiles">${d.tarjetas.map((c, i) => `<button class="tile revelar" data-i="${i}" style="--c:${c.color};animation-delay:${i * 60}ms">
        <span class="mas">${esc(tx('que_hacer'))}</span><span class="ico">${I(c.icono)}</span><span class="nom">${esc(c.titulo)}</span>
        <span class="grande">${esc(c.grande)}</span><span class="ver">${esc(c.veredicto)}</span><span class="cuando">${esc(c.cuando)}</span></button>`).join('')}</div>
    <div class="seccion-t">${I('clock')} ${esc(tx('prox_horas'))}</div>
    <div class="horas revelar">${d.horas.map(h => `<div class="hora ${h.noche ? 'noche' : ''}"><div class="h">${esc(h.hora)}</div>
        <div class="e">${h.noche ? I('moon') : I('sun')}</div><div class="t">${h.T}°</div>
        <div class="m">${h.helada ? I('snowflake') : ''}${h.viento ? I('wind') : ''}${h.fuego ? `<span class="f" style="background:${h.fuego}">${I('flame')}</span>` : ''}</div></div>`).join('')}</div>
    <a class="btn-wsp" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(d.compartir)}">${I('send')} ${esc(tx('compartir'))}</a>
    ${!['es', 'en'].includes(S.lang) ? `<div class="nota">${I('globe')} ${esc(tx('beta'))}</div>` : ''}
    <div class="nota">${esc(tx('fuente'))}</div>
  </div>`;
  $('#btn-idioma').onclick = () => hojaIdioma();
  $('#btn-ubic').onclick = () => hojaUbicacion();
  el.querySelectorAll('.tile').forEach(b => b.onclick = () => hojaDetalle(d.tarjetas[+b.dataset.i]));
  if ($('#btn-leer')) $('#btn-leer').onclick = () => leer([a.texto, a.detalle, ...d.kusi.plan.map(x => x.texto).filter(x => x !== a.texto).slice(0, 2)].join('. '));
  el.querySelectorAll('.plan li').forEach(li => li.onclick = () => {
    const id = li.dataset.id; S.hechos[id] = !S.hechos[id]; LS.set('hechos', S.hechos); li.classList.toggle('hecho', !!S.hechos[id]);
    anima(li.querySelector('.ck'), { scale: [0.5, 1.25, 1] }, { duration: 0.35 });
  });
  if (S.perfil === 'tur') { cargarRutasCerca(); cargarPlanTur(d); }
  if (S.perfil === 'agri') pintarReporteCampo({ lat: d.lat, lon: d.lon });
  contar($('#temp-ahora'), d.ahora.T);
  paralaje(el.querySelector('.hero'));
  actualizarKusi(d.kusi.exp, d.alertas.filter(x => x.g >= 2).length, d.kusi.plan[0] ? d.kusi.plan[0].texto : d.kusi.titulo);
}
// ------------------------------------------------------------------------------------------ plan del turista
async function cargarRutasCerca() {
  const caja = $('#rutas-cerca'); if (!caja) return;
  const ref = S.loc || puntoActual();
  let rs;
  try { rs = await api(`/api/rutas?lang=${S.lang}&lat=${ref.lat}&lon=${ref.lon}&n=6`); } catch (e) { return; }
  const ico = r => r.capital ? I('landmark') : I('backpack');
  caja.innerHTML = `<div class="seccion-t">${I('compass')} ${esc(tx('tu_rutas_cerca'))}</div><div class="cerca-fila">
    <button class="cerca ${S.ruta ? '' : 'activo'}" data-ruta=""><span class="c-ico">${I('map-pin')}</span><b class="c-n">${esc(tx('tu_mi_ubic'))}</b>
      <span class="c-s">${esc((S.loc && S.loc.nombre) || tx('tu_aqui'))}</span></button>
    ${rs.map(r => `<button class="cerca ${S.ruta === r.nombre ? 'activo' : ''}" data-ruta="${esc(r.nombre)}"><span class="c-ico">${ico(r)}</span>
      <b class="c-n">${esc(r.nombre.replace('Plaza de Armas de ', ''))}</b>
      <span class="c-s">${esc(tx('tu_km', { km: r.km }))}${r.capital ? ' · ' + esc(tx('tu_plaza')) : ''}</span>
      <span class="etq" style="background:${r.color}">${esc(r.veredicto)}</span></button>`).join('')}</div>`;
  caja.querySelectorAll('[data-ruta]').forEach(b => b.onclick = () => { S.ruta = b.dataset.ruta || null; S.verPlan = true; guardar(); irA('inicio'); });
  const act = caja.querySelector('.cerca.activo'); if (act) act.scrollIntoView({ inline: 'center', block: 'nearest' });
  if (S.verPlan) { S.verPlan = false; setTimeout(() => caja.scrollIntoView({ behavior: 'smooth', block: 'start' }), 250); }   // al elegir un lugar, baja a sus recomendaciones
}
async function cargarPlanTur(d) {
  const caja = $('#plan-tur'); if (!caja) return;
  const ruta = S.ruta ? d.lugar : '';
  caja.innerHTML = `<div class="cargando"><span class="giro"></span></div>`;
  let pl;
  try { pl = await api(`/api/turismo?ruta=${encodeURIComponent(ruta)}&lang=${S.lang}&lat=${d.lat}&lon=${d.lon}&nombre=${encodeURIComponent(d.lugar)}`); } catch (e) { caja.innerHTML = ''; return; }
  let k = Math.max(0, pl.dias.findIndex(d => d.mejor));
  const pinta = () => {
    const d = pl.dias[k];
    caja.innerHTML = `<div class="seccion-t">${I('backpack')} ${esc(tx('tu_titulo'))} <small class="sub-t">${esc(tx('ruta_info', { alt: String(pl.alt).replace(/\B(?=(\d{3})+$)/g, ' '), h: pl.horas }))}</small></div>
      ${pl.sin_red ? `<div class="aviso">${I('wifi-off')} ${esc(pl.sin_red)}</div>` : ''}
      ${pl.dias.length ? `<div class="dias-chips">${pl.dias.map((x, i) => `<button class="dia-chip ${i === k ? 'activo' : ''}" data-k="${i}">
        ${x.mejor ? `<span class="mejor">${I('star')} ${esc(tx('tu_mejor_dia'))}</span>` : ''}<b>${esc(x.etq)}</b><span class="chip-ico">${x.chip.map(n => I(n)).join('')}</span></button>`).join('')}</div>
      <div class="pt-grid">
        <div class="pt-card"><h4>${I('mountain-snow')} ${esc(tx('tu_nevado'))}</h4>
          ${d.nevado ? `<div class="pt-fuerte"><i style="background:${d.nevado.color}"></i>${esc(d.nevado.texto)}</div>${d.nevado.hora ? `<div class="pt-s">${esc(d.nevado.hora)}</div>` : ''}` : ''}
          ${d.fotos.length ? `<div class="pt-sub">${I('camera')} ${esc(tx('tu_fotos'))}</div>${d.fotos.map(f => `<div class="pt-s">${esc(f)}</div>`).join('')}` : ''}</div>
        <div class="pt-card"><h4>${I('cloud-rain')} ${esc(tx('tu_lluvia'))}</h4>
          <div class="pt-fuerte"><i style="background:${d.lluvia.nivel === 'no' ? '#2e7d32' : d.lluvia.nivel === 'posible' ? '#f9a825' : '#1565c0'}"></i>${esc(d.lluvia.texto)}</div>
          ${d.lluvia.mm ? `<div class="pt-s">≈ ${d.lluvia.mm} mm</div>` : ''}</div>
        <div class="pt-card pt-ancho"><h4>${I('alarm-clock')} ${esc(tx('tu_regreso'))}</h4>
          <div class="pt-fuerte">${esc(d.regreso.texto)}</div>${d.regreso.detalles.map(x => `<div class="pt-s">${esc(x)}</div>`).join('')}</div></div>` : ''}
      <div class="pt-card"><h4>${I('backpack')} ${esc(tx('tu_llevar'))}</h4>
        <ul class="pt-lista">${(d ? d.llevar : []).map(x => `<li><span>${I(x.icono)}</span>${esc(x.texto)}</li>`).join('')}</ul>
        ${d && d.uv ? `<div class="pt-aviso">${I('sun')} ${esc(d.uv)}</div>` : ''}${pl.altura ? `<div class="pt-aviso">${I('mountain')} ${esc(pl.altura)}</div>` : ''}</div>
      <div class="pt-card"><h4>${I('utensils')} ${esc(tx('tu_comer'))}</h4>
        <div class="pt-fuerte">${esc(pl.comer.resumen)}</div>
        <div class="pt-s">${I('soup')} ${esc(pl.comer.antes)}</div><div class="pt-s">${I('nut')} ${esc(pl.comer.durante)}</div><div class="pt-s">${I('cooking-pot')} ${esc(pl.comer.despues)}</div>
        <div class="pt-nota">${esc(pl.comer.med)}</div></div>
      <div class="pt-card pt-emerg"><h4>${I('life-buoy')} ${esc(tx('tu_emerg'))}</h4>
        <div class="pt-nums">${pl.emergencia.lista.map(n => `<a href="tel:${n.n}"><b>${n.n}</b><span>${esc(n.t)}</span></a>`).join('')}</div>
        <button class="btn-oro" id="pt-sos">${esc(tx('tu_emerg_btn'))}</button></div>
      <div class="nota">${esc(pl.nota)}</div>`;
    caja.querySelectorAll('.dia-chip').forEach(b => b.onclick = () => { k = +b.dataset.k; pinta(); });
    $('#pt-sos', caja).onclick = async () => {
      aviso(tx('buscando'));
      const r = await ubicar();
      if (r.error !== undefined) { aviso(tx('tu_emerg_gps')); return; }
      const msg = tx('tu_emerg_msg', { ruta: pl.ruta, mapa: `https://maps.google.com/?q=${r.lat.toFixed(5)},${r.lon.toFixed(5)}` });
      window.open('https://wa.me/?text=' + encodeURIComponent(msg), '_blank', 'noopener');
    };
  };
  pinta();
  anima(caja, { opacity: [0, 1], y: [10, 0] }, { duration: 0.35 });
}
async function pintarInicioMunicipio(el) {
  const d = await api('/api/pueblos?lang=' + S.lang + qLoc());
  const donde = (S.loc && S.loc.gps) ? (d.lugar || tx('tu_mi_ubic')) : ((S.loc && S.loc.nombre) || d.lugar || '');
  el.innerHTML = `<header class="hero">${fotosHtml()}<div class="hero-top"><img class="logo" src="/img/waray_blanco_compacto.png" alt="WARAY">
      <button class="btn-vidrio" id="btn-idioma">${I('globe')} ${esc(S.est.idiomas[S.lang].split(' ')[0])}</button></div>
      <button class="btn-vidrio pill-ubic" id="btn-ubic">${I('map-pin')} <span>${esc(donde)}</span> ▾</button>
      <h2 style="color:#fff;margin:14px 0 4px;font-size:1.7rem">${esc(tx('mu_distritos'))}</h2>
      <div style="font-weight:600;opacity:.95">${esc(d.general ? tx('mu_cercanos', { n: d.n }) : tx('mu_n_distritos', { n: d.n }))} · ${esc(S.est.desde)} – ${esc(S.est.hasta)}</div></header>
    <div class="contenido">${d.general ? `<div class="aviso">${I('earth')} ${esc(tx('mu_general'))}</div>` : ''}${avisoFuente()}
      <div class="contadores">
        <div class="contador" style="background:linear-gradient(135deg,#1565c0,#42a5f5)"><b>${d.n_helada}</b><span>${I('snowflake')} ${esc(tx('m_helada'))}</span></div>
        <div class="contador" style="background:linear-gradient(135deg,#6a1b9a,#c62828)"><b>${d.n_fuego}</b><span>${I('flame')} ${esc(tx('m_fuego'))}</span></div></div>
      <div class="fila-botones">
        <button class="btn-oro" id="mu-aviso">${I('megaphone')} ${esc(tx('mu_aviso'))}</button>
        <a class="btn-linea" target="_blank" rel="noopener" href="/api/boletin.pdf?lang=${S.lang}${qLoc()}">${I('file-text')} ${esc(tx('mu_boletin'))}</a>
        <a class="btn-linea" href="/api/municipio.xlsx?lang=${S.lang}${qLoc()}" download>${I('chart-column')} ${esc(tx('mu_excel'))}</a></div>
      <div id="mu-campo"></div>
      <div class="seccion-t">${I('landmark')} ${esc(tx('m_titulo'))}</div>
      ${filasPueblos(d.filas.slice(0, 8))}
      <button class="btn-linea" id="mu-todos">${esc(tx('mu_distritos'))} (${d.n}) ›</button>
      <a class="btn-wsp" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(d.compartir)}">${I('send')} ${esc(tx('compartir'))}</a></div>`;
  $('#btn-idioma').onclick = () => hojaIdioma();
  $('#btn-ubic').onclick = () => hojaUbicacion();
  $('#mu-aviso').onclick = () => hojaAviso();
  $('#mu-todos').onclick = () => irA('lista');
  enlazarFilasPueblos(el);
  api('/api/reportes').then(r => {
    if (r.total && $('#mu-campo')) {
      $('#mu-campo').innerHTML = `<button class="rep-resumen" id="mu-rep">${I('wheat')} ${esc(tx('mu_rep_total', { n: r.total, c: r.coincide }))} ›</button>`;
      $('#mu-rep').onclick = () => { S.tabMun = 'campo'; irA('lista'); };
    }
  }).catch(() => {});
  actualizarKusi(d.n_fuego + d.n_helada ? 'alerta' : 'celebrando', d.n_helada + d.n_fuego, `${d.n_helada} ${tx('m_helada')} · ${d.n_fuego} ${tx('m_fuego')}`);
}
// parámetros de ubicación para el municipio: todo (tabla, aviso, PDF, Excel) sale de donde está la persona
const qLoc = () => S.loc ? `&lat=${S.loc.lat}&lon=${S.loc.lon}` : '';
function filasPueblos(filas) {
  return '<div class="filas">' + filas.map(f => `<button class="fila revelar" data-la="${f.lat}" data-lo="${f.lon}" data-n="${esc(f.nombre)}"><div><div class="n">${f.tu ? I('map-pin') + ' ' : ''}${esc(f.nombre)}${f.tu ? ` <small class="sub">· ${esc(tx('mu_tu'))}</small>` : ''}</div>
      <div class="s">${I('thermometer')} ${f.tmin ?? '—'} °C · ${I('mountain')} ${f.alt} m${f.km != null ? ' · ' + esc(tx('mu_km', { km: f.km })) : ''}${f.evitar ? ' · ' + I('ban') + I('flame') + ' ' + esc(f.evitar) : ''}</div><div class="s sub">${esc(f.prov || '')}</div></div>
      <div class="d"><span class="etq" style="background:${f.helada_color}">${I('snowflake')} ${esc(f.helada)}</span>
      <span class="etq" style="background:${f.fuego_color}">${I('flame')} ${esc(f.fuego)}</span></div></button>`).join('') + '</div>';
}
function enlazarFilasPueblos(el) {
  el.querySelectorAll('.fila[data-la]').forEach(b => b.onclick = async () => {
    S.loc = { lat: +b.dataset.la, lon: +b.dataset.lo, nombre: b.dataset.n, gps: false };
    if (S.perfil === 'mun') S.perfil = 'agri';
    guardar(); await irA('inicio');
  });
}
// Aviso listo: elige tema y umbral y WARAY arma el mensaje para WhatsApp y el guion para radio o altavoz
function hojaAviso() {
  let tema = 'helada', umbral = 0;
  const h = abrirHoja(`<div class="asa"></div><div class="cuerpo"><button class="cerrar">${I('x')}</button><h3>${I('megaphone')} ${esc(tx('av_titulo'))}</h3>
    <div class="paso">${esc(tx('av_tema'))}</div>
    <div class="chips" id="av-tema"><button class="chip activo" data-t="helada">${I('snowflake')} ${esc(tx('av_helada'))}</button><button class="chip" data-t="quema">${I('flame')} ${esc(tx('av_quema'))}</button></div>
    <div id="av-umbral"><div class="paso">${esc(tx('av_umbral'))}</div>
      <div class="stepper"><button data-u="-1">−</button><div class="val"><b id="av-u">0</b><small>°C</small></div><button data-u="1">+</button></div></div>
    <div id="av-res"></div></div>`);
  const copiar = async txt => {
    try { await navigator.clipboard.writeText(txt); }
    catch (e) { const a = document.createElement('textarea'); a.value = txt; document.body.appendChild(a); a.select(); document.execCommand('copy'); a.remove(); }
    aviso(I('check') + ' ' + tx('av_copiado'));
  };
  let seq = 0;
  const cargar = async () => {
    $('#av-umbral', h).hidden = tema !== 'helada'; $('#av-u', h).textContent = umbral;
    const mi = ++seq;
    const r = await api(`/api/aviso?tema=${tema}&umbral=${umbral}&lang=${S.lang}${qLoc()}`);
    if (mi !== seq) return;          // llegó una respuesta más nueva: ignora esta
    $('#av-res', h).innerHTML = !r.distritos.length ? `<div class="aviso">${esc(tx('av_ninguno'))}</div>` : `
      <div class="paso">${esc(tx('av_distritos'))} (${r.distritos.length})</div>
      <div class="chips chips-chicos">${r.distritos.slice(0, 30).map(n => `<span class="chip">${esc(n)}</span>`).join('')}</div>
      <div class="paso">${I('message-circle')} ${esc(tx('av_whatsapp'))}</div><textarea id="av-wsp" rows="6">${esc(r.whatsapp)}</textarea>
      <div class="fila-botones dos"><button class="btn-linea" id="av-cp1">${esc(tx('av_copiar'))}</button>
        <a class="btn-wsp" id="av-enviar" target="_blank" rel="noopener" href="#">${I('send')} ${esc(tx('compartir'))}</a></div>
      <div class="paso">${I('radio')} ${esc(tx('av_radio'))}</div><textarea id="av-radio" rows="5">${esc(r.radio)}</textarea>
      <button class="btn-linea" id="av-cp2">${esc(tx('av_copiar'))}</button>`;
    if (r.distritos.length) {
      $('#av-cp1', h).onclick = () => copiar($('#av-wsp', h).value);
      $('#av-cp2', h).onclick = () => copiar($('#av-radio', h).value);
      $('#av-enviar', h).onclick = e => { e.currentTarget.href = 'https://wa.me/?text=' + encodeURIComponent($('#av-wsp', h).value); };
    }
  };
  h.querySelectorAll('[data-t]').forEach(b => b.onclick = () => { tema = b.dataset.t; h.querySelectorAll('[data-t]').forEach(x => x.classList.toggle('activo', x === b)); cargar(); });
  h.querySelectorAll('[data-u]').forEach(b => b.onclick = () => { umbral = Math.max(-15, Math.min(10, umbral + +b.dataset.u)); cargar(); });
  cargar();
}
// "¿Cómo amaneció hoy?": el agricultor avisa de forma anónima si heló. Sirve para medir el pronóstico con datos reales.
function pintarReporteCampo(p) {
  const caja = $('#rep-campo'); if (!caja) return;
  const hoy = new Date().toISOString().slice(0, 10);
  if (LS.get('rep_fecha', '') === hoy || new Date().getHours() >= 15) { caja.innerHTML = ''; return; }
  caja.innerHTML = `<div class="rep-card"><div class="t">${I('sunrise')} ${esc(tx('rep_titulo'))}</div>
    <div class="rep-bot"><button class="btn-oro" data-h="1">${I('snowflake')} ${esc(tx('rep_si'))}</button><button class="btn-oro azul" data-h="0">${I('sun')} ${esc(tx('rep_no'))}</button></div>
    <div class="ayuda">${esc(tx('rep_sub'))}</div></div>`;
  let cid = LS.get('cid', '');
  if (!cid) { cid = crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2) + Date.now(); LS.set('cid', cid); }
  caja.querySelectorAll('[data-h]').forEach(b => b.onclick = async () => {
    try {
      const r = await api('/api/reportes', { lat: p.lat, lon: p.lon, helo: b.dataset.h === '1', cliente: cid, lang: S.lang });
      aviso(r.mensaje); LS.set('rep_fecha', hoy); caja.innerHTML = '';
    } catch (e) { aviso(e.error || 'Error'); }
  });
}
async function pintarLista() {
  const el = $('#v-lista'); cargando(el);
  if (S.perfil === 'tur') {
    const ref = S.loc;
    const rs = await api('/api/rutas?lang=' + S.lang + (ref ? `&lat=${ref.lat}&lon=${ref.lon}&n=16` : '&n=15'));
    let regAnt = null;
    el.innerHTML = cab(I('mountain-snow') + ' ' + tx('todas_rutas')) + `
      <div class="contenido"><div class="filas">${rs.map(r => { const cab = !ref && r.region !== regAnt ? `<div class="region">${esc(r.region === 'Cordillera Blanca' ? tx('rutas_region_cb') : r.region)}</div>` : ''; regAnt = r.region; return cab + `<button class="fila revelar" data-r="${esc(r.nombre)}"><div><div class="n">${r.capital ? I('landmark') : I('backpack')} ${esc(r.nombre)}</div>
        <div class="s">${I('clock')} ${esc(tx('mejor_hora'))}: ${esc(r.mejor)} · ${I('thermometer-snowflake')} ${r.sens} °C · ${I('wind')} ${r.viento} km/h</div><div class="s">${esc(r.cuando)}${ref && r.region ? ' · ' + esc(r.region === 'Cordillera Blanca' ? tx('rutas_region_cb') : r.region) : ''}${r.km != null ? ' · ' + esc(tx('tu_km', { km: r.km })) : ''}</div></div>
        <div class="d"><span class="etq" style="background:${r.color}">${esc(r.veredicto)}</span></div></button>`; }).join('')}</div></div>`;
    el.querySelectorAll('[data-r]').forEach(b => b.onclick = async () => { S.ruta = b.dataset.r; guardar(); await irA('inicio'); });
    enlazarCab(el);
  } else {
    await pintarListaMun(el);
  }
}
async function pintarListaMun(el) {
  const tab = S.tabMun || 'dist';
  const tabs = [['dist', 'mu_distritos', I('map-pin')], ['hist', 'mu_historial', I('chart-line')], ['campo', 'mu_campo', I('wheat')]];
  el.innerHTML = cab(I('map-pin') + ' ' + tx('mu_distritos')) + `<div class="contenido"><div class="chips fila-chips">${tabs.map(([k, t, i]) => `<button class="chip ${k === tab ? 'activo' : ''}" data-tab="${k}">${i} ${esc(tx(t))}</button>`).join('')}</div><div id="mu-cuerpo"></div></div>`;
  enlazarCab(el);
  el.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => { S.tabMun = b.dataset.tab; pintarListaMun(el); });
  const cuerpo = $('#mu-cuerpo', el); cargando(cuerpo);
  if (tab === 'dist') {
    const d = await api('/api/pueblos?lang=' + S.lang + qLoc());
    let filtro = 'todos', q = '';
    const norm = x => x.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
    cuerpo.innerHTML = `<input class="buscador" id="mu-q" type="search" autocomplete="off" placeholder="${esc(tx('mu_buscar'))}">
      <div class="chips fila-chips" id="mu-filtros"><button class="chip activo" data-f="todos">${esc(tx('mu_filtro_todos'))}</button>
        <button class="chip" data-f="hel">${I('snowflake')} ${esc(tx('mu_filtro_helada'))}</button><button class="chip" data-f="fue">${I('flame')} ${esc(tx('mu_filtro_fuego'))}</button></div><div id="mu-filas"></div>`;
    const pinta = () => {
      const fs = d.filas.filter(f => (filtro === 'todos' || (filtro === 'hel' ? f.niv_h >= 2 : f.niv_f >= 2)) && (!q || norm(f.nombre + ' ' + f.prov).includes(q)));
      $('#mu-filas', cuerpo).innerHTML = fs.length ? filasPueblos(fs) : `<div class="ayuda">${esc(tx('sin_resultados'))}</div>`;
      enlazarFilasPueblos(cuerpo);
    };
    $('#mu-q', cuerpo).oninput = e => { q = norm(e.target.value.trim()); pinta(); };
    cuerpo.querySelectorAll('[data-f]').forEach(b => b.onclick = () => { filtro = b.dataset.f; cuerpo.querySelectorAll('[data-f]').forEach(x => x.classList.toggle('activo', x === b)); pinta(); });
    pinta();
  } else if (tab === 'hist') {
    const h = await api('/api/historial?dias=30');
    cuerpo.innerHTML = !h.dias ? `<div class="aviso">${esc(tx('mu_hist_vacio'))}</div>` : `<div class="seccion-t">${esc(tx('mu_hist_titulo'))} <small class="sub-t">${esc(tx('mu_hist_dias', { n: h.dias }))}</small></div>
      <div class="filas">${h.filas.map(f => `<div class="fila"><div><div class="n">${esc(f.distrito)}</div>${f.tmin_min != null ? `<div class="s">${I('thermometer')} ${f.tmin_min.toFixed(1)} °C</div>` : ''}</div>
        <div class="d"><span class="etq" style="background:#1565c0">${I('snowflake')} ${f.helada} ${esc(tx('mu_hist_helada'))}</span><span class="etq" style="background:#c62828">${I('flame')} ${f.fuego} ${esc(tx('mu_hist_fuego'))}</span></div></div>`).join('')}</div>`;
  } else {
    const r = await api('/api/reportes');
    cuerpo.innerHTML = !r.total ? `<div class="aviso">${esc(tx('mu_rep_vacio'))}</div>` : `<div class="seccion-t">${esc(tx('mu_rep_titulo'))} <small class="sub-t">${esc(tx('mu_rep_sub'))}</small></div>
      <div class="aviso">${esc(tx('mu_rep_total', { n: r.total, c: r.coincide }))}</div>
      <div class="filas">${r.filas.map(f => `<div class="fila"><div><div class="n">${esc(f.distrito)}</div><div class="s">${esc(f.fecha)} · ${esc(tx('mu_rep_fila', { si: f.si, no: f.no }))}</div>
        ${f.pron ? `<div class="s">${esc(tx('mu_rep_pron', { n: f.pron }))}${f.tmin != null ? ` (${f.tmin.toFixed(1)} °C)` : ''}</div>` : ''}</div>
        ${f.coincide === null ? '' : `<div class="d"><span class="etq" style="background:${f.coincide ? '#2e7d32' : '#ef6c00'}">${esc(tx(f.coincide ? 'mu_rep_coincide' : 'mu_rep_difiere'))}</span></div>`}</div>`).join('')}</div>`;
  }
}


// ------------------------------------------------------------------------------------------ mapa
async function pintarMapa() {
  const meta = await api('/api/mapa_meta?lang=' + S.lang);
  let p = puntoActual();
  // El mapa de 3 km solo cubre la Cordillera Blanca: si estás en otra parte del Perú, se centra ahí y no marca tu punto
  const fuera = !dentro(p);
  if (fuera && S.perfil !== 'tur') { const b = S.est.bbox; p = { lat: (b[0] + b[2]) / 2, lon: (b[1] + b[3]) / 2 }; if (!S.avisoMapa) { aviso(tx('mapa_solo_cb')); S.avisoMapa = true; } }
  if (!S.mapa) {
    S.mapa = L.map('mapa', { zoomControl: false, attributionControl: true }).setView([p.lat, p.lon], 10);
    if (matchMedia('(min-width: 1024px)').matches) L.control.zoom({ position: 'topright' }).addTo(S.mapa);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 15, attribution: '© OpenStreetMap' }).addTo(S.mapa);
    S.capaGfs = L.imageOverlay('', meta.bounds, { opacity: .85, className: 'pixelado capa-27km' }).addTo(S.mapa);
    S.capaImg = L.imageOverlay('', meta.bounds, { opacity: .78, className: 'pixelado capa-3km' }).addTo(S.mapa);
    const lista = S.perfil === 'tur' ? S.est.rutas.filter(r => !r.capital) : meta.pueblos;
    lista.forEach(x => L.circleMarker([x.lat, x.lon], { radius: 4, color: '#063653', weight: 2, fillColor: '#fff', fillOpacity: 1 })
      .bindTooltip(x.nombre, { permanent: true, direction: 'right', className: 'pueblo', offset: [6, 0] }).addTo(S.mapa));
    S.yo = L.marker([p.lat, p.lon], { icon: L.divIcon({ className: '', html: '<div class="yo-mapa"></div>', iconSize: [22, 22] }) }).addTo(S.mapa);
  } else {
    S.yo.setLatLng([p.lat, p.lon]); S.mapa.setView([p.lat, p.lon], S.mapa.getZoom());
  }
  S.yo.setOpacity(fuera && S.perfil !== 'tur' ? 0 : 1);
  setTimeout(() => S.mapa.invalidateSize(), 50);
  const capas = [['fuego', 'map_fuego'], ['helada', 'map_helada'], ['viento', 'map_viento']];
  $('#mapa-capas').innerHTML = capas.map(([c, k]) => `<button class="chip ${S.capa === c ? 'activo' : ''}" data-c="${c}">${esc(tx(k))}</button>`).join('');
  $('#mapa-capas').querySelectorAll('button').forEach(b => b.onclick = () => { S.capa = b.dataset.c; S.k = 0; pintarMapa(); });
  const etiquetas = S.capa === 'helada' ? meta.noches : meta.horas;
  if (S.capa !== 'helada' && S.k === 0 && S.datos) S.k = Math.min(etiquetas.length - 1, 23);     // por defecto, la tarde de mañana
  S.k = Math.min(S.k, etiquetas.length - 1);
  const leyenda = S.capa === 'fuego' ? ['#2e7d32', '#f9a825', '#ef6c00', '#c62828', '#6a1b9a']
    : S.capa === 'helada' ? ['#0d47a1', '#64b5f6', '#e3f2fd', '#fff3e0'] : ['#e8f5e9', '#81c784', '#fbc02d', '#d84315'];
  const caja = $('#mapa-tiempo');
  caja.innerHTML = `<div class="lbl"><span>${esc(tx(S.capa === 'helada' ? 'map_noche' : 'map_hora'))}</span><span id="k-lbl">${esc(etiquetas[S.k])}</span></div>
    <input type="range" min="0" max="${etiquetas.length - 1}" value="${S.k}" id="k-rng">
    <div class="leyenda">${leyenda.map(c => `<span style="flex:1;background:${c}"></span>`).join('')}</div>`;
  const pon = () => { S.capaImg.setUrl(`/api/mapa.png?capa=${S.capa}&k=${S.k}`); S.capaGfs.setUrl(`/api/mapa.png?capa=${S.capa}&k=${S.k}&gruesa=1`); };
  pon();
  if (S.revelar) { S.revelar = false; revelarMejora(); } else ponEscala(S.escalaMapa || 'k3');
  $('#k-rng').oninput = e => { S.k = +e.target.value; $('#k-lbl').textContent = etiquetas[S.k]; };
  $('#k-rng').onchange = pon;
}

// Al entrar al mapa: primero el pronóstico común (27 km, borroso) y luego el de WARAY (3 km, nítido), con Kusi explicando la mejora
function ponEscala(est) {                                  // 'borroso' | 'k27' | 'k3'
  S.escalaMapa = est === 'borroso' ? 'k27' : est;
  const m = $('#mapa'); if (!m) return;
  m.classList.remove('m-borroso', 'm-k27', 'm-k3'); m.classList.add('m-' + est);
  const e = $('#mapa-escala');
  e.innerHTML = `<button data-e="k27" class="${est !== 'k3' ? 'on' : ''}"><i></i>${esc(tx('map_27'))}</button><button data-e="k3" class="${est === 'k3' ? 'on' : ''}"><i></i>${esc(tx('map_3'))}</button>`;
  e.querySelectorAll('button').forEach(b => b.onclick = () => { clearTimeout(S.tRev); ponEscala(b.dataset.e); });
}
function kusiMapa(exp, texto, repetir) {
  const k = $('#mapa-kusi'); k.hidden = false;
  const fi = $('#kusi-fab img'); if (fi) fi.src = KUSI(EXP[exp]);
  k.innerHTML = `<img src="${KUSI(EXP[exp])}" alt="Kusi"><div class="b">${esc(texto)}${repetir ? `<button class="rep" id="mk-rep">${I('rotate-ccw')} ${esc(tx('map_repetir'))}</button>` : ''}</div>`;
  anima(k, { opacity: [0, 1], y: [14, 0] }, { duration: 0.45 });
  if (repetir) $('#mk-rep').onclick = () => revelarMejora();
}
function revelarMejora() {
  clearTimeout(S.tRev); clearTimeout(S.tRev2);
  const mejora = tx('map_mejora_' + S.perfil);
  if (QUIETO) { ponEscala('k3'); kusiMapa('celebrando', mejora, true); return; }
  ponEscala('borroso'); kusiMapa('explicando', tx('map_kusi_antes'), false);
  S.tRev = setTimeout(() => ponEscala('k3'), 2800);
  S.tRev2 = setTimeout(() => kusiMapa('celebrando', mejora, true), 3900);
}

// ------------------------------------------------------------------------------------------ ajustes
function acercaHtml() {                                   // primera línea = explicación; las demás, viñetas
  const [intro, ...items] = tx('acerca_txt').split('\n');
  return `<p class="acerca">${esc(intro)}</p><ul class="acerca-lista">${items.map(x => `<li>${esc(x)}</li>`).join('')}</ul>`;
}
function pintarAjustes() {
  const el = $('#v-ajustes');
  el.innerHTML = cab(I('settings') + ' ' + tx('nav_ajustes')) + `
  <div class="contenido">
    <div class="tarjeta"><h3>${I('globe')} ${esc(tx('idioma'))}</h3>${chipsIdiomas()}</div>
    <div class="tarjeta"><h3>${I('user')} ${esc(tx('perfil'))}</h3><div class="perfiles" style="margin:0">${['agri', 'tur', 'mun'].map(p => `
      <button class="perfil ${p === S.perfil ? 'activo' : ''}" data-p="${p}"><span class="ico">${{ agri: I('wheat'), tur: I('backpack'), mun: I('landmark') }[p]}</span>
      <span><b>${esc(tx('p_' + p))}</b><small>${esc(tx('d_' + p))}</small></span></button>`).join('')}</div></div>
    ${S.perfil !== 'tur' ? `<div class="tarjeta"><h3>${I('wheat')} ${esc(tx('mis_datos'))}</h3>${camposYo()}
      <button class="btn-linea" id="aj-yo">${esc(tx('guardar'))}</button></div>` : ''}
    <div class="tarjeta"><h3>${I('map-pin')} ${esc(tx('ubicacion'))}</h3><button class="btn-oro" id="aj-gps">${esc(tx('usar_gps'))}</button>
      <button class="btn-linea" id="aj-pueblo">${esc(tx('elige_pueblo'))}</button></div>
    <div class="tarjeta"><h3>${esc(tx('como_funciona'))}</h3>${acercaHtml()}
      <p class="nota" style="text-align:left;margin-top:12px">* ${esc(tx('acerca_nota'))}</p>
      <p class="nota" style="text-align:left">${esc(tx('fuente'))} · ${esc(S.est.desde)} – ${esc(S.est.hasta)}</p>
      ${!['es', 'en'].includes(S.lang) ? `<p class="nota" style="text-align:left">${I('globe')} ${esc(tx('beta'))}</p>` : ''}</div>
    <div class="tarjeta"><h3>${I('history')} ${esc(tx('repetir'))}</h3><input type="date" id="aj-fecha" style="width:100%;padding:10px;border-radius:12px;border:2px solid var(--borde);font:inherit">
      <button class="btn-linea" id="aj-ver">${esc(tx('ver_fecha'))}</button><button class="btn-linea" id="aj-hoy">${esc(tx('volver_hoy'))}</button></div>
    <button class="btn-linea" id="aj-intro">${I('hand')} ${esc(tx('ver_intro'))}</button>
  </div>`;
  el.querySelectorAll('[data-l]').forEach(b => b.onclick = async () => { S.lang = b.dataset.l; guardar(); await cargarTextos(); S.chat = []; pintarAjustes(); pintarNav(); });
  el.querySelectorAll('[data-p]').forEach(b => b.onclick = () => { S.perfil = b.dataset.p; guardar(); S.mapa && S.mapa.remove(); S.mapa = null; irA('inicio'); });
  $('#aj-gps').onclick = usarGps;
  enlazarCab(el);
  if ($('#aj-yo')) $('#aj-yo').onclick = () => {
    const yo = leerYo(el); if (!yo) return;
    aviso(tx('guardado')); anima($('#aj-yo'), { scale: [0.94, 1] }, { type: 'spring', bounce: 0.5 });
  };
  $('#aj-pueblo').onclick = () => hojaUbicacion();
  $('#aj-ver').onclick = () => cambiarFecha($('#aj-fecha').value || null);
  $('#aj-hoy').onclick = () => cambiarFecha(null);
  $('#aj-intro').onclick = () => { LS.set('listo', false); location.reload(); };
}
async function cambiarFecha(desde) {
  try { await api('/api/fecha', { desde }); S.est = await api('/api/estado'); aviso(I('check') + ' ' + S.est.desde); irA('inicio'); }
  catch (e) { aviso(e.error || 'Error'); }
}
async function usarGps() {
  aviso(tx('buscando'));
  const r = await ubicar();
  if (r.error !== undefined) { aviso(tx('gps_no')); return hojaUbicacion(); }
  if (!enPeru(r)) { aviso(tx('gps_fuera')); return hojaUbicacion(); }
  S.loc = { lat: r.lat, lon: r.lon, gps: true }; if (S.perfil === 'tur') S.ruta = null;
  guardar(); cerrarHoja(); irA('inicio');
}

// ------------------------------------------------------------------------------------------ hojas inferiores
function abrirHoja(html, cls = '') {
  cerrarHoja();
  const capa = $('#capa-hojas');
  capa.innerHTML = `<div class="velo"></div><div class="sheet ${cls}" role="dialog">${html}</div>`;
  $('.velo', capa).onclick = () => cerrarHoja(true);
  capa.querySelectorAll('.cerrar').forEach(b => b.onclick = () => cerrarHoja(true));
  anima($('.velo', capa), { opacity: [0, 1] }, { duration: 0.25 });
  anima($('.sheet', capa), { y: ['100%', '0%'] }, { type: 'spring', bounce: 0.16, duration: 0.55 });
  return $('.sheet', capa);
}
async function cerrarHoja(animado = false) {
  const capa = $('#capa-hojas'), sh = $('.sheet', capa);
  if (animado && MOVER && sh) {
    M.animate($('.velo', capa), { opacity: 0 }, { duration: 0.2 });
    await M.animate(sh, { y: '100%' }, { duration: 0.22, ease: 'easeIn' });
  }
  if (!animado || $('.sheet', capa) === sh) capa.innerHTML = '';
}
function hojaDetalle(c) {
  abrirHoja(`<div class="det-cab" style="background:linear-gradient(135deg, ${c.color}, ${c.color}cc)"><button class="cerrar">${I('x')}</button>
      <div class="ico">${I(c.icono)}</div><h3>${esc(c.titulo)}</h3><div>${esc(c.cuando)}</div></div>
    <div class="cuerpo"><div style="font:700 1.35rem/1.25 'WARAY Editorial',serif;color:var(--azul)">${esc(c.veredicto)}</div>
      ${c.dato ? `<div class="det-bloque">${esc(c.dato)}</div>` : ''}
      ${c.accion ? `<div class="det-bloque"><b>${I('arrow-right')} ${esc(tx('que_hacer'))}</b>${esc(c.accion)}</div>` : ''}
      <button class="btn-oro" style="margin-top:14px" id="det-kusi">${esc(tx('tab_kusi'))}</button></div>`);
  $('#det-kusi').onclick = () => { cerrarHoja(); abrirChat(); };
}
function hojaIdioma() {
  const h = abrirHoja(`<div class="asa"></div><div class="cuerpo"><button class="cerrar">${I('x')}</button><h3>${I('globe')} ${esc(tx('idioma'))}</h3>
    ${chipsIdiomas()}</div>`);
  h.querySelectorAll('[data-l]').forEach(b => b.onclick = async () => { S.lang = b.dataset.l; guardar(); await cargarTextos(); S.chat = []; cerrarHoja(); irA(S.vista); });
}
function hojaUbicacion() {
  const tur = S.perfil === 'tur';
  const ref = S.loc;
  const km = x => ref ? Math.round(Math.hypot(ref.lat - x.lat, (ref.lon - x.lon) * Math.cos(ref.lat * Math.PI / 180)) * 111) : null;
  // turista: sus rutas, las más cercanas primero; los demás perfiles: lugares de la guía
  const rutas = tur ? S.est.rutas.map(r => ({ ...r, ruta: true, km: km(r) })).sort((a, b) => (a.km ?? 0) + (a.capital ? 40 : 0) - (b.km ?? 0) - (b.capital ? 40 : 0)).slice(0, 40) : [];
  const lista = tur ? rutas : S.est.lugares;
  const h = abrirHoja(`<div class="asa"></div><div class="cuerpo"><button class="cerrar">${I('x')}</button>
    <h3>${tur ? I('backpack') + ' ' + esc(tx('elige_ruta')) : I('map-pin') + ' ' + esc(tx('elige_pueblo'))}</h3>
    <button class="btn-oro" id="h-gps" style="margin-bottom:10px">${esc(tx('usar_gps'))}</button>
    <input class="buscador" id="h-buscar" type="search" autocomplete="off" placeholder="${esc(tx('buscar_lugar'))}">
    <div id="h-lista"></div></div>`);
  let mostrados = lista, seq = 0, espera = null;
  const enlazar = () => h.querySelectorAll('[data-n]').forEach(b => b.onclick = () => {
    const x = mostrados[+b.dataset.n];
    if (x.ruta) { S.ruta = x.nombre; }                       // eligió una ruta de caminata
    else { S.loc = { lat: x.lat, lon: x.lon, nombre: x.nombre, gps: false }; S.ruta = null; }   // eligió un lugar: todo se actualiza ahí
    guardar(); cerrarHoja(); irA('inicio');
  });
  const pintar = () => {
    let reg = null, html = '';
    mostrados.forEach((x, k) => {
      const dist = x.ruta && x.km != null ? ` · ${esc(tx('tu_km', { km: x.km }))}` : '';
      if (!x.ruta && x.region !== reg && !x.region.startsWith('Distrito')) { reg = x.region; if (reg) html += `<div class="region">${esc(reg)}</div>`; }
      html += `<button class="fila" data-n="${k}"><span class="n">${x.ruta ? (x.capital ? I('landmark') : I('backpack')) : I('map-pin')} ${esc(x.nombre)}${!x.ruta && x.region.startsWith('Distrito') ? `<small class="sub">${esc(x.region.replace('Distrito · ', ''))}</small>` : ''}</span>
        ${x.modelo ? `<span class="s">${I('sparkles')} ${esc(tx('region_modelo'))}${dist}</span>` : (dist ? `<span class="s">${dist.slice(3)}</span>` : '')}</button>`;
    });
    $('#h-lista', h).innerHTML = html || `<div class="ayuda">${esc(tx('sin_resultados'))}</div>`;
    enlazar();
  };
  // En el buscador se escribe un lugar, distrito, provincia o región: se busca entre los 1 874 distritos del Perú
  const buscar = () => {
    clearTimeout(espera);
    const q = $('#h-buscar', h).value.trim();
    if (q.length < 2) { mostrados = lista; pintar(); return; }
    espera = setTimeout(async () => {
      const mi = ++seq;
      try { const r = await api('/api/buscar?q=' + encodeURIComponent(q)); if (mi === seq) { mostrados = tur ? [...rutas.filter(x => x.nombre.toLowerCase().includes(q.toLowerCase())), ...r.resultados] : r.resultados; pintar(); } } catch (e) { /* sin red: se queda la lista */ }
    }, 220);
  };
  $('#h-gps').onclick = usarGps; $('#h-buscar', h).oninput = buscar;
  pintar();
}

// ------------------------------------------------------------------------------------------ siembra (qué sembrar y cuánto ganar)
const PASOS_HA = [0.25, 0.5, 1, 1.5, 2, 3, 5, 10, 20, 50];
const INICIALES = { es: 'EFMAMJJASOND', en: 'JFMAMJJASOND', pt: 'JFMAMJJASOND', fr: 'JFMAMJJASOND', zh: ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12'] };
async function pintarSiembra() {
  const el = $('#v-siembra'); cargando(el);
  const p = puntoActual();
  el.innerHTML = cab(I('sprout') + ' ' + tx('s_titulo'), '') + `<div class="contenido">${avisoFuente()}
    <div class="dos-col"><div class="col-a"><div class="tarjeta terreno"><h3>${I('ruler')} ${esc(tx('s_terreno'))}</h3>
      <div class="stepper"><button data-d="-1" aria-label="−">−</button><div class="val"><b id="ha-val">${num(S.ha)}</b><small>ha</small></div>
        <button data-d="1" aria-label="+">+</button></div>
      <div class="chips ha-rapidas">${[0.5, 1, 2, 5].map(v => `<button class="chip ${v === S.ha ? 'activo' : ''}" data-ha="${v}">${num(v)} ha</button>`).join('')}</div>
      <div class="ayuda">${esc(tx('s_ha_ayuda'))}</div></div>
      <div id="s-reco"></div></div><div class="col-b" id="s-cuerpo"></div></div></div>`;
  enlazarCab(el);
  const fijar = v => {
    S.ha = v; LS.set('ha', v); $('#ha-val').textContent = num(v);
    el.querySelectorAll('[data-ha]').forEach(b => b.classList.toggle('activo', +b.dataset.ha === v));
    anima($('#ha-val'), { scale: [1.25, 1] }, { type: 'spring', bounce: 0.5 });
    clearTimeout(S.tHa); S.tHa = setTimeout(() => cuerpoSiembra(p), 250);
  };
  el.querySelectorAll('[data-d]').forEach(b => b.onclick = () => {
    const k = PASOS_HA.findIndex(x => x >= S.ha);
    fijar(PASOS_HA[Math.max(0, Math.min(PASOS_HA.length - 1, (k < 0 ? PASOS_HA.length - 1 : k) + +b.dataset.d))]);
  });
  el.querySelectorAll('[data-ha]').forEach(b => b.onclick = () => fijar(+b.dataset.ha));
  await cuerpoSiembra(p);
}
async function cuerpoSiembra(p) {
  const caja = $('#s-cuerpo'); if (!caja) return;
  let d;
  try { d = await api(`/api/siembra?lat=${p.lat}&lon=${p.lon}&ha=${S.ha}&lang=${S.lang}`); }
  catch (e) { caja.innerHTML = `<div class="cargando">${esc(e.mensaje || 'Error')}</div>`; return; }
  S.siembra = d;
  const sub = $('#v-siembra .cab-sub') || $('#v-siembra .vista-cab').appendChild(Object.assign(document.createElement('div'), { className: 'cab-sub' }));
  sub.innerHTML = `<button class="btn-vidrio pill-ubic" id="s-ubic">${I('map-pin')} <span>${esc(d.lugar)}</span> ▾</button> <span>${I('mountain')} ${esc(tx('s_altura', { m: d.altitud }))} · ${esc(d.zona_txt)}</span>`;
  const bu = $('#s-ubic'); if (bu) bu.onclick = () => hojaUbicacion();
  sub.title = d.donde || '';
  const r = d.resumen;
  const lo = Math.min(0, ...d.cultivos.map(c => c.g_min)), hi = Math.max(1, ...d.cultivos.map(c => c.g_max));
  const P = v => ((v - lo) / (hi - lo) * 100);
  const ini = INICIALES[S.lang] || INICIALES.es;
  $('#s-reco').innerHTML = r ? `<div class="reco revelar"><div class="reco-top"><img src="${KUSI(EXP[r.exp] || EXP.explicando)}" alt="Kusi">
        <div><span class="reco-ico">${I(r.icono)}</span><h2>${esc(cap1(r.titulo))}</h2></div></div>
      <ul>${r.lineas.map(l => `<li>${esc(l)}</li>`).join('')}</ul>${r.luego ? `<div class="reco-luego">${I('skip-forward')} ${esc(r.luego)}</div>` : ''}${r.largo ? `<div class="reco-luego">${I('tree-deciduous')} ${esc(r.largo)}</div>` : ''}
      <button class="btn-oro" id="s-kusi">${esc(tx('s_preguntar'))}</button></div>` : '';
  caja.innerHTML = `
    <div class="seccion-t">${I('chart-column')} ${esc(tx('s_comparar'))}</div>
    <div class="leyenda-g"><span><i class="neg"></i>${esc(tx('s_ano_malo'))}</span><span><i class="pos"></i>${esc(tx('s_ano_bueno'))}</span><span>${esc(tx('s_ganancia'))} · ${num(d.ha)} ha</span></div>
    <div class="cultivos">${d.cultivos.map(c => {
      const a = P(c.g_min), b = P(c.g_max), z = c.g_min < 0 ? (-c.g_min / (c.g_max - c.g_min) * 100) : 0;
      const epoca = c.epoca === 'ahora' ? `<span class="etq" style="background:#2e7d32">${I('sprout')} ${esc(tx('s_ahora'))}</span>`
        : `<span class="etq gris">${I('calendar')} ${esc(c.faltan === 1 ? tx('s_en_mes') : tx('s_en_meses', { n: c.faltan }))}</span>`;
      const merc = c.mercado === 'alto' ? `<span class="etq-suave verde">${esc(tx('s_merc_alto'))}</span>`
        : c.mercado === 'sobreoferta' ? `<span class="etq-suave ambar">${esc(tx('s_merc_sobre'))}</span>` : '';
      return `<div class="cultivo revelar${r && c.id === r.id ? ' top' : ''}">
        <div class="cul-cab"><span class="cul-ico">${I(c.icono)}</span><b>${esc(cap1(c.nombre))}</b>${epoca}</div>
        <div class="rango"><div class="eje"><i class="cero" style="left:${P(0).toFixed(1)}%"></i>
          <span class="barra${z ? ' cruza' : ''}" style="left:${a.toFixed(1)}%;width:${Math.max(1.5, b - a).toFixed(1)}%;--z:${z.toFixed(1)}%"></span></div>
          <div class="rango-lbl"><b class="${c.g_min < 0 ? 'neg' : ''}">${esc(c.g_min_txt)}</b><b>${esc(c.g_max_txt)}</b></div></div>
        <div class="cal" aria-label="${esc(tx('s_siembra'))}: ${esc(c.siembra_txt)}">${[...ini].map((m, k) =>
          `<span class="${c.siembra.includes(k + 1) ? 's' : ''}${k + 1 === d.mes ? ' hoy' : ''}">${m}</span>`).join('')}</div>
        <div class="cul-datos"><span>${I('banknote')} ${esc(c.precio)} ${esc(tx('s_por_kg'))}</span><span>${I('receipt')} ${esc(tx('s_costo'))} ${esc(c.costo_txt)}</span>
          <span>${I('sprout')} ${esc(c.siembra_txt)} → ${I('shopping-basket')} ${esc(c.cosecha_txt)}</span></div>
        ${merc}${c.clima === 'esperar' ? `<span class="etq-suave azul">${esc(tx('s_clima_esperar'))}</span>` : ''}</div>`;
    }).join('')}</div>
    ${d.no_aptos_txt ? `<div class="aviso">${I('mountain')} ${esc(d.no_aptos_txt)}</div>` : ''}
    <div class="nota">${esc(tx('s_nota'))}</div>`;
  if ($('#s-kusi')) $('#s-kusi').onclick = () => { abrirChat(); preguntar(tx('s_q')); };
  animarEntrada(caja); animarEntrada($('#s-reco'));
  if (MOVER) M.animate($('#s-reco').querySelectorAll('.reco li'), { opacity: [0, 1], x: [-12, 0] }, { delay: M.stagger(0.08, { startDelay: 0.25 }), duration: 0.4 });
}

// ------------------------------------------------------------------------------------------ vender directo (por tonelada)
function camposYo(yo = S.yo) {
  return `<label class="campo"><span>${esc(tx('v_nombre'))}</span><input id="yo-nombre" autocomplete="name" maxlength="40" value="${esc(yo.nombre)}"></label>
    <label class="campo"><span>${esc(tx('v_wsp'))}</span><input id="yo-wsp" type="tel" inputmode="numeric" autocomplete="tel" maxlength="15"
      placeholder="9XX XXX XXX" value="${esc(yo.whatsapp)}"></label>
    <div class="ayuda">${esc(tx('v_sin_clave'))}</div>`;
}
function leerYo(el) {
  const nombre = $('#yo-nombre', el).value.trim(), d = $('#yo-wsp', el).value.replace(/\D/g, '').replace(/^51(?=9\d{8}$)/, '');
  if (!nombre) { aviso(tx('v_err_nombre')); return null; }
  if (!/^9\d{8}$/.test(d)) { aviso(tx('v_error_wsp')); anima($('#yo-wsp', el), { x: [0, -8, 8, -5, 5, 0] }, { duration: 0.4 }); return null; }
  S.yo = { nombre, whatsapp: d }; LS.set('yo', S.yo);
  return S.yo;
}
async function pintarVender() {
  const el = $('#v-vender'); cargando(el);
  const p = puntoActual();
  let d;
  try { d = await api(`/api/ofertas?lang=${S.lang}&lat=${p.lat}&lon=${p.lon}` + (S.filtro ? '&cultivo=' + S.filtro : '')); }
  catch (e) { el.innerHTML = `<div class="cargando">Error</div>`; return; }
  S.cultivosRef = d.cultivos;
  const titulo = S.perfil === 'mun' ? I('handshake') + ' ' + tx('nav_mercado') : I('handshake') + ' ' + tx('v_titulo');
  el.innerHTML = cab(titulo, tx('v_sub')) + `<div class="contenido">
    ${S.perfil === 'agri' ? `<button class="btn-oro" id="v-pub">${esc(tx('v_publicar'))}</button>` : ''}
    <div class="seccion-t">${I('shopping-basket')} ${esc(tx('v_ofertas'))}</div>
    <div class="chips fila-chips filtros"><button class="chip ${!S.filtro ? 'activo' : ''}" data-f="">${esc(tx('v_todas'))}</button>${d.cultivos.map(c =>
      `<button class="chip ${S.filtro === c.id ? 'activo' : ''}" data-f="${c.id}">${I(c.icono)} ${esc(cap1(c.nombre))}</button>`).join('')}</div>
    <div class="ofertas">${d.ofertas.length ? d.ofertas.map(ofertaHtml).join('') : `<div class="vacio"><img src="${KUSI(EXP.atenta)}" alt="">${esc(tx('v_vacio'))}</div>`}</div>
    <div class="nota">${esc(tx('v_nota_db'))}</div></div>`;
  enlazarCab(el);
  if ($('#v-pub')) $('#v-pub').onclick = hojaPublicar;
  el.querySelectorAll('[data-f]').forEach(b => b.onclick = () => { S.filtro = b.dataset.f || null; pintarVender().then(() => animarEntrada(el)); });
  el.querySelectorAll('[data-quitar]').forEach(b => b.onclick = async () => {
    const id = b.dataset.quitar;
    try { await api('/api/ofertas/quitar', { id: +id, llave: S.mias[id] }); } catch (e) { /* ya no existe */ }
    delete S.mias[id]; LS.set('mias', S.mias); aviso(tx('v_quitada'));
    const card = b.closest('.oferta');
    if (MOVER) await M.animate(card, { opacity: 0, x: 40 }, { duration: 0.25 });
    card.remove();
  });
}
function ofertaHtml(o) {
  const mia = !!S.mias[o.id];
  const msj = tx('v_mensaje', { nombre: o.nombre, t: num(o.toneladas), cultivo: o.nombre_cultivo, p: o.precio_kg.toFixed(2) });
  return `<div class="oferta revelar${mia ? ' mia' : ''}">
    ${o.foto ? `<a class="of-foto" href="/api/ofertas/${o.id}/foto" target="_blank" rel="noopener"><img src="/api/ofertas/${o.id}/foto" alt="${esc(o.nombre_cultivo)}" loading="lazy"></a>` : ''}
    <div class="of-cab"><span class="cul-ico">${I(o.icono)}</span><div class="of-tit"><b>${esc(cap1(o.nombre_cultivo))}</b>
      <div class="of-lugar">${I('map-pin')} ${esc(o.lugar || '—')}${o.km != null ? ` · ${o.km} km` : ''} · ${esc(o.dias ? tx('v_hace', { n: o.dias }) : tx('v_hoy'))}</div></div>
      ${o.ejemplo ? `<span class="etq gris">${esc(tx('v_ejemplo'))}</span>` : mia ? `<span class="etq" style="background:var(--montana)">${esc(tx('v_tuya'))}</span>` : ''}</div>
    <div class="of-num"><div><b>${num(o.toneladas)} t</b></div><div><b>S/ ${o.precio_kg.toFixed(2)}</b><small>${esc(tx('v_por_kg'))}</small></div>
      <div><b>S/ ${o.precio_t.toLocaleString('es-PE')}</b><small>${esc(tx('v_por_t'))}</small></div></div>
    ${o.nota ? `<div class="of-nota">“${esc(o.nota)}”</div>` : ''}
    <div class="of-pie"><span>${I('user')} ${esc(o.nombre)}</span>${o.ref ? `<small>${esc(tx('v_ref', { r: o.ref }))}</small>` : ''}</div>
    ${o.ejemplo ? `<div class="of-ejemplo">${esc(tx('v_ejemplo_txt'))}</div>`
      : mia ? `<button class="btn-linea" data-quitar="${o.id}">${esc(tx('v_quitar'))}</button>`
      : `<a class="btn-wsp" target="_blank" rel="noopener" href="https://wa.me/51${esc(o.whatsapp)}?text=${encodeURIComponent(msj)}">${I('message-circle')} ${esc(tx('v_contactar'))}</a>`}
  </div>`;
}
function hojaPublicar() {
  const cs = S.cultivosRef || [], p = puntoActual();
  const lugar = p.nombre || (S.datos && S.datos.lugar) || '';
  const h = abrirHoja(`<div class="asa"></div><div class="cuerpo"><button class="cerrar">${I('x')}</button>
    <h3>${I('shopping-basket')} ${esc(tx('v_publicar'))}</h3>
    <div class="paso">${esc(tx('v_cultivo'))}</div>
    <div class="chips" id="p-cultivos">${cs.map(c => `<button class="chip" data-c="${c.id}">${I(c.icono)} ${esc(cap1(c.nombre))}</button>`).join('')}</div>
    <label class="campo" id="p-otro-caja" hidden><span>${esc(tx('v_otro_ph'))}</span><input id="p-otro" maxlength="40" autocomplete="off"></label>
    <div class="paso">${esc(tx('v_cantidad'))}</div>
    <div class="stepper"><button data-t="-0.5">−</button><div class="val"><b id="p-ton">1</b><small>t</small></div><button data-t="0.5">+</button></div>
    <div class="ayuda">${esc(tx('v_minimo'))}</div>
    <label class="campo"><span>${esc(tx('v_precio'))}</span><input id="p-precio" type="number" inputmode="decimal" step="0.05" min="0.05" placeholder="0.90"></label>
    <div class="ayuda" id="p-ref"></div>
    <label class="campo"><span>${esc(tx('v_nota'))}</span><input id="p-nota" maxlength="140"></label>
    <div class="foto-caja" id="p-foto-caja">
      <label class="btn-linea foto-btn" id="p-foto-btn">${I('camera')} <span>${esc(tx('v_foto'))}</span>
        <input type="file" id="p-foto" accept="image/*" hidden></label>
      <div class="foto-prev" id="p-foto-prev" hidden><img alt=""><button type="button" id="p-foto-x">${esc(tx('v_foto_quitar'))}</button></div>
    </div>
    <div class="paso">${esc(tx('v_tus_datos'))}</div>${camposYo()}
    <div class="error" id="p-error" hidden></div>
    <button class="btn-oro" id="p-enviar">${esc(tx('v_enviar'))}</button></div>`);
  let cultivo = S.filtro || null, ton = 1, foto = null;
  const marcar = id => {
    cultivo = id; h.querySelectorAll('[data-c]').forEach(b => b.classList.toggle('activo', b.dataset.c === id));
    const c = cs.find(x => x.id === id); $('#p-ref', h).textContent = c && c.ref ? tx('v_ref', { r: c.ref }) : '';
    const caja = $('#p-otro-caja', h), antes = caja.hidden; caja.hidden = id !== 'otro';
    if (id === 'otro' && antes) { anima(caja, { opacity: [0, 1], y: [-6, 0] }, { duration: 0.25 }); $('#p-otro', h).focus(); }
  };
  $('#p-foto', h).onchange = async ev => {
    const f = ev.target.files && ev.target.files[0]; if (!f) return;
    const err = $('#p-error', h); err.hidden = true;
    try {
      foto = await reducirFoto(f);
      $('#p-foto-prev img', h).src = foto; $('#p-foto-prev', h).hidden = false; $('#p-foto-btn span', h).textContent = tx('v_foto_cambiar');
    } catch (e) { foto = null; err.textContent = tx('v_err_foto'); err.hidden = false; }
    ev.target.value = '';
  };
  $('#p-foto-x', h).onclick = () => { foto = null; $('#p-foto-prev', h).hidden = true; $('#p-foto-btn span', h).textContent = tx('v_foto'); };
  if (cultivo) marcar(cultivo);
  h.querySelectorAll('[data-c]').forEach(b => b.onclick = () => { marcar(b.dataset.c); anima(b, { scale: [0.9, 1.06, 1] }, { duration: 0.3 }); });
  h.querySelectorAll('[data-t]').forEach(b => b.onclick = () => {
    ton = Math.max(1, Math.min(500, ton + +b.dataset.t)); $('#p-ton', h).textContent = num(ton);
    anima($('#p-ton', h), { scale: [1.25, 1] }, { type: 'spring', bounce: 0.5 });
  });
  $('#p-enviar', h).onclick = async () => {
    const err = $('#p-error', h); err.hidden = true;
    if (!cultivo) { err.textContent = tx('v_err_cultivo'); err.hidden = false; return; }
    const otro = $('#p-otro', h).value.trim();
    if (cultivo === 'otro' && otro.length < 2) { err.textContent = tx('v_err_otro'); err.hidden = false; $('#p-otro', h).focus(); return; }
    const yo = leerYo(h); if (!yo) return;
    const btn = $('#p-enviar', h); btn.disabled = true;
    try {
      const r = await api('/api/ofertas', { lang: S.lang, cultivo, otro, toneladas: ton, precio_kg: parseFloat($('#p-precio', h).value),
        nota: $('#p-nota', h).value, lugar, lat: p.lat, lon: p.lon, nombre: yo.nombre, whatsapp: yo.whatsapp, foto });
      S.mias[r.oferta.id] = r.llave; LS.set('mias', S.mias);
      await cerrarHoja(true); aviso(I('circle-check') + ' ' + tx('v_listo'));
      S.filtro = null; await pintarVender(); animarEntrada($('#v-vender'));
    } catch (e) { btn.disabled = false; err.textContent = e.error || 'Error'; err.hidden = false; anima(err, { x: [0, -8, 8, -4, 4, 0] }, { duration: 0.4 }); }
  };
}
// Reduce la foto en el celular (máx. 1024 px, JPEG): se sube en ~150 KB aunque la cámara saque 12 MB.
async function reducirFoto(file) {
  if (!/^image\//.test(file.type)) throw new Error('no es imagen');
  const bmp = await createImageBitmap(file, { imageOrientation: 'from-image' });
  const k = Math.min(1, 1024 / Math.max(bmp.width, bmp.height));
  const cv = document.createElement('canvas'); cv.width = Math.round(bmp.width * k); cv.height = Math.round(bmp.height * k);
  cv.getContext('2d').drawImage(bmp, 0, 0, cv.width, cv.height); bmp.close && bmp.close();
  return cv.toDataURL('image/jpeg', 0.8);
}

// ------------------------------------------------------------------------------------------ Kusi flotante
function actualizarKusi(exp, n, frase) {
  const fab = $('#kusi-fab');
  $('img', fab).src = KUSI(EXP[exp] || EXP.pronostico);
  const b = $('.badge', fab); b.hidden = !n; b.textContent = n;
  if (n && !S.fabAnimado) { S.fabAnimado = true; anima(fab, { rotate: [0, -14, 12, -8, 0] }, { duration: 0.8, delay: 0.6 }); }
  const g = $('#kusi-globo');
  if (frase && !S.globoVisto) {
    S.globoVisto = true; g.textContent = frase; g.hidden = false; g.onclick = abrirChat;
    setTimeout(() => { g.hidden = true; }, 7000);
  }
}
function rapidas() {
  if (S.perfil === 'tur') return ['k_q_ruta', 'k_q_helada', 'k_q_quema'];
  return ['k_q_siembra', 'k_q_helada', 'k_q_quema', 'k_q_fumiga', 'k_q_riego'];
}
function msjHtml(m) {
  if (m.rol === 'user') return `<div class="msj yo"><div class="b">${esc(m.texto)}</div></div>`;
  return `<div class="msj"><img src="${KUSI(EXP[m.exp] || EXP.explicando)}" alt="Kusi"><div class="b">${md(m.texto)}</div></div>`;
}
function abrirChat() {
  $('#kusi-globo').hidden = true;
  if (!S.chat.length) {
    const d = S.datos;
    const plan = d && d.kusi && d.kusi.plan.length ? '\n\n' + d.kusi.plan.map(p => p.texto).join('\n') : '';
    S.chat.push({ rol: 'assistant', texto: `**${tx('k_hola')}** ${d ? d.kusi.titulo : ''}${plan}\n\n${tx('k_no_entiendo')}`, exp: d ? d.kusi.exp : 'saludo' });
  }
  const ultimo = [...S.chat].reverse().find(m => m.rol === 'assistant');
  const h = abrirHoja(`<div class="chat-cab"><img id="chat-av" src="${KUSI(EXP[ultimo.exp] || EXP.saludo)}" alt="Kusi">
      <div><b>Kusi</b><small>${esc(tx('kusi_sub'))}</small></div><button class="cerrar">${I('x')}</button></div>
    <div class="mensajes" id="mensajes">${S.chat.map(msjHtml).join('')}</div>
    <div class="rapidas">${rapidas().map(k => `<button class="chip" data-q="${esc(tx(k))}">${esc(tx(k))}</button>`).join('')}</div>
    <form class="entrada" id="f-chat"><input id="q" autocomplete="off" placeholder="${esc(tx('k_pregunta'))}" enterkeyhint="send">
      <button aria-label="${esc(tx('enviar'))}">${I('send')}</button></form>
    <div class="modo">${S.est.ia ? I('sparkles') + ' ' + esc(tx('k_modo_ia')) : I('bot') + ' ' + esc(tx('k_modo_local'))}</div>`, 'chat');
  h.id = 'chat';
  const ms = $('#mensajes'); ms.scrollTop = ms.scrollHeight;
  h.querySelectorAll('[data-q]').forEach(b => b.onclick = () => preguntar(b.dataset.q));
  $('#f-chat').onsubmit = e => { e.preventDefault(); const v = $('#q').value.trim(); if (v) { $('#q').value = ''; preguntar(v); } };
}
async function preguntar(q) {
  S.chat.push({ rol: 'user', texto: q });
  const ms = $('#mensajes'); if (!ms) return;
  ms.insertAdjacentHTML('beforeend', msjHtml({ rol: 'user', texto: q }) +
    `<div class="msj" id="pensando"><img src="${KUSI(EXP.pensando)}" alt=""><div class="b escribiendo"><span></span><span></span><span></span></div></div>`);
  ms.scrollTop = ms.scrollHeight; $('#chat-av').src = KUSI(EXP.pensando);
  const p = puntoActual();
  let r;
  try {
    r = await api('/api/kusi', { pregunta: q, lang: S.lang, lat: p.lat, lon: p.lon, perfil: S.perfil, nombre: p.nombre || null, ha: S.ha,
      historial: S.chat.slice(0, -1).map(m => ({ rol: m.rol, texto: m.texto })) });
  } catch (e) { r = { texto: '…', exp: 'sin_conexion' }; }
  S.chat.push({ rol: 'assistant', texto: r.texto, exp: r.exp });
  $('#pensando') && $('#pensando').remove();
  ms.insertAdjacentHTML('beforeend', msjHtml(S.chat[S.chat.length - 1]));
  anima(ms.lastElementChild, { opacity: [0, 1], y: [12, 0] }, { duration: 0.35, ease: SUAVE });
  ms.scrollTop = ms.scrollHeight; $('#chat-av').src = KUSI(EXP[r.exp] || EXP.explicando);
  $('img', $('#kusi-fab')).src = KUSI(EXP[r.exp] || EXP.explicando);
}

// ------------------------------------------------------------------------------------------ arranque
(async function arrancar() {
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => { /* http sin TLS: sin modo offline */ });
  if (MOVER) document.body.classList.add('con-motion');
  if (LS.get('listo', false)) F.modo = 'cuerpo';
  document.body.insertAdjacentHTML('afterbegin', fotosHtml().replace('class="fotos-fondo"', 'id="fondo-pagina" class="fotos-fondo"'));
  try {
    [S.est] = await Promise.all([api('/api/estado'), cargarTextos()]);
  } catch (e) {
    document.body.innerHTML = '<p style="padding:30px;color:#fff">WARAY: no se pudo conectar con el servidor.</p>'; return;
  }
  if (!LS.get('listo', false)) {
    $('#splash').hidden = false; pintarBienvenida();
    detectarUbicacion();                                  // pide el permiso de ubicación apenas se abre la app
  } else {
    await iniciarApp();
    if (!S.loc || S.loc.gps) {                            // en cada apertura, vuelve a ubicar a la persona (agricultor, turista o municipio)
      const r = await ubicar();
      if (r.error === undefined && enPeru(r)) {
        const antes = S.loc; S.loc = { lat: r.lat, lon: r.lon, gps: true }; guardar();
        if (S.perfil === 'tur' && S.ruta && antes && antes.gps) { /* eligió una ruta: se queda en ella */ }
        else if (!antes || Math.hypot(antes.lat - r.lat, antes.lon - r.lon) > 0.01) irA(S.vista);
      }
    }
  }
})();
