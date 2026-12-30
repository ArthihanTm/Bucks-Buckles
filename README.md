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
4. **Flucht.** Du fährst selbst. Jeder eigenständige Zusammenstoss kostet Geld, solange lose Ladung an Bord ist. Was am Gurt hängt, bleibt. Verlorene Haufen liegen acht Sekunden auf der Strasse und lassen sich teilweise zurückholen.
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
| Hupe, Fahrzeug aufrichten | H, R | B, Steuerkreuz oben | Taste |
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

### Vom Konzept zum Spiel

| Freigegebenes Konzept D | Heute im Spiel |
|---|---|
| ![Konzeptbild Soft Criminals](design/concepts/d-soft-criminals.jpg) | ![Dieselbe Szene im Spiel](docs/bilder/bruecke-heute.jpg) |

| Auszahlung in der ersten spielbaren Fassung | Heute, gleiche Fahrt und gleicher Zeitpunkt |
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

**Woher die Inhalte kommen:** Figuren, Fahrzeuge und Umgebung erzeugen die Skripte in `tools/blender/` (Aufruf mit dem Python-Paket `bpy`). Die Geräusche entstehen zur Laufzeit. Schriften: Chango und Bricolage Grotesque unter der SIL Open Font License, die Lizenztexte liegen in `public/fonts/`. Aus anderen Spielen wurde nichts übernommen.

## Prüfen

`npm test` deckt Schaden, Bilanz, Kauf, Auszahlung, Spielstand, Goldstrom auf beiden Karten, Fluchten bei 30, 60 und 120 Bildern je Sekunde und Koop ab. Dazu kommen Ladung (rutscht statt zu schwappen), feste Umgebung in sichtbarer Grösse, freie Fahrbahnen, Fusswege zu allen Baustellen und Fernmodelle. Jeder Test kontrolliert, dass jeder Dollar genau einen Ort hat.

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
| `node tools/pruefung/modelle.mjs bild.jpg 4 muenze laterne …` | Einzelne Modelle im Licht des Spiels |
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
| Pickup 18'000 $ | 3,4 s | 10,9 m | 73 km/h | 0 $ |
| Pickup 30'000 $ (überladen) | 4,1 s | 11,9 m | 69 km/h | 480 $ |
| Van leer | 3,0 s | 9,7 m | 72 km/h | – |
| Van 30'000 $ | 4,2 s | 11,3 m | 67 km/h | 0 $ |
| Van 46'000 $ (überladen) | 4,9 s | 12,2 m | 64 km/h | 800 $ |

**Ertrag** (`tools/ertrag.ts`, Modellwert: fertige Rinne, 9 Sekunden je Brett und 15 Sekunden Probe angenommen, je drei Anordnungen)

| Lauf | Füllen | Fahrt | ausgezahlt | $ je Minute |
|---|---|---|---|---|
| Small Town, ein Tresor | 21 s | 84 s | 17'760 bis 17'880 $ | 7'750 |
| Small Town, zügig gefahren | 21 s | 65 s | 17'880 $, 17'642 $, einmal Festnahme | 5'930 |
| Small Town, beide Tresore | 39 s | 92 s | 24'934 bis 26'745 $ | 9'530 |
| Downtown, ein Tresor | 21 s | 50 s | 21'345 bis 21'834 $ | 11'430 |
| Downtown, beide Tresore im Van | 39 s | 48 s | 33'012 bis 34'972 $ | 15'800 |

**Koop** (alles auf einem Computer): vier Verbindungen mit 80 ms zusätzlicher Umlaufzeit fahren eine ganze Flucht. Alle sehen am Ende denselben Betrag, die Geldbilanz bleibt ohne Abweichung, 62 bis 76 KB/s je Person. Vom Tastendruck bis zur sichtbaren Bewegung vergehen lokal rund 100 ms, mit 120 ms Umlaufzeit rund 200 ms (Median).

**Mitfahren** (`tools/mitfahren.ts`, 30'000 $ an Bord, zügige Fahrt, acht Anordnungen): Hilft die zweite Person mit Sauger und Abstützen, kommen im Mittel 25'369 $ an, sonst 23'405 $.

**Rechenzeit je Bild** (Xeon 2,1 GHz, 4 Kerne, Chromium 159, 1440 × 900, ohne Grafikkarte, 5 bis 8 Bilder je Zustand): Spielrechnung samt Zeichenbefehlen im Mittel 6 ms im Leerlauf, 18 ms beim Goldstrom mit vier Bibern, 10 ms beim Unfall und 9 ms in Downtown. In einer früheren Messung lag der Goldstrom bei 24 ms. Die Zahl der Bilder ist klein, weil das Zeichnen ohne Grafikkarte über eine halbe Sekunde dauert. Über Bildraten auf einem normalen Computer sagt das nichts.

## Offene Punkte

- **Bildraten auf echten Geräten sind ungeprüft.** Die Prüfumgebung hatte keine Grafikkarte. Rund 0,8 bis 1,4 Millionen Dreiecke je Bild sind für ältere Handys viel. Touch-Geräte starten deshalb mit der sparsamen Bildqualität.
- **Mit Menschen wurde noch nicht gespielt.** Ob die Gags zünden, wie lange der erste Überfall wirklich dauert und ob sich die Lenkung gut anfühlt, ist offen. Fragen für den ersten Test: «Wo ist das meiste Geld geblieben?», «Was würdest du beim nächsten Mal anders machen?» und nach einem stummen Clip «Was ist hier gerade passiert?»
- **Koop lief nur auf einem Computer** mit mehreren Browsern und künstlicher Verzögerung, nie über das Internet.
- **Ton wurde nicht abgehört,** nur auf Fehler im Ablauf geprüft.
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
