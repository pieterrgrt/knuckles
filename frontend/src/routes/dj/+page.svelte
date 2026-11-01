<script lang="ts">
	import { inhoud } from '$lib/inhoud.svelte';
	import { lesKlaar } from '$lib/opslag.svelte';
	import { DJ_NAV } from '$lib/navigatie';
	import { DJ_OEFENINGEN, DJ_ROUTES, stand } from '$lib/voortgang';
	import SubNav from '$lib/ui/SubNav.svelte';

	const pad = $derived(inhoud.pad('dj'));
	const lessen = $derived(inhoud.lessenVan('dj'));
	const volgende = $derived(lessen.find((l) => !lesKlaar(l.slug))?.slug);
	const oefeningen = $derived(DJ_OEFENINGEN.filter((s) => inhoud.bundel?.oefeningen[s]));
</script>

<main>
	<SubNav items={DJ_NAV} />
	<p class="label">Draaien · {lessen.filter((l) => lesKlaar(l.slug)).length} van {lessen.length} lessen</p>
	<h1>DJ'en</h1>
	<p class="intro">Tellen, beatmatchen en harmonisch mixen, met twee decks die in je browser draaien. De muziek is gesynthetiseerd: je kunt er alles mee doen, en het werkt offline.</p>

	<h2>Oefenen</h2>
	<div class="raster">
		{#each oefeningen as s (s)}
			{@const oef = inhoud.bundel!.oefeningen[s]}
			{@const st = stand(s)}
			<a class="kaart" href={DJ_ROUTES[s]}>
				<span class="titel flyer">{oef.titel}</span>
				<span class="niveau">{#each oef.niveaus as _, i (i)}<i class:aan={i <= st.niveau}></i>{/each}</span>
				<small>{oef.niveaus[st.niveau]?.naam}</small>
			</a>
		{/each}
	</div>

	{#if pad}
		{#each pad.hoofdstukken as h, hi (h.id)}
			<h2><span class="nr">{String(hi + 1).padStart(2, '0')}</span> {h.titel}</h2>
			<ol>
				{#each h.lessen as slug (slug)}
					{@const les = inhoud.bundel?.lessen[slug]}
					{#if les}
						<li>
							<a href="/leren/{slug}" class:klaar={lesKlaar(slug)} class:volgende={slug === volgende}>
								<span class="stip" aria-hidden="true"></span>
								<span class="tekst"><strong>{les.titel}</strong><small>{les.samenvatting}</small></span>
								<span class="min">{les.minuten}′</span>
							</a>
						</li>
					{/if}
				{/each}
			</ol>
		{/each}
	{/if}
</main>

<style>
	.intro { color: var(--zacht); }
	.raster { display: grid; grid-template-columns: 1fr 1fr; gap: 0.7rem; }
	.raster a { display: flex; flex-direction: column; gap: 0.35rem; text-decoration: none; min-height: 112px; }
	.titel { font-size: 1.15rem; }
	.niveau { display: flex; gap: 3px; }
	.niveau i { flex: 1; height: 5px; border-radius: 3px; background: var(--vlak-sterk); }
	.niveau i.aan { background: var(--rood); }
	.nr { color: var(--rood); margin-right: 0.3rem; }
	ol { list-style: none; padding: 0; margin: 0; }
	li a { display: flex; gap: 0.8rem; align-items: center; padding: 0.7rem 0; border-bottom: 1px solid var(--lijn); text-decoration: none; }
	.tekst { flex: 1; display: flex; flex-direction: column; }
	small { color: var(--zacht); font-size: 0.85rem; line-height: 1.35; }
	.min { color: var(--zacht); font-size: 0.85rem; }
	.stip { width: 18px; height: 18px; border-radius: 50%; border: 2px solid var(--lijn-sterk); flex: none; position: relative; }
	.klaar .stip { background: var(--inkt); border-color: var(--inkt); }
	.klaar .stip::after { content: ''; position: absolute; inset: 5px; border-radius: 50%; background: var(--rood); }
	.volgende .stip { border-color: var(--blauw); box-shadow: 0 0 0 3px var(--blauw-zacht); }
</style>
