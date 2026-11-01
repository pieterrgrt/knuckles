/* Alle klank wordt in de browser gesynthetiseerd (Web Audio): geen opnames, werkt offline. */
import { freq } from './theorie';

let ctx: AudioContext | null = null;
let master: GainNode | null = null;
let ruis: AudioBuffer | null = null;
const actief = new Set<AudioScheduledSourceNode>();

export function audio(): AudioContext {
	if (!ctx) {
		// iOS: Web Audio volgt anders de stilknop; 'playback' laat het altijd klinken.
		const nav = navigator as Navigator & { audioSession?: { type: string } };
		if (nav.audioSession) nav.audioSession.type = 'playback';
		ctx = new AudioContext({ latencyHint: 'interactive' });
		const comp = ctx.createDynamicsCompressor();
		comp.threshold.value = -14;
		comp.ratio.value = 4;
		master = ctx.createGain();
		master.gain.value = 0.8;
		master.connect(comp).connect(ctx.destination);
	}
	if (ctx.state === 'suspended') void ctx.resume();
	return ctx;
}

// Waar nieuwe klanken heen gaan: normaal de master, binnen `naar()` een eigen kanaal (een DJ-deck).
let doel: AudioNode | null = null;

function uit(): AudioNode {
	audio();
	return doel ?? master!;
}

/** De masteruitgang, om eigen kanalen op aan te sluiten. */
export function uitgang(): AudioNode {
	audio();
	return master!;
}

/** Alles wat `fn` laat klinken, gaat naar `node` in plaats van naar de master. */
export function naar<T>(node: AudioNode, fn: () => T): T {
	const vorige = doel;
	doel = node;
	try {
		return fn();
	} finally {
		doel = vorige;
	}
}

function registreer(n: AudioScheduledSourceNode) {
	actief.add(n);
	n.onended = () => actief.delete(n);
}

/** Alles wat nog gepland staat stoppen (bij een nieuwe vraag of als je de pagina verlaat). */
export function stilte() {
	for (const n of actief) {
		try {
			n.stop();
		} catch {
			/* al gestopt */
		}
	}
	actief.clear();
}

export type Klank = 'piano' | 'gitaar' | 'orgel';

/** Eén toon. `t` is een tijdstip in ctx.currentTime-seconden. */
export function toon(midi: number, t: number, duur = 1.2, klank: Klank = 'piano', volume = 0.22) {
	const c = audio();
	const f = freq(midi);
	const env = c.createGain();
	const filter = c.createBiquadFilter();
	filter.type = 'lowpass';
	// hogere tonen iets zachter en helderder, zoals bij een echte piano
	const v = volume * Math.min(1.2, Math.max(0.55, 1.25 - (midi - 48) / 60));
	const partials: [number, number, OscillatorType][] =
		klank === 'orgel'
			? [[1, 1, 'sine'], [2, 0.5, 'sine'], [3, 0.25, 'sine'], [4, 0.15, 'sine']]
			: klank === 'gitaar'
				? [[1, 1, 'triangle'], [2, 0.45, 'sine'], [3, 0.2, 'sine'], [5, 0.06, 'sine']]
				: [[1, 1, 'sine'], [2, 0.42, 'sine'], [3, 0.18, 'triangle'], [4, 0.07, 'sine'], [6, 0.03, 'sine']];
	filter.frequency.setValueAtTime(Math.min(16000, f * (klank === 'gitaar' ? 6 : 9)), t);
	filter.frequency.exponentialRampToValueAtTime(Math.max(400, f * 2), t + duur);
	const aanslag = klank === 'orgel' ? 0.03 : 0.004;
	env.gain.setValueAtTime(0.0001, t);
	env.gain.exponentialRampToValueAtTime(v, t + aanslag);
	if (klank === 'orgel') {
		env.gain.setValueAtTime(v * 0.8, t + duur - 0.05);
	} else {
		env.gain.exponentialRampToValueAtTime(v * 0.35, t + (klank === 'gitaar' ? 0.25 : 0.4));
	}
	env.gain.exponentialRampToValueAtTime(0.0001, t + duur + (klank === 'orgel' ? 0.08 : 0.35));
	env.connect(filter).connect(uit());
	for (const [mul, amp, type] of partials) {
		const o = c.createOscillator();
		o.type = type;
		o.frequency.value = f * mul;
		// lichte ontstemming voor een warmere klank
		o.detune.value = (Math.random() - 0.5) * 4;
		const g = c.createGain();
		g.gain.value = amp / partials.length;
		o.connect(g).connect(env);
		o.start(t);
		o.stop(t + duur + 0.5);
		registreer(o);
	}
}

export function nu(vooruit = 0.06) {
	return audio().currentTime + vooruit;
}

/** Tonen na elkaar. Geeft de totale duur in seconden terug. */
export function melodie(noten: number[], tempo = 100, klank: Klank = 'piano'): number {
	const stap = 60 / tempo;
	const t0 = nu();
	noten.forEach((m, i) => toon(m, t0 + i * stap, stap * 1.6, klank));
	return noten.length * stap + 0.5;
}

