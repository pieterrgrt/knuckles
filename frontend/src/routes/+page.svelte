<script lang="ts">
	import { inhoud } from '$lib/inhoud.svelte';
	import { DAGDOEL, dag, laatsteDagen, lesKlaar, reeks } from '$lib/opslag.svelte';
	import { oefeningVanDeDag, stand, volgendeLes } from '$lib/voortgang';
	import Logo from '$lib/ui/Logo.svelte';

	const vandaag = $derived(dag());
	const les = $derived(volgendeLes());
	const djLes = $derived(inhoud.lessenVan('dj').find((l) => !lesKlaar(l.slug)));
	const oefening = $derived(oefeningVanDeDag());
	const oef = $derived(inhoud.bundel?.oefeningen[oefening]);
	const dagen = $derived(laatsteDagen(14));
	const serie = $derived(reeks());
	const procent = $derived(Math.min(1, vandaag.punten / DAGDOEL));
	const groet = (() => {
		const u = new Date().getHours();
		return u < 6 ? 'Goedenacht' : u < 12 ? 'Goedemorgen' : u < 18 ? 'Goedemiddag' : 'Goedenavond';
	})();
	const R = 52;
	const OMTREK = 2 * Math.PI * R;
	const dagLetter = (d: string) => 'zmdwdvz'[new Date(d + 'T12:00').getDay()];
</script>

<main>
	<header>
		<Logo maat={34} />
		<p class="label">{groet}</p>
	</header>

	<section class="doel kaart">
		<svg viewBox="0 0 120 120" aria-hidden="true">
			<circle cx="60" cy="60" r={R} class="baan" />
			<circle cx="60" cy="60" r={R} class="voortgang" stroke-dasharray={OMTREK} stroke-dashoffset={OMTREK * (1 - procent)} />
			{#each Array.from({ length: 12 }) as _, i (i)}
				<circle cx="60" cy="60" r={R - 12 - i * 2.4} class="groef" />
			{/each}
			<circle cx="60" cy="60" r="14" class="label-rood" />
		</svg>
		<div>
			<p class="flyer groot">{vandaag.punten}<small>/{DAGDOEL}</small></p>
			<p class="zacht">
				{#if vandaag.punten >= DAGDOEL}Dagdoel gehaald. Mooi.
				{:else if vandaag.punten >= 10}Je reeks staat. Nog {DAGDOEL - vandaag.punten} punten voor het dagdoel.
				{:else}Tien punten houden je reeks in stand.{/if}
			</p>
			<p class="reeks"><strong>{serie}</strong> {serie === 1 ? 'dag' : 'dagen'} op rij</p>
		</div>
	</section>

	<div class="dagen" aria-label="Punten per dag, laatste twee weken">
		{#each dagen as d (d.datum)}
			<div class="dag" title="{d.datum}: {d.punten}">
				<i style="height: {Math.min(100, (d.punten / DAGDOEL) * 100)}%" class:vol={d.punten >= 10}></i>
				<span>{dagLetter(d.datum)}</span>
			</div>
		{/each}
	</div>

	<h2>Vandaag</h2>
	{#if oef}
		<a class="kaart blok" href="/oefenen/{oefening}">
			<span class="label">Oefening · 5 minuten</span>
			<span class="titel flyer">{oef.titel}</span>
			<span class="zacht">Niveau {stand(oefening).niveau + 1}: {oef.niveaus[stand(oefening).niveau]?.naam}</span>
		</a>
	{/if}
	{#if les}
		<a class="kaart blok" href="/leren/{les.slug}">
			<span class="label">Volgende les · {les.minuten} min</span>
			<span class="titel flyer">{les.titel}</span>
			<span class="zacht">{les.samenvatting}</span>
		</a>
	{/if}
	<div class="duo">
		<a class="kaart klein" href={djLes ? `/leren/${djLes.slug}` : '/dj'}>
			<span class="label">DJ'en</span>
			<span class="flyer">{djLes ? djLes.titel : 'Mengtafel'}</span>
		</a>
		<a class="kaart klein" href="/taal">
			<span class="label">Taal</span>
			<span class="flyer">Een nummer lezen</span>
		</a>
	</div>
	{#if !les && inhoud.bundel}
		<p class="zacht">Alle lessen zijn af. Herhaal er een via <a href="/leren">Leren</a>.</p>
	{/if}
</main>

<style>
	header { display: flex; align-items: center; gap: 0.6rem; margin-bottom: 1rem; }
	header p { margin: 0; }
	.doel { display: flex; align-items: center; gap: 1.1rem; }
	.doel svg { width: 116px; height: 116px; flex: none; transform: rotate(-90deg); }
	.baan { fill: var(--vinyl); stroke: var(--vlak-sterk); stroke-width: 8; }
	.voortgang { fill: none; stroke: var(--blauw); stroke-width: 8; stroke-linecap: round; transition: stroke-dashoffset .6s; }
	.groef { fill: none; stroke: #3a3530; stroke-width: 0.6; }
	.label-rood { fill: var(--rood); }
	.groot { font-size: 2.6rem; margin: 0; }
	.groot small { font-size: 1.1rem; color: var(--zacht); }
	.zacht { color: var(--zacht); margin: 0.2rem 0; font-size: 0.95rem; }
	.reeks { margin: 0.4rem 0 0; }
	.dagen { display: grid; grid-template-columns: repeat(14, 1fr); gap: 4px; margin: 1rem 0 0; height: 64px; }
	.dag { display: flex; flex-direction: column; justify-content: flex-end; align-items: center; gap: 3px; }
	.dag i { display: block; width: 100%; min-height: 3px; background: var(--vlak-sterk); border-radius: 3px; }
	.dag i.vol { background: var(--rood); }
	.dag span { font-size: 0.62rem; color: var(--zacht); }
	.blok { display: flex; flex-direction: column; gap: 0.15rem; text-decoration: none; margin-bottom: 0.7rem; }
	.titel { font-size: 1.4rem; }
	.duo { display: grid; grid-template-columns: 1fr 1fr; gap: 0.7rem; }
	.klein { display: flex; flex-direction: column; gap: 0.2rem; text-decoration: none; }
	.klein .flyer { font-size: 1.1rem; }
</style>
