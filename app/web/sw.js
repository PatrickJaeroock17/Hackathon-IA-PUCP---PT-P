// WARAY · modo sin internet.
// Guarda la app y el último pronóstico en el celular: si no hay señal, la app abre igual y muestra lo último que vio.
// Solo funciona con HTTPS o en localhost (regla de los navegadores).
const VERSION = 'waray-v5';
const BASE = [
  '/', '/index.html', '/app.css', '/iconos.js', '/app.js', '/manifest.json',
  '/vendor/leaflet/leaflet.css', '/vendor/leaflet/leaflet.js', '/vendor/motion/motion.js',
  '/img/waray_blanco_compacto.png', '/img/waray_blanco_horizontal.png', '/img/waray_blanco_vertical.png',
  '/img/fotos/ancash_01.jpg', '/img/fotos/ancash_03.jpg', '/img/fotos/ancash_04.jpg',
  '/marca/WARAY_Favicon_64px.png', '/marca/WARAY_Favicon_128px.png',
  '/static/OpenSans-Regular.ttf', '/static/OpenSans-Bold.ttf', '/static/OpenSans-SemiBold.ttf', '/static/P052-Bold.otf',
  '/static/kusi/Kusi_01_Saludo.png', '/static/kusi/Kusi_05_Alerta.png', '/static/kusi/Kusi_10_Bienvenida.png',
  '/static/kusi/Kusi_14_Sin_conexion.png',
];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => Promise.all(BASE.map(u => c.add(u).catch(() => null)))));
  self.skipWaiting();
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// Respuesta sacada del celular: se marca para que la app avise "sin conexión".
async function desdeCache(req, ignorarParametros) {
  const c = await caches.open(VERSION);
  const r = await c.match(req) || (ignorarParametros ? await c.match(req, { ignoreSearch: true }) : null);
  if (!r) return null;
  const h = new Headers(r.headers); h.set('x-waray-offline', '1');
  return new Response(await r.blob(), { status: r.status, statusText: r.statusText, headers: h });
}

self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== location.origin) return;          // Kusi (POST) y mapas externos: normal
  const imagen = /\.(png|jpe?g|webp|svg|ttf|otf)$/i.test(url.pathname) && !url.pathname.startsWith('/api/');
  if (imagen) {                                                                  // imágenes y fuentes: del celular primero
    e.respondWith(caches.open(VERSION).then(async c => {
      const hit = await c.match(req);
      if (hit) return hit;
      const r = await fetch(req);
      if (r.ok) c.put(req, r.clone());
      return r;
    }));
    return;
  }
  // App y datos: internet primero (siempre lo más nuevo); si no hay señal, lo último guardado.
  e.respondWith((async () => {
    try {
      const r = await fetch(req);
      if (r.ok) { const c = await caches.open(VERSION); c.put(req, r.clone()); }
      return r;
    } catch (err) {
      const r = await desdeCache(req, url.pathname.startsWith('/api/')) || (req.mode === 'navigate' ? await desdeCache('/', false) : null);
      if (r) return r;
      return new Response(JSON.stringify({ mensaje: 'Sin conexión y sin datos guardados todavía.' }),
        { status: 503, headers: { 'content-type': 'application/json' } });
    }
  })());
});
