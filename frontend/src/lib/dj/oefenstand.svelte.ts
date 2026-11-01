/* Gedeelde stand voor de DJ-oefeningen met decks: niveau, verwerking en punten, zoals de gehoortraining. */
import { nieuweStand, verwerk, type Gevolg, type OefenStand } from '../adaptief';
import { inhoud } from '../inhoud.svelte';
import { opslag, telAntwoord, vandaag } from '../opslag.svelte';
import { stand } from '../voortgang';

export class DjOefening {
	soort: string;
	st = $state<OefenStand>(nieuweStand());
	melding = $state<Gevolg>(null);
	sessie = $state({ goed: 0, totaal: 0 });

	constructor(soort: string) {
		this.soort = soort;
		this.st = stand(soort);
	}

	get oef() {
		return inhoud.bundel?.oefeningen[this.soort];
	}

	get niveau() {
		const n = this.oef?.niveaus ?? [];
		return n[Math.min(this.st.niveau, n.length - 1)];
	}

	resultaat(goed: boolean) {
		const [n, gevolg] = verwerk(this.st, 'x', goed, this.oef?.niveaus.length ?? 1, vandaag());
		this.st = n;
		this.melding = gevolg;
		opslag.zet(`oef:${this.soort}`, n);
		telAntwoord(goed);
		this.sessie = { goed: this.sessie.goed + (goed ? 1 : 0), totaal: this.sessie.totaal + 1 };
	}

	kiesNiveau(i: number) {
		this.st = { ...this.st, niveau: i, recent: [] };
		opslag.zet(`oef:${this.soort}`, this.st);
	}
}

export const rnd = (a: number, b: number) => a + Math.floor(Math.random() * (b - a + 1));

/** Hoe lang geleden de klank die je nu hoort werd gepland (uitvoerlatentie), in seconden. */
export function latentie(c: AudioContext): number {
	return (c as AudioContext & { outputLatency?: number }).outputLatency ?? c.baseLatency ?? 0;
}
