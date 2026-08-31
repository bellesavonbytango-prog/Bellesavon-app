const CACHE = "bellesavon-v5";
const FILES = ["./index.html", "./app.js", "./manifest.json", "./icon-192.png", "./icon-512.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(CACHE).then((c) =>
      // Fiecare fisier e pus in cache individual - daca vreunul lipseste sau
      // esueaza, NU blocheaza instalarea service worker-ului pentru restul
      // (o singura resursa lipsa, ex. o iconita, nu mai poate lasa aplicatia
      // "agatata" pe o versiune veche din cache).
      Promise.all(
        FILES.map((f) =>
          fetch(f)
            .then((res) => (res.ok ? c.put(f, res) : null))
            .catch(() => null)
        )
      )
    )
  );
  self.skipWaiting();
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (e) => {
  // Doar cereri GET, doar http(s) - evita interceptarea altor scheme (ex.
  // chrome-extension://) care pot arunca erori in unele browsere.
  if (e.request.method !== "GET" || !e.request.url.startsWith("http")) return;
  e.respondWith(
    caches.match(e.request).then((cached) => {
      if (cached) return cached;
      return fetch(e.request).catch(() => cached);
    })
  );
});
