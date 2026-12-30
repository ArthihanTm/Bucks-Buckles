# Bucks & Buckles

*Steal the cash. Survive the ride.*

Vier Biber in Sicherheitskleidung rauben Banken aus, um ihr trockengelegtes Tal zurückzukaufen. Du baust dem Geld eine Rinne vom Tresor bis zum Pickup, prüfst sie mit einer einzelnen Münze, öffnest den Tresor und fährst die Beute danach selbst nach Hause. Das Brett, das deine Rinne gerettet hat, fehlt später vielleicht als Geländer in der Kurve.

Das Spiel läuft im Browser, solo ohne Internet oder zu zweit bis zu viert in einem privaten Raum.

![Brückenkurve mit 30'000 $ an Bord](docs/bilder/bruecke.jpg)

## Loslegen

Du brauchst [Node.js](https://nodejs.org) ab Version 22 und einen aktuellen Browser mit WebGL 2.

```bash
npm install
npm run build
npm run server
```

Danach <http://localhost:8787> öffnen. Das Spiel beginnt ohne Menü direkt im ersten Überfall.

| Befehl | Wirkung |
|---|---|
| `npm run dev` | Entwicklungsversion auf <http://localhost:5173>. Solo reicht das allein, für Koop zusätzlich `npm run server` starten. |
| `npm run build` | Typen prüfen und fertige Fassung nach `dist/` schreiben |
| `npm run build:solo` | Fassung ohne Koop nach `dist-solo/`, läuft auf jedem einfachen Webspace |
| `npm run server` | Fertige Fassung und Koop-Server auf Anschluss 8787, nur auf diesem Computer erreichbar |
| `npm run server -- --lan` | Dasselbe für alle im selben Netz. Die Adressen stehen in der Konsole. |
| `npm test` | Alle automatischen Tests |

Mit `PORT=8788 npm run server` wählst du einen anderen Anschluss, mit `DATEN=/pfad` einen anderen Ordner für die Crew-Stände.

## So läuft ein Überfall

1. **Probe.** Eine Münze ohne Wert rollt durch die Rinne. Verfehlt sie den Pickup, siehst du die Stelle und besserst nach. Das kostet nichts.
2. **Überfall.** Der Hebel öffnet den Tresor. Das Gold nimmt denselben Weg wie die Münze und drückt auf dieselben Bretter. Lecks lassen sich reparieren, mit der Kelle abdichten oder beim Surfen auf der Schaufel ausgleichen.
3. **Entscheidung.** Jetzt fliehen oder den zweiten Tresor öffnen. Mehr Gold heisst: schwerer Wagen, längerer Bremsweg, eine Streife mehr.
4. **Flucht.** Du fährst selbst. Jeder eigenständige Zusammenstoss kostet Geld, solange lose Ladung an Bord ist. Was am Gurt hängt, bleibt. Verlorene Haufen liegen acht Sekunden auf der Strasse und lassen sich teilweise zurückholen. Bäume, Büsche, Felsen, Zäune und das Maisfeld halten den Wagen auf. Wer im Graben landet, kommt mit *Aufrichten* samt Ladung auf die Strasse zurück.
5. **Versteck.** Erst in der Einfahrt wird ausgezahlt. Mit dem Geld kaufst du fünf dauerhafte Ausbauten. Die reparierte Mühle öffnet *Downtown*.

Steht der Wagen fünf Sekunden neben einer Streife still, ist die Beute dieser Fahrt weg. Dein Guthaben bleibt.

## Steuerung

| | Tastatur und Maus | Gamepad | Touch |
|---|---|---|---|
| Gehen, Gas und Bremse | W A S D oder Pfeile | linker Stick, RT und LT | Knüppel links, Gas und Bremse rechts |
| Umsehen, Blick zurück | Maus, C | rechter Stick, Y | rechts wischen, Taste |
| Werkzeug, Sauger | linke Maustaste oder F | RT zu Fuss, RB auf der Fahrt | Taste |
| Kelle: halten dichtet ab, tippen schlägt | rechte Maustaste oder Q | LT | Taste |
| Werkzeug wechseln, Bauteil drehen | Mausrad oder 3 und 4, R | Steuerkreuz links und rechts, RB | Taste |
| Handeln und bestätigen | E | A | Taste |
| Springen, surfen, Handbremse | Leertaste | X zu Fuss, A auf der Fahrt | Taste |
| Probemünze | T | Y | Taste |
| Bauteil zurücknehmen | Z oder Rücktaste | Steuerkreuz unten | Taste |
| Hupe, Fahrzeug aufrichten | H, R | B, Steuerkreuz oben | Taste, Schild antippen |
| Mitfahren: abstützen, Abzweigung markieren | A und D, M oder E | linker Stick, LB | Tasten |
| Pause | Esc oder P | Menü | Taste oben rechts |

Tasten, Blickempfindlichkeit, Lenkhilfe, grosse Anzeige, reduzierte Bewegung und die Lautstärken für Effekte und Stimmen stehen unter *Pause › Einstellungen* und *Steuerung*.

## Zu zweit bis zu viert

1. Eine Person startet `npm run build` und `npm run server -- --lan` und öffnet die Adresse aus der Konsole.
2. *Pause › Mit anderen spielen › Raum öffnen*. Der Code aus fünf Zeichen steht danach im Crew-Schild (oben rechts, auf dem Handy oben links) und in der Pause.
3. Die anderen öffnen dieselbe Adresse, geben am selben Ort den Code ein und wählen *Mit Code beitreten*.

Alle fahren im selben Wagen. Eine Person lenkt, die anderen saugen Gold zurück, stützen die Ladung ab, schauen nach hinten und markieren Abzweigungen. Fällt die Person am Steuer aus, bremst der Wagen, und jemand übernimmt.

**Die Crew-Kasse gehört dem Raum.** Sie ist vom Solo-Stand getrennt, und jede Auszahlung zählt genau einmal, egal wie viele mitfahren.

**So öffnet ihr eure Crew wieder:** Startet denselben Server und gebt denselben Code ein. Der Code ist die Kennung der Crew. Die Stände liegen als `server-data/<CODE>.json` auf dem Computer, der den Server startet. Wer umzieht, kopiert diese Datei mit.

Der Server ist für ein privates Netz gebaut. Ein Betrieb im offenen Internet ist weder eingerichtet noch geprüft.

## Spielstände

- **Solo:** im Browser (`localStorage`), mitten im Überfall ebenso wie unterwegs. Andere Browser und private Fenster haben eigene Stände.
- **Crew:** auf dem Server, siehe oben.
- Ein neuer Versuch desselben Überfalls ist über *Pause* jederzeit gratis.

## Bilder aus dem Spiel

| Small Town Savings | Downtown |
|---|---|
| ![Goldwelle über die Rinne](docs/bilder/smalltown-gold.jpg) | ![Goldwelle über die Parkhausrampen](docs/bilder/downtown-gold.jpg) |
| ![Landstrasse](docs/bilder/smalltown-fahrt.jpg) | ![Hauptstrasse](docs/bilder/downtown-fahrt.jpg) |
| ![Perfekte Flucht im Versteck](docs/bilder/versteck-perfekt.jpg) | ![Genau ein Dollar gerettet](docs/bilder/versteck-dollar.jpg) |

### Abläufe

Erster Überlauf ([Clip](docs/clips/ueberlauf.mp4))
![Erster Überlauf in sechs Bildern](docs/bilder/ablauf-ueberlauf.jpg)

Teurer Unfall ([Clip](docs/clips/unfall.mp4))
![Teurer Unfall in sechs Bildern](docs/bilder/ablauf-unfall.jpg)

Geglückte Flucht ([Clip](docs/clips/flucht.mp4))
![Geglückte Flucht in sechs Bildern](docs/bilder/ablauf-flucht.jpg)

Die Clips sind stumm und Bild für Bild aus dem laufenden Spiel aufgenommen (`node tools/pruefung/clip.mjs unfall docs/clips`). Am Steuer sitzt dabei ein Autopilot.

### Alle Modelle neu gebaut

Gleiche Szene, gleiche Kamera, gleiche Ladung, links vorher, rechts heute.

![Leck am Hang, Brücke und Maisfeld](docs/bilder/umbau-spiel1.jpg)
![Hauptstrasse, Gasse und Rohr](docs/bilder/umbau-spiel2.jpg)

Weitere Szenen: [Einfahrten und Unfall](docs/bilder/umbau-spiel3.jpg), [Hof, Baustelle und Mühlenweg](docs/bilder/umbau-spiel4.jpg).

Die Werkschau zeigt jedes Modell vorher, nachher und ohne Farbe:

| | |
|---|---|
| ![Die vier Biber von vorn](docs/bilder/umbau-biber.jpg) | ![Die vier Biber von hinten](docs/bilder/umbau-biberr.jpg) |
| ![Der Pickup von vier Seiten](docs/bilder/umbau-pickup.jpg) | ![Van, Streife, Bus und Traktor](docs/bilder/umbau-wagen.jpg) |
| ![Zivilverkehr](docs/bilder/umbau-zivil.jpg) | ![Bäume, Büsche und Felsen](docs/bilder/umbau-natur.jpg) |
| ![Bank, Mühle, Hochbank und Biberbau](docs/bilder/umbau-bauten.jpg) | ![Häuser der Stadt](docs/bilder/umbau-haeuser.jpg) |

Dazu [Werkzeuge und Beute](docs/bilder/umbau-ding.jpg), [Requisiten](docs/bilder/umbau-ding2.jpg) und [Nahaufnahmen](docs/bilder/umbau-nah.jpg).

### Frühere Runde: Ladung, Welt und Figuren

Gleiche Fahrt, gleiche Kamera, gleiche Ladung, oben die Fassung davor. Die Modelle in diesen Bildern sind inzwischen ersetzt.

![Ladefläche in der Kurve, beim Aufprall und beim Beladen](docs/bilder/vergleich-ladung.jpg)
Ladung in der Kurve ([Clip](docs/clips/vergleich-ladung-kurve.mp4), [Zeitlupe](docs/clips/vergleich-ladung-zeitlupe.mp4)) und beim Beladen ([Clip](docs/clips/vergleich-ladung-beladen.mp4))

![Schaufel und Kelle am Rücken der vier Biber](docs/bilder/vergleich-werkzeug.jpg)
Werkzeugwechsel ([Clip](docs/clips/vergleich-werkzeugwechsel.mp4))

![Landstrasse, Mühlenweg und Hauptstrasse](docs/bilder/vergleich-welt.jpg)

### Vom Konzept zum Spiel

| Freigegebenes Konzept D | Heute im Spiel |
|---|---|
| ![Konzeptbild Soft Criminals](design/concepts/d-soft-criminals.jpg) | ![Dieselbe Szene im Spiel](docs/bilder/bruecke-heute.jpg) |

| Auszahlung in der ersten spielbaren Fassung | Heute, gleiche Fahrt |
|---|---|
| ![Tafel und Torpfosten verdecken den Wagen](docs/bilder/auszahlung-frueher.jpg) | ![Wagen und Beute sind frei zu sehen](docs/bilder/auszahlung-heute.jpg) |

Zwischen Konzept und Spiel gibt es sichtbare Unterschiede: Die Schlucht ist flacher, die Biber sind im Verhältnis zum Wagen kleiner, und das Licht wirkt etwas härter als im vorgerenderten Bild.

Die vier ursprünglichen Vorschläge stehen in [design/VORSCHLAEGE.md](design/VORSCHLAEGE.md), die Recherche in [design/RESEARCH.md](design/RESEARCH.md). Gewählt wurde **D – Soft Criminals**. Die geltenden Gestaltungsregeln samt Begründung und Beleg führt [DESIGN.md](DESIGN.md).

## Aufbau

```
src/sim      Spielregeln und Physik mit 60 Schritten je Sekunde, ohne Bildschirm und Ton
src/render   Three.js: Figuren, Fahrzeuge, Landschaft, Gold, Kamera
src/ui       Anzeige, Tafeln, Touch-Bedienung
src/input    Tastatur, Maus, Gamepad, Touch
src/audio    Geräusche und Biberstimmen, im Browser erzeugt
src/net      Koop im Browser
server       Räume, Spielstände, Auslieferung
tools        Modelle (Blender), Münzhaufen, Messungen, Prüfungen
tests        Automatische Tests
```

**Warum dieser Unterbau:** Three.js gibt volle Kontrolle über Material und Tausende Münzen als Instanzen. Rapier läuft im Browser und auf dem Server mit demselben Ergebnis. Dadurch rechnet der Server im Koop genau die Regeln, die auch solo gelten, und Tests spielen ganze Fluchten ohne Browser durch.

**Woher die Inhalte kommen:** Fahrzeuge und Umgebung bauen die Skripte in `tools/blender/` von Grund auf. Die Grundform der Biber ist eine Skulptur, die der Auftraggeber als GLB geliefert hat (erstellt mit Meshy, einem KI-Werkzeug). `skulptur.py` bereitet sie auf, `biber.py` macht daraus vier Figuren mit Skelett, Kleidung und Farbe. Vor einer Veröffentlichung sind die Lizenz dieser Skulptur und die Pflicht zur Offenlegung zu klären. Die Geräusche entstehen zur Laufzeit. Schriften: Chango und Bricolage Grotesque unter der SIL Open Font License, die Lizenztexte liegen in `public/fonts/`. Aus anderen Spielen wurde nichts übernommen.

**Modelle neu bauen** (geprüft mit Python 3.13 und `bpy` 5.3.1, rund eine Minute):

```bash
pip install bpy numpy scipy scikit-image meshoptimizer
python tools/blender/bauen.py                # alles, oder einzeln: crew cars welt stadt
```

## Prüfen

`npm test` deckt Schaden, Bilanz, Kauf, Auszahlung, Spielstand, Goldstrom auf beiden Karten, Fluchten bei 30, 60 und 120 Bildern je Sekunde und Koop ab. Dazu kommen Ladung (rutscht statt zu schwappen), feste Umgebung in sichtbarer Grösse, freie Fahrbahnen, Rückkehr aus dem Graben, Fusswege zu allen Baustellen und Fernmodelle. Jeder Test kontrolliert, dass jeder Dollar genau einen Ort hat.

**Nachstellbare Zustände:** `http://localhost:5173/?test=<name>` startet eine Szene immer gleich und speichert nichts.

| Karte | Namen |
|---|---|
| Small Town Savings | `hof` `probe` `fehlwurf` `strom` `strom4` `leck` `bruch` `wahl` `bruecke` `bruecke30` `landstrasse` `mais` `muehle` `ziel` `unfall4` `wandhof` `vanhof` `vanfahrt` |
| Downtown | `stadt` `stadtprobe` `rampen` `rohr` `vanstrom` `gasse` `haupt` `baustelle` `sperre` `stadtziel` |

Dazu passen `&q=0`, `1` oder `2` für die Bildqualität und `&calm=1` für reduzierte Bewegung. Definiert sind die Zustände in [src/game/states.ts](src/game/states.ts).

**Weitere Werkzeuge** (brauchen einen laufenden `npm run dev`, Koop zusätzlich `npm run server`; die Skripte in `tools/pruefung` brauchen Playwright mit Chromium):

| Aufruf | Zweck |
|---|---|
| `node tools/pruefung/durchlauf.mjs` | Erster Überfall über echte Tastaturereignisse |
| `node tools/pruefung/karriere.mjs <kauf\|muehle\|downtown\|bonus\|stadtbonus>` | Karriere in Abschnitten |
| `node tools/pruefung/eingabe.mjs` | Tastatur, Touch, Gamepad, Fokusverlust |
| `node tools/pruefung/flaechen.mjs 390 844 touch` | Trefferflächen, Textüberlauf, Überlappung, Fokus |
| `node tools/pruefung/ladung.mjs <ordner> kurve bett 24 3` | Ladefläche aus der Nähe als Clip, hier dreifach verlangsamt. Auch `bremse`, `unfall`, `laden` |
| `node tools/pruefung/figuren.mjs <ordner> film:wechsel film:graben film:gang ruecken` | Biber und Werkzeuge aus der Nähe |
| `node tools/pruefung/schau.mjs bild.jpg 4 pickup:heck pickup:heck:ton biber0:drei …` | Werkschau im Licht des Spiels, mit Ansicht, Abstand und Tonansicht ohne Farbe |
| `node tools/pruefung/szenen.mjs <ordner> 1 hof bruecke haupt` | Ganze Spielszenen ohne Anzeige, für Vergleiche bei gleicher Kamera |
| `node tools/pruefung/aufnahmen.mjs docs/bilder` | Spielbilder dieser Seite erneuern |
| `npx tsx tools/pruefung/huellen.ts` | Umgestülpte Flächen in den Modelldateien |
| `npx tsx tools/pruefung/rueckseiten.ts` | Stellen, an denen man durch ein Modell hindurchsieht |
| `npx tsx tools/pruefung/anteile.ts pickup` | Wo die Dreiecke eines Modells stecken |
| `node tools/pruefung/kosten.mjs haupt 1` | Was ein Bild kostet, je Werkstoffart |
| `npx tsx tools/pruefung/strassen.ts` | Lücken, Knoten und Erde über der Fahrbahn auf allen Karten |
| `node tools/pruefung/koop.mjs 4` | Vier Browser in einem Raum |
| `npx tsx tools/pruefung/leitung.ts 4 40` | Ganze Flucht über echte Verbindungen, hier mit 40 ms je Richtung |
| `npx tsx tools/fahrwerte.ts` | Beschleunigung, Bremsweg, Kurve bei drei Ladungen |
| `npx tsx tools/ertrag.ts` | Modellwerte für Geld je Minute |
| `npx tsx tools/mitfahren.ts` | Was eine helfende zweite Person einbringt |
| `GPU=1 node tools/pruefung/leistung.mjs` | Bildzeiten auf deiner Grafikkarte |

## Messwerte

Alle Werte stammen aus Läufen mit einem Autopiloten, nicht von Menschen.

**Fahrverhalten** (`tools/fahrwerte.ts`, dieselbe Strecke, dieselbe Eingabe)

| | 0–50 km/h | Bremsweg 50–0 | Spitze | Verlust in der Prüfkurve |
|---|---|---|---|---|
| Pickup leer | 2,6 s | 9,4 m | 77 km/h | – |
| Pickup 18'000 $ | 3,5 s | 10,9 m | 73 km/h | 0 $ |
| Pickup 30'000 $ (überladen) | 4,1 s | 11,9 m | 69 km/h | 480 $ |
| Van leer | 3,0 s | 9,7 m | 71 km/h | – |
| Van 30'000 $ | 4,2 s | 11,3 m | 67 km/h | 0 $ |
| Van 46'000 $ (überladen) | 4,9 s | 12,3 m | 64 km/h | 800 $ |

**Ertrag** (`tools/ertrag.ts`, Modellwert: fertige Rinne, 9 Sekunden je Brett und 15 Sekunden Probe angenommen, je drei Anordnungen)

| Lauf | Füllen | Fahrt | ausgezahlt | $ je Minute |
|---|---|---|---|---|
| Small Town, ein Tresor | 21 s | 80 s | 17'701 bis 18'000 $ | 7'990 |
| Small Town, zügig gefahren | 21 s | 67 s | 16'368 $, 16'212 $, einmal Festnahme | 5'360 |
| Small Town, beide Tresore | 39 s | 80 s | 28'991 bis 29'640 $ | 11'580 |
| Downtown, ein Tresor | 21 s | 49 s | 21'199 bis 21'785 $ | 11'500 |
| Downtown, beide Tresore im Van | 39 s | 48 s | 33'012 bis 35'364 $ | 15'760 |

**Koop** (alles auf einem Computer): vier Verbindungen mit 80 ms zusätzlicher Umlaufzeit fahren eine ganze Flucht. Alle sehen am Ende denselben Betrag, die Geldbilanz bleibt ohne Abweichung, 62 bis 76 KB/s je Person. Vom Tastendruck bis zur sichtbaren Bewegung vergehen lokal rund 100 ms, mit 120 ms Umlaufzeit rund 200 ms (Median).

**Mitfahren** (`tools/mitfahren.ts`, 30'000 $ an Bord, zügige Fahrt, acht Anordnungen): Hilft die zweite Person mit Sauger und Abstützen, kommen im Mittel 24'980 $ an, sonst 22'548 $.

**Rechenzeit je Bild** (`tools/pruefung/leistung.mjs 8 1`, Xeon 2,3 GHz, 4 Kerne, Chromium 159, 1440 × 900, ohne Grafikkarte, mittlere Bildqualität). Mittel aus zwei Läufen, jeweils vor und nach dem Neubau aller Modelle:

| Szene | Rechenzeit des Spiels | Zeichnen in Software | Zeichenaufrufe | Dreiecke |
|---|---|---|---|---|
| Hof | 6,8 → 7,7 ms | 609 → 736 ms | 235 → 276 | 0,84 → 0,87 Mio. |
| Goldstrom, vier Biber | 20,1 → 17,6 ms | 988 → 1'050 ms | 281 → 328 | 1,25 → 1,34 Mio. |
| Unfall, vier Biber | 11,4 → 10,9 ms | 604 → 796 ms | 186 → 202 | 0,98 → 0,94 Mio. |
| Downtown, Hauptstrasse | 8,8 → 10,3 ms | 683 → 994 ms | 266 → 344 | 1,22 → 1,09 Mio. |

Bei 60 Bildern je Sekunde stehen 16,7 ms zur Verfügung. Die Rechenzeit ist hier höher als im Alltag, weil der Rechner nebenher in Software zeichnet und das Spiel dadurch mehrere Schritte je Bild nachholt. Die Zahl der Dreiecke im Bild blieb etwa gleich, obwohl die Modelle aus der Nähe rund doppelt so fein sind: Dafür sorgen die eigenen Fernfassungen. Das Zeichnen kostet in Software 6 bis 45 % mehr, vor allem wegen der reicheren Materialien. Was das auf einer Grafikkarte bedeutet, ist nicht gemessen.

Die vier Modelldateien sind zusammen 10,2 MB gross, gleich viel wie vorher.

## Offene Punkte

- **Bildraten auf echten Geräten sind ungeprüft.** Die Prüfumgebung hatte keine Grafikkarte. Rund 0,8 bis 1,6 Millionen Dreiecke je Bild sind für ältere Handys viel, und die neuen Materialien rechnen je Bildpunkt mehr als die alten. Touch-Geräte starten deshalb mit der sparsamen Bildqualität.
- **Mit Menschen wurde noch nicht gespielt.** Ob die Gags zünden, wie lange der erste Überfall wirklich dauert und ob sich die Lenkung gut anfühlt, ist offen. Fragen für den ersten Test: «Wo ist das meiste Geld geblieben?», «Was würdest du beim nächsten Mal anders machen?» und nach einem stummen Clip «Was ist hier gerade passiert?»
- **Koop lief nur auf einem Computer** mit mehreren Browsern und künstlicher Verzögerung, nie über das Internet.
- **Ton wurde nicht abgehört,** nur auf Fehler im Ablauf geprüft.
- **Die Biberskulptur stammt aus einem KI-Werkzeug.** Lizenz und Offenlegung gehören vor einer Veröffentlichung geklärt.
- Bekannte Schwächen der Modelle stehen am Ende von [DESIGN.md](DESIGN.md).
- Safari und Firefox sind ungeprüft, ebenso ein echtes Gamepad (geprüft mit nachgebildeten Eingaben).

## Ausblick

Nicht enthalten, nur geplant. Für jede Karte gilt weiter: Die Flucht fährst du selbst.

| Karte | Neues Problem beim Überfall | Eigene Flucht |
|---|---|---|
| *Lucky Strip* | Jetons springen von Prallflächen ab, Goldbarren verklemmen enge Röhren. | Durch ein Casino und über ein Parkdeck mit wechselnden Schranken |
| *Frozen Assets* | Die Probemünze gleitet zu weit, die Crew muss den Strom bremsen. | Vereiste Serpentinen oder die riskante Abkürzung über den See |
| *Offshore Account* | Eine schwankende Plattform verändert das Gefälle. | Ein Schnellboot, dessen Bug sich mit der Ladung hebt |
| *Sky High* | Das Gold fällt durch mehrere Etagen, ein schlechter Schacht verteilt es im ganzen Haus. | Verbundene Parkdecks mit sichtbaren Landepunkten und einer sicheren längeren Route |
| *The Gold Reserve* | Mehrere Ausgänge verlangen die Kombination aller Werkzeuge. | Ein schwerer Transport durch das Tal bis zum Damm. Die letzte Fahrt bringt das Wasser zurück. |

Später zu prüfen: weitere Fahrzeuge, Anhänger, Förderbänder, Gravitationskanonen, fünf Fahndungsstufen und eine kurze Wiederholung des teuersten Fahrfehlers. Eine Erweiterung kommt nur, wenn sie eine neue Entscheidung ermöglicht.
