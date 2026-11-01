<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Deck } from '$lib/dj/deck';
	import { TRACKS, type Track } from '$lib/dj/arrangement';
	import DeckPaneel from '$lib/dj/DeckPaneel.svelte';

	interface Props { label?: string; bpm?: number; toon?: string; teller?: boolean; hint?: Track['hint'] }
	let { label = '', bpm = 124, toon = 'Am', teller = true, hint = 'frase' }: Props = $props();
	let deck = $state<Deck | null>(null);
	function maak() {
		deck = new Deck({ ...TRACKS[0], naam: label || 'Voorbeeld', bpm, toon, hint });
		deck.start(0);
	}
	onDestroy(() => deck?.vernietig());
</script>

<div class="blok-track">
	{#if deck}
		<DeckPaneel {deck} naam="▶" teller={teller ? 'maten' : 'geen'} />
	{:else}
		<button class="knop" onclick={maak}>
			<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z" /></svg>
			<span>{label || 'Speel'} <small>· {bpm} BPM</small></span>
		</button>
	{/if}
</div>

<style>
	.blok-track { margin: 1rem 0; }
	.knop { display: inline-flex; align-items: center; gap: 0.55rem; background: var(--kaart); border: 1px solid var(--lijn); border-radius: 999px; padding: 0.45rem 1rem 0.45rem 0.55rem; color: var(--inkt); font: inherit; cursor: pointer; }
	.knop svg { width: 26px; height: 26px; fill: #fff; background: var(--rood); border-radius: 50%; padding: 5px; }
	small { color: var(--zacht); }
</style>
