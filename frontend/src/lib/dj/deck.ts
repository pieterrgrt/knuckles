/* Eén deck: een track die in de browser wordt gesynthetiseerd, met pitch, nudge, EQ, fader en crossfader.
   Planning met een vooruitkijkende timer (elke 25 ms plannen wat in de komende 120 ms valt), zodat tempo-
   wijzigingen meteen hoorbaar zijn en de timing toch sample-nauwkeurig blijft. */
import { audio, bas, basToon, bekken, clap, hihat, naar, openHihat, toon, uitgang } from '../audio';
import { stap, type Track } from './arrangement';

export class Deck {
	track: Track;
	pitch = 0; // procent
	speelt = false;
	private anker = { t: 0, tel: 0 }; // op tijdstip t (ctx-seconden) stond de plaat op tel `tel`
	private volgende = 0; // volgende zestiende om te plannen
	private timer: ReturnType<typeof setInterval> | null = null;
	readonly invoer: GainNode;
	readonly laag: BiquadFilterNode;
	readonly midden: BiquadFilterNode;
	readonly hoog: BiquadFilterNode;
	readonly fader: GainNode;
	readonly cross: GainNode;

	constructor(track: Track) {
		const c = audio();
		this.track = track;
		this.invoer = c.createGain();
		this.invoer.gain.value = 0.7;
		this.laag = c.createBiquadFilter();
		this.laag.type = 'lowshelf';
		this.laag.frequency.value = 220;
		this.midden = c.createBiquadFilter();
		this.midden.type = 'peaking';
		this.midden.frequency.value = 1000;
		this.midden.Q.value = 0.8;
		this.hoog = c.createBiquadFilter();
		this.hoog.type = 'highshelf';
		this.hoog.frequency.value = 3200;
		this.fader = c.createGain();
		this.cross = c.createGain();
		this.invoer.connect(this.laag).connect(this.midden).connect(this.hoog).connect(this.fader).connect(this.cross).connect(uitgang());
	}

	get tempo() {
		return this.track.bpm * (1 + this.pitch / 100);
	}

	/** Positie in tellen (vanaf de 1 van maat 1) op ctx-tijdstip t. */
	telOp(t = audio().currentTime): number {
		return this.anker.tel + ((t - this.anker.t) * this.tempo) / 60;
	}

	tijdVan(tel: number): number {
		return this.anker.t + ((tel - this.anker.tel) * 60) / this.tempo;
	}

	/** Start op tel `vanaf`, op tijdstip `t`. */
	start(vanaf = 0, t = audio().currentTime + 0.08) {
		this.stop();
		this.anker = { t, tel: vanaf };
		this.volgende = Math.ceil(vanaf * 4 - 1e-6);
		this.speelt = true;
		this.plan();
		this.timer = setInterval(() => this.plan(), 25);
	}

	stop() {
		if (this.timer) clearInterval(this.timer);
		this.timer = null;
		this.speelt = false;
	}

	zetPitch(p: number) {
		if (this.speelt) {
			const t = audio().currentTime;
			this.anker = { t, tel: this.telOp(t) };
		}
		this.pitch = p;
	}

	/** Duwtje: positief = de plaat schuift vooruit (loopt even voor). */
	duw(seconden: number) {
		this.anker = { ...this.anker, t: this.anker.t - seconden };
	}

	eq(band: 'laag' | 'midden' | 'hoog', dB: number) {
		this[band].gain.setTargetAtTime(dB, audio().currentTime, 0.02);
	}

	volume(v: number) {
		this.fader.gain.setTargetAtTime(v, audio().currentTime, 0.02);
	}

	crossfader(v: number) {
		this.cross.gain.setTargetAtTime(v, audio().currentTime, 0.02);
	}

	private plan() {
		const c = audio();
		const tot = c.currentTime + 0.12;
		while (this.tijdVan(this.volgende / 4) < tot) {
			const t = this.tijdVan(this.volgende / 4);
			if (t >= c.currentTime - 0.005) this.speel(this.volgende, t);
			this.volgende++;
		}
	}

	private speel(n: number, t: number) {
		const tel = 60 / this.tempo;
		naar(this.invoer, () => {
			for (const k of stap(this.track, n)) {
				if (k.soort === 'kick') bas(t, k.volume);
				else if (k.soort === 'hat') hihat(t, k.volume);
				else if (k.soort === 'open') openHihat(t, k.volume);
				else if (k.soort === 'clap') clap(t, k.volume);
				else if (k.soort === 'bekken') bekken(t, k.volume);
				else if (k.soort === 'bas') basToon(k.noot, t, k.duur * tel, 0.28);
				else if (k.soort === 'stab') for (const m of k.noten) toon(m, t, Math.max(0.12, k.duur * tel), 'orgel', 0.08);
			}
		});
	}

	vernietig() {
		this.stop();
		this.cross.disconnect();
	}
}

/** Constant-power crossfader: 0 = alleen A, 1 = alleen B. */
export function crossCurve(x: number): [number, number] {
	return [Math.cos((x * Math.PI) / 2), Math.sin((x * Math.PI) / 2)];
}
