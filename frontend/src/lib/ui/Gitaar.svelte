<script lang="ts">
	import { strum } from '$lib/audio';
	import { gitaarGreep, greepTonen, mooi } from '$lib/theorie';

	interface Props { akkoord: string; klein?: boolean }
	let { akkoord, klein = false }: Props = $props();

	const greep = $derived(gitaarGreep(akkoord));
	const begin = $derived.by(() => {
		if (!greep) return 1;
		const gedrukt = greep.frets.filter((f) => f > 0);
		const max = Math.max(...gedrukt, 0);
		return max <= 4 ? 1 : Math.min(...gedrukt);
	});
	const SX = 14, FY = 18, X0 = 14, Y0 = 22;
	let speelt = $state(false);
	function speel() {
		if (!greep) return;
		strum(greepTonen(greep));
		speelt = true;
		setTimeout(() => (speelt = false), 400);
	}
</script>

<button class="gitaar" class:klein class:speelt onclick={speel} aria-label="Speel {akkoord}">
	<span class="naam">{mooi(akkoord)}</span>
	{#if greep}
		<svg viewBox="0 0 {X0 * 2 + SX * 5} {Y0 + FY * 5 + 8}">
			{#if begin === 1}
				<rect x={X0 - 1} y={Y0 - 3} width={SX * 5 + 2} height="3" class="kam" />
			{:else}
				<text x={X0 - 5} y={Y0 + FY / 2 + 3} class="fretnr">{begin}</text>
			{/if}
			{#each [0, 1, 2, 3, 4, 5] as f (f)}
				<line x1={X0} x2={X0 + SX * 5} y1={Y0 + f * FY} y2={Y0 + f * FY} class="fret" />
			{/each}
			{#each greep.frets as fr, s (s)}
				<line x1={X0 + s * SX} x2={X0 + s * SX} y1={Y0} y2={Y0 + FY * 5} class="snaar" />
				{#if fr < 0}
					<text x={X0 + s * SX} y={Y0 - 7} class="mark">×</text>
				{:else if fr === 0}
					<circle cx={X0 + s * SX} cy={Y0 - 10} r="3.5" class="open" />
				{:else}
					<circle cx={X0 + s * SX} cy={Y0 + (fr - begin + 0.5) * FY} r="5.5" class="vinger" />
				{/if}
			{/each}
			{#if greep.barre && begin > 1}
				{@const snaren = greep.frets.map((f, i) => [f, i]).filter(([f]) => f === begin).map(([, i]) => i)}
				{#if snaren.length > 1}
					<rect x={X0 + Math.min(...snaren) * SX - 5} y={Y0 + 0.5 * FY - 5} width={(Math.max(...snaren) - Math.min(...snaren)) * SX + 10} height="10" rx="5" class="vinger" />
				{/if}
			{/if}
		</svg>
	{:else}
		<span class="geen">geen greep bekend</span>
	{/if}
</button>

<style>
	.gitaar { display: inline-flex; flex-direction: column; align-items: center; background: none; border: 1px solid var(--lijn); border-radius: 10px; padding: 0.4rem 0.6rem 0.2rem; margin: 0.4rem 0.4rem 0.4rem 0; cursor: pointer; color: var(--inkt); transition: transform .1s; }
	.gitaar.speelt { transform: scale(0.97); border-color: var(--blauw); }
	.naam { font-weight: 700; font-size: 1.05rem; }
	svg { width: 112px; height: auto; }
	.klein svg { width: 84px; }
	.kam { fill: var(--inkt); }
	.fret { stroke: var(--lijn-sterk); stroke-width: 1; }
	.snaar { stroke: var(--zacht); stroke-width: 1; }
	.vinger { fill: var(--inkt); }
	.open { fill: none; stroke: var(--inkt); stroke-width: 1.3; }
	.mark { font-size: 11px; text-anchor: middle; fill: var(--zacht); font-family: var(--font); }
	.fretnr { font-size: 9px; text-anchor: end; fill: var(--zacht); font-family: var(--font); }
	.geen { font-size: .8rem; color: var(--zacht); padding: 1rem; }
</style>
