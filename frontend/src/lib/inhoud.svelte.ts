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
}
export interface Oefening {
	titel: string;
	uitleg: string;
	niveaus: Niveau[];
}
export interface Bundel {
	versie: string;
	leerpad: { titel: string; hoofdstukken: { id: string; titel: string; lessen: string[] }[] };
	lessen: Record<string, Les>;
	oefeningen: Record<string, Oefening>;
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

	get lessenOpVolgorde(): Les[] {
		const b = this.bundel;
		if (!b) return [];
		return b.leerpad.hoofdstukken.flatMap((h) => h.lessen.map((s) => b.lessen[s]).filter(Boolean));
	}
}

export const inhoud = new Inhoud();
