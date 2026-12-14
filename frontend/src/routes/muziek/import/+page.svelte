<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import { MUZIEK_NAV } from '$lib/navigatie';
	import { api } from '$lib/muziek/muziek';
	import SubNav from '$lib/ui/SubNav.svelte';

	interface Verslag { tabblad: string; soort: string | null; regels: number; nieuw?: number; bekend?: number; 'te kort'?: number; uitleg: string }
	interface Status {
		bibliotheek: number; lijsten: number; luisterbeurten: number; te_koppelen: number; onbekend: number;
		te_verrijken: number; te_analyseren: number; geanalyseerd: number; kandidaten: number; analyse_kan: boolean;
		deezer: { id: number; naam: string; t: number } | null;
		lastfm: { naam: string; t: number; scrobbles: number } | null;
		lastfm_kan: boolean;
		export: { naam: string; t: number; verslag: Verslag[] } | null;
		taak: {
			naam: string | null; laatste: string | null; tekst: string; fout: string | null;
			uitkomst: { naam: string; lijsten?: number; nummers?: number; loved?: number; scrobbles?: number; nieuw?: number } | null;
		};
	}
	let st = $state<Status | null>(null);
	let invoer = $state('');
	let lfm = $state('');
	let bezig = $state(false);
	let fout = $state('');
	let verslag = $state<Verslag[] | null>(null);
	let timer: ReturnType<typeof setInterval>;

	async function ververs() {
		try {
			st = await api<Status>('/api/bibliotheek/status');
			if (!invoer && st.deezer) invoer = String(st.deezer.id);
			if (!lfm && st.lastfm) lfm = st.lastfm.naam;
		} catch (e) {
			fout = e instanceof Error ? e.message : 'Status ophalen mislukt';
		}
	}
	onMount(() => {
		void ververs();
		timer = setInterval(ververs, 4000);
	});
	onDestroy(() => clearInterval(timer));

	async function deezer(e: SubmitEvent) {
		e.preventDefault();
		fout = '';
		try {
			await api('/api/bibliotheek/deezer', { json: { invoer } });
			await ververs();
		} catch (e) {
			fout = e instanceof Error ? e.message : 'Mislukt';
		}
	}
	async function lastfm(e: SubmitEvent) {
		e.preventDefault();
		fout = '';
		try {
			await api('/api/bibliotheek/lastfm', { json: { invoer: lfm } });
			await ververs();
		} catch (e) {
			fout = e instanceof Error ? e.message : 'Mislukt';
		}
	}
	async function upload(e: Event) {
		const input = e.currentTarget as HTMLInputElement;
		const bestand = input.files?.[0];
		if (!bestand) return;
		bezig = true;
		fout = '';
		verslag = null;
		const fd = new FormData();
		fd.append('bestand', bestand);
		try {
			const r = await api<{ verslag: Verslag[] }>('/api/bibliotheek/export', { method: 'POST', body: fd });
			verslag = r.verslag;
			await ververs();
		} catch (e) {
			fout = e instanceof Error ? e.message : 'Upload mislukt';
		} finally {
			bezig = false;
			input.value = '';
		}
	}
	async function opnieuw() {
		await api('/api/bibliotheek/opnieuw', { json: {} });
		await ververs();
	}
	const datum = (t: number) => new Date(t * 1000).toLocaleString('nl-NL', { dateStyle: 'medium', timeStyle: 'short' });
	const SOORT: Record<string, string> = { favorieten: 'favorieten', geschiedenis: 'luistergeschiedenis', afspeellijst: 'afspeellijst' };
	// minuten, ruwweg: verrijken ±3 s per nummer (MusicBrainz 1/s), analyseren ±8 s
	const resterend = $derived(st ? Math.ceil((st.te_koppelen * 0.5 + st.te_verrijken * 3 + (st.analyse_kan ? st.te_analyseren * 8 : 0)) / 60) : 0);
</script>

