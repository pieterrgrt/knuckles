<script lang="ts">
	import { audio, patroon, stilte } from '$lib/audio';
	import { onDestroy } from 'svelte';

	interface Props { label?: string; maat?: number; tempo?: number; sporen: Record<string, string>; herhaal?: number }
	let { label = '', maat = 4, tempo = 120, sporen, herhaal = 2 }: Props = $props();

	const lengte = $derived(Math.max(...Object.values(sporen).map((p) => p.length)));
	let pos = $state(-1);
	let raf = 0;

	function speel() {
		stilte();
		cancelAnimationFrame(raf);
		const start = audio().currentTime + 0.1;
		const duur = patroon(sporen, tempo, herhaal);
		const z = 60 / tempo / 4;
		const stap = () => {
			const t = audio().currentTime - start;
			if (t > duur) { pos = -1; return; }
			pos = t < 0 ? -1 : Math.floor(t / z) % lengte;
			raf = requestAnimationFrame(stap);
		};
		raf = requestAnimationFrame(stap);
	}
	onDestroy(() => cancelAnimationFrame(raf));
	const NAMEN: Record<string, string> = { bas: 'bassdrum', hihat: 'hihat', clap: 'clap', klik: 'klik' };
</script>

<div class="ritme">
	<button class="knop" onclick={speel}>
		<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z" /></svg>
		<span>{label || 'Speel'} <small>· {tempo} BPM</small></span>
	</button>
	<div class="raster" style="--n: {lengte}">
		{#each Object.entries(sporen) as [spoor, p] (spoor)}
			<span class="spoor">{NAMEN[spoor] ?? spoor}</span>
			<div class="rij">
				{#each Array.from({ length: lengte }) as _, i (i)}
					<i class:x={p[i] === 'x'} class:tel={i % 4 === 0} class:maat={i % (maat * 4) === 0} class:nu={pos === i}></i>
				{/each}
			</div>
		{/each}
	</div>
</div>

<style>
	.ritme { margin: 1rem 0; }
	.knop { display: inline-flex; align-items: center; gap: 0.55rem; background: var(--kaart); border: 1px solid var(--lijn); border-radius: 999px; padding: 0.45rem 1rem 0.45rem 0.55rem; color: var(--inkt); font: inherit; cursor: pointer; }
	.knop svg { width: 26px; height: 26px; fill: #fff; background: var(--rood); border-radius: 50%; padding: 5px; }
	small { color: var(--zacht); }
	.raster { display: grid; grid-template-columns: auto 1fr; gap: 0.3rem 0.5rem; align-items: center; margin-top: 0.6rem; overflow-x: auto; }
	.spoor { font-size: 0.75rem; color: var(--zacht); }
	.rij { display: grid; grid-template-columns: repeat(var(--n), minmax(5px, 1fr)); gap: 2px; }
	i { height: 16px; border-radius: 3px; background: var(--vlak); }
	i.tel { background: var(--vlak-sterk); }
	i.maat { box-shadow: inset 2px 0 0 var(--zacht); }
	i.x { background: var(--inkt); }
	i.nu { outline: 2px solid var(--rood); }
	i.x.nu { background: var(--rood); }
</style>
