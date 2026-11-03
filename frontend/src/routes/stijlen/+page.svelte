<script lang="ts">
	import { goto } from '$app/navigation';
	import { inhoud, type Stijl } from '$lib/inhoud.svelte';
	import { THEORIE_NAV } from '$lib/navigatie';
	import { banen, isKlassiek, jaren, schaal, stijlStand } from '$lib/stijlen';
	import SubNav from '$lib/ui/SubNav.svelte';

	let weergave = $state<'klassiek' | 'populair' | 'kaart'>('populair');
	let gekozen = $state<string | null>(null);
	const alle = $derived(inhoud.bundel?.stijlen?.knopen ?? []);
	const perId = $derived(new Map(alle.map((k) => [k.id, k])));
	const klassiek = $derived(weergave === 'klassiek');
	const knopen = $derived(alle.filter((k) => isKlassiek(k) === klassiek));
	const baan = $derived(banen(knopen, klassiek));
	const aantalBanen = $derived(Math.max(1, ...baan.values()) + 1);
	const B = 980;
	const H = 30;
	const BOVEN = 30;
	const x = (j: number) => 10 + schaal(j, klassiek) * (B - 20);
	const y = (id: string) => BOVEN + (baan.get(id) ?? 0) * H;
	const breedte = (k: Stijl) => Math.max(x(k.tot) - x(k.van), (B - 20) * 0.09);
	const ticks = $derived(klassiek ? [900, 1200, 1400, 1600, 1700, 1800, 1900, 2000] : [1900, 1920, 1940, 1960, 1980, 2000, 2020]);
	const randen = $derived(
		knopen.flatMap((k) =>
			k.invloeden
				.filter((i) => perId.has(i) && isKlassiek(perId.get(i)!) === klassiek)
				.map((i) => ({ van: perId.get(i)!, naar: k }))
		)
	);
	const actief = (a: Stijl, b: Stijl) => gekozen && (a.id === gekozen || b.id === gekozen);
	function pad(a: Stijl, b: Stijl) {
		const x1 = Math.min(x(a.van) + breedte(a), Math.max(x(a.van) + 20, x(b.van)));
		const y1 = y(a.id) + 11;
		const x2 = x(b.van) + 4;
		const y2 = y(b.id) + 11;
		const m = (x1 + x2) / 2;
		return `M${x1},${y1} C${m},${y1} ${m},${y2} ${x2},${y2}`;
	}
	function tik(k: Stijl) {
		if (gekozen === k.id) void goto(`/stijlen/${k.id}`);
		else gekozen = k.id;
	}
	const kleur = (k: Stijl) => (k.soort === 'componist' || k.soort === 'artiest' ? 'persoon' : 'stroming');

	// kaart: twee uitsneden, Europa en Amerika
	const KAARTEN = [
		{ naam: 'Europa', lon: [-4, 28], lat: [40, 61] },
		{ naam: 'Amerika', lon: [-100, -40], lat: [-26, 46] }
	];
	function plekken(kaart: (typeof KAARTEN)[number]) {
		const groep = new Map<string, { lat: number; lon: number; namen: Stijl[] }>();
		for (const k of alle) {
			const p = k.plaats;
			if (p.lon < kaart.lon[0] || p.lon > kaart.lon[1] || p.lat < kaart.lat[0] || p.lat > kaart.lat[1]) continue;
			const sleutel = `${p.lat},${p.lon}`;
			if (!groep.has(sleutel)) groep.set(sleutel, { lat: p.lat, lon: p.lon, namen: [] });
			groep.get(sleutel)!.namen.push(k);
		}
		return [...groep.values()];
	}
	const KW = 340;
	const kx = (kaart: (typeof KAARTEN)[number], lon: number) => ((lon - kaart.lon[0]) / (kaart.lon[1] - kaart.lon[0])) * KW;
	const kh = (kaart: (typeof KAARTEN)[number]) => (KW * (kaart.lat[1] - kaart.lat[0])) / (kaart.lon[1] - kaart.lon[0]) / Math.cos(((kaart.lat[0] + kaart.lat[1]) / 2) * (Math.PI / 180));
	const ky = (kaart: (typeof KAARTEN)[number], lat: number) => ((kaart.lat[1] - lat) / (kaart.lat[1] - kaart.lat[0])) * kh(kaart);
	const plaatsnaam = (namen: Stijl[]) => namen[0].plaats.naam;
</script>

