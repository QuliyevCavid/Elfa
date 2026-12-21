/* ELFA service worker: səhifələr əvvəl şəbəkədən, internet yoxdursa keşdən gəlir. API və admin heç vaxt keşlənmir. */
const VER = 'elfa-v1';
const PRE = ['/icon-192.png', '/icon-512.png'];
const OFFLINE = '<!doctype html><html lang="az"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ELFA</title><style>body{margin:0;min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;background:#F7F0DF;color:#434B27;font-family:system-ui,sans-serif;text-align:center;padding:24px}h1{letter-spacing:6px;margin:0}button{background:#434B27;color:#F7F0DF;border:0;border-radius:999px;padding:12px 24px;font-size:16px}</style></head><body><h1>ELFA</h1><p>İnternet bağlantısı yoxdur.</p><button onclick="location.reload()">Yenidən cəhd et</button></body></html>';

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VER).then(c => c.addAll(PRE)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys().then(ks => Promise.all(ks.filter(k => k !== VER).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/admin') || url.pathname === '/sw.js') return;

  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req).then(res => {
        if (res.ok) { const copy = res.clone(); caches.open(VER).then(c => c.put(req, copy)); }
        return res;
      }).catch(() => caches.match(req).then(r => r || caches.match('/')).then(r =>
        r || new Response(OFFLINE, { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } })
      ))
    );
    return;
  }
  if (/\.(png|webp|jpg|jpeg|svg|ico|woff2?)$/.test(url.pathname)) {
    e.respondWith(
      caches.match(req).then(hit => {
        const net = fetch(req).then(res => {
          if (res.ok) { const copy = res.clone(); caches.open(VER).then(c => c.put(req, copy)); }
          return res;
        }).catch(() => hit);
        return hit || net;
      })
    );
  }
});
