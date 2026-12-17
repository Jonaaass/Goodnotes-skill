---
name: "goodnotes"
description: Schreibt Inhalte aus dem Chat in der Handschrift des Nutzers als .goodnotes-Datei mit echten, bearbeitbaren Strichen (Karo-A4 oder direkt auf einem Arbeitsblatt-PDF) oder als Vektor-PDF; fragt vorher nach Hintergrund und Format.
---

# Goodnotes – Inhalte in meiner Handschrift

Ausgabe in der Handschrift des Nutzers, in echter DIN-A4-Größe, scharf (nie Pixelbilder):
- **`.goodnotes`** (bevorzugt): Goodnotes-6-Dokument, die Schrift besteht aus **echten Pencil-Strichen** (auswählen, verschieben, radieren). Mehrere Karoseiten. Vom Nutzer in Goodnotes getestet: öffnet sich, mehrseitig, Striche bearbeitbar.
- **PDF** (Rückfall/Druck): Vektorpfade, Karo 5 mm.

## 0. Vorher immer nachfragen (AskUserQuestion, bevor etwas gebaut wird)

Vor jedem Auftrag kurz fragen, was der Nutzer will – außer die Nachricht beantwortet es schon eindeutig (dann nicht doppelt fragen):
1. **Hintergrund:** Karo-Blatt (leere Karoseiten, Standard) / **direkt auf das Arbeitsblatt** (mitgeschickte PDF als Hintergrund, Antworten in die Felder) / andere Vorlage (kariert, liniert, blanko, …).
2. **Ausgabe:** `.goodnotes` (Standard, immer mitliefern) und ob zusätzlich eine PDF gebraucht wird.
3. Bei Arbeitsblättern: Welche Aufgaben/Felder sollen ausgefüllt werden? Bei Aufgaben ohne Feld (z. B. Recherche) nachfragen, wo die Antwort hin soll.
Ein Arbeitsblatt (PDF mit Feldern) ist NIE Karo: ohne Rückfrage nicht auf Karo ausweichen. Ist die Antwort unklar oder der Nutzer nicht da, den wahrscheinlichsten Fall nehmen und im Ergebnis sagen, welcher es war.

## 1. Schriftproben

- **Vorlage:** `assets/Schriftprobe-Vorlage.pdf` (erzeugt mit `python3 scripts/vorlage.py [Seiten=5] [Ausgabe]`). **Seite A: 108 Zeichen** (die alten 87 plus `' * | π ≠ ≈ ≤ ≥ < > · → [ ] { } √ ∞ ∈ & °`, hinten angehängt, alte Bögen bleiben gültig) und **Seite B: 59 Ergänzungszeichen** (`± ÷ ⇒ ⇔ ∫ Σ ∂ ∪ ∩ ∅ ∉ ⊂ ℝ ℕ ℤ ℚ ∀ ∃ ∧ ∨ ¬ ⊥ ∥ ∠ ≡ Δ α β γ δ ε θ λ μ ν ρ σ τ φ ω Ω ∝ ≪ ≫ ∇ Å ‰ η ψ ξ χ Φ Γ Θ Λ Π ~ & "`). Die PDF hat 5 Seiten A und 3 Seiten B (`vorlage.py [A=5] [Ausgabe] [B=3]`); oben rechts zeigen 1 oder 2 Quadrate die Seitenart, `sheet_kind` erkennt sie beim Laden automatisch. Es gibt keine Zeichen `^` und `_` auf dem Bogen: beides ist Markup (siehe unten), Feld 15 × 25 mm mit Grundlinie und hellgrauem Zeichen zum Nachfahren. **Alle 5 Bögen stecken in einer PDF**: Nutzer schreibt in Goodnotes hinein und exportiert das ganze Dokument als eine PDF (jeder Bogen darf anders aussehen). Auf Wunsch mit SendUserFile schicken.
- Kein Rastern oder Ausschneiden von Hand: `load_any` (scripts/glyphcache.py) nimmt PDF (alle Seiten), PNG/JPG oder fertige JSON. Das Raster ist fest, daher saubere Zuordnung auch bei g j p q y. Alte 87-Zeichen-Bögen und neue 108-Zeichen-Bögen lassen sich mischen.
- **Fertig ausgewertet:** `python3 scripts/build_sets.py bogen.pdf [mehr.pdf/png] --out Handschrift-Glyphen.json` wertet die Bögen einmal aus (Konturen + Skelett-Striche) und meldet fehlende Zeichen. Die JSON liegt in Google Drive (`Handschrift-Glyphen.json`). **Immer zuerst danach suchen** (`title contains 'Handschrift-Glyphen'`), laden und mit `--proben` benutzen; nur wenn sie fehlt oder neue Bögen da sind, aus den PDFs neu bauen und wieder hochladen.
- Bögen liegen in Google Drive (Dateien `Schriftprobe-Vorlage-N.pdf`): mit `search_files` (`title contains 'Schriftprobe'`) suchen, mit `download_file_content` laden, mit `pdftoppm` rastern. Fehlen Bögen, mit den vorhandenen weiterarbeiten und sagen, dass gleiche Buchstaben dann gleich aussehen.
- Alte freie Probe (`--alt`, Drive `Goodnotes-Schriftprobe.jpg`) geht weiter, ist aber meist gelöscht.
- **Proben aus Goodnotes-Mitschriften holen:** technisch möglich, aber unzuverlässig (siehe `references/goodnotes-format.md`, Abschnitt Mitschrift). Nur als Ergänzung für Lücken anbieten, nie als Hauptquelle. Die Vorlage bleibt die saubere Quelle.

