const CACHE_NAME = 'creatorstudio-v1';
const ASSETS_TO_CACHE = [
  '/',
  '/login',
  '/static/css/style.css',
  '/static/js/main.js',
  '/static/manifest.json',
  '/static/pwa_icons/icon-192.png',
  '/static/pwa_icons/icon-512.png',
  'https://unpkg.com/lucide@latest'
];

// Install Service Worker and cache essential app shell assets
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      console.log('[Service Worker] Caching app shell');
      return cache.addAll(ASSETS_TO_CACHE).catch(err => {
        console.warn('[Service Worker] Failed to pre-cache some assets:', err);
      });
    })
  );
  self.skipWaiting();
});

// Activate Service Worker and clean up old caches
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) => {
      return Promise.all(
        cacheNames.map((cache) => {
          if (cache !== CACHE_NAME) {
            console.log('[Service Worker] Clearing old cache:', cache);
            return caches.delete(cache);
          }
        })
      );
    })
  );
  self.clients.claim();
});

// Fetch network first, fallback to cache, but bypass caching for API/download routes
self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);

  // Bypass cache for API calls, downloads, and socket streams
  if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/downloads/') || url.pathname.startsWith('/logout')) {
    return; // Let browser fetch natively
  }

  event.respondWith(
    fetch(event.request)
      .then((response) => {
        // Cache new successful requests for static resources
        if (response.status === 200 && event.request.method === 'GET' && 
            (url.pathname.startsWith('/static/') || url.pathname === '/')) {
          const responseClone = response.clone();
          caches.open(CACHE_NAME).then((cache) => {
            cache.put(event.request, responseClone);
          });
        }
        return response;
      })
      .catch(() => {
        // Fallback to cache if offline
        return caches.match(event.request);
      })
  );
});
