/* Eén speler voor fragmenten (30 s) in de hele app. Preview-links verlopen na 15 minuten, dus de link wordt
   vlak voor het afspelen opgehaald en nergens bewaard. */
class Speler {
	speelt = $state<number | null>(null);
	laden = $state<number | null>(null);
	fout = $state('');
	voortgang = $state(0);
	private el: HTMLAudioElement | null = null;

	private audio(): HTMLAudioElement {
		if (!this.el) {
			this.el = new Audio();
			this.el.onended = () => (this.speelt = null);
			this.el.onpause = () => (this.speelt = null);
			this.el.ontimeupdate = () => (this.voortgang = this.el!.duration ? this.el!.currentTime / this.el!.duration : 0);
		}
		return this.el;
	}

	async speel(id: number) {
		const a = this.audio();
		if (this.speelt === id) {
			a.pause();
			return;
		}
		this.fout = '';
		this.laden = id;
		try {
			const r = await fetch(`/api/deezer/track/${id}`);
			if (!r.ok) throw new Error('Fragment niet beschikbaar');
			const t = await r.json();
			if (!t.preview) throw new Error('Geen fragment voor dit nummer');
			a.src = t.preview;
			await a.play();
			this.speelt = id;
		} catch (e) {
			this.fout = e instanceof Error ? e.message : 'Afspelen mislukt';
		} finally {
			this.laden = null;
		}
	}

	stop() {
		this.el?.pause();
	}
}

export const speler = new Speler();
