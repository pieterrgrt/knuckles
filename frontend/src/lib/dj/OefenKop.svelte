<script lang="ts">
	import type { DjOefening } from './oefenstand.svelte';
	let { o }: { o: DjOefening } = $props();
</script>

<a class="terug" href="/dj">‹ DJ'en</a>
{#if o.oef}
	<p class="label">Niveau {o.st.niveau + 1} van {o.oef.niveaus.length} · {o.niveau?.naam}</p>
	<h1>{o.oef.titel}</h1>
	<div class="score">
		<span>{o.sessie.goed}/{o.sessie.totaal} goed</span>
		<span class="recent">{#each o.st.recent.slice(-12) as r, i (i)}<i class:g={r}></i>{/each}</span>
	</div>
	{#if o.melding === 'omhoog'}<p class="melding omhoog">Niveau omhoog: {o.niveau?.naam}</p>{/if}
	{#if o.melding === 'omlaag'}<p class="melding">Even een niveau terug: {o.niveau?.naam}</p>{/if}
{/if}

<style>
	.terug { text-decoration: none; color: var(--zacht); font-size: 0.95rem; }
	.score { display: flex; justify-content: space-between; align-items: center; color: var(--zacht); font-size: 0.9rem; margin-bottom: 0.6rem; }
	.recent { display: flex; gap: 3px; }
	.recent i { width: 8px; height: 8px; border-radius: 50%; background: var(--fout); }
	.recent i.g { background: var(--goed); }
	.melding { background: var(--vlak); border-radius: 10px; padding: 0.5rem 0.8rem; }
	.melding.omhoog { background: var(--blauw-zacht); font-weight: 600; }
</style>
