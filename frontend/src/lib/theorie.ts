/* Muziektheorie als pure functies: noten, intervallen, toonladders, akkoorden, progressies, gitaargrepen.
   Noten schrijven we als "C4", "F#3", "Bb2" (octaafnummer zoals op de piano: middelste C = C4). */

export const LETTERS = ['C', 'D', 'E', 'F', 'G', 'A', 'B'] as const;
const LETTER_PC: Record<string, number> = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
const ACC: Record<string, number> = { '': 0, '#': 1, '##': 2, b: -1, bb: -2 };
const PC_KRUIS = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
const PC_MOL = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B'];

export interface Noot {
	letter: string;
	acc: number;
	octaaf: number;
	midi: number;
}

export function parseNoot(s: string): Noot {
	const m = /^([A-G])(##|#|bb|b)?(-?\d)$/.exec(s.trim());
	if (!m) throw new Error(`Onbekende noot: ${s}`);
	const letter = m[1];
	const acc = ACC[m[2] ?? ''];
	const octaaf = Number(m[3]);
	return { letter, acc, octaaf, midi: 12 * (octaaf + 1) + LETTER_PC[letter] + acc };
}

export const midi = (s: string) => parseNoot(s).midi;
export const freq = (m: number) => 440 * 2 ** ((m - 69) / 12);

/** Midi → nootnaam; standaard met kruisen, `mollen` voor mollen. */
export function nootNaam(m: number, mollen = false, metOctaaf = true): string {
	const pc = ((m % 12) + 12) % 12;
	const naam = (mollen ? PC_MOL : PC_KRUIS)[pc];
	return metOctaaf ? `${naam}${Math.floor(m / 12) - 1}` : naam;
}

/** Leesbaar: C#4 → C♯4, Bb → B♭. */
export function mooi(s: string): string {
	return s.replace(/##/g, '𝄪').replace(/#/g, '♯').replace(/(?<=[A-G])bb/g, '♭♭').replace(/(?<=[A-G])b/g, '♭');
}

/** Diatonische positie (voor de notenbalk): C4 = 28, D4 = 29 … */
export function diatonisch(s: string): number {
	const n = parseNoot(s);
	return n.octaaf * 7 + LETTERS.indexOf(n.letter as (typeof LETTERS)[number]);
}

// ---------- intervallen ----------
export const INTERVALLEN: Record<string, { halve: number; naam: string; kort: string }> = {
	P1: { halve: 0, naam: 'prime', kort: 'r1' },
	m2: { halve: 1, naam: 'kleine secunde', kort: 'k2' },
	M2: { halve: 2, naam: 'grote secunde', kort: 'g2' },
	m3: { halve: 3, naam: 'kleine terts', kort: 'k3' },
	M3: { halve: 4, naam: 'grote terts', kort: 'g3' },
	P4: { halve: 5, naam: 'reine kwart', kort: 'r4' },
	TT: { halve: 6, naam: 'tritonus', kort: 'tt' },
	P5: { halve: 7, naam: 'reine kwint', kort: 'r5' },
	m6: { halve: 8, naam: 'kleine sext', kort: 'k6' },
	M6: { halve: 9, naam: 'grote sext', kort: 'g6' },
	m7: { halve: 10, naam: 'kleine septiem', kort: 'k7' },
	M7: { halve: 11, naam: 'grote septiem', kort: 'g7' },
	P8: { halve: 12, naam: 'octaaf', kort: 'r8' }
};

export function intervalTussen(a: number, b: number): string | undefined {
	const d = Math.abs(b - a);
	return Object.keys(INTERVALLEN).find((k) => INTERVALLEN[k].halve === d);
}

// ---------- toonladders ----------
export const TOONLADDERS: Record<string, { naam: string; stappen: number[] }> = {
	majeur: { naam: 'majeur (ionisch)', stappen: [0, 2, 4, 5, 7, 9, 11] },
	mineur: { naam: 'natuurlijk mineur (eolisch)', stappen: [0, 2, 3, 5, 7, 8, 10] },
	harmonisch: { naam: 'harmonisch mineur', stappen: [0, 2, 3, 5, 7, 8, 11] },
	melodisch: { naam: 'melodisch mineur', stappen: [0, 2, 3, 5, 7, 9, 11] },
	dorisch: { naam: 'dorisch', stappen: [0, 2, 3, 5, 7, 9, 10] },
	frygisch: { naam: 'frygisch', stappen: [0, 1, 3, 5, 7, 8, 10] },
	lydisch: { naam: 'lydisch', stappen: [0, 2, 4, 6, 7, 9, 11] },
	mixolydisch: { naam: 'mixolydisch', stappen: [0, 2, 4, 5, 7, 9, 10] },
	locrisch: { naam: 'locrisch', stappen: [0, 1, 3, 5, 6, 8, 10] },
	'pentatonisch majeur': { naam: 'pentatonisch majeur', stappen: [0, 2, 4, 7, 9] },
	'pentatonisch mineur': { naam: 'pentatonisch mineur', stappen: [0, 3, 5, 7, 10] },
	blues: { naam: 'bluestoonladder', stappen: [0, 3, 5, 6, 7, 10] }
};

export function toonladder(grond: number, soort: string, octaaf = true): number[] {
	const st = TOONLADDERS[soort].stappen.map((s) => grond + s);
	return octaaf ? [...st, grond + 12] : st;
}

/** Spelling van een heptatonische ladder: elke letter één keer (zo krijgt F-majeur een B♭, geen A♯). */
export function spelLadder(grondNaam: string, soort: string): string[] {
	const g = /^([A-G])(#|b)?$/.exec(grondNaam);
	if (!g) throw new Error(grondNaam);
	const st = TOONLADDERS[soort].stappen;
	const start = LETTERS.indexOf(g[1] as (typeof LETTERS)[number]);
	const grondPc = (LETTER_PC[g[1]] + ACC[g[2] ?? '']) % 12;
	if (st.length !== 7) return st.map((s) => nootNaam(grondPc + s, true, false));
	return st.map((s, i) => {
		const letter = LETTERS[(start + i) % 7];
		let verschil = (((grondPc + s - LETTER_PC[letter]) % 12) + 12) % 12;
		if (verschil > 6) verschil -= 12;
		const teken = Object.keys(ACC).find((k) => ACC[k] === verschil) ?? '?';
		return letter + teken;
	});
}

// ---------- akkoorden ----------
export const AKKOORDSOORTEN: Record<string, { naam: string; symbool: string; stappen: number[] }> = {
	maj: { naam: 'majeur', symbool: '', stappen: [0, 4, 7] },
	min: { naam: 'mineur', symbool: 'm', stappen: [0, 3, 7] },
	dim: { naam: 'verminderd', symbool: 'dim', stappen: [0, 3, 6] },
	aug: { naam: 'overmatig', symbool: 'aug', stappen: [0, 4, 8] },
	sus2: { naam: 'sus2', symbool: 'sus2', stappen: [0, 2, 7] },
	sus4: { naam: 'sus4', symbool: 'sus4', stappen: [0, 5, 7] },
	'7': { naam: 'dominant septiem', symbool: '7', stappen: [0, 4, 7, 10] },
	maj7: { naam: 'groot septiem', symbool: 'maj7', stappen: [0, 4, 7, 11] },
	m7: { naam: 'mineur septiem', symbool: 'm7', stappen: [0, 3, 7, 10] },
	m7b5: { naam: 'half verminderd', symbool: 'm7♭5', stappen: [0, 3, 6, 10] },
	dim7: { naam: 'verminderd septiem', symbool: 'dim7', stappen: [0, 3, 6, 9] },
	'6': { naam: 'sext', symbool: '6', stappen: [0, 4, 7, 9] },
	m6: { naam: 'mineur sext', symbool: 'm6', stappen: [0, 3, 7, 9] },
	'9': { naam: 'dominant noon', symbool: '9', stappen: [0, 4, 7, 10, 14] },
	m9: { naam: 'mineur noon', symbool: 'm9', stappen: [0, 3, 7, 10, 14] }
};

const SYMBOOL_NAAR_SOORT: Record<string, string> = {
	'': 'maj', M: 'maj', m: 'min', min: 'min', dim: 'dim', '°': 'dim', aug: 'aug', '+': 'aug',
	sus2: 'sus2', sus4: 'sus4', sus: 'sus4', '7': '7', maj7: 'maj7', M7: 'maj7', 'Δ': 'maj7', m7: 'm7', min7: 'm7',
	m7b5: 'm7b5', 'ø': 'm7b5', dim7: 'dim7', '°7': 'dim7', '6': '6', m6: 'm6', '9': '9', m9: 'm9'
};

export interface Akkoord {
	grond: string; // nootnaam zonder octaaf, bv. "F#"
	pc: number;
	soort: string;
	bas?: string;
}

export function parseAkkoord(sym: string): Akkoord {
	const [hoofd, bas] = sym.trim().split('/');
	const m = /^([A-G])(#|b)?(.*)$/.exec(hoofd);
	if (!m) throw new Error(`Onbekend akkoord: ${sym}`);
	const soort = SYMBOOL_NAAR_SOORT[m[3]];
	if (!soort) throw new Error(`Onbekende akkoordsoort: ${sym}`);
	const grond = m[1] + (m[2] ?? '');
	return { grond, pc: (LETTER_PC[m[1]] + ACC[m[2] ?? ''] + 12) % 12, soort, bas };
}

export function akkoordSymbool(grond: string, soort: string): string {
	return mooi(grond) + AKKOORDSOORTEN[soort].symbool;
}

/** Klinkende tonen: bas (octaaf 2/3) + bovenstemmen dicht bij `rond` (midi), voor vloeiende stemvoering. */
export function stemAkkoord(a: Akkoord | string, rond = 62): number[] {
	const ak = typeof a === 'string' ? parseAkkoord(a) : a;
	const st = AKKOORDSOORTEN[ak.soort].stappen;
	const basPc = ak.bas ? parseAkkoord(ak.bas).pc : ak.pc;
	const bas = 36 + ((basPc - 36 + 120) % 12); // C2..B2
	const tonen = st.map((s) => {
		let n = ak.pc + s;
		while (n < rond - 6) n += 12;
		while (n > rond + 6) n -= 12;
		return n;
	});
	return [bas < 40 ? bas + 12 : bas, ...tonen.sort((x, y) => x - y)];
}

export function akkoordTonen(grondMidi: number, soort: string, omkering = 0): number[] {
	const t = AKKOORDSOORTEN[soort].stappen.map((s) => grondMidi + s);
	for (let i = 0; i < omkering; i++) t.push(t.shift()! + 12);
	return t;
}

// ---------- trappen en progressies ----------
type Trap = [number, string]; // [halve tonen boven tonica, akkoordsoort]

export const PROGRESSIES: Record<string, { naam: string; mineur?: boolean; trappen: Trap[] }> = {
	'I-V-vi-IV': { naam: 'I – V – vi – IV', trappen: [[0, 'maj'], [7, 'maj'], [9, 'min'], [5, 'maj']] },
	'I-IV-V-I': { naam: 'I – IV – V – I', trappen: [[0, 'maj'], [5, 'maj'], [7, 'maj'], [0, 'maj']] },
	'I-vi-IV-V': { naam: 'I – vi – IV – V', trappen: [[0, 'maj'], [9, 'min'], [5, 'maj'], [7, 'maj']] },
	'ii-V-I': { naam: 'ii – V – I', trappen: [[2, 'm7'], [7, '7'], [0, 'maj7'], [0, 'maj7']] },
	andalusisch: { naam: 'andalusische cadens (i – VII – VI – V)', mineur: true, trappen: [[0, 'min'], [10, 'maj'], [8, 'maj'], [7, 'maj']] },
	'i-VI-III-VII': { naam: 'i – VI – III – VII', mineur: true, trappen: [[0, 'min'], [8, 'maj'], [3, 'maj'], [10, 'maj']] }
};

export const CADENSEN: Record<string, { naam: string; uitleg: string; majeur: Trap[][]; mineur: Trap[][] }> = {
	authentiek: {
		naam: 'authentiek (V → I)',
		uitleg: 'Van de dominant naar de tonica: een punt aan het eind van de zin.',
		majeur: [[[0, 'maj'], [5, 'maj'], [7, '7'], [0, 'maj']], [[0, 'maj'], [2, 'min'], [7, '7'], [0, 'maj']]],
		mineur: [[[0, 'min'], [5, 'min'], [7, '7'], [0, 'min']]]
	},
	half: {
		naam: 'half (… → V)',
		uitleg: 'De frase stopt óp de dominant: een komma of vraagteken.',
		majeur: [[[0, 'maj'], [9, 'min'], [2, 'min'], [7, 'maj']], [[0, 'maj'], [5, 'maj'], [0, 'maj'], [7, 'maj']]],
		mineur: [[[0, 'min'], [5, 'min'], [0, 'min'], [7, 'maj']]]
	},
	plagaal: {
		naam: 'plagaal (IV → I)',
		uitleg: 'Van de subdominant naar de tonica: een zacht "amen".',
		majeur: [[[0, 'maj'], [9, 'min'], [5, 'maj'], [0, 'maj']], [[0, 'maj'], [7, 'maj'], [5, 'maj'], [0, 'maj']]],
		mineur: [[[0, 'min'], [8, 'maj'], [5, 'min'], [0, 'min']]]
	},
	bedrieglijk: {
		naam: 'bedrieglijk (V → vi)',
		uitleg: 'Je verwacht thuis te komen, maar landt op het mineurakkoord van trap 6.',
		majeur: [[[0, 'maj'], [5, 'maj'], [7, '7'], [9, 'min']], [[0, 'maj'], [2, 'min'], [7, '7'], [9, 'min']]],
		mineur: [[[0, 'min'], [5, 'min'], [7, '7'], [8, 'maj']]]
	}
};

export function trappenNaarAkkoorden(tonica: number, trappen: Trap[]): Akkoord[] {
	return trappen.map(([s, soort]) => {
		const pc = (tonica + s) % 12;
		return { grond: nootNaam(pc, true, false), pc, soort };
	});
}

const ROMEINS = ['I', '♭II', 'II', '♭III', 'III', 'IV', '♯IV', 'V', '♭VI', 'VI', '♭VII', 'VII'];
const ROMEINS_MINEUR: Record<number, string> = { 3: 'III', 8: 'VI', 10: 'VII' };

/** Romeins cijfer voor een akkoord in een toonsoort (tonica als pc). */
export function romeins(akkoordPc: number, soort: string, tonica: number, mineur = false): string {
	const s = (akkoordPc - tonica + 12) % 12;
	let r = (mineur && ROMEINS_MINEUR[s]) || ROMEINS[s];
	const klein = ['min', 'm7', 'dim', 'm7b5', 'dim7', 'm6', 'm9'].includes(soort);
	if (klein) r = r.toLowerCase();
	if (soort === 'dim' || soort === 'dim7') r += '°';
	if (soort === 'm7b5') r += 'ø';
	if (soort === 'aug') r += '+';
	if (['7', 'm7', 'maj7', 'dim7'].includes(soort)) r += soort === 'maj7' ? 'maj7' : '7';
	return r;
}

/** Diatonische drieklanken op elke trap van een majeur- of mineurtoonsoort. */
export function diatonischeAkkoorden(grondNaam: string, soort: 'majeur' | 'mineur', septiemen = false) {
	const namen = spelLadder(grondNaam, soort);
	const st = TOONLADDERS[soort].stappen;
	const grondPc = parseAkkoord(namen[0]).pc;
	return st.map((_, i) => {
		const terts = (st[(i + 2) % 7] - st[i] + 12) % 12;
		const kwint = (st[(i + 4) % 7] - st[i] + 12) % 12;
		const sept = (st[(i + 6) % 7] - st[i] + 12) % 12;
		let s = terts === 4 ? (kwint === 8 ? 'aug' : 'maj') : kwint === 6 ? 'dim' : 'min';
		if (septiemen) {
			s = s === 'maj' ? (sept === 11 ? 'maj7' : '7') : s === 'min' ? 'm7' : s === 'dim' ? (sept === 10 ? 'm7b5' : 'dim7') : s;
		}
		const pc = (grondPc + st[i]) % 12;
		return { naam: namen[i], soort: s, symbool: akkoordSymbool(namen[i], s), romeins: romeins(pc, s, grondPc, soort === 'mineur') };
	});
}

// ---------- kwintencirkel ----------
export const KWINTENCIRKEL = [
	{ majeur: 'C', mineur: 'Am', voortekens: 0 },
	{ majeur: 'G', mineur: 'Em', voortekens: 1 },
	{ majeur: 'D', mineur: 'Bm', voortekens: 2 },
	{ majeur: 'A', mineur: 'F#m', voortekens: 3 },
	{ majeur: 'E', mineur: 'C#m', voortekens: 4 },
	{ majeur: 'B', mineur: 'G#m', voortekens: 5 },
	{ majeur: 'F#', mineur: 'D#m', voortekens: 6 },
	{ majeur: 'Db', mineur: 'Bbm', voortekens: -5 },
	{ majeur: 'Ab', mineur: 'Fm', voortekens: -4 },
	{ majeur: 'Eb', mineur: 'Cm', voortekens: -3 },
	{ majeur: 'Bb', mineur: 'Gm', voortekens: -2 },
	{ majeur: 'F', mineur: 'Dm', voortekens: -1 }
];

// ---------- gitaar ----------
export const OPEN_SNAREN = [40, 45, 50, 55, 59, 64]; // E2 A2 D3 G3 B3 E4

/** Grepen van lage E naar hoge e; -1 = niet aanslaan. */
const OPEN_GREPEN: Record<string, number[]> = {
	C: [-1, 3, 2, 0, 1, 0], D: [-1, -1, 0, 2, 3, 2], E: [0, 2, 2, 1, 0, 0], F: [1, 3, 3, 2, 1, 1],
	G: [3, 2, 0, 0, 0, 3], A: [-1, 0, 2, 2, 2, 0], Am: [-1, 0, 2, 2, 1, 0], Dm: [-1, -1, 0, 2, 3, 1],
	Em: [0, 2, 2, 0, 0, 0], C7: [-1, 3, 2, 3, 1, 0], D7: [-1, -1, 0, 2, 1, 2], E7: [0, 2, 0, 1, 0, 0],
	G7: [3, 2, 0, 0, 0, 1], A7: [-1, 0, 2, 0, 2, 0], B7: [-1, 2, 1, 2, 0, 2], Am7: [-1, 0, 2, 0, 1, 0],
	Dm7: [-1, -1, 0, 2, 1, 1], Em7: [0, 2, 0, 0, 0, 0], Cmaj7: [-1, 3, 2, 0, 0, 0], Fmaj7: [-1, -1, 3, 2, 1, 0],
	Gmaj7: [3, 2, 0, 0, 0, 2], Amaj7: [-1, 0, 2, 1, 2, 0], Dmaj7: [-1, -1, 0, 2, 2, 2], Asus4: [-1, 0, 2, 2, 3, 0],
	Dsus4: [-1, -1, 0, 2, 3, 3], Asus2: [-1, 0, 2, 2, 0, 0], Dsus2: [-1, -1, 0, 2, 3, 0]
};

// Verschuifbare vormen, relatief tot de grondtoon op de lage E (E-vorm) of de A-snaar (A-vorm)
const E_VORM: Record<string, number[]> = {
	maj: [0, 2, 2, 1, 0, 0], min: [0, 2, 2, 0, 0, 0], '7': [0, 2, 0, 1, 0, 0], m7: [0, 2, 0, 0, 0, 0],
	maj7: [0, -1, 1, 1, 0, -1], sus4: [0, 2, 2, 2, 0, 0]
};
const A_VORM: Record<string, number[]> = {
	maj: [-1, 0, 2, 2, 2, 0], min: [-1, 0, 2, 2, 1, 0], '7': [-1, 0, 2, 0, 2, 0], m7: [-1, 0, 2, 0, 1, 0],
	maj7: [-1, 0, 2, 1, 2, 0], m7b5: [-1, 0, 1, 0, 1, -1], dim: [-1, 0, 1, 2, 1, -1], dim7: [-1, 0, 1, -1, 1, 2],
	aug: [-1, 0, 3, 2, 2, 1], sus2: [-1, 0, 2, 2, 0, 0], sus4: [-1, 0, 2, 2, 3, 0], '6': [-1, 0, 2, 2, 2, 2],
	m6: [-1, 0, 2, 2, 1, 2], '9': [-1, 0, 2, 4, 2, 3]
};

export interface Greep {
	frets: number[];
	barre?: number;
}

export function gitaarGreep(sym: string): Greep | null {
	const ak = parseAkkoord(sym);
	const sleutel = ak.grond + (AKKOORDSOORTEN[ak.soort].symbool.replace('♭', 'b'));
	const kort = sleutel.replace(/^([A-G][#b]?)maj$/, '$1');
	for (const naam of [kort, enharmonisch(kort)]) if (naam && OPEN_GREPEN[naam]) return { frets: OPEN_GREPEN[naam] };
	const opA = (ak.pc - 9 + 12) % 12;
	const opE = (ak.pc - 4 + 12) % 12;
	const kandidaten: [number[] | undefined, number][] = [
		[A_VORM[ak.soort], opA === 0 ? 12 : opA],
		[E_VORM[ak.soort], opE === 0 ? 12 : opE]
	];
	kandidaten.sort((x, y) => (x[0] ? x[1] : 99) - (y[0] ? y[1] : 99));
	const [vorm, r] = kandidaten[0];
	if (!vorm) return null;
	return { frets: vorm.map((f) => (f < 0 ? -1 : f + r)), barre: r };
}

function enharmonisch(sym: string): string | null {
	const m = /^([A-G])(#|b)(.*)$/.exec(sym);
	if (!m) return null;
	const pc = (LETTER_PC[m[1]] + ACC[m[2]] + 12) % 12;
	return (m[2] === '#' ? PC_MOL : PC_KRUIS)[pc] + m[3];
}

export function greepTonen(g: Greep): number[] {
	return g.frets.flatMap((f, i) => (f < 0 ? [] : [OPEN_SNAREN[i] + f]));
}

// ---------- hulpjes ----------
export function willekeurig<T>(lijst: readonly T[]): T {
	return lijst[Math.floor(Math.random() * lijst.length)];
}

export function schud<T>(lijst: T[]): T[] {
	const a = [...lijst];
	for (let i = a.length - 1; i > 0; i--) {
		const j = Math.floor(Math.random() * (i + 1));
		[a[i], a[j]] = [a[j], a[i]];
	}
	return a;
}

/** Gespelde namen zonder octaaf ("F", "Bb") oplopend vanaf octaaf `start`: elke noot klinkt hoger dan de vorige. */
export function metOctaven(namen: string[], start = 4): string[] {
	let vorige = -Infinity;
	return namen.map((n, i) => {
		let o = i === 0 ? start : start - 1;
		while (midi(`${n}${o}`) <= vorige) o++;
		vorige = midi(`${n}${o}`);
		return `${n}${o}`;
	});
}

// ---------- Camelot-wiel (DJ) ----------
/** Camelot-code van een toonsoort: nummer 1–12 (positie op de kwintencirkel, C-majeur = 8B) + A (mineur) of B (majeur). */
export function camelot(pc: number, mineur: boolean): string {
	const majeurPc = mineur ? (pc + 3) % 12 : pc;
	const positie = (majeurPc * 7) % 12; // C=0, G=1, D=2 …
	return `${((positie + 7) % 12) + 1}${mineur ? 'A' : 'B'}`;
}

/** Toonsoortnaam bij een Camelot-code, met de gebruikelijke spelling ("Am", "F#", "Bbm"). */
export function camelotToon(code: string): string {
	const m = /^(\d{1,2})([AB])$/.exec(code);
	if (!m) throw new Error(`Onbekende Camelot-code: ${code}`);
	const i = (Number(m[1]) - 8 + 12) % 12;
	return m[2] === 'A' ? KWINTENCIRKEL[i].mineur : KWINTENCIRKEL[i].majeur;
}

/** "Am" → "A-mineur", "Bb" → "B♭-majeur". */
export function toonNaam(sym: string): string {
	const a = parseAkkoord(sym);
	return `${mooi(a.grond)}-${a.soort === 'min' ? 'mineur' : 'majeur'}`;
}

export function camelotVan(sym: string): string {
	const a = parseAkkoord(sym);
	return camelot(a.pc, a.soort === 'min');
}

/** Harmonisch passend: dezelfde code, één stap op het wiel (zelfde letter), en de relatieve toonsoort. */
export function camelotBuren(code: string): string[] {
	const n = Number(code.slice(0, -1));
	const l = code.slice(-1);
	const stap = (d: number) => `${((n - 1 + d + 12) % 12) + 1}${l}`;
	return [code, stap(-1), stap(1), `${n}${l === 'A' ? 'B' : 'A'}`];
}

export const CAMELOT_CODES = Array.from({ length: 12 }, (_, i) => [`${i + 1}A`, `${i + 1}B`]).flat();