<main>
	<SubNav items={MUZIEK_NAV} />
	<h1>Importeren</h1>

	<section class="kaart">
		<h2>Deezer-profiel</h2>
		<p class="zacht">Favorieten en je eigen openbare afspeellijsten, live van Deezer, zonder in te loggen. Je ID staat in de link naar je profiel: deezer.com/profile/<strong>12345678</strong>. Opnieuw importeren werkt de lijsten bij.</p>
		<form onsubmit={deezer}>
			<input bind:value={invoer} placeholder="Gebruikers-ID of profiellink" inputmode="url" />
			<button class="knop-rand" disabled={!!st?.taak.naam || !invoer.trim()}>{st?.taak.naam === 'deezer' ? 'Bezig…' : 'Importeren'}</button>
		</form>
		{#if st?.taak.naam === 'deezer'}<p class="zacht">{st.taak.tekst}</p>{/if}
		{#if st?.taak.laatste === 'deezer' && st.taak.fout}<p class="fout">{st.taak.fout}</p>{/if}
		{#if st?.taak.laatste === 'deezer' && st.taak.uitkomst}<p class="goed">Klaar: {st.taak.uitkomst.lijsten} afspeellijsten en {st.taak.uitkomst.nummers} plaatsingen van {st.taak.uitkomst.naam}.</p>
		{:else if st?.deezer}<p class="zacht klein">Laatst: {st.deezer.naam} ({st.deezer.id}), {datum(st.deezer.t)}.</p>{/if}
	</section>

	<section class="kaart">
		<h2>Last.fm</h2>
		{#if st && !st.lastfm_kan}
			<p class="zacht">Staat uit. Maak een gratis API-sleutel aan op <a href="https://www.last.fm/api/account/create" target="_blank" rel="noopener">last.fm/api</a> en zet die als <code>KN_LASTFM_KEY</code> in <code>.env</code> op de server.</p>
		{:else}
			<p class="zacht">Je complete luistergeschiedenis (scrobbles, ook van andere apps dan Deezer) en je loved tracks. Daarnaast gebruiken de aanbevelingen dan ook de vergelijkbare artiesten volgens Last.fm. Opnieuw importeren haalt alleen de nieuwe scrobbles op.</p>
			<form onsubmit={lastfm}>
				<input bind:value={lfm} placeholder="Gebruikersnaam of profiellink" autocapitalize="off" autocomplete="off" />
				<button class="knop-rand" disabled={!!st?.taak.naam || !lfm.trim()}>{st?.taak.naam === 'lastfm' ? 'Bezig…' : 'Importeren'}</button>
			</form>
			{#if st?.taak.naam === 'lastfm'}<p class="zacht">{st.taak.tekst}</p>{/if}
			{#if st?.taak.laatste === 'lastfm' && st.taak.fout}<p class="fout">{st.taak.fout}</p>{/if}
			{#if st?.taak.laatste === 'lastfm' && st.taak.uitkomst}<p class="goed">Klaar: {st.taak.uitkomst.scrobbles} scrobbles en {st.taak.uitkomst.loved} loved tracks van {st.taak.uitkomst.naam}, waarvan {st.taak.uitkomst.nieuw} nummers nieuw; die worden nu aan Deezer gekoppeld.</p>
			{:else if st?.lastfm}<p class="zacht klein">Laatst: {st.lastfm.naam} ({st.lastfm.scrobbles} scrobbles), {datum(st.lastfm.t)}.</p>{/if}
		{/if}
	</section>

	<section class="kaart">
		<h2>Gegevensexport</h2>
		<p class="zacht">De AVG-export van Deezer (Account › Privacy › Mijn gegevens): .xlsx, .csv of de .zip. Favorieten en luistergeschiedenis worden herkend; alleen beurten van minstens 30 seconden tellen. Het bestand zelf wordt niet bewaard.</p>
		<label class="knop-rand bestand">
			{bezig ? 'Bezig met inlezen…' : 'Bestand kiezen'}
			<input type="file" accept=".xlsx,.csv,.zip" onchange={upload} disabled={bezig} />
		</label>
		{#each [verslag ?? st?.export?.verslag ?? []] as v (v)}
			{#if v.length}
				<table>
					<tbody>
						{#each v as r (r.tabblad)}
							<tr class:overgeslagen={!r.soort}>
								<td><strong>{r.tabblad}</strong><br /><small>{r.soort ? SOORT[r.soort] : r.uitleg}</small></td>
								<td>{#if r.soort}{r.nieuw ?? 0} nieuw{r.bekend ? `, ${r.bekend} bekend` : ''}{r['te kort'] ? `, ${r['te kort']} te kort` : ''}{/if}</td>
							</tr>
						{/each}
					</tbody>
				</table>
			{/if}
		{/each}
	</section>

	{#if st}
		<h2>Stand</h2>
		<dl>
			<dt>In je bibliotheek</dt><dd>{st.bibliotheek} nummers, {st.lijsten} lijsten</dd>
			<dt>Luisterbeurten</dt><dd>{st.luisterbeurten}</dd>
			<dt>Nog te koppelen</dt><dd>{st.te_koppelen}{st.onbekend ? ` (${st.onbekend} niet gevonden)` : ''}</dd>
			<dt>Nog te verrijken</dt><dd>{st.te_verrijken}</dd>
			<dt>Geanalyseerd</dt><dd>{st.analyse_kan ? `${st.geanalyseerd} (nog ${st.te_analyseren})` : 'analyse niet beschikbaar op de server'}</dd>
			<dt>Aanbevelingen</dt><dd>{st.kandidaten}</dd>
		</dl>
		{#if resterend > 1}<p class="zacht klein">Het achtergrondwerk loopt door als je de app sluit; nog ruwweg {resterend < 90 ? `${resterend} minuten` : `${Math.round(resterend / 60)} uur`}.</p>{/if}
		<button class="knop-rand" onclick={opnieuw}>Mislukte stappen opnieuw proberen</button>
	{/if}
	{#if fout}<p class="fout">{fout}</p>{/if}
</main>

<style>
	section { margin-bottom: 1rem; }
	section h2 { margin-top: 0.2rem; }
	code { font-size: 0.85em; }
	.zacht { color: var(--zacht); }
	.klein { font-size: 0.85rem; }
	.fout { color: var(--fout); }
	.goed { color: var(--goed); }
	form { display: flex; gap: 0.4rem; }
	input:not([type='file']) { flex: 1; min-width: 0; font: inherit; padding: 0.55rem 0.8rem; border-radius: 10px; border: 1px solid var(--lijn-sterk); background: var(--papier); color: var(--inkt); }
	.bestand { position: relative; overflow: hidden; }
	.bestand input { position: absolute; inset: 0; opacity: 0; cursor: pointer; }
	table { width: 100%; border-collapse: collapse; margin-top: 0.7rem; font-size: 0.88rem; }
	td { border-top: 1px solid var(--lijn); padding: 0.4rem 0; vertical-align: top; }
	td:last-child { text-align: right; }
	.overgeslagen { color: var(--zacht); }
	dl { display: grid; grid-template-columns: auto 1fr; gap: 0.25rem 1rem; margin: 0 0 1rem; }
	dt { color: var(--zacht); }
	dd { margin: 0; text-align: right; }
</style>
