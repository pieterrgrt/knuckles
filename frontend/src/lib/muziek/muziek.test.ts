import { describe, expect, it } from 'vitest';
import { camelotVan, progressieAkkoorden, tempoLabel, toonLabel, zeker } from './muziek';

describe('muziek', () => {
	it('progressie naar akkoorden', () => {
		expect(progressieAkkoorden('i–VI–III–VII', 'A', 'mineur')).toEqual(['Am', 'F', 'C', 'G']);
		expect(progressieAkkoorden('I–V–vi–IV', 'Ab', 'majeur')).toEqual(['Ab', 'Eb', 'Fm', 'Db']);
		expect(progressieAkkoorden('vi–IV–I–V', 'D', 'majeur')).toEqual(['Bm', 'G', 'D', 'A']);
		expect(progressieAkkoorden('i–VII–VI–V', 'A', 'mineur')).toEqual(['Am', 'G', 'F', 'E']);
	});
	it('labels', () => {
		expect(toonLabel({ toon: 'F#', modus: 'mineur' })).toBe('F♯-mineur');
		expect(tempoLabel({ tempo: 74, tempo_alt: 148, tempo_zeker: 0.5 })).toBe('~74 (of 148) bpm');
		expect(tempoLabel({ tempo: 124.4, tempo_alt: null, tempo_zeker: 0.9 })).toBe('124 bpm');
		expect(zeker(0.9)).toBe('zeker');
		expect(zeker(0.3)).toBe('onzeker');
	});
	it('camelot', () => {
		expect(camelotVan('A', 'mineur')).toBe('8A');
		expect(camelotVan('Db', 'majeur')).toBe('3B');
	});
});
