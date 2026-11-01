<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import { audio } from '$lib/audio';
	import { camelotVan, mooi } from '$lib/theorie';
	import { TRACKS, type Track } from './arrangement';
	import type { Deck } from './deck';

	interface Props {
		deck: Deck;
		naam: string;
		toonBpm?: boolean;
		toonTrack?: boolean;
		kiesTrack?: boolean;
		eq?: boolean;
		teller?: 'maten' | 'tellen' | 'geen';
		bereik?: number;
		onstart?: () => void;
	}
	let { deck, naam, toonBpm = true, toonTrack = true, kiesTrack = false, eq = false, teller = 'maten', bereik = 8, onstart }: Props = $props();

	let pitch = $state(0);
	let speelt = $state(false);
	let tel = $state(-1);
	let track = $state<Track>(TRACKS[0]);
	let vorige: Deck | null = null;
	let banden = $state({ laag: 0, midden: 0, hoog: 0 });
	let vol = $state(1);
	let raf = 0;

	function lus() {
		const c = audio();
		const lat = (c as AudioContext & { outputLatency?: number }).outputLatency ?? c.baseLatency ?? 0;
		if (deck !== vorige) {
			// nieuwe ronde, nieuw deck: weergave en regelaars terugzetten
			vorige = deck;
			banden = { laag: 0, midden: 0, hoog: 0 };
			vol = 1;
		}
		speelt = deck.speelt;
		pitch = deck.pitch;
		track = deck.track;
		tel = deck.speelt ? deck.telOp(c.currentTime - lat) : -1;
		raf = requestAnimationFrame(lus);
	}
	onMount(() => (raf = requestAnimationFrame(lus)));
	onDestroy(() => cancelAnimationFrame(raf));

	function zetPitch(p: number) {
		pitch = Math.max(-bereik, Math.min(bereik, Math.round(p * 100) / 100));
		deck.zetPitch(pitch);
	}
	function startStop() {
		if (deck.speelt) deck.stop();
		else if (onstart) onstart();
		else deck.start(0);
	}
	function kies(t: Track) {
		const liep = deck.speelt;
		deck.stop();
		deck.track = t;
		track = t;
		if (liep) deck.start(0);
	}
	const maatInFrase = $derived(tel < 0 ? 0 : (Math.floor(tel / 4) % 8) + 1);
	const telInMaat = $derived(tel < 0 ? -1 : Math.floor(tel) % 4);
</script>

