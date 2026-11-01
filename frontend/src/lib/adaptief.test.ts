import { describe, expect, it } from 'vitest';
import { kies, nieuweStand, verwerk } from './adaptief';

describe('adaptief', () => {
	it('gaat omhoog na 10 van 12 goed en omlaag na veel fouten', () => {
		let s = nieuweStand();
		let g = null;
		for (let i = 0; i < 12; i++) [s, g] = verwerk(s, 'P5', i !== 3, 5, '2026-11-01');
		expect(g).toBe('omhoog');
		expect(s.niveau).toBe(1);
		for (let i = 0; i < 8; i++) [s, g] = verwerk(s, 'P5', i === 0, 5, '2026-11-01');
		expect(g).toBe('omlaag');
		expect(s.niveau).toBe(0);
	});
	it('blijft binnen de grenzen', () => {
		let s = nieuweStand();
		for (let i = 0; i < 50; i++) [s] = verwerk(s, 'x', true, 2, 'd');
		expect(s.niveau).toBe(1);
	});
	it('vaak gemiste items komen vaker', () => {
		const s = { ...nieuweStand(), fout: { a: 1, b: 0 } };
		let a = 0;
		for (let i = 0; i < 2000; i++) if (kies(['a', 'b'], s) === 'a') a++;
		expect(a).toBeGreaterThan(1300);
	});
	it('niet drie keer hetzelfde', () => {
		for (let i = 0; i < 100; i++) expect(kies(['a', 'b'], nieuweStand(), ['a', 'a'])).toBe('b');
	});
});
