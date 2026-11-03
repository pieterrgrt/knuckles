import { describe, expect, it } from 'vitest';
import { alsCsv, alsM3u, camelotStap, doel, plan, tempoStap, type SetNummer } from './setplanner';

const t = (id: number, camelot: string, tempo: number, energie: number): SetNummer => ({ id, titel: `T${id}`, artiest: 'A, B', camelot, tempo, energie });

describe('setplanner', () => {
	it('camelot', () => {
		expect(camelotStap('8A', '8A').kosten).toBe(0);
		expect(camelotStap('8A', '9A').kosten).toBe(1);
		expect(camelotStap('12A', '1A').kosten).toBe(1);
		expect(camelotStap('8A', '8B').kosten).toBe(1);
		expect(camelotStap('8A', '3A').kosten).toBe(2.5); // +7 = halve toon
		expect(camelotStap('8A', '2B').kosten).toBe(5);
	});
	it('tempo met dubbel/half', () => {
		expect(tempoStap(124, 124).kosten).toBe(0);
		expect(tempoStap(124, 62).uitleg).toContain('half');
		expect(tempoStap(62, 124).uitleg).toContain('dubbel');
		expect(tempoStap(120, 126).kosten).toBeCloseTo(5 / 3);
	});
	it('doelcurve', () => {
		expect(doel('opbouw', 0, 10)).toBeLessThan(doel('opbouw', 9, 10));
		expect(doel('boog', 6, 10)).toBeGreaterThan(doel('boog', 9, 10));
	});
	it('plant een harmonische, oplopende set', () => {
		const pool = [t(1, '8A', 120, 3), t(2, '9A', 122, 5), t(3, '10A', 124, 7), t(4, '3B', 90, 6), t(5, '10A', 125, 9)];
		const s = plan(pool, { lengte: 4, vorm: 'opbouw' });
		expect(s.nummers.map((x) => x.id)).toEqual([1, 2, 3, 5]);
		expect(s.overgangen).toHaveLength(3);
		expect(new Set(s.nummers.map((x) => x.id)).size).toBe(4);
	});
	it('start op een gekozen nummer', () => {
		const pool = [t(1, '8A', 120, 3), t(2, '9A', 122, 5), t(3, '10A', 124, 7)];
		expect(plan(pool, { lengte: 3, vorm: 'boog', start: 3 }).nummers[0].id).toBe(3);
	});
	it('export', () => {
		const s = plan([t(1, '8A', 120, 3), t(2, '9A', 122, 5)], { lengte: 2, vorm: 'vlak' });
		expect(alsCsv(s).split('\n')[1]).toContain('"A, B"');
		expect(alsM3u(s)).toMatch(/^#EXTM3U\n#EXTINF:-1,A, B - T\d/);
	});
});
