---
titel: De notenbalk lezen
samenvatting: Vijf lijnen, twee sleutels, en de truc om snel te lezen.
minuten: 7
oefening: noten
---
Notatie is een grafiek: van links naar rechts loopt de tijd, van onder naar boven de toonhoogte. De **notenbalk** heeft vijf lijnen. Een noot staat óp een lijn of in een tussenruimte. Elke stap omhoog (lijn → ruimte → lijn) is één witte toets hoger.

## De sleutel bepaalt de namen

Aan het begin van de balk staat een **sleutel**. Die zegt welke lijn welke noot is.

De **G-sleutel** (of vioolsleutel) krult om de tweede lijn van onderen: daar staat de G4. Voor rechterhand piano, zang, gitaar en de meeste melodie-instrumenten.

```notenbalk
{"sleutel": "g", "noten": ["E4", "F4", "G4", "A4", "B4", "C5", "D5", "E5", "F5"]}
```

De **F-sleutel** (of bassleutel) heeft twee puntjes rond de vierde lijn: daar staat de F3. Voor linkerhand piano, basgitaar, cello.

```notenbalk
{"sleutel": "f", "noten": ["G2", "A2", "B2", "C3", "D3", "E3", "F3", "G3", "A3"]}
```

## Ankernoten in plaats van ezelsbruggetjes

Je kunt rijtjes uit je hoofd leren, maar sneller is lezen vanaf een paar **ankers** en dan tellen:

- **G-sleutel:** G4 op de tweede lijn (waar de sleutel om krult), en de **middelste C (C4)** op een hulplijntje eronder.
- **F-sleutel:** F3 op de vierde lijn (tussen de puntjes), en de **middelste C** op een hulplijntje erboven.

De middelste C zit precies tussen de twee balken in. Daarom vormen ze samen de *akkolade* van de piano.

```notenbalk
{"sleutel": "g", "noten": ["C4", "G4", "C5", "G5"]}
```

Noten buiten de vijf lijnen krijgen korte **hulplijnen**. Tel gewoon door: lijn, ruimte, lijn.

## Kruisen en mollen

Een ♯ vóór de noot verhoogt haar een halve toon, een ♭ verlaagt haar. Een ♮ (herstellingsteken) heft dat weer op. Zo'n teken geldt tot het einde van de maat.

```notenbalk
{"sleutel": "g", "noten": ["F4", "F#4", "B4", "Bb4"]}
```

```vraag
{"vraag": "In de G-sleutel staat een noot op de middelste lijn. Welke?", "opties": ["G4", "B4", "D5"], "goed": 1, "uitleg": "Vanaf G4 op de tweede lijn: ruimte = A4, derde lijn = B4."}
```

```vraag
{"vraag": "Waar staat de middelste C in de F-sleutel?", "opties": ["Op een hulplijn boven de balk", "Op de bovenste lijn", "In de onderste ruimte"], "goed": 0, "uitleg": "Vanaf F3 op de vierde lijn: ruimte G3, vijfde lijn A3, ruimte B3, hulplijn C4."}
```

**Oefenen:** *Noten lezen* begint met de G-sleutel binnen de balk en schuift op naar hulplijnen en de F-sleutel zodra je het vlot kunt. Een paar minuten per dag werkt beter dan een uur per week.
