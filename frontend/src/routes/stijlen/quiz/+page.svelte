<script lang="ts">
	import { onDestroy } from 'svelte';
	import { kies, verwerk, type Gevolg, type OefenStand } from '$lib/adaptief';
	import { inhoud, type Stijl } from '$lib/inhoud.svelte';
	import { opslag, telAntwoord, vandaag } from '$lib/opslag.svelte';
	import { opties as maakOpties, telQuiz } from '$lib/stijlen';
	import { stand as leesStand } from '$lib/voortgang';

	const SLEUTEL = 'stijlen-quiz';
	const niveaus = $derived(inhoud.bundel?.stijlen?.quiz.niveaus ?? []);
	const perId = $derived(new Map((inhoud.bundel?.stijlen?.knopen ?? []).map((k) => [k.id, k])));
	let st = $state<OefenStand>(leesStand(SLEUTEL));
	const niveau = $derived(niveaus[Math.min(st.niveau, Math.max(0, niveaus.length - 1))]);

	interface Vraag { goed: Stijl; opties: Stijl[]; deezer: number; gevonden: string }
	let vraag = $state<Vraag | null>(null);
	let antwoord = $state<string | null>(null);
	let melding = $state<Gevolg>(null);
	let sessie = $state({ goed: 0, totaal: 0 });
	let vorige: string[] = [];
	let fout = $state('');
	let laden = $state(false);
	let speelt = $state(false);
	let audio: HTMLAudioElement | null = null;

	function speler() {
		if (!audio) {
			audio = new Audio();
			audio.onplay = () => (speelt = true);
			audio.onpause = () => (speelt = false);
		}
		return audio;
	}

	async function nieuw() {
		if (!niveau) return;
		fout = '';
		antwoord = null;
		melding = null;
		const metVoorbeeld = niveau.opties.filter((o) => perId.get(o)?.voorbeelden.some((v) => v.deezer));
		const id = kies(metVoorbeeld, st, vorige);
		vorige = [...vorige, id].slice(-3);
		const goed = perId.get(id)!;
		const vs = goed.voorbeelden.filter((v) => v.deezer);
		const v = vs[Math.floor(Math.random() * vs.length)];
		vraag = { goed, opties: maakOpties(niveau, id).map((o) => perId.get(o)!), deezer: v.deezer!, gevonden: v.gevonden ?? v.zoek };
		await speel();
	}

	async function speel() {
		if (!vraag) return;
		const a = speler();
		if (speelt) {
			a.pause();
			return;
		}
		laden = true;
		try {
			// verse link: previews verlopen na een kwartier
			const r = await fetch(`/api/deezer/track/${vraag.deezer}`);
			const t = r.ok ? await r.json() : null;
			if (!t?.preview) throw new Error('Dit fragment is nu niet beschikbaar; neem een ander.');
			a.src = t.preview;
			a.currentTime = 0;
			await a.play();
		} catch (e) {
			fout = e instanceof Error ? e.message : 'Afspelen mislukt';
		} finally {
			laden = false;
		}
	}

	function beantwoord(id: string) {
		if (!vraag || antwoord) return;
		antwoord = id;
		const juist = id === vraag.goed.id;
		const [n, gevolg] = verwerk(st, vraag.goed.id, juist, niveaus.length, vandaag());
		st = n;
		opslag.zet(`oef:${SLEUTEL}`, st);
		telAntwoord(juist);
		telQuiz(vraag.goed.id, juist);
		sessie = { goed: sessie.goed + (juist ? 1 : 0), totaal: sessie.totaal + 1 };
		melding = gevolg;
	}

	function kiesNiveau(i: number) {
		st = { ...st, niveau: i, recent: [] };
		opslag.zet(`oef:${SLEUTEL}`, st);
		vraag = null;
		audio?.pause();
	}
	onDestroy(() => audio?.pause());
	const gekozen = $derived(antwoord ? perId.get(antwoord) : null);
</script>

