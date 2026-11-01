<script lang="ts">
	import { inhoud } from '$lib/inhoud.svelte';
	import { lesKlaar } from '$lib/opslag.svelte';
	import { volgendeLes } from '$lib/voortgang';
	import { THEORIE_NAV } from '$lib/navigatie';
	import SubNav from '$lib/ui/SubNav.svelte';

	const b = $derived(inhoud.bundel);
	const volgende = $derived(volgendeLes()?.slug);
	const aantal = $derived(inhoud.lessenOpVolgorde.length);
	const klaar = $derived(inhoud.lessenOpVolgorde.filter((l) => lesKlaar(l.slug)).length);
</script>

<main>
	<SubNav items={THEORIE_NAV} />
	<p class="label">Leerpad · {klaar} van {aantal} lessen</p>
	<h1>{b?.leerpad.titel ?? 'Leren'}</h1>
	{#if b}
		{#each b.leerpad.hoofdstukken as h, hi (h.id)}
			<h2><span class="nr">{String(hi + 1).padStart(2, '0')}</span> {h.titel}</h2>
			<ol>
				{#each h.lessen as slug (slug)}
					{@const les = b.lessen[slug]}
					<li>
						<a href="/leren/{slug}" class:klaar={lesKlaar(slug)} class:volgende={slug === volgende}>
							<span class="stip" aria-hidden="true"></span>
							<span class="tekst">
								<strong>{les.titel}</strong>
								<small>{les.samenvatting}</small>
							</span>
							<span class="min">{les.minuten}′</span>
						</a>
					</li>
				{/each}
			</ol>
		{/each}
	{/if}
</main>

<style>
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
