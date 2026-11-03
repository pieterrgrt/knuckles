/* Markdown → HTML. Codeblokken met een bekende taal worden een plaatshouder voor een interactief onderdeel. */
import { Marked } from 'marked';

export const BLOKKEN = ['klavier', 'gitaar', 'notenbalk', 'speel', 'vraag', 'ritme', 'track', 'mijnmuziek'] as const;

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');

const md = new Marked({
	gfm: true,
	renderer: {
		code({ text, lang }) {
			if (lang && (BLOKKEN as readonly string[]).includes(lang)) {
				return `<div class="blok" data-soort="${lang}" data-cfg="${esc(text)}"></div>`;
			}
			return `<pre><code>${esc(text)}</code></pre>`;
		},
		table(token) {
			// tabellen horizontaal scrollbaar op een smal scherm
			const kop = token.header.map((c) => `<th>${this.parser.parseInline(c.tokens)}</th>`).join('');
			const rijen = token.rows.map((r) => `<tr>${r.map((c) => `<td>${this.parser.parseInline(c.tokens)}</td>`).join('')}</tr>`).join('');
			return `<div class="tabel"><table><thead><tr>${kop}</tr></thead><tbody>${rijen}</tbody></table></div>`;
		}
	}
});

export function render(bron: string): string {
	return md.parse(bron, { async: false }) as string;
}
