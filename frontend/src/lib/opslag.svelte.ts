/* Voortgang: eerst in localStorage (werkt offline), daarna samengevoegd met de server.
   Per sleutel {v, t}; bij verschil wint de nieuwste t. */
const LS = 'kn-voortgang';

type Item = { v: unknown; t: number };

class Opslag {
	items = $state<Record<string, Item>>({});
	sync = $state<'ok' | 'bezig' | 'offline' | 'uit'>('uit');
	private vuil = new Set<string>();
	private timer: ReturnType<typeof setTimeout> | null = null;

	laad() {
		try {
			this.items = JSON.parse(localStorage.getItem(LS) ?? '{}');
		} catch {
			this.items = {};
		}
		const vuil = localStorage.getItem(LS + '-vuil');
		if (vuil) for (const k of JSON.parse(vuil)) this.vuil.add(k);
	}

	get<T>(sleutel: string, standaard: T): T {
		return (this.items[sleutel]?.v as T) ?? standaard;
	}

	zet(sleutel: string, v: unknown) {
		this.items[sleutel] = { v: $state.snapshot(v), t: Date.now() };
		this.vuil.add(sleutel);
		this.bewaar();
		this.planSync();
	}

	private bewaar() {
		localStorage.setItem(LS, JSON.stringify(this.items));
		localStorage.setItem(LS + '-vuil', JSON.stringify([...this.vuil]));
	}

	planSync(ms = 1500) {
		if (this.timer) clearTimeout(this.timer);
		this.timer = setTimeout(() => void this.synchroniseer(), ms);
	}

	async synchroniseer() {
		if (this.sync === 'uit') return;
		this.sync = 'bezig';
		const verstuur: Record<string, Item> = {};
		for (const k of this.vuil) if (this.items[k]) verstuur[k] = this.items[k];
		try {
			const r = await fetch('/api/sync', {
				method: 'POST',
				headers: { 'content-type': 'application/json' },
				body: JSON.stringify({ items: verstuur })
			});
			if (!r.ok) throw new Error(String(r.status));
			const { items } = (await r.json()) as { items: Record<string, Item> };
			for (const [k, item] of Object.entries(items)) {
				if (!this.items[k] || item.t > this.items[k].t) this.items[k] = item;
			}
			for (const k of Object.keys(verstuur)) this.vuil.delete(k);
			this.bewaar();
			this.sync = 'ok';
		} catch {
			this.sync = 'offline';
		}
	}

	start() {
		this.sync = 'ok';
		void this.synchroniseer();
		addEventListener('online', () => void this.synchroniseer());
		document.addEventListener('visibilitychange', () => {
			if (document.visibilityState === 'visible') void this.synchroniseer();
		});
	}
}

export const opslag = new Opslag();

// ---------- dagelijks oefenen ----------
export const DAGDOEL = 30; // punten per dag: 1 per goed antwoord, 10 per afgeronde les

export function vandaag(d = new Date()): string {
	const z = new Date(d.getTime() - d.getTimezoneOffset() * 60000);
	return z.toISOString().slice(0, 10);
}

export interface Dag {
	punten: number;
	antwoorden: number;
	goed: number;
	lessen: string[];
}

export function dag(datum = vandaag()): Dag {
	return opslag.get<Dag>(`dag:${datum}`, { punten: 0, antwoorden: 0, goed: 0, lessen: [] });
}

export function telAntwoord(goed: boolean) {
	const d = { ...dag() };
	d.antwoorden++;
	if (goed) {
		d.goed++;
		d.punten++;
	}
	opslag.zet(`dag:${vandaag()}`, d);
}

/** Losse punten (bv. een DJ-oefening of een bewaard woord). */
export function punten(n: number) {
	const d = { ...dag() };
	d.punten += n;
	opslag.zet(`dag:${vandaag()}`, d);
}

export function lesAf(slug: string) {
	const d = { ...dag(), lessen: [...dag().lessen] };
	if (!d.lessen.includes(slug)) {
		d.lessen.push(slug);
		d.punten += 10;
	}
	opslag.zet(`dag:${vandaag()}`, d);
	opslag.zet(`les:${slug}`, { klaar: true, datum: vandaag() });
}

export const lesKlaar = (slug: string) => opslag.get<{ klaar?: boolean }>(`les:${slug}`, {}).klaar === true;

/** Een dag telt mee voor de reeks vanaf 10 punten. Vandaag nog niet gehaald breekt de reeks niet. */
export function reeks(): number {
	let n = 0;
	const d = new Date();
	if (dag(vandaag(d)).punten < 10) d.setDate(d.getDate() - 1);
	while (dag(vandaag(d)).punten >= 10) {
		n++;
		d.setDate(d.getDate() - 1);
	}
	return n;
}

export function laatsteDagen(n = 14): { datum: string; punten: number }[] {
	const uit = [];
	const d = new Date();
	for (let i = 0; i < n; i++) {
		uit.unshift({ datum: vandaag(d), punten: dag(vandaag(d)).punten });
		d.setDate(d.getDate() - 1);
	}
	return uit;
}
