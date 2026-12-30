# Bucks & Buckles — Design

**Status: Design freigegeben – Richtung D, Soft Criminals** (Auswahl durch den Auftraggeber am 29. Dezember 2026)

*Steal the cash. Survive the ride.*

Gewählte Ansicht: [design/concepts/d-soft-criminals.jpg](design/concepts/d-soft-criminals.jpg). Sie ist ein Konzept, kein Spielbild. Verworfene Vorschläge: [design/VORSCHLAEGE.md](design/VORSCHLAEGE.md). Belege: [design/RESEARCH.md](design/RESEARCH.md).

Kennzeichnung: **fest** gilt ohne Rückfrage. Was beim Spielen dazukam, steht mit Grund und Beleg unter *Bestätigte Änderungen*. Spielbilder: [README.md](README.md#bilder-aus-dem-spiel).

## In einem Satz

Vier weiche Kissen in Sicherheitskleidung behandeln einen Bankraub wie eine vollkommen seriöse, vorschriftsmässig abgesicherte Baustelle.

## Sieben Prinzipien (gelten ab der ersten Skizze)

1. **Gold spielt die Hauptrolle.** Eine Münze zeigt den Weg, viele Münzen zeigen den Druck, ihre Lage auf der Ladefläche zeigt die Gefahr. Jeder Verlust lässt sich vom Aufprall bis auf den Asphalt mit den Augen verfolgen.
2. **Die Strasse gewinnt jeden Konflikt um den Bildplatz.** Beim Einlenken sind Kurvenausgang, Hindernis und ein Teil der Ladung zugleich im Bild. Kein Schaden verdeckt oder verzögert den nächsten Lenkimpuls, kein Unfall erzwingt einen Kameraschnitt.
3. **Jeder Fehler kündigt sich an.** Bretter biegen sich, bevor sie brechen. Das Heck sackt unter Last. Lose Münzen wandern erst zur Bordwand und dann darüber. Nach dem Lauf kann man sagen: «Nächstes Mal mache ich das anders.»
4. **Die Welt führt Buch.** Das abgenagte Geländer fehlt auf der Rückfahrt, die reparierte Mühle öffnet einen Weg, den man selbst fährt. Jede Investition ist im nächsten Einsatz zu sehen.
5. **Die Identität steckt in den Dingen.** Biber, Schnalle und Fluchtwagen sind an der Silhouette erkennbar, auch ohne Logo. Kelle, Gurt und Münze sind das Formenvokabular für Werkzeug, Architektur und Anzeige.
6. **Der Gag funktioniert stumm.** Erwartung aufbauen, durch die Aktion des Spielers kippen, Zeit für die Reaktion lassen. Die Figur spielt mit dem ganzen Körper, Fahrzeug und Werkzeug gehorchen exakt. Kein Gag durch Zufallslenken, Zwangsstürze oder unvermeidbaren Schaden.
7. **Niemand schaut nur zu.** Solo ist alles erreichbar. Im Koop hat jeder Sitz auch auf gerader Strecke etwas Sinnvolles zu tun, und zwar mehr, als eine Anzeige abzulesen.

## Blickfolge

| Moment | 1. Blick | 2. Blick | 3. Blick | 4. Blick |
|---|---|---|---|---|
| **Goldfluss** | Quelle (Tresortor) | Engstelle: staut es sich? | Überlauf oder Leck | Ladefläche: was kommt an? |
| **Fahren** | Fahrbahn und Kurvenausgang | nächstes Hindernis, offene Kante | Schwerpunkt der Ladung | Biber, dann erst Anzeige |

Der helle, gesättigte Goldton ist für Geld reserviert. Was sonst glänzt oder gelb ist, konkurriert mit der Hauptfigur und muss weichen.

## Vorgabe des Auftraggebers (fest)

Goofy Stylized 3D Cartoon in der Richtung von RV There Yet?, Moon Sweepers und Fall Guys, mit eigener Identität.

- **Formen:** abgerundet, voluminös, kompakt, überzeichnet. Minimale, ausdrucksstarke Gesichter. Schon im Stillstand komisch.
- **Oberfläche und Licht:** stilisierte Materialien mit feiner Struktur, weiche Übergänge, Ambient Occlusion, harmonische Palette, Atmosphäre.
- **Umgebung:** etwas realistischer und detailreicher als die Figuren, gleiche Formensprache.
- **Bewegung:** Squash and Stretch, elastische Reaktionen, physikbasierter Slapstick.
- **Nicht:** Low-Poly-Optik, harte Kanten, Fotorealismus, flache Standardmaterialien, sterile Umgebung, kindliche Mobile-Optik.

## Figuren (fest)

**Vorlage.** Die Grundform ist die Biberskulptur, die der Auftraggeber am 30. Dezember 2026 geliefert hat. Sie ersetzt den früheren Birnenkörper. Aus ihr stammen Kopf, Backenfell, Weste, Gürtel, Hände, Füsse, Helm und Schuppenschwanz. Farbe, Skelett, Augen, Lider, Nähte und Beiwerk entstehen in `tools/blender/`.

**Körper.** Stämmig und ohne sichtbaren Hals. Der Kopf mit Helm nimmt 43 % der Höhe ein, der Bauch ist mit 0,64 m gut halb so breit, wie der Biber hoch ist. Der Schuppenschwanz ist gestreckt fast 0,9 m lang, liegt im Stand als drittes Bein auf und läuft jeder Bewegung um rund 0,12 s nach. Stehhöhe 1,20 m inklusive Helm, vor der Statur der einzelnen Figur.

**Gesicht.** Zwei runde Augen mit grossen Pupillen und zwei Glanzpunkten, schwarze Nase, helle Schnauze mit Haarpunkten, zwei Schneidezähne, kräftige Brauen. Kein Lächelmund. Gefühl entsteht aus Pupille, Lid, Braue und Körperhaltung. Lid und Pupille drehen um die Mitte des Augapfels.

**Hände.** Drei Finger und Daumen mit eigenen Gelenken. Die Faust schliesst sich um den Stiel, bei der Schaufel mit beiden Händen. Was gehalten wird, liegt in der Faust und nicht daneben.

**Ausrüstung.** Weisser Bauhelm mit rotem Kammband, zu kleine Warnweste mit Reflexstreifen und Ziernaht, Ledergürtel mit Riesenschnalle, dicke weisse Handschuhe. Alles nimmt den Beruf ernst und passt nicht. Kein Streifenshirt, keine Augenmaske, kein Geldsack auf dem Rücken: Das ist die Sprache anderer Diebesspiele.

**Vier Temperamente,** erkennbar an einem Teil und einer Haltung, spielerisch gleich:

| Biber | Merkmal | Verhalten |
|---|---|---|
| **Prokurist** | grimmiger Blick, gelbe Gummihandschuhe, Krawatte mit Nadel, Namensschild, Bleistift hinter dem Ohr | zieht vor jedem Einsatz die Handschuhe straff, steht zu aufrecht |
| **Klatscher** | helles Fell, die grössten Augen, Zahnlücke, Gehörschutz | klatscht, solange es läuft, und aus Nervosität weiter, wenn nicht |
| **Gleichmut** | graues Fell, halb geschlossene Lider, längste Zähne, Teebecher am Gürtel | bleibt auch kopfüber vollkommen gelassen |
| **Pfropf** | dunkles Fell, besorgte zottige Brauen, abgesplitterter Zahn, Schwanz mit Klebeband, Rolle am Gürtel | hält jedes Problem mit dem Schwanz zu |

**Statur und Gang.** Die vier sind auch von weitem und von hinten verschieden: Der Prokurist ist hoch und schmal und geht im Gleichschritt, der Klatscher kurz und rund und hüpft, der Gleichmut breit und wiegt, der Pfropf geht vornübergebeugt, als hielte er schon wieder etwas zu.

**Schaufel und Kelle.** Die Kelle ist so gross wie der ganze Oberkörper, das Blatt wie eine flache Münze mit Kerbe. Jedes grosse Werkzeug hat zu jeder Zeit genau einen Platz: die Schlaufe am Rücken, die Hand, unter den Füssen beim Surfen oder den Halter am Fahrzeug. Dazwischen wandert es in einem Bogen, nie durch die Luft und nie doppelt. Der Stiel läuft durch die Handschuhe.

**Statist.** Im Solo hängt ein Kollege am Haltegriff des Fahrzeugs. Er hat keine spielerische Wirkung. Er ist die Anzeige für Querkraft: aufrecht, dann schräg, dann waagrecht an den Zähnen.

## Fahrzeuge (fest)

- **Rusty Pickup:** türkiser Lack, cremefarbene Kante, Rostflecken, offener Überrollbügel statt Dach, damit der ruhige Fahrer mit seiner Teetasse sichtbar bleibt. Linke Bordwand ausgebeult. Haltegriff links am Bügel.
- **Das Heck erzählt.** Man sieht es die ganze Fahrt lang. Heckklappe mit Schriftzug «B&B Bau, meist legal», ein Kotflügel vom Schrottplatz, eine angenagte Holzbohle als Stossstange, mit Gurten festgezurrt, eine ersetzte Leuchte im Drahtkorb, Schild «NAG 1».
- **Zivilverkehr** hat Berufe: Teppichlieferwagen, Taxi, Bus der Linie «4 Nirgendwo», Traktor. Kein Fahrzeug ist nur umgefärbt.
- **Delivery Van:** Cremeweiss mit rotem Band, hoch und schmal wie ein Brotlaib, offenes Heck, damit die Ladung sichtbar bleibt.
- **Streife:** dunkelblau und weiss, sehr kurz, mit einer Dienstmütze von halber Wagengrösse auf dem Dach.
- Räder schauen unter Last breitbeinig nach aussen. Aufbau darf bis 14° wanken und 9° nicken. Lenkrichtung, Radkontakt und Aufprallstelle werden nie übertrieben.
- Beim Anschnallen rastet eine sichtbare Schnalle ein. Verzurrtes Geld liegt im Sack rechts, loses Geld als Schüttung.

## Münzen und Ladung (fest)

Gold ist ein Haufen fester Metallscheiben. Es fliesst nicht, es rutscht.

- **Münze:** dicke Scheibe mit gerilltem Rand, erhabener Kante und Biberzahn-Prägung. Rillen sind auf Armlänge und in der Verfolgerkamera zu sehen. Drei Detailstufen, die Silhouette bleibt gleich.
- **Verhalten:** Haften, ruckartig rutschen, liegen bleiben. Eine Böschung hält bis 32°, in Bewegung bis 23°. Ein verrutschter Haufen bleibt verrutscht, es gibt keine Rückstellkraft und keine Welle.
- **Kuppe:** Frisch geladen liegt das Gold als Haufen, in der Mitte am höchsten. 18'000 $ bleiben unter der Bordkante, 30'000 $ ragen sichtbar darüber. Überladen sieht man am Wagen, bevor man die Anzeige liest.
- **Einzelne Scheiben** kippen, klemmen und stellen sich auf. Was über die Bordwand fällt, ist dieselbe Münze, die vorher obenauf lag.
- **Trennung:** Wie viel Geld wo liegt, rechnet die Simulation in 63 Zellen, für alle Rechner gleich. Das Bild legt darauf eigene Starrkörper und ändert nie einen Betrag.
- Der **Goldstrom** in der Rinne ist davon getrennt. Er darf drücken und strömen, die Ladefläche nicht. Auch im Strom hat jede Münze im Blickfeld ihre Rillen.

## Farben (fest)

| Rolle | Farbe | Wert | Regel |
|---|---|---|---|
| Geld | Gold | `#FFAE0C`, Schatten `#C67408` | Gesättigtes Gelb kommt in der Welt nur als Geld vor. |
| Crew und Gurt | Gurtrot | `#E8402F` | Weste, Gurt, Schnalle, Richtungspfeil. Was rot ist, gehört uns oder warnt uns. |
| Fahrzeug | Türkis | `#6FB7B0` | Nur das eigene Fluchtauto. |
| Schilder, Lackkante | Emaille | `#F3E8D2`, Text `#3B2A2C` | Grundfläche der Anzeige. |
| Fell | Kastanie | `#8A4F33`, Bauch `#E3B58F` | Immer dunkler als das Gold. |
| Fels, Erde | Altrosa | `#CF9A98`, `#955F70` | Trennt Gold und Fell vom Hintergrund. Kein Beige hinter Gold. |
| Strasse | Pflaumengrau | `#6A6675`, `#57535F` | Kühl und dunkel, damit Münzen darauf leuchten. |
| Wiese, Laub | Grün | `#5C9450`, `#7FA85C`, `#3F7F62` | Gedämpfter als Figur und Gold. |
| Holz | Umbra | `#94705E`, frisch genagt `#F0D9B8` | Frische Bissstellen sind hell: Hier fehlt etwas. |
| Himmel, Dunst | Türkisblau bis Pfirsich | `#2F9AD6`, `#BFE6E6`, `#FFE2B8`, Dunst `#F3D9C2` | Ferne wird heller und wärmer. |
| Polizei | Dienstblau | `#2E4C8F` | Einzige kräftig blaue Fläche. |

Warnung nie nur über Farbe: Gefahr hat zusätzlich Streifen, Bewegung oder Form.

## Oberflächen und Licht (fest)

- Weiche Sonne aus tiefem Winkel (Elevation rund 35°), warm `#FFD39E`, kühles Umgebungslicht, weiche Schatten. AgX-Tonwertkurve wie im Konzept.
- Ambient Occlusion wird in die Modelle eingebacken, damit sie auch auf schwachen Geräten da ist.
- Jedes Material hat eine leise Farbvariation und eine feine Struktur: Fell samtig, Lack mit Rostinseln, Holz mit Längsmaserung, Fels mit Bänken. Keine einfarbige Standardfläche.
- Nur Gold und Stahl spiegeln deutlich.

**So entstehen die Materialien.** Alle Flächen teilen sich ein Material mit 17 gezeichneten Werkstoffarten in `src/render/uber.ts`: Holz, Lack, Metall, Fell, Stoff, Gurtband, Stein, Gold, Laub, Gummi, Stroh, Rinde, Emaille, Asphalt, Erde, Piste, Nadeln. Es gibt keine Bildtexturen.

- **Je Eckpunkt vier Werte** aus Blender: Verdeckung, Werkstoff, Abrieb oder Vertiefung, Ton des Bauteils. So weiss der Lack, wo er platzt, und jedes Brett hat seine eigene Farbe.
- **Faserkoordinaten.** Holz trägt Maserung in Längsrichtung und Jahrringe an der Stirnseite, weil jedes Brett seine Faserrichtung mitbringt. Rauschen über das ganze Modell gibt es nicht mehr.
- **Abnutzung nach Ursache:** Lack platzt, wo etwas anschlägt, zuerst bis auf die Grundierung, in der Mitte bis auf den Rost. Putz bröckelt bis auf den Ziegel und trägt Regenspuren. Stoff verblasst nur eine Spur.
- **Fell** hat eine Haarrichtung je Körperzone und einen hellen Saum gegen das Licht.
- **Feines verschwindet geordnet.** Struktur, die kleiner als ein Bildpunkt würde, läuft auf ihren Mittelwert aus und wird nicht gerechnet. Das verhindert Flimmern und spart Zeit.

## Modelle (fest)

**Formregeln.** Jedes Modell wird zuerst ohne Farbe beurteilt. Drei Ebenen müssen stimmen: grosse Masse mit klarer Silhouette, tragende Teile mit sichtbarer Verbindung, wenige kleine Zeichen von Gebrauch.

- Nichts schwebt und nichts durchdringt sich ohne Grund. Bretter sind genagelt oder gebunden, Bleche haben Dicke und Falz, Räder Naben und Muttern.
- Die runde Kante gehört zum Werkstoff: Holz bricht hart, Blech rollt, Stoff wulstet. Überall dieselbe weiche Rundung ist das Kennzeichen, das wir loswerden wollten.
- Symmetrie nur, wo ein Handwerker sie gebaut hätte.
- **Unsere Handschrift:** Bissspuren, Gurtrot mit Schnalle und das Zeichen mit den zwei Schneidezähnen. Es steht auf Münze, Kelle, Schmutzfängern, Gehörschutz und Dienstmütze.

**Bestand.** 141 Modelle vorher, heute 150. 124 davon haben eine eigens gebaute Fernfassung statt automatischer Ausdünnung.

| Datei | Inhalt | Skripte in `tools/blender/` |
|---|---|---|
| `crew.bbm` | vier Biber, Kelle, Schaufel, Klemmbrett, Plan, Stempel, Tasse, Becher, Sauger, Säcke, Trage, Stapler, Münzen | `skulptur.py`, `biber.py`, `crew.py` |
| `cars.bbm` | Pickup, Van, Streife, Bus, Traktor, Zivilwagen, Taxi, Räder und Klappen | `cars.py` |
| `welt.bbm` | Bäume, Büsche, Mais, Felsen, Bank, Mühle, Versteck, Spuren der Crew, Requisiten | `natur.py`, `spuren.py`, `requis.py`, `klein.py`, `versteck.py`, `bau.py` |
| `stadt.bbm` | Häuser, Läden, Hochbank, Parkhaus, Waschsalon, Strassenmöbel | `stadt.py`, `bau.py` |

Bretter, Stämme und Trockenmauern, deren Länge die Karte bestimmt, liefert `src/render/holz.ts`. Neu bauen: `python tools/blender/bauen.py [crew cars welt stadt]`.

**Dreiecke** (nah / fern) und Vergleich mit dem Stand davor:

| Modell | vorher | nah | fern |
|---|---|---|---|
| Biber | 20'724 | 44'267 bis 45'665 | 9'957 bis 10'730 |
| Pickup | 35'464 | 73'877 | 24'951 |
| Van | 30'076 | 44'761 | 15'309 |
| Streife | 16'168 | 17'603 | 6'306 |
| Tanne | 1'856 | 4'514 | 822 |
| Laubbaum | 1'508 | 3'292 | 472 |
| Fels | 320 | 1'443 | 264 |
| Bank | 15'996 | 34'567 | 3'695 |
| Mühle | 17'896 | 31'006 | 3'958 |
| Hochbank | 11'152 | 22'251 | 5'704 |
| Parkhaus | 23'516 | 32'689 | 6'615 |
| Schaufel | 1'224 | 3'432 | – |

Budget für neue Modelle: Figur höchstens 46'000, eigenes Fahrzeug 75'000, Verkehr 18'000, grosses Gebäude 35'000, Haus 27'000, Baum 6'500. Die Requisiten der Karte zeichnet `src/render/land.ts` kachelweise als Instanzen.

## Kamera

| | Zu Fuss | Fahrt |
|---|---|---|
| Abstand | 5,2 m | 9,5 m bis 11,5 m je nach Tempo |
| Höhe | 2,6 m | 4,3 m |
| Sichtfeld vertikal | 50° | 42° bis 48° |
| Vorausschau | keine | bis 4 m in Kurvenrichtung |

Die Werte gelten nach den Fahrten auf beiden Karten. Offen bleibt, wie sie sich für Menschen anfühlen.

Horizont bleibt gerade, auch wenn das Fahrzeug wankt. Kein Schnitt beim Unfall. Beim Einsteigen gleitet die Kamera in 1,2 s um das stehende Fahrzeug. Der nächste Pfosten und der Kurvenausgang liegen beim Einlenken im oberen Bilddrittel. Im Hochformat rückt die Kamera zurück, statt die Seiten abzuschneiden. Was zwischen Linse und Wagen gerät, wird durchsichtig gerastert.

Am Ziel sucht die Kamera vom Haltepunkt aus eine Seite, auf der weder Pfosten noch Baum noch Streife die Beute verdeckt. Im Querformat rückt sie zur Seite, im Hochformat nach oben, damit die Abrechnung neben oder unter dem Wagen steht.

## Spielanzeige (fest)

- **Form:** Emailleschilder mit runden Ecken und zwei Schrauben, leicht schief montiert. Der Gurt ist der Balken: rote Webung = festgezurrt, Gold = lose, leere Rinne = freier Platz.
- **Schrift:** Chango für Zahlen und Titel, Bricolage Grotesque für Sätze und Beschriftungen. Beide unter der SIL Open Font License, lokal eingebunden.
- **Hierarchie auf der Fahrt:** Strasse, Hindernis, Wagen mit Ladung, Richtung, dann erst Tempo und Geld. Der Richtungspfeil steht als runde Verkehrstafel oben, weiss mit rotem Rand. Ist die Kurve für Tempo und Gewicht zu eng, füllt sie sich rot und zeigt «Bremsen». Tempo unten links und Beute unten rechts bleiben klein. Mehr nicht. Gefahr (Streife nah, Bordkante) erscheint dort, wo sie herkommt.
- **Fluchtplan:** Die Kartenwahl zeigt gezeichnete Pläne aus den echten Strassendaten, keine Textkarten. Die Werkstatt ist ein Regal, ein gekaufter Ausbau trägt den Stempel «Gekauft».
- **Drei Geldzustände:** an Bord = Münze, geschützt = Schnalle, ausgezahlt = Tresor. Ein Zustand hat immer dasselbe Symbol.
- **Zu Fuss** steht nur der nächste sinnvolle Handgriff da, mit der passenden Taste.
- **Weiss auf Rot** nur auf dem dunkleren Knopfrot `#D53A27`, damit Text 4.5:1 erreicht. Gurtrot `#E8402F` bleibt für Gegenstände und Flächen ohne Schrift.
- **Touch:** Gas, Bremse und Lenkung liegen gleichzeitig unter den Daumen, die Beute wandert nach links oben. Trefferflächen mindestens 44 px, die der Fahrt mindestens 64 px.
- Geht eine Tafel unten weiter, zeigt es ein kleiner Pfeil.
- Mehrere Verluste kurz hintereinander werden zu einer Summe, statt sich zu überlagern.
- Zustände: Ruhe, Fokus (3 px Gurtrot mit Abstand), gedrückt (Schild sinkt 3 px ein), gesperrt (matt, Grund als Text).
- **Reduzierte Bewegung:** kein Wackeln, keine Zooms, halbes Wanken, Schilder blenden statt zu springen.

## Bewegung und Humor (fest)

Jeder Gag hat vier Teile: Absicht (0,2 s), Erwartung (0,3 s bis 0,6 s), Folge, Nachhall (0,4 s bis 1,0 s). Die Eingabe läuft währenddessen weiter.

- Aufprallstauchung: Figuren auf 70 % Höhe, Rückfederung mit einem Überschwinger. Fahrzeugaufbau bis 6 %.
- Kleine Rempler bleiben klein. Die grösste Pose gehört Volltreffer, Überschlag und perfekter Flucht.
- Ein Auslöser hat mindestens drei Varianten und eine Abklingzeit von 6 s.
- **Grenze:** Ein Gag fliegt raus, wenn er Fahrbahn, Kurvenausgang oder Lenkgefühl verdeckt.
- **Verworfen nach der Recherche:** absichtlich schwammige Steuerung als Witzquelle. Sie macht aus dem Fehler des Spielers einen Fehler des Spiels.

**Prüffrage:** Lacht jemand, der allein spielt, alles richtig macht und den Ton ausgeschaltet hat?

## Karten (fest)

**Small Town Savings** ist weich und offen: Hügel aus Altrosa und Grün, Nadelbäume, Maisfeld, Holzbrücke, Mühle. Die Bank steht oben, der Pickup unten, dazwischen sieht man die ganze Rinne auf einen Blick.

**Downtown** ist eng und schräg: kissenrunde Häuser, die sich zur Strasse neigen, in Rot, Pflaume, Türkis und Creme, mit gestreiften Markisen und Läden, die ihren Beruf ebenso ernst nehmen («Uhren, ungefähr»). Das Gold kommt von einer Hochbank über die Parkhausrampen oder durch einen Waschsalon.

**Das Versteck** ist ein Hof, der bewohnt aussieht: Wäscheleine mit Warnwesten, Feuerstelle, Sofa, Milchkannen. Der Tresor ist viel zu gross. Das Ersparte darin steht als ordentlich gestapelte Münzsäulen, eine je 300 $. Ein Dollar ist eine einzelne Münze in der Mitte.

**Spuren der Crew** ziehen sich durch alle drei Orte. Die Biber haben ihre eigene Fluchtstrecke gesichert: angenagte Bäume mit Lattenverband und Gurt, Felsen am Zurrgurt, geschiente Masten, handgemalte Tafeln, geflickte Zäune hinter alten Bremsspuren. Jede Spur hat eine Ursache, die man im Spiel selbst auslösen kann, und jede ist so fest, wie sie aussieht.

**Was fest aussieht, ist fest.** Bäume, Büsche, Mais, Felsen und Strassenmöbel haben einen Körper in ihrer sichtbaren Grösse. Büsche und Mais geben nach und bremsen, Stämme nicht. Auf jeder vorgesehenen Strecke bleibt die Fahrbahn frei. Strassen sind eine geschlossene Fläche, und das Bild zeigt genau die Dreiecke, auf denen der Wagen rollt.

## Drei Signaturszenen (fest)

Alle drei entstehen aus vorhandenen Regeln, laufen ohne Ton und nehmen nie die Steuerung weg.

1. **Anschnallen.** Eine Schnalle, grösser als der Biber, rastet über Crew und Ladung ein.
2. **Wäsche im Wind.** In scharfen Kurven hängt der Kollege waagrecht am Haltegriff, nur noch an den Zähnen.
3. **Abnahme.** Ein Biber hakt auf dem Klemmbrett zufrieden ab, während hinter ihm die Rinne bricht.

## Bestätigte Änderungen

Jede Zeile wurde bei gleicher Kamera, Ladung und Eingabe verglichen. «Beleg» nennt den Prüfzustand (`?test=…`) oder das Werkzeug.

| Änderung | Grund | Beleg |
|---|---|---|
| **Ladeklappe** an Pickup mit Bordwänden und Van | Mit höheren Wänden prallte das Gold ab, und jede Probemünze verfehlte. Die Klappe senkt die Ladeseite und schliesst beim Einsteigen. | `wandhof`, `vanstrom`, `tests/laden.test.ts` |
| **Biberschwanz** steht aufrecht und trägt ein Rautenmuster (abgelöst: der Schuppenschwanz der Skulptur liegt lang nach hinten) | Von hinten las er sich als Schatten. Seither ist die Silhouette auch klein als Biber erkennbar. | `hof`, Kleinansicht 160 × 100 |
| **Hof** mit Wäsche, Feuer, Sofa und Gerümpel | Das Versteck wirkte steril, gegen die Vorgabe des Auftraggebers. | Start mit Spielstand |
| **Beute oben links auf Touch** | Die Anzeige lag unter Gas und Bremse. | `flaechen.mjs 390 844 touch`, `844 390 touch` |
| **Fernmodelle** ab der Distanz, auf der das Raster unter wenige Bildpunkte fällt | Weniger Dreiecke ohne sichtbaren Wechsel. Sparsame Qualität: Hof 1,05 statt 1,25 Millionen, Hauptstrasse 1,25 statt 1,54. | `landstrasse`, `mais`, `haupt` |
| **Endkamera** mit freier Sicht | Ein Torpfosten verdeckte den Wagen beim wichtigsten Moment. | `ziel`, `stadtziel`, quer und hoch |
| **Zwei Biber in jeder Versteck-Szene** | Requisiten allein sind kein Gag. Erwartung und Reaktion brauchen Figuren. | `docs/bilder/versteck-perfekt.jpg`, `versteck-dollar.jpg` |
| **Durchsichtiges Glas** | Die letzte Münze verschwand in einer blauen Dose. | wie oben |
| **Raumcode** dauerhaft im Crew-Schild, bis die Fahrt beginnt | Der Code blitzte nur kurz auf. Wer jemanden einladen wollte, fand ihn nicht. | Vier Fenster im selben Raum: 1000 × 600, 390 × 780, 844 × 390, 660 × 640 |
| **Crew-Schild auf Touch** kompakt links unter der Beute, während der Fahrt nur bei Ausfällen | Rechts deckte es die Tasten für Münze und Bretter zu. | wie oben, 0 Überlappungen |
| **Handbremse** wirkt beim Losfahren erst nach neuem Drücken | Eine beim Einsteigen gehaltene Taste zog sie an. | `tools/pruefung/eingabe.mjs` |
| **Münzen als feste Scheiben** auf der Ladefläche: Haft- und Gleitreibung je Zelle, einzelne Starrkörper obenauf | Die Ladung schwappte wie Wasser und lag als glatte Decke. Jetzt rutscht nur die obere Schicht, und zwischen den Scheiben bleiben Lücken. | `tests/ladung.test.ts`, `docs/bilder/vergleich-ladung.jpg`, `tools/pruefung/ladung.mjs` |
| **Gerillter Rand** in drei Detailstufen | Auf Spieldistanz sahen Münzen aus wie gelbe Bohnen. | `modelle.mjs`, `docs/bilder/vergleich-ladung.jpg` |
| **Feste Umgebung** in sichtbarer Grösse, ein Anstoss zählt einmal | Man fuhr durch Bäume, Büsche und Felder. | `tests/koerper.test.ts` |
| **Geschlossenes Strassennetz** mit gerundeten Knoten, Gelände läuft als Böschung aus | Strassen endeten mit geraden Kanten, Erde stand durch den Belag. | `tools/pruefung/strassen.ts`, `tests/koerper.test.ts` |
| **Werkzeug an Schlaufe, Hand oder Halter** | Die Schaufel schwebte neben dem Rücken. | `figuren.mjs`, `docs/bilder/vergleich-werkzeug.jpg` |
| **Vier Staturen und Gangarten** | Die Biber unterschieden sich nur in der Farbe. | `figuren.mjs ruhe film:gang` |
| **Spuren der Crew, Fassaden mit Putz und Ziegeln, geschichtete Felsen, Halme** | Die Welt war austauschbar. Jetzt erklärt sie, wer hier unterwegs ist. | `landstrasse`, `muehle`, `haupt`, `docs/bilder/vergleich-welt.jpg` |
| **Richtungstafel warnt vor zu engen Kurven** | Die Kurve kam überladen ohne Ankündigung (Prinzip 3). | `landstrasse`, `eingabe.mjs` |
| **Fluchtpläne, Regal, kleinere Fahranzeigen** | Tafeln wirkten wie ein Dashboard, Tempo und Beute verdeckten Strasse. | `flaechen.mjs` bei 1440 × 900, 390 × 844 und 844 × 390 |
| **Endkamera beachtet Pfosten, Felsen, Böschung und das ganze Tor**, im ruhenden Schlussbild scheint das Tor durch | Die Abrechnung hing vor einem Mast, eine Laterne oder der Torbalken lag vor der Linse. | `ziel`, `stadtziel`: 16 Einfahrten quer, 8 hochkant |
| **Haufen mit Kuppe** statt ebener Decke, voll beladen über Bordhöhe | In der Konzeptansicht türmt sich das Gold, im Spiel lag es flach. Überladen war am Wagen nicht zu sehen. Fahrwerte unverändert: normal 0 $, überladen 480 $ Verlust in der Prüfkurve. | `bruecke30`, `unfall4`, `tools/fahrwerte.ts` |
| **Münzhaufen auf der Strasse** aus echtem Fallen, dem Hang angepasst | Die alten Haufen waren regelmässig gestapelt und schwebten am Hang. | `tools/haufen.ts` |
| **Rillen auch im Goldstrom** vor der Kamera | Auf der Rinne waren die Münzen glatt, auf der Ladefläche gerillt. | `strom4`, `ladung.mjs laden` |
| **Fernmodelle behalten Material, Schrift und dünne Teile** | Beim Zusammenfassen wurden Materialnummern gemittelt: Putz wurde in der Ferne zu Ziegel, Schilder unleserlich, Laternen verloren den Mast. Jetzt sehen alle Stufen gleich aus, mit halb so vielen Dreiecken. | `tests/modelle.test.ts`, `haupt` und `stadt` mit `q=0` |
| **Wiese am Hang der Hochbank** mit Felsrand | Dort lagen Gehwegplatten im Hang und ein grünes Rechteck. | `stadt`, `rampen` |
| **Gelände fällt neben Strassen gleichmässig ab** | Neben der Hauptstrasse stand eine Stufe von 1,3 m, zu Fuss kam man nicht zur Rinne. | `tests/koerper.test.ts` |
| **Leitungen und Masten** lösen sich auf, wenn sie vor dem Wagen stehen | Eine Stromleitung lief quer durch das Bild. | `unfall4` |
| **Zurück auf die Strasse** samt Ladung, wenn der Wagen im Graben steht, auf Touch als Taste | Im Bachbett kam man nicht mehr heraus, und auf dem Handy fehlte die Taste ganz. | `tests/koerper.test.ts`, `eingabe.mjs` |
| **Kamera taucht unter die Brücke** | Unter der Brücke verdeckte das Deck den Wagen. | `bruecke`, Wagen im Bachbett |
| **Beutezahl bleibt im Schild** | 30'000 $ ragte auf dem Handy über den Rand. | `flaechen.mjs` prüft jetzt jede Zahl |
| **Alle Modelle neu gebaut** | Die alten Formen hatten überall dieselbe weiche Rundung und dieselben Flecken. Ohne Farbe war kaum zu erkennen, woraus etwas besteht. | `docs/bilder/umbau-*.jpg`, je Vorher, Nachher und ohne Farbe bei gleicher Kamera; Prüfstand `schau.mjs` |
| **Biber aus der Skulptur des Auftraggebers** | Die bisherigen Figuren unterschieden sich vor allem in Farbe und Beiwerk. Die Skulptur bringt Hände, Backenfell, Weste und Helm mit, die auch ohne Farbe stimmen. | `umbau-biber.jpg`, `umbau-biberr.jpg`, `figuren.mjs ruhe ruecken gang graben schaufel kelle surfen leerlauf stimmung` |
| **Fäuste greifen, Lider schliessen über den Augapfel** | Werkzeug hing neben der Hand, das Lid war eine Scheibe vor dem Auge. | `figuren.mjs graben kelle leerlauf` |
| **Heck des Pickups mit eigener Geschichte** | Es ist während der Fahrt die grösste Fläche im Bild und war ein leeres Schild. | `umbau-pickup.jpg`, `landstrasse` |
| **Faserkoordinaten und Abrieb je Bauteil** statt Rauschen über das ganze Modell | Holz, Lack und Putz trugen dieselben Flecken in verschiedenen Farben. | `umbau-nah.jpg` |
| **Bretter mit richtig gedrehten Flächen** | Rinnen und Brücken waren umgestülpt und sahen wie Tröge aus. | `tools/pruefung/huellen.ts`, 0 von 34'190 Hüllen |
| **Keine offenen Rückseiten** | Durch Radkästen, Vorhänge und Rohre sah man ins Leere. | `tools/pruefung/rueckseiten.ts`, 14 Richtungen je Modell |
| **Gold nur mit gebackener Prägung** | Der Abrieb aus der Krümmung machte je Dreieck blasse Flecken auf den Münzen, später auch auf den Westen. | `strom4`, `umbau-ding.jpg` |
| **Schild am Tor flach unter dem Balken** | Das neu gebaute Schild war doppelt so hoch wie das alte und stand am Ziel vor Wagen und Beute. | Clip `flucht`, `ablauf-flucht.jpg` |
| **Text in dunklerem Rot** `#B02818` | Kontrast 3,9 : 1 war für kleine Schrift zu wenig, jetzt mindestens 4,6 : 1. | Kontrastmessung über 89 Texte |

**Farbsehschwäche und Graustufen:** `strom`, `bruecke30` und `sperre` wurden in simulierter Rot-, Grün- und Blaublindheit sowie in Grau angesehen. Gold bleibt über Glanz und Münzkanten lesbar, verzurrtes Geld über die Webung, freier Platz über Streifen und Helligkeit.

## Zwei Prüfszenen

1. **Brückenkurve.** 30'000 $ an Bord, 6'000 $ am Gurt, 54 km/h, Geländer weg, Blick wie in der Konzeptansicht; dazu die halbe Sekunde nach dem seitlichen Kontakt mit dem Pfosten. Bleiben Kurvenausgang, Pfosten und Goldhaufen im Bild?
2. **Generalprobe.** Die Probemünze fährt durch die Bretterkurve, der Biber hält das Klemmbrett hoch, das Tresortor wölbt sich. Danach drückt die Goldwelle gegen dieselbe Stelle. Sind Quelle, Engstelle und Ladefläche auf einen Blick erkennbar?

## Noch offen (klärt erst das Spielen mit Menschen)

- Ob der Kollege am Haltegriff nach der zehnten Kurve noch lustig ist
- Ob die Gags ohne Ton bei Leuten zünden, die das Spiel nicht kennen
- Wie sich Kamera, Wanken und Lenkung über eine halbe Stunde anfühlen
- Bildrate und Wirkung der Fernmodelle auf echten Grafikkarten und Handys

**Bekannte Schwächen der Modelle**

- Laubkronen wirken aus nächster Nähe kantig, die einzelnen Blätter sind flache Flächen.
- Die Bohlen am Rand der Mühlenbrücke liegen ohne sichtbare Stützen auf.
- Bei weit gehobenen Armen sieht man aus der Nähe den Ansatz des Ärmellochs. In der Spielkamera fällt es nicht auf.
- Die Biberskulptur kam aus einem KI-Werkzeug (Meshy). Vor einer Veröffentlichung gehören Lizenz und Offenlegung geklärt.
