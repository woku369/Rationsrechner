// Hält die App-Oberfläche offline bereit. API-Aufrufe (/api/...) gehen immer ans Netz;
// die Warteschlange liegt in IndexedDB und wird von der Seite selbst gesendet.
// Hinweis: Über http://<IP>:3007 registrieren Browser den Service Worker in der Regel
// nicht (nur HTTPS/localhost). Die App funktioniert dann trotzdem, solange sie geladen ist.
const CACHE = 'rr-etiketten-v1';
const SHELL = ['/etiketten/', '/etiketten/manifest.json', '/etiketten/icon-192.png', '/etiketten/icon-512.png'];

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)));
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
  );
  self.clients.claim();
});

self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || url.pathname.startsWith('/api/')) return;
  if (!url.pathname.startsWith('/etiketten')) return;

  // Network-first, bei fehlendem Netz aus dem Cache
  event.respondWith(
    fetch(event.request)
      .then(res => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then(c => c.put(event.request, copy));
        }
        return res;
      })
      .catch(() => caches.match(event.request).then(hit => hit || caches.match('/etiketten/')))
  );
});
