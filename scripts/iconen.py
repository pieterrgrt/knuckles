"""Genereert de app-iconen in frontend/static/ uit één ontwerp.

    uv run --with resvg-py --with pillow python scripts/iconen.py

- apple-touch-icon.png  180×180, vol vlak, geen transparantie (iOS rondt zelf de hoeken af)
- icon-512-maskable.png / icon-192.png / icon-512.png  voor Android en de manifest
- icon.svg  favicon: alleen de plaat, transparant, zodat hij rond oogt in een tabblad
Ontwerp: Chicago-blauw vlak, zwarte plaat met groeven en glans, rood label met de zespuntige ster van de stadsvlag.
"""

from __future__ import annotations

import io
import math
import sys
from pathlib import Path

import resvg_py
from PIL import Image

UIT = Path(__file__).resolve().parents[1] / "frontend" / "static"
C = 512  # middelpunt in een vlak van 1024


def ster(cx: float, cy: float, buiten: float, binnen: float) -> str:
    punten = []
    for i in range(12):
        a = -math.pi / 2 + i * math.pi / 6
        r = buiten if i % 2 == 0 else binnen
        punten.append(f"{cx + r * math.cos(a):.2f},{cy + r * math.sin(a):.2f}")
    return "M" + " L".join(punten) + "Z"


def sector(r1: float, r2: float, a1: float, a2: float) -> str:
    """Ringsegment tussen straal r1 en r2, van hoek a1 tot a2 (graden, 0 = rechts, met de klok mee)."""
    def p(r, a):
        t = math.radians(a)
        return f"{C + r * math.cos(t):.1f},{C + r * math.sin(t):.1f}"

    groot = 1 if (a2 - a1) % 360 > 180 else 0
    return f"M{p(r2, a1)} A{r2},{r2} 0 {groot} 1 {p(r2, a2)} L{p(r1, a2)} A{r1},{r1} 0 {groot} 0 {p(r1, a1)}Z"


def plaat(r: float) -> str:
    """De plaat, geschaald op straal r (ontwerp op r = 372)."""
    s = r / 372
    groeven = "".join(
        f'<circle cx="{C}" cy="{C}" r="{g * s:.1f}" fill="none" stroke="#2e2a26" stroke-width="{2.2 * s:.2f}"/>'
        for g in (354, 338, 322, 306, 288, 270, 252, 234, 216)
    )
    glans = "".join(
        f'<path d="{sector(190 * s, 366 * s, a, a + 34)}" fill="url(#glans)"/>' for a in (-130, 50)
    )
    return f"""
  <circle cx="{C}" cy="{C + 14 * s}" r="{r}" fill="#0b1e2b" opacity=".35" filter="url(#schaduw)"/>
  <circle cx="{C}" cy="{C}" r="{r}" fill="url(#vinyl)"/>
  {groeven}
  {glans}
  <circle cx="{C}" cy="{C}" r="{190 * s:.1f}" fill="#141210"/>
  <circle cx="{C}" cy="{C}" r="{182 * s:.1f}" fill="url(#label)"/>
  <path d="{ster(C, C, 132 * s, 58 * s)}" fill="#fbf8f2"/>
  <circle cx="{C}" cy="{C}" r="{13 * s:.1f}" fill="#141210"/>"""


DEFS = """
  <defs>
    <linearGradient id="lucht" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#7cc4ea"/><stop offset="1" stop-color="#2f86bd"/>
    </linearGradient>
    <radialGradient id="vinyl" cx=".5" cy=".42" r=".6">
      <stop offset="0" stop-color="#2a2622"/><stop offset="1" stop-color="#121010"/>
    </radialGradient>
    <radialGradient id="label" cx=".42" cy=".36" r=".75">
      <stop offset="0" stop-color="#ea3d4a"/><stop offset="1" stop-color="#b8182a"/>
    </radialGradient>
    <radialGradient id="glans" cx=".5" cy=".5" r=".5">
      <stop offset="0" stop-color="#fff" stop-opacity=".16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
    </radialGradient>
    <filter id="schaduw" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="18"/></filter>
  </defs>"""


def app_icoon(r: float = 372) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">{DEFS}
  <rect width="1024" height="1024" fill="url(#lucht)"/>{plaat(r)}
</svg>"""


def favicon() -> str:
    # zonder schaduw en met iets minder groeven: leesbaar op 16–32 px
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="132 132 760 760">{DEFS}
  <circle cx="{C}" cy="{C}" r="372" fill="url(#vinyl)"/>
  <circle cx="{C}" cy="{C}" r="318" fill="none" stroke="#3a3530" stroke-width="10"/>
  <circle cx="{C}" cy="{C}" r="238" fill="url(#label)"/>
  <path d="{ster(C, C, 176, 76)}" fill="#fbf8f2"/>
</svg>"""


def png(svg: str, maat: int, pad: Path, alfa: bool = False) -> None:
    ruw = bytes(resvg_py.svg_to_bytes(svg_string=svg, width=maat, height=maat))
    beeld = Image.open(io.BytesIO(ruw))
    beeld = beeld.convert("RGBA" if alfa else "RGB")
    beeld.save(pad, optimize=True)


def main() -> None:
    vol = app_icoon()
    png(vol, 180, UIT / "apple-touch-icon.png")
    png(vol, 192, UIT / "icon-192.png")
    png(vol, 512, UIT / "icon-512.png")
    # maskable: de plaat valt binnen de veilige cirkel (straal 40 %), ook als Android er een cirkel van maakt
    png(app_icoon(372), 512, UIT / "icon-512-maskable.png")
    (UIT / "icon.svg").write_text(favicon())
    if "--voorbeeld" in sys.argv:
        png(vol, 1024, Path("/tmp/kn-icoon-1024.png"))


if __name__ == "__main__":
    main()