/** Tonen tegelijk. */
export function samenklank(noten: number[], duur = 1.6, klank: Klank = 'piano', t0 = nu()) {
	noten.forEach((m) => toon(m, t0, duur, klank, 0.18));
}

/** Gitaar-aanslag: snaar voor snaar, een paar milliseconden na elkaar. */
export function strum(noten: number[], t0 = nu(), duur = 2) {
	noten.forEach((m, i) => toon(m, t0 + i * 0.022, duur, 'gitaar', 0.2));
}

/** Akkoorden na elkaar (elk akkoord is een lijst midi-tonen), één akkoord per `tellen` tellen. */
export function akkoorden(lijst: number[][], tempo = 80, tellen = 2, klank: Klank = 'piano'): number {
	const stap = (60 / tempo) * tellen;
	const t0 = nu();
	lijst.forEach((ak, i) => samenklank(ak, stap * 0.98, klank, t0 + i * stap));
	return lijst.length * stap + 0.4;
}

// ---------- drums (voor ritme en DJ-oefeningen) ----------
function ruisBuffer(c: AudioContext) {
	if (!ruis) {
		ruis = c.createBuffer(1, c.sampleRate, c.sampleRate);
		const d = ruis.getChannelData(0);
		for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
	}
	return ruis;
}

export function bas(t: number, volume = 0.9) {
	const c = audio();
	const o = c.createOscillator();
	const g = c.createGain();
	o.frequency.setValueAtTime(150, t);
	o.frequency.exponentialRampToValueAtTime(42, t + 0.12);
	g.gain.setValueAtTime(volume, t);
	g.gain.exponentialRampToValueAtTime(0.001, t + 0.4);
	o.connect(g).connect(uit());
	o.start(t);
	o.stop(t + 0.45);
	registreer(o);
}

function ruisKlap(t: number, hp: number, duur: number, volume: number, band = false) {
	const c = audio();
	const s = c.createBufferSource();
	s.buffer = ruisBuffer(c);
	const f = c.createBiquadFilter();
	f.type = band ? 'bandpass' : 'highpass';
	f.frequency.value = hp;
	if (band) f.Q.value = 1.2;
	const g = c.createGain();
	g.gain.setValueAtTime(volume, t);
	g.gain.exponentialRampToValueAtTime(0.001, t + duur);
	s.connect(f).connect(g).connect(uit());
	s.start(t, Math.random() * 0.5);
	s.stop(t + duur + 0.02);
	registreer(s);
}

export const hihat = (t: number, v = 0.25) => ruisKlap(t, 7500, 0.05, v);
export const openHihat = (t: number, v = 0.18) => ruisKlap(t, 6500, 0.22, v);
export const bekken = (t: number, v = 0.22) => ruisKlap(t, 4500, 1.6, v);

/** Synthbas: zaagtand door een laagdoorlaatfilter, kort en droog. */
export function basToon(m: number, t: number, duur = 0.2, volume = 0.3) {
	const c = audio();
	const o = c.createOscillator();
	o.type = 'sawtooth';
	o.frequency.value = freq(m);
	const f = c.createBiquadFilter();
	f.type = 'lowpass';
	f.frequency.setValueAtTime(900, t);
	f.frequency.exponentialRampToValueAtTime(180, t + duur);
	f.Q.value = 4;
	const g = c.createGain();
	g.gain.setValueAtTime(0.0001, t);
	g.gain.exponentialRampToValueAtTime(volume, t + 0.008);
	g.gain.exponentialRampToValueAtTime(0.0001, t + duur);
	o.connect(f).connect(g).connect(uit());
	o.start(t);
	o.stop(t + duur + 0.05);
	registreer(o);
}
export function clap(t: number, v = 0.5) {
	for (const d of [0, 0.011, 0.023]) ruisKlap(t + d, 1400, d === 0.023 ? 0.18 : 0.03, v, true);
}
export const klik = (t: number, zwaar: boolean) => toon(zwaar ? 96 : 89, t, 0.05, 'orgel', zwaar ? 0.25 : 0.15);

export const DRUMS: Record<string, (t: number) => void> = { bas: (t) => bas(t), hihat: (t) => hihat(t), clap: (t) => clap(t), klik: (t) => klik(t, false) };

/** Een patroon van zestienden ("x..x") per spoor afspelen. */
export function patroon(sporen: Record<string, string>, tempo: number, herhaal = 2): number {
	const zestiende = 60 / tempo / 4;
	const lengte = Math.max(...Object.values(sporen).map((p) => p.length));
	const t0 = nu(0.1);
	for (let h = 0; h < herhaal; h++) {
		for (const [spoor, p] of Object.entries(sporen)) {
			for (let i = 0; i < p.length; i++) {
				if (p[i] === 'x') DRUMS[spoor]?.(t0 + (h * lengte + i) * zestiende);
			}
		}
	}
	return herhaal * lengte * zestiende;
}
