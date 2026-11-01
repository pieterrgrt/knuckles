<script lang="ts">
	interface Props { vraag: string; opties: string[]; goed: number; uitleg?: string }
	let { vraag, opties, goed, uitleg = '' }: Props = $props();
	let gekozen = $state<number | null>(null);
</script>

<div class="vraag">
	<p class="v">{vraag}</p>
	<div class="opties">
		{#each opties as o, i (i)}
			<button
				class:goed={gekozen !== null && i === goed}
				class:fout={gekozen === i && i !== goed}
				disabled={gekozen !== null}
				onclick={() => (gekozen = i)}>{o}</button>
		{/each}
	</div>
	{#if gekozen !== null}
		<p class="uitleg">{gekozen === goed ? 'Goed.' : 'Niet helemaal.'} {uitleg}</p>
	{/if}
</div>

<style>
	.vraag { border-left: 3px solid var(--blauw); padding: 0.2rem 0 0.2rem 0.9rem; margin: 1.3rem 0; }
	.v { font-weight: 600; margin: 0 0 0.5rem; }
	.opties { display: flex; flex-direction: column; gap: 0.4rem; }
	button { text-align: left; font: inherit; padding: 0.55rem 0.8rem; border-radius: 8px; border: 1px solid var(--lijn); background: var(--kaart); color: var(--inkt); cursor: pointer; }
	button:disabled { cursor: default; opacity: 0.75; }
	button.goed { background: var(--goed); color: #fff; border-color: var(--goed); opacity: 1; }
	button.fout { background: var(--fout); color: #fff; border-color: var(--fout); opacity: 1; }
	.uitleg { margin: 0.6rem 0 0; color: var(--zacht); }
</style>
