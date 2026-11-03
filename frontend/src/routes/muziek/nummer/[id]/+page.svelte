<script lang="ts">
	import { page } from '$app/state';
	import { onDestroy } from 'svelte';
	import { akkoorden as speelAkkoorden, samenklank, stilte } from '$lib/audio';
	import { api, deezerLink, progressieAkkoorden, tempoLabel, toonLabel, zeker, type Track } from '$lib/muziek/muziek';
	import { speler } from '$lib/muziek/speler.svelte';
	import { TALEN } from '$lib/taal';
	import { mooi, stemAkkoord } from '$lib/theorie';
	import Klavier from '$lib/ui/Klavier.svelte';

	const id = $derived(Number(page.params.id));
	let t = $state<Track | null>(null);
	let fout = $state('');
	let analyseren = $state(false);
	let actief = $state<number | null>(null);
	let timers: ReturnType<typeof setTimeout>[] = [];

	async function laad(n: number) {
		t = null;
		fout = '';
		try {
			t = await api<Track>(`/api/bibliotheek/nummer/${n}`);
		} catch (e) {
			fout = e instanceof Error ? e.message : 'Laden mislukt';
		}
	}
	$effect(() => void laad(id));

	async function analyseer() {
		analyseren = true;
		fout = '';
		try {
			t = await api<Track>(`/api/bibliotheek/nummer/${id}/analyse`, { json: {} });
		} catch (e) {
			fout = e instanceof Error ? e.message : 'Analyse mislukt';
		} finally {
			analyseren = false;
		}
	}
	async function oordeel(soort: 'like' | 'skip' | 'wis') {
		await api(`/api/ontdek/${id}`, { json: { soort } });
		if (t) t.oordeel = soort === 'wis' ? null : soort;
	}

	const prog = $derived(t?.progressie && t.toon && t.modus ? progressieAkkoorden(t.progressie, t.toon, t.modus) : []);
	const tempo = $derived(t?.tempo && (t.tempo_zeker ?? 0) >= 0.45 ? Math.min(140, Math.max(70, t.tempo)) : 96);
	function speelProgressie() {
		stilte();
		timers.forEach(clearTimeout);
		const stemmen = prog.map((a) => stemAkkoord(a));
		const lus = [...stemmen, ...stemmen];
		speelAkkoorden(lus, tempo, 4);
		const stap = (60 / tempo) * 4 * 1000;
		timers = lus.map((_, i) => setTimeout(() => (actief = i % prog.length), i * stap));
		timers.push(setTimeout(() => (actief = null), lus.length * stap));
	}
	const klavierNoten = $derived(actief !== null && prog[actief] ? stemAkkoord(prog[actief]).slice(1) : []);
	onDestroy(() => {
		timers.forEach(clearTimeout);
		stilte();
	});
	const pct = (x: number) => `${Math.round(x * 100)}%`;
</script>

