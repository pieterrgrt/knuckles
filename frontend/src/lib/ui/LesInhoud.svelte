<script lang="ts">
	import { mount, unmount, onDestroy } from 'svelte';
	import { stilte } from '$lib/audio';
	import { render } from '$lib/markdown';
	import Gitaar from './Gitaar.svelte';
	import Klavier from './Klavier.svelte';
	import Notenbalk from './Notenbalk.svelte';
	import Ritme from './Ritme.svelte';
	import SpeelKnop from './SpeelKnop.svelte';
	import Vraag from './Vraag.svelte';
	import TrackBlok from './TrackBlok.svelte';
	import MijnMuziek from './MijnMuziek.svelte';

	let { bron }: { bron: string } = $props();
	let doos: HTMLElement;
	let gemount: Record<string, unknown>[] = [];

	const html = $derived(render(bron));

	function opruimen() {
		gemount.forEach((c) => unmount(c));
		gemount = [];
	}

	$effect(() => {
		void html;
		opruimen();
		for (const el of doos.querySelectorAll<HTMLElement>('.blok')) {
			let cfg: Record<string, unknown>;
			try {
				cfg = JSON.parse(el.dataset.cfg ?? '{}');
			} catch {
				el.textContent = '⚠ Dit blok bevat geen geldige JSON.';
				continue;
			}
			const props = cfg as never;
			const makers: Record<string, () => Record<string, unknown>> = {
				klavier: () => mount(Klavier, { target: el, props }),
				gitaar: () => mount(Gitaar, { target: el, props }),
				notenbalk: () => mount(Notenbalk, { target: el, props }),
				speel: () => mount(SpeelKnop, { target: el, props }),
				vraag: () => mount(Vraag, { target: el, props }),
				ritme: () => mount(Ritme, { target: el, props }),
				track: () => mount(TrackBlok, { target: el, props }),
				mijnmuziek: () => mount(MijnMuziek, { target: el, props })
			};
			const c = makers[el.dataset.soort ?? '']?.();
			if (c) gemount.push(c);
		}
		return opruimen;
	});
	onDestroy(stilte);
</script>

<div class="les" bind:this={doos}>{@html html}</div>
