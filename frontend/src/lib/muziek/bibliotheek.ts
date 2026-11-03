/* Bibliotheek één keer per sessie ophalen voor lesblokken en de setplanner. */
import { api, type Track } from './muziek';

let belofte: Promise<Track[]> | null = null;

export function bibliotheek(vers = false): Promise<Track[]> {
	if (!belofte || vers) {
		belofte = api<{ nummers: Track[] }>('/api/bibliotheek/tracks')
			.then((r) => r.nummers)
			.catch(() => {
				belofte = null;
				return [];
			});
	}
	return belofte;
}

export interface Zoek {
	progressie?: string[]; // rotaties tellen mee: "I–V–vi–IV" vindt ook "vi–IV–I–V"
	modus?: 'majeur' | 'mineur';
	tempoMin?: number;
	tempoMax?: number;
	zeker?: number;
}

function rotaties(p: string): string[] {
	const d = p.split(/[–-]/);
	return d.map((_, i) => [...d.slice(i), ...d.slice(0, i)].join('–'));
}

export function zoekIn(ts: Track[], z: Zoek): Track[] {
	const min = z.zeker ?? 0.5;
	const progs = new Set((z.progressie ?? []).flatMap(rotaties));
	return ts.filter((t) => {
		if (t.a_status !== 'klaar') return false;
		if (progs.size && !(t.progressie && progs.has(t.progressie) && (t.progressie_zeker ?? 0) >= min)) return false;
		if (z.modus && !(t.modus === z.modus && (t.toon_zeker ?? 0) >= min)) return false;
		if (z.tempoMin || z.tempoMax) {
			if (!t.tempo || (t.tempo_zeker ?? 0) < 0.45) return false;
			if (t.tempo < (z.tempoMin ?? 0) || t.tempo > (z.tempoMax ?? 999)) return false;
		}
		return true;
	});
}
