/// <reference types="@sveltejs/kit" />
/// <reference no-default-lib="true"/>
/// <reference lib="esnext" />
/// <reference lib="webworker" />
/* App-schil en lesinhoud offline. De API (/api/sync) gaat altijd via het netwerk; de app bewaart voortgang zelf. */
import { build, files, version } from '$service-worker';

const sw = self as unknown as ServiceWorkerGlobalScope;
const SHELL = `kn-shell-${version}`;
const INHOUD = 'kn-inhoud';
const ASSETS = [...build, ...files, '/'];

sw.addEventListener('install', (e) => {
	e.waitUntil(caches.open(SHELL).then((c) => c.addAll(ASSETS)).then(() => sw.skipWaiting()));
});

sw.addEventListener('activate', (e) => {
	e.waitUntil(
		caches.keys()
			.then((keys) => Promise.all(keys.filter((k) => k.startsWith('kn-shell-') && k !== SHELL).map((k) => caches.delete(k))))
			.then(() => sw.clients.claim())
	);
});

sw.addEventListener('fetch', (e) => {
	const req = e.request;
	if (req.method !== 'GET') return;
	const url = new URL(req.url);
	if (url.origin !== location.origin) return;

	if (url.pathname === '/api/content') {
		// netwerk eerst (nieuwe lessen), cache als je offline bent
		e.respondWith(
			fetch(req)
				.then((res) => {
					if (res.ok) caches.open(INHOUD).then((c) => c.put(req, res.clone()));
					return res;
				})
				.catch(async () => (await caches.match(req)) ?? Response.error())
		);
		return;
	}
	if (url.pathname.startsWith('/api/') || url.pathname === '/health') return;
	if (ASSETS.includes(url.pathname)) {
		e.respondWith(caches.match(url.pathname).then((hit) => hit ?? fetch(req)));
		return;
	}
	if (req.mode === 'navigate') {
		e.respondWith(fetch(req).catch(async () => (await caches.match('/')) ?? Response.error()));
	}
});
