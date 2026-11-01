<script lang="ts">
	import { onDestroy } from 'svelte';
	import { audio } from '$lib/audio';
	import { TRACKS } from '$lib/dj/arrangement';
	import { Deck } from '$lib/dj/deck';
	import DeckPaneel from '$lib/dj/DeckPaneel.svelte';
	import OefenKop from '$lib/dj/OefenKop.svelte';
	import { DjOefening, rnd } from '$lib/dj/oefenstand.svelte';

	const o = new DjOefening('dj-frase');
	let decks = $state<[Deck, Deck] | null>(null);
	let uitslag = $state<{ goed: boolean; tekst: string } | null>(null);
	let bGestart = $state(false);

	function ronde() {
		decks?.forEach((d) => d.vernietig());
		uitslag = null;
		bGestart = false;
		const ia = rnd(0, TRACKS.length - 1);
		const a = new Deck({ ...TRACKS[ia], opbouw: false });
		const b = new Deck({ ...TRACKS[(ia + rnd(1, TRACKS.length - 1)) % TRACKS.length] });
		b.zetPitch(Math.round((a.track.bpm / b.track.bpm - 1) * 10000) / 100); // B staat al op tempo
		decks = [a, b];
		// A start ergens in maat 2–6 van een frase
		a.start((8 + rnd(1, 5)) * 4);
	}

	function startB() {
		if (!decks || bGestart) return;
		const [a, b] = decks;
		const c = audio();
		const tel = Math.ceil(a.telOp(c.currentTime + 0.03)); // quantize op de volgende tel
		b.start(0, a.tijdVan(tel));
		bGestart = true;
		const inFrase = ((tel % 32) + 32) % 32;
		const goed = inFrase === 0;
		const maat = Math.floor(inFrase / 4) + 1;
		const telInMaat = (inFrase % 4) + 1;
		let tekst: string;
		if (goed) tekst = 'Precies op de 1 van een nieuwe frase: de bekkens vallen samen.';
		else {
			const later = 32 - inFrase;
			const eerder = inFrase;
			const rond = (tellen: number) => (tellen % 4 === 0 ? `${tellen / 4} ${tellen === 4 ? 'maat' : 'maten'}` : `${tellen} tellen`);
			tekst = `B viel in op maat ${maat}, tel ${telInMaat} van de frase van A. ${eerder < later ? `De frase was ${rond(eerder)} eerder begonnen.` : `De volgende frase begon ${rond(later)} later.`}`;
		}
		uitslag = { goed, tekst };
		o.resultaat(goed);
	}
	onDestroy(() => decks?.forEach((d) => d.vernietig()));
</script>

<main>
	<OefenKop {o} />
	{#if o.oef}
		{#if !decks}
			<p>{o.oef.uitleg}</p>
			<p class="zacht">B staat al op het juiste tempo en valt op een tel in. Het gaat erom welke tel: wacht op het einde van de frase (de roffel) en start B op de 1 erna, met het bekken.</p>
			<button class="knop-groot rood" onclick={ronde}>Start deck A</button>
			<details>
				<summary>Ander niveau</summary>
				{#each o.oef.niveaus as n, i (i)}<button class="niv" class:huidig={i === o.st.niveau} onclick={() => o.kiesNiveau(i)}>{i + 1}. {n.naam}</button>{/each}
			</details>
		{:else}
			<DeckPaneel deck={decks[0]} naam="A" teller={o.niveau?.teller ?? 'maten'} />
			<DeckPaneel deck={decks[1]} naam="B" teller={bGestart ? 'maten' : 'geen'} onstart={startB} />
			{#if !bGestart}
				<button class="knop-groot rood" onclick={startB}>Start B</button>
			{/if}
			{#if uitslag}
				<div class="uitleg" class:juist={uitslag.goed}><strong>{uitslag.goed ? 'Op de frase.' : 'Naast de frase.'}</strong> {uitslag.tekst}</div>
				<button class="knop-groot" onclick={ronde}>Volgende</button>
			{/if}
		{/if}
	{/if}
</main>

<style>
	.zacht { color: var(--zacht); }
	.uitleg { margin: 0.6rem 0 1rem; padding: 0.8rem 1rem; border-radius: 10px; background: var(--vlak); border-left: 4px solid var(--fout); }
	.uitleg.juist { border-left-color: var(--goed); }
	details { margin-top: 1.2rem; color: var(--zacht); }
	.niv { display: block; font: inherit; background: none; border: 0; color: var(--inkt); padding: 0.4rem 0; cursor: pointer; }
	.niv.huidig { font-weight: 700; color: var(--rood); }
</style>