<main>
	<a class="terug" href="/stijlen">‹ Stijlen</a>
	<h1>Herkenningsquiz</h1>
	{#if niveau}
		<p class="intro">Luister naar het fragment en kies. Je begint met grote contrasten; bij 10 van de 12 goed gaat het niveau omhoog, naar fijnere onderscheidingen.</p>
		<div class="niveaus">
			{#each niveaus as n, i (n.naam)}
				<button class:aan={i === st.niveau} onclick={() => kiesNiveau(i)} disabled={i > st.hoogste + 1}>{i + 1}. {n.naam}</button>
			{/each}
		</div>

		{#if !vraag}
			<button class="knop-groot rood" onclick={nieuw}>Start</button>
		{:else}
			<div class="kaart speler">
				<button class="plaat" class:draait={speelt} onclick={speel} aria-label="Fragment afspelen">{laden ? '…' : speelt ? '❚❚' : '▶'}</button>
				<div>
					<p class="label">{niveau.naam}</p>
					<p class="flyer vraag">{niveau.vraag}</p>
					{#if sessie.totaal}<p class="zacht">{sessie.goed} van {sessie.totaal} goed</p>{/if}
				</div>
			</div>
			{#if fout}<p class="fout">{fout}</p>{/if}

			<div class="opties">
				{#each vraag.opties as o (o.id)}
					<button class:goed={antwoord && o.id === vraag.goed.id} class:fout={antwoord === o.id && o.id !== vraag.goed.id} onclick={() => beantwoord(o.id)} disabled={!!antwoord}>{o.naam}</button>
				{/each}
			</div>

			{#if antwoord}
				<div class="kaart uitleg">
					<p class="label">{antwoord === vraag.goed.id ? 'Goed' : `Het was ${vraag.goed.naam}`}</p>
					<p>{vraag.goed.herken}</p>
					{#if gekozen && gekozen.id !== vraag.goed.id}
						<p class="zacht"><strong>{gekozen.naam}</strong> zou je herkennen aan: {gekozen.letop.slice(0, 2).join('; ').toLowerCase()}.</p>
					{/if}
					<p class="zacht klein">Fragment: {vraag.gevonden} · <a href="/stijlen/{vraag.goed.id}">meer over {vraag.goed.naam}</a></p>
					{#if melding === 'omhoog'}<p class="goed-tekst">Niveau omhoog: {niveau.naam}.</p>{/if}
					{#if melding === 'omlaag'}<p class="zacht">Een niveau terug, om de basis te versterken.</p>{/if}
					<button class="knop-groot" onclick={nieuw}>Volgende</button>
				</div>
			{/if}
		{/if}
	{/if}
</main>

<style>
	.terug { text-decoration: none; color: var(--zacht); }
	.intro, .zacht { color: var(--zacht); }
	.klein { font-size: 0.82rem; }
	.fout { color: var(--fout); }
	.goed-tekst { color: var(--goed); font-weight: 700; }
	.niveaus { display: flex; gap: 0.3rem; overflow-x: auto; margin-bottom: 1rem; padding-bottom: 0.3rem; }
	.niveaus button { flex: none; font: inherit; font-size: 0.82rem; border: 1px solid var(--lijn); background: var(--kaart); color: var(--inkt); padding: 0.3rem 0.7rem; border-radius: 999px; cursor: pointer; }
	.niveaus button.aan { background: var(--inkt); color: var(--papier); }
	.niveaus button:disabled { opacity: 0.4; }
	.speler { display: flex; gap: 1rem; align-items: center; }
	.speler p { margin: 0; }
	.vraag { font-size: 1.3rem; }
	.plaat { width: 84px; height: 84px; flex: none; border-radius: 50%; border: 0; color: #fff; font-size: 1.3rem; cursor: pointer;
		background: radial-gradient(circle, var(--rood) 0 22%, var(--vinyl) 23% 100%); }
	.plaat.draait { animation: draai 1.8s linear infinite; }
	@keyframes draai { to { transform: rotate(360deg); } }
	.opties { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; margin: 1rem 0; }
	.opties button { font: inherit; font-weight: 700; padding: 0.9rem 0.5rem; border-radius: 12px; border: 1px solid var(--lijn-sterk); background: var(--kaart); color: var(--inkt); cursor: pointer; }
	.opties button.goed { background: var(--goed); color: #fff; border-color: var(--goed); }
	.opties button.fout { background: var(--fout); color: #fff; border-color: var(--fout); }
	.uitleg { display: flex; flex-direction: column; gap: 0.4rem; }
	.uitleg p { margin: 0; }
</style>