## 2. Schreiben

```
pip install lz4 --break-system-packages        # einmalig
python3 scripts/write_goodnotes.py inhalt.txt ausgabe.goodnotes --proben Handschrift-Glyphen.json [mehr.pdf|bogen.png ...] [--xh 4.0] [--seed N]
python3 scripts/write_handschrift.py inhalt.txt ausgabe.pdf --proben Handschrift-Glyphen.json      # PDF-Variante
# --vorlage p1.png ... und --alt gehen weiter (alter Weg)
```
Inhaltsdatei: `# ` Überschrift (unterstrichen), `## ` Zwischenüberschrift, `- ` Aufzählung, Leerzeile = Abstand, sonst Absatz. Erlaubt sind nur Zeichen aus den Proben (Buchstaben, Ziffern, ä ö ü ß, `. , : ; - – ( ) / % + = × ? ! € „ “` und mit neuen Bögen zusätzlich die Zeichen von Seite A und B oben). Das Skript meldet fehlende Zeichen (z. B. `→`, `<`): Text umformulieren. Prozent ohne Leerzeichen (`60%`).
**Mathe-Markup im Inhaltstext** (nie „hoch“ o. ä. ausschreiben; Leerzeichen in Klammern/Geschweiften sind erlaubt, sie werden geschützt):
- Hochzahl `x^2`, `x^-1`, `e^x`, `e^(-2x)`; tiefgestellt `v_0`, `x_(max)` (62 % Größe, hoch bzw. tief gesetzt).
- Bruch `\bruch{Zähler}{Nenner}` (auch `\frac`), Zeile bekommt oben und unten eine Extra-Karozeile; Binomialkoeffizient `\binom{n}{k}`.
- Wurzel `\wurzel{x}`, `\wurzel[3]{8}`; Vektor `\vek{AB}` (Pfeil darüber); Überstrich `\bar{A}`.
- Verschachteln geht (`\bruch{x^2+1}{\wurzel{x}}`). Die Prüfung der fehlenden Zeichen zählt nur, was wirklich gezeichnet wird.

- Zufall pro Zeichen: zufällige Probe (nie dieselbe zweimal hintereinander), ±4 % Größe, ±2,5° Neigung, ±0,12 mm Grundlinie.
- Maßstab: **x-Höhe immer 4,0 mm** (Wunsch des Nutzers, Standard von `--xh`, nicht nachfragen), Grundlinien auf den Karolinien der Goodnotes-Vorlage (Raster 16 pt = 5,644 mm), 2 Zeilen pro Textzeile, Rand 10 mm, bis 49 Zeilen je Seite.
- Strichbreite 2,334 Einheiten (wie der Original-Pencil). Die Striche sind Mittellinien (Skelett der Probe), Seiten haben ca. 5000 kurze Striche.
- Seitenvorlage: `assets/leere-karoseite.goodnotes` (1-Seiten-Karo-A4 aus Goodnotes). Die Datei wird dafür geklont: weitere Seiten entstehen als neue Einträge mit Sortierschlüssel.

## 3. Arbeitsblatt als Hintergrund (statt Karo)

