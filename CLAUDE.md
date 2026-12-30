# Bucks & Buckles

Lies vor jeder visuellen Änderung PRODUCT.md und DESIGN.md. Beachte die freigegebene Richtung. Öffne die relevanten Referenzen und, sobald sie vorliegt, die bisher beste Spielaufnahme. Prüfe die Änderung bei gleicher Kamera, Ladung und Eingabe. Halte bestätigte Änderungen mit Grund und Beleg in DESIGN.md fest. Wiederhole bei Änderungen am Fahrverhalten die Fahrt leer, normal beladen und überladen.

## Befehle

- `npm run dev` (Anschluss 5173), für Koop zusätzlich `npm run server` (8787). `npm run build`, `npm test`, `npm run typecheck`.
- Nachstellbare Szenen: `http://localhost:5173/?test=<name>`, Liste in `src/game/states.ts`. `&q=0..2` Bildqualität, `&calm=1` reduzierte Bewegung.
- Nach Änderungen am Fahrverhalten `npx tsx tools/fahrwerte.ts`, am Geldfluss `npx tsx tools/ertrag.ts`, an der Anzeige `node tools/pruefung/flaechen.mjs <breite> <höhe> [touch]`, an Eingaben `node tools/pruefung/eingabe.mjs`.
- Modelle: `python tools/blender/bauen.py [crew cars welt stadt]` (Paket `bpy`). Danach `npx tsx tools/pruefung/huellen.ts`, `npx tsx tools/pruefung/rueckseiten.ts` und ansehen mit `node tools/pruefung/schau.mjs <bild.jpg> <spalten> <modell[:ansicht[:ton]] …>`, auch ohne Farbe (`ton`).
- Bisher beste Spielaufnahmen: `docs/bilder/`, neue Clips mit `node tools/pruefung/clip.mjs`.

## Regeln im Code

- `src/sim` kennt weder Bildschirm noch Ton und läuft auch auf dem Server. Jeder Geldfluss geht über `Ledger`, jeder Dollar hat genau einen Ort.
- Modelle entstehen aus `tools/blender/*.py`, nicht von Hand in `public/models`.
- Texte deutsch mit «ss», Titel, Kartennamen und Leitsatz englisch.
