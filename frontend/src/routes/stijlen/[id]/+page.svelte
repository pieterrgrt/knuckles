<script lang="ts">
	import { page } from '$app/state';
	import { onMount } from 'svelte';
	import { inhoud } from '$lib/inhoud.svelte';
	import { bibliotheek } from '$lib/muziek/bibliotheek';
	import type { Track } from '$lib/muziek/muziek';
	import { speler } from '$lib/muziek/speler.svelte';
	import TrackRij from '$lib/muziek/TrackRij.svelte';
	import { jaren, markeerGezien, opvolgers, SOORT_NAAM } from '$lib/stijlen';

	const alle = $derived(inhoud.bundel?.stijlen?.knopen ?? []);
	const k = $derived(alle.find((x) => x.id === page.params.id));
	const perId = $derived(new Map(alle.map((x) => [x.id, x])));
	const na = $derived(k ? opvolgers(alle, k.id) : []);
	const mensen = $derived(k ? k.mensen.map((m) => perId.get(m)).filter(Boolean) : []);
	const hoortBij = $derived(k ? alle.filter((x) => x.mensen.includes(k.id)) : []);
	$effect(() => {
		if (k) markeerGezien(k.id);
	});

	// in je bibliotheek: genre-trefwoorden of de componist
	let eigen = $state<Track[]>([]);
	const TREF: Record<string, string[]> = {
		house: ['house'], techno: ['techno'], disco: ['disco'], soul: ['soul'], funk: ['funk'], jazz: ['jazz'], blues: ['blues'],
		hiphop: ['hip hop', 'hip-hop', 'rap'], reggae: ['reggae', 'dub'], punk: ['punk'], newwave: ['new wave', 'synth-pop', 'synthpop'],
		indie: ['indie'], ambient: ['ambient'], dnb: ['drum and bass', 'jungle'], bossanova: ['bossa nova', 'mpb'],
		chanson: ['chanson'], gospel: ['gospel'], rnb: ['rhythm and blues', 'r&b'], rocknroll: ["rock and roll", "rock 'n' roll"],
		barok: ['baroque'], classicisme: ['classical period'], romantiek: ['romantic'], impressionisme: ['impressionism'],
		minimal: ['minimalism', 'minimal'], modernisme: ['modern classical', '20th century classical'], renaissance: ['renaissance'],
		middeleeuwen: ['medieval', 'gregorian chant']
	};
	onMount(async () => {
		const ts = await bibliotheek();
		const id = page.params.id ?? '';
		const knoop = alle.find((x) => x.id === id);
		if (!knoop) return;
		const achternaam = knoop.naam.split(' ').at(-1)!.toLowerCase();
		eigen = ts
			.filter((t) =>
				knoop.soort === 'componist'
					? (t.componist ?? '').toLowerCase().includes(achternaam)
					: knoop.soort === 'artiest'
						? t.artiest.toLowerCase().includes(knoop.naam.toLowerCase())
						: (TREF[id] ?? [knoop.naam.toLowerCase()]).some((w) => t.genres.some((g) => g.includes(w)))
			)
			.slice(0, 8);
	});
	const KENMERK = [['instrumenten', 'Instrumenten'], ['harmonie', 'Harmonie'], ['ritme', 'Ritme'], ['klank', 'Klank']] as const;
</script>

<main>
	<a class="terug" href="/stijlen">‹ Stijlen</a>
	{#if k}
		<p class="label">{SOORT_NAAM[k.soort]} · {jaren(k)} · {k.plaats.naam}</p>
		<h1>{k.naam}</h1>
		<p class="context">{k.context}</p>

		<h2>Luister</h2>
		{#if speler.fout}<p class="fout">{speler.fout}</p>{/if}
		<ul class="voorbeelden">
			{#each k.voorbeelden.filter((v) => v.deezer) as v (v.deezer)}
				<li>
					<button class="speel" onclick={() => speler.speel(v.deezer!)}>{speler.speelt === v.deezer ? '❚❚' : speler.laden === v.deezer ? '…' : '▶'}</button>
					<span>{v.gevonden ?? v.zoek}</span>
					<a href="https://www.deezer.com/track/{v.deezer}" target="_blank" rel="noopener" aria-label="Open in Deezer">↗</a>
				</li>
			{/each}
		</ul>

		<h2>Let op</h2>
		<ul class="letop">{#each k.letop as l (l)}<li>{l}</li>{/each}</ul>

		<h2>Kenmerken</h2>
		<dl>
			{#each KENMERK as [sleutel, label] (sleutel)}<dt>{label}</dt><dd>{k.kenmerken[sleutel]}</dd>{/each}
		</dl>

		{#if k.invloeden.length || na.length}
			<h2>Stamboom</h2>
			{#if k.invloeden.length}<p><span class="zacht">Kwam voort uit</span> {#each k.invloeden as i, n (i)}{n ? ', ' : ''}<a href="/stijlen/{i}">{perId.get(i)?.naam}</a>{/each}</p>{/if}
			{#if na.length}<p><span class="zacht">Beïnvloedde</span> {#each na as x, n (x.id)}{n ? ', ' : ''}<a href="/stijlen/{x.id}">{x.naam}</a>{/each}</p>{/if}
		{/if}
		{#if mensen.length}<p><span class="zacht">Namen</span> {#each mensen as m, n (m!.id)}{n ? ', ' : ''}<a href="/stijlen/{m!.id}">{m!.naam}</a>{/each}</p>{/if}
		{#if hoortBij.length}<p><span class="zacht">Hoort bij</span> {#each hoortBij as m, n (m.id)}{n ? ', ' : ''}<a href="/stijlen/{m.id}">{m.naam}</a>{/each}</p>{/if}

		{#if eigen.length}
			<h2>In jouw bibliotheek</h2>
			<ul class="eigen">{#each eigen as t (t.id)}<TrackRij {t} />{/each}</ul>
		{/if}
	{:else if inhoud.bundel}
		<p>Deze stijl bestaat niet.</p>
	{/if}
</main>

<style>
	.terug { text-decoration: none; color: var(--zacht); }
	.context { font-size: 1.05rem; max-width: 62ch; }
	.zacht { color: var(--zacht); }
	.fout { color: var(--fout); }
	.voorbeelden, .eigen { list-style: none; padding: 0; margin: 0; }
	.voorbeelden li { display: flex; align-items: center; gap: 0.7rem; padding: 0.45rem 0; border-bottom: 1px solid var(--lijn); }
	.voorbeelden span { flex: 1; min-width: 0; font-size: 0.92rem; }
	.voorbeelden a { text-decoration: none; color: var(--zacht); }
	.speel { width: 38px; height: 38px; flex: none; border-radius: 50%; border: 0; background: var(--rood); color: #fff; cursor: pointer; }
	.letop li { margin: 0.2rem 0; }
	dl { display: grid; grid-template-columns: 7rem 1fr; gap: 0.4rem 0.8rem; margin: 0; }
	dt { color: var(--zacht); font-size: 0.9rem; }
	dd { margin: 0; }
</style>
