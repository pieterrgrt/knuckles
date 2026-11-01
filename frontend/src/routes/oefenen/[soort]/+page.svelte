<script lang="ts">
	import { page } from '$app/state';
	import { onDestroy } from 'svelte';
	import { stilte } from '$lib/audio';
	import { kies, verwerk, type Gevolg, type OefenStand } from '$lib/adaptief';
	import { inhoud } from '$lib/inhoud.svelte';
	import { maakVraag, type Vraag } from '$lib/oefeningen';
	import { opslag, telAntwoord, vandaag } from '$lib/opslag.svelte';
	import { stand as leesStand } from '$lib/voortgang';
	import Klavier from '$lib/ui/Klavier.svelte';
	import Notenbalk from '$lib/ui/Notenbalk.svelte';

	const soort = $derived(page.params.soort ?? '');
	const oef = $derived(inhoud.bundel?.oefeningen[soort]);

	let st = $state<OefenStand>(leesStand(page.params.soort ?? ''));
	let vraag = $state<Vraag | null>(null);
	let antwoord = $state<string | null>(null);
	let vorige: string[] = [];
	let sessie = $state({ goed: 0, totaal: 0 });
	let melding = $state<Gevolg>(null);
	let gestart = $state(false);

	const niveau = $derived(oef?.niveaus[Math.min(st.niveau, (oef?.niveaus.length ?? 1) - 1)]);
	const isNoten = $derived(soort === 'noten');
	const goed = $derived(vraag && antwoord !== null ? vraag.juist(antwoord) : null);

	function nieuw(speel = true) {
		if (!oef || !niveau) return;
		stilte();
		const items = isNoten ? ['x'] : (niveau.items ?? []);
		const item = kies(items, st, vorige);
		vraag = maakVraag(soort, niveau, item);
		vorige = [...vorige, vraag.item].slice(-3);
		antwoord = null;
		if (speel && !isNoten) setTimeout(() => vraag?.speel?.(), 150);
	}

	function start() {
		gestart = true;
		nieuw();
	}

	function beantwoord(id: string) {
		if (!vraag || antwoord !== null || !oef) return;
		antwoord = id;
		const juist = vraag.juist(id);
		const [nieuweStand, gevolg] = verwerk(st, vraag.item, juist, oef.niveaus.length, vandaag());
		st = nieuweStand;
		opslag.zet(`oef:${soort}`, st);
		telAntwoord(juist);
		sessie = { goed: sessie.goed + (juist ? 1 : 0), totaal: sessie.totaal + 1 };
		melding = gevolg;
		if (isNoten) vraag.speel?.();
		vraag.naAntwoord?.(id);
	}

	function kiesNiveau(i: number) {
		st = { ...st, niveau: i, recent: [] };
		opslag.zet(`oef:${soort}`, st);
		if (gestart) nieuw();
	}

	const klavierBereik = $derived(vraag?.sleutel === 'f' ? ['C3', 'B3'] : ['C4', 'B4']);
	const markeer = $derived.by(() => {
		if (!vraag?.noot || antwoord === null) return {};
		const m: Record<number, 'goed' | 'fout'> = {};
		const basis = vraag.sleutel === 'f' ? 48 : 60;
		for (let i = 0; i < 12; i++) if (vraag.juist(String(basis + i))) m[basis + i] = 'goed';
		if (!vraag.juist(antwoord)) m[Number(antwoord)] = 'fout';
		return m;
	});

	// zelfde component bij navigeren tussen oefeningen: stand opnieuw lezen
	let geladen = page.params.soort ?? '';
	$effect(() => {
		if (soort !== geladen) {
			geladen = soort;
			st = leesStand(soort);
			gestart = false;
			vraag = null;
			sessie = { goed: 0, totaal: 0 };
		}
	});

	onDestroy(stilte);
</script>

