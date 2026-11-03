import { describe, expect, it } from 'vitest';
import { banen, opties, schaal } from './stijlen';
import type { Stijl } from './inhoud.svelte';

const k = (id: string, van: number, tot: number): Stijl => ({ id, naam: id, soort: 'genre', van, tot, plaats: { naam: '', lat: 0, lon: 0 }, invloeden: [], context: '', kenmerken: { instrumenten: '', harmonie: '', ritme: '', klank: '' }, letop: [], herken: '', mensen: [], voorbeelden: [] });

describe('stijlen', () => {
	it('schaal', () => {
		expect(schaal(900, true)).toBe(0);
		expect(schaal(1600, true)).toBeCloseTo(0.2);
		expect(schaal(2026, true)).toBeCloseTo(1);
		expect(schaal(1963, false)).toBeCloseTo(0.5);
	});
	it('banen overlappen niet', () => {
		const b = banen([k('a', 1950, 1980), k('b', 1960, 1990), k('c', 1995, 2026)], false);
		expect(b.get('a')).not.toBe(b.get('b'));
		expect(b.get('c')).toBe(0);
	});
	it('opties met paren', () => {
		const niv = { naam: '', vraag: '', opties: ['haydn', 'mozart', 'house', 'techno', 'soul', 'funk'], paren: [['haydn', 'mozart'], ['house', 'techno']] };
		for (let i = 0; i < 20; i++) {
			const o = opties(niv, 'house');
			expect(o).toHaveLength(4);
			expect(o).toContain('house');
			expect(o).toContain('techno');
			expect(new Set(o).size).toBe(4);
		}
		expect(opties({ naam: '', vraag: '', opties: ['a', 'b', 'c'] }, 'a')).toHaveLength(3);
	});
});
