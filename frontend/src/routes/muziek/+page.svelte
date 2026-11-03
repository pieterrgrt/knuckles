<script lang="ts">
	import { onMount } from 'svelte';
	import { MUZIEK_NAV } from '$lib/navigatie';
	import { api, type Track } from '$lib/muziek/muziek';
	import { speler } from '$lib/muziek/speler.svelte';
	import TrackRij from '$lib/muziek/TrackRij.svelte';
	import SubNav from '$lib/ui/SubNav.svelte';
	import { TALEN } from '$lib/taal';
	import { CAMELOT_CODES } from '$lib/theorie';

	interface Lijst { id: number; naam: string; bron: string; aantal: number }
	let nummers = $state<Track[]>([]);
	let lijsten = $state<Lijst[]>([]);
	let geladen = $state(false);
	let fout = $state('');
	let q = $state('');
	let lijst = $state(0);
	let taal = $state('');
	let camelot = $state('');
	let tempo = $state('');
	let toon = $state(60);

	onMount(async () => {
		try {
			[nummers, lijsten] = await Promise.all([
				api<{ nummers: Track[] }>('/api/bibliotheek/tracks').then((r) => r.nummers),
				api<{ lijsten: Lijst[] }>('/api/bibliotheek/lijsten').then((r) => r.lijsten)
			]);
		} catch (e) {
			fout = e instanceof Error ? e.message : 'Laden mislukt';
		}
		geladen = true;
	});

	const talen = $derived([...new Set(nummers.map((n) => n.taal).filter(Boolean))] as string[]);
	const TEMPI: Record<string, [number, number]> = { traag: [0, 90], midden: [90, 115], house: [115, 130], snel: [130, 999] };
	const zichtbaar = $derived.by(() => {
		const z = q.trim().toLowerCase();
		return nummers.filter((n) => {
			if (z && !`${n.titel} ${n.artiest} ${n.album} ${n.genres.join(' ')}`.toLowerCase().includes(z)) return false;
			if (lijst && !n.lijsten?.includes(lijst)) return false;
			if (taal && (taal === 'instrumentaal' ? !n.instrumentaal : n.taal !== taal)) return false;
			if (camelot && n.camelot !== camelot) return false;
			if (tempo) {
				const [a, b] = TEMPI[tempo];
				const opties = [n.tempo, n.tempo_alt].filter((x): x is number => !!x && (n.tempo_zeker ?? 0) >= 0.45);
				if (!opties.some((x) => x >= a && x < b)) return false;
			}
			return true;
		});
	});
	$effect(() => {
		void zichtbaar;
		toon = 60;
	});
</script>

<main>
	<SubNav items={MUZIEK_NAV} />
	<h1>Bibliotheek</h1>
	{#if !geladen}
		<p class="zacht">Laden…</p>
	{:else if fout}
		<p class="fout">{fout}</p>
	{:else if !nummers.length}
		<div class="kaart leeg">
			<p>Nog geen bibliotheek. Vul je Deezer-ID in of upload je gegevensexport; daarna verschijnen hier je nummers, met genre, taal, toonsoort en tempo zodra die bekend zijn.</p>
			<a class="knop-groot" href="/muziek/import">Importeren</a>
		</div>
	{:else}
		<input class="zoek" type="search" placeholder="Zoek op titel, artiest of genre" bind:value={q} />
		<div class="filters">
			<select bind:value={lijst}>
				<option value={0}>Alle lijsten ({nummers.length})</option>
				{#each lijsten as l (l.id)}<option value={l.id}>{l.naam} ({l.aantal})</option>{/each}
			</select>
			<select bind:value={taal}>
				<option value="">Elke taal</option>
				{#each talen as t (t)}<option value={t}>{TALEN[t] ?? t}</option>{/each}
				<option value="instrumentaal">Instrumentaal</option>
			</select>
			<select bind:value={camelot}>
				<option value="">Elke toonsoort</option>
				{#each CAMELOT_CODES as c (c)}<option value={c}>{c}</option>{/each}
			</select>
			<select bind:value={tempo}>
				<option value="">Elk tempo</option>
				<option value="traag">&lt; 90 bpm</option>
				<option value="midden">90–115</option>
				<option value="house">115–130</option>
				<option value="snel">≥ 130</option>
			</select>
		</div>
		<p class="zacht klein">{zichtbaar.length} nummers{camelot || tempo ? ' (alleen geanalyseerde nummers met een betrouwbare schatting)' : ''}</p>
		{#if speler.fout}<p class="fout">{speler.fout}</p>{/if}
		<ul class="lijst">
			{#each zichtbaar.slice(0, toon) as t (t.id)}<TrackRij {t} />{/each}
		</ul>
		{#if zichtbaar.length > toon}<button class="knop-rand" onclick={() => (toon += 100)}>Meer tonen</button>{/if}
	{/if}
</main>

<style>
	.zacht { color: var(--zacht); }
	.klein { font-size: 0.85rem; }
	.fout { color: var(--fout); }
	.leeg { display: flex; flex-direction: column; gap: 0.6rem; }
	.leeg p { margin: 0; }
	.zoek { width: 100%; font: inherit; padding: 0.75rem 1rem; border-radius: 12px; border: 1px solid var(--lijn-sterk); background: var(--kaart); color: var(--inkt); }
	.filters { display: grid; grid-template-columns: 1fr 1fr; gap: 0.4rem; margin: 0.5rem 0; }
	select { font: inherit; font-size: 0.9rem; padding: 0.45rem 0.5rem; border-radius: 10px; border: 1px solid var(--lijn); background: var(--kaart); color: var(--inkt); min-width: 0; }
	.lijst { list-style: none; padding: 0; margin: 0 0 1rem; }
</style>
