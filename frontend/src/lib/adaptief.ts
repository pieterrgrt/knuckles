/* Adaptieve moeilijkheid: een niveau omhoog bij 10 van de laatste 12 goed, omlaag bij hooguit 3 van de laatste 8.
   Binnen een niveau komen items die je vaak mist vaker terug. */
export interface OefenStand {
	niveau: number;
	recent: boolean[]; // op dit niveau, nieuwste achteraan
	fout: Record<string, number>; // 0..1, voortschrijdend gemiddelde van fouten per item
	totaal: number;
	goed: number;
	laatst?: string;
	hoogste: number;
}

export const nieuweStand = (): OefenStand => ({ niveau: 0, recent: [], fout: {}, totaal: 0, goed: 0, hoogste: 0 });

export type Gevolg = 'omhoog' | 'omlaag' | null;

export function verwerk(s: OefenStand, item: string, juist: boolean, aantalNiveaus: number, datum: string): [OefenStand, Gevolg] {
	const n: OefenStand = { ...s, recent: [...s.recent, juist].slice(-20), fout: { ...s.fout }, laatst: datum };
	n.totaal++;
	if (juist) n.goed++;
	n.fout[item] = (s.fout[item] ?? 0.3) * 0.7 + (juist ? 0 : 0.3);
	const laatste = (k: number) => n.recent.slice(-k).filter(Boolean).length;
	if (n.recent.length >= 12 && laatste(12) >= 10 && n.niveau < aantalNiveaus - 1) {
		n.niveau++;
		n.recent = [];
		n.hoogste = Math.max(n.hoogste, n.niveau);
		return [n, 'omhoog'];
	}
	if (n.recent.length >= 8 && laatste(8) <= 3 && n.niveau > 0) {
		n.niveau--;
		n.recent = [];
		return [n, 'omlaag'];
	}
	return [n, null];
}

/** Kies een item, gewogen naar foutkans, niet drie keer hetzelfde achter elkaar. */
export function kies(items: string[], s: OefenStand, vorige: string[] = [], rnd = Math.random): string {
	const kandidaten = vorige.length >= 2 && vorige.at(-1) === vorige.at(-2) ? items.filter((i) => i !== vorige.at(-1)) : items;
	const lijst = kandidaten.length ? kandidaten : items;
	const gewichten = lijst.map((i) => 1 + 3 * (s.fout[i] ?? 0.3));
	let r = rnd() * gewichten.reduce((a, b) => a + b, 0);
	for (let i = 0; i < lijst.length; i++) {
		r -= gewichten[i];
		if (r <= 0) return lijst[i];
	}
	return lijst[lijst.length - 1];
}
