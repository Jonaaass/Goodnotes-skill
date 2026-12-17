# Goodnotes-Skill

Ein Claude-Skill, der Inhalte (Chat-Antworten, Lernzettel, Arbeitsblatt-Lösungen) **in der eigenen Handschrift** für Goodnotes erzeugt.
Die Schrift wird aus einer ausgefüllten Schriftprobe gebaut. Die Ausgabe ist scharf (nie Pixelbilder) und in echter DIN-A4-Größe.

Der Skill-Ordner ist [`goodnotes/`](goodnotes/). Die eigentliche Anleitung für Claude steht in [`goodnotes/SKILL.md`](goodnotes/SKILL.md).

## Was der Skill kann

| Fähigkeit | Ergebnis |
|---|---|
| **Karo-Seiten schreiben** | `.goodnotes`-Datei mit mehreren Karo-A4-Seiten. Die Schrift besteht aus **echten Pencil-Strichen**, die sich in Goodnotes auswählen, verschieben und radieren lassen. |
| **Direkt auf ein Arbeitsblatt schreiben** | Das Arbeitsblatt-PDF ist der Seitenhintergrund, die Antworten stehen als Striche in den Feldern (Tabellenzellen, Kästen). |
| **PDF ausgeben** | Vektor-PDF mit Karo 5 mm (zum Drucken oder als Rückfall). |
| **Mathe-Schreibweise** | Hochzahl `x^2`, Index `v_0`, Bruch `\bruch{a}{b}`, Binomialkoeffizient, Wurzel `\wurzel[3]{8}`, Vektor `\vek{AB}`, Überstrich. Dazu Sonderzeichen (π, ≠, ≤, →, griechische Buchstaben, ∫, Σ, ℝ …), wenn sie auf den Schriftbögen stehen. |
| **Felder erkennen** | Findet die leeren Antwortfelder im Blatt, ihre Beschriftung und wie viel Text hineinpasst. Meldet Aufgaben, zu denen es **kein Feld** gibt. |
| **Zitate prüfen** | Vergleicht Zitate und Versangaben mit dem Originaltext, bevor sie geschrieben werden (`VERS FALSCH`, `NICHT GEFUNDEN`, `VERS GIBT ES NICHT`). |
| **Vorschau und Überlaufprüfung** | Bild der Striche auf dem Blatt vor dem Bauen der Datei. Meldet, wenn ein Text über sein Feld hinausläuft. |
| **Nachfragen** | Vor jedem Auftrag fragt Claude, ob Karo oder Arbeitsblatt gewünscht ist, in welchem Format und welche Felder ausgefüllt werden sollen. |

Ein Lauf für ein Arbeitsblatt mit 2 Seiten (ca. 13.700 Striche) dauert rund 1,3 Sekunden.

## So funktioniert es

```
Schriftprobe-Vorlage.pdf ──(ausfüllen in Goodnotes, als PDF exportieren)──┐
                                                                          ▼
                                                        build_sets.py → Handschrift-Glyphen.json
                                                        (Konturen + Skelett-Striche je Zeichen)
                                                                          │
Text / Antworten ──► Layout (hwlib.py) ──► Strichliste ──► .goodnotes (gnwrite.py) oder PDF
                       Zeichen zufällig aus mehreren Proben, ±4 % Größe, ±2,5° Neigung, ±0,12 mm Grundlinie
```

### 1. Schriftproben

`assets/Schriftprobe-Vorlage.pdf` hat ein festes Raster (Seite A mit 108 Zeichen, Seite B mit 59 Zusatzzeichen).
Die Vorlage wird in Goodnotes ausgefüllt und als PDF exportiert. Weil das Raster fest ist, ordnet `build_sets.py` jedes Feld sauber einem Zeichen zu, auch bei g, j, p, q, y.
Das Ergebnis ist eine JSON-Datei mit den Umrissen (für PDF) und den Mittellinien-Strichen (für `.goodnotes`) jedes Zeichens. **Mehr Bögen bedeuten mehr Varianten** und eine natürlichere Schrift.
Die JSON enthält die persönliche Handschrift und steht deshalb in der `.gitignore`.

### 2. Schreiben

`hwlib.py` setzt den Text in Zeilen: Die x-Höhe beträgt standardmäßig 4 mm, die Grundlinien liegen auf den Karolinien. Pro Zeichen wird zufällig eine Probe gewählt (nie zweimal dieselbe hintereinander) und leicht in Größe, Neigung und Höhe variiert.

### 3. Das `.goodnotes`-Format

Eine `.goodnotes`-Datei ist ein ZIP mit einem Ereignisprotokoll (`index.events.pb`), einer Strichdatei je Seite (`notes/<id>`) und Anhängen (`attachments/<id>`).
Jeder Strich ist ein komprimierter Blob (LZ4) aus quadratischen Bézier-Kurven. Das Format ist undokumentiert und wurde aus Beispieldateien rückwärts analysiert. Die Details stehen in [`goodnotes/references/goodnotes-format.md`](goodnotes/references/goodnotes-format.md).

