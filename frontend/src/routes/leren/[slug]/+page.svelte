<script lang="ts">
	import { page } from '$app/state';
	import { inhoud } from '$lib/inhoud.svelte';
	import { lesAf, lesKlaar } from '$lib/opslag.svelte';
	import LesInhoud from '$lib/ui/LesInhoud.svelte';
	import { DJ_ROUTES } from '$lib/voortgang';

	const slug = $derived(page.params.slug ?? '');
	const les = $derived(inhoud.bundel?.lessen[slug]);
	const pad = $derived(inhoud.padVan(slug));
	const lijst = $derived(inhoud.lessenVan(pad));
	const terug = $derived(pad === 'dj' ? { href: '/dj', label: "DJ'en" } : { href: '/leren', label: 'Leerpad' });
	const oefenLink = $derived(les?.oefening ? (DJ_ROUTES[les.oefening] ?? `/oefenen/${les.oefening}`) : '');
	const i = $derived(lijst.findIndex((l) => l.slug === slug));
	const volgende = $derived(i >= 0 ? lijst[i + 1] : undefined);
	const oef = $derived(les?.oefening ? inhoud.bundel?.oefeningen[les.oefening] : undefined);
	const klaar = $derived(lesKlaar(slug));
</script>

<main>
	<a class="terug" href={terug.href}>‹ {terug.label}</a>
	{#if les}
		<p class="label">Les {i + 1} · {les.minuten} minuten</p>
		<h1>{les.titel}</h1>
		{#key slug}<LesInhoud bron={les.body} />{/key}

		<div class="einde">
			{#if klaar}
				<p class="label">Deze les is af ✓</p>
			{:else}
				<button class="knop-groot rood" onclick={() => lesAf(slug)}>Les afronden · +10 punten</button>
			{/if}
			{#if oef && les.oefening}
				<a class="knop-groot" href={oefenLink}>Oefenen: {oef.titel}</a>
			{/if}
			{#if volgende}
				<a class="knop-rand" href="/leren/{volgende.slug}">Volgende: {volgende.titel} ›</a>
			{/if}
		</div>
	{:else if inhoud.bundel}
		<p>Deze les bestaat niet (meer).</p>
	{/if}
</main>

<style>
	.terug { text-decoration: none; color: var(--zacht); font-size: 0.95rem; }
	.einde { display: flex; flex-direction: column; gap: 0.7rem; margin-top: 2.5rem; padding-top: 1.2rem; border-top: 1px solid var(--lijn); }
	.knop-rand { text-align: center; }
</style>
