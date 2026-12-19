/* Syntatic service worker: cache static files, fall back to /offline for pages. */
const V = "syntatic-{{ asset('css/pages.css').split('v=')[-1] }}";
const SHELL = ["/offline", "{{ asset('css/tokens.css') }}", "{{ asset('css/base.css') }}", "{{ asset('css/shell.css') }}", "{{ asset('css/pages.css') }}", "{{ asset('img/icons.svg') }}"];
self.addEventListener("install", e => { e.waitUntil(caches.open(V).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== "GET" || u.origin !== location.origin || u.pathname.startsWith("/api/")) return;
  if (u.pathname.startsWith("/static/")) {
    e.respondWith(caches.match(r).then(hit => hit || fetch(r).then(res => { const copy = res.clone(); caches.open(V).then(c => c.put(r, copy)); return res; })));
  } else if (r.mode === "navigate") {
    e.respondWith(fetch(r).catch(() => caches.match("/offline")));
  }
});