<main>
	<SubNav items={THEORIE_NAV} />
	<h1>Stijlen</h1>
	<p class="intro">Van gregoriaans tot techno: wie beïnvloedde wie, wat je hoort, en voorbeelden om te luisteren. Tik een stijl om de lijnen te zien, nog eens om hem te openen.</p>
	<a class="kaart quiz" href="/stijlen/quiz">
		<span class="label">Herkenningsquiz</span>
		<span class="flyer">Raad de stijl van een blind fragment</span>
	</a>

	<div class="keuze">
		<button class:aan={weergave === 'populair'} onclick={() => ((weergave = 'populair'), (gekozen = null))}>Populair</button>
		<button class:aan={weergave === 'klassiek'} onclick={() => ((weergave = 'klassiek'), (gekozen = null))}>Klassiek</button>
		<button class:aan={weergave === 'kaart'} onclick={() => (weergave = 'kaart')}>Kaart</button>
	</div>

	{#if weergave !== 'kaart'}
		<div class="scroll">
			<svg viewBox="0 0 {B} {BOVEN + aantalBanen * H + 10}" width={B} class="tijdlijn">
				{#each ticks as j (j)}
					<line x1={x(j)} x2={x(j)} y1="16" y2={BOVEN + aantalBanen * H} class="tick" />
					<text x={x(j) + 3} y="12" class="jaar">{j}</text>
				{/each}
				{#each randen as r (r.van.id + r.naar.id)}
					<path d={pad(r.van, r.naar)} class="rand" class:aan={actief(r.van, r.naar)} class:uit={gekozen && !actief(r.van, r.naar)} />
				{/each}
				{#each knopen as k (k.id)}
					<g role="button" tabindex="0" class="knoop {kleur(k)}" class:gekozen={gekozen === k.id} class:gezien={stijlStand(k.id).gezien}
						onclick={() => tik(k)} onkeydown={(e) => e.key === 'Enter' && goto(`/stijlen/${k.id}`)}>
						<rect x={x(k.van)} y={y(k.id)} width={breedte(k)} height="22" rx="5" />
						<text x={x(k.van) + 6} y={y(k.id) + 15}>{k.naam}</text>
					</g>
				{/each}
			</svg>
		</div>
		<p class="legenda"><i class="stroming"></i> {klassiek ? 'periode' : 'genre'} <i class="persoon"></i> {klassiek ? 'componist' : 'artiest'} · lijn = invloed</p>
		{#if gekozen && perId.get(gekozen)}
			{@const k = perId.get(gekozen)!}
			<a class="kaart gekozen-kaart" href="/stijlen/{k.id}">
				<span class="label">{jaren(k)} · {k.plaats.naam}</span>
				<span class="flyer">{k.naam} ›</span>
				<span class="zacht">{k.context.split('. ')[0]}.</span>
			</a>
		{/if}
	{:else}
		{#each KAARTEN as kaart (kaart.naam)}
			<h2>{kaart.naam}</h2>
			<svg viewBox="-10 -10 {KW + 20} {kh(kaart) + 20}" class="kaartbeeld">
				<rect x="0" y="0" width={KW} height={kh(kaart)} class="zee" rx="8" />
				{#each plekken(kaart) as p (p.lat + ',' + p.lon)}
					<g>
						<circle cx={kx(kaart, p.lon)} cy={ky(kaart, p.lat)} r={3 + Math.sqrt(p.namen.length) * 2.2} class="stip" />
						<text x={kx(kaart, p.lon) + 8} y={ky(kaart, p.lat) + 4} class="plek">{plaatsnaam(p.namen)}</text>
					</g>
				{/each}
			</svg>
			<ul class="plekken">
				{#each plekken(kaart).sort((a, b) => b.namen.length - a.namen.length) as p (p.lat + ',' + p.lon)}
					<li><strong>{plaatsnaam(p.namen)}</strong> {#each p.namen as k, i (k.id)}{i ? ', ' : ''}<a href="/stijlen/{k.id}">{k.naam}</a>{/each}</li>
				{/each}
			</ul>
		{/each}
		<p class="zacht klein">Schematisch: elke stip is een stad, groter naarmate er meer stijlen of mensen vandaan komen.</p>
	{/if}
</main>

<style>
	.intro, .zacht { color: var(--zacht); }
	.klein { font-size: 0.82rem; }
	.quiz { display: flex; flex-direction: column; text-decoration: none; margin-bottom: 1rem; border-left: 4px solid var(--rood); }
	.quiz .flyer { font-size: 1.2rem; }
	.keuze { display: flex; gap: 0.3rem; margin-bottom: 0.6rem; }
	.keuze button { font: inherit; font-size: 0.9rem; border: 1px solid var(--lijn); background: var(--kaart); color: var(--inkt); padding: 0.35rem 0.9rem; border-radius: 999px; cursor: pointer; }
	.keuze button.aan { background: var(--inkt); color: var(--papier); }
	.scroll { overflow-x: auto; margin: 0 -1.1rem; padding: 0 1.1rem; -webkit-overflow-scrolling: touch; }
	.tijdlijn { display: block; font-size: 11px; }
	.tick { stroke: var(--lijn); stroke-width: 1; }
	.jaar { fill: var(--zacht); font-size: 10px; }
	.rand { fill: none; stroke: var(--lijn-sterk); stroke-width: 1.2; opacity: 0.7; }
	.rand.aan { stroke: var(--rood); stroke-width: 2; opacity: 1; }
	.rand.uit { opacity: 0.12; }
	.knoop { cursor: pointer; }
	.knoop rect { fill: var(--blauw-zacht); stroke: var(--blauw); stroke-width: 1; }
	.knoop.persoon rect { fill: var(--vlak); stroke: var(--lijn-sterk); }
	.knoop.gekozen rect { fill: var(--rood); stroke: var(--rood); }
	.knoop.gekozen text { fill: #fff; }
	.knoop text { fill: var(--inkt); font-weight: 600; pointer-events: none; }
	.knoop.gezien text { font-weight: 800; }
	.legenda { font-size: 0.8rem; color: var(--zacht); display: flex; align-items: center; gap: 0.35rem; }
	.legenda i { display: inline-block; width: 14px; height: 10px; border-radius: 3px; }
	.legenda .stroming { background: var(--blauw-zacht); border: 1px solid var(--blauw); }
	.legenda .persoon { background: var(--vlak); border: 1px solid var(--lijn-sterk); margin-left: 0.5rem; }
	.gekozen-kaart { display: flex; flex-direction: column; text-decoration: none; margin-top: 0.6rem; }
	.gekozen-kaart .flyer { font-size: 1.3rem; }
	.kaartbeeld { width: 100%; display: block; }
	.zee { fill: var(--blauw-zacht); opacity: 0.35; }
	.stip { fill: var(--rood); opacity: 0.85; }
	.plek { font-size: 10px; fill: var(--inkt); font-weight: 600; }
	.plekken { list-style: none; padding: 0; font-size: 0.9rem; }
	.plekken li { padding: 0.3rem 0; border-bottom: 1px solid var(--lijn); }
</style>
