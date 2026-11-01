"""Haalbaarheid: wat geeft de publieke Deezer API zonder token terug?"""
import json, time, urllib.request, urllib.parse, sys

API = "https://api.deezer.com/"
def get(path):
    time.sleep(0.12)  # ruim onder 50 req / 5 s
    with urllib.request.urlopen(API + path, timeout=15) as r:
        return json.load(r)

QUERIES = [
 "Frankie Knuckles Your Love", "Larry Heard Can You Feel It", "Daft Punk Around the World",
 "Kraftwerk Trans Europa Express", "Robert Hood Minus", "Moderat Bad Kingdom",
 "Mina Se telefonando", "Lucio Battisti Emozioni", "Fabrizio De André Bocca di rosa",
 "Jacques Brel Ne me quitte pas", "Christine and the Queens Tilted", "Stromae Alors on danse",
 "Rosalía Malamente", "Bad Bunny Tití me preguntó", "Manu Chao Clandestino",
 "Caetano Veloso Sozinho", "Elis Regina Águas de Março", "Tim Bendzko Nur noch kurz",
 "AnnenMayKantereit Pocahontas", "Rammstein Du hast", "Miles Davis So What",
 "John Coltrane Giant Steps", "Aretha Franklin Respect", "James Brown Get Up",
 "Chic Le Freak", "Donna Summer I Feel Love", "Nas N.Y. State of Mind", "Kendrick Lamar HUMBLE",
 "Radiohead Weird Fishes", "Arctic Monkeys Do I Wanna Know", "Muddy Waters Mannish Boy",
 "Mozart Eine kleine Nachtmusik", "Bach Cello Suite No. 1 Prelude", "Beethoven Symphony 5",
 "Debussy Clair de lune", "Arvo Pärt Spiegel im Spiegel", "Haydn Surprise Symphony",
 "Hildegard von Bingen O virtus sapientiae", "Steve Reich Music for 18 Musicians",
 "Taylor Swift Anti-Hero",
]
out = []
for q in QUERIES:
    s = get("search?" + urllib.parse.urlencode({"q": q, "limit": 1}))
    if not s.get("data"):
        out.append({"q": q, "found": False}); continue
    t = get(f"track/{s['data'][0]['id']}")
    alb = get(f"album/{t['album']['id']}")
    out.append({
        "q": q, "found": True, "title": t["title"], "artist": t["artist"]["name"],
        "bpm": t.get("bpm"), "gain": t.get("gain"), "isrc": t.get("isrc"),
        "preview": bool(t.get("preview")), "release": t.get("release_date"),
        "genres": [g["name"] for g in alb.get("genres", {}).get("data", [])],
        "contributors": [c["name"] + ":" + c.get("role", "") for c in t.get("contributors", [])],
        "label": alb.get("label"),
    })
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
found = [o for o in out if o["found"]]
print(f"gevonden {len(found)}/{len(out)}")
print("bpm>0:", sum(1 for o in found if o["bpm"]), " preview:", sum(o["preview"] for o in found),
      " isrc:", sum(1 for o in found if o["isrc"]), " album-genre:", sum(1 for o in found if o["genres"]))
for o in found:
    print(f'{o["bpm"]:>6} | {",".join(o["genres"])[:28]:28} | {o["artist"][:22]:22} | {o["title"][:40]}')
