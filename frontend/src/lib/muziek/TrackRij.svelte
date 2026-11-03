<script lang="ts">
	import type { Snippet } from 'svelte';
	import { TALEN } from '$lib/taal';
	import { speler } from './speler.svelte';
	import { tempoLabel, toonLabel, type Track } from './muziek';

	let { t, extra, details = true }: { t: Track; extra?: Snippet; details?: boolean } = $props();
	const kenmerken = $derived(
		[
			t.camelot ? `${toonLabel(t)} · ${t.camelot}` : null,
			t.tempo && (t.tempo_zeker ?? 0) >= 0.45 ? tempoLabel(t) : null,
			t.taal ? TALEN[t.taal] : t.instrumentaal ? 'instrumentaal' : null,
			t.genres?.[0] ?? null,
			t.jaar ? String(t.jaar) : null
		].filter(Boolean)
	);
</script>

<li class="rij">
	<button class="hoes" onclick={() => speler.speel(t.id)} aria-label="Fragment afspelen">
		{#if t.hoes}<img src={t.hoes} alt="" loading="lazy" />{/if}
		<span class="knop">{speler.laden === t.id ? '…' : speler.speelt === t.id ? '❚❚' : '▶'}</span>
		{#if speler.speelt === t.id}<i class="balk" style="width: {speler.voortgang * 100}%"></i>{/if}
	</button>
	<a class="tekst" href="/muziek/nummer/{t.id}">
		<strong>{t.titel}</strong>
		<small>{t.artiest}</small>
		{#if details && kenmerken.length}<small class="meta">{kenmerken.join(' · ')}</small>{/if}
	</a>
	{#if extra}<div class="extra">{@render extra()}</div>{/if}
</li>

<style>
	.rij { display: flex; gap: 0.75rem; align-items: center; padding: 0.5rem 0; border-bottom: 1px solid var(--lijn); }
	.hoes { position: relative; width: 52px; height: 52px; flex: none; border: 0; padding: 0; border-radius: 6px; overflow: hidden; background: var(--vinyl); cursor: pointer; }
	.hoes img { width: 100%; height: 100%; object-fit: cover; display: block; }
	.knop { position: absolute; inset: 0; display: grid; place-items: center; color: #fff; background: #0005; font-size: 0.9rem; }
	.balk { position: absolute; left: 0; bottom: 0; height: 3px; background: var(--rood); }
	.tekst { display: flex; flex-direction: column; min-width: 0; flex: 1; text-decoration: none; }
	.tekst strong, .tekst small { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
	.tekst small { color: var(--zacht); }
	.meta { font-size: 0.75rem; }
	.extra { display: flex; gap: 0.3rem; flex: none; }
</style>
