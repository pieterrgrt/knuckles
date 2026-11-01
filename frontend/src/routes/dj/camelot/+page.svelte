<script lang="ts">
	import { samenklank } from '$lib/audio';
	import { DJ_NAV } from '$lib/navigatie';
	import { camelotBuren, camelotToon, mooi, stemAkkoord, toonNaam } from '$lib/theorie';
	import SubNav from '$lib/ui/SubNav.svelte';

	let gekozen = $state('8A');
	const buren = $derived(new Set(camelotBuren(gekozen)));
	const pos = (i: number, r: number) => {
		const a = (i / 12) * 2 * Math.PI - Math.PI / 2;
		return { x: 160 + r * Math.cos(a), y: 160 + r * Math.sin(a) };
	};
	// 12 bovenaan, zoals op de meeste wielen
	const ring = Array.from({ length: 12 }, (_, i) => (i === 0 ? 12 : i));
	function kies(code: string) {
		gekozen = code;
		samenklank(stemAkkoord(camelotToon(code)));
	}
	const n = $derived(Number(gekozen.slice(0, -1)));
	const l = $derived(gekozen.slice(-1));
	const plus = (d: number) => `${((n - 1 + d + 12) % 12) + 1}${l}`;
</script>

<main>
	<SubNav items={DJ_NAV} />
	<h1>Camelot-wiel</h1>
	<p class="intro">De kwintencirkel met DJ-nummers. Buitenring: majeur (B), binnenring: mineur (A). Tik een toonsoort: wat er harmonisch bij past, licht op.</p>

	<svg viewBox="0 0 320 320" class="wiel">
		<circle cx="160" cy="160" r="156" class="plaat" />
		<circle cx="160" cy="160" r="46" class="label-rood" />
		{#each ring as nr, i (nr)}
			{#each [['B', 136], ['A', 90]] as [letter, r] (letter)}
				{@const code = `${nr}${letter}`}
				{@const p = pos(i, Number(r))}
				<g role="button" tabindex="0" class="vak" class:gekozen={code === gekozen} class:buur={buren.has(code) && code !== gekozen}
					onclick={() => kies(code)} onkeydown={(e) => e.key === 'Enter' && kies(code)}>
					<circle cx={p.x} cy={p.y} r={letter === 'B' ? 20 : 18} />
					<text x={p.x} y={p.y - 1} class="code">{code}</text>
					<text x={p.x} y={p.y + 10} class="toon">{mooi(camelotToon(code))}</text>
				</g>
			{/each}
		{/each}
		<text x="160" y="158" class="mid">{gekozen}</text>
		<text x="160" y="174" class="mid klein">{mooi(camelotToon(gekozen))}</text>
	</svg>

	<h2>Bij {gekozen} ({toonNaam(camelotToon(gekozen))})</h2>
	<ul class="regels">
		<li><b>{plus(-1)}</b> en <b>{plus(1)}</b>: één stap op het wiel, een kwint lager of hoger. Altijd veilig.</li>
		<li><b>{n}{l === 'A' ? 'B' : 'A'}</b>: de relatieve {l === 'A' ? 'majeur' : 'mineur'}, dezelfde tonen met een andere stemming.</li>
		<li><b>{plus(2)}</b>: energieboost (twee stappen). <b>{plus(7)}</b>: een halve toon omhoog, de 'toonsoortsprong'. Spaarzaam gebruiken.</li>
	</ul>
	<div class="knoppen">
		{#each [plus(-1), plus(1), `${n}${l === 'A' ? 'B' : 'A'}`, plus(2)] as c (c)}
			<button class="knop-rand" onclick={() => { samenklank(stemAkkoord(camelotToon(gekozen)), 1.4); setTimeout(() => samenklank(stemAkkoord(camelotToon(c)), 1.6), 1300); }}>Hoor {gekozen} → {c}</button>
		{/each}
	</div>
	<p><a href="/oefenen/dj-camelot">Oefen het wiel ›</a></p>
</main>

<style>
	.intro { color: var(--zacht); }
	.wiel { width: 100%; max-width: 380px; display: block; margin: 0 auto 0.5rem; }
	.plaat { fill: var(--vinyl); }
	.label-rood { fill: var(--rood); }
	.vak { cursor: pointer; outline: none; }
	.vak circle { fill: #2a2622; stroke: #4a443c; }
	.vak.buur circle { fill: var(--blauw); stroke: none; }
	.vak.gekozen circle { fill: #fbf8f2; stroke: none; }
	.code { fill: #ede6d8; font-size: 11px; font-weight: 800; text-anchor: middle; font-family: var(--font); }
	.toon { fill: #a0978a; font-size: 8.5px; text-anchor: middle; font-family: var(--font); }
	.gekozen .code, .gekozen .toon { fill: #1d1b18; }
	.buur .toon { fill: #e8f4fb; }
	.mid { fill: #fff; font-size: 20px; font-weight: 800; text-anchor: middle; font-family: var(--font); }
	.mid.klein { font-size: 12px; font-weight: 500; }
	.regels { padding-left: 1.1rem; }
	.regels li { margin-bottom: 0.4rem; }
	.knoppen { display: flex; flex-wrap: wrap; gap: 0.4rem; }
</style>
