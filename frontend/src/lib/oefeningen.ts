/* Vraaggeneratoren voor de gehoortraining en het notenlezen. Elke vraag weet hoe ze klinkt en wat goed is. */
import { akkoorden, melodie, samenklank } from './audio';
import type { Niveau } from './inhoud.svelte';
import {
	AKKOORDSOORTEN, CAMELOT_CODES, CADENSEN, camelotBuren, camelotToon, toonNaam, INTERVALLEN, PROGRESSIES, TOONLADDERS, akkoordSymbool, akkoordTonen, diatonisch, midi,
	mooi, nootNaam, romeins, schud, stemAkkoord, toonladder, trappenNaarAkkoorden, willekeurig
} from './theorie';

export interface Optie {
	id: string;
	label: string;
}

export interface Vraag {
	item: string;
	opties: Optie[];
	speel?: () => number; // speelt de vraag af, geeft duur in s
	speelLos?: () => number; // alternatief (bv. akkoord gebroken)
	noot?: string; // voor notenlezen
	sleutel?: 'g' | 'f';
	uitleg: string;
	juist: (antwoord: string) => boolean;
	vraagTekst?: string; // vraag zonder geluid (bv. de Camelot-quiz)
	naAntwoord?: (antwoord: string) => void; // geluid na het antwoord
}

const rnd = (a: number, b: number) => a + Math.floor(Math.random() * (b - a + 1));
const SOORT_NAMEN: Record<string, string> = Object.fromEntries(Object.entries(AKKOORDSOORTEN).map(([k, v]) => [k, v.naam]));

export const OPTIE_LABEL: Record<string, Record<string, string>> = {
	intervallen: Object.fromEntries(Object.entries(INTERVALLEN).map(([k, v]) => [k, v.naam])),
	akkoorden: SOORT_NAMEN,
	cadensen: Object.fromEntries(Object.entries(CADENSEN).map(([k, v]) => [k, v.naam])),
	progressies: Object.fromEntries(Object.entries(PROGRESSIES).map(([k, v]) => [k, v.naam])),
	toonladders: Object.fromEntries(Object.entries(TOONLADDERS).map(([k, v]) => [k, v.naam]))
};

function opties(soort: string, items: string[]): Optie[] {
	return items.map((id) => ({ id, label: OPTIE_LABEL[soort]?.[id] ?? id }));
}

export function maakVraag(soort: string, niveau: Niveau, item: string): Vraag {
	const items = niveau.items ?? [];
	switch (soort) {
		case 'intervallen': {
			const h = INTERVALLEN[item].halve;
			const richting = niveau.richting === 'mix' ? willekeurig(['op', 'af']) : (niveau.richting ?? 'op');
			const laag = rnd(53, 67);
			const [a, b] = richting === 'af' ? [laag + h, laag] : [laag, laag + h];
			const speel = richting === 'samen' ? () => (samenklank([a, b], 1.8), 1.8) : () => melodie([a, b], 75);
			return {
				item, opties: opties(soort, items), speel,
				speelLos: richting === 'samen' ? () => melodie([a, b], 75) : undefined,
				uitleg: `${mooi(nootNaam(a))} ${richting === 'samen' ? '+' : '→'} ${mooi(nootNaam(b))}: ${INTERVALLEN[item].naam}, ${h} halve ${h === 1 ? 'toon' : 'tonen'}${richting === 'af' ? ' (dalend)' : ''}.`,
				juist: (x) => x === item
			};
		}
		case 'akkoorden': {
			const grond = rnd(52, 63);
			const omk = niveau.omkeringen ? rnd(0, AKKOORDSOORTEN[item].stappen.length - 1) : 0;
			const tonen = akkoordTonen(grond, item, omk);
			const mollen = [1, 3, 8, 10].includes(grond % 12);
			const naam = akkoordSymbool(nootNaam(grond, mollen, false), item);
			return {
				item, opties: opties(soort, items),
				speel: () => (samenklank([tonen[0] - 12, ...tonen], 1.8), 1.8),
				speelLos: () => melodie(tonen, 140),
				uitleg: `${naam}: ${SOORT_NAMEN[item]} (${tonen.map((t) => mooi(nootNaam(t, mollen, false))).join(' ')})${omk ? `, ${omk}e omkering` : ''}.`,
				juist: (x) => x === item
			};
		}
		case 'cadensen': {
			const mineur = !!niveau.mineur && Math.random() < 0.5;
			const tonica = rnd(0, 11);
			const reeks = willekeurig(CADENSEN[item][mineur ? 'mineur' : 'majeur']);
			const ak = trappenNaarAkkoorden(tonica, reeks);
			const tonen = ak.map((a) => stemAkkoord(a));
			const cijfers = ak.map((a) => romeins(a.pc, a.soort, tonica, mineur)).join(' – ');
			return {
				item, opties: opties(soort, items), speel: () => akkoorden(tonen, 84, 2),
				uitleg: `${CADENSEN[item].naam}. ${CADENSEN[item].uitleg} Je hoorde ${cijfers} in ${mooi(nootNaam(tonica, true, false))}-${mineur ? 'mineur' : 'majeur'}: ${ak.map((a) => akkoordSymbool(a.grond, a.soort)).join(' – ')}.`,
				juist: (x) => x === item
			};
		}
		case 'progressies': {
			const p = PROGRESSIES[item];
			const tonica = rnd(0, 11);
			const ak = trappenNaarAkkoorden(tonica, p.trappen);
			const tonen = ak.map((a) => stemAkkoord(a));
			return {
				item, opties: opties(soort, items), speel: () => akkoorden(tonen, 96, 2),
				uitleg: `${p.naam} in ${mooi(nootNaam(tonica, true, false))}${p.mineur ? '-mineur' : ''}: ${ak.map((a) => akkoordSymbool(a.grond, a.soort)).join(' – ')}.`,
				juist: (x) => x === item
			};
		}
		case 'toonladders': {
			const grond = rnd(55, 64);
			const ladder = toonladder(grond, item);
			return {
				item, opties: opties(soort, items), speel: () => melodie(ladder, 150),
				uitleg: `${mooi(nootNaam(grond, false, false))} ${TOONLADDERS[item].naam}: stappen ${TOONLADDERS[item].stappen.map((s, i, a) => (i ? s - a[i - 1] : null)).slice(1).concat(12 - TOONLADDERS[item].stappen.at(-1)!).map((s) => (s === 1 ? '½' : s === 2 ? '1' : '1½')).join(' ')}.`,
				juist: (x) => x === item
			};
		}
		case 'noten':
			return notenVraag(niveau);
		case 'dj-camelot':
			return camelotVraag(item);
	}
	throw new Error(`Onbekende oefening ${soort}`);
}

