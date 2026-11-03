<script lang="ts">
	import { page } from '$app/state';
	let { items }: { items: { href: string; label: string }[] } = $props();
	const actief = (href: string) => page.url.pathname === href || (!['/dj', '/muziek'].includes(href) && page.url.pathname.startsWith(href + '/'));
</script>

<nav class="sub">
	{#each items as i (i.href)}<a href={i.href} class:actief={actief(i.href)}>{i.label}</a>{/each}
</nav>

<style>
	.sub { display: flex; gap: 0.3rem; background: var(--vlak); padding: 0.25rem; border-radius: 12px; margin: 0 0 1.1rem; }
	a { flex: 1; text-align: center; font-size: 0.9rem; text-decoration: none; color: var(--zacht); padding: 0.45rem 0.3rem; border-radius: 9px; }
	a.actief { background: var(--kaart); color: var(--inkt); font-weight: 700; box-shadow: 0 1px 2px #0002; }
</style>
