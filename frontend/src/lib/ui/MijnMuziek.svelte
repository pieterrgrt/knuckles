<script lang="ts">
	/* Lesblok ```mijnmuziek: nummers uit je eigen bibliotheek die laten horen waar de les over gaat. */
	import { onMount } from 'svelte';
	import { bibliotheek, zoekIn, type Zoek } from '$lib/muziek/bibliotheek';
	import type { Track } from '$lib/muziek/muziek';
	import TrackRij from '$lib/muziek/TrackRij.svelte';

	let { titel = 'In jouw muziek', max = 5, ...zoek }: Zoek & { titel?: string; max?: number } = $props();
	let gevonden = $state<Track[] | null>(null);
	let totaal = $state(0);
	onMount(async () => {
		const ts = await bibliotheek();
		totaal = ts.length;
		const hits = zoekIn(ts, zoek);
		// eerst de zekerste en vaakst gehoorde
		hits.sort((a, b) => (b.beurten ?? 0) - (a.beurten ?? 0) || (b.progressie_zeker ?? 0) - (a.progressie_zeker ?? 0));
		gevonden = hits.slice(0, max);
	});
</script>

<aside class="mijn">
	<span class="label">{titel}</span>
	{#if gevonden === null}
		<p>…</p>
	{:else if gevonden.length}
		<ul>{#each gevonden as t (t.id)}<TrackRij {t} />{/each}</ul>
	{:else}
		<p>{totaal ? 'Nog geen nummer in je bibliotheek waarbij de analyse dit zeker genoeg hoort.' : 'Zodra je bibliotheek is geïmporteerd en geanalyseerd, staan hier je eigen voorbeelden.'}</p>
	{/if}
</aside>

<style>
	.mijn { border-left: 3px solid var(--blauw); padding: 0.3rem 0 0.3rem 0.9rem; margin: 1.2rem 0; }
	ul { list-style: none; padding: 0; margin: 0.2rem 0 0; }
	p { margin: 0.2rem 0; color: var(--zacht); font-size: 0.9rem; }
</style>