/** Notenlezen: kies een noot in het bereik van de sleutel. Antwoord = midi als tekst; octaaf telt niet mee. */
function notenVraag(n: Niveau): Vraag {
	const sleutel: 'g' | 'f' = n.sleutel === 'beide' ? willekeurig(['g', 'f'] as const) : (n.sleutel ?? 'g');
	const [van, tot] = n.sleutel === 'beide' ? (sleutel === 'g' ? ['A3', 'C6'] : ['C2', 'E4']) : [n.van ?? 'E4', n.tot ?? 'F5'];
	const d0 = diatonisch(van);
	const d1 = diatonisch(tot);
	const d = rnd(d0, d1);
	const letter = 'CDEFGAB'[d % 7];
	const octaaf = Math.floor(d / 7);
	// E♯, B♯, F♭ en C♭ bestaan, maar zijn voor het leren lezen eerder verwarrend dan nuttig
	const mogelijk = ['#', 'b'].filter((a) => !(a === '#' && 'EB'.includes(letter)) && !(a === 'b' && 'CF'.includes(letter)));
	const acc = n.voortekens && Math.random() < 0.4 ? willekeurig(mogelijk) : '';
	const noot = `${letter}${acc}${octaaf}`;
	const m = midi(noot);
	const andere = acc ? mooi(nootNaam(m, acc === '#')) : '';
	return {
		item: letter + acc, opties: [], noot, sleutel,
		speel: () => melodie([m], 60),
		uitleg: `Dit is ${mooi(noot)}${andere ? ` (dezelfde toets als ${andere})` : ''}.`,
		juist: (x) => Number(x) % 12 === m % 12
	};
}

/** Camelot: 'buur' (code → passende code), 'code' (toonsoort → code), 'past' (toonsoort → passende toonsoort). */
function camelotVraag(soort: string): Vraag {
	const code = willekeurig(CAMELOT_CODES);
	const buren = camelotBuren(code);
	const naam = (c: string) => toonNaam(camelotToon(c));
	const hoor = (a: string, b: string) => akkoorden([stemAkkoord(camelotToon(a)), stemAkkoord(camelotToon(b))], 60, 2);
	const anders = (n: number, verboden: string[]) => schud(CAMELOT_CODES.filter((c) => !verboden.includes(c))).slice(0, n);
	if (soort === 'code') {
		const opties = schud([code, ...anders(3, [code])]);
		return {
			item: soort, vraagTekst: `${naam(code)} = ?`,
			opties: opties.map((c) => ({ id: c, label: c })),
			uitleg: `${naam(code)} is ${code}: ${code.endsWith('A') ? 'A = mineur' : 'B = majeur'}, en nummer ${code.slice(0, -1)} is de plek op de kwintencirkel (C-majeur = 8B).`,
			juist: (x) => x === code,
			naAntwoord: () => hoor(code, code)
		};
	}
	const goed = willekeurig(buren.slice(1));
	const opties = schud([goed, ...anders(3, buren)]);
	const uitlegBuren = `Bij ${code} (${naam(code)}) passen ${buren.slice(1).map((c) => `${c} (${naam(c)})`).join(', ')}: één stap op het wiel, of de relatieve toonsoort.`;
	if (soort === 'buur') {
		return {
			item: soort, vraagTekst: `Wat mixt goed met ${code}?`,
			opties: opties.map((c) => ({ id: c, label: c })),
			uitleg: uitlegBuren,
			juist: (x) => buren.includes(x),
			naAntwoord: (x) => hoor(code, x)
		};
	}
	return {
		item: soort, vraagTekst: `Wat mixt goed met ${naam(code)}?`,
		opties: opties.map((c) => ({ id: c, label: naam(c) })),
		uitleg: uitlegBuren,
		juist: (x) => buren.includes(x),
		naAntwoord: (x) => hoor(code, x)
	};
}

/** Volgorde van items voor een korte reeks met alle opties door elkaar. */
export const gemengd = (items: string[]) => schud(items);
