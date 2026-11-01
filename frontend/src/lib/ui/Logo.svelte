<script lang="ts">
	let { maat = 40, draait = false }: { maat?: number; draait?: boolean } = $props();
</script>

<svg width={maat} height={maat} viewBox="0 0 100 100" class:draait aria-hidden="true">
	<circle cx="50" cy="50" r="48" fill="var(--vinyl)" />
	{#each [42, 37, 32, 27] as r (r)}<circle cx="50" cy="50" {r} fill="none" stroke="#3a3530" stroke-width="0.8" />{/each}
	<circle cx="50" cy="50" r="19" fill="var(--rood)" />
	<path d="M50.00,35.00 L53.25,44.37 L62.99,42.50 L56.50,50.00 L62.99,57.50 L53.25,55.63 L50.00,65.00 L46.75,55.63 L37.01,57.50 L43.50,50.00 L37.01,42.50 L46.75,44.37Z" fill="#fbf8f2" />
	<circle cx="50" cy="50" r="1.6" fill="var(--vinyl)" />
</svg>

<style>
	svg { flex: none; }
	.draait { animation: draai 1.8s linear infinite; }
	@keyframes draai { to { transform: rotate(360deg); } }
</style>
