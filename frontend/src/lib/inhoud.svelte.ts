/* Lesinhoud van /api/content, met een kopie in localStorage voor offline gebruik. */
export interface Les {
	slug: string;
	titel: string;
	samenvatting: string;
	minuten: number;
	oefening?: string;
	body: string;
}
export interface Niveau {
	naam: string;
	items?: string[];
	richting?: 'op' | 'mix' | 'samen';
	omkeringen?: boolean;
	mineur?: boolean;
	sleutel?: 'g' | 'f' | 'beide';
	van?: string;
	tot?: string;
	voortekens?: boolean;
	// DJ-oefeningen
	verschil?: number;
	tolerantie?: number;
	hint?: 'bekken' | 'akkoord' | 'geen';
	teller?: 'maten' | 'tellen' | 'geen';
}
export interface Leerpad {
	titel: string;
	hoofdstukken: { id: string; titel: string; lessen: string[] }[];
}
export interface Oefening {
	titel: string;
	uitleg: string;
	niveaus: Niveau[];
}
export interface Stijl {
	id: string;
	naam: string;
	soort: 'periode' | 'componist' | 'genre' | 'artiest';
	van: number;
	tot: number;
	plaats: { naam: string; lat: number; lon: number };
	invloeden: string[];
	context: string;
	kenmerken: { instrumenten: string; harmonie: string; ritme: string; klank: string };
	letop: string[];
	herken: string;
	mensen: string[];
	voorbeelden: { zoek: string; artiest: string; titel: string; deezer?: number; gevonden?: string }[];
}
export interface QuizNiveau {
	naam: string;
	vraag: string;
	opties: string[];
	paren?: string[][];
}
export interface Bundel {
	versie: string;
	leerpad: Leerpad;
	paden?: Record<string, Leerpad>;
	lessen: Record<string, Les>;
	oefeningen: Record<string, Oefening>;
	stijlen?: { knopen: Stijl[]; quiz: { niveaus: QuizNiveau[] } };
}

const LS = 'kn-inhoud';

class Inhoud {
	bundel = $state<Bundel | null>(null);

	laadUitCache() {
		try {
			const s = localStorage.getItem(LS);
			if (s) this.bundel = JSON.parse(s);
		} catch {
			/* kapotte cache: negeren */
		}
	}

	async ververs(): Promise<boolean> {
		try {
			const r = await fetch('/api/content');
			if (!r.ok) return false;
			const b = (await r.json()) as Bundel;
			this.bundel = b;
			localStorage.setItem(LS, JSON.stringify(b));
			return true;
		} catch {
			return false;
		}
	}

	pad(naam = 'theorie'): Leerpad | undefined {
		const b = this.bundel;
		return b?.paden?.[naam] ?? (naam === 'theorie' ? b?.leerpad : undefined);
	}

	lessenVan(naam = 'theorie'): Les[] {
		const b = this.bundel;
		const p = this.pad(naam);
		if (!b || !p) return [];
		return p.hoofdstukken.flatMap((h) => h.lessen.map((s) => b.lessen[s]).filter(Boolean));
	}

	get lessenOpVolgorde(): Les[] {
		return this.lessenVan('theorie');
	}

	/** In welk leerpad staat deze les? */
	padVan(slug: string): string {
		for (const [naam, p] of Object.entries(this.bundel?.paden ?? {})) {
			if (p.hoofdstukken.some((h) => h.lessen.includes(slug))) return naam;
		}
		return 'theorie';
	}
}

export const inhoud = new Inhoud();
