/* Setplanner: uit geanalyseerde nummers een volgorde die een energieboog volgt, met harmonisch passende
   overgangen (Camelot) en kleine tempostappen. Beam search over de hele set; elke overgang krijgt uitleg. */

export interface SetNummer {
	id: number;
	titel: string;
	artiest: string;
	camelot: string;
	tempo: number;
	energie: number;
}
export type Vorm = 'boog' | 'opbouw' | 'vlak';
export interface Overgang {
	kosten: number;
	toon: string;
	tempo: string;
}
export interface DjSet {
	nummers: SetNummer[];
	overgangen: Overgang[]; // overgangen[i] = van nummers[i] naar nummers[i+1]
	kosten: number;
}

const deel = (c: string) => ({ n: Number(c.slice(0, -1)), l: c.slice(-1) });

/** Harmonische afstand op het Camelot-wiel met uitleg. */
export function camelotStap(a: string, b: string): { kosten: number; uitleg: string } {
	const x = deel(a);
	const y = deel(b);
	const d = (((y.n - x.n) % 12) + 12) % 12;
	if (a === b) return { kosten: 0, uitleg: `${a} → ${b}: zelfde toonsoort` };
	if (x.l === y.l && (d === 1 || d === 11)) return { kosten: 1, uitleg: `${a} → ${b}: één stap op het wiel` };
	if (x.n === y.n) return { kosten: 1, uitleg: `${a} → ${b}: naar de relatieve ${y.l === 'B' ? 'majeur' : 'mineur'}` };
	if (x.l === y.l && d === 7) return { kosten: 2.5, uitleg: `${a} → ${b}: een halve toon omhoog (energieboost)` };
	if (x.l === y.l && (d === 2 || d === 10)) return { kosten: 2.5, uitleg: `${a} → ${b}: twee stappen, merkbaar maar bruikbaar` };
	if (x.l !== y.l && (d === 1 || d === 11)) return { kosten: 2, uitleg: `${a} → ${b}: diagonaal, wisselt van kleur` };
	return { kosten: 5, uitleg: `${a} → ${b}: botst; mix op de drums of via een break` };
}

/** Tempoverschil in procenten, waarbij dubbel/half tempo meetelt als dichtbij. */
export function tempoStap(a: number, b: number): { kosten: number; uitleg: string } {
	const opties = [1, 2, 0.5].map((f) => ({ f, d: (b * f - a) / a }));
	const beste = opties.reduce((p, q) => (Math.abs(q.d) < Math.abs(p.d) ? q : p));
	const pct = beste.d * 100;
	const r = (x: number) => Math.round(x);
	const uitleg =
		beste.f !== 1
			? `${r(a)} → ${r(b)} bpm: ${beste.f === 2 ? 'half' : 'dubbel'} tempo, mix op de helft van de tellen`
			: Math.abs(pct) < 0.8
				? `${r(a)} → ${r(b)} bpm: gelijk`
				: `${r(a)} → ${r(b)} bpm: ${pct > 0 ? '+' : ''}${pct.toFixed(1)} % met de pitch`;
	return { kosten: Math.abs(pct) / 3 + (beste.f !== 1 ? 1.5 : 0), uitleg };
}

/** Doelenergie (0..1) op positie i van n. */
export function doel(vorm: Vorm, i: number, n: number): number {
	const x = n <= 1 ? 0 : i / (n - 1);
	if (vorm === 'opbouw') return 0.1 + 0.85 * x;
	if (vorm === 'vlak') return 0.6;
	// boog: rustig begin, piek rond 70 %, kort afbouwen
	return x <= 0.7 ? 0.15 + (0.85 * x) / 0.7 : 1 - ((x - 0.7) / 0.3) * 0.45;
}

function percentielen(ns: SetNummer[]): Map<number, number> {
	const gesorteerd = [...ns].sort((a, b) => a.energie - b.energie);
	return new Map(gesorteerd.map((t, i) => [t.id, gesorteerd.length > 1 ? i / (gesorteerd.length - 1) : 0.5]));
}

