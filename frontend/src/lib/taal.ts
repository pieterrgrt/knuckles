/* Taal: bewaarde nummers en woorden (in de gesynchroniseerde voortgang) en het exportformaat.
   Songteksten zelf worden hier nooit bewaard: alleen titel, artiest, taal en per woord het nummer waar het uit kwam. */
import { opslag, punten, vandaag } from './opslag.svelte';

export const TALEN: Record<string, string> = {
	it: 'Italiaans', fr: 'Frans', de: 'Duits', es: 'Spaans', pt: 'Portugees', en: 'Engels', nl: 'Nederlands'
};
export const LEERTALEN = ['it', 'fr', 'de', 'es', 'pt'];

export interface Gloss {
	woord: string;
	lemma: string;
	betekenis: string;
	uitleg: string;
}
export interface Nummer {
	id: number;
	titel: string;
	artiest: string;
	hoes: string;
	taal: string | null;
	zekerheid: number;
	eigenTaal?: boolean;
	laatst: string;
}
export interface Woord extends Gloss {
	taal: string | null;
	titel: string;
	artiest: string;
	trackId: number;
	datum: string;
	kalk?: string; // datum doorgestuurd
}

export function nummers(): Nummer[] {
	return Object.entries(opslag.items)
		.filter(([k, i]) => k.startsWith('nummer:') && i.v)
		.map(([, i]) => i.v as Nummer)
		.sort((a, b) => (a.laatst < b.laatst ? 1 : -1));
}

export function bewaarNummer(n: Omit<Nummer, 'laatst'>) {
	const oud = opslag.get<Nummer | null>(`nummer:${n.id}`, null);
	// een taal die je zelf koos, blijft staan
	const taal = oud?.eigenTaal ? oud.taal : n.taal;
	opslag.zet(`nummer:${n.id}`, { ...oud, ...n, taal, eigenTaal: oud?.eigenTaal ?? n.eigenTaal, laatst: vandaag() });
}

export const woordSleutel = (taal: string | null, lemma: string) => `woord:${taal ?? '?'}:${lemma.trim().toLowerCase()}`;

export function woorden(): Woord[] {
	return Object.entries(opslag.items)
		.filter(([k, i]) => k.startsWith('woord:') && i.v)
		.map(([, i]) => i.v as Woord)
		.sort((a, b) => (a.datum < b.datum ? 1 : -1));
}

export function isBewaard(taal: string | null, lemma: string) {
	return !!opslag.get(woordSleutel(taal, lemma), null);
}

export function bewaarWoord(w: Omit<Woord, 'datum'>) {
	const k = woordSleutel(w.taal, w.lemma || w.woord);
	if (!opslag.get(k, null)) punten(1);
	opslag.zet(k, { ...w, datum: vandaag() });
}

export function verwijderWoord(w: Woord) {
	opslag.zet(woordSleutel(w.taal, w.lemma || w.woord), null);
}

/** Exportformaat voor Wunderkammer (fase 6): één lijst kaarten, los van de bron. */
export function exporteer(ws: Woord[]) {
	return {
		formaat: 'knuckles-kaarten/1',
		gemaakt: new Date().toISOString(),
		kaarten: ws.map((w) => ({
			soort: 'woord',
			taal: w.taal,
			voorkant: w.lemma || w.woord,
			achterkant: w.betekenis,
			notitie: w.uitleg,
			vorm: w.woord !== w.lemma ? w.woord : undefined,
			bron: { soort: 'nummer', titel: w.titel, artiest: w.artiest, deezer: `https://www.deezer.com/track/${w.trackId}` },
			datum: w.datum
		}))
	};
}

export function zekerheidLabel(z: number) {
	return z >= 0.5 ? 'zeker' : z >= 0.2 ? 'waarschijnlijk' : 'onzeker';
}
