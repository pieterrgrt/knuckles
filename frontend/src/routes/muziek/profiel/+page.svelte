<script lang="ts">
	import { onMount } from 'svelte';
	import { MUZIEK_NAV } from '$lib/navigatie';
	import { api } from '$lib/muziek/muziek';
	import SubNav from '$lib/ui/SubNav.svelte';
	import { TALEN } from '$lib/taal';

	interface Profiel {
		aantal: number; genres: [string, number][]; talen: [string, number][]; artiesten: [string, number][];
		toonsoorten: [string, number][]; tempi: [number, number][]; decennia: [number, number][];
		momenten: number[][]; luisterbeurten: number;
	}
	let p = $state<Profiel | null>(null);
	let fout = $state('');
	onMount(async () => {
		try {
			p = await api<Profiel>('/api/bibliotheek/profiel');
		} catch (e) {
			fout = e instanceof Error ? e.message : 'Laden mislukt';
		}
	});
	const DAGEN = ['ma', 'di', 'wo', 'do', 'vr', 'za', 'zo'];
	const max = (xs: [unknown, number][]) => Math.max(1, ...xs.map((x) => x[1]));
	const maxMoment = $derived(p ? Math.max(1, ...p.momenten.flat()) : 1);
	const taalNaam = (t: string) => (t === 'instrumentaal' ? 'Instrumentaal' : (TALEN[t] ?? t));
	const toonMooi = (s: string) => s.replace(/#/g, '♯').replace(/(?<=[A-G])b/g, '♭').replace(' ', '-');
	const piek = $derived.by(() => {
		if (!p || !p.luisterbeurten) return '';
		let best = [0, 0, 0];
		p.momenten.forEach((rij, d) => rij.forEach((n, u) => n > best[2] && (best = [d, u, n])));
		const deel = (u: number) => (u < 6 ? "'s nachts" : u < 12 ? "'s ochtends" : u < 18 ? "'s middags" : "'s avonds");
		return `Je luistert het meest op ${['maandag', 'dinsdag', 'woensdag', 'donderdag', 'vrijdag', 'zaterdag', 'zondag'][best[0]]} ${deel(best[1])}, rond ${best[1]}:00.`;
	});
</script>

{#snippet balken(rijen: [string, number][], label: (k: string) => string = (k) => k)}
	<ul class="balken">
		{#each rijen as [k, n] (k)}
			<li><span>{label(String(k))}</span><i style="width: {(n / max(rijen)) * 100}%"></i></li>
		{/each}
	</ul>
{/snippet}

<main>
	<SubNav items={MUZIEK_NAV} />
	<h1>Profiel</h1>
	{#if fout}<p class="fout">{fout}</p>{/if}
	{#if p}
		{#if !p.aantal}
			<p class="zacht">Nog geen bibliotheek. <a href="/muziek/import">Importeer</a> eerst je Deezer-profiel of -export.</p>
		{:else}
			<p class="zacht">{p.aantal} nummers{p.luisterbeurten ? `, ${p.luisterbeurten} luisterbeurten` : ''}. Wat je vaak hoort en bewaart, weegt zwaarder.</p>

			<h2>Genres</h2>
			{#if p.genres.length}{@render balken(p.genres)}{:else}<p class="zacht">Wordt verrijkt via Deezer en MusicBrainz…</p>{/if}

			<h2>Artiesten</h2>
			{@render balken(p.artiesten.slice(0, 10))}

			<h2>Talen</h2>
			{#if p.talen.length}{@render balken(p.talen, taalNaam)}{:else}<p class="zacht">Wordt bepaald uit de songteksten…</p>{/if}

			<h2>Luistermomenten</h2>
			{#if p.luisterbeurten}
				<p class="zacht">{piek}</p>
				<div class="heat" role="img" aria-label="Luisterbeurten per dag en uur">
					{#each p.momenten as rij, d (d)}
						<span class="dag">{DAGEN[d]}</span>
						{#each rij as n, u (u)}<i title="{DAGEN[d]} {u}:00 – {n}" style="opacity: {n ? 0.15 + 0.85 * (n / maxMoment) : 0.06}"></i>{/each}
					{/each}
					<span></span>{#each Array.from({ length: 24 }) as _, u (u)}<span class="uur">{u % 6 === 0 ? u : ''}</span>{/each}
				</div>
			{:else}
				<p class="zacht">Alleen met de luistergeschiedenis uit je Deezer-export (<a href="/muziek/import">uploaden</a>).</p>
			{/if}

			<h2>Toonsoorten</h2>
			{#if p.toonsoorten.length}
				{@render balken(p.toonsoorten, toonMooi)}
				<p class="zacht klein">Alleen nummers waarvan de schatting betrouwbaar is.</p>
			{:else}<p class="zacht">Nog niets geanalyseerd.</p>{/if}

			<h2>Tempo</h2>
			{#if p.tempi.length}{@render balken(p.tempi.map(([b, n]) => [`${b}–${b + 9}`, n] as [string, number]))}{:else}<p class="zacht">Nog niets geanalyseerd.</p>{/if}

			<h2>Tijdperk</h2>
			{@render balken(p.decennia.map(([d, n]) => [`${d}s`, n] as [string, number]))}
		{/if}
	{/if}
</main>

<style>
	.zacht { color: var(--zacht); }
	.klein { font-size: 0.85rem; }
	.fout { color: var(--fout); }
	.balken { list-style: none; padding: 0; margin: 0; }
	.balken li { display: grid; grid-template-columns: 9.5rem 1fr; align-items: center; gap: 0.5rem; font-size: 0.9rem; margin: 0.15rem 0; }
	.balken span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
	.balken i { display: block; height: 10px; border-radius: 5px; background: var(--blauw); min-width: 3px; }
	.heat { display: grid; grid-template-columns: 1.6rem repeat(24, 1fr); gap: 2px; font-size: 0.65rem; color: var(--zacht); }
	.heat i { aspect-ratio: 1; background: var(--rood); border-radius: 2px; }
	.uur { text-align: left; }
</style>
