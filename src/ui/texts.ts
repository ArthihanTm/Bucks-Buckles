import type { Result } from '../sim/types';
export const money = (n: number) => `${Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, "'")}\u00a0$`; // geschütztes Leerzeichen: das $ bleibt bei der Zahl
export const secs = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
/** Ursache eines Verlusts: Name für die Anzeige und trockener Kommentar für die Abrechnung */
const CAUSE: [RegExp, string, string[]][] = [
  [/^kurve$/, 'Zu schnell in der Kurve', ['Das Gold wollte geradeaus. Es hatte seine Gründe.', 'Die Kurve verlangt keine Spende. Sie nimmt sie trotzdem.', 'Fliehkraft ist auch eine Kraft. Sie arbeitet für die Bank.']],
  [/^sprung$/, 'Harte Landung', ['Der Pickup kann nicht fliegen. Das Geld schon.', 'Unten kam das Auto an, oben blieb der Betrag.']],
  [/^dach$/, 'Überschlag', ['Auf dem Dach sieht die Ladefläche kleiner aus.', 'Kopfüber lädt es sich schlecht. Kopfüber entlädt es sich hervorragend.']],
  [/^gelaender|^bruestung/, 'Brückengeländer', ['Das Geländer ist jetzt schuldenfrei.', 'Das Geländer war dagegen.']],
  [/^leitplanke/, 'Leitplanke', ['Die Leitplanke ist jetzt schuldenfrei.', 'Die Leitplanke hat nachgegeben. Wir auch.']],
  [/^warnpfosten/, 'Warnpfosten', ['Der Pfosten ist rot-weiss gestreift, damit man ihn sieht.', 'Der Warnpfosten hat gewarnt.']],
  [/^ballen/, 'Heuballen', ['Der Heuballen hat jetzt eine Altersvorsorge.', 'Heu ist weich. Das Konto nicht.']],
  [/^karren/, 'Heukarren', ['Der Karren stand seit 1974 dort.', 'Der Karren hatte Vortritt. Er hatte auch Zeit.']],
  [/^holzstoss/, 'Holzstoss', ['Gutes Holz. Teures Holz.', 'Ein Biber fährt in einen Holzstoss. Fachlich verständlich.']],
  [/^milchkannen/, 'Milchkannen', ['Die Milch war gratis, die Kannen nicht.', 'Drei Kannen, null Skrupel.']],
  [/^streife/, 'Streifenwagen', ['Der Streifenwagen nimmt jetzt Barzahlung.', 'Auch eine Art, Steuern zu zahlen.']],
  [/^parkauto/, 'Geparktes Auto', ['Es stand. Es stand schon lange. Trotzdem erwischt.', 'Beim Parkieren zahlt man normalerweise am Automaten.']],
  [/kegel/, 'Leitkegel', ['Der Kegel hat sich nicht gewehrt. Er hat abgerechnet.', 'Orange, weiss gestreift, übersehen.']],
  [/^auto/, 'Gegenverkehr', ['Das andere Auto war zuerst da. Und auf seiner Seite.', 'Der Gegenverkehr dankt für den Zustupf.']],
  [/^maisfeld/, 'Maisfeld', ['Der Mais stand in Reihen. Die Reihen stehen noch.', 'Der Weg war fünf Meter breit. Der Mais beginnt danach.']],
  [/^busch/, 'Busch', ['Der Busch hat nachgegeben. Das Konto auch.', 'Von weitem sah er weicher aus.']],
  [/^felsgurt/, 'Gesicherter Fels', ['Der Fels war gesichert. Wir nicht.', 'Er ist nicht weggerollt. Die Sicherung wirkt.']],
  [/^tafel/, 'Unsere eigene Tafel', ['Das Schild haben wir selbst gemalt. Mit Hinweis.', 'Gelesen hätte genügt.']],
  [/^zaunflick/, 'Geflickter Zaun', ['Wieder dieselbe Stelle.', 'Der Zaun hält jetzt nachweislich zweimal.']],
  [/^spule|^stativ|^pause|^stuetze|^muehlsperre/, 'Eigenes Baumaterial', ['Das war unsere Baustelle. Ordentlich angemeldet.', 'Gurt am Meter, Verlust am Stück.']],
  [/^fels|^stumpf/, 'Fels oder Stumpf', ['Der Stein liegt da seit der Eiszeit. Er hatte Vortritt.', 'Ein Stumpf ist ein Baum, der schon einmal verloren hat. Heute nicht.']],
  [/^boot|^maskottchen|^rohrkopf|^vogelscheuche/, 'Sehenswürdigkeit', ['Besichtigung aus nächster Nähe. Eintritt bezahlt.', 'Die Sehenswürdigkeit bleibt. Das Geld geht.']],
  [/^kran|^ordner|^schlauch|^sitzbank|^kuebel|^parkuhr/, 'Stadtmobiliar', ['Die Stadt hat es hingestellt. Mitten in den Weg, wie immer.', 'Es war auf jedem Plan eingezeichnet.']],
  [/^baum|^laterne|^mast|^ampel|^tor-/, 'Etwas, das fest im Boden steht', ['Ein Biber sollte wissen, wo Bäume stehen.', 'Es bewegt sich nicht. Das war der Plan.']],
  [/^schranke|^sperre-\d$/, 'Strassensperre', ['Die Sperre hat gesperrt.', 'Die Umleitung war ausgeschildert.']],
  [/^schild/, 'Drehendes Werbeschild', ['Das Schild dreht sich immer gleich schnell. Immer.', 'Werbung kostet.']],
  [/^mauer|^stuetzmauer|silo$|^werkstatt|^tresor|^haus|^parkhaus|^wasch|^bank|^silo|^muehle|^mill/, 'Hauswand', ['Die Wand hat jetzt eine Kasse.', 'Das Haus stand gestern auch schon da.']],
  [/^einkaufswagen|^zaun|^blechtonne|^tonne|^muell|^hydrant|^kiste|^palette|^briefkasten|^bauzaun|^rohr|^geruest|^container/, 'Strassenmöbel', ['Die Gemeinde dankt für das neue Mobiliar.', 'Es war angeschraubt. Bis eben.']],
];
export const cause = (id: string) => { const c = CAUSE.find((x) => x[0].test(id)); return c ? { name: c[1], lines: c[2] } : { name: 'Ein Hindernis', lines: ['Es stand dort. Jetzt steht es dort mit Geld.'] }; };
const pick = <T>(l: T[], n: number) => l[Math.abs(n) % l.length];
export function verdict(r: Result): { title: string; line: string } {
  const n = r.seconds + r.paid + r.hits;
  if (r.kind === 'busted') return { title: 'Festgenommen', line: pick(['Der Streifenwagen hat jetzt ein Alibi und eine Ladung Gold.', 'Der Prokurist prüft, ob die Handschellen steuerlich absetzbar sind.', 'Fünf Sekunden stehen bleiben reicht. Neuer Versuch, gleicher Plan.'], n) };
  if (r.kind === 'quit') return { title: 'Abgebrochen', line: 'Kein Eintrag. Offiziell waren wir nie hier.' };
  if (r.kind === 'empty' && !r.loaded) return { title: 'Nichts an Bord', line: pick(['Der Hang ist jetzt reich. Wir nicht.', 'Die Rinne war fast fertig. Das Geld war schneller.'], n) };
  if (r.kind === 'empty') return { title: 'Leer angekommen', line: 'Ankunft pünktlich, Ladung unterwegs. Die Strasse ist jetzt vermögend.' };
  if (r.paid === 1) return { title: 'Ein Dollar gerettet', line: 'Bitte nicht falten.' };
  if (r.clean) return { title: 'Kein Dollar verloren', line: pick(['Der Prokurist hat gelächelt. Es gibt keine Zeugen.', 'Sauber gefahren. Die Urkunde hängt schief, aber sie hängt.'], n) };
  if (r.paid < r.loaded * 0.4) return { title: 'Angekommen. Mehrheitlich.', line: pick(cause(r.worstBy).lines, n) };
  return { title: 'Geschafft', line: pick(cause(r.worstBy).lines, n) };
}
export const TEMPER = [
  { name: 'Prokurist', about: 'Gelbe Gummihandschuhe, eine Nummer zu klein. Steht sehr gerade.' }, { name: 'Klatscher', about: 'Klatscht, wenn es läuft. Klatscht auch, wenn nicht.' },
  { name: 'Gleichmut', about: 'Bleibt ruhig. Auch kopfüber.' }, { name: 'Pfropf', about: 'Hält jedes Problem mit dem Schwanz zu.' },
];
export const TOOLNAME = { rinne: 'Rinne', wand: 'Wand', schaufel: 'Schaufel', zaehne: 'Zähne' } as const;
