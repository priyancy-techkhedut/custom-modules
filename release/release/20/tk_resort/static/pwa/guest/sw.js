/* The guest app's service worker: shows the resort's notifications and opens the app on a tap. It caches
 * nothing (the stay is always read live). */
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

self.addEventListener("push", (event) => {
    let message = { title: "", options: {} };
    try {
        message = event.data.json();
    } catch {
        message.title = event.data ? event.data.text() : "";
    }
    event.waitUntil(self.registration.showNotification(message.title || "", message.options || {}));
});

self.addEventListener("notificationclick", (event) => {
    event.notification.close();
    const url = (event.notification.data && event.notification.data.url) || "/";
    event.waitUntil((async () => {
        const windows = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
        const open = windows.find((client) => client.url.split("#")[0] === new URL(url, self.location.origin).href.split("#")[0]);
        if (open) {
            await open.focus();
            return open.navigate(url);
        }
        return self.clients.openWindow(url);
    })());
});
