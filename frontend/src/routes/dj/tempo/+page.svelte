<script lang="ts">
	import { onDestroy } from 'svelte';
	import { audio } from '$lib/audio';
	import { TRACKS } from '$lib/dj/arrangement';
	import { crossCurve, Deck } from '$lib/dj/deck';
	import DeckPaneel from '$lib/dj/DeckPaneel.svelte';
	import OefenKop from '$lib/dj/OefenKop.svelte';
	import { DjOefening, rnd } from '$lib/dj/oefenstand.svelte';

	const o = new DjOefening('dj-tempo');
	let decks = $state<[Deck, Deck] | null>(null);
	let uitslag = $state<{ goed: boolean; a: number; b: number } | null>(null);
	let x = $state(0.5);

	function ronde() {
		decks?.forEach((d) => d.vernietig());
		uitslag = null;
		const n = o.niveau;
		const [ta, tb] = [rnd(0, TRACKS.length - 1), rnd(0, TRACKS.length - 1)];
		const a = new Deck({ ...TRACKS[ta], hint: 'geen', opbouw: false });
		// B begint met een tempoverschil van ongeveer `verschil` procent, omhoog of omlaag
		const procent = (n?.verschil ?? 3) * (0.7 + Math.random() * 0.5) * (Math.random() < 0.5 ? -1 : 1);
		const bpmB = Math.round(a.track.bpm * (1 + procent / 100) * 10) / 10;
		const b = new Deck({ ...TRACKS[tb === ta ? (tb + 1) % TRACKS.length : tb], bpm: bpmB, hint: 'geen', opbouw: false });
		decks = [a, b];
		zetCross();
		const c = audio();
		a.start(0, c.currentTime + 0.1);
		// B valt in op de 1 van de tweede maat van A: zelfde fase, ander tempo → je hoort ze uit elkaar lopen
		b.start(0, a.tijdVan(4));
	}
	function zetCross() {
		if (!decks) return;
		const [ga, gb] = crossCurve(x);
		decks[0].crossfader(ga);
		decks[1].crossfader(gb);
	}
	function klaar() {
		if (!decks || uitslag) return;
		const [a, b] = decks;
		const goed = Math.abs(a.tempo - b.tempo) <= (o.niveau?.tolerantie ?? 0.3);
		uitslag = { goed, a: a.tempo, b: b.tempo };
		o.resultaat(goed);
	}
	function stop() {
		decks?.forEach((d) => d.vernietig());
		decks = null;
	}
	onDestroy(stop);
</script>

<main>
	<OefenKop {o} />
	{#if o.oef}
		{#if !decks}
			<p>{o.oef.uitleg}</p>
			<p class="zacht">Luister naar de galop van de twee bassdrums. Duw deck B even vooruit: wordt het erger, dan is B te snel. Gebruik een koptelefoon als je kunt.</p>
			<button class="knop-groot rood" onclick={ronde}>Start</button>
			<details>
				<summary>Ander niveau</summary>
				{#each o.oef.niveaus as n, i (i)}<button class="niv" class:huidig={i === o.st.niveau} onclick={() => o.kiesNiveau(i)}>{i + 1}. {n.naam}</button>{/each}
			</details>
		{:else}
			<DeckPaneel deck={decks[0]} naam="A" toonBpm={!!uitslag} teller="tellen" />
			<label class="cross"><span>A</span><input type="range" min="0" max="1" step="0.01" bind:value={x} oninput={zetCross} aria-label="Crossfader" /><span>B</span></label>
			<DeckPaneel deck={decks[1]} naam="B" toonBpm={!!uitslag} teller="tellen" toonTrack={!!uitslag} />
			{#if uitslag}
				<div class="uitleg" class:juist={uitslag.goed}>
					<strong>{uitslag.goed ? 'Gelijk.' : 'Nog niet gelijk.'}</strong>
					A liep op {uitslag.a.toFixed(2)} BPM, B op {uitslag.b.toFixed(2)}: een verschil van {Math.abs(uitslag.a - uitslag.b).toFixed(2)} BPM
					(binnen {o.niveau?.tolerantie} telt als gelijk).
				</div>
				<button class="knop-groot" onclick={ronde}>Volgende</button>
				<button class="knop-rand stop" onclick={stop}>Stoppen</button>
			{:else}
				<button class="knop-groot rood" onclick={klaar}>Ze lopen gelijk</button>
			{/if}
		{/if}
	{/if}
</main>

<style>
	.zacht { color: var(--zacht); }
	.cross { display: flex; align-items: center; gap: 0.6rem; margin: 0.2rem 0 0.9rem; font-weight: 700; }
	.cross input { flex: 1; accent-color: var(--rood); }
	.uitleg { margin: 0.6rem 0 1rem; padding: 0.8rem 1rem; border-radius: 10px; background: var(--vlak); border-left: 4px solid var(--fout); }
	.uitleg.juist { border-left-color: var(--goed); }
	.stop { margin-top: 0.6rem; width: 100%; }
	details { margin-top: 1.2rem; color: var(--zacht); }
	.niv { display: block; font: inherit; background: none; border: 0; color: var(--inkt); padding: 0.4rem 0; cursor: pointer; }
	.niv.huidig { font-weight: 700; color: var(--rood); }
</style>
