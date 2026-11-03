/* Bibliotheek, ontdekken en analyse: types, API-hulp en pure functies (getest in muziek.test.ts). */
import { camelot as camelotVanPc } from '../theorie';

export interface Track {
	id: number;
	titel: string;
	artiest: string;
	artiest_id: number | null;
	album: string;
	hoes: string;
	duur: number;
	jaar: number | null;
	dz_bpm: number | null;
	gain: number | null;
	genres: string[];
	componist: string | null;
	werk: string | null;
	taal: string | null;
	taal_bron: string | null;
	taal_zeker: number | null;
	instrumentaal: boolean;
	verrijkt: number;
	a_status: string | null;
	toon: string | null;
	modus: 'majeur' | 'mineur' | null;
	toon_zeker: number | null;
	toon_alt: string | null;
	tempo: number | null;
	tempo_alt: number | null;
	tempo_zeker: number | null;
	akkoorden: [string, string | null, number][];
	progressie: string | null;
	progressie_zeker: number | null;
	energie: number | null;
	camelot: string | null;
	beurten?: number;
	lijsten?: number[];
	// ontdekken
	score?: number;
	uitleg?: string;
	via?: string[];
	// nummerpagina
	in_bibliotheek?: boolean;
	progressie_naam?: string | null;
	progressie_les?: string | null;
	oordeel?: string | null;
	analyse_kan?: boolean;
}

export async function api<T>(url: string, init?: RequestInit & { json?: unknown }): Promise<T> {
	const opts: RequestInit = { ...init };
	if (init?.json !== undefined) {
		opts.method = init.method ?? 'POST';
		opts.headers = { 'content-type': 'application/json' };
		opts.body = JSON.stringify(init.json);
	}
	const r = await fetch(url, opts);
	if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? `HTTP ${r.status}`);
	return r.json();
}

export const zeker = (z: number | null | undefined) => (z ?? 0) >= 0.7 ? 'zeker' : (z ?? 0) >= 0.5 ? 'waarschijnlijk' : 'onzeker';

const MOOI = (s: string) => s.replace(/#/g, '♯').replace(/(?<=[A-G])b/g, '♭');

/** "A-mineur", met ♯/♭. */
export function toonLabel(t: Pick<Track, 'toon' | 'modus'>): string {
	return t.toon && t.modus ? `${MOOI(t.toon)}-${t.modus}` : '–';
}

/** "~74 (of 148)" als de octaaf onzeker is. */
export function tempoLabel(t: Pick<Track, 'tempo' | 'tempo_alt' | 'tempo_zeker'>): string {
	if (!t.tempo) return '–';
	const hoofd = Math.round(t.tempo);
	if (!t.tempo_alt) return `${hoofd} bpm`;
	return `~${hoofd} (of ${Math.round(t.tempo_alt)}) bpm`;
}

const PC: Record<string, number> = { C: 0, 'C#': 1, Db: 1, D: 2, 'D#': 3, Eb: 3, E: 4, F: 5, 'F#': 6, Gb: 6, G: 7, 'G#': 8, Ab: 8, A: 9, 'A#': 10, Bb: 10, B: 11 };
const MAJ = [0, 2, 4, 5, 7, 9, 11];
const MIN = [0, 2, 3, 5, 7, 8, 10];
const ROM = ['i', 'ii', 'iii', 'iv', 'v', 'vi', 'vii'];
const KRUIS = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
const MOL = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B'];
// toonsoorten die met mollen geschreven worden
const MOLLEN = { majeur: new Set([1, 3, 5, 8, 10]), mineur: new Set([0, 2, 3, 5, 7, 10]) };

/** "i–VI–III–VII" in A-mineur → ["Am", "F", "C", "G"]. Hoofdletter = majeur, kleine letter = mineur. */
export function progressieAkkoorden(prog: string, toon: string, modus: 'majeur' | 'mineur'): string[] {
	const t = PC[toon];
	const namen = MOLLEN[modus].has(t) ? MOL : KRUIS;
	return prog.split(/[–-]/).map((r) => {
		const i = ROM.indexOf(r.toLowerCase());
		if (i < 0) return '?';
		const pc = (t + (modus === 'majeur' ? MAJ : MIN)[i]) % 12;
		return namen[pc] + (r === r.toLowerCase() ? 'm' : '');
	});
}

export function camelotVan(toon: string | null, modus: string | null): string | null {
	if (!toon || !modus || PC[toon] === undefined) return null;
	return camelotVanPc(PC[toon], modus === 'mineur');
}

export const duur = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
export const deezerLink = (id: number) => `https://www.deezer.com/track/${id}`;
