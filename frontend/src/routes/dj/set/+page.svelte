<script lang="ts">
	import { onMount } from 'svelte';
	import { alsCsv, alsM3u, alsTekst, plan, type DjSet, type SetNummer, type Vorm } from '$lib/dj/setplanner';
	import { bibliotheek } from '$lib/muziek/bibliotheek';
	import { api, type Track } from '$lib/muziek/muziek';
	import { speler } from '$lib/muziek/speler.svelte';
	import { DJ_NAV } from '$lib/navigatie';
	import SubNav from '$lib/ui/SubNav.svelte';

	interface Lijst { id: number; naam: string; aantal: number }
	let alle = $state<Track[]>([]);
	let lijsten = $state<Lijst[]>([]);
	let geladen = $state(false);
	let lijst = $state(0);
	let lengte = $state(12);
	let vorm = $state<Vorm>('boog');
	let start = $state(0);
	let tempoMin = $state(0);
	let tempoMax = $state(0);
	let set = $state<DjSet | null>(null);
	let gekopieerd = $state(false);

	onMount(async () => {
		[alle, lijsten] = await Promise.all([
			bibliotheek(),
			api<{ lijsten: Lijst[] }>('/api/bibliotheek/lijsten').then((r) => r.lijsten).catch(() => [])
		]);
		geladen = true;
	});

	const bruikbaar = (t: Track) => !!t.camelot && !!t.tempo && (t.tempo_zeker ?? 0) >= 0.45 && t.energie != null;
	const inLijst = $derived(alle.filter((t) => !lijst || t.lijsten?.includes(lijst)));
	const pool = $derived(
		inLijst
			.filter(bruikbaar)
			.filter((t) => (!tempoMin || t.tempo! >= tempoMin) && (!tempoMax || t.tempo! <= tempoMax))
			.map((t): SetNummer => ({ id: t.id, titel: t.titel, artiest: t.artiest, camelot: t.camelot!, tempo: t.tempo!, energie: t.energie! }))
	);
	function maak() {
		set = plan(pool, { lengte, vorm, start: start || undefined });
		gekopieerd = false;
	}
	function download(naam: string, inhoud: string, type: string) {
		const a = document.createElement('a');
		a.href = URL.createObjectURL(new Blob([inhoud], { type }));
		a.download = naam;
		a.click();
		URL.revokeObjectURL(a.href);
	}
	async function kopieer() {
		if (!set) return;
		await navigator.clipboard.writeText(alsTekst(set));
		gekopieerd = true;
	}
	const stamp = () => new Date().toISOString().slice(0, 10);
	const VORMEN: Record<Vorm, string> = { boog: 'Boog: opbouw, piek, afbouw', opbouw: 'Opbouw: steeds hoger', vlak: 'Vlak: constant' };
</script>

