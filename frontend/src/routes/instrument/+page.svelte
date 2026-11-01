<script lang="ts">
	import { akkoorden, melodie, samenklank, strum } from '$lib/audio';
	import {
		AKKOORDSOORTEN, KWINTENCIRKEL, TOONLADDERS, akkoordSymbool, diatonischeAkkoorden, gitaarGreep, greepTonen,
		metOctaven, midi, mooi, nootNaam, parseAkkoord, spelLadder, stemAkkoord
	} from '$lib/theorie';
	import Gitaar from '$lib/ui/Gitaar.svelte';
	import Klavier from '$lib/ui/Klavier.svelte';
	import Notenbalk from '$lib/ui/Notenbalk.svelte';
	import { THEORIE_NAV } from '$lib/navigatie';
	import SubNav from '$lib/ui/SubNav.svelte';

	type Tab = 'akkoord' | 'ladder' | 'cirkel';
	let tab = $state<Tab>('akkoord');
	const sym = (naam: string, s: string) => naam + (s === 'maj' ? '' : s === 'min' ? 'm' : s);
	const GRONDEN = ['C', 'C#', 'Db', 'D', 'Eb', 'E', 'F', 'F#', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B'];
	const SOORTEN = ['maj', 'min', '7', 'maj7', 'm7', 'dim', 'aug', 'sus2', 'sus4', 'm7b5', 'dim7', '6', 'm6', '9'];
	const LADDERS = Object.keys(TOONLADDERS);

	// ---------- akkoord ----------
	let grond = $state('C');
	let soort = $state('maj');
	const symbool = $derived(sym(grond, soort));
	const tonen = $derived.by(() => {
		const a = parseAkkoord(symbool);
		const basis = midi(`${grond}4`) >= 66 ? midi(`${grond}3`) : midi(`${grond}4`);
		return AKKOORDSOORTEN[a.soort].stappen.map((s) => basis + s);
	});
	const mollen = $derived(grond.includes('b') || grond === 'F');
	const heeftGreep = $derived(gitaarGreep(symbool) !== null);

	// ---------- toonladder ----------
	let lGrond = $state('C');
	let lSoort = $state('majeur');
	const namen = $derived(spelLadder(lGrond, lSoort));
	const ladderNoten = $derived.by(() => {
		const start = midi(`${lGrond}4`) >= 66 ? 3 : 4;
		const n = metOctaven(namen, start);
		return [...n, `${namen[0]}${start + 1}`];
	});
	const ladderAkk = $derived(
		lSoort === 'majeur' || lSoort === 'mineur' ? diatonischeAkkoorden(lGrond, lSoort as 'majeur' | 'mineur', false) : []
	);

	// ---------- kwintencirkel ----------
	let gekozen = $state(0);
	const k = $derived(KWINTENCIRKEL[gekozen]);
	const kAkk = $derived(diatonischeAkkoorden(k.majeur, 'majeur'));
	const pos = (i: number, r: number) => {
		const a = (i / 12) * 2 * Math.PI - Math.PI / 2;
		return { x: 150 + r * Math.cos(a), y: 150 + r * Math.sin(a) };
	};
	const voortekens = (v: number) => (v === 0 ? 'geen' : v > 0 ? `${v}♯` : `${-v}♭`);
	const buren = $derived(new Set([(gekozen + 11) % 12, gekozen, (gekozen + 1) % 12]));
</script>

<main>
	<SubNav items={THEORIE_NAV} />
	<p class="label">Zien en horen</p>
	<h1>Instrument</h1>
	<div class="tabs" role="tablist">
		<button role="tab" aria-selected={tab === 'akkoord'} onclick={() => (tab = 'akkoord')}>Akkoorden</button>
		<button role="tab" aria-selected={tab === 'ladder'} onclick={() => (tab = 'ladder')}>Toonladders</button>
		<button role="tab" aria-selected={tab === 'cirkel'} onclick={() => (tab = 'cirkel')}>Kwintencirkel</button>
	</div>

	{#if tab === 'akkoord'}
		<div class="kiezer">
			{#each GRONDEN as g (g)}<button class:aan={grond === g} onclick={() => { grond = g; samenklank(stemAkkoord(sym(g, soort))); }}>{mooi(g)}</button>{/each}
		</div>
		<div class="kiezer">
			{#each SOORTEN as s (s)}<button class:aan={soort === s} onclick={() => { soort = s; samenklank(stemAkkoord(sym(grond, s))); }}>{AKKOORDSOORTEN[s].naam}</button>{/each}
		</div>
		<h2>{akkoordSymbool(grond, soort)} <small>{AKKOORDSOORTEN[soort].naam}</small></h2>
		<p class="tonen">{tonen.map((m) => mooi(nootNaam(m, mollen, false))).join(' · ')}</p>
		<Klavier van="C3" tot="B5" noten={tonen} labels {mollen} />
		<div class="rij">
			<button class="knop-rand" onclick={() => samenklank(tonen, 1.8)}>Samen</button>
			<button class="knop-rand" onclick={() => melodie(tonen, 160)}>Na elkaar</button>
			{#if heeftGreep}<button class="knop-rand" onclick={() => { const g = gitaarGreep(symbool); if (g) strum(greepTonen(g)); }}>Gitaar</button>{/if}
		</div>
		{#key symbool}<Gitaar akkoord={symbool} />{/key}
	{:else if tab === 'ladder'}
		<div class="kiezer">
			{#each GRONDEN as g (g)}<button class:aan={lGrond === g} onclick={() => (lGrond = g)}>{mooi(g)}</button>{/each}
		</div>
		<div class="kiezer">
			{#each LADDERS as s (s)}<button class:aan={lSoort === s} onclick={() => (lSoort = s)}>{TOONLADDERS[s].naam}</button>{/each}
		</div>
		<h2>{mooi(lGrond)} {TOONLADDERS[lSoort].naam}</h2>
		<p class="tonen">{namen.map(mooi).join(' · ')}</p>
		<Notenbalk noten={ladderNoten} />
		<Klavier van="C3" tot="B5" noten={ladderNoten} labels mollen={namen.some((n) => n.includes('b'))} />
		<div class="rij">
			<button class="knop-rand" onclick={() => melodie(ladderNoten.map(midi), 150)}>Omhoog</button>
			<button class="knop-rand" onclick={() => melodie([...ladderNoten].reverse().map(midi), 150)}>Omlaag</button>
		</div>
		{#if ladderAkk.length}
			<h3>Akkoorden in deze toonsoort</h3>
			<div class="akk">
				{#each ladderAkk as a (a.romeins)}
					<button onclick={() => samenklank(stemAkkoord(sym(a.naam, a.soort)))}>
						<small>{a.romeins}</small><strong>{mooi(a.symbool)}</strong>
					</button>
				{/each}
			</div>
			<button class="knop-rand" onclick={() => akkoorden(ladderAkk.map((a) => stemAkkoord(sym(a.naam, a.soort))), 110, 1)}>Alle trappen na elkaar</button>
		{/if}
	{:else}
		<svg class="cirkel" viewBox="0 0 300 300">
			<circle cx="150" cy="150" r="146" class="plaat" />
			{#each [128, 112, 96] as r (r)}<circle cx="150" cy="150" {r} class="groef" />{/each}
			<circle cx="150" cy="150" r="40" class="midden" />
			{#each KWINTENCIRKEL as t, i (t.majeur)}
				{@const p = pos(i, 122)}
				{@const q = pos(i, 82)}
				<g role="button" tabindex="0" class="vak" class:gekozen={i === gekozen} class:buur={buren.has(i) && i !== gekozen}
					onclick={() => { gekozen = i; samenklank(stemAkkoord(t.majeur)); }}
					onkeydown={(e) => e.key === 'Enter' && (gekozen = i)}>
					<circle cx={p.x} cy={p.y} r="19" />
					<text x={p.x} y={p.y + 5} class="maj">{mooi(t.majeur)}</text>
					<text x={q.x} y={q.y + 4} class="min">{mooi(t.mineur)}</text>
				</g>
			{/each}
			<text x="150" y="146" class="mid">{mooi(k.majeur)}</text>
			<text x="150" y="162" class="mid klein">{voortekens(k.voortekens)}</text>
		</svg>
		<p class="uitleg">
			<strong>{mooi(k.majeur)}-majeur</strong> en <strong>{mooi(k.mineur.replace('m', ''))}-mineur</strong> delen dezelfde voortekens ({voortekens(k.voortekens)}).
			De buren {mooi(KWINTENCIRKEL[(gekozen + 11) % 12].majeur)} en {mooi(KWINTENCIRKEL[(gekozen + 1) % 12].majeur)} verschillen maar één toon: overgangen daarheen klinken natuurlijk.
		</p>
		<div class="akk">
			{#each kAkk as a (a.romeins)}
				<button onclick={() => samenklank(stemAkkoord(sym(a.naam, a.soort)))}>
					<small>{a.romeins}</small><strong>{mooi(a.symbool)}</strong>
				</button>
			{/each}
		</div>
	{/if}
</main>

<style>
	.tabs { display: flex; gap: 0.3rem; background: var(--vlak); padding: 0.25rem; border-radius: 12px; margin-bottom: 1rem; }
	.tabs button { flex: 1; font: inherit; font-size: 0.9rem; border: 0; background: none; color: var(--zacht); padding: 0.5rem; border-radius: 9px; cursor: pointer; }
	.tabs button[aria-selected='true'] { background: var(--kaart); color: var(--inkt); font-weight: 700; box-shadow: 0 1px 2px #0002; }
	.kiezer { display: flex; gap: 0.3rem; overflow-x: auto; padding: 0.2rem 0 0.5rem; scrollbar-width: none; }
	.kiezer button { flex: none; font: inherit; font-size: 0.9rem; border: 1px solid var(--lijn); background: var(--kaart); color: var(--inkt); padding: 0.35rem 0.7rem; border-radius: 999px; cursor: pointer; white-space: nowrap; }
	.kiezer button.aan { background: var(--inkt); color: var(--papier); border-color: var(--inkt); }
	h2 small { font-weight: 500; color: var(--zacht); font-size: 0.9rem; font-stretch: 100%; }
	.tonen { color: var(--zacht); margin: 0; }
	.rij { display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.5rem; }
	.akk { display: grid; grid-template-columns: repeat(7, 1fr); gap: 0.3rem; margin: 0.5rem 0 0.8rem; }
	.akk button { display: flex; flex-direction: column; align-items: center; font: inherit; border: 1px solid var(--lijn); background: var(--kaart); color: var(--inkt); border-radius: 8px; padding: 0.4rem 0.1rem; cursor: pointer; }
	.akk small { color: var(--zacht); font-size: 0.7rem; }
	.akk strong { font-size: 0.85rem; }
	.cirkel { width: 100%; max-width: 360px; display: block; margin: 0 auto; }
	.plaat { fill: var(--vinyl); }
	.groef { fill: none; stroke: #3a3530; stroke-width: 0.8; }
	.midden { fill: var(--rood); }
	.vak { cursor: pointer; outline: none; }
	.vak circle { fill: #2a2622; stroke: #4a443c; }
	.vak.buur circle { fill: var(--blauw); stroke: none; }
	.vak.gekozen circle { fill: #fbf8f2; stroke: none; }
	.maj { fill: #ede6d8; font-size: 14px; font-weight: 700; text-anchor: middle; font-family: var(--font); }
	.gekozen .maj { fill: #1d1b18; }
	.min { fill: #a0978a; font-size: 10.5px; text-anchor: middle; font-family: var(--font); }
	.mid { fill: #fff; font-size: 20px; font-weight: 800; text-anchor: middle; font-family: var(--font); }
	.mid.klein { font-size: 11px; font-weight: 500; }
	.uitleg { font-size: 0.95rem; }
</style>
