<script lang="ts">
	import { onMount } from 'svelte';
	import { MUZIEK_NAV } from '$lib/navigatie';
	import { api, type Track } from '$lib/muziek/muziek';
	import { speler } from '$lib/muziek/speler.svelte';
	import TrackRij from '$lib/muziek/TrackRij.svelte';
	import SubNav from '$lib/ui/SubNav.svelte';
	import { punten } from '$lib/opslag.svelte';
	import { TALEN } from '$lib/taal';
	import { CAMELOT_CODES } from '$lib/theorie';

	interface Antwoord { nummers: Track[]; totaal: number; wacht: number; berekend: number; vuil: boolean }
	let data = $state<Antwoord | null>(null);
	let fout = $state('');
	let f = $state({ taal: '', genre: '', decennium: '', camelot: '', tempo: '' });
	let weg = $state(new Set<number>());
	const TEMPI: Record<string, [number, number]> = { traag: [0, 90], midden: [90, 115], house: [115, 130], snel: [130, 250] };

	async function laad() {
		fout = '';
		const p = new URLSearchParams();
		if (f.taal) p.set('taal', f.taal);
		if (f.genre) p.set('genre', f.genre);
		if (f.decennium) p.set('decennium', f.decennium);
		if (f.camelot) p.set('camelot', f.camelot);
		if (f.tempo) {
			p.set('tempo_min', String(TEMPI[f.tempo][0]));
			p.set('tempo_max', String(TEMPI[f.tempo][1]));
		}
		try {
			data = await api<Antwoord>(`/api/ontdek?${p}`);
			weg = new Set();
		} catch (e) {
			fout = e instanceof Error ? e.message : 'Laden mislukt';
		}
	}
	onMount(laad);

	async function oordeel(t: Track, soort: 'like' | 'skip') {
		weg = new Set([...weg, t.id]);
		if (speler.speelt === t.id) speler.stop();
		if (soort === 'like') punten(1);
		await api(`/api/ontdek/${t.id}`, { json: { soort } }).catch(() => {});
	}
	async function ververs() {
		await api('/api/ontdek/ververs', { json: {} });
		data = data ? { ...data, vuil: true } : data;
	}
	const zichtbaar = $derived((data?.nummers ?? []).filter((n) => !weg.has(n.id)));
	const genres = $derived([...new Set((data?.nummers ?? []).flatMap((n) => n.genres.slice(0, 2)))].sort());
</script>

<main>
	<SubNav items={MUZIEK_NAV} />
	<h1>Ontdek</h1>
	<p class="zacht">Nummers van artiesten die verwant zijn aan wat jij het meest luistert. ♥ maakt de artiest een nieuw vertrekpunt, ✕ laat die artiest minder zwaar wegen.</p>

	<div class="filters">
		<select bind:value={f.taal} onchange={laad}>
			<option value="">Elke taal</option>
			{#each Object.entries(TALEN) as [code, naam] (code)}<option value={code}>{naam}</option>{/each}
			<option value="instrumentaal">Instrumentaal</option>
		</select>
		<select bind:value={f.genre} onchange={laad}>
			<option value="">Elk genre</option>
			{#each genres as g (g)}<option value={g}>{g}</option>{/each}
		</select>
		<select bind:value={f.decennium} onchange={laad}>
			<option value="">Elk tijdperk</option>
			{#each [1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020] as d (d)}<option value={String(d)}>jaren {String(d).slice(2)}{d >= 2000 ? ` (${d})` : ''}</option>{/each}
		</select>
		<select bind:value={f.camelot} onchange={laad}>
			<option value="">Elke toonsoort</option>
			{#each CAMELOT_CODES as c (c)}<option value={c}>{c}</option>{/each}
		</select>
		<select bind:value={f.tempo} onchange={laad}>
			<option value="">Elk tempo</option>
			<option value="traag">&lt; 90 bpm</option>
			<option value="midden">90–115</option>
			<option value="house">115–130</option>
			<option value="snel">≥ 130</option>
		</select>
		<button class="knop-rand" onclick={ververs} disabled={data?.vuil}>{data?.vuil ? 'Wordt bijgewerkt…' : 'Vernieuwen'}</button>
	</div>

	{#if fout}<p class="fout">{fout}</p>{/if}
	{#if speler.fout}<p class="fout">{speler.fout}</p>{/if}
	{#if data}
		{#if data.wacht}<p class="zacht klein">{data.wacht} kandidaten zijn nog niet geanalyseerd of verrijkt en vallen daarom nog buiten dit filter.</p>{/if}
		{#if !zichtbaar.length}
			<p class="zacht">
				{#if !data.berekend}Nog geen aanbevelingen: die komen zodra er een bibliotheek is (<a href="/muziek/import">importeren</a>) en het achtergrondwerk ze heeft berekend.
				{:else}Niets gevonden met deze filters.{/if}
			</p>
		{/if}
		<ul class="lijst">
			{#each zichtbaar as t (t.id)}
				<div class="kaart item">
					<TrackRij {t}>
						{#snippet extra()}
							<button class="rond" aria-label="Skip" onclick={() => oordeel(t, 'skip')}>✕</button>
							<button class="rond hart" aria-label="Like" onclick={() => oordeel(t, 'like')}>♥</button>
						{/snippet}
					</TrackRij>
					{#if t.uitleg}<p class="uitleg">{t.uitleg}</p>{/if}
					<a class="dz" href="https://www.deezer.com/track/{t.id}" target="_blank" rel="noopener">Open in Deezer ↗</a>
				</div>
			{/each}
		</ul>
	{/if}
</main>

<style>
	.zacht { color: var(--zacht); }
	.klein { font-size: 0.85rem; }
	.fout { color: var(--fout); }
	.filters { display: grid; grid-template-columns: 1fr 1fr; gap: 0.4rem; margin: 0.8rem 0; }
	select { font: inherit; font-size: 0.9rem; padding: 0.45rem 0.5rem; border-radius: 10px; border: 1px solid var(--lijn); background: var(--kaart); color: var(--inkt); min-width: 0; }
	.lijst { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 0.6rem; }
	.item { padding: 0.3rem 0.8rem 0.6rem; }
	.item :global(.rij) { border-bottom: 0; }
	.uitleg { margin: 0 0 0.3rem; font-size: 0.9rem; }
	.dz { font-size: 0.8rem; color: var(--zacht); }
	.rond { width: 40px; height: 40px; border-radius: 50%; border: 1px solid var(--lijn-sterk); background: var(--kaart); color: var(--inkt); font-size: 1rem; cursor: pointer; }
	.hart { color: var(--rood); }
</style>
