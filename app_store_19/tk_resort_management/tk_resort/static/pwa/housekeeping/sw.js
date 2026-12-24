/*
 * Service worker of the housekeeping staff app. Copyright TechKhedut, OPL-1.
 * The app itself (page, script, style, icons) is cached so it opens without a connection; the API is never
 * cached: the app keeps its own copy of the tasks and a queue of actions (IndexedDB).
 */
const CACHE = "tk-resort-hk-v10";  // change it with app.js or app.css: phones keep the cached copy until then
const SHELL = [
    "/tk_resort/hk",
    "/tk_resort/static/pwa/housekeeping/app.js",
    "/tk_resort/static/pwa/housekeeping/app.css",
    "/tk_resort/static/pwa/housekeeping/icon-192.png",
];

self.addEventListener("install", (event) => {
    event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
    event.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key))))
        .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (event) => {
    const url = new URL(event.request.url);
    if (event.request.method !== "GET" || url.pathname.startsWith("/tk_resort/hk/api/")) {
        return;   // the API goes to the network; the app queues what cannot be sent
    }
    if (url.pathname === "/tk_resort/hk") {
        // the page: fresh when online, the cached copy when not
        event.respondWith(fetch(event.request).then((response) => {
            const copy = response.clone();
            caches.open(CACHE).then((cache) => cache.put(event.request, copy));
            return response;
        }).catch(() => caches.match(event.request)));
        return;
    }
    if (url.pathname.startsWith("/tk_resort/static/pwa/housekeeping/")) {
        event.respondWith(caches.match(event.request).then((cached) => cached || fetch(event.request)));
    }
});
