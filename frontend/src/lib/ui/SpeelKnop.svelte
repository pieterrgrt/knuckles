<script lang="ts">
	import { akkoorden, melodie, samenklank, stilte } from '$lib/audio';
	import { midi, mooi, parseAkkoord, stemAkkoord } from '$lib/theorie';

	interface Props { label?: string; noten?: string[]; akkoorden?: string[]; samen?: boolean; tempo?: number; omkeringen?: boolean }
	let { label = 'Speel', noten = [], akkoorden: ak = [], samen = false, tempo, omkeringen = false }: Props = $props();

	let speelt = $state(false);
	let huidig = $state(-1);
	let timers: ReturnType<typeof setTimeout>[] = [];

	function speel() {
		stilte();
		timers.forEach(clearTimeout);
		timers = [];
		let duur: number;
		if (ak.length) {
			// stemvoering: elk akkoord dicht bij het vorige
			const t = tempo ?? 80;
			duur = akkoorden(ak.map((a) => stemAkkoord(parseAkkoord(a))), t, 2);
			ak.forEach((_, i) => timers.push(setTimeout(() => (huidig = i), (i * 2 * 60000) / t + 60)));
		} else if (omkeringen) {
			const m = noten.map(midi);
			const lagen = [m, [m[1], m[2], m[0] + 12], [m[2], m[0] + 12, m[1] + 12]];
			duur = akkoorden(lagen, tempo ?? 50, 2);
		} else if (samen) {
			samenklank(noten.map(midi), 1.8);
			duur = 1.8;
		} else {
			duur = melodie(noten.map(midi), tempo ?? 90);
		}
		speelt = true;
		timers.push(setTimeout(() => { speelt = false; huidig = -1; }, duur * 1000));
	}
</script>

<div class="speel">
	<button class="knop" class:speelt onclick={speel}>
		<svg viewBox="0 0 24 24" aria-hidden="true"><path d={speelt ? 'M7 5h3v14H7zM14 5h3v14h-3z' : 'M8 5v14l11-7z'} /></svg>
		<span>{label}</span>
	</button>
	{#if ak.length}
		<div class="akk">
			{#each ak as a, i (i)}<span class:nu={huidig === i}>{mooi(a)}</span>{/each}
		</div>
	{/if}
</div>

<style>
	.speel { margin: 0.7rem 0; }
	.knop { display: inline-flex; align-items: center; gap: 0.55rem; background: var(--kaart); border: 1px solid var(--lijn); border-radius: 999px; padding: 0.45rem 1rem 0.45rem 0.55rem; color: var(--inkt); font: inherit; font-size: 0.95rem; cursor: pointer; text-align: left; }
	.knop svg { width: 26px; height: 26px; flex: none; fill: #fff; background: var(--rood); border-radius: 50%; padding: 5px; }
	.knop.speelt svg { background: var(--blauw); }
	.akk { display: flex; flex-wrap: wrap; gap: 0.35rem; margin-top: 0.45rem; }
	.akk span { border: 1px solid var(--lijn); border-radius: 6px; padding: 0.1rem 0.5rem; font-weight: 600; font-size: 0.9rem; transition: all .1s; }
	.akk span.nu { background: var(--inkt); color: var(--papier); border-color: var(--inkt); }
</style>
