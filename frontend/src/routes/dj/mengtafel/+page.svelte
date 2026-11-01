<script lang="ts">
	import { onDestroy } from 'svelte';
	import { audio } from '$lib/audio';
	import { TRACKS } from '$lib/dj/arrangement';
	import { crossCurve, Deck } from '$lib/dj/deck';
	import DeckPaneel from '$lib/dj/DeckPaneel.svelte';
	import { DJ_NAV } from '$lib/navigatie';
	import SubNav from '$lib/ui/SubNav.svelte';

	let decks = $state<[Deck, Deck] | null>(null);
	let x = $state(0.5);

	function aan() {
		audio();
		decks = [new Deck(TRACKS[0]), new Deck(TRACKS[1])];
		zetCross();
	}
	function zetCross() {
		if (!decks) return;
		const [a, b] = crossCurve(x);
		decks[0].crossfader(a);
		decks[1].crossfader(b);
	}
	/** Start op de volgende tel van het andere deck (quantize), anders meteen. */
	function startOp(i: 0 | 1) {
		if (!decks) return;
		const ander = decks[1 - i];
		if (ander.speelt) {
			const c = audio();
			const tel = Math.ceil(ander.telOp(c.currentTime + 0.05));
			decks[i].start(0, ander.tijdVan(tel));
		} else decks[i].start(0);
	}
	onDestroy(() => decks?.forEach((d) => d.vernietig()));
</script>

<main>
	<SubNav items={DJ_NAV} />
	<h1>Mengtafel</h1>
	{#if !decks}
		<p>Twee decks met gesynthetiseerde tracks: kies een plaat, zet de pitch, duw bij, speel met de EQ en de crossfader. Een deck dat je start terwijl het andere loopt, valt op de eerstvolgende tel in (quantize); het tempo moet je zelf gelijkzetten.</p>
		<button class="knop-groot rood" onclick={aan}>Mengtafel aanzetten</button>
	{:else}
		<DeckPaneel deck={decks[0]} naam="A" kiesTrack eq onstart={() => startOp(0)} />
		<label class="cross">
			<span>A</span>
			<input type="range" min="0" max="1" step="0.01" bind:value={x} oninput={zetCross} aria-label="Crossfader" />
			<span>B</span>
		</label>
		<DeckPaneel deck={decks[1]} naam="B" kiesTrack eq onstart={() => startOp(1)} />
		<p class="tip">Tip: start A, start B, zet B met de pitch op hetzelfde tempo als A, draai het laag van B dicht en schuif de crossfader naar het midden. Wissel op de 1 van een nieuwe frase het laag om: dat is een bas-swap.</p>
	{/if}
</main>

<style>
	.cross { display: flex; align-items: center; gap: 0.6rem; margin: 0.2rem 0 0.9rem; font-weight: 700; }
	.cross input { flex: 1; accent-color: var(--rood); }
	.tip { color: var(--zacht); font-size: 0.9rem; }
</style>
