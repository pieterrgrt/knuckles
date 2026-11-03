<script lang="ts">
	import { page } from '$app/state';
	import { onDestroy } from 'svelte';
	import { bewaarNummer, bewaarWoord, isBewaard, TALEN, verwijderWoord, woordSleutel, zekerheidLabel, type Gloss, type Woord } from '$lib/taal';
	import { opslag } from '$lib/opslag.svelte';

	interface Meta { id: number; titel: string; artiest: string; album: string; hoes: string; jaar?: string; link?: string; hoes_groot?: string; bpm?: number | null }
	interface Vertaling { model: string; regels: { tekst: string; vertaling: string; woorden: Gloss[] }[] }
	interface Antwoord {
		meta: Meta; regels: string[]; instrumentaal: boolean; tekst_fout?: string | null;
		detectie: { taal: string | null; zekerheid: number };
		vertaling: Vertaling | null; vertalen_kan: boolean; kalk_kan: boolean;
	}

	const id = $derived(Number(page.params.id));
	let data = $state<Antwoord | null>(null);
	let fout = $state('');
	let vertalen = $state<'nee' | 'bezig'>('nee');
	let vertaalFout = $state('');
	let toonVertaling = $state(true);
	let gekozen = $state<{ regel: number; token: string; gloss: Gloss | null } | null>(null);
	let speler: HTMLAudioElement;
	let speelt = $state(false);

	const taal = $derived.by(() => {
		const eigen = opslag.get<{ taal: string | null; eigenTaal?: boolean } | null>(`nummer:${id}`, null);
		return eigen?.eigenTaal ? eigen.taal : (data?.detectie.taal ?? null);
	});

	async function laad(trackId: number) {
		data = null;
		fout = '';
		gekozen = null;
		try {
			const r = await fetch(`/api/taal/nummer/${trackId}`);
			if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? `HTTP ${r.status}`);
			data = await r.json();
			const d = data!;
			bewaarNummer({ id: d.meta.id, titel: d.meta.titel, artiest: d.meta.artiest, hoes: d.meta.hoes, taal: d.detectie.taal, zekerheid: d.detectie.zekerheid });
		} catch (e) {
			fout = e instanceof Error ? e.message : 'Laden mislukt';
		}
	}
	$effect(() => void laad(id));

	async function vertaal() {
		vertalen = 'bezig';
		vertaalFout = '';
		try {
			const r = await fetch(`/api/taal/nummer/${id}/vertaal`, { method: 'POST' });
			if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? `HTTP ${r.status}`);
			if (data) data.vertaling = await r.json();
		} catch (e) {
			vertaalFout = e instanceof Error ? e.message : 'Vertalen mislukt';
		} finally {
			vertalen = 'nee';
		}
	}

	function zetTaal(t: string) {
		if (!data) return;
		const huidig = opslag.get<Record<string, unknown>>(`nummer:${id}`, {});
		opslag.zet(`nummer:${id}`, { ...huidig, taal: t || null, eigenTaal: true });
		// ook in de bibliotheek, zodat profiel en filters het weten
		void fetch(`/api/bibliotheek/nummer/${id}/taal`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ taal: t || null }) });
	}

	async function speel() {
		if (speelt) {
			speler.pause();
			return;
		}
		// preview-links verlopen na 15 minuten: altijd vers ophalen
		const r = await fetch(`/api/deezer/track/${id}`);
		if (!r.ok) return;
		const t = await r.json();
		if (!t.preview) return;
		speler.src = t.preview;
		await speler.play().catch(() => {});
	}
	onDestroy(() => speler?.pause());

	// tekst in woorden en tussenstukken
	const TOKEN = /([\p{L}\p{M}]+(?:['’][\p{L}\p{M}]+)*['’]?)/u;
	const stukken = (regel: string) => regel.split(TOKEN);
	function glossVoor(regel: number, token: string): Gloss | null {
		const lijst = data?.vertaling?.regels[regel]?.woorden ?? [];
		const t = token.toLowerCase().replace('’', "'");
		return (
			lijst.find((g) => g.woord.toLowerCase().replace('’', "'") === t) ??
			lijst.find((g) => g.woord.toLowerCase().replace('’', "'").split(/[\s']+/).includes(t.replace(/'$/, ''))) ??
			null
		);
	}
	const bewaard = (g: Gloss | null, token: string) => isBewaard(taal, g?.lemma || token);

	function bewaar() {
		if (!gekozen || !data) return;
		const g = gekozen.gloss;
		const w = { woord: gekozen.token, lemma: g?.lemma || gekozen.token, betekenis: g?.betekenis ?? '', uitleg: g?.uitleg ?? '', taal, titel: data.meta.titel, artiest: data.meta.artiest, trackId: data.meta.id };
		if (isBewaard(taal, w.lemma)) verwijderWoord(opslag.get<Woord>(woordSleutel(taal, w.lemma), w as Woord));
		else bewaarWoord(w);
	}
</script>

<audio bind:this={speler} onplay={() => (speelt = true)} onpause={() => (speelt = false)} onended={() => (speelt = false)}></audio>

<main>
	<a class="terug" href="/taal">‹ Taal</a>
	{#if fout}
		<p class="fout">{fout}</p>
	{:else if !data}
		<p class="zacht">Laden…</p>
	{:else}
		<header class="kop">
			<img src={data.meta.hoes_groot || data.meta.hoes} alt="" />
			<div>
				<h1>{data.meta.titel}</h1>
				<p class="zacht">{data.meta.artiest}{data.meta.jaar ? ` · ${data.meta.jaar}` : ''}</p>
				<div class="knoppen">
					<button class="speel" onclick={speel}>{speelt ? '❚❚ Pauze' : '▶ Fragment'}</button>
					<a class="knop-rand" href={data.meta.link} target="_blank" rel="noopener">Open in Deezer</a>
				</div>
			</div>
		</header>

		<div class="taalregel">
			<label>
				Taal:
				<select value={taal ?? ''} onchange={(e) => zetTaal(e.currentTarget.value)}>
					<option value="">onbekend</option>
					{#each Object.entries(TALEN) as [code, naam] (code)}<option value={code}>{naam}</option>{/each}
				</select>
			</label>
			{#if data.detectie.taal && taal === data.detectie.taal}
				<span class="zekerheid z{zekerheidLabel(data.detectie.zekerheid)}">herkend: {zekerheidLabel(data.detectie.zekerheid)}</span>
			{/if}
		</div>

		{#if data.instrumentaal}
			<p class="zacht">Dit nummer is instrumentaal.</p>
		{:else if data.tekst_fout}
			<p class="fout">{data.tekst_fout} Probeer het later nog eens.</p>
		{:else if !data.regels.length}
			<p class="zacht">Geen songtekst gevonden bij LRCLIB.</p>
		{:else}
			{#if data.vertaling}
				<label class="schakel"><input type="checkbox" bind:checked={toonVertaling} /> Vertaling tonen</label>
			{:else if data.vertalen_kan}
				<button class="knop-groot" disabled={vertalen === 'bezig'} onclick={vertaal}>
					{vertalen === 'bezig' ? 'Claude vertaalt… (een halve minuut of zo)' : 'Vertaal met uitleg per woord'}
				</button>
				{#if vertaalFout}<p class="fout">{vertaalFout}</p>{/if}
			{:else}
				<p class="zacht">Vertalen staat uit op de server (geen API-sleutel). Je kunt woorden wel aantikken en bewaren.</p>
			{/if}

			<div class="tekst">
				{#each data.regels as regel, i (i)}
					<p class="regel">
						{#each stukken(regel) as stuk, j (j)}
							{#if j % 2 === 1}
								{@const g = glossVoor(i, stuk)}
								<button class="w" class:uitleg={!!g} class:bewaard={bewaard(g, stuk)} class:gekozen={gekozen?.regel === i && gekozen?.token === stuk}
									onclick={() => (gekozen = { regel: i, token: stuk, gloss: g })}>{stuk}</button>
							{:else}{stuk}{/if}
						{/each}
						{#if toonVertaling && data.vertaling?.regels[i]?.vertaling}
							<span class="vert">{data.vertaling.regels[i].vertaling}</span>
						{/if}
					</p>
				{/each}
			</div>
			<p class="bron">Tekst: LRCLIB. Alleen voor eigen gebruik in deze app.{data.vertaling ? ` Vertaling: ${data.vertaling.model}.` : ''}</p>
		{/if}
	{/if}
</main>

{#if gekozen}
	<div class="blad" role="dialog" aria-label="Woord">
		<div class="kop2">
			<strong class="flyer">{gekozen.gloss?.lemma || gekozen.token}</strong>
			<button class="sluit" onclick={() => (gekozen = null)} aria-label="Sluiten">×</button>
		</div>
		{#if gekozen.gloss}
			{#if gekozen.gloss.lemma && gekozen.gloss.lemma.toLowerCase() !== gekozen.token.toLowerCase()}<p class="zacht">in de tekst: {gekozen.token}</p>{/if}
			<p class="betekenis">{gekozen.gloss.betekenis}</p>
			{#if gekozen.gloss.uitleg}<p class="zacht">{gekozen.gloss.uitleg}</p>{/if}
		{:else}
			<p class="zacht">{data?.vertaling ? 'Geen uitleg bij dit woord (te basaal, of gemist).' : 'Vertaal het nummer voor de betekenis. Bewaren kan al wel.'}</p>
		{/if}
		<button class="knop-groot" class:rood={!bewaard(gekozen.gloss, gekozen.token)} onclick={bewaar}>
			{bewaard(gekozen.gloss, gekozen.token) ? 'Bewaard ✓ (tik om weg te halen)' : 'Bewaar dit woord'}
		</button>
	</div>
{/if}

<style>
	.terug { text-decoration: none; color: var(--zacht); font-size: 0.95rem; }
	.zacht { color: var(--zacht); }
	.fout { color: var(--fout); }
	.kop { display: flex; gap: 1rem; align-items: flex-start; margin: 0.8rem 0; }
	.kop img { width: 112px; height: 112px; border-radius: 8px; flex: none; box-shadow: 0 6px 18px #0003; }
	.kop h1 { font-size: 1.5rem; margin: 0 0 0.2rem; text-transform: none; }
	.kop p { margin: 0 0 0.6rem; }
	.knoppen { display: flex; gap: 0.4rem; flex-wrap: wrap; }
	.speel { font: inherit; border: 0; background: var(--rood); color: #fff; border-radius: 10px; padding: 0.55rem 0.9rem; cursor: pointer; }
	.taalregel { display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; margin-bottom: 0.8rem; }
	select { font: inherit; padding: 0.3rem 0.5rem; border-radius: 8px; border: 1px solid var(--lijn-sterk); background: var(--kaart); color: var(--inkt); }
	.zekerheid { font-size: 0.8rem; padding: 0.15rem 0.55rem; border-radius: 999px; background: var(--vlak); }
	.zekerheid.zonzeker { background: #f3d9b1; color: #6b4a12; }
	.schakel { display: flex; gap: 0.4rem; align-items: center; color: var(--zacht); }
	.tekst { margin-top: 1rem; }
	.regel { margin: 0 0 0.75rem; line-height: 1.5; font-size: 1.08rem; }
	.w { font: inherit; background: none; border: 0; padding: 0; color: inherit; cursor: pointer; border-radius: 3px; }
	.w.uitleg { text-decoration: underline dotted var(--lijn-sterk); text-underline-offset: 4px; }
	.w.bewaard { background: var(--blauw-zacht); }
	.w.gekozen { background: var(--inkt); color: var(--papier); }
	.vert { display: block; color: var(--zacht); font-size: 0.92rem; }
	.bron { font-size: 0.78rem; color: var(--zacht); margin-top: 1.5rem; }
	.blad { position: fixed; left: 0; right: 0; bottom: calc(env(safe-area-inset-bottom) + 64px); z-index: 20; max-width: 680px; margin: 0 auto; background: var(--kaart); border: 1px solid var(--lijn); border-radius: 16px 16px 0 0; padding: 0.9rem 1.1rem 1rem; box-shadow: 0 -8px 30px #0003; }
	.kop2 { display: flex; justify-content: space-between; align-items: center; }
	.kop2 strong { font-size: 1.5rem; }
	.sluit { font-size: 1.6rem; background: none; border: 0; color: var(--zacht); cursor: pointer; }
	.betekenis { font-size: 1.15rem; margin: 0.3rem 0; }
</style>
