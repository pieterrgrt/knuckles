<script lang="ts">
	import { toon, nu } from '$lib/audio';
	import { midi, mooi, nootNaam } from '$lib/theorie';

	interface Props {
		van?: string;
		tot?: string;
		noten?: (string | number)[];
		labels?: boolean;
		label?: string;
		mollen?: boolean;
		markeer?: Record<number, 'goed' | 'fout'>;
		onnoot?: (m: number) => void;
	}
	let { van = 'C4', tot = 'B4', noten = [], labels = false, label = '', mollen = false, markeer = {}, onnoot }: Props = $props();

	const ZWART = new Set([1, 3, 6, 8, 10]);
	const W = 24;
	let ingedrukt = $state<number | null>(null);

	const bereik = $derived.by(() => {
		const a = midi(van);
		const b = midi(tot);
		const wit: number[] = [];
		const zwart: { m: number; x: number }[] = [];
		for (let m = a; m <= b; m++) {
			if (ZWART.has(m % 12)) zwart.push({ m, x: wit.length * W - 7 });
			else wit.push(m);
		}
		return { wit, zwart };
	});
	const aan = $derived(new Set(noten.map((n) => (typeof n === 'number' ? n : midi(n)))));

	function druk(m: number) {
		ingedrukt = m;
		toon(m, nu(0.01), 1.1);
		onnoot?.(m);
		setTimeout(() => ingedrukt === m && (ingedrukt = null), 180);
	}
	const kleur = (m: number) => (markeer[m] ? markeer[m] : aan.has(m) ? 'aan' : '');
	const naam = (m: number) => mooi(nootNaam(m, mollen, false));
</script>

<figure class="klavier">
	<svg viewBox="0 0 {bereik.wit.length * W + 1} 104" role="group" aria-label={label || 'klavier'}>
		{#each bereik.wit as m, i (m)}
			<rect
				x={i * W + 0.5} y="0.5" width={W - 1} height="102" rx="3"
				class="wit {kleur(m)}" class:in={ingedrukt === m}
				role="button" tabindex="-1" aria-label={naam(m)}
				onpointerdown={(e) => { e.preventDefault(); druk(m); }}
			/>
			{#if labels && (aan.has(m) || m % 12 === 0)}
				<text x={i * W + W / 2} y="94" class="lbl" class:sterk={aan.has(m)}>{naam(m)}</text>
			{/if}
		{/each}
		{#each bereik.zwart as z (z.m)}
			<rect
				x={z.x} y="0.5" width="14" height="62" rx="2"
				class="zwart {kleur(z.m)}" class:in={ingedrukt === z.m}
				role="button" tabindex="-1" aria-label={naam(z.m)}
				onpointerdown={(e) => { e.preventDefault(); druk(z.m); }}
			/>
			{#if labels && aan.has(z.m)}
				<text x={z.x + 7} y="56" class="lbl zw">{naam(z.m)}</text>
			{/if}
		{/each}
	</svg>
	{#if label}<figcaption>{label}</figcaption>{/if}
</figure>

<style>
	.klavier { margin: 1rem 0; }
	svg { width: 100%; height: auto; max-height: 180px; touch-action: manipulation; user-select: none; -webkit-user-select: none; }
	.wit { fill: var(--toets-wit); stroke: var(--lijn); cursor: pointer; }
	.zwart { fill: var(--toets-zwart); cursor: pointer; }
	.aan.wit { fill: var(--blauw-zacht); }
	.aan.zwart { fill: var(--blauw); }
	.goed { fill: var(--goed) !important; }
	.fout { fill: var(--fout) !important; }
	.in { filter: brightness(0.85); }
	.lbl { font-size: 9px; text-anchor: middle; fill: var(--zacht); pointer-events: none; font-family: var(--font); }
	.lbl.sterk { fill: var(--inkt); font-weight: 700; }
	.lbl.zw { fill: #fff; font-size: 7px; font-weight: 700; }
	figcaption { font-size: 0.85rem; color: var(--zacht); text-align: center; margin-top: 0.3rem; }
</style>
