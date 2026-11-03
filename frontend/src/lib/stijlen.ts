/* Stijlen en de herkenningsquiz: pure functies voor tijdlijn, kaart en vraagopbouw. */
import type { QuizNiveau, Stijl } from './inhoud.svelte';
import { opslag, vandaag } from './opslag.svelte';

export const KLASSIEK = new Set(['periode', 'componist']);
export const isKlassiek = (s: Stijl) => KLASSIEK.has(s.soort);

/** Jaartal → 0..1. Klassiek: 900–1600 samengedrukt (een vijfde van de breedte), daarna lineair. */
export function schaal(jaar: number, klassiek: boolean): number {
	if (!klassiek) return (Math.min(2026, Math.max(1900, jaar)) - 1900) / 126;
	if (jaar <= 1600) return (Math.max(900, jaar) - 900) / 700 * 0.2;
	return 0.2 + ((Math.min(2026, jaar) - 1600) / 426) * 0.8;
}

/** Banen voor de tijdlijn: elke stijl op de eerste baan waar hij niet overlapt (met wat lucht). */
export function banen(knopen: Stijl[], klassiek: boolean, lucht = 0.012): Map<string, number> {
	const eind: number[] = [];
	const uit = new Map<string, number>();
	for (const k of [...knopen].sort((a, b) => a.van - b.van || b.tot - a.tot)) {
		const a = schaal(k.van, klassiek);
		const b = Math.max(schaal(k.tot, klassiek), a + 0.09); // minimaal breed genoeg voor de naam
		let i = eind.findIndex((e) => e + lucht <= a);
		if (i < 0) {
			i = eind.length;
			eind.push(0);
		}
		eind[i] = b;
		uit.set(k.id, i);
	}
	return uit;
}

/** Wie door deze stijl beïnvloed werd (de omgekeerde richting van `invloeden`). */
export function opvolgers(knopen: Stijl[], id: string): Stijl[] {
	return knopen.filter((k) => k.invloeden.includes(id));
}

/** Opties voor een vraag: het goede antwoord, bij een paar eerst de partner, aangevuld tot `n` uit het niveau. */
export function opties(niveau: QuizNiveau, goed: string, n = 4, rnd = Math.random): string[] {
	const partner = niveau.paren?.find((p) => p.includes(goed))?.find((x) => x !== goed);
	const rest = niveau.opties.filter((o) => o !== goed && o !== partner).sort(() => rnd() - 0.5);
	const gekozen = [goed, ...(partner ? [partner] : []), ...rest].slice(0, Math.min(n, niveau.opties.length));
	return gekozen.sort(() => rnd() - 0.5);
}

/** Bijhouden wat je bekeken en gequizd hebt (voor de kaartenexport). */
export interface StijlStand {
	gezien?: string;
	goed?: number;
	fout?: number;
}
export const stijlStand = (id: string) => opslag.get<StijlStand>(`stijl:${id}`, {});
export function markeerGezien(id: string) {
	const s = stijlStand(id);
	if (s.gezien !== vandaag()) opslag.zet(`stijl:${id}`, { ...s, gezien: vandaag() });
}
export function telQuiz(id: string, juist: boolean) {
	const s = stijlStand(id);
	opslag.zet(`stijl:${id}`, { ...s, goed: (s.goed ?? 0) + (juist ? 1 : 0), fout: (s.fout ?? 0) + (juist ? 0 : 1) });
}

export const SOORT_NAAM: Record<string, string> = { periode: 'periode', componist: 'componist', genre: 'genre', artiest: 'artiest' };
export const jaren = (s: Stijl) => (s.tot >= 2026 ? `${s.van}–nu` : `${s.van}–${s.tot}`);