<main>
	<a class="terug" href={soort.startsWith('dj-') ? '/dj' : '/oefenen'}>‹ {soort.startsWith('dj-') ? "DJ'en" : 'Oefenen'}</a>
	{#if oef && niveau}
		<p class="label">Niveau {st.niveau + 1} van {oef.niveaus.length} · {niveau.naam}</p>
		<h1>{oef.titel}</h1>

		{#if !gestart}
			<p>{oef.uitleg}</p>
			<button class="knop-groot rood" onclick={start}>Start</button>
			<details>
				<summary>Ander niveau kiezen</summary>
				<ol class="niveaus">
					{#each oef.niveaus as n, i (i)}
						<li><button class:huidig={i === st.niveau} onclick={() => kiesNiveau(i)}>{i + 1}. {n.naam}</button></li>
					{/each}
				</ol>
			</details>
		{:else if vraag}
			<div class="score">
				<span>{sessie.goed}/{sessie.totaal} goed</span>
				<span class="recent">{#each st.recent.slice(-12) as r, i (i)}<i class:g={r}></i>{/each}</span>
			</div>

			{#if melding === 'omhoog'}<p class="melding omhoog">Niveau omhoog: {niveau.naam}</p>{/if}
			{#if melding === 'omlaag'}<p class="melding">Even een niveau terug: {niveau.naam}</p>{/if}

			{#if isNoten && vraag.noot}
				<Notenbalk sleutel={vraag.sleutel} noten={[vraag.noot]} groot speelbaar={antwoord !== null} markeer={antwoord === null ? null : goed ? 'goed' : 'fout'} />
				<Klavier van={klavierBereik[0]} tot={klavierBereik[1]} labels={antwoord !== null} {markeer} onnoot={(m) => beantwoord(String(m))} />
			{:else}
				{#if vraag.vraagTekst}<p class="vraagtekst flyer">{vraag.vraagTekst}</p>{/if}
				{#if vraag.speel}<div class="luister">
					<button class="speel" onclick={() => vraag?.speel?.()} aria-label="Nog eens">
						<svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z" /></svg>
					</button>
					{#if vraag.speelLos}<button class="knop-rand" onclick={() => vraag?.speelLos?.()}>Los na elkaar</button>{/if}
				</div>{/if}
				<div class="opties">
					{#each vraag.opties as o (o.id)}
						<button
							class:goed={antwoord !== null && vraag.juist(o.id)}
							class:fout={antwoord === o.id && !vraag.juist(o.id)}
							disabled={antwoord !== null}
							onclick={() => beantwoord(o.id)}>{o.label}</button>
					{/each}
				</div>
			{/if}

			{#if antwoord !== null}
				{#if vraag.naAntwoord}<button class="knop-rand nogmaals" onclick={() => antwoord && vraag?.naAntwoord?.(antwoord)}>Hoor het nog eens</button>{/if}
				<div class="uitleg" class:juist={goed}>
					<strong>{goed ? 'Goed.' : 'Niet goed.'}</strong> {vraag.uitleg}
				</div>
				<button class="knop-groot" onclick={() => { melding = null; nieuw(); }}>Volgende</button>
			{/if}
		{/if}
	{:else if inhoud.bundel}
		<p>Deze oefening bestaat niet.</p>
	{/if}
</main>

<style>
	.terug { text-decoration: none; color: var(--zacht); font-size: 0.95rem; }
	.score { display: flex; justify-content: space-between; align-items: center; color: var(--zacht); font-size: 0.9rem; }
	.recent { display: flex; gap: 3px; }
	.recent i { width: 8px; height: 8px; border-radius: 50%; background: var(--fout); }
	.recent i.g { background: var(--goed); }
	.melding { background: var(--vlak); border-radius: 10px; padding: 0.5rem 0.8rem; }
	.melding.omhoog { background: var(--blauw-zacht); font-weight: 600; }
	.luister { display: flex; align-items: center; justify-content: center; gap: 1rem; margin: 1.5rem 0; }
	.speel { width: 88px; height: 88px; border-radius: 50%; border: 0; background: var(--vinyl); display: grid; place-items: center; cursor: pointer; box-shadow: inset 0 0 0 26px var(--vinyl), inset 0 0 0 44px var(--rood); }
	.speel svg { width: 30px; height: 30px; fill: #fff; margin-left: 4px; }
	.opties { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
	.opties button { font: inherit; font-size: 0.95rem; padding: 0.8rem 0.6rem; border-radius: 10px; border: 1px solid var(--lijn-sterk); background: var(--kaart); color: var(--inkt); cursor: pointer; min-height: 56px; }
	.opties button:disabled { cursor: default; opacity: 0.6; }
	.opties button.goed { background: var(--goed); border-color: var(--goed); color: #fff; opacity: 1; }
	.opties button.fout { background: var(--fout); border-color: var(--fout); color: #fff; opacity: 1; }
	.vraagtekst { font-size: 1.6rem; text-align: center; margin: 1.4rem 0; }
	.nogmaals { margin-top: 0.8rem; }
	.uitleg { margin: 1rem 0; padding: 0.8rem 1rem; border-radius: 10px; background: var(--vlak); border-left: 4px solid var(--fout); }
	.uitleg.juist { border-left-color: var(--goed); }
	details { margin-top: 1.2rem; color: var(--zacht); }
	.niveaus { list-style: none; padding: 0; }
	.niveaus button { font: inherit; background: none; border: 0; color: var(--inkt); padding: 0.4rem 0; cursor: pointer; text-align: left; }
	.niveaus button.huidig { font-weight: 700; color: var(--rood); }
</style>
