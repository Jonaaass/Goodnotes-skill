# .goodnotes-Format (Goodnotes 6) – Rückwärts-Analyse

ZIP mit: `schema.pb`, `document.info.pb` (leer), `index.events.pb` (Event-Log), `index.notes.pb`, `index.search.pb`, `index.attachments.pb`, `thumbnail.jpg`, `notes/<id>`, `search/<id>`, `attachments/<id>`.
Alle `*.pb` außer `search/*` sind Folgen von (varint-Länge, Protobuf-Nachricht).

## Seitenmodell (Events)
- Seite = Event-Typ **54** (Feld 54 der äußeren Nachricht): `[2]` Seiten-ID P, `[3]{1: Vorlagen-ID (Typ-2-Eintrag), 2: Uhr}`, `[4]{1: Sortierschlüssel (String, ASCII-aufsteigend = Seitenreihenfolge), 2: Uhr}`, `[10]` Zeitstempel f64 ms, `[11]` Event-UUID, `[13]` const 8360439705494331624, `[14]` Zähler, `[15]` 24, `[17]` Hintergrundfarbe.
- Strichdatei einer Seite: `notes/<P mit letzter Hexziffer +1>`; dazu Event-Typ **102** `[1]=Notiz-ID`, `[16]=Dokument-ID`.
- Typ 2 = Seitenvorlage (Größe 1091.3467 × 1543.465 Einheiten, 1 pt = 1.8333 Einheiten), Typ 6 = Anhang (Vorlagen-PDF), Typ 10 = zuletzt gezeigte Seite, 104/105 = Aktivitäts-Events (für neue Seiten nicht nötig).
- Neue Seiten: Typ 54 + Typ 102 anhängen, in `index.notes.pb`/`index.search.pb` Einträge `{1: id, 2: 'notes/id' bzw. 'search/id'}` ergänzen, Strichdatei schreiben, `search/<id>` = `04 10 01 1a 00` (leer). Funktioniert.

## Strich (notes/<id>)
Je Strich zwei Nachrichten: Kopf `{1: UUID, 2:{1:2, 2:u32 R}, 8: const, 9: Zähler, 14: 5381, 16: 24}` und Strich `[7]{1: UUID, 2: Blob, 4: Farbe{1..4 f32 RGBA}, 6: leer, 7:{1:{1: z-Index, 2: u32}}, 9: leer, 15: wie Kopf[2], 20: leer, 21: 24}`.
Blob = `bv41` + unkomprimiert u32 + komprimiert u32 + LZ4-Block (`lz4.block`, store_size=False) + `bv4$`. Entpackt: `tpl\0` + Gesamtlänge u32 + Schema-String `vuA(v)A(S(uu))A(S(uuuu))vA(f)\0` + Daten:
`02 00 | Breite f32 | N u32 | 00 00 | N×(01 00) | 00 00 | P0 (x,y f32) | k u32 | k×(Kontrollpunkt, Endpunkt f32-Paare) | 01 00 00 00 | 00 00`, N = k+1. Kurve = quadratische Béziers; Endpunkt i = Mittelpunkt der Kontrollpunkte i und i+1. Leere Striche (Länge 24, Breite 0) gibt es auch.

## Suchdatei (search/<id>, aus Mitschrift lesbar)
Einzelne Protobuf-Nachricht: `[5]` Seiten-ID, `[6]` wiederholt = erkanntes Wort: `[1]` Rahmen, `[3]` Kandidaten (erster = bester), `[7]` je Strich `{1: Strich-UUID, ...}`. Damit lassen sich Wörter ihren Strichen zuordnen.

## Mitschrift als Schriftquelle (Erfahrung)
Wort → Striche → Buchstaben nach x-Überlappung gruppieren, nur Wörter, bei denen Gruppenzahl = Buchstabenzahl; pro Wort auf x-Höhe normieren; Ausreißer per Chamfer-Abstand zur Vorlage-Form filtern. Ergebnis: ~330 Wörter/1650 Zeichen aus einer langen Mitschrift, aber ineinanderlaufende Buchstaben werden oft falsch geschnitten (k, h, g, c besonders) und die Abstände wirken unruhig. Ziffern, viele Großbuchstaben und Satzzeichen fehlen. Nur als Ergänzung brauchbar.

## Importiertes PDF-Blatt (Typ 6 + Typ 2), Vergleich mit der Karo-Vorlage
- Typ 6 (Anhang): `[1]` Anhang-ID, `[6]{1: Anhang-ID, 2: Datei-ID (Pfad attachments/<Datei-ID>), 5: Dateigröße, 6: Dokument-ID, 12:{1,1}}`. `index.attachments.pb`-Eintrag `{1: Anhang-ID, 2: 'attachments/<Datei-ID>'}`; `search/<Anhang-ID>` = Text-Suchindex des PDFs (leer = `04 10 01 1a 00`).
- Typ 2 (Seitenvorlage) eines importierten Blatts: `[1]` Vorlagen-ID, `[2]{1: Dokument-ID, 2: Vorlagen-ID, 4: Anhang-ID, 5: 1, 8:{1: Breite f32, 2: Höhe f32}, 11: Event-UUID, + Uhren}`. Keine Felder 6, 7, 9, 12(f64), 13, 18. Die Karo-Vorlage hat dagegen `9: '<UUID>_a4_1_2 - White'`, 6, 7, 12, 13, 18 und `4` = Datei-ID = Anhang-ID: daran erkennt Goodnotes die eingebaute Vorlage und ignoriert den Anhang.
- IDs importierter Blätter sehen wie UUID-v5 aus (Anhang, Vorlage, Seite); es genügen frische gültige UUIDs. Das Typ-54-Seiten-Event zeigt per `[3]{1: Vorlagen-ID}` auf die Vorlage; Typ 105 `[3]` verweist auf den Anhang.
- Im Skript `write_arbeitsblatt.py`: Seiten-/Notiz-IDs kommen aus `write_goodnotes_multi` (Zufallsstrom seed), Anhang-/Datei-IDs aus einem anderen Zufallsstrom (sonst Kollision).