### 4. Arbeitsblatt statt Karo

Ein in Goodnotes importiertes Blatt besteht aus einem PDF-Anhang und einer Seitenvorlage, die auf den Anhang zeigt. Wichtig:

- **Für jedes Blatt entstehen neue IDs** (Anhang, Datei, Vorlage). Die Karo-Vorlage wird dafür nie benutzt: Ihr Eintrag trägt einen Vorlagennamen, an dem Goodnotes die eingebaute Karo-Vorlage erkennt und die PDF ignoriert.
- Das Muster für Anhang und Vorlage stammt aus einem echten Goodnotes-Export (`assets/pdf-import-events.bin`).

Ablauf:

```
1. felder_erkennen.py   blatt.pdf  →  geruest.json (Felder, Beschriftung, Aufgaben ohne Feld)
2. Antworten eintragen; pruefe_zitate.py antworten.json quelle.txt  →  Zitate/Versangaben korrigieren
3. write_arbeitsblatt.py … --vorschau vorschau --nur-vorschau  →  Vorschau prüfen
4. write_arbeitsblatt.py …  →  fertige .goodnotes-Datei
```

## Benutzung

Abhängigkeiten: `pip install lz4 numpy scipy reportlab pillow pypdf pdfplumber` sowie `poppler-utils` (`pdftoppm`).

```bash
# Schriftproben einmal auswerten
python3 goodnotes/scripts/build_sets.py bogen.pdf [weitere.pdf] --out Handschrift-Glyphen.json

# Karo-Seiten (.goodnotes)
python3 goodnotes/scripts/write_goodnotes.py inhalt.txt ausgabe.goodnotes --proben Handschrift-Glyphen.json

# Karo als PDF
python3 goodnotes/scripts/write_handschrift.py inhalt.txt ausgabe.pdf --proben Handschrift-Glyphen.json

# Arbeitsblatt
python3 goodnotes/scripts/felder_erkennen.py blatt.pdf --aus geruest.json
python3 goodnotes/scripts/pruefe_zitate.py antworten.json quelle.txt
python3 goodnotes/scripts/write_arbeitsblatt.py blatt.pdf antworten.json ausgabe.goodnotes \
        --proben Handschrift-Glyphen.json --vorschau vorschau
```

Format der Inhaltsdatei (`inhalt.txt`): `# ` Überschrift (unterstrichen), `## ` Zwischenüberschrift, `- ` Aufzählung, Leerzeile = Abstand, sonst Absatz.
Format der Antworten (`antworten.json`): siehe [`goodnotes/assets/beispiel-arbeitsblatt-antworten.json`](goodnotes/assets/beispiel-arbeitsblatt-antworten.json).
Nur Zeichen aus den Proben sind erlaubt. Fehlt eines (z. B. `…`), meldet das Skript es und bricht ab.

## Dateien

| Pfad | Inhalt |
|---|---|
| `goodnotes/SKILL.md` | Anleitung für Claude (Rückfragen, Ablauf, Regeln) |
| `goodnotes/scripts/build_sets.py`, `glyphcache.py` | Schriftproben auswerten und laden |
| `goodnotes/scripts/hwlib.py`, `gnrec.py` | Layout der Handschrift (PDF bzw. Striche) |
| `goodnotes/scripts/gnwrite.py`, `gnstrokes.py`, `gnpage.py` | `.goodnotes`-Dateien und Striche schreiben |
| `goodnotes/scripts/write_goodnotes.py`, `write_handschrift.py` | Karo als `.goodnotes` bzw. PDF |
| `goodnotes/scripts/write_arbeitsblatt.py` | Arbeitsblatt mit PDF-Hintergrund |
| `goodnotes/scripts/felder_erkennen.py`, `pruefe_zitate.py` | Felder finden, Zitate prüfen |
| `goodnotes/scripts/vorlage.py` | erzeugt die Schriftprobe-Vorlage |
| `goodnotes/assets/` | Schriftprobe-Vorlage, leere Karoseite, Muster für importierte Blätter, Beispiele |
| `goodnotes/references/goodnotes-format.md` | Notizen zum Dateiformat |

## Status und Grenzen

- Das `.goodnotes`-Format ist undokumentiert. Neue Goodnotes-Versionen können es ändern.
- Karo-Seiten wurden in Goodnotes getestet (öffnen, mehrseitig, Striche bearbeitbar).
- Die **Arbeitsblatt-Variante ist noch nicht in Goodnotes bestätigt**. Eine frühere Version zeigte Karo statt des Blatts, die jetzige folgt dem Muster eines echten Exports.
- Die Schrift ist nicht verbunden. Gleiche Buchstaben aus derselben Probe sehen gleich aus.
- Die Felderkennung ist eine Heuristik: Sie sucht Rahmen aus Linien und leeren Zellen. Die Vorschau zeigt, ob sie richtig lag.