export function overgang(a: SetNummer, b: SetNummer): Overgang {
	const c = camelotStap(a.camelot, b.camelot);
	const t = tempoStap(a.tempo, b.tempo);
	return { kosten: c.kosten + t.kosten, toon: c.uitleg, tempo: t.uitleg };
}

export function plan(pool: SetNummer[], opties: { lengte: number; vorm: Vorm; start?: number; breedte?: number }): DjSet {
	const n = Math.min(opties.lengte, pool.length);
	if (!n) return { nummers: [], overgangen: [], kosten: 0 };
	const p = percentielen(pool);
	const energieKosten = (t: SetNummer, i: number) => Math.abs((p.get(t.id) ?? 0.5) - doel(opties.vorm, i, n)) * 4;
	type Pad = { reeks: SetNummer[]; kosten: number; gebruikt: Set<number> };
	const begin = opties.start ? pool.filter((t) => t.id === opties.start) : pool;
	let paden: Pad[] = begin
		.map((t) => ({ reeks: [t], kosten: energieKosten(t, 0), gebruikt: new Set([t.id]) }))
		.sort((a, b) => a.kosten - b.kosten)
		.slice(0, opties.breedte ?? 10);
	for (let i = 1; i < n; i++) {
		const volgende: Pad[] = [];
		for (const pad of paden) {
			const laatste = pad.reeks.at(-1)!;
			const kandidaten = pool
				.filter((t) => !pad.gebruikt.has(t.id))
				.map((t) => ({ t, k: overgang(laatste, t).kosten + energieKosten(t, i) }))
				.sort((a, b) => a.k - b.k)
				.slice(0, 6);
			for (const { t, k } of kandidaten) {
				volgende.push({ reeks: [...pad.reeks, t], kosten: pad.kosten + k, gebruikt: new Set([...pad.gebruikt, t.id]) });
			}
		}
		// dezelfde eindtrack met dezelfde set: alleen de goedkoopste houden
		volgende.sort((a, b) => a.kosten - b.kosten);
		const gezien = new Set<string>();
		paden = volgende
			.filter((v) => {
				const s = v.reeks.at(-1)!.id + ':' + [...v.gebruikt].sort().join(',');
				if (gezien.has(s)) return false;
				gezien.add(s);
				return true;
			})
			.slice(0, opties.breedte ?? 10);
	}
	const best = paden[0];
	const overgangen = best.reeks.slice(1).map((t, i) => overgang(best.reeks[i], t));
	return { nummers: best.reeks, overgangen, kosten: Math.round(best.kosten * 10) / 10 };
}

// ---------- export ----------
export function alsTekst(s: DjSet): string {
	return s.nummers
		.map((t, i) => `${String(i + 1).padStart(2, '0')}. ${t.artiest} – ${t.titel}  [${t.camelot}, ${Math.round(t.tempo)} bpm, energie ${t.energie}]` +
			(s.overgangen[i] ? `\n      ↓ ${s.overgangen[i].toon}; ${s.overgangen[i].tempo}` : ''))
		.join('\n');
}

const csvVeld = (v: string | number) => (/[",\n;]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
export function alsCsv(s: DjSet): string {
	const kop = ['nr', 'artiest', 'titel', 'camelot', 'bpm', 'energie', 'deezer', 'overgang'];
	const rijen = s.nummers.map((t, i) => [i + 1, t.artiest, t.titel, t.camelot, Math.round(t.tempo), t.energie, `https://www.deezer.com/track/${t.id}`, s.overgangen[i] ? `${s.overgangen[i].toon}; ${s.overgangen[i].tempo}` : '']);
	return [kop, ...rijen].map((r) => r.map(csvVeld).join(',')).join('\n') + '\n';
}

export function alsM3u(s: DjSet): string {
	return '#EXTM3U\n' + s.nummers.map((t) => `#EXTINF:-1,${t.artiest} - ${t.titel}\nhttps://www.deezer.com/track/${t.id}`).join('\n') + '\n';
}
