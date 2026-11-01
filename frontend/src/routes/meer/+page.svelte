<script lang="ts">
	import { inhoud } from '$lib/inhoud.svelte';
	import { lesKlaar, opslag } from '$lib/opslag.svelte';
	import { OEFENVOLGORDE, stand } from '$lib/voortgang';

	const b = $derived(inhoud.bundel);
	const lessenKlaar = $derived(inhoud.lessenOpVolgorde.filter((l) => lesKlaar(l.slug)).length);
	const antwoorden = $derived(OEFENVOLGORDE.reduce((n, s) => n + stand(s).totaal, 0));
	const SYNC: Record<string, string> = { ok: 'Gesynchroniseerd', bezig: 'Bezig…', offline: 'Offline: wordt later bijgewerkt', uit: 'Niet ingelogd' };

	const BINNENKORT = [
		{ titel: 'Bibliotheek en ontdekken', uitleg: 'Je Deezer-export, profiel en aanbevelingen met uitleg. Daarna staan ook al je nummers per taal klaar.' },
		{ titel: 'Jouw nummers ontleed', uitleg: 'Toonsoort, tempo en progressie per nummer, met eerlijke onzekerheid.' },
		{ titel: 'Setplanner', uitleg: 'Volgordes uit je bibliotheek op toonsoort, tempo en energie (heeft de bibliotheek nodig).' },
		{ titel: 'Stijlen en componisten', uitleg: 'Stamboom van periodes en genres, en een herkenningsquiz.' }
	];
	let taalStatus = $state<{ model: string; uitgaven_30d: number; budget: number; vertalen_kan: boolean; kalk_kan: boolean } | null>(null);
	$effect(() => {
		fetch('/api/taal/status').then((r) => (r.ok ? r.json() : null)).then((s) => (taalStatus = s)).catch(() => {});
	});

	async function uitloggen() {
		await fetch('/api/logout', { method: 'POST' });
		location.href = '/';
	}

	function exporteer() {
		const blob = new Blob([JSON.stringify(opslag.items, null, 2)], { type: 'application/json' });
		const a = document.createElement('a');
		a.href = URL.createObjectURL(blob);
		a.download = `knuckles-voortgang-${new Date().toISOString().slice(0, 10)}.json`;
		a.click();
		URL.revokeObjectURL(a.href);
	}
</script>

<main>
	<h1>Meer</h1>

	<section class="kaart cijfers">
		<div><strong class="flyer">{lessenKlaar}</strong><span>lessen af</span></div>
		<div><strong class="flyer">{antwoorden}</strong><span>antwoorden</span></div>
		<div><strong class="flyer">{OEFENVOLGORDE.reduce((n, s) => n + stand(s).hoogste + 1, 0)}</strong><span>niveaus</span></div>
	</section>

	{#if b}
		<h2>Niveau per oefening</h2>
		<table>
			<tbody>
				{#each OEFENVOLGORDE.filter((s) => b.oefeningen[s]) as s (s)}
					{@const st = stand(s)}
					<tr>
						<td><a href="/oefenen/{s}">{b.oefeningen[s].titel}</a></td>
						<td>{st.niveau + 1}/{b.oefeningen[s].niveaus.length}</td>
						<td class="zacht">{st.totaal ? `${Math.round((st.goed / st.totaal) * 100)}%` : '–'}</td>
					</tr>
				{/each}
			</tbody>
		</table>
	{/if}

	<h2>Binnenkort</h2>
	<ul class="binnenkort">
		{#each BINNENKORT as m (m.titel)}
			<li><strong>{m.titel}</strong><span>{m.uitleg}</span></li>
		{/each}
	</ul>

	{#if taalStatus}
		<h2>Vertalen</h2>
		<p class="zacht">
			{#if taalStatus.vertalen_kan}Model {taalStatus.model}; laatste 30 dagen ${taalStatus.uitgaven_30d.toFixed(2)} van ${taalStatus.budget.toFixed(2)} budget.{:else}Uit: geen API-sleutel op de server.{/if}
			Kalk: {taalStatus.kalk_kan ? 'gekoppeld' : 'niet gekoppeld'}.
		</p>
	{/if}

	<h2>Account</h2>
	<p class="zacht">Voortgang: {SYNC[opslag.sync]}. Alles wordt eerst op dit toestel bewaard en daarna met de server samengevoegd.</p>
	<div class="knoppen">
		<button class="knop-rand" onclick={exporteer}>Voortgang exporteren (JSON)</button>
		<button class="knop-rand" onclick={uitloggen}>Uitloggen</button>
	</div>

	<p class="colofon">
		Knuckles, naar Frankie Knuckles (1955–2014), de peetvader van house uit Chicago.
		Alle klank wordt in je browser gemaakt. Notatiefont afgeleid van Bravura (SIL Open Font License).
		Lesinhoud versie {b?.versie ?? '–'}.
	</p>
</main>

<style>
	.cijfers { display: grid; grid-template-columns: repeat(3, 1fr); text-align: center; }
	.cijfers div { display: flex; flex-direction: column; }
	.cijfers strong { font-size: 2rem; }
	.cijfers span { color: var(--zacht); font-size: 0.8rem; }
	table { width: 100%; border-collapse: collapse; }
	td { padding: 0.5rem 0; border-bottom: 1px solid var(--lijn); }
	td:not(:first-child) { text-align: right; width: 4.5rem; }
	td a { text-decoration: none; }
	.zacht { color: var(--zacht); }
	.binnenkort { list-style: none; padding: 0; margin: 0; }
	.binnenkort li { display: flex; flex-direction: column; padding: 0.55rem 0 0.55rem 0.9rem; border-left: 3px solid var(--blauw-zacht); margin-bottom: 0.4rem; }
	.binnenkort span { color: var(--zacht); font-size: 0.9rem; }
	.knoppen { display: flex; flex-wrap: wrap; gap: 0.5rem; }
	.colofon { margin-top: 2.5rem; font-size: 0.8rem; color: var(--zacht); }
</style>
