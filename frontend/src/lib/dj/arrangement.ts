/* Gesynthetiseerde clubtracks voor de DJ-oefeningen. Een track is een recept, geen opname: per zestiende
   bepaalt `stap()` wat er klinkt. Opbouw in frases van 8 maten, zoals echte house:
   frase 1 kick + hihat, frase 2 + bas, frase 3 + clap en akkoorden, frase 4 + open hihat. Op de 1 van elke
   frase een bekken, in de laatste maat van elke frase een clap-roffel. */
import { parseAkkoord, trappenNaarAkkoorden, stemAkkoord } from '../theorie';

export interface Track {
	naam: string;
	bpm: number;
	toon: string; // "Am", "C"
	stijl?: number; // 0–2: variaties in hihat en bas
	opbouw?: boolean; // laag voor laag (standaard), anders meteen alles
	hint?: 'frase' | 'bekken' | 'akkoord' | 'geen'; // hoe duidelijk de 1 is
}

export type Klank =
	| { soort: 'kick' | 'hat' | 'open' | 'clap' | 'bekken'; volume: number }
	| { soort: 'bas'; noot: number; duur: number }
	| { soort: 'stab'; noten: number[]; duur: number };

const MAJEUR: [number, string][] = [[0, 'maj'], [7, 'maj'], [9, 'min'], [5, 'maj']];
const MINEUR: [number, string][] = [[0, 'min'], [8, 'maj'], [3, 'maj'], [10, 'maj']];

export function akkoordenVan(track: Track) {
	const a = parseAkkoord(track.toon);
	return trappenNaarAkkoorden(a.pc, a.soort === 'min' ? MINEUR : MAJEUR);
}

/** Wat er klinkt op zestiende `stap` (vanaf 0 = de 1 van maat 1). Duur in tellen. */
export function stap(track: Track, n: number): Klank[] {
	const s = ((n % 16) + 16) % 16;
	const maat = Math.floor(n / 16);
	const frase = Math.floor(maat / 8);
	const inFrase = ((maat % 8) + 8) % 8;
	const hint = track.hint ?? 'frase';
	const laag = track.opbouw === false ? 3 : Math.min(frase, 3);
	const stijl = track.stijl ?? 0;
	const uit: Klank[] = [];

	const perAkkoord = hint === 'bekken' || hint === 'akkoord' ? 1 : 2;
	const ak = akkoordenVan(track);
	const akkoord = ak[Math.floor(maat / perAkkoord) % ak.length];
	const akkoordWissel = maat % perAkkoord === 0;

	// drums
	if (s % 4 === 0) uit.push({ soort: 'kick', volume: 0.95 });
	if (s % 4 === 2) uit.push({ soort: 'hat', volume: 0.22 });
	if (stijl === 1 && s % 2 === 1) uit.push({ soort: 'hat', volume: 0.07 });
	if (stijl === 2 && (s === 7 || s === 15)) uit.push({ soort: 'hat', volume: 0.12 });
	if ((laag >= 3 || hint === 'geen') && s % 4 === 2) uit.push({ soort: 'open', volume: 0.1 });
	const clapAan = laag >= 2 || hint === 'geen' || hint === 'akkoord';
	if (clapAan && (s === 4 || s === 12)) uit.push({ soort: 'clap', volume: 0.45 });
	// roffel in de laatste maat van een frase
	if (laag >= 1 && hint === 'frase' && inFrase === 7 && s >= 12) uit.push({ soort: 'clap', volume: 0.18 + (s - 12) * 0.06 });

	// bekken: op de 1 van een frase, of van elke maat
	if (s === 0 && ((hint === 'frase' && inFrase === 0) || hint === 'bekken')) uit.push({ soort: 'bekken', volume: 0.2 });

	// bas: offbeat, plus de 1 als het ritme alles moet dragen
	if (laag >= 1 || hint !== 'frase') {
		const basNoot = 36 + akkoord.pc; // C2–B2
		const offbeats = stijl === 2 ? [2, 6, 10, 13] : [2, 6, 10, 14];
		if (offbeats.includes(s)) uit.push({ soort: 'bas', noot: basNoot, duur: 0.4 });
		if (s === 0 && hint === 'geen') uit.push({ soort: 'bas', noot: basNoot, duur: 0.7 });
	}

	// akkoorden
	const tonen = stemAkkoord(akkoord, 64).slice(1);
	if (hint === 'akkoord' || hint === 'bekken') {
		if (s === 0 && akkoordWissel) uit.push({ soort: 'stab', noten: tonen, duur: 3.5 });
	} else if (laag >= 2 && hint === 'frase') {
		if (s === 3 || s === 6 || (stijl === 1 && s === 11)) uit.push({ soort: 'stab', noten: tonen, duur: 0.35 });
	}
	return uit;
}

export const TRACKS: Track[] = [
	{ naam: 'Lake Shore', bpm: 124, toon: 'Am', stijl: 0 },
	{ naam: 'Wabash', bpm: 122, toon: 'C', stijl: 1 },
	{ naam: 'Halsted', bpm: 126, toon: 'Em', stijl: 2 },
	{ naam: 'Pilsen', bpm: 120, toon: 'Dm', stijl: 1 },
	{ naam: 'Bronzeville', bpm: 125, toon: 'G', stijl: 0 },
	{ naam: 'Warehouse', bpm: 128, toon: 'Fm', stijl: 2 }
];