<main>
	<SubNav items={DJ_NAV} />
	<h1>Setplanner</h1>
	<p class="intro">Een volgorde uit je bibliotheek op toonsoort (Camelot), tempo en energie. Alleen nummers waarvan de analyse betrouwbaar is, doen mee.</p>

	{#if !geladen}
		<p class="zacht">Laden…</p>
	{:else if !alle.length}
		<p class="zacht">Eerst een bibliotheek nodig: <a href="/muziek/import">importeren</a>.</p>
	{:else}
		<div class="kaart instellingen">
			<label>Uit <select bind:value={lijst}><option value={0}>hele bibliotheek</option>{#each lijsten as l (l.id)}<option value={l.id}>{l.naam}</option>{/each}</select></label>
			<label>Vorm <select bind:value={vorm}>{#each Object.entries(VORMEN) as [v, n] (v)}<option value={v}>{n}</option>{/each}</select></label>
			<label>Lengte <input type="range" min="3" max="30" bind:value={lengte} /> <span>{lengte} nummers</span></label>
			<label>Tempo <input type="number" inputmode="numeric" placeholder="min" bind:value={tempoMin} /> – <input type="number" inputmode="numeric" placeholder="max" bind:value={tempoMax} /> bpm</label>
			<label>Begin met <select bind:value={start}><option value={0}>vrij</option>{#each pool as t (t.id)}<option value={t.id}>{t.artiest} – {t.titel} ({t.camelot}, {Math.round(t.tempo)})</option>{/each}</select></label>
			<p class="zacht klein">{pool.length} van {inLijst.length} nummers bruikbaar{inLijst.length - pool.length ? ` (${inLijst.length - pool.length} nog niet of onzeker geanalyseerd)` : ''}.</p>
			<button class="knop-groot rood" onclick={maak} disabled={pool.length < 3}>Maak een set</button>
		</div>

		{#if set && set.nummers.length}
			<h2>Je set</h2>
			<ol class="set">
				{#each set.nummers as t, i (t.id)}
					<li>
						<div class="nummer">
							<button class="speel" onclick={() => speler.speel(t.id)}>{speler.speelt === t.id ? '❚❚' : '▶'}</button>
							<a href="/muziek/nummer/{t.id}"><strong>{t.titel}</strong><small>{t.artiest}</small></a>
							<span class="tags"><b>{t.camelot}</b> {Math.round(t.tempo)} <i style="width: {t.energie * 4}px" title="energie {t.energie}"></i></span>
						</div>
						{#if set.overgangen[i]}
							<p class="overgang" class:lastig={set.overgangen[i].kosten > 4}>↓ {set.overgangen[i].toon}; {set.overgangen[i].tempo}</p>
						{/if}
					</li>
				{/each}
			</ol>
			<div class="export">
				<button class="knop-rand" onclick={kopieer}>{gekopieerd ? 'Gekopieerd' : 'Kopieer als tekst'}</button>
				<button class="knop-rand" onclick={() => download(`knuckles-set-${stamp()}.csv`, alsCsv(set!), 'text/csv')}>CSV</button>
				<button class="knop-rand" onclick={() => download(`knuckles-set-${stamp()}.m3u`, alsM3u(set!), 'audio/x-mpegurl')}>M3U</button>
				<button class="knop-rand" onclick={maak}>Opnieuw</button>
			</div>
			<p class="zacht klein">De M3U bevat Deezer-links; Mixxx-export volgt later. Lees bij <a href="/leren/harmonisch-mixen">harmonisch mixen</a> waarom deze stappen werken.</p>
		{/if}
	{/if}
</main>

<style>
	.intro, .zacht { color: var(--zacht); }
	.klein { font-size: 0.82rem; }
	.instellingen { display: flex; flex-direction: column; gap: 0.6rem; }
	label { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
	select, input[type='number'] { font: inherit; font-size: 0.9rem; padding: 0.4rem 0.5rem; border-radius: 10px; border: 1px solid var(--lijn); background: var(--papier); color: var(--inkt); min-width: 0; }
	select { flex: 1; }
	input[type='number'] { width: 4.5rem; }
	input[type='range'] { flex: 1; }
	.set { list-style: none; padding: 0; margin: 0; counter-reset: nr; }
	.set li { counter-increment: nr; }
	.nummer { display: flex; align-items: center; gap: 0.6rem; padding: 0.4rem 0; }
	.nummer::before { content: counter(nr); width: 1.4rem; color: var(--zacht); font-size: 0.85rem; text-align: right; }
	.nummer a { flex: 1; min-width: 0; display: flex; flex-direction: column; text-decoration: none; }
	.nummer strong, .nummer small { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
	.nummer small { color: var(--zacht); }
	.speel { width: 34px; height: 34px; border-radius: 50%; border: 0; background: var(--vinyl); color: #fff; flex: none; cursor: pointer; }
	.tags { display: flex; align-items: center; gap: 0.3rem; font-size: 0.85rem; flex: none; }
	.tags i { display: inline-block; height: 8px; background: var(--rood); border-radius: 4px; }
	.overgang { margin: 0 0 0 2rem; font-size: 0.8rem; color: var(--zacht); border-left: 2px solid var(--blauw-zacht); padding-left: 0.6rem; }
	.overgang.lastig { border-color: var(--fout); }
	.export { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-top: 1rem; }
</style>
