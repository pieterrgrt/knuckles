import { describe, expect, it } from 'vitest';
import {
	diatonischeAkkoorden, diatonisch, gitaarGreep, greepTonen, intervalTussen, midi, mooi, nootNaam, parseAkkoord,
	romeins, spelLadder, stemAkkoord, toonladder, AKKOORDSOORTEN
} from './theorie';

describe('noten', () => {
	it('midi en namen', () => {
		expect(midi('C4')).toBe(60);
		expect(midi('A4')).toBe(69);
		expect(midi('Bb3')).toBe(58);
		expect(midi('B#3')).toBe(60);
		expect(nootNaam(61)).toBe('C#4');
		expect(nootNaam(61, true)).toBe('Db4');
		expect(mooi('Bb4')).toBe('B♭4');
		expect(mooi('F#')).toBe('F♯');
		expect(diatonisch('D4') - diatonisch('C4')).toBe(1);
		expect(diatonisch('C5') - diatonisch('B4')).toBe(1);
	});
	it('intervallen', () => {
		expect(intervalTussen(60, 67)).toBe('P5');
		expect(intervalTussen(67, 60)).toBe('P5');
		expect(intervalTussen(60, 66)).toBe('TT');
	});
});

describe('toonladders', () => {
	it('spelling', () => {
		expect(spelLadder('F', 'majeur')).toEqual(['F', 'G', 'A', 'Bb', 'C', 'D', 'E']);
		expect(spelLadder('D', 'majeur')).toEqual(['D', 'E', 'F#', 'G', 'A', 'B', 'C#']);
		expect(spelLadder('A', 'harmonisch')).toEqual(['A', 'B', 'C', 'D', 'E', 'F', 'G#']);
		expect(spelLadder('Eb', 'mineur')).toEqual(['Eb', 'F', 'Gb', 'Ab', 'Bb', 'Cb', 'Db']);
		expect(spelLadder('D', 'dorisch')).toEqual(['D', 'E', 'F', 'G', 'A', 'B', 'C']);
	});
	it('midi-ladder', () => {
		expect(toonladder(60, 'majeur')).toEqual([60, 62, 64, 65, 67, 69, 71, 72]);
	});
});

describe('akkoorden', () => {
	it('parsen', () => {
		expect(parseAkkoord('F#m7')).toMatchObject({ pc: 6, soort: 'm7' });
		expect(parseAkkoord('Bbmaj7')).toMatchObject({ pc: 10, soort: 'maj7' });
		expect(parseAkkoord('C/E')).toMatchObject({ pc: 0, soort: 'maj', bas: 'E' });
		expect(() => parseAkkoord('Hm')).toThrow();
	});
	it('stemvoering bevat de juiste toonklassen', () => {
		const t = stemAkkoord('G7');
		expect(new Set(t.slice(1).map((n) => n % 12))).toEqual(new Set([7, 11, 2, 5]));
		expect(t[0] % 12).toBe(7);
		expect(stemAkkoord('C/E')[0] % 12).toBe(4);
	});
	it('diatonisch in C en a', () => {
		expect(diatonischeAkkoorden('C', 'majeur').map((a) => a.romeins)).toEqual(['I', 'ii', 'iii', 'IV', 'V', 'vi', 'vii°']);
		expect(diatonischeAkkoorden('A', 'mineur').map((a) => a.symbool)).toEqual(['Am', 'Bdim', 'C', 'Dm', 'Em', 'F', 'G']);
		expect(diatonischeAkkoorden('C', 'majeur', true).map((a) => a.symbool)[4]).toBe('G7');
		expect(romeins(10, 'maj', 9, true)).toBe('♭II');
		expect(romeins(7, 'maj', 9, true)).toBe('VII');
	});
});

describe('gitaar', () => {
	it('open en verschoven grepen klinken het juiste akkoord', () => {
		for (const sym of ['C', 'Am', 'G7', 'F#m', 'Bb', 'C#m7', 'Ebmaj7', 'Bm7b5', 'Gdim7', 'Faug', 'Ab7', 'E9']) {
			const g = gitaarGreep(sym);
			expect(g, sym).not.toBeNull();
			const ak = parseAkkoord(sym);
			const pcs = new Set(greepTonen(g!).map((n) => n % 12));
			const verwacht = new Set(AKKOORDSOORTEN[ak.soort].stappen.map((s) => (ak.pc + s) % 12));
			for (const pc of pcs) expect(verwacht.has(pc), `${sym} bevat vreemde toon ${pc}`).toBe(true);
			expect(pcs.has(ak.pc), `${sym} mist grondtoon`).toBe(true);
		}
	});
});

describe('metOctaven', () => {
	it('telt het octaaf op na B', async () => {
		const { metOctaven } = await import('./theorie');
		expect(metOctaven(['A', 'B', 'C#', 'D'])).toEqual(['A4', 'B4', 'C#5', 'D5']);
		expect(metOctaven(spelLadder('F', 'majeur'), 3)).toEqual(['F3', 'G3', 'A3', 'Bb3', 'C4', 'D4', 'E4']);
		expect(metOctaven(spelLadder('C', 'blues'))).toEqual(['C4', 'Eb4', 'F4', 'Gb4', 'G4', 'Bb4']);
		expect(metOctaven(['B', 'C#', 'D#'])).toEqual(['B4', 'C#5', 'D#5']);
	});
});

describe('camelot', () => {
	it('codes en namen', async () => {
		const { camelot, camelotToon, camelotBuren, camelotVan, toonNaam } = await import('./theorie');
		expect(camelot(0, false)).toBe('8B');
		expect(camelot(9, true)).toBe('8A');
		expect(camelot(7, false)).toBe('9B');
		expect(camelot(5, false)).toBe('7B');
		expect(camelot(4, true)).toBe('9A');
		expect(camelot(8, false)).toBe('4B');
		expect(camelotToon('8A')).toBe('Am');
		expect(camelotToon('3A')).toBe('Bbm');
		expect(camelotToon('12B')).toBe('E');
		expect(camelotVan('F#m')).toBe('11A');
		expect(camelotBuren('12A').sort()).toEqual(['11A', '12A', '12B', '1A'].sort());
		expect(camelotBuren('1B')).toContain('12B');
		expect(toonNaam('Bbm')).toBe('B♭-mineur');
		for (let pc = 0; pc < 12; pc++) for (const m of [true, false]) expect(camelotVan(camelotToon(camelot(pc, m)))).toBe(camelot(pc, m));
	});
});
