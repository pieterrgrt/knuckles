"""Pint Deezer-ID's vast voor de luistervoorbeelden in content/stijlen.json.

Per voorbeeld: zoeken op `zoek`, eerste treffer waarvan de artiest (of titel/album) `artiest` bevat en de titel
`titel` bevat. Alleen nog niet vastgepinde voorbeelden; met --alles opnieuw. Controleer de uitvoer met de hand:
klassiek zoeken op Deezer is zwak (docs/haalbaarheid.md)."""
import json
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

PAD = Path(__file__).resolve().parents[1] / "content" / "stijlen.json"


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKD", (s or "").lower()) if not unicodedata.combining(c))


def zoek(q):
    time.sleep(0.15)
    url = "https://api.deezer.com/search?" + urllib.parse.urlencode({"q": q, "limit": 25})
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Knuckles/0.3"}), timeout=20) as r:
        return json.load(r).get("data", [])


def main():
    alles = "--alles" in sys.argv
    data = json.loads(PAD.read_text())
    for n in data["knopen"]:
        for v in n["voorbeelden"]:
            if v.get("deezer") and not alles:
                continue
            kandidaten = zoek(v["zoek"])
            hit = None
            for t in kandidaten:
                waar = norm(" ".join([t["artist"]["name"], t["title"], t["album"]["title"]]))
                if norm(v["artiest"]) in waar and norm(v["titel"]) in norm(t["title"] + " " + t["album"]["title"]) \
                        and t.get("readable", True) and t.get("preview"):
                    hit = t
                    break
            if hit:
                v["deezer"] = hit["id"]
                v["gevonden"] = f'{hit["artist"]["name"]} – {hit["title"]}'
                print(f'{n["id"]:16} OK  {v["gevonden"][:70]}')
            else:
                print(f'{n["id"]:16} --  {v["zoek"]}  (eerste: {kandidaten[0]["artist"]["name"] + " – " + kandidaten[0]["title"] if kandidaten else "niets"})')
    PAD.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
