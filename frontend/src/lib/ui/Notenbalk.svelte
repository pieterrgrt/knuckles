<script lang="ts">
	import { melodie, samenklank } from '$lib/audio';
	import { diatonisch, midi, parseNoot } from '$lib/theorie';

	interface Props { sleutel?: 'g' | 'f'; noten?: string[]; samen?: boolean; groot?: boolean; markeer?: 'goed' | 'fout' | null; speelbaar?: boolean }
	let { sleutel = 'g', noten = [], samen = false, groot = false, markeer = null, speelbaar = true }: Props = $props();

	// SMuFL: 1 em = 4 lijnafstanden. Lijnafstand 10 → lettergrootte 40.
	const G = 10, TOP = 40;
	const onder = TOP + 4 * G;
	const ref = $derived(diatonisch(sleutel === 'g' ? 'E4' : 'G2')); // onderste lijn
	const y = (d: number) => onder - (d - ref) * (G / 2);
	const stap = $derived(samen ? 0 : noten.length > 6 ? 30 : 38);
	const breedte = $derived(70 + Math.max(1, samen ? 1 : noten.length) * (stap || 38) + 10);
	const ACC: Record<number, string> = { 1: '', [-1]: '', 2: '', [-2]: '' };

	function hulplijnen(d: number): number[] {
		const lijnen: number[] = [];
		for (let k = ref - 2; k >= d; k -= 2) lijnen.push(k);
		for (let k = ref + 10; k <= d; k += 2) lijnen.push(k);
		return lijnen;
	}
	function speel() {
		if (!speelbaar) return;
		const m = noten.map(midi);
		if (samen) samenklank(m);
		else melodie(m, 110);
	}
</script>

<button class="balk" class:groot class:stil={!speelbaar} onclick={speel} aria-label="Speel de noten">
	<svg viewBox="0 0 {breedte} 130">
		{#each [0, 1, 2, 3, 4] as i (i)}
			<line x1="4" x2={breedte - 4} y1={TOP + i * G} y2={TOP + i * G} class="lijn" />
		{/each}
		<text x="10" y={sleutel === 'g' ? TOP + 3 * G : TOP + G} class="smufl">{sleutel === 'g' ? '' : ''}</text>
		{#each noten as n, i (i)}
			{@const d = diatonisch(n)}
			{@const x = 70 + i * stap}
			{@const acc = parseNoot(n).acc}
			{#each hulplijnen(d) as h (h)}
				<line x1={x - 5} x2={x + 17} y1={y(h)} y2={y(h)} class="lijn" />
			{/each}
			{#if acc}<text x={x - 13} y={y(d)} class="smufl {markeer ?? ''}">{ACC[acc]}</text>{/if}
			<text x={x} y={y(d)} class="smufl {markeer ?? ''}">{''}</text>
		{/each}
	</svg>
</button>

<style>
	.balk { display: block; width: 100%; background: none; border: 0; padding: 0; margin: 0.8rem 0; cursor: pointer; color: var(--inkt); }
	svg { width: 100%; max-width: 420px; height: auto; display: block; margin: 0 auto; }
	.groot svg { max-width: 300px; }
	.stil { cursor: default; }
	.lijn { stroke: var(--inkt); stroke-width: 1; opacity: 0.75; }
	.smufl { font-family: 'Knuckles Notatie'; font-size: 40px; fill: var(--inkt); }
	.goed { fill: var(--goed); }
	.fout { fill: var(--fout); }
</style>
