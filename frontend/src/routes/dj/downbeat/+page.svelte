<script lang="ts">
	import { onDestroy } from 'svelte';
	import { audio } from '$lib/audio';
	import { TRACKS } from '$lib/dj/arrangement';
	import { Deck } from '$lib/dj/deck';
	import OefenKop from '$lib/dj/OefenKop.svelte';
	import { DjOefening, latentie, rnd } from '$lib/dj/oefenstand.svelte';

	const o = new DjOefening('dj-downbeat');
	const NODIG = 4;
	const MARGE = 0.12; // seconden

	let deck = $state<Deck | null>(null);
	let tikken = $state<{ goed: boolean; tel: number; afwijking: number }[]>([]);
	let klaar = $state(false);

	function ronde() {
		deck?.vernietig();
		tikken = [];
		klaar = false;
		const t = TRACKS[rnd(0, TRACKS.length - 1)];
		deck = new Deck({ ...t, hint: o.niveau?.hint ?? 'bekken', opbouw: false });
		// start ergens midden in een maat: tel 2, 3 of 4 van een willekeurige maat
		deck.start(rnd(1, 6) * 4 + rnd(1, 3));
	}

	function tik() {
		if (!deck || klaar) return;
		const c = audio();
		const tel = deck.telOp(c.currentTime - latentie(c));
		const dichtst = Math.round(tel);
		const afwijking = ((tel - dichtst) * 60) / deck.tempo;
		const goed = dichtst % 4 === 0 && Math.abs(afwijking) <= MARGE;
		tikken = [...tikken, { goed, tel: dichtst, afwijking }];
		if (tikken.length >= NODIG) {
			klaar = true;
			o.resultaat(tikken.filter((x) => x.goed).length >= NODIG - 1);
			setTimeout(() => deck?.stop(), 1200);
		}
	}
	const beschrijf = (x: { goed: boolean; tel: number; afwijking: number }) => {
		const telInMaat = (((x.tel % 4) + 4) % 4) + 1;
		const ms = Math.round(x.afwijking * 1000);
		const wanneer = Math.abs(ms) <= 25 ? 'precies' : ms < 0 ? `${-ms} ms te vroeg` : `${ms} ms te laat`;
		return telInMaat === 1 ? `de 1, ${wanneer}` : `tel ${telInMaat} (${wanneer})`;
	};
	onDestroy(() => deck?.vernietig());
</script>

<main>
	<OefenKop {o} />
	{#if o.oef}
		{#if !deck}
			<p>{o.oef.uitleg}</p>
			<p class="zacht">Drie van de vier tikken goed telt als geslaagd. Tik in de maat mee, maar alleen op de 1.</p>
			<button class="knop-groot rood" onclick={ronde}>Start</button>
			<details>
				<summary>Ander niveau</summary>
				{#each o.oef.niveaus as n, i (i)}<button class="niv" class:huidig={i === o.st.niveau} onclick={() => o.kiesNiveau(i)}>{i + 1}. {n.naam}</button>{/each}
			</details>
		{:else}
			<button class="een" disabled={klaar} onpointerdown={(e) => { e.preventDefault(); tik(); }}>
				<span class="flyer">1</span>
				<small>{klaar ? 'klaar' : `tik op de 1 · ${tikken.length}/${NODIG}`}</small>
			</button>
			<ol class="tikken">
				{#each tikken as x, i (i)}<li class:goed={x.goed}>{x.goed ? '✓' : '✗'} {beschrijf(x)}</li>{/each}
			</ol>
			{#if klaar}
				<button class="knop-groot" onclick={ronde}>Volgende</button>
			{/if}
		{/if}
	{/if}
</main>

<style>
	.zacht { color: var(--zacht); }
	.een { display: flex; flex-direction: column; align-items: center; justify-content: center; width: 210px; height: 210px; margin: 1.5rem auto; border-radius: 50%; border: 0; background: var(--vinyl); color: #fff; box-shadow: inset 0 0 0 60px var(--vinyl), inset 0 0 0 105px var(--rood); cursor: pointer; touch-action: manipulation; user-select: none; -webkit-user-select: none; }
	.een:active:not(:disabled) { transform: scale(0.97); }
	.een span { font-size: 4rem; line-height: 1; }
	.een small { font-size: 0.8rem; opacity: 0.85; }
	.een:disabled { opacity: 0.6; }
	.tikken { list-style: none; padding: 0; }
	.tikken li { padding: 0.35rem 0; border-bottom: 1px solid var(--lijn); color: var(--fout); }
	.tikken li.goed { color: var(--goed); }
	details { margin-top: 1.2rem; color: var(--zacht); }
	.niv { display: block; font: inherit; background: none; border: 0; color: var(--inkt); padding: 0.4rem 0; cursor: pointer; }
	.niv.huidig { font-weight: 700; color: var(--rood); }
</style>
