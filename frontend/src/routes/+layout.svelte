<script lang="ts">
	import '../app.css';
	import { page } from '$app/state';
	import { inhoud } from '$lib/inhoud.svelte';
	import { opslag } from '$lib/opslag.svelte';
	import Logo from '$lib/ui/Logo.svelte';
	import { onMount } from 'svelte';

	let { children } = $props();
	let fase = $state<'laden' | 'login' | 'klaar'>('laden');
	let wachtwoord = $state('');
	let fout = $state('');

	async function start() {
		opslag.laad();
		inhoud.laadUitCache();
		let ingelogd: boolean | null = null;
		try {
			const r = await fetch('/api/me');
			ingelogd = r.ok ? (await r.json()).ingelogd : null;
		} catch {
			ingelogd = null; // offline
		}
		if (ingelogd === false) {
			fase = 'login';
			return;
		}
		if (ingelogd) {
			opslag.start();
			await inhoud.ververs();
		}
		fase = inhoud.bundel ? 'klaar' : ingelogd === null ? 'laden' : 'klaar';
	}

	async function login(e: SubmitEvent) {
		e.preventDefault();
		fout = '';
		const r = await fetch('/api/login', {
			method: 'POST',
			headers: { 'content-type': 'application/json' },
			body: JSON.stringify({ wachtwoord })
		});
		if (!r.ok) {
			fout = (await r.json().catch(() => ({}))).detail ?? 'Inloggen mislukt';
			return;
		}
		wachtwoord = '';
		await start();
	}

	onMount(() => {
		void start();
		if ('serviceWorker' in navigator && !import.meta.env.DEV) {
			navigator.serviceWorker.register('/service-worker.js', { type: 'module' }).catch(() => {});
		}
	});

	const NAV = [
		{ href: '/', label: 'Vandaag', icoon: 'M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18zm0 6a3 3 0 1 1 0 6a3 3 0 0 1 0-6z' },
		{ href: '/leren', label: 'Leren', icoon: 'M4 5h7a3 3 0 0 1 3 3v12a2 2 0 0 0-2-2H4zM20 5h-4a3 3 0 0 0-2 .8V20a2 2 0 0 1 2-2h4z' },
		{ href: '/oefenen', label: 'Oefenen', icoon: 'M3 14v-4M7 18V6M11 15V9M15 20V4M19 16V8' },
		{ href: '/instrument', label: 'Instrument', icoon: 'M3 5h18v14H3zM8 5v9M13 5v9M18 5v9M6.5 5v5M11.5 5v5' },
		{ href: '/meer', label: 'Meer', icoon: 'M5 12h.01M12 12h.01M19 12h.01' }
	];
	const actief = (href: string) => (href === '/' ? page.url.pathname === '/' : page.url.pathname.startsWith(href));
</script>

{#if fase === 'laden'}
	<div class="midden"><Logo maat={72} draait /><p class="label">Knuckles</p></div>
{:else if fase === 'login'}
	<form class="midden login" onsubmit={login}>
		<Logo maat={96} />
		<h1>Knuckles</h1>
		<input type="password" bind:value={wachtwoord} placeholder="Wachtwoord" autocomplete="current-password" />
		<button class="knop-groot" type="submit">Inloggen</button>
		{#if fout}<p class="fout">{fout}</p>{/if}
	</form>
{:else}
	{@render children()}
	<nav>
		{#each NAV as n (n.href)}
			<a href={n.href} class:actief={actief(n.href)}>
				<svg viewBox="0 0 24 24" aria-hidden="true"><path d={n.icoon} /></svg>
				<span>{n.label}</span>
			</a>
		{/each}
	</nav>
{/if}

<style>
	.midden { min-height: 100dvh; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.8rem; padding: 2rem; }
	.login { max-width: 340px; margin: 0 auto; }
	.login input { width: 100%; font: inherit; padding: 0.8rem 1rem; border-radius: 10px; border: 1px solid var(--lijn-sterk); background: var(--kaart); color: var(--inkt); }
	.fout { color: var(--fout); }
	nav {
		position: fixed; bottom: 0; left: 0; right: 0; z-index: 10;
		display: flex; justify-content: space-around;
		background: color-mix(in srgb, var(--papier) 88%, transparent);
		backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
		border-top: 1px solid var(--lijn);
		padding: 0.4rem 0.3rem calc(env(safe-area-inset-bottom) + 0.3rem);
	}
	nav a { display: flex; flex-direction: column; align-items: center; gap: 2px; text-decoration: none; color: var(--zacht); font-size: 0.68rem; font-weight: 600; padding: 0.2rem 0.5rem; min-width: 56px; }
	nav svg { width: 24px; height: 24px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
	nav a.actief { color: var(--inkt); }
	nav a.actief svg { stroke: var(--rood); }
</style>