<section class="deck">
	<header>
		<span class="letter flyer">{naam}</span>
		<span class="titel">
			{#if toonTrack}<strong>{track.naam}</strong><small>{mooi(track.toon)} · {camelotVan(track.toon)}</small>{:else}<strong>Onbekende plaat</strong>{/if}
		</span>
		<span class="bpm flyer">{toonBpm ? deck.tempo.toFixed(1) : '–––'}<small>BPM</small></span>
	</header>

	{#if kiesTrack}
		<div class="tracks">
			{#each TRACKS as t (t.naam)}<button class:aan={track.naam === t.naam} onclick={() => kies(t)}>{t.naam}<small>{t.bpm} · {camelotVan(t.toon)}</small></button>{/each}
		</div>
	{/if}

	{#if teller !== 'geen'}<div class="tellen" aria-hidden="true">
		{#each [0, 1, 2, 3] as i (i)}<i class:aan={telInMaat === i} class:een={i === 0}></i>{/each}
		{#if teller === 'maten'}<span class="maat">{tel < 0 ? '' : `maat ${maatInFrase}/8`}</span>{/if}
	</div>{/if}

	<div class="rij">
		<button class="speel" class:aan={speelt} onclick={startStop} aria-label={speelt ? 'Stop' : 'Start'}>
			<svg viewBox="0 0 24 24"><path d={speelt ? 'M7 6h10v12H7z' : 'M8 5v14l11-7z'} /></svg>
		</button>
		<div class="pitch">
			<label>
				<span>Pitch <b>{pitch >= 0 ? '+' : ''}{pitch.toFixed(2)}%</b></span>
				<input type="range" min={-bereik} max={bereik} step="0.05" value={pitch} oninput={(e) => zetPitch(Number(e.currentTarget.value))} />
			</label>
			<div class="fijn">
				<button onclick={() => zetPitch(pitch - 0.1)}>−0,1</button>
				<button onclick={() => deck.duw(-0.02)} title="Even afremmen">‹ duw</button>
				<button onclick={() => deck.duw(0.02)} title="Even vooruit">duw ›</button>
				<button onclick={() => zetPitch(pitch + 0.1)}>+0,1</button>
			</div>
		</div>
	</div>

	{#if eq}
		<div class="eq">
			{#each ['hoog', 'midden', 'laag'] as const as b (b)}
				<label><span>{b}</span><input type="range" min="-26" max="6" step="1" bind:value={banden[b]} oninput={() => deck.eq(b, banden[b] <= -25 ? -60 : banden[b])} /><small>{banden[b] <= -25 ? 'kill' : `${banden[b] > 0 ? '+' : ''}${banden[b]} dB`}</small></label>
			{/each}
			<label><span>volume</span><input type="range" min="0" max="1" step="0.01" bind:value={vol} oninput={() => deck.volume(vol)} /><small>{Math.round(vol * 100)}%</small></label>
		</div>
	{/if}
</section>

<style>
	.deck { background: var(--vinyl); color: #ede6d8; border-radius: 16px; padding: 0.8rem 0.9rem; margin-bottom: 0.7rem; }
	header { display: flex; align-items: center; gap: 0.7rem; }
	.letter { font-size: 1.8rem; color: var(--rood); width: 1.4rem; }
	.titel { flex: 1; display: flex; flex-direction: column; line-height: 1.2; }
	.titel small, .bpm small { color: #a0978a; font-size: 0.75rem; }
	.bpm { font-size: 1.5rem; display: flex; flex-direction: column; align-items: flex-end; line-height: 1; }
	.tracks { display: flex; gap: 0.3rem; overflow-x: auto; margin: 0.6rem 0 0; scrollbar-width: none; }
	.tracks button { flex: none; display: flex; flex-direction: column; font: inherit; font-size: 0.82rem; background: #2a2622; color: #ede6d8; border: 1px solid #3a3530; border-radius: 8px; padding: 0.3rem 0.6rem; cursor: pointer; text-align: left; }
	.tracks button small { color: #a0978a; font-size: 0.7rem; }
	.tracks button.aan { border-color: var(--rood); }
	.tellen { display: flex; align-items: center; gap: 6px; margin: 0.7rem 0; height: 14px; }
	.tellen i { width: 26px; height: 8px; border-radius: 4px; background: #3a3530; }
	.tellen i.een { background: #5a3034; }
	.tellen i.aan { background: #ede6d8; }
	.tellen i.een.aan { background: var(--rood); }
	.maat { margin-left: auto; font-size: 0.8rem; color: #a0978a; font-variant-numeric: tabular-nums; }
	.rij { display: flex; gap: 0.8rem; align-items: center; }
	.speel { width: 58px; height: 58px; flex: none; border-radius: 50%; border: 2px solid #3a3530; background: #2a2622; display: grid; place-items: center; cursor: pointer; }
	.speel.aan { border-color: var(--rood); }
	.speel svg { width: 24px; height: 24px; fill: #ede6d8; }
	.pitch { flex: 1; }
	.pitch label { display: flex; flex-direction: column; font-size: 0.8rem; color: #a0978a; }
	.pitch b { color: #ede6d8; font-variant-numeric: tabular-nums; }
	input[type='range'] { width: 100%; accent-color: var(--rood); }
	.fijn { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.3rem; margin-top: 0.3rem; }
	.fijn button { font: inherit; font-size: 0.8rem; background: #2a2622; color: #ede6d8; border: 1px solid #3a3530; border-radius: 8px; padding: 0.45rem 0; cursor: pointer; touch-action: manipulation; }
	.eq { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.5rem; margin-top: 0.8rem; }
	.eq label { display: flex; flex-direction: column; align-items: center; font-size: 0.72rem; color: #a0978a; }
	.eq small { font-variant-numeric: tabular-nums; }
</style>
