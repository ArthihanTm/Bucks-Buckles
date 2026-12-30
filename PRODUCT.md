# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Vorgesehen laut Auftrag: TypeScript, Vite und Three.js, dazu eine geeignete Physikbibliothek wie Rapier. Eine Abweichung braucht einen kurzen Vergleich am realen Spielproblem. Nach der Designfreigabe so festgelegt; Begründung in README.md.

## Users

**Solo, will sofort loslegen.** Eine Person öffnet das Spiel am Desktop, baut nach wenigen Sekunden an der ersten Rinne und will ihre Route von Lauf zu Lauf verbessern. Sie erwartet eine präzise Steuerung, einen kostenlosen Neuversuch und einen Grund für die nächste Runde.

**Crew von zwei bis vier Personen.** Eine Gruppe trifft sich in einem privaten Raum, spielt kurze Runden, verfolgt einen Plan, improvisiert beim ersten Leck und entkommt gemeinsam in einem Fahrzeug. Sie will hinterher eine Geschichte zu erzählen haben. Kein Sitz ist ein Zuschauerplatz.

## Product Purpose

Vier Biber rauben Banken aus, um ihr trockengelegtes Tal zurückzukaufen. Die Spieler bestimmen den Weg des Geldes zweimal: Zuerst bauen sie ihm eine Rinne zum Fahrzeug, dann fahren sie es selbst über eine Strecke nach Hause, die sie beim Bauen verändert haben.

Das Spiel ist gelungen, wenn ein Zuschauer in wenigen Sekunden versteht, warum die Biber eben noch reich waren, und der Spieler weiss, welche Kurve er beim nächsten Mal anders fährt.

**Leitsatz:** Steal the cash. Survive the ride.

## Positioning

Die Beute ist selbst das Problem. Eine Probemünze prüft die Route, die Goldwelle belastet dieselben Bretter, die Ladung verändert das Fahrverhalten, und das Brett, das die Rinne gerettet hat, fehlt später als Geländer in der Kurve.

## Operating Context

Ein Lauf: Vorbereiten, Probemünze, Überfall, freiwilliger zweiter Tresor, Beladen, Anschnallen, Fahren, Verfolgung, Abrechnung, Ausbau, nächster Überfall. Zielwert für den ersten vollständigen Überfall: drei bis fünf Minuten (Modellwert, noch nicht gemessen).

## Capabilities and Constraints

**Umfang der ersten Fassung**

- Zwei vollständige Karten: *Small Town Savings* und *Downtown*, je mit zwei Geldwegen, zwei Fluchtrouten, einer bleibenden Folge der Vorbereitung und einem eigenen Fahrkonflikt
- Solo ohne Internetverbindung, danach privater Online-Koop für zwei bis vier Personen mit gemeinsamem Fahrzeug, lokal startbar und mit mehreren Clients prüfbar
- Desktop-Browser mit Tastatur und Maus zuerst; Gamepad und Touch von Anfang an mitgeplant und auf beiden Karten umgesetzt
- Third Person zu Fuss und am Steuer
- Verstecke, fünf Käufe, dauerhafte Spielstände, getrennte Kasse für Solo und Crew

**Feste Regeln**

- Jede Karte verlangt eine selbst gefahrene Flucht. Ausgezahlt wird erst in der Einfahrt des Verstecks.
- Jeder eigenständige Zusammenstoss kostet Geld, solange lose Ladung an Bord ist.
- Jeder Dollar hat zu jedem Zeitpunkt genau einen Ort. Alle Beträge sind fiktive, ganzzahlige Spieldollar.
- Die Grundstrecken sind mit dem Startfahrzeug und ohne Koop-Aktionen verlustfrei fahrbar.

**Nicht enthalten:** Steamworks, öffentlicher Serverbetrieb, Store-Veröffentlichung, weitere Karten (*Lucky Strip*, *Frozen Assets*, *Offshore Account*, *Sky High*, *The Gold Reserve* bleiben Ausblick).

**Entschieden:** visuelle Richtung D, Soft Criminals (siehe `DESIGN.md`). Geldwerte, Zeiten und Schwellen sind Startwerte zum Testen.

## Brand Commitments

- Titel *Bucks & Buckles*, Kartennamen und Leitsatz bleiben englisch. Benutzeroberfläche und Berichte sind deutsch.
- Maximal goofy: Die Biber nehmen ihren Beruf unfassbar ernst, alles Sichtbare stellt ihre Qualifikation infrage.
- Vier Temperamente bei gleichen Fähigkeiten: der Profi mit den winzigen Handschuhen, der nervöse Klatscher, der Unerschütterliche, der Schwanz-Abdichter.
- Eigene Figuren, Fahrzeuge, Geräusche und Quieksprache. Nichts wird aus anderen Spielen übernommen.

## Evidence on Hand

Beide Karten sind solo und im Koop spielbar. Szenen, Clips, Messwerte und offene Punkte stehen in `README.md`, bestätigte Gestaltungsentscheide in `DESIGN.md`, Recherchebelege in `design/RESEARCH.md`. Alle Modelle und Geräusche sind eigene.

Unbestätigt sind die Wirkung des Humors, das Fahrgefühl und der Schwierigkeitsgrad bei Menschen, Bildraten auf echten Grafikkarten und Koop über das Internet. Es gibt keine Spielerstimmen, und es werden keine erfunden.

## Product Principles

1. Fahrzeugkontrolle, Goldfluss und erkennbare Folgen kommen vor Inhaltsmenge.
2. Die Biber sind schlechte Verbrecher, die Steuerung ist präzise.
3. Ein Fehler lehrt etwas und kostet nie mehr als den laufenden Einsatz.
4. Vorbereitung hat sichtbare Folgen auf der Flucht.
5. Solo ist vollständig, Koop gibt jedem eine eigene Aufgabe.

## Accessibility & Inclusion

- Anpassbare Tastenbelegung und Empfindlichkeit, zuschaltbare Lenkhilfe
- Reduzierte Bewegung ohne Kamerawackeln, abrupte Zooms und starke Neigung
- Touchziele mindestens 44 × 44 CSS-Pixel, sichere Bildschirmränder
- Lesbar bei Farbsehschwäche und in Graustufen; stumm vollständig verständlich
- Effekte und Stimmen getrennt regelbar
