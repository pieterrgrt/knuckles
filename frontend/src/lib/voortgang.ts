/* Afgeleide voortgang voor de schermen: volgende les, stand per oefening, oefening van de dag. */
import { inhoud, type Les } from './inhoud.svelte';
import { lesKlaar, opslag, vandaag } from './opslag.svelte';
import { nieuweStand, type OefenStand } from './adaptief';

/** DJ-oefeningen met een eigen scherm; de Camelot-quiz gebruikt het gewone oefenscherm. */
export const DJ_ROUTES: Record<string, string> = {
	'dj-tempo': '/dj/tempo',
	'dj-downbeat': '/dj/downbeat',
	'dj-frase': '/dj/frase',
	'dj-camelot': '/oefenen/dj-camelot'
};
export const DJ_OEFENINGEN = ['dj-tempo', 'dj-downbeat', 'dj-frase', 'dj-camelot'];

export const OEFENVOLGORDE = ['intervallen', 'akkoorden', 'noten', 'toonladders', 'progressies', 'cadensen'];

export const stand = (soort: string): OefenStand => opslag.get<OefenStand>(`oef:${soort}`, nieuweStand());

export function volgendeLes(): Les | undefined {
	const lessen = inhoud.lessenOpVolgorde;
	return lessen.find((l) => !lesKlaar(l.slug));
}

/** Oefening van de dag: hoort bij de laatst afgeronde les, anders de oefening die het langst niet gedaan is. */
export function oefeningVanDeDag(): string {
	const b = inhoud.bundel;
	const beschikbaar = OEFENVOLGORDE.filter((s) => b?.oefeningen[s]);
	const nooit = beschikbaar.filter((s) => !stand(s).laatst);
	const gedaan = beschikbaar
		.filter((s) => stand(s).laatst && stand(s).laatst !== vandaag())
		.sort((a, c) => (stand(a).laatst! < stand(c).laatst! ? -1 : 1));
	const laatsteLes = inhoud.lessenOpVolgorde.filter((l) => lesKlaar(l.slug) && l.oefening).at(-1);
	if (laatsteLes?.oefening && stand(laatsteLes.oefening).laatst !== vandaag()) return laatsteLes.oefening;
	return gedaan[0] ?? nooit[0] ?? beschikbaar[0] ?? 'intervallen';
}
