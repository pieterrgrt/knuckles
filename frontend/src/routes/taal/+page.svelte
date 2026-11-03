<script lang="ts">
	import { TAAL_NAV } from '$lib/navigatie';
	import { nummers, TALEN, woorden } from '$lib/taal';
	import SubNav from '$lib/ui/SubNav.svelte';

	interface Resultaat { id: number; titel: string; artiest: string; album: string; hoes: string }
	let q = $state('');
	let resultaten = $state<Resultaat[]>([]);
	let bezig = $state(false);
	let fout = $state('');
	let filter = $state<string>('alle');

	interface BibNummer { id: number; titel: string; artiest: string; hoes: string; taal: string | null; instrumentaal: boolean }
	let bib = $state<BibNummer[]>([]);
	$effect(() => {
		fetch('/api/bibliotheek/tracks').then((r) => (r.ok ? r.json() : { nummers: [] })).then((d) => (bib = d.nummers)).catch(() => {});
	});
	// bibliotheek (taal uit de tekst, door de werker bepaald) + nummers die je hier zelf opende
	const mijn = $derived.by(() => {
		const eigen = nummers();
		const perId = new Map(eigen.map((n) => [n.id, n]));
		const uitBib = bib
			.filter((b) => !b.instrumentaal)
			.map((b) => {
				const e = perId.get(b.id);
				return { id: b.id, titel: b.titel, artiest: b.artiest, hoes: b.hoes, taal: e?.eigenTaal ? e.taal : b.taal };
			});
		const ids = new Set(uitBib.map((b) => b.id));
		return [...eigen.filter((n) => !ids.has(n.id)), ...uitBib];
	});
	const talen = $derived([...new Set(mijn.map((n) => n.taal ?? '?'))]);
	const zichtbaar = $derived(filter === 'alle' ? mijn : mijn.filter((n) => (n.taal ?? '?') === filter));
	const aantalWoorden = $derived(woorden().length);

	let timer: ReturnType<typeof setTimeout>;
	function typ() {
		clearTimeout(timer);
		timer = setTimeout(zoek, 350);
	}
	async function zoek() {
		fout = '';
		if (q.trim().length < 2) {
			resultaten = [];
			return;
		}
		bezig = true;
		try {
			const r = await fetch(`/api/deezer/zoek?q=${encodeURIComponent(q)}`);
			if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? `HTTP ${r.status}`);
			resultaten = (await r.json()).resultaten;
		} catch (e) {
			fout = e instanceof Error ? e.message : 'Zoeken mislukt';
		} finally {
			bezig = false;
		}
	}
</script>

<main>
	<SubNav items={TAAL_NAV} />
	<h1>Taal</h1>
	<p class="intro">Zoek een nummer, lees de tekst met vertaling en tik de woorden aan die je wilt leren. {aantalWoorden ? `${aantalWoorden} woorden bewaard.` : ''}</p>

	<input class="zoek" type="search" placeholder="Titel of artiest, bv. Mina, Stromae, Rosalía" bind:value={q} oninput={typ} />
	{#if bezig}<p class="zacht">Zoeken…</p>{/if}
	{#if fout}<p class="fout">{fout}</p>{/if}
	{#if resultaten.length}
		<ul class="lijst">
			{#each resultaten as r (r.id)}
				<li><a href="/taal/{r.id}"><img src={r.hoes} alt="" loading="lazy" /><span><strong>{r.titel}</strong><small>{r.artiest} · {r.album}</small></span></a></li>
			{/each}
		</ul>
	{/if}

	{#if mijn.length}
		<h2>Mijn nummers</h2>
		<div class="chips">
			<button class:aan={filter === 'alle'} onclick={() => (filter = 'alle')}>Alle ({mijn.length})</button>
			{#each talen as t (t)}
				<button class:aan={filter === t} onclick={() => (filter = t)}>{TALEN[t] ?? 'Onbekend'} ({mijn.filter((n) => (n.taal ?? '?') === t).length})</button>
			{/each}
		</div>
		<ul class="lijst">
			{#each zichtbaar.slice(0, 300) as n (n.id)}
				<li><a href="/taal/{n.id}"><img src={n.hoes} alt="" loading="lazy" /><span><strong>{n.titel}</strong><small>{n.artiest} · {TALEN[n.taal ?? ''] ?? 'taal onbekend'}</small></span></a></li>
			{/each}
		</ul>
	{:else}
		<p class="zacht">Nummers die je opent, komen hier te staan, gegroepeerd per taal. Zodra je Deezer-bibliotheek is <a href="/muziek/import">geïmporteerd</a>, staat alles hier vanzelf.</p>
	{/if}
</main>

<style>
	.intro, .zacht { color: var(--zacht); }
	.fout { color: var(--fout); }
	.zoek { width: 100%; font: inherit; padding: 0.8rem 1rem; border-radius: 12px; border: 1px solid var(--lijn-sterk); background: var(--kaart); color: var(--inkt); }
	.lijst { list-style: none; padding: 0; margin: 0.6rem 0; }
	.lijst a { display: flex; gap: 0.8rem; align-items: center; padding: 0.5rem 0; border-bottom: 1px solid var(--lijn); text-decoration: none; }
	.lijst img { width: 48px; height: 48px; border-radius: 6px; flex: none; background: var(--vlak); }
	.lijst span { display: flex; flex-direction: column; min-width: 0; }
	.lijst strong, .lijst small { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
	.lijst small { color: var(--zacht); }
	.chips { display: flex; gap: 0.3rem; flex-wrap: wrap; }
	.chips button { font: inherit; font-size: 0.85rem; border: 1px solid var(--lijn); background: var(--kaart); color: var(--inkt); padding: 0.3rem 0.7rem; border-radius: 999px; cursor: pointer; }
	.chips button.aan { background: var(--inkt); color: var(--papier); border-color: var(--inkt); }
</style>