Ein in Goodnotes importiertes Blatt ist ein PDF-**Anhang** (`attachments/<Datei-ID>`) plus eine **Seitenvorlage** (Typ 2), die auf den Anhang zeigt; die Schrift liegt als Striche darüber.
**Regeln (Erfahrung):**
- **Für jedes Arbeitsblatt immer NEUE IDs** erzeugen: Anhang-ID, Datei-ID (anderer Wert als die Anhang-ID!), Vorlagen-ID, Event-UUIDs; pro PDF-Seite ein eigener Anhang mit Einzelseiten-PDF und eigener Vorlage. Nie die IDs der Karo-Vorlage oder eines früheren Blatts wiederverwenden.
- **Die Karo-Vorlage nicht anfassen/klonen**: Ihr Vorlagen-Eintrag trägt einen Namen (`…_a4_1_2 - White`) und Zusatzfelder, an denen Goodnotes die eingebaute Karo-Vorlage erkennt und die PDF ignoriert. Das war der Fehler der ersten Version (Nutzer sah Karo statt Blatt). Ein Blatt-Vorlageneintrag hat diese Felder NICHT (Muster: `assets/pdf-import-events.bin`, aus einem Goodnotes-Export eines importierten PDFs). Seitengröße (Feld 8) = Breite × Höhe der PDF-Seite in Einheiten (pt × 1,8333), Hoch- oder Querformat beachten.
- **Karo nur, wenn der Nutzer Karo will** (Abschnitt 0): dann `write_goodnotes.py` mit der Karo-Vorlage, dort bleiben deren IDs unverändert.
- **Ablauf in dieser Reihenfolge** (nach der Rückfrage aus Abschnitt 0):
  1. **Felder erkennen:** `python3 scripts/felder_erkennen.py blatt.pdf --aus geruest.json` findet leere Tabellenzellen und Kästen (Rahmen in pt, oben links), die Beschriftung dazu und ungefähre Kapazität. Es meldet **Aufgaben ohne Feld** (z. B. eine Recherche-Aufgabe): dazu den Nutzer fragen, wo die Antwort hin soll, nie stillschweigend weglassen. Das Gerüst `geruest.json` füllt Claude mit den Antworten (`punkte`); der Erkennung nicht blind trauen, die Felder in der Vorschau gegenprüfen.
  2. **Fachinhalt aus verlässlicher Quelle:** Gedicht-/Quelltext zuerst beschaffen (Link vom Nutzer, Anhang, Primärquelle); Versangaben, Zitate und Daten nie aus dem Gedächtnis oder aus Zusammenfassungen. Den Originaltext mit einem Vers pro Zeile als `quelle.txt` speichern und prüfen: `python3 scripts/pruefe_zitate.py antworten.json quelle.txt` (steht das Zitat im Text? stimmt (V. n)? gibt es den Vers?). Bei jedem Befund korrigieren, bis es sauber ist; ist kein verlässlicher Volltext zu bekommen, Versangaben weglassen oder im Ergebnis ausdrücklich als ungeprüft kennzeichnen.
  3. **Vorschau vor der Datei:** `python3 scripts/write_arbeitsblatt.py blatt.pdf antworten.json ausgabe.goodnotes --proben Handschrift-Glyphen.json --vorschau vorschau --nur-vorschau` schreibt `vorschau-1.png …` (Striche über dem Blatt, Felder rot gepunktet) und meldet **ÜBERLAUF**/gewählte x-Höhe je Seite. Bilder mit SendUserFile schicken und fragen, ob Text/Größe so passt, dann ohne `--nur-vorschau` die `.goodnotes`-Datei bauen. Ist der Nutzer nicht da, Vorschau und Datei zusammen liefern.
  Laufzeit des ganzen Skripts ca. 1,3 s für 2 Seiten (Vorschau mit PIL, nicht matplotlib: ein Plot-Aufruf pro Strich war 4× langsamer; bei Änderungen nicht wieder auf matplotlib/pro-Strich-Plots umstellen).
  Das Skript wählt die x-Höhe pro Seite so, dass der Text ins Feld passt (ca. 1,9–2,5 mm; unter 1,8 mm Text kürzen), schreibt die Striche, baut die Datei mit neuen IDs und macht den ZIP-Test.
- Inhalt: Verse/Zitate nur kurz, Antworten stichpunktartig in der Sprache des Nutzers; Zeichen nur aus den Proben (kein `…`, kein `'`).
- Status: Das Muster stammt aus einem echten Goodnotes-Export, aber ob die fertige Datei das Blatt statt Karo zeigt, ist erst nach dem Test des Nutzers bestätigt. Beim Ausliefern ehrlich "in Goodnotes nicht selbst getestet" sagen; zeigt Goodnotes Karo oder Fehler, einen frischen Export eines importierten Blatts anfordern und die Events (Typ 6 und 2) vergleichen (`references/goodnotes-format.md`).

## 4. Prüfen und ausliefern

- Vorschau: Striche mit matplotlib plotten (y nach unten, Seite 1091 × 1543 Einheiten) und mit Read ansehen: Überlappungen, fehlende Zeichen, Überschriften am Seitenende.
- ZIP-Test (`zipfile.testzip`). Mit SendUserFile liefern. Ehrlich sagen: in Goodnotes selbst konnte ich es nicht ausführen; der Nutzer prüft Öffnen, Seitenzahl, Auswählen/Radieren.
- Bei verbundenem Computer PDFs auch nach `~/Downloads` (device_commit_files).

## 5. Grenzen

- Das `.goodnotes`-Format ist undokumentiert; alles beruht auf Rückwärts-Analyse von Beispieldateien. Neue Goodnotes-Versionen können es ändern. Details: `references/goodnotes-format.md`.
- Keine verbundene Schrift. Gleiche Buchstaben aus derselben Probe sehen gleich aus; mehr Bögen wirken natürlicher.
