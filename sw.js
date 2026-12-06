/* Service worker de l'appli Prix Bas Malin.
 * Volontairement minimal : les pages et les prix viennent TOUJOURS du réseau
 * (jamais de vieux prix en cache). Le cache ne sert qu'à afficher une page
 * « hors connexion » propre quand le téléphone n'a pas de réseau.
 */
const CACHE = "pbm-appli-v1";
const OFFLINE_URL = "/hors-connexion.html";
const PRECACHE = [OFFLINE_URL, "/assets/app/icon-192.png", "/assets/logo-sac-prix-malin.svg"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  // Seulement les navigations (ouverture de pages) : tout le reste passe normalement.
  if (req.method !== "GET" || req.mode !== "navigate") return;
  event.respondWith(
    fetch(req).catch(() => caches.match(OFFLINE_URL))
  );
});
