---
name: goodnotes
description: Schreibt Inhalte aus dem Chat in der Handschrift des Nutzers als .goodnotes-Datei mit echten, bearbeitbaren Strichen (Karo-A4) oder als scharfes Vektor-PDF; Proben über Schriftprobe-Vorlage.
---

# Goodnotes – Inhalte in meiner Handschrift

Ausgabe in der Handschrift des Nutzers, in echter DIN-A4-Größe, scharf (nie Pixelbilder):
- **`.goodnotes`** (bevorzugt): Goodnotes-6-Dokument, die Schrift besteht aus **echten Pencil-Strichen** (auswählen, verschieben, radieren). Mehrere Karoseiten. Vom Nutzer in Goodnotes getestet: öffnet sich, mehrseitig, Striche bearbeitbar.
- **PDF** (Rückfall/Druck): Vektorpfade, Karo 5 mm.

## 1. Schriftproben

- **Vorlage:** `assets/Schriftprobe-Vorlage.pdf` (erzeugt mit `scripts/vorlage.py`). 87 Zeichen, Feld 15 × 25 mm mit Grundlinie und hellgrauem Zeichen zum Nachfahren. Der Nutzer schreibt in Goodnotes hinein, exportiert als PDF/PNG und macht **3 bis 5 Bögen** (jeder darf anders aussehen). Auf Wunsch mit SendUserFile schicken.
- Export als ganze Seite PNG, 200 dpi (`pdftoppm -r 200 -png`). Das Raster ist fest, daher saubere Zuordnung auch bei g j p q y.
- Bögen liegen in Google Drive (Dateien `Schriftprobe-Vorlage-N.pdf`): mit `search_files` (`title contains 'Schriftprobe'`) suchen, mit `download_file_content` laden, mit `pdftoppm` rastern. Fehlen Bögen, mit den vorhandenen weiterarbeiten und sagen, dass gleiche Buchstaben dann gleich aussehen.
- Alte freie Probe (`--alt`, Drive `Goodnotes-Schriftprobe.jpg`) geht weiter, ist aber meist gelöscht.
- **Proben aus Goodnotes-Mitschriften holen:** technisch möglich, aber unzuverlässig (siehe `references/goodnotes-format.md`, Abschnitt Mitschrift). Nur als Ergänzung für Lücken anbieten, nie als Hauptquelle. Die Vorlage bleibt die saubere Quelle.

## 2. Schreiben

```
pip install lz4 --break-system-packages        # einmalig
python3 scripts/write_goodnotes.py inhalt.txt ausgabe.goodnotes --vorlage p1.png p2.png p3.png [--alt sample.jpg] [--xh 3.0] [--seed N]
python3 scripts/write_handschrift.py inhalt.txt ausgabe.pdf --vorlage p1.png ...     # PDF-Variante
```
Inhaltsdatei: `# ` Überschrift (unterstrichen), `## ` Zwischenüberschrift, `- ` Aufzählung, Leerzeile = Abstand, sonst Absatz. Erlaubt sind nur Zeichen aus den Proben (Buchstaben, Ziffern, ä ö ü ß, `. , : ; - – ( ) / % + = × ? ! € „ “`). Das Skript meldet fehlende Zeichen (z. B. `→`, `<`): Text umformulieren. Prozent ohne Leerzeichen (`60%`).

- Zufall pro Zeichen: zufällige Probe (nie dieselbe zweimal hintereinander), ±4 % Größe, ±2,5° Neigung, ±0,12 mm Grundlinie.
- Maßstab: x-Höhe 3,0 mm, Grundlinien auf den Karolinien der Goodnotes-Vorlage (Raster 16 pt = 5,644 mm), 2 Zeilen pro Textzeile, Rand 10 mm, bis 49 Zeilen je Seite.
- Strichbreite 2,334 Einheiten (wie der Original-Pencil). Die Striche sind Mittellinien (Skelett der Probe), Seiten haben ca. 5000 kurze Striche.
- Seitenvorlage: `assets/leere-karoseite.goodnotes` (1-Seiten-Karo-A4 aus Goodnotes). Die Datei wird dafür geklont: weitere Seiten entstehen als neue Einträge mit Sortierschlüssel.

## 3. Arbeitsblätter statt Karo (noch ungetestet)

Ein importiertes Blatt ist in Goodnotes nur ein PDF-Hintergrund (`attachments/<uuid>`) plus Strichdatei. Plan: Nutzer schickt das leere Blatt als `.goodnotes`-Export (Seitengröße und Anhang-Einträge werden abgelesen, nicht geraten); den Hintergrund-Eintrag und die Seitengröße im Event-Log durch die des Blatts ersetzen und die Schrift in mm→Einheiten (1 pt = 1,8333) an die freien Felder setzen. Erst eine Testseite bauen und den Nutzer prüfen lassen. Den Nutzer vorher ehrlich auf "ungetestet" hinweisen.

## 4. Prüfen und ausliefern

- Vorschau: Striche mit matplotlib plotten (y nach unten, Seite 1091 × 1543 Einheiten) und mit Read ansehen: Überlappungen, fehlende Zeichen, Überschriften am Seitenende.
- ZIP-Test (`zipfile.testzip`). Mit SendUserFile liefern. Ehrlich sagen: in Goodnotes selbst konnte ich es nicht ausführen; der Nutzer prüft Öffnen, Seitenzahl, Auswählen/Radieren.
- Bei verbundenem Computer PDFs auch nach `~/Downloads` (device_commit_files).

## 5. Grenzen

- Das `.goodnotes`-Format ist undokumentiert; alles beruht auf Rückwärts-Analyse von Beispieldateien. Neue Goodnotes-Versionen können es ändern. Details: `references/goodnotes-format.md`.
- Keine verbundene Schrift. Gleiche Buchstaben aus derselben Probe sehen gleich aus; mehr Bögen wirken natürlicher.
