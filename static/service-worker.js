/**
 * Minimal Service Worker for PANGO PWA.
 */
const CACHE_NAME = 'pango-v2';
const urlsToCache = [
  '/',
  '/app/static/manifest.json?v=pango2',
  '/app/static/pango_icon_192.png?v=pango2',
  '/app/static/pango_icon_512.png?v=pango2'
];

self.addEventListener('install', event => {
  self.skipWaiting();
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => cache.addAll(urlsToCache))
      .catch(() => {})
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k)))
    )
  );
});

self.addEventListener('fetch', event => {
  event.respondWith(
    fetch(event.request).catch(() => caches.match(event.request))
  );
});
