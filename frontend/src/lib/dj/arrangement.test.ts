import { describe, expect, it } from 'vitest';
import { akkoordenVan, stap, TRACKS } from './arrangement';

const soorten = (t: Parameters<typeof stap>[0], n: number) => stap(t, n).map((k) => k.soort);

describe('arrangement', () => {
	const t = TRACKS[0];
	it('kick op elke tel, bekken op de 1 van elke frase', () => {
		for (let n = 0; n < 16 * 32; n++) expect(soorten(t, n).includes('kick')).toBe(n % 4 === 0);
		const bekkens = Array.from({ length: 16 * 40 }, (_, n) => n).filter((n) => soorten(t, n).includes('bekken'));
		expect(bekkens).toEqual([0, 128, 256, 384, 512]);
	});
	it('bouwt laag voor laag op', () => {
		const maat = (m: number) => Array.from({ length: 16 }, (_, s) => soorten(t, m * 16 + s)).flat();
		expect(maat(0)).not.toContain('bas');
		expect(maat(8)).toContain('bas');
		expect(maat(8)).not.toContain('stab');
		expect(maat(16)).toContain('stab');
	});
	it('akkoorden passen bij de toonsoort', () => {
		expect(akkoordenVan({ naam: 'x', bpm: 120, toon: 'Am' }).map((a) => a.grond)).toEqual(['A', 'F', 'C', 'G']);
	});
	it('hint "bekken": bekken op elke maat', () => {
		const h = { ...t, hint: 'bekken' as const };
		expect([0, 16, 32].every((n) => soorten(h, n).includes('bekken'))).toBe(true);
	});
});
