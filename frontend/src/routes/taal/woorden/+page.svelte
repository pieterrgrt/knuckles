<script lang="ts">
	import { onMount } from 'svelte';
	import { TAAL_NAV } from '$lib/navigatie';
	import { opslag, vandaag } from '$lib/opslag.svelte';
	import { exporteer, TALEN, verwijderWoord, woorden, woordSleutel, type Woord } from '$lib/taal';
	import SubNav from '$lib/ui/SubNav.svelte';

	const lijst = $derived(woorden());
	const perTaal = $derived(Object.groupBy(lijst, (w) => w.taal ?? '?'));
	let kalkKan = $state(false);
	let bezig = $state<Record<string, boolean>>({});
	let melding = $state('');

	onMount(async () => {
		const r = await fetch('/api/taal/status').catch(() => null);
		if (r?.ok) kalkKan = (await r.json()).kalk_kan;
	});

	async function naarKalk(w: Woord) {
		const k = woordSleutel(w.taal, w.lemma || w.woord);
		bezig[k] = true;
		try {
			const r = await fetch('/api/taal/kalk', {
				method: 'POST',
				headers: { 'content-type': 'application/json' },
				body: JSON.stringify({ woord: w.woord, lemma: w.lemma, betekenis: w.betekenis, taal: w.taal, titel: w.titel, artiest: w.artiest })
			});
			if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? `HTTP ${r.status}`);
			opslag.zet(k, { ...w, kalk: vandaag() });
			return true;
		} catch (e) {
			melding = e instanceof Error ? e.message : 'Doorsturen mislukt';
			return false;
		} finally {
			bezig[k] = false;
		}
	}
	async function allesNaarKalk() {
		melding = '';
		let n = 0;
		for (const w of lijst.filter((w) => !w.kalk)) if (await naarKalk(w)) n++;
		if (n) melding = `${n} ${n === 1 ? 'woord' : 'woorden'} naar Kalk gestuurd; Kalk zoekt ze op bij de volgende verwerking.`;
	}
	function download() {
		const blob = new Blob([JSON.stringify(exporteer(lijst), null, 2)], { type: 'application/json' });
		const a = document.createElement('a');
		a.href = URL.createObjectURL(blob);
		a.download = `knuckles-woorden-${vandaag()}.json`;
		a.click();
		URL.revokeObjectURL(a.href);
	}
</script>

<main>
	<SubNav items={TAAL_NAV} />
	<h1>Woorden</h1>
	{#if !lijst.length}
		<p class="zacht">Nog geen woorden. Open een nummer bij <a href="/taal">Taal</a>, tik een woord aan en kies ‘Bewaar’.</p>
	{:else}
		<div class="acties">
			{#if kalkKan}<button class="knop-rand" onclick={allesNaarKalk} disabled={!lijst.some((w) => !w.kalk)}>Nieuwe woorden naar Kalk ({lijst.filter((w) => !w.kalk).length})</button>{/if}
			<button class="knop-rand" onclick={download}>Exporteren (JSON)</button>
		</div>
		{#if melding}<p class="melding">{melding}</p>{/if}
		{#if !kalkKan}<p class="zacht klein">Kalk is nog niet gekoppeld; exporteren werkt wel.</p>{/if}
		{#each Object.entries(perTaal) as [t, ws] (t)}
			<h2>{TALEN[t] ?? 'Taal onbekend'} <small>{ws?.length}</small></h2>
			<ul>
				{#each ws ?? [] as w (woordSleutel(w.taal, w.lemma || w.woord))}
					{@const k = woordSleutel(w.taal, w.lemma || w.woord)}
					<li>
						<div class="w">
							<strong>{w.lemma || w.woord}</strong>
							<span>{w.betekenis || '–'}</span>
							<small><a href="/taal/{w.trackId}">{w.titel}</a> · {w.artiest}{w.kalk ? ` · in Kalk sinds ${w.kalk}` : ''}</small>
						</div>
						<div class="knopjes">
							{#if kalkKan && !w.kalk}<button disabled={bezig[k]} onclick={() => naarKalk(w)}>Kalk</button>{/if}
							<button onclick={() => verwijderWoord(w)} aria-label="Verwijder">×</button>
						</div>
					</li>
				{/each}
			</ul>
		{/each}
	{/if}
</main>

<style>
	.zacht { color: var(--zacht); }
	.klein { font-size: 0.85rem; }
	.acties { display: flex; gap: 0.4rem; flex-wrap: wrap; }
	.melding { background: var(--vlak); border-radius: 10px; padding: 0.5rem 0.8rem; }
	h2 small { color: var(--zacht); font-size: 0.9rem; }
	ul { list-style: none; padding: 0; margin: 0; }
	li { display: flex; gap: 0.6rem; align-items: center; padding: 0.55rem 0; border-bottom: 1px solid var(--lijn); }
	.w { flex: 1; display: flex; flex-direction: column; }
	.w small { color: var(--zacht); font-size: 0.8rem; }
	.w small a { color: inherit; }
	.knopjes { display: flex; gap: 0.3rem; }
	.knopjes button { font: inherit; font-size: 0.85rem; border: 1px solid var(--lijn); background: var(--kaart); color: var(--inkt); border-radius: 8px; padding: 0.3rem 0.6rem; cursor: pointer; }
</style>
