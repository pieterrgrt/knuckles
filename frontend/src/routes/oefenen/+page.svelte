<script lang="ts">
	import { inhoud } from '$lib/inhoud.svelte';
	import { OEFENVOLGORDE, stand } from '$lib/voortgang';
	import { THEORIE_NAV } from '$lib/navigatie';
	import SubNav from '$lib/ui/SubNav.svelte';

	const b = $derived(inhoud.bundel);
	const lijst = $derived(OEFENVOLGORDE.filter((s) => b?.oefeningen[s]).map((s) => ({ soort: s, oef: b!.oefeningen[s], st: stand(s) })));
</script>

<main>
	<SubNav items={THEORIE_NAV} />
	<p class="label">Gehoortraining en notenlezen</p>
	<h1>Oefenen</h1>
	<p class="intro">Elke oefening past zich aan: tien van de twaalf goed en je gaat een niveau omhoog. Wat je vaak mist, komt vaker terug. Alles werkt offline.</p>
	<div class="raster">
		{#each lijst as { soort, oef, st } (soort)}
			<a class="kaart" href="/oefenen/{soort}">
				<span class="titel flyer">{oef.titel}</span>
				<span class="niveau">
					{#each oef.niveaus as _, i (i)}<i class:aan={i <= st.niveau} class:hoogste={i <= st.hoogste}></i>{/each}
				</span>
				<small>{oef.niveaus[st.niveau]?.naam}</small>
				{#if st.totaal}<small class="zacht">{Math.round((st.goed / st.totaal) * 100)}% goed van {st.totaal}</small>{/if}
			</a>
		{/each}
	</div>
</main>

<style>
	.intro { color: var(--zacht); }
	.raster { display: grid; grid-template-columns: 1fr 1fr; gap: 0.7rem; }
	a { display: flex; flex-direction: column; gap: 0.35rem; text-decoration: none; min-height: 128px; }
	.titel { font-size: 1.2rem; }
	.niveau { display: flex; gap: 3px; }
	.niveau i { flex: 1; height: 5px; border-radius: 3px; background: var(--vlak-sterk); }
	.niveau i.hoogste { background: var(--blauw-zacht); }
	.niveau i.aan { background: var(--rood); }
	small { font-size: 0.82rem; line-height: 1.3; }
	.zacht { color: var(--zacht); margin-top: auto; }
</style>