<main>
	<a class="terug" href="/muziek">‹ Bibliotheek</a>
	{#if fout}<p class="fout">{fout}</p>{/if}
	{#if t}
		<header class="kop">
			{#if t.hoes}<img src={t.hoes.replace('250x250', '500x500')} alt="" />{/if}
			<div>
				<h1>{t.titel}</h1>
				<p class="zacht">{t.artiest}{t.jaar ? ` · ${t.jaar}` : ''}{t.album ? ` · ${t.album}` : ''}</p>
				<div class="knoppen">
					<button class="knop-rand" onclick={() => speler.speel(t!.id)}>{speler.speelt === t.id ? '❚❚ Pauze' : speler.laden === t.id ? 'Laden…' : '▶ Fragment'}</button>
					<a class="knop-rand" href={deezerLink(t.id)} target="_blank" rel="noopener">Open in Deezer</a>
				</div>
				{#if speler.fout}<p class="fout">{speler.fout}</p>{/if}
			</div>
		</header>

		{#if !t.in_bibliotheek}
			<div class="kaart oordeel">
				<span>{t.oordeel === 'like' ? 'Bewaard in Knuckles: likes' : t.oordeel === 'skip' ? 'Overgeslagen' : 'Niet in je bibliotheek'}</span>
				{#if t.oordeel}<button class="knop-rand" onclick={() => oordeel('wis')}>Ongedaan maken</button>
				{:else}<button class="knop-rand" onclick={() => oordeel('skip')}>✕ Skip</button><button class="knop-rand" onclick={() => oordeel('like')}>♥ Like</button>{/if}
			</div>
		{/if}

		<h2>Harmonie en tempo</h2>
		{#if t.a_status === 'klaar'}
			<div class="cijfers">
				<div class="kaart">
					<span class="label">Toonsoort</span>
					<strong class="flyer">{toonLabel(t)}</strong>
					<small class:onzeker={(t.toon_zeker ?? 0) < 0.5}>{zeker(t.toon_zeker)}{t.camelot ? ` · ${t.camelot}` : ''}{t.toon_alt ? ` · of ${mooi(t.toon_alt.split(' ')[0])}-${t.toon_alt.split(' ')[1]}` : ''}</small>
				</div>
				<div class="kaart">
					<span class="label">Tempo</span>
					<strong class="flyer">{tempoLabel(t)}</strong>
					<small class:onzeker={(t.tempo_zeker ?? 0) < 0.5}>{zeker(t.tempo_zeker)}</small>
				</div>
				<div class="kaart">
					<span class="label">Energie</span>
					<strong class="flyer">{t.energie ?? '–'}<small>/10</small></strong>
					<small>ruwe schatting</small>
				</div>
			</div>

			{#if (t.toon_zeker ?? 0) < 0.5}
				<p class="zacht">De drie methoden zijn het niet eens over de toonsoort. Dat gebeurt bij modulaties, modale muziek, veel percussie of een fragment dat niet representatief is. Ik gok liever niet.</p>
			{/if}

			{#if t.progressie && prog.length}
				<div class="kaart progressie">
					<span class="label">Progressie · {zeker(t.progressie_zeker)}</span>
					<p class="prog flyer">{t.progressie}</p>
					<p class="akk">{#each prog as a, i (i)}<span class:aan={actief === i}>{mooi(a)}</span>{/each}</p>
					<p>
						{#if t.progressie_naam}Dit nummer gebruikt {t.progressie_naam} in {toonLabel(t)}.{:else}Een herhalend patroon in {toonLabel(t)}.{/if}
						{#if t.progressie_les}<a href="/leren/{t.progressie_les}">Lees de les</a>.{/if}
					</p>
					<button class="knop-groot" onclick={speelProgressie}>▶ Speel de progressie</button>
					<Klavier van="C3" tot="B5" noten={klavierNoten} />
				</div>
			{:else if t.akkoorden.length}
				<h3>Meest voorkomende akkoorden</h3>
				<p class="zacht">Geen duidelijk herhalend patroon in het fragment; dit zijn de akkoorden die het vaakst klinken.</p>
				<ul class="akkoorden">
					{#each t.akkoorden as [a, trap, aandeel] (a)}
						<li><button onclick={() => samenklank(stemAkkoord(a))}>{mooi(a)}</button><span>{trap ?? 'buiten de toonsoort'}</span><small>{pct(aandeel)}</small></li>
					{/each}
				</ul>
			{/if}
			<p class="zacht klein">Geschat uit het fragment van 30 seconden met essentia. Septiemen en omkeringen worden als drieklank gehoord.</p>
		{:else if t.a_status === 'geen-preview'}
			<p class="zacht">Deezer heeft voor dit nummer geen fragment, dus er valt niets te analyseren.</p>
		{:else}
			<p class="zacht">{t.a_status === 'fout' ? 'De analyse mislukte.' : 'Nog niet geanalyseerd.'} {t.in_bibliotheek ? 'Het achtergrondwerk komt er vanzelf aan toe.' : ''}</p>
			{#if t.analyse_kan}<button class="knop-rand" onclick={analyseer} disabled={analyseren}>{analyseren ? 'Analyseren… (±10 s)' : 'Nu analyseren'}</button>{/if}
		{/if}

		<h2>Over dit nummer</h2>
		<dl>
			{#if t.genres.length}<dt>Genres</dt><dd>{t.genres.join(', ')}</dd>{/if}
			{#if t.componist}<dt>Componist</dt><dd>{t.componist}{t.werk ? `, ${t.werk}` : ''}</dd>{/if}
			<dt>Taal</dt>
			<dd>
				{#if t.taal}{TALEN[t.taal] ?? t.taal} ({t.taal_bron === 'eigen' ? 'zelf gekozen' : 'uit de tekst'}) · <a href="/taal/{t.id}">tekst lezen</a>
				{:else if t.instrumentaal}instrumentaal
				{:else if t.verrijkt === 0}nog onbekend
				{:else}niet bepaald · <a href="/taal/{t.id}">tekst zoeken</a>{/if}
			</dd>
			{#if t.beurten}<dt>Gehoord</dt><dd>{t.beurten}×</dd>{/if}
			{#if t.dz_bpm}<dt>Deezer-bpm</dt><dd>{Math.round(t.dz_bpm)}</dd>{/if}
		</dl>
	{/if}
</main>

<style>
	.terug { text-decoration: none; color: var(--zacht); }
	.fout { color: var(--fout); }
	.zacht { color: var(--zacht); }
	.klein { font-size: 0.82rem; }
	.kop { display: flex; gap: 1rem; align-items: flex-start; margin: 0.6rem 0 1rem; }
	.kop img { width: 116px; height: 116px; border-radius: 8px; flex: none; }
	.kop h1 { text-transform: none; font-size: 1.6rem; margin: 0; }
	.kop p { margin: 0.2rem 0 0.6rem; }
	.knoppen { display: flex; flex-wrap: wrap; gap: 0.4rem; }
	.oordeel { display: flex; align-items: center; gap: 0.4rem; flex-wrap: wrap; }
	.oordeel span { flex: 1; color: var(--zacht); }
	.cijfers { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.5rem; }
	.cijfers .kaart { display: flex; flex-direction: column; padding: 0.7rem; }
	.cijfers strong { font-size: 1.2rem; }
	.cijfers small { color: var(--zacht); font-size: 0.75rem; }
	.onzeker { color: var(--fout) !important; }
	.progressie { margin-top: 0.8rem; display: flex; flex-direction: column; gap: 0.4rem; }
	.progressie p { margin: 0; }
	.prog { font-size: 2rem; }
	.akk { display: flex; gap: 0.4rem; }
	.akk span { padding: 0.15rem 0.6rem; border-radius: 8px; background: var(--vlak); font-weight: 700; }
	.akk span.aan { background: var(--rood); color: #fff; }
	.akkoorden { list-style: none; padding: 0; display: flex; flex-wrap: wrap; gap: 0.4rem; }
	.akkoorden li { display: flex; flex-direction: column; align-items: center; background: var(--kaart); border: 1px solid var(--lijn); border-radius: 10px; padding: 0.4rem 0.7rem; }
	.akkoorden button { font: inherit; font-weight: 800; border: 0; background: none; color: var(--inkt); cursor: pointer; font-size: 1.1rem; }
	.akkoorden span, .akkoorden small { font-size: 0.75rem; color: var(--zacht); }
	dl { display: grid; grid-template-columns: auto 1fr; gap: 0.3rem 1rem; }
	dt { color: var(--zacht); }
	dd { margin: 0; }
</style>
