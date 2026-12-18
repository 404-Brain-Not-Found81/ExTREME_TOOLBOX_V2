# ExTREME_TOOLBOX

![ExTREME_TOOLBOX](logos/Logo_3.webp)

**Version 1.17.0 · BETA_VERSION (Prüfstand eingeschränkt)** | Python · native Qt 6 (PySide6) · Windows 10/11

## Inhaltsverzeichnis

- [Überblick](#überblick)
- [Aktualisierungsübersicht](#aktualisierungsübersicht)
- [Installation und Start (Windows)](#installation-und-start-windows)
- [Oberfläche](#oberfläche)
- [Externe Medienkomponenten](#externe-medienkomponenten-ffmpeg--libmpv-2)
- [Werkzeugstatus](#werkzeugstatus)
- [BILD_KONVERTER/KOMPRESSOR](#bild_konverterkompressor)
- [BOOKMARK_MANAGER](#bookmark_manager)
- [ExTREME_DJ](#extreme_dj)
  - [Konzeption und Entwicklungsphilosophie](#konzeption-und-entwicklungsphilosophie)
- [MP3_TRIMMER](#mp3_trimmer)
- [MP4_CONVERTER](#mp4_converter)
- [RECHNER](#rechner)
- [SHORT_PROMPTS](#short_prompts)
- [TABLEVIEWER](#tableviewer)
- [TEXT WRITER](#text-writer)
- [ZEICHENZÄHLER](#zeichenzähler)
- [ANLEITUNG](#anleitung)
- [Projektstruktur](#projektstruktur)
- [Backend und Performance](#backend-und-performance)
- [Versionsregeln](#versionsregeln)
- [Prüfstand / Einschränkungen](#prüfstand--einschränkungen)
- [Technische Referenzen](#technische-referenzen)
- [Versionshistorie](#versionshistorie)

## Überblick

ExTREME_TOOLBOX ist eine modulare, lokal arbeitende Windows-Desktop-Anwendung mit nativer Qt-6-Oberfläche. Sie vereint Medienbearbeitung, Bildverarbeitung, Lesezeichenverwaltung, präzise Ganzzahlberechnungen, Promptverwaltung, Tabellenanalyse, Unicode-Textstatistik und einen nativen A4-Texteditor in einem einheitlichen Metallic-Design. Alle elf Hauptbuttons sind aktiv; TEXT WRITER trägt den Status BETA_VERSION. Fachliche Berechnungen erfolgen direkt, ohne Ergebnis-Cache, Suchindex oder Datenbank.

![Technologieübersicht: Python, Qt 6, Windows, FFmpeg und libmpv](docs/images/technology.png)

| Komponente | Aufgabe |
| --- | --- |
| Python · PySide6 | Anwendungslogik, native Widgets, Fenstersteuerung, Ereignisse und Hintergrundaufgaben |
| Pillow · NumPy · OpenCV Headless | Bildkodierung, Qualitätsmessung und Bildverarbeitung |
| Mutagen | Audio-Metadaten und ID3-Tags |
| FFmpeg · FFprobe | Medienanalyse, Audiokonvertierung, Schnitt und Wellenformen |
| libmpv-2 | Unabhängige Audio-/Videowiedergabe im DJ-Werkzeug |

## Aktualisierungsübersicht

**Release 1.17.0 – TEXT WRITER: Absatzausrichtung, Listen und Lineal**

- Zwei reine Symbolbuttons rechts neben Durchstreichen: AUSRICHTEN und LISTENERSTELLUNG. Vier Absatzausrichtungen (Standard links), sieben Listensymbole, eingerückte Unterlisten und LISTENMODUS-Badge links von BETA_VERSION.
- Horizontales Zentimeterlineal mit verschiebbarem Einzugsmarker. Einzug wird auf Folgeabsätze übernommen; Doppel-Return bzw. Rechtsklick setzt den jeweiligen Modus zurück. Das A4-Seitenlayout und der rechte Platzhalter bleiben erhalten.
- Native Absatz-/Listenobjekte, keine anwendungseigenen Berechnungs-Caches, Suchindizes oder Datenbankzugriffe. Der Lineal-Drag übernimmt die Absatzformatierung erst beim Loslassen; unveränderte Mausauswahl löst keine zusätzliche Formatleisten-Synchronisierung aus. Keine zusätzlichen Abhängigkeiten.

**Vorheriges Release 1.16.1 – ExTREME_DJ: Konzeption und Entwicklungsphilosophie**

- Dauerhafter Abschnitt zur Entwicklungsphilosophie im [ExTREME_DJ-Kapitel](#konzeption-und-entwicklungsphilosophie): lokale, internetunabhängige Medienwiedergabe ohne Streaming-Plattform-Werbung, bewusst reduzierter Funktionsumfang und flexible Videoausgabe auf weiteren Bildschirmen. Keine funktionalen Änderungen; nur Dokumentation und Versionsstand aktualisiert.

**Vorheriges Release 1.16.0 – ExTREME_DJ: Playlist speichern und laden**

- Zwei reine Symbolbuttons (Diskette und offener Ordner) stehen links neben dem Entkopplungsbutton der PLAYLIST-Titelleiste; Tooltips und zugängliche Namen: PLAYLIST_SPEICHERN, PLAYLIST_LADEN.
- Beide Dateidialoge öffnen standardmäßig im mitgelieferten Hauptverzeichnis-Unterordner `PLAYLISTS/`. Fehlt er, wird er beim Öffnen neu erstellt. Ein anderer Ordner kann bewusst im Dialog ausgewählt werden.
- JSON-Dateien enthalten Formatversion und absolute lokale MP3-/MP4-Pfade in Listenreihenfolge, einschließlich mehrfach vorhandener Titel und bereits gespielter Einträge. Keine Musik-/Videokopie und keine Speicherung des Wiedergabezustands, keine Datenbank, kein Cache oder Suchindex. Das Speichern ersetzt die Datei erst nach erfolgreichem Schreiben.
- Laden ersetzt die bisherige Warteschlange durch die gültigen Titel, mit frischen Wiedergabestatus. Bereits gestartete Decks und laufende Übergänge bleiben wie beim Leeren der Playlist erhalten. Fehlende/ungültige Medien werden gemeldet und übersprungen; sind sämtliche Pfade ungültig oder ist die JSON-Datei fehlerhaft, bleibt die bisherige Liste erhalten. Eine gültige leere Playlist leert die Liste. Abbrechen verändert nichts.
- Ein Dateisystemtest pro unterstütztem Pfad, eine gebündelte Zeilenaktualisierung ohne Zwischen-Refresh und die bestehende einmalige, verzögerte Deck-Planung. Keine neuen Abhängigkeiten oder Hintergrundprozesse.

**Vorheriges Release 1.15.0 – ExTREME_DJ: animierte Titelinformation**

- Direkt unter VIDEO_ON/OFF stehen die unabhängigen Checkboxen TITELINFO_ON/OFF und TITELINFO_ALL. Beim Öffnen gilt TITELINFO_ON; ALL ist deaktiviert und nicht auswählbar. OFF gibt ALL frei. ALL dauerhaft aktivieren oder durch erneutes Anklicken deaktivieren. Rückkehr zu ON deaktiviert und entmarkiert ALL automatisch.
- ON: Ab Medienposition 10 s erscheint links unten ein rot-silbernes Metallic-Badge mit animierter Einblendung und Lichtreflex, im Format `Interpret | Titel`. Nach 5 s Anzeigezeit beginnt die 0,6 s lange Ausblendung (10–15 s inklusive Einblendung, danach Ausblendung). ALL: dieselbe Titelinformation dauerhaft während der Wiedergabe. OFF ohne ALL: keine Titelinformation im VIDEO-Panel.
- Das Badge folgt dem sichtbaren Deck (auch bei Crossfade), der Medienposition und der Video-Fläche in angedockter, entkoppelter und Vollbildansicht. Bei Pause bleibt die aktuelle Phase stehen, bei STOP/Ende oder fehlender aktiver Quelle verschwindet es. Beide Titelmodi funktionieren unabhängig von VIDEO_ON/OFF und damit auch über dem MP3-Standbild bzw. der schwarzen MP4-Fläche.
- Interpret und Titel stammen aus der ohnehin vorhandenen FFprobe-Abfrage (Container- vor Audio-/Video-Stream-Tags). Ohne Tags dient ein Dateiname `Interpret - Titel` bzw. der Dateiname als Titel; fehlender Interpret wird als „Unbekannter Interpret“ bezeichnet. Bei begrenztem Platz kann die Darstellung gekürzt werden. Das Zusatzvideo liefert keine Titelinformationen.
- Eine native, mausdurchlässige Badge-Ebene über den vorhandenen libmpv-Flächen verwendet die vorhandenen Positionsmeldungen. Kein zusätzlicher Analyseprozess, kein dauerhafter Animationstimer, kein Berechnungs-Cache, Suchindex oder Datenbankzugriff. Unveränderte sichtbare Zustände verursachen keine zusätzlichen Badge-Render-, Geometrie- oder Maskenoperationen. Audio, Video-Schleife, Übergänge und Playlist-Logik bleiben erhalten. Siehe Prüfstand und Einschränkungen.

**Vorheriges Release 1.14.0 – ExTREME_DJ: VIDEO_ON / VIDEO_OFF und Dancing_Queen**

- Am Ende der Box ÜBERGANG befindet sich eine unabhängige Checkbox mit der aktuellen Beschriftung VIDEO_ON (Standard) bzw. VIDEO_OFF. Sie gilt für beide Decks, auch für vorab geladene Playlist-Titel, und kann bei laufender Wiedergabe oder ausgeschalteten Übergängen umgeschaltet werden.
- VIDEO_ON zeigt MP4-Videos mit Originalton. MP3 verwendet stattdessen `logos/Dancing_Queen.mp4` als stumme Endlosschleife, unabhängig von der Länge der Musik. VIDEO_OFF blendet MP4-Bilder aus und deaktiviert die Videospur bei MP4 mit Audio; bei MP3 wird `logos/Dancing_Queen.webp` angezeigt. Beide Original-Mediendateien sind enthalten. Bei MP4 ohne Audiospur bleibt die Medienzeit bei ausgeblendetem Bild erhalten; es wird kein Ton erzeugt.
- Titel und Interpret entfallen ausschließlich in der VIDEO-Fläche; Deck-Dateinamen und Playlist bleiben erhalten. Bei MP3-Pause hält der Bildlauf an; ohne aktives MP3 erscheint das Standbild, sofern ein MP3 geladen ist. Der gemeinsame Video-Prozess wird beim Laden des ersten MP3 pausiert vorgeladen, um die Startverzögerung zu reduzieren, pausiert bei einem Wechsel zu einer anderen Medienart und wird bei VIDEO_OFF bzw. beim Schließen beendet. Bei einem Fehler im Zusatzvideo bleibt das MP3-Audio aktiv und das Standbild wird angezeigt.
- Keine zusätzliche Metadatenanalyse, keine Berechnungs-Caches, Suchindizes oder Datenbanken. Ein gemeinsamer stummer Bildprozess statt je eines pro MP3-Deck; nur Zustandswechsel werden gemeldet. Die Deck-Audiosteuerung, Übergangsberechnungen und Playlist-Planung bleiben unverändert. Technische Referenzen: [mpv Reference Manual](https://mpv.io/manual/stable/) und [Qt QCheckBox](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QCheckBox.html).
- Prüfstand siehe [Prüfstand / Einschränkungen](#prüfstand--einschränkungen).

**Vorheriges Release 1.13.1 – TEXT WRITER: kompakte, einzeilige Formatierungsleiste**

Diese frühere Patch-Version verbesserte die Anordnung der permanent sichtbaren Formatierungswerkzeuge im bestehenden TEXT WRITER (BETA_VERSION). Die bisherige werkzeugübergreifende Sammelübersicht wird durch die ausführliche Beschreibung der aktuellen Versionsänderung ersetzt.

### Oberfläche und Bedienung

| Bedienelement | Anpassung in 1.13.1 |
| --- | --- |
| SCHRIFTARTEN | Kompaktes Auswahlfeld mit 110–180 logischen Qt-Pixeln Breite; die vorhandene native Systemschriftvorschau und die Schriftartenauswahl bleiben erhalten. |
| SCHRIFTGRÖSSE | Direkt rechts neben dem Schriftartenfeld, 110 px breit; unverändert 46 Größen von 5 bis 50 px in Einerschritten. |
| Formatierungsbuttons | FETTSCHRIFT, KURSIV, UNTERSTREICHEN und DURCHGESTRICHEN liegen rechts neben SCHRIFTGRÖSSE in derselben Bedienelementzeile; unveränderte Symbolbuttons mit jeweils 36 × 36 px und bisherigen Zuständen. |
| Schmale Fenster | Die Formatleiste bleibt oberhalb des Editors; bei Platzmangel wird horizontal gescrollt, statt die Buttons in eine zweite Bedienzeile umzubrechen. |

Die Beschriftungen SCHRIFTARTEN und SCHRIFTGRÖSSE stehen weiterhin oberhalb ihrer Auswahlfelder. Die Formatierungsfunktionen für markierten Text und die Eingabeposition, das native A4-Seitenlayout, die 75/25-Aufteilung, das Metallicdesign und beide BETA_VERSION-Badges bleiben unverändert. Die integrierte ANLEITUNG beschreibt die neue Anordnung.

### Technische Umsetzung und Performance

Die Rasteranordnung in `app/tools/text_writer/page.py` führt alle sechs Bedienelemente in einer einzigen Zeile zusammen. Die begrenzte Breite des Schriftartenfelds verhindert, dass es die verfügbare Werkzeugleiste vollständig beansprucht. Qt übernimmt die Größenverteilung und den horizontalen Überlauf; es werden keine eigenen Resize-Schleifen, zusätzlichen Fontlisten, Berechnungs-Caches, Suchindizes oder Datenbanken eingeführt. Die vorhandenen Formatierungsmethoden und die Dokument-/Seitenlogik wurden nicht geändert. Die Umsetzung orientiert sich an der offiziellen Dokumentation zu [Qt Layout Management](https://doc.qt.io/qt-6/layout.html) und [QComboBox](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QComboBox.html).

### Prüfung und Bereitstellung

Die Rasterpositionen, Breitenbegrenzungen, Scrollrichtlinien, vier Symbolbuttons, alle 46 Schriftgrößen und 55 simulierte Signalauslösungen wurden anhand der tatsächlichen Toolbar-Methode mit Qt-Ersatzobjekten geprüft. Sämtliche Python-Dateien wurden syntaktisch geprüft. Der Vergleich mit Version 1.13.0 bestätigt unveränderte Formatierungsmethoden und unveränderte Editor-/Seitengeometrie. PySide6 war in der Prüfumgebung nicht verfügbar; auch der Installationsversuch lieferte kein Paket. Ein nativer Qt-/Windows-Rendering- und Interaktionstest ist daher weiterhin offen. Die Tests sind keine GUI- oder Gesamtperformance-Messung; eine vollständige projektweite Engpassfreiheit wird nicht behauptet. Keine Testdateien wurden gespeichert oder in das Release übernommen.

## Installation und Start (Windows)

1. Das vollständige Release-ZIP herunterladen (oder dieses Repository als ZIP herunterladen), entpacken und den Ordner `ExTREME_TOOLBOX` an einen beschreibbaren Speicherort verschieben, z. B. in den Dokumente-Ordner. Nicht direkt aus dem ZIP starten. Bei Updates `external/`, `database/` sowie die vorhandene `app/tools/web/shortprompts/prompt_generator_defaults.json` sichern und in eine sauber entpackte Installation übernehmen.
2. [Python für Windows](https://www.python.org/downloads/windows/) herunterladen (3.10–3.13, 64 Bit empfohlen; eine mit den benötigten PySide6-/Pillow-Versionen kompatible Version wählen). Im Installationsprogramm „Add Python to PATH“ aktivieren, die benutzerdefinierte Installation wählen und Python für alle Benutzer installieren. Python oder der `py`-Launcher muss verfügbar sein.
3. `ExTREME_TOOLBOX.bat` doppelklicken. Die BAT prüft [PySide6](https://pypi.org/project/PySide6/), [Pillow](https://pypi.org/project/Pillow/), [NumPy](https://pypi.org/project/numpy/), [OpenCV Headless](https://pypi.org/project/opencv-python-headless/) und [Mutagen](https://pypi.org/project/mutagen/) und installiert fehlende Bibliotheken mit `pip --no-user --no-cache-dir` in die globalen Site-Packages der ausgewählten Python-Installation. Es wird keine virtuelle Umgebung angelegt oder genutzt. Wenn Bibliotheken fehlen oder nicht importierbar sind, fordert der Starter unter Windows automatisch über die Benutzerkontensteuerung (UAC) Administratorrechte für den Installationsprozess an, sofern er nicht bereits erhöht läuft. Die Abfrage bestätigen; nur die Installation wird automatisch erhöht, nicht die Anwendung. Bei bereits verwendbaren Bibliotheken erfolgt keine UAC-Abfrage und keine erneute Installation. Nach der Installation werden Versionen und Importe in einem neuen Python-Prozess geprüft. Bei Abbruch der Freigabe oder fehlgeschlagener Installation bleibt der Starter mit einer Fehlermeldung stehen. Internetzugriff ist bei einer erforderlichen Installation notwendig. Für eine echte systemweite Installation muss Python selbst für alle Benutzer installiert sein.
4. Nach erfolgreicher Abhängigkeitsprüfung startet das Hauptfenster automatisch. Beim Start entstehen `database/extremetoolboxdatabase` (SQLite, noch ohne Anwendungstabellen) und die Desktopverknüpfung **ExTREME_TOOBOX** mit `Logo_2.ico`. Der Name der Verknüpfung entspricht exakt der Vorgabe.

5. Optional unter EINSTELLUNGEN → AUFLÖSUNG die gewünschte Größe auswählen und STANDARD SPEICHERN anklicken. Ein aktives Werkzeug über seinen Hauptbutton öffnen. Für ExTREME_DJ vor der ersten Medienwiedergabe die Medienkomponenten wie im nächsten Abschnitt importieren. MP4_CONVERTER und MP3_TRIMMER benötigen FFmpeg und FFprobe; die übrigen aktiven Werkzeuge benötigen diese Komponenten nicht. ANLEITUNG erklärt den Import Schritt für Schritt.

Der BAT-Starter versucht, einen eigenen klassischen Windows-Konsolenhost zu öffnen. Nach dem Aufbau der GUI blendet Python die dedizierte Konsole aus. Beim Beenden endet der Python-Prozess, und die per `/c` gestartete BAT-Konsole wird geschlossen. Gemeinsam genutzte bzw. nicht sichtbare Pseudokonsolen werden nicht ausgeblendet. Startfehler bleiben zur Diagnose sichtbar. Ein systemweit installiertes Python kann auch über `python -s main.py` starten; dabei wird eine fremde Konsole nicht ausgeblendet.

## Oberfläche

- Standardfenster: 1440 × 900 logische Qt-Pixel; frei verschiebbar an der Titelleiste, vergrößerbar/verkleinerbar an allen Kanten und Ecken. Zwölf wählbare Größen von 800 × 600 bis 3840 × 2160. Die gespeicherte Auswahl bleibt nach dem Neustart erhalten (Qt QSettings); kleinere Bildschirme begrenzen die tatsächlich sichtbare Fenstergröße, ohne die gespeicherte Auswahl zu verändern. Die Hauptansicht ordnet ihr Raster neu an, einzelne Werkzeuge stapeln bei schmalen Fenstern ihre Bereiche (SHORT_PROMPTS bleibt horizontal 80/20), und Einstellungen sowie Bedienfelder sind scrollbar.
- Schriftfamilie: Montserrat nur bei lokal installierter und für Qt verfügbarer Schrift unter Windows; andernfalls unverändert Segoe UI mit bisherigem Fallback. Keine Fontdateien oder Fontdownloads.
- Schwarz / `#2A0101`, animierte Metallic-Leisten und eckige Buttons mit Symbolen, Hover- und Druckzuständen.
- Titelleiste: Logo links, Projektname und Version zentriert, Minimieren, Vollbild, Beenden und Einstellungen rechts.
- Hauptansicht mit `Logo_1.webp`, quadratischen Werkzeugbuttons (150 × 150 logische Pixel) mit Symbol und lesbarer Beschriftung innerhalb der Buttonfläche. ANLEITUNG steht unabhängig von der Locale immer an erster Stelle. Alle übrigen Originalbezeichnungen werden über Qt QCollator nach aktiver Locale sortiert. Deutsch (Österreich) ist die initiale Locale; Sprachwechsel ist noch nicht implementiert.
- Alle elf Hauptbuttons sind aktiv. **TEXT WRITER** trägt das bronze/goldene **BETA_VERSION**-Badge (auch in der Werkzeugkopfzeile); **ZEICHENZÄHLER** behält sein grünes **NEW**-Badge. Die Badges der Hauptbuttons sitzen rechts oben innerhalb der Buttons und sind metallisch animiert.
- Einstellungen: FFMPEG_&_LIBMPV-2 und AUFLÖSUNG sind aktiv; die aktuell gespeicherte Größe trägt das Badge **STANDARD**. Auswahl mit **STANDARD SPEICHERN** übernehmen. DUNKLE/HELLE_ANSICHT, USERDATEN und SPRACHAUSWAHL bleiben vorbereitet.
- Der Footer enthält links die Statusfelder FFMPEG und LIBMPV-2 sowie rechts BETA_VERSION und BEENDEN (global, mit Bestätigungsdialog). Der Titelleisten-Schließen-Button beendet in der Hauptansicht die Anwendung; bei geöffneten Werkzeugseiten wird zuerst `stop_tasks()` aufgerufen und die Hauptansicht wiederhergestellt.

## Externe Medienkomponenten (FFmpeg / libmpv-2)

**Vorbereitung:** Einen vollständigen statischen Windows-Build über [FFmpeg](https://ffmpeg.org/download.html) herunterladen und entpacken (für MP3 mit libmp3lame). Für ExTREME_DJ zusätzlich einen passenden Windows-libmpv-Build über [mpv](https://mpv.io/installation/) herunterladen und entpacken. Eine 64-Bit-Python-Installation benötigt die passende 64-Bit-DLL. Nicht den normalen mpv-Player mit der DLL verwechseln.

1. EINSTELLUNGEN öffnen und **FFMPEG_&_LIBMPV-2** ausklappen.
2. **FFMPEG BIN-ORDNER AUSWÄHLEN** anklicken. Den Ordner auswählen, der alle drei Dateien `ffmpeg.exe`, `ffplay.exe` und `ffprobe.exe` enthält. Ein Dialog für den Ordner genügt; einzelne Dateien müssen nicht separat ausgewählt werden. Nur die drei benötigten Dateien werden nach `external/ffmpeg/` kopiert.
3. **LIBMPV-2.DLL AUSWÄHLEN** anklicken und `libmpv-2.dll` auswählen. Die DLL wird getrennt von FFmpeg nach `external/libmpv/` kopiert.
4. Die Prüfung startet automatisch; beim nächsten Programmstart werden vorhandene Komponenten erneut geprüft. Grün im Footer bedeutet erfolgreiche Start-/API-Prüfung aller erforderlichen Dateien. Einzelheiten und Fehler sind im Accordion und als Tooltip sichtbar. Eine fehlende oder defekte Datei wird nicht als bereit gezählt.

Nur vertrauenswürdige Windows-Builds verwenden: Die Prüfung führt die ausgewählten Programme unter den normalen Benutzerrechten aus und lädt die DLL in einem getrennten Python-Prozess. Für FFmpeg ist ein eigenständig lauffähiger (statischer) Windows-Build vorgesehen; bei Builds mit nicht vorhandenen zusätzlichen DLL-Abhängigkeiten schlägt die Startprüfung fehl. libmpv muss zur Architektur der verwendeten Python-Installation passen und alle notwendigen Abhängigkeiten auflösen können. Es werden ausschließlich die vier angeforderten Dateien importiert, keine zusätzlichen DLLs. Die Prüfungen sind keine vollständigen Medienwiedergabe-/Konvertierungstests und keine Sicherheitsprüfung der Binärdateien.

Die Dateien werden nicht mit diesem Release ausgeliefert, sondern lokal vom Nutzer bereitgestellt. Sie werden weder in das globale PATH eingetragen noch in die Datenbank geladen. Der Ordner `external/` ist in `.gitignore` ausgeschlossen (außer `.gitkeep`); beim Aktualisieren des Projekts vorhandene externe Dateien behalten. ExTREME_DJ nutzt `ffmpeg.exe`, `ffprobe.exe` und `libmpv-2.dll`; `ffplay.exe` ist Teil des bestehenden vollständigen FFmpeg-Imports, wird für diese Wiedergabe aber nicht benötigt. MP3_TRIMMER nutzt FFmpeg und FFprobe sowie Qt Multimedia. MP4_CONVERTER benötigt FFmpeg und FFprobe mit libmp3lame. Offizielle Quellen: [FFmpeg](https://ffmpeg.org/download.html), [mpv](https://mpv.io/installation/).

## Werkzeugstatus

| Symbol | Werkzeug | Funktion | Status |
| :---: | --- | --- | --- |
| <img src="docs/images/guide.png" width="48" alt="ANLEITUNG"> | [ANLEITUNG](#anleitung) | Bedienung, Abhängigkeiten, Medieninstallation | Aktiv · erster Hauptbutton |
| <img src="docs/images/image.png" width="48" alt="BILD_KONVERTER/KOMPRESSOR"> | [BILD_KONVERTER/KOMPRESSOR](#bild_konverterkompressor) | Konvertieren, komprimieren, zuschneiden | Aktiv |
| <img src="docs/images/bookmark.png" width="48" alt="BOOKMARK_MANAGER"> | [BOOKMARK_MANAGER](#bookmark_manager) | Browser-Lesezeichen verwalten | Aktiv |
| <img src="docs/images/dj.png" width="48" alt="ExTREME_DJ"> | [ExTREME_DJ](#extreme_dj) | Zwei Decks, Video, Playlist, Übergänge | Aktiv |
| <img src="docs/images/audio.png" width="48" alt="MP3_TRIMMER"> | [MP3_TRIMMER](#mp3_trimmer) | Samplegenauer MP3-Schnitt | Aktiv |
| <img src="docs/images/video.png" width="48" alt="MP4_CONVERTER"> | [MP4_CONVERTER](#mp4_converter) | MP4 → MP3, Tags und Cover | Aktiv |
| <img src="docs/images/calculator.png" width="48" alt="RECHNER"> | [RECHNER](#rechner) | Beliebig lange Ganzzahlen | Aktiv |
| <img src="docs/images/prompt.png" width="48" alt="SHORT_PROMPTS"> | [SHORT_PROMPTS](#short_prompts) | Kurzprompts suchen und kombinieren | Aktiv |
| <img src="docs/images/table.png" width="48" alt="TABLEVIEWER"> | [TABLEVIEWER](#tableviewer) | CSV-/TXT-Tabellen anzeigen und durchsuchen | Aktiv |
| <img src="docs/images/text.png" width="48" alt="TEXT_WRITER"> | [TEXT WRITER](#text-writer) | A4-Texteditor und Schriftformatierung | Aktiv · BETA_VERSION |
| <img src="docs/images/count.png" width="48" alt="ZEICHENZÄHLER"> | [ZEICHENZÄHLER](#zeichenzähler) | Unicode-Textstatistik, Worthäufigkeit und Dokumentimport | Aktiv · NEW |

## BILD_KONVERTER/KOMPRESSOR

1. Werkzeug öffnen und über **BILDER HINZUFÜGEN** eine oder mehrere Bilddateien auswählen. Alternativ **ORDNER HINZUFÜGEN** oder Drag-and-drop von Dateien und Ordnern in die Übersicht verwenden. Ordner werden nicht rekursiv durchsucht und natürlich sortiert. Die linke, scrollbare Kartenübersicht (2/3 der Fensterbreite bei normaler Fenstergröße) zeigt Thumbnail, Dateiname, Dateigröße, Pixelmaße, Format und Ergebnis. Checkboxen markieren einzelne Bilder; **ALLE AUSWÄHLEN** / **ALLE ABWÄHLEN** ändern sämtliche Markierungen. **AUSWAHL ENTFERNEN** entfernt nur markierte Karten, **ALLE ENTFERNEN** alle Karten. Keine dieser Aktionen löscht Originaldateien.
2. Rechts (1/3) über animierte Auswahlbuttons Originalformat zur reinen Komprimierung oder PNG, JPEG, JPG, WEBP oder ICO auswählen. WEBP ist standardmäßig vorausgewählt. PNG und WEBP bieten standardmäßig den Erhalt vorhandener Transparenz; optional wird der Hintergrund bewusst weiß hinterlegt. Eine automatische Freistellung und eine automatische Entfernung nichttransparenter Bildhintergründe sind nicht Bestandteil dieses Werkzeugs.
3. Kompression ist optional und standardmäßig mit 50 % aktiviert. Weitere Zielwerte: 20 % und 80 % (bezogen auf die Originaldateigröße). Die drei Prozentbuttons passen sich der verfügbaren Breite an und bleiben vollständig lesbar. **LEGE LOS** startet die ausgewählten, gültigen Bilder nacheinander. Das Ergebnis meldet die tatsächlich erzielte Ersparnis bzw. Mehrgröße, SSIM (wo anwendbar) und ob das Ziel erreicht wurde. Die Ergebnisstatistik zeigt außerdem Dauer, geschätzte Restzeit, Gesamtgröße und Qualitätsschutzfälle. Unter **QUALITÄTSSCHUTZ** ist standardmäßig ADAPTIV · SSIM ≥ 0,98 gewählt; STRIKT VERLUSTFREI kann separat aktiviert werden.
4. Ausgabe: `Desktop/ExTREM_PICS` (Windows-Desktop wird über Qt StandardPaths bestimmt). Der Ordner wird beim Start der Verarbeitung erstellt und kann mit **AUSGABEORDNER ÖFFNEN** direkt geöffnet werden. Gleichnamige Dateien erhalten einen Nummernzusatz; Originale und bereits vorhandene Ausgaben werden nicht überschrieben.
5. **ABBRECHEN** oder Schließen des Werkzeugs beendet den aktiven Codec-Prozess direkt, leert die Warteschlange und entfernt dessen temporäre Dateien. Die Ausgabe wird erst nach regulärer Prozessbeendigung im Zielordner veröffentlicht (ohne Überschreiben); bereits vorher veröffentlichte Dateien bleiben erhalten. Nach dem Abbruch kann die Auswahl erneut verarbeitet werden. Eine normale Abbruchaktion löscht keine Originale.
6. **UMBENNEN** öffnet die markierten Bilder bzw. bei fehlender Markierung alle geladenen Bilder. Neben jedem Namensfeld stehen das aktuelle Thumbnail (einschließlich Zuschnitt) und die separat angezeigte Endung. SPEICHERN aktualisiert die Bildkarte und legt den späteren Ausgabestamm fest; die gewählte Konvertierung bestimmt weiterhin die tatsächliche Dateiendung. Gleichnamige Ausgaben erhalten Nummernzusätze.
7. **ZUSCHNEIDEN** öffnet die markierten gültigen Bilder bzw. ohne Markierung alle gültigen Bilder. Bild links auswählen. Breite und Höhe über Schieberegler einstellen; den Rahmen an acht Griffen mit der linken Maus ändern oder innerhalb des Rahmens verschieben. Mit rechter Maustaste ziehen oder BILD VERSCHIEBEN aktivieren, um das Foto relativ zum Rahmen zu bewegen. RAHMEN ZURÜCKSETZEN stellt den vollständigen Ausschnitt wieder her. SPEICHERN übernimmt alle bearbeiteten Ausschnitte in die Bildkarten; deren Pixelmaße und Vorschau werden neu berechnet. Die angezeigte Originalgröße bleibt die Dateigröße der Quelldatei. Alle Koordinaten beziehen sich auf das EXIF-orientierte Original in voller Auflösung, nicht auf die verkleinerte Vorschau. Die Bearbeitung verändert nur den späteren Ausgabestand, nicht die Quelldatei. Mehrbild-, Animations- und ICO-Quellen sind vom Zuschnitt ausgeschlossen. Der gewählte Qualitätsmodus gilt auch für Ausschnitte.

### Qualität und Formatgrenzen

- **Adaptiv (Standard):** Der aus LETZ_FETZ 1.20.0 übernommene Encoder-Kern prüft PNG-Palettenreduktion, JPEG-/WEBP-Qualitätsstufen und verlustfreie Kodierungen. Die Zielgrößensuche arbeitet mit parallelen Stützstellen; der ausgewählte Kandidat wird dekodiert und mit der vorbereiteten Bildreferenz über gewichtete Farb-SSIM (Y:Cb:Cr = 6:1:1, 8 × 8-Fenster) verglichen. Es werden nur Kandidaten ab 0,98 akzeptiert; bei unerreichbarer Qualitätsgrenze wird ein zulässiger Rückfall verwendet oder die Ausgabe abgelehnt. Die SSIM-Grenze ist keine Garantie für Pixelgleichheit oder unsichtbare Abweichungen. Bei PNG/WEBP mit Transparenz bleibt der Alphakanal exakt erhalten. Die mögliche Dateigrößenreduktion hängt vom Bild ab; eine allgemeine Zielgarantie existiert nicht.
- **Strikt verlustfrei (standardmäßig deaktiviert):** Der bestehende Encoder prüft dekodierte RGBA-Kanäle einschließlich unsichtbarer RGB-Werte auf Pixelgleichheit. PNG und WEBP bleiben in diesem Modus pixelidentisch zur vorbereiteten Referenz; JPEG-Neukodierungen werden nur bei Pixelgleichheit akzeptiert. Transparente JPEG-Vorlagen werden im strikten Modus abgelehnt. Bei unverändertem Format kann das Original unverändert übernommen werden. Bewusst gewählter Zuschnitt, Hintergrundänderung und ICO-Skalierung verändern die Bilddaten vor der Qualitätsprüfung.
- JPEG/JPG: im adaptiven Modus reguläre JPEG-Qualitätsstufen; Transparenz wird bewusst auf Weiß gesetzt. Bei unverändertem JPEG werden, wenn möglich, die Original-Quantisierungstabellen berücksichtigt. JPEG und JPG unterscheiden sich nur in der Ausgabeendung.
- ICO: ausschließlich quadratisches PNG/WEBP ab 600 × 600 px mit tatsächlicher Transparenz. Das 32-Bit-RGBA-Windows-Icon enthält 15 Größen: 16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 128, 256 px. Jede Größe wird mit Lanczos aus dem Original skaliert und die kodierten Kanäle werden überprüft. Bei verfehltem Kompressionsziel wird optional die stärkere verlustfreie PNG-Blockkompression versucht. Historische 4-/8-Bit-Palettenvarianten sind nicht enthalten.
- Im adaptiven Modus kann 16-Bit-Graustufen-PNG bei PNG-Ausgabe unverändert in 16 Bit erhalten werden; notwendige Bittiefenwechsel für andere Formate werden gemeldet. Die Qualitätsmessung bezieht sich auf das vorbereitete Bild nach Farb-/Bittiefenkonvertierung, EXIF-Orientierung und gewähltem Zuschnitt/Hintergrund, nicht auf die unveränderte Quelle. Animationen werden bei gleichem Zielformat unverändert kopiert; bei Formatwechsel auf ein Einzelbild im adaptiven Modus wird ausdrücklich nur das erste Animationsbild übernommen. Mehrseitige TIFF-Dateien und nicht unterstützte sichere Konvertierungen werden abgelehnt. ICC und EXIF werden soweit möglich übernommen; nicht jedes Metadatum kann formatübergreifend erhalten bleiben. Nicht-sRGB-ICC-Profile werden bei ICO abgelehnt.
- Die bestehende sequenzielle Bildverarbeitung mit abbrechbarem Kindprozess bleibt erhalten. Unabhängige Encoder-/SSIM-Aufgaben werden innerhalb des aktuellen Bildes parallelisiert; CPU- und RAM-Grenzen begrenzen die tatsächlich gleichzeitig laufenden Aufgaben. Keine persistenten Qualitäts- oder Kodierungscaches. Ergebnisse werden in der Kartenübersicht und Statistik dokumentiert.

## BOOKMARK_MANAGER

Native Baumansichten für Quell- und Zielstruktur im Projekt-Metallic-Design. Mehrfachimport per Dateidialog oder Drag-and-drop lokaler HTML-/HTM-Dateien auf die Seite und beide Baumansichten. Titel, vollständige URL (bei Platzmangel als Tooltip) und eingebettete Favicons werden dargestellt; ohne verwendbares eingebettetes Icon erscheint das Projektlogo. Kopieren, Drag-and-drop innerhalb der Zielstruktur bzw. aus der Quelle, Ordner, Umbenennen, Verschieben, Löschen, Duplikatmarkierung und Export bleiben erhalten. Doppelklick öffnet HTTP-/HTTPS-Weblinks im Standardbrowser. HTML bleibt ausschließlich das externe Browser-Dateiformat; keine externen Icon-Abfragen.

## ExTREME_DJ

### Konzeption und Entwicklungsphilosophie

ExTREME_DJ wurde mit dem Ziel entwickelt, einen bewusst auf das Wesentliche reduzierten Musik- und Videoplayer für die lokale Medienwiedergabe bereitzustellen. Im Mittelpunkt stehen eine übersichtliche Bedienoberfläche, ein klarer Funktionsumfang und die unkomplizierte Wiedergabe eigener MP3- und MP4-Dateien. Die Entscheidung für lokale Medien anstelle einer unmittelbaren Wiedergabe über Online-Plattformen wie YouTube ermöglicht nach Einrichtung der erforderlichen Medienkomponenten einen von der Internetverbindung unabhängigen Betrieb, ohne plattformbedingte Werbeunterbrechungen oder Abhängigkeit von der Verfügbarkeit externer Streaming-Dienste.

Die Benutzeroberfläche folgt dem Prinzip der funktionalen Reduktion: Statt einer Vielzahl selten benötigter Funktionen und komplexer Einstellmöglichkeiten konzentriert sich ExTREME_DJ auf die wesentlichen Aufgaben der Musikwiedergabe, Playlist-Verwaltung und Videoausgabe. Automatische Titelwechsel und wählbare Übergänge unterstützen einen kontinuierlichen Wiedergabeablauf, ohne unnötige Eingriffe in die Bedienung zu erfordern.

Ein zentrales Gestaltungsmerkmal ist die unabhängige Entkopplung des Videofensters. Ist der Computer beispielsweise mit einem Fernseher oder einem weiteren Bildschirm im erweiterten Desktop-Modus verbunden, kann das VIDEO-Fenster auf diesen Bildschirm verschoben und dort im Vollbild dargestellt werden. Gäste können so die Musikvideos auf dem Fernseher verfolgen, während die Playlist und die Wiedergabesteuerung am Computer weiterhin zur Verfügung stehen. Auf diese Weise werden Medienpräsentation und Bedienung räumlich voneinander getrennt, ohne einen zusätzlichen Player zu benötigen.

Die Kernidee von ExTREME_DJ ist damit ein schlanker, verständlich bedienbarer Musik- und Videoplayer, der lokale Medienwiedergabe, eine übersichtliche Playlist-Steuerung und eine flexible Videoausgabe auf weiteren Bildschirmen miteinander verbindet. Diese Konzeption ist als dauerhafte Leitlinie für die Weiterentwicklung des Werkzeugs zu verstehen; sie ist unabhängig von einzelnen Releases Bestandteil der Projektdokumentation.

### Bedienung

1. Einen eigenständig lauffähigen Windows-Build von [FFmpeg](https://ffmpeg.org/download.html) und einen passenden [libmpv-Windows-Build](https://mpv.io/installation/) herunterladen. Unter EINSTELLUNGEN → FFMPEG_&_LIBMPV-2 den FFmpeg-bin-Ordner (mit `ffmpeg.exe`, `ffplay.exe`, `ffprobe.exe`) und die `libmpv-2.dll` wie oben beschrieben importieren. libmpv muss zur Architektur der Python-Installation passen und alle benötigten DLL-Abhängigkeiten auflösen können.
2. ExTREME_DJ öffnen. Eine lokale MP3- oder MP4-Datei aus dem Explorer auf DECK A oder DECK B ziehen (jeweils eine Datei pro Drop). Das Medium wird zunächst pausiert geladen. Die Plattenteller bleiben bei beiden Dateiformaten sichtbar. Bei VIDEO_ON (Standard) zeigt die separate VIDEO-Fläche das Originalvideo von MP4 bzw. die stumme Schleife Dancing_Queen.mp4 bei MP3. Bei VIDEO_OFF wird MP4 nur hörbar wiedergegeben (schwarze VIDEO-Fläche); MP3 zeigt Dancing_Queen.webp; Titelinformationen werden unabhängig davon durch die beiden Titelinfo-Checkboxen gesteuert. MP3 mit Pause hält die Schleife an; vor dem Start und nach STOP bzw. Ende erscheint das Standbild, solange ein MP3 geladen bleibt. Eine neue Datei ersetzt ausschließlich das Medium des betreffenden Decks.
3. START spielt das geladene Medium ab bzw. setzt es nach PAUSE fort. PAUSE hält es an der aktuellen Position an. STOP hält die Wiedergabe an und setzt die Position auf den Anfang zurück, ohne das Medium zu entladen. Nach Erreichen des Endes startet START das Medium erneut am Anfang. Beide Decks lassen sich gleichzeitig und unabhängig bedienen. PLAY, PAUSE und STOPP erscheinen ausschließlich als vergrößerte Symbole mit Tooltips. Bei einer Überblendung wechselt die sichtbare Quelle in der Mitte des Übergangs; bei unabhängiger gleichzeitiger Wiedergabe wird das zuletzt gestartete Deck gezeigt. Die Audioausgabe beider Decks bleibt unabhängig. Die neue Übergangsbox regelt die Lautstärke automatisch; ein manueller Mixer ist nicht enthalten. Die Playlist-Verwaltung ist integriert.
4. Unter den beiden Decks liegen die Wellenformen von A und B mit Zeitachsen in Minuten und Sekunden. Die vertikale helle Linie folgt der tatsächlichen Wiedergabeposition von libmpv (keine künstlich hochgezählte Zeit). Die Plattenteller drehen sich entsprechend der Wiedergabezeit; bei Pause oder Stop halten sie an. MP4 ohne Audiospur zeigt eine flache Zeitachse mit entsprechendem Hinweis.
5. Rechts befindet sich die separate VIDEO-Fläche oberhalb des standardmäßig angedockten Playlist-Panels. Die Videoanzeige passt sich dem verfügbaren Bereich im 16:9-Format an. Abweichende Seitenverhältnisse werden von libmpv ohne Verzerrung dargestellt. Über den Ausdock-Pfeil in der jeweiligen Panel-Titelleiste können VIDEO und PLAYLIST unabhängig entkoppelt werden. Das Symbol wechselt zum Andock-Pfeil; damit wird das Fenster an seine vorgesehene Position zurückgesetzt. Wenn beide Panels angedockt sind, steht VIDEO stets oberhalb von PLAYLIST. Bei schmaler Auflösung werden die angedockten Panels unterhalb der Decks angeordnet und bleiben ebenfalls vertikal geordnet; der DJ-Arbeitsbereich bleibt scrollbar.
6. Das Vollbild-Symbol in der VIDEO-Titelleiste wird aktiv, sobald VIDEO entkoppelt ist. Es zeigt das aktuelle Video bzw. Standbild oder Leerlauf-Logo bildschirmfüllend ohne Verzerrung im zentrierten 16:9-Bereich. Die Titelleiste und der Dockrahmen werden im Vollbild nicht gezeichnet. ESC beendet das Videovollbild und stellt die vorherige Titelleiste, Größe und Position des weiterhin entkoppelten Fensters wieder her. Anschließend kann es mit dem Andock-Pfeil wieder oberhalb der Playlist eingefügt werden. Die Deck-Bedienung, automatische Quellenwahl und Übergänge bleiben unverändert.
7. Beim Ersetzen eines Mediums oder Schließen des Werkzeugs werden die betreffenden Wiedergabe- und Analyseprozesse beendet. Der gemeinsame stumme Bildprozess wird bei VIDEO_OFF oder beim Schließen ebenfalls beendet. Beim globalen Beenden werden beide Decks und beide gegebenenfalls entkoppelten Fenster geschlossen. Die Originaldateien bleiben unverändert.

### PLAYLIST

1. Eine oder mehrere lokale MP3-/MP4-Dateien aus dem Explorer in die Liste ziehen. Die Reihenfolge entspricht der vom Explorer gelieferten Dateireihenfolge; sie kann per Maus verändert werden. Gleichnamige Dateien und bewusst mehrfach hinzugefügte Titel bleiben getrennte Einträge. Ungültige Dateitypen oder nicht vorhandene Dateien werden nicht übernommen.
2. Die ersten zwei Titel werden auf die verfügbaren Decks A und B verteilt und zunächst pausiert vorgeladen. PLAY auf Deck A startet die Liste; bei bereits manuell belegten Decks bleiben diese erhalten. Ein gestarteter Titel wird nicht wegen einer Sortierung neu geladen. Die sechs Übergänge bzw. NOW steuern den Wechsel weiterhin; bei ausgeschalteten Übergängen folgt der nächste Titel direkt nach dem Ende. Die frei gewordenen Decks werden automatisch aus der Warteschlange befüllt. Der tatsächliche Start des Folgetitels hängt von dessen Ladebereitschaft ab.
3. Titel mit der Maus verschieben. Die neue Reihenfolge gilt für noch nicht gestartete Titel; bereits vorgeladene, aber noch nicht gestartete Titel werden bei Bedarf neu zugeordnet. Während eines laufenden Übergangs bleibt die aktive Paarung geschützt. Gespielte Einträge bleiben als Verlauf sichtbar und werden nicht automatisch wiederholt.
4. Einzelne oder mehrere Einträge (Strg/Umschalt) markieren und mit dem Papierkorb-Symbol entfernen. Das Listen-X-Symbol leert die gesamte Playlist. Noch nicht gestartete, entfernte Vorladungen werden entladen; laufende oder bereits gestartete Titel bleiben manuell bedienbar. Ein bereits ausgelöster Übergang darf zu Ende laufen. Die Originaldateien bleiben unverändert. Manuelles PAUSE/STOP unterbricht die automatische Fortsetzung; mit PLAY kann sie erneut gestartet werden.
5. Metallic-Zeilen mit eigener Nummernspalte und farbiger Statuszeile; lange Dateinamen werden mit Auslassungspunkten gekürzt und bleiben im Tooltip vollständig lesbar. Horizontaler Scrollbalken deaktiviert, vertikaler Scrollbalken nur bei Bedarf. Status: WARTET, LÄDT, BEREIT, SPIELT, PAUSE, GESPIELT oder FEHLER; bei zugeordneten Titeln wird DECK A/B angezeigt. Fehlerhafte Titel werden übersprungen; fehlen FFmpeg oder libmpv, bleiben ausstehende Titel erhalten und werden nach Import erneut berücksichtigt. Die aktive Warteschlange wird beim Schließen des Werkzeugs verworfen; ausdrücklich gespeicherte JSON-Playlists bleiben erhalten. Keine Speicherung in einer Datenbank.
6. In der PLAYLIST-Titelleiste auf die Diskette klicken, einen JSON-Dateinamen wählen und speichern. Zum Wiederherstellen den offenen Ordner anklicken und eine JSON-Datei wählen. Beide Dialoge starten im Hauptordner-Unterverzeichnis `PLAYLISTS/`. Die Original-Medien müssen weiterhin am gespeicherten Pfad liegen. Fehlende Dateien werden gemeldet; gültige Titel ersetzen die aktuelle Liste. Die Wiedergabezustände werden nicht gespeichert.

### ÜBERGANG

1. Zwei Medien laden und genau ein Deck starten. Die Übergänge sind beim Öffnen des Werkzeugs standardmäßig aktiviert; Standardmodus ist der lineare Crossfade mit 5 Sekunden.
2. In der mittleren Box einen der sechs Kurvenbuttons auswählen. Die durchgezogene Kurve im Symbol bezeichnet das ausgehende, die gestrichelte das eingehende Deck. Die ausgewählte Kurve wird rot hervorgehoben; der Name steht unter den Buttons.
3. Mit dem Schieberegler die Dauer auf 1–20 Sekunden einstellen. Die Zeitbereiche und Kurven werden in beiden Waveforms sofort angepasst. Vor dem ersten START wird A → B als Vorschau gezeigt; tatsächlich bestimmt das laufende Deck die Richtung.
4. Die Überblendung startet automatisch am Ende des laufenden Liedes, sofern das andere Deck ein bereit geladenes Medium enthält. Der Doppelpfeil **NOW** startet sie früher. Ein pausiertes Zielmedium setzt an seiner Position fort, ein beendetes beginnt erneut am Anfang. Wenn beide Decks unabhängig spielen, wird kein automatischer Wechsel ausgelöst.
5. Nach dem Wechsel spielt das Zieldeck mit normaler Lautstärke weiter; das Ausgangsdeck wird gestoppt und auf den Anfang zurückgesetzt. Es wird nicht automatisch erneut abgespielt. Bei manueller Deck-Belegung ermöglicht ein neuer Upload, manuelles START oder ein weiterer manueller NOW-Wechsel die erneute Verwendung. Bei Playlist-Titeln wird das freie Deck stattdessen entladen und mit dem nächsten ausstehenden Titel befüllt.
6. Das Power-Symbol schaltet die Übergänge aus/ein. Ausgeschaltet sind Moduswahl, Zeitregler und NOW deaktiviert; die Playlist wechselt am Medienende ohne Überblendung. Ein laufender Übergang wird bei Deaktivierung oder manueller Deck-Bedienung abgebrochen: Das automatisch gestartete Deck pausiert, das Ausgangsdeck erhält seine normale Lautstärke zurück. Beide Positionen bleiben dabei erhalten; eine ausdrücklich angeforderte STOP-Aktion setzt zusätzlich das jeweilige Deck zurück. Ein Medienwechsel oder das Schließen des Werkzeugs beendet die betreffenden Prozesse.

7. Die erste der drei Checkboxen am Ende der Box schaltet zwischen **VIDEO_ON** und **VIDEO_OFF** um. Sie ist unabhängig von Power, NOW und der Kurvenwahl; Änderungen gelten für beide Decks ohne erneutes Laden der Musik. Ein MP4 ohne Audiospur bleibt bei VIDEO_OFF stumm und unsichtbar; seine Medienzeit wird für die Playlist beibehalten.
8. **TITELINFO_ON** (Standard): ab Sekunde 10 der Medienwiedergabe erscheint links unten das animierte Badge `Interpret | Titel`, nach 5 Sekunden wird es animiert ausgeblendet. **TITELINFO_OFF** blendet das Badge sofort aus, sofern ALL nicht aktiviert ist.
9. **TITELINFO_ALL** ist ausschließlich bei TITELINFO_OFF bedienbar und zeigt das Badge dauerhaft für das aktuelle Medium. Erneut anklicken, um alle Titelinformationen auszublenden. TITELINFO_ON setzt ALL zurück. Die Videooption und Übergangssteuerung beeinflussen diese Einstellungen nicht.

| Symbolkurve / Modus | Wirkung |
| --- | --- |
| Linearer Crossfade (Standard) | Gleichmäßige Überlappung: Pegel der beiden Decks ergänzen sich linear. |
| Equal Power | Gleichmäßiger Leistungsübergang bei unkorrelierten Signalen; bei gleichzeitig hohen Signalpegeln kann die Summe höher ausfallen. |
| S-Kurve | Sanfter Beginn und sanftes Ende. |
| Früher Einstieg | Eingehendes Lied gewinnt schneller an Lautstärke. |
| Später Einstieg | Ausgehendes Lied bleibt länger dominant. |
| Fade über Stille | Abblenden bis zur Mitte, anschließend Einblenden; die Medienzeit beider Decks läuft währenddessen weiter. |

Die geplante Zeit wird an die verfügbare Restlaufzeit beider Medien angepasst. Startbestätigung, IPC, Dekodierung, Betriebssystem und Audiogerät können den tatsächlich hörbaren Überlappungszeitraum verkürzen; die separate libmpv-Wiedergabe ist keine samplegenau synchronisierte Audio-Mixer-Engine. Wenn das Medienende vor dem möglichen Übergang erreicht wird, erfolgt ein einmaliger Wechsel ohne Überlappung, sofern das Ziel bereit ist. Die Überblendung steuert Audio, nicht die Deck-Videobilder. Es gibt keine automatische BPM- oder Beat-Synchronisierung und keinen gemeinsamen Summenlimiter.

### Medienverarbeitung und Wellenform

Die Wiedergabe verwendet je Deck einen eigenen Python-Prozess mit einer über `ctypes` angebundenen libmpv-Client-API 2. Die stumme MP3-Bildschleife nutzt bei VIDEO_ON einen separaten gemeinsamen Prozess ohne Audioausgabe und ohne Zeitpositionsmeldungen. Die MP4-Ausgabe wird an das native Windows-Handle des zugehörigen Qt-Widgets gebunden. FFprobe ermittelt die Dauer, Spuren und Interpret-/Titeltags in derselben Abfrage; FFmpeg dekodiert die erste Audiospur zu 12-kHz-Stereo-PCM für die Anzeige (nicht für die tatsächliche Wiedergabe). Zeitlich definierte Min-/Max-Amplituden werden fortlaufend aus dem Datenstrom gebildet, damit auch gegenphasige Stereosignale sichtbar bleiben. Die visuelle Hüllkurve ist eine zeitlich und frequenzmäßig reduzierte Darstellung, kein verlustfreies Audioformat. Zeitachsen und Positionslinie nutzen die tatsächliche Medienzeit; bei fehlerhaften oder ungewöhnlichen Medienzeitstempeln können Abweichungen zwischen Analyse und Wiedergabe auftreten. Die Analyse startet unmittelbar nach dem Drop, benötigt aber die tatsächliche Dekodierzeit bis zur vollständigen Wellenform. Keine Wellenform-Dateien, temporären PCM-Dateien oder Datenbanken werden erzeugt.

## MP3_TRIMMER

Native MP3-Bearbeitung mit der Audio-Engine aus LETZ FETZ 1.20.0. Benötigt PySide6 (Qt Multimedia), NumPy, FFmpeg/FFprobe und Mutagen.

1. MP3 öffnen, Titelbild, Titel und Wellenform kontrollieren.
2. Start, Ende und Cursor per Maus, Tastatur oder samplegenauer Zeiteingabe setzen. Die vollständige Datei oder den gewählten Bereich anhören und bei Bedarf stoppen.
3. Bereich exportieren: FFmpeg kodiert mit libmp3lame VBR q=0; die dekodierte Sampleanzahl wird geprüft. Mindestbereich 50 ms, bei kürzeren Dateien die vollständige Quelle.
4. Ausgabe in `Desktop/MP3_TRIMMED` mit kollisionsfreiem Namen. ID3 und Cover werden übernommen, zeitbezogene Kapitel und synchronisierte Liedtexte angepasst. Ohne Cover erscheint das Projektlogo auf Schwarz. Das Original bleibt unverändert.

Die Bereichsvorschau verwendet eine private temporäre WAV-Datei, die nach dem Stopp entfernt wird. Bei langen Bereichen sind zusätzliche Vorbereitungszeit und Speicherplatz erforderlich.

## MP4_CONVERTER

Native MP4-zu-MP3-Konvertierung mit PySide6, Pillow und FFmpeg/FFprobe; kein libmpv erforderlich.

1. Dateien, mehrere Dateien oder rekursiv Ordner importieren bzw. MP4-Dateien per Drag & Drop hinzufügen. Karten zeigen Titelbild, Interpret, Titel, Größe, Zielnamen und Fortschritt.
2. Karte anklicken (farbliche Markierung), bei Bedarf mehrere per Checkbox auswählen. **METADATEN** bearbeitet die Tags ausgewählter Quellen für die Ausgabe.
3. **UMBENENNEN** akzeptiert die gewünschten Titel-/Interpretenformate, Punkte und Emojis. Änderungen erscheinen sofort in der Kartenansicht. Ein eindeutiger Trennstrich zwischen Interpret und Titel trennt die Tags; ohne eindeutige Trennung bleibt der bisherige Interpret erhalten. Windows-unzulässige Dateinamenszeichen bleiben ausgeschlossen.
4. **MP4_TO_MP3** startet die ausgewählten Quellen sequenziell. Währenddessen können neue MP4-Dateien importiert werden; sie werden erst im nächsten Auftrag konvertiert. FFmpeg konvertiert die Standard-Audiospur per libmp3lame VBR q=0. Cover und darstellbare Tags werden übernommen.
5. Ergebnisse in der rechten MP3-Liste bzw. über **MP3-FENSTER** ansehen. **ZIELORDNER ÖFFNEN** öffnet `Desktop/ExTREME_MP3`. Namen werden bei Kollisionen automatisch ergänzt; Originale und bereits fertige Dateien bleiben beim Abbruch erhalten.

## RECHNER

Native Ganzzahl-Rechenschritte mit beliebig langen Zahlenstrings. **75 %** Arbeitsbereich, **25 %** Ziffernblock und Hauptaktionen. Eingabe- und Ausgabefelder starten einzeilig und passen ihre Höhe dynamisch an; Zeilenumbrüche verändern den Zahlenstring nicht.

| Rechenart | Funktion |
| --- | --- |
| + Addition | Summe |
| − Subtraktion | Differenz |
| × Multiplikation | Produkt |
| ÷ Division | Quotient (gegen null), Rest und Kontrollrechnung |

- Pro Rechenschritt sind vier Symbolbuttons verfügbar. Genau eine Rechenart ist aktiv; die Auswahl wird dunkelrot mit hellem rotem Rahmen hervorgehoben. Standard ist Addition.
- Das erste Eingabefeld ist initial aktiv. Per Mausklick oder Tastaturfokus ein anderes bearbeitbares Feld wählen. Der Ziffernblock fügt 0–9 am aktuellen Cursor ein, ersetzt eine Auswahl und stellt den Eingabefokus wieder her. Ein Bedienbutton-Fokuswechsel verliert die Zielzuordnung nicht. Schreibgeschützte Felder bleiben geschützt; nach deren Auswahl oder dem Entfernen des aktiven Felds muss ein bearbeitbares Feld gewählt werden.
- Tastatur und Zwischenablage bleiben nutzbar. **+ RECHENSCHRITT** übernimmt das vorige Ergebnis bzw. den Quotienten automatisch in Eingabe A. Pro Schritt sind Kopieren und Entfernen möglich; **NEU BERECHNEN** und **ALLES LÖSCHEN** wirken auf die gesamte Kette.
- Schnelle Eingaben werden 100 ms gebündelt; Operatorwechsel und manuelle Neuberechnung erfolgen direkt. Ungültige Eingaben und Division durch null werden gemeldet. Beide Arbeitsbereiche sind bei Bedarf vertikal scrollbar.

### Zahlenformate

Rechts neben DIVISION folgen in jedem Rechenschritt die vier Symbolbuttons **HEX**, **BASE64**, **BINÄR** und **DEZIMAL**. Sie stellen Eingabe A, Eingabe B und das gesamte Ergebnis einschließlich Quotient, Rest und Kontrollwert im gewählten Format dar. Unter ALLES LÖSCHEN befinden sich **HEX ANSICHT**, **BASE64**, **BINÄR** und **DEZIMAL** für die gesamte Rechenkette. Beide Gruppen verwenden metallische Farbverläufe mit der Basisfarbe `#871700` und einer hellroten Aktivmarkierung. Bei schmalen Fenstern umbrechen die Rechenart-/Formatbuttons in ihrer Reihenfolge.

| Format | Eingabe und Ausgabe | Beispiel für 255 / −255 |
| --- | --- | --- |
| DEZIMAL (Standard) | Ganzzahlstring, optionales Vorzeichen | `255` / `-255` |
| HEX | Hexadezimal, Groß-/Kleinbuchstaben und optionales `0x` bei Eingabe; Ausgabe groß, ohne Präfix | `FF` / `-FF` |
| BASE64 | RFC-4648-Standardalphabet mit Padding; minimale vorzeichenlose Big-Endian-Bytes des Betrags, externes Minuszeichen; Null = `AA==` | `/w==` / `-/w==` |
| BINÄR | Ziffern 0 und 1, optionales `0b` bei Eingabe; Ausgabe ohne Präfix | `11111111` / `-11111111` |

- Globale und lokale Wahl sind synchronisiert. Unterschiedliche lokale Formate werden als GEMISCHT angezeigt; globale Auswahl vereinheitlicht die gesamte Kette. Neue Schritte übernehmen das zuletzt einheitlich bzw. global gewählte Format. ALLES LÖSCHEN setzt auf DEZIMAL zurück.
- Bereits gültige Eingaben werden bei einem Formatwechsel wertgleich konvertiert. Leere Felder bleiben leer. Ist eine zu konvertierende Eingabe ungültig, wird der gesamte Wechsel abgebrochen, ohne Eingaben oder Formate teilweise zu verändern. Nachfolgende Zwischenwerte werden aus der laufenden Berechnung direkt übernommen, nicht aus einem Ergebnis-Cache.
- BASE64 ist eine Bytekodierung, kein Stellenwertsystem zur Basis 64 und keine Kodierung des Dezimaltexts. `+` und `/` gehören zum Alphabet; `-` kennzeichnet einen negativen Zahlenwert. Groß-/Kleinschreibung und korrektes Padding sind relevant. Die Rechenarten arbeiten in allen Modi mit Python-Ganzzahlen. Im Binärmodus sind am Ziffernblock nur 0 und 1 aktiv; Buchstaben, Vorzeichen und Base64-Padding werden per Tastatur oder Zwischenablage eingegeben.

### CSV-Download

**DOWNLOAD** steht rechts in der RECHNER-Kopfzeile. Der Button berechnet die gesamte Kette einmal direkt neu und speichert `calculator.csv` über den von Qt ermittelten Desktop-Pfad (auch bei umgeleitetem Windows-Desktop). Kein Speicherdialog. Eine vorhandene gleichnamige Datei wird bei erfolgreichem atomarem Schreiben ersetzt. Ungültige bzw. fehlende Rechenschritte, ein nicht verfügbarer Desktop oder Schreibfehler werden gemeldet; ein abgebrochener Export ersetzt keine vorhandene Datei.

Die CSV verwendet UTF-8 mit BOM, Semikolon als Trennzeichen, Anführungszeichen um alle Felder und CRLF-Zeilenenden. Eine Kopfzeile und genau eine physische Datenzeile je Rechenschritt enthalten Schritt, Format, Eingabe A, Rechenart, Eingabe B, Ergebnis/Quotient, Rest und Kontrollwert (die beiden letzten Felder bleiben bei Nichtdivision leer). Numerische Werte werden im jeweiligen Schrittformat ohne Rundung exportiert; bei Tabellenprogrammen die Zahlenspalten ausdrücklich als Text importieren, damit führende Zeichen und Langzahlen nicht automatisch interpretiert werden.


## SHORT_PROMPTS

Native Kategoriebaumansicht links (80 % des horizontalen Arbeitsbereichs), Promptgenerator rechts (20 %), Suche oberhalb des Promptgenerators, Auf-/Zuklappen, Hinzufügen/Löschen und Kopieren. Bei kleinen Fenstern ist der Generatorbereich scrollbar. Beide Baumspalten sind gleich breit (50/50), Beschreibungen und Kurzprompts mehrzeilig. Das Kopiersymbol rechts neben dem jeweiligen Prompt kopiert nur diesen. Doppelklick fügt den Prompt am Ende des Generators ein; mehrere Prompts werden durch Leerzeichen getrennt. Bestehende JSON-Datei und atomare Speicherung bleiben erhalten.

## TABLEVIEWER

Native QTableView mit direktem CSV-/TXT-Import, automatischer Trennzeichenerkennung, Seitensteuerung, Suche, Spaltenauswahl und Trefferansicht. Die sichtbaren Spalten verteilen sich auf die Fensterbreite; die Zeilenhöhen folgen dem vollständigen, mehrzeilig dargestellten Inhalt. Auch lange Zahlenstrings mit führenden Nullen bleiben als Text erhalten. Zusätzliche Datenfelder erhalten Spaltennamen statt abgeschnitten zu werden. Bei extrem vielen Spalten horizontal, bei sehr langen Zeilen vertikal scrollen. Keine persistenten Suchindizes oder Ergebnis-Caches.

## TEXT WRITER

Native Beta-Werkzeugseite im vorhandenen schwarzen/dunkelroten Metallic-Design. Der Hauptbutton und die Kopfzeile zeigen **BETA_VERSION**. Der Arbeitsbereich teilt sich horizontal in 75 % Texteditor und 25 % Aktionsbereich; Abstände zwischen den Layoutbereichen werden separat berücksichtigt. Rechts befindet sich ausschließlich der deaktivierte Platzhalter **IN ARBEIT** als rechteckiger 50 × 50 px großer Button mit Symbol und zweizeiliger Beschriftung. Weitere Werkzeuge sind für diese Version nicht beauftragt.

### Schreiben und Formatieren

Die Formatierungsleiste liegt oberhalb der scrollbaren A4-Arbeitsfläche und bleibt beim Scrollen sichtbar. Text kann eingegeben, ausgewählt und mit den nativen Qt-Bearbeitungsfunktionen bearbeitet werden. Schriftänderungen betreffen die aktuelle Auswahl oder, bei leerer Auswahl, die nachfolgende Eingabe. Schriftgröße und Schriftfamilie sind voneinander unabhängig; die Symbolbuttons schalten ihre jeweilige Eigenschaft um, ohne andere Eigenschaften absichtlich zu überschreiben.

| Bedienelement | Funktion |
| --- | --- |
| SCHRIFTARTEN | Native Systemschriftfamilien mit Schriftvorschau im Auswahlmenü. Die Auswahl ist von den tatsächlich installierten Schriften abhängig. |
| SCHRIFTGRÖSSE | 46 auswählbare Pixelgrößen (5–50 px, Schrittweite 1); Standard 16 px. |
| B | Fettschrift ein-/ausschalten. |
| I | Kursiv ein-/ausschalten. |
| U (unterstrichen) | Unterstreichen ein-/ausschalten. |
| S (durchgestrichen) | Durchstreichen ein-/ausschalten. |
| AUSRICHTEN | Symbol der aktuellen Ausrichtung. Klick öffnet Linksbündig (Standard), Mittig, Rechtsbündig und Blocksatz; wirkt auf den Cursorabsatz bzw. alle berührten ausgewählten Absätze. |
| LISTENERSTELLUNG | Symbol der aktuellen Listenart. Rechtsklick wählt 1, 2, 3 / - / + / o / I, II, III / A, B, C / a, b, c. Standard: Zahlen. Linksklick erstellt eine Liste bzw. eine weitere Ebene. |

Die Formatleiste folgt der aktuellen Cursorformatierung. Standard-Tastaturaktionen wie Auswahl, Kopieren, Einfügen, Rückgängig und Wiederholen übernimmt der native Qt-Textcontroller. Die Beta ist auf normalen formatierten Text ausgerichtet; eingebettete Bilder, komplexe Tabellen, exakte Word-Formatkompatibilität und Dateiformate sind nicht Bestandteil des Funktionsumfangs.

### Listen und Lineal

Listen werden je Ebene um 28 logische px eingerückt. Ein erneuter Linksklick im Listentext am Ende eines Eintrags erstellt eine eingerückte Unterliste, ohne den Eltern-Eintrag zu entfernen; markierte Absätze können direkt als Liste bzw. Unterliste formatiert werden. Rechtsklick auf LISTENERSTELLUNG wählt außerhalb einer Liste die nächste Listenart, innerhalb einer Liste ändert er deren Art. Nummerierung, Buchstaben und römische Zahlen folgen der nativen Qt-Listennummerierung; die drei exakten Zeichen `-`, `+` und `o` werden als native Listen mit eigener sichtbarer Markierung dargestellt. LISTENMODUS erscheint unmittelbar links neben BETA_VERSION, wenn der Cursor in einer Liste steht. Zwei aufeinanderfolgende Return-Eingaben beenden den Listenmodus am neuen Absatz; alternativ Rechtsklick → Listenmodus beenden. Letzteres beendet die Liste an der Cursorposition, ohne vorherige Einträge zu entfernen. Qt-Nummerierung und eigener Marker können sich beim Kopieren als Klartext von der Bildschirmdarstellung unterscheiden.

Das horizontale Lineal steht zwischen Formatleiste und A4-Editor und folgt der horizontalen Seitenverschiebung. Klick oder Ziehen des roten Markers setzt den linken Absatzeinzug in logischen Pixeln; die Skala zeigt Zentimeter ab dem linken Seitenrand für den Text. Der Einzug wird nach dem Loslassen auf den Cursorabsatz oder die ausgewählten Absätze angewandt und bei Return an den nächsten Absatz vererbt. Ein positiver Linealeinzug setzt den Absatz linksbündig, damit die Schreibposition der Markierung entspricht. Doppel-Return setzt den Einzug im neuen Absatz zurück; Rechtsklick auf das Lineal bzw. den Marker → Einzug zurücksetzen setzt den aktuellen Absatz zurück. Bei gemeinsam aktivem Listenmodus beendet Doppel-Return beide Modi. Der Einzug bzw. die maximale Listentiefe ist auf die verfügbare Schreibbreite begrenzt; mindestens 64 logische px bleiben für den Text frei. Vorherige Absätze werden beim Doppel-Return nicht umformatiert.

### A4-Seitenlayout

| Eigenschaft | Wert |
| --- | --- |
| Papierformat | DIN A4, Hochformat, 210 × 297 mm |
| Logische Bildschirmgeometrie | 794 × 1123 px bei 96 logischen dpi (auf ganze Pixel gerundet) |
| Seitenränder | 25,4 mm bzw. 96 logische px auf allen vier Seiten |
| Abstand der Blattkanten | 24 logische px |
| Seitenfluss | Ein durchgehendes QTextDocument mit nativem Qt-Zeilen- und Seitenumbruch |

Das Textlayout erhält eine feste Seitenbreite und eine Seitenhöhe einschließlich visuellen Zwischenraums. Die Ränder des Textdokuments reservieren auf jeder Seite sowohl den Seitenrand als auch je einen halben Zwischenraum. Die getrennt gezeichneten weißen Blätter entsprechen dadurch der A4-Geometrie. Text soll automatisch auf die nächste Seite fließen, ohne künstliche Absatzzeichen, getrennte Textfelder oder Kopieren zwischen Seitendokumenten. Die Blätter werden untereinander dargestellt; bei geringer Fensterbreite kann horizontal gescrollt werden. Bildschirmdarstellung in logischen Pixeln, keine Zusicherung einer physischen 1:1-Millimetergröße auf jedem Monitor. Kopf- und Fußränder sind freigehalten; bearbeitbare Kopf-/Fußzeilen, Drucken, Speichern und Export sind in dieser Beta nicht enthalten. Beim Schließen der Werkzeugseite wird der Entwurf verworfen.

## ZEICHENZÄHLER

Native Werkzeugseite im vorhandenen schwarzen/dunkelroten Metallic-Design. Die Eingabe belegt 40 %, die Statistik 60 % der horizontalen Arbeitsfläche. In kleinen Fenstern bleiben die Statistik und Aktionsleiste scrollbar. Texte, Unicode-Zeichen, Emojis und beliebig lange Zahlenstrings werden als Text behandelt; Zahlen werden weder interpretiert noch umgerechnet. Führende Nullen bleiben erhalten.

### Bedienung

1. Text direkt eingeben oder über die Zwischenablage einfügen. Nach einer kurzen Eingabepause werden sämtliche Kennzahlen automatisch neu berechnet. Während einer laufenden Analyse wird der Aktualisierungsstatus angezeigt.
2. **HÄUFIGSTE WÖRTER** zeigt alle unterschiedlichen Wörter, absteigend nach Anzahl, bei Gleichstand alphabetisch. Zu jedem Wort erscheinen ein Balken auf der absoluten 0–100-%-Skala, die Anzahl und der prozentuale Anteil an allen Wörtern (zwei Dezimalstellen; positive Anteile unter 0,005 % als `< 0,01 %`). Ein Wort mit 100 % füllt den gesamten Balken; der häufigste Begriff wird nicht künstlich auf 100 % normiert.
3. Unter der Tabelle stehen **DATEI ÖFFNEN**, **KOPIEREN** und **LEEREN** mit Ordner-, Kopier- und Papierkorbsymbol im bereits vorhandenen Metallic-Akzent `#871700`. Kopieren übernimmt den gesamten Eingabetext unabhängig von der Auswahl. Leeren setzt die Eingabe und alle Kennzahlen zurück.

### Zählregeln

| Kennzahl | Definition |
| --- | --- |
| ZEICHEN | Unicode-Codepunkte einschließlich Leerraum und Zeilenumbrüchen; kombinierte Zeichen und Emoji-Sequenzen können aus mehreren Codepunkten bestehen. Qt normalisiert Absatztrenner auf LF. |
| WÖRTER | Unicode-alphanumerische Tokens einschließlich Zahlenstrings; innere Apostrophe und Bindestriche verbinden Teile eines Wortes. Kombinierende Zeichen bleiben beim Wort erhalten. |
| OHNE LEERZEICHEN | Zeichen ohne sämtliche Unicode-Leerraumzeichen, auch Tabs und Zeilenumbrüche. |
| ABSÄTZE | Nichtleere logische Zeilen; optische Umbrüche der Eingabefläche zählen nicht. |
| BUCHSTABEN | Unicode-Buchstaben nach `str.isalpha()`. |
| ZAHLEN | Einzelne Unicode-Ziffern nach `str.isdigit()`, nicht die Anzahl numerischer Werte. |
| LESEZEIT | Schätzung mit 200 Wörtern/min, auf volle Sekunden aufgerundet. |
| SPRECHZEIT | Schätzung mit 130 Wörtern/min, auf volle Sekunden aufgerundet. |

Für Worthäufigkeiten wird ausschließlich die Wortdarstellung Unicode-NFC-normalisiert und mittels `casefold()` groß-/kleinschreibungsunabhängig zusammengefasst. Der Eingabetext bleibt unverändert. Leerer Text ergibt null für sämtliche Kennzahlen.

### Dokumentimport und Grenzen

| Dateiformat | Verarbeitung |
| --- | --- |
| TXT | UTF-8, UTF-16/32 mit BOM, Erkennung häufiger BOM-loser UTF-16/32-Varianten; Windows-1252/Latin-1 als Fallback. |
| DOCX (Microsoft Word / Google Docs) | Direkte lokale XML-Extraktion aus dem Word-Archiv; Haupttext, Tabellenzellen, Hyperlinktexte, Textfelder, Kopf-/Fußzeilen und Fuß-/Endnoten. Tabulatoren und Textumbrüche werden übernommen. Zusatzbereiche werden einmalig nach dem Haupttext durch Leerzeilen getrennt angefügt. |
| DOC (älteres Microsoft Word) | Optional lokal installiertes [LibreOffice](https://www.libreoffice.org/download/download-libreoffice/) erforderlich. Automatische Headless-Konvertierung in ein temporäres DOCX, anschließend Textimport und Bereinigung. Alternativ in Word als DOCX speichern. |
| Google Docs | In Google Docs **Datei → Herunterladen → Microsoft Word (.docx)** wählen und die heruntergeladene Datei öffnen. `.gdoc` ist ein Cloud-Verweis, kein lokales Textdokument. Kein Cloudzugriff, keine Anmeldung oder Dokumentübertragung. |

Originaldateien werden nicht verändert. Bilder, eingebettete Objekte, Kommentare, gelöschte Überarbeitungen, automatisch erzeugte Nummerierungen und nicht gespeicherte Feldwerte sind keine auslesbaren Klartextbestandteile. DOCX-Formatierung wird bewusst nicht übernommen. Eingebettete `altChunk`-Inhalte, beschädigte oder geschützte Dokumente können einen erneuten Export als reguläres DOCX erfordern; Fehler werden gemeldet, bisheriger Text bleibt erhalten. Bei DOC-Konvertierung können formatabhängige Abweichungen auftreten.

## ANLEITUNG

Erster Hauptbutton, Buchsymbol und native Toolbox-Seite. Zwölf beim Öffnen geschlossene Accordions: elf Hauptbuttons (einschließlich ANLEITUNG und TEXT WRITER als Beta-Werkzeug), zusätzlich FFMPEG & LIBMPV-2. Beschreibt Zweck, Bedienung, Funktionen, Abhängigkeiten und Einschränkungen. Der Medienabschnitt enthält die schrittweise Installation mit verlinkten Downloadquellen, Import der drei EXE-Dateien und der DLL, Dateipfaden, Statuskontrolle und Fehlerhilfe. Keine externen Medienkomponenten zum Lesen der Anleitung erforderlich.

## Projektstruktur

```text
ExTREME_TOOLBOX/
├── main.py                      # Anwendungseinstieg
├── ExTREME_TOOLBOX.bat           # Windows-Starter
├── requirements.txt
├── README.md
├── PLAYLISTS/                   # JSON-Playlist-Dateien (initial leer)
├── docs/images/                 # Lokale Dokumentationsgrafiken
├── app/
│   ├── config.py                # Projektname, Version, zentrale Pfade
│   ├── actions/                 # Je Benutzeraktion ein Python-Modul
│   ├── backend/                 # Datenbank, CPU, Shortcut, Auflösung, Abhängigkeiten, Medienimport
│   │   └── media/               # PE-Prüfung, Startprüfung, DLL-API-Prüfung, sichere Übernahme
│   ├── tools/
│   │   ├── images/             # Native Qt-Bildverarbeitung mit Pillow, NumPy und OpenCV
│   │   │   └── adaptive/      # LETZ_FETZ-Encoder-Leiter, SSIM, Suchalgorithmus und Adapter
│   │   ├── dj/                 # Native DJ-Seite, Decks, Übergänge, libmpv-Prozess, Video/Standbild, Dock-/Vollbildsteuerung, PCM-Analyse, Wellenformen, Playlist-Controller und Zeilen-Delegate
│   │   ├── trimmer/                # MP3-Schnitt, Vorschau und Export
│   │   ├── mp4/                # MP4-Import, Konvertierung und Tags
│   │   ├── text_writer/       # A4-Texteditor, Seitengeometrie und Formatleiste
│   │   ├── zeichenzaehler/     # Native Textanalyse, Wortstatistik und Dokumentimport
│   │   ├── guide.py            # Native Anleitung und Tool-/Installationsbeschreibungen
│   │   └── web/                # Bestehender Paketpfad für native Werkzeuge
│   │       ├── page.py         # Native Werkzeugfabrik
│   │       ├── widgets.py      # Gemeinsame native Widget-Helfer
│   │       ├── wrapped.py      # Breitenabhängige Textdarstellung für Tabellen/Bäume
│   │       ├── bookmark/       # Native Baumansicht und Bookmark-Dateiformat
│   │       ├── calculator/     # Native Seite und Ganzzahllogik
│   │       ├── shortprompts/   # Native Seite, JSON und Dateilogik
│   │       └── tableviewer/    # Native Tabellenansicht und Parser
│   └── ui/
│       ├── buttons/
│       │   ├── tools/           # Je Werkzeugbutton ein Modul + Sortierung
│       │   ├── settings/        # Je Einstellungsaccordion ein Modul
│       │   ├── images/          # Bildwerkzeug-Aktionsbuttons
│       │   ├── dj/              # PLAY, PAUSE, STOPP, Übergangsmodus/NOW/Power, VIDEO_ON/OFF, TITELINFO_ON/OFF und TITELINFO_ALL, Video-/Playlist-Floating-, Vollbild-, Entfernen- und Leeren-Buttons
│       │   └── window/          # Je Fenster-/Footerbutton ein Modul
│       ├── widgets/             # Gemeinsame Qt-Bausteine und Darstellung
│       ├── home.py
│       ├── main_window.py
│       ├── settings_dialog.py
│       ├── titlebar.py
│       ├── media_controller.py   # Gemeinsamer Hintergrundjob und Status
│       ├── footer.py
│       └── styles.py
├── database/                    # Leerer Ordner, Datenbank entsteht beim Start
├── external/                    # Nutzerimport, ffmpeg/ und libmpv/ entstehen bei Bedarf
└── logos/                       # Fünf Originaldateien und Dancing_Queen.webp/.mp4
```

## Backend und Performance

Alle elf aktiven Werkzeuge starten direkt als Qt-Widgets. HTTP-Server, WebEngine-Initialisierung, Browserprofile und JSON-Übertragung zwischen UI und Server entfallen. TABLEVIEWER verwendet ein sichtorientiertes Tabellenmodell, die Suche scannt die Daten direkt. Die Duplikatprüfung sortiert temporäre Lesezeichenreferenzen. Die Berechnungen verwenden keine Datenbank, keinen Ergebnis-Cache und keinen persistenten Suchindex. Die vorhandene leere SQLite-Infrastruktur der Hauptanwendung bleibt unverändert und ist nicht Teil der Berechnungen. Version 1.8.0 reduziert unnötige Oberflächenaktualisierungen, baut Bookmark-Teilbäume vor dem Einfügen abgelöst auf und übernimmt vorhandene Icons über native Baumkopien. Die Division verwendet das bereits innerhalb derselben Berechnung gebildete Produkt erneut; keine dauerhafte Ergebnisspeicherung. Gleichformatige verkettete Zwischenwerte und CSV-Ergebnisfelder übernehmen den unmittelbar zuvor formatierten Wert aus demselben Berechnungslauf, ohne erneute Großzahlkonvertierung. Tabellenimporte und Ganzzahlberechnungen können die GUI bei großen Eingaben belasten; Medienimporte und -konvertierungen nutzen Hintergrundaufgaben; allgemeine Engpassfreiheit und reale Ladezeitgewinne sind nicht nachgewiesen.


Eigenständige Benutzeraktionen, Werkzeugbuttons und Backendfunktionen besitzen separate Module. Qt-Klassenmethoden, Darstellungs-Hilfsfunktionen und gemeinsame Widget-Bausteine bleiben bei ihrer jeweiligen Klasse bzw. Funktionseinheit. Die Bildberechnung ist in eigene Module für Qualität, Kompression, ICO, Konvertierung und Ausgabe getrennt.

ExTREME_DJ startet Wiedergabe und Medienanalyse unabhängig und parallel. Die Playlist plant nur bei Änderungen oder Zustandsmeldungen, nicht bei jeder Wiedergabeposition. Unveränderte Vorladungen bleiben bestehen. Statusänderungen aktualisieren nur die betroffenen Listenzeilen. Die Nummer wird direkt beim Zeichnen aus der aktuellen Zeilenposition ermittelt; Verschieben und Entfernen erfordern keine erneute Speicherung der Nummern oder unveränderter Statusdaten. Ein unveränderter Drag-Vorgang löst keine erneute Playlist-Planung aus. FFmpeg erhält die automatisch ermittelte Zahl verfügbarer logischer CPUs als Decoder-Threadlimit; tatsächliche Parallelität hängt vom jeweiligen Codec ab. PCM wird blockweise gelesen und in eine begrenzte Anzeigehüllkurve verdichtet, ohne eine vollständige PCM-Datei im Speicher zu sammeln. Die Darstellung fasst Amplituden nach sichtbarer Pixelspalte zusammen. Ein gemeinsamer, bedarfsgesteuerter 40-ms-Timer bündelt Wellenformaktualisierungen, sodass im Leerlauf keine periodischen Neuzeichnungen stattfinden. Layoutänderungen werden über einen einmaligen Timer zusammengefasst. Die Wiedergabeprozesse melden nur geänderte Zustände und Zeitpositionen; Windows- und Qt-Renderingzeiten sind nicht als allgemeine Performanceverbesserung gemessen.

Die Übergangssteuerung reagiert auf tatsächliche Medienpositionsmeldungen; der zusätzliche Timer läuft nur bis zur Startbestätigung. Unveränderte Gain-Werte werden nicht nochmals gesendet. `mpv_wakeup` weckt den Medienprozess bei neuen Befehlen unmittelbar auf, sodass die Leerlaufabfrage von 35 ms auf 250 ms verlängert werden kann, ohne die Reaktionszeit auf eingehende Befehle absichtlich zu verlängern. Keine neue Analyse oder Kodierung für Übergänge.

Die separate VIDEO-Fläche verwendet je Deck und für die gemeinsame MP3-Schleife eine stabile native Ausgabefläche für libmpv (`wid`). Nur die sichtbare Fläche wird bei Größenänderungen angepasst; die Darstellung wechselt bei Änderung der sichtbaren Quelle oder der Videooption. Das MP3-Standbild ersetzt das alte Logo. FFprobe liest neben den Wellenforminformationen auch die Interpret-/Titeltags; eine zusätzliche Metadatenabfrage entfällt. Das Titel-Badge wird separat als native Qt-Ebene mit geometrischer Enthüllung und Lichtreflex gerendert. Die Animation nutzt die tatsächlichen Medienpositionsmeldungen; im statischen und ausgeblendeten Zustand werden keine wiederholten Badge-Masken, Layouts oder Repaints ausgelöst. Bei VIDEO_OFF wird die Videospur von MP4 mit Audiospur deaktiviert (`vid=no`); der stumme Zusatzprozess wird beendet. MP4 ohne Audio bleibt zur Erhaltung seiner Laufzeit intern aktiv, aber unsichtbar. Bei VIDEO_ON wird der Zusatzprozess beim Laden eines MP3 pausiert vorgeladen und bleibt während anderer Quellen pausiert und meldet lediglich Zustandswechsel; keine Positionsabfragen. Der tatsächliche Ressourcenbedarf der Videodekodierung hängt von Codec und Betriebssystem ab. Die Dock-Steuerung ordnet ausschließlich die angedockten Panels neu an und vermeidet wiederholte Layout-Aufrufe bei unveränderten Zielgrößen. Für den Vollbildwechsel werden dieselben nativen Video-Widgets weiterverwendet; ein zusätzlicher Wiedergabeprozess wird nicht erzeugt. Der ESC-Fallback für das native libmpv-Fenster läuft unter Windows ausschließlich im Videovollbild.

Beim Rechner wird die Eingabezielzuordnung ereignisgesteuert gepflegt. Pro Rechenartwechsel erfolgt nur eine Neuberechnung, wenn tatsächlich ein anderer Button aktiviert wird. Die Berechnung verwendet Python-Ganzzahlen ohne Ergebnis-Cache. Formatwechsel werden gesammelt validiert, Signale bei programmgesteuerten Feldänderungen blockiert und nur geänderte Textinhalte ersetzt; der CSV-Export verwendet eine einzige frische Rechenkette. Sehr große Dezimalstrings und Qt-Textlayout bleiben naturgemäß rechen- und speicherintensiv.

Der Zeichenzähler bündelt schnelle Änderungen über einen einmaligen 160-ms-Timer. Ein einzelner Hintergrundworker bearbeitet jeweils nur die aktuelle Analyse bzw. den Import; überholte Analysen werden abgebrochen, veraltete Ergebnisse verworfen. Zeichenklassifikation erfolgt blockweise, die Häufigkeiten entstehen aus einer temporären Zählaggregation pro Aufruf. Die Tabelle verwendet ein natives Modell und zeichnet Balken nur in sichtbaren Zellen statt Einzelwidgets für jedes Wort zu erstellen. Es gibt keinen Ergebnis-Cache, Suchindex oder Datenbankzugriff. Speicher- und Sortieraufwand steigen mit der Anzahl unterschiedlicher Wörter; das Einfügen extrem langer Texte und Qt-Rendering bleiben potenzielle Engpässe.

TEXT WRITER verwendet ein einziges natives QTextDocument anstelle separater Textfelder und unterlässt das wiederholte Konvertieren oder Kopieren des Gesamttexts. Ein einziges Grafikelement enthält den Text; die Ansicht zeichnet die Blattflächen ausschließlich für den jeweils sichtbaren Bereich. Die Formatleiste aktualisiert nur abweichende Zustände. Die QGraphicsScene verwendet NoIndex, die Ansicht und das Textobjekt deaktivieren den optionalen Grafikcache. Keine anwendungseigenen Berechnungs-Caches, Suchindizes oder Datenbankzugriffe. Interne Qt-Layoutstrukturen und die Undo-Historie bleiben notwendige Bestandteile eines nativen Editors. Die neuen Absatzaktionen bearbeiten nur die betroffenen Blöcke; bei der Markerzeichnung wird per nativem Hit-Test der sichtbare Bereich aufgesucht, nicht der gesamte Text in Python durchlaufen. Lineal-Ziehen zeichnet nur eine Vorschau und löst beim Loslassen eine gebündelte Absatzänderung aus. Unveränderte Mausauswahl löst keine erneute Formatleisten-Synchronisierung aus. Sehr große Dokumente, komplexe eingefügte Inhalte und die Qt-Schrift-/Layoutverarbeitung (insbesondere native Listennummerierung) können weiterhin Laufzeitkosten verursachen; eine native Messung oder projektweite Engpassfreiheit ist nicht nachgewiesen.

## Versionsregeln

- Erste Version: `0.1.0`.
- Patch: kleine technische Anpassungen, Dokumentation, Fehlerkorrekturen.
- Minor: größere Änderungen, neue Werkzeuge oder Funktionen (0–9).
- Major: steigt beim Minor-Übertrag von 9 auf 0.
- Release 1.13.0 folgt der bereits bestehenden zweistelligen Minor-Nummerierung 1.10.x–1.12.x; die historische Übertragsregel steht dazu im Widerspruch.
- Versionsänderung nur bei einer neuen bereitgestellten Projektversion.

## Prüfstand / Einschränkungen

**Release 1.17.0 – Prüfstand:** Alle 197 Python-Dateien syntaktisch geprüft. 382 Assertions mit im Arbeitsspeicher simulierten Qt-Dokument-, Listen- und Cursor-Schnittstellen: vier Ausrichtungen, Absatzgrenzen bei Auswahl, alle sieben Listenarten, verschachtelte Listen, Kontextmenü-Ende, Beibehalten vorheriger Einträge, Einzugsgrenzen und Doppel-Return mit und ohne Liste/Lineal. Sechs statische Strukturprüfungen: Buttonreihenfolge, Badge-Reihenfolge, Linealposition, deaktivierte Grafik-Caches/NoIndex, Einzugsaktionen und aktualisierte Anleitung. Keine Testdateien gespeichert. Native PySide6-GUI-, Zeichen-, Mausinteraktions-, Undo- und Windows-Performanceprüfungen konnten nicht ausgeführt werden: PySide6 fehlt in der Linux-Prüfumgebung; auch die Installationsversuche lieferten kein verfügbares Paket. Simulationen ersetzen keinen nativen Test. Vollständige Engpassfreiheit ist nicht nachgewiesen. Technische Recherche: [QTextCursor](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QTextCursor.html), [QTextBlockFormat](https://doc.qt.io/qt-6/qtextblockformat.html), [QTextListFormat](https://doc.qt.io/qt-6/qtextlistformat.html) und [Qt-Listenrendering](https://codebrowser.dev/qt6/qtbase/src/gui/text/qtextdocumentlayout.cpp.html).

**Release 1.16.1 – Prüfstand:** Die neue Konzeption wurde mit der vorhandenen Bedienungsdokumentation und der Implementierung der lokalen Playlist- und Videofenstersteuerung abgeglichen. Die Versionsangaben, die Python-Syntax der geänderten Versionskonfiguration sowie die Vollständigkeit und Integrität des Projektarchivs wurden geprüft. Abgesehen von README.md und der Versionskonstante bleiben sämtliche Projektdateien bytegleich. Keine funktionalen Änderungen, keine neuen Laufzeit- oder Performanceprüfungen; die Einschränkungen der vorherigen Version gelten weiterhin.

**Release 1.16.0 – Prüfprotokoll:** Alle 195 Python-Dateien syntaktisch geprüft. JSON-Rundlauf mit Unicode-Pfaden, Duplikaten und Reihenfolge, atomarer Schreibfehler mit unveränderter Zieldatei, ungültige JSON-Strukturen und Pfade, leere Liste, teilweise bzw. vollständig fehlende Medien sowie Queue-Ersatz mit laufenden, vorgeladenen und überblendenden Decks geprüft. Die Decks und die MP3-Dateiexistenz wurden dabei simuliert; der MP4-Pfad verweist auf eine vorhandene Datei. 10.000 Einträge mit simulierter Dateiexistenz: genau 10.000 Pfadprüfungen, eine Queue-Planung, vollständige Reihenfolge. Simulierte Qt-Schnittstellen: Symbolbuttons, Klick-Verbindungen, Startordner, Dateidialogabbruch, Speichern/Laden, Fehleranzeige, gebündeltes Einfügen und Button-Zustände geprüft. Reihenfolge der Titelleisten-Buttons statisch geprüft. Keine Testskripte, temporären Testdaten oder Bytecode-Artefakte im Release. Recherche: offizielle Qt-for-Python-Dokumentation zu QFileDialog und Python-Dokumentation zu JSON und os.replace.

**Einschränkungen 1.16.0:** PySide6 und libmpv sind in der Linux-Prüfumgebung nicht verfügbar; die Paketquelle bot kein installierbares PySide6-Essentials. Tatsächliche native Dateidialoge, Anzeige der Buttons in angedockter/entkoppelter Ansicht und Windows-Wiedergabe wurden nicht praktisch getestet. Keine vollständige projektweite Regression oder nachgewiesene Engpassfreiheit. Auf langsamen oder nicht erreichbaren Datenträgern können Dateisystemprüfungen den Ladevorgang verzögern. Die bisherigen Windows-Medienkomponenten bleiben externe Voraussetzungen.

**Release 1.15.0 – Prüfprotokoll:** Alle 192 Python-Dateien syntaktisch geprüft. 411.183 Assertions für die Zeitsteuerung im Millisekundenraster, Grenzwerte, Pause/Stop und Metadaten-Fallback erfolgreich. Reale FFprobe-Analyse mit im RAM erzeugten getaggten MP3- und MP4-Medien (Unicode-Interpret und -Titel) erfolgreich. 500 simulierte Button-Zustandswechsel sowie tatsächliche DJPage-Steuermethoden mit simulierten Qt- und Player-Schnittstellen für MP3/MP4, VIDEO_ON/OFF, alle Titelmodi, Pause/Stop, Ende und Crossfade-Quellenwechsel erfolgreich. 20.000 unveränderte Badge-Synchronisationen führten in der simulierten Widget-Schnittstelle zu keinem zusätzlichen Layout, keiner Maskenänderung und keinem Repaint; Größenwechsel, Ausblenden und Wiederherstellung geprüft. Keine Testdateien oder Bytecode-Artefakte im Release.

**Einschränkungen 1.15.0:** PySide6 und libmpv sind in der Linux-Prüfumgebung nicht verfügbar; die Paketquelle bot kein installierbares PySide6-Essentials. Native Windows-Darstellung, tatsächliche Überlagerung der libmpv-HWNDs, sichtbare Animation, Vollbild-/Dock-Wechsel und Echtzeit-Performance sind daher nicht praktisch bestätigt. Die simulierten Widget-Tests ersetzen keinen Windows-Laufzeittest. Keine nachgewiesene vollständige Engpassfreiheit oder projektweite Regression. Windows-Medienkomponenten bleiben externe Voraussetzungen. Bei sehr kleinen Videoflächen oder sehr langen Texten können Titelinformationen gekürzt werden; Titel mit weniger als 10 s Laufzeit zeigen im Standardmodus kein Badge.

**Historischer Release 1.14.0 – Prüfprotokoll:** Alle 189 Python-Dateien syntaktisch geprüft. Mit simulierten Qt- und libmpv-Schnittstellen wurden VIDEO_ON/OFF als Standard- und Laufzeitoption, Umschalten während Prozessstart und Wiedergabe, MP4 mit/ohne Audio, MP3-Vorladen, Start/Pause/Stop, stumme Schleifenoption, Fehlerfallback, Deck-/Quellenauswahl am Crossfade-Mittelpunkt, Checkbox-Zustand und -Beschriftung, Geometrie, Wellenform-Probe und Prozessbeendigung geprüft. In der finalen Steuerlogik lösten 2.100 wiederholte unveränderte Synchronisationsaufrufe keine weiteren Start-/Pause-/Ladebefehle aus. Die mitgelieferten WebP- und MP4-Dateien sind bytegleich mit den Quellen; das H.264-Video (1280 × 720, 24 Bilder/s, 10 s Videospur) wurde mit FFmpeg dreimal ohne Audio und mit neu erzeugten monotonen Prüfzeitstempeln vollständig in die Null-Ausgabe dekodiert. Übergangsengine, Kurven, Playlist-Controller, Playlist-Panel, Quellenwahl und Dock-/Vollbildsteuerung entsprechen unverändert 1.13.1. Keine Testdateien oder Bytecode-Artefakte im Release.

**Einschränkungen 1.14.0:** PySide6 und libmpv sind in der Linux-Prüfumgebung nicht verfügbar; auch die Paketquelle lieferte kein installierbares PySide6-Essentials. Native Windows-Qt-Darstellung, echtes libmpv-Rendering, tatsächliche Audio-/Videosynchronität, Umschaltlatenz und Vollbildinteraktion bleiben daher unbestätigt. FFmpeg-Dekodierung und Simulation sind kein echter Windows/libmpv-Laufzeittest. MP4 ohne Audiospur wird bei VIDEO_OFF ausgeblendet und bleibt zur Erhaltung der Playlist-Laufzeit intern aktiv. Der Zusatzprozess wird für die MP3-Wiedergabe unabhängig vom Audiotakt gestartet; bei noch nicht abgeschlossenem Vorladen kann der erste Videoframe verzögert erscheinen. Eine vollständige Engpassfreiheit oder projektweite Regression ist nicht nachgewiesen. Die lokal erforderlichen Windows-Medienkomponenten sind wie bisher nicht Bestandteil des Releases.

**Release 1.13.0 – Prüfprotokoll:** Alle 188 Python-Dateien syntaktisch geprüft. 7.007 Geometrie- und Sichtbarkeitsfälle (einschließlich Grenzwerten, 4.000 deterministischen Vergleichsintervallen und Seitenpositionen bis zur 10.000. Seite) bestanden. 118 Formatierungsfälle der tatsächlichen Python-Methoden mit simulierten Qt-Schnittstellen (alle 46 Größen, ungültige Auswahl, Schriftfamilie, vier unabhängige Formatierungen, Kombinationen, Cursor/Selektion und unveränderte Leistenwerte) sowie acht simulierte Größenereignisse der Ansicht bestanden. Navigation, 12 Anleitungsabschnitte, 35 interne README-Links und 13 lokale Bildverweise geprüft. Die isolierte Geometriefunktion benötigte rund 9,7 ms für 20.000 Sichtbarkeitsberechnungen bei einer rechnerischen Dokumentlänge von einer Million Seiten; dies ist keine Textlayout- oder GUI-Messung. Keine Testdateien oder Bytecode-Artefakte ausgeliefert.

**Einschränkungen 1.13.0:** PySide6 war weder installiert noch über die verfügbaren Paket-/Downloadquellen beschaffbar. Native A4-Darstellung, tatsächlicher automatischer Textfluss, Qt-Schriftvorschau, Auswahl- und Cursorinteraktion, Zwischenablage, Rückgängig-Funktion und Windows-Layout sind daher nicht praktisch verifiziert. Die Geometrie- und Methodentests ersetzen keinen echten Qt-Laufzeittest. Keine vollständige projektweite Regression oder nachgewiesene Engpassfreiheit.


**Historischer Release 1.12.0 – Prüfprotokoll:** 184 Python-Dateien syntaktisch geprüft. 1.509 Statistik- und Formatierungsfälle (einschließlich 1.500 deterministischer Vergleichstexte), 11 TXT-Kodierungsfälle, 9 DOCX-Import-/Fehlerfälle im Speicher, ein realer DOC-Import mit LibreOffice unter Linux (flüchtiges RAM-Dateisystem), 3 Abbruchfälle und 2 nicht unterstützte Formate bestanden. Zehn Szenariogruppen der tatsächlichen Seiten-/Modellmethoden mit simulierten Qt-Schnittstellen bestanden (Live-Analyse, Überholen, Kopieren, Import und Fehler, Leeren, Dialogabbruch, Schließen und Modellwerte). Analysekern: 1.050.000 Zeichen/200.000 Wörter in rund 249 ms (Median aus drei Läufen); 1.000.000 Ziffern in rund 74 ms. Keine Testdateien dauerhaft gespeichert oder ausgeliefert; RAM-Testdaten automatisch entfernt.

**Einschränkungen 1.12.0:** PySide6 nicht installierbar in der Prüfumgebung; natives Windows-/Qt-Rendering, echte Benutzerinteraktionen, Zwischenablage und DOC-Konvertierung unter Windows nicht geprüft. Die Kernmessung ist keine GUI-Gesamtzeit. Projektweite Engpassfreiheit ist nicht nachgewiesen.

**Historischer Release 1.11.0 – Prüfprotokoll:** 180 Python-Dateien syntaktisch geprüft. 10.200 Rundreise-/Formatwechseltests, 32.000 mathematische Format-/Operationsvergleiche, 12 ungültige Eingabefälle, Division durch null, Präfix-/Vorzeichenfälle und 16 Langzahl-Operationsfälle mit bis zu 30.000 Eingabestellen bestanden. CSV im Speicher mit vier gemischten Rechenschritten einschließlich Langzahl und Divisionskontrolle geprüft. Tatsächliche Seitenmethoden mit simulierten Qt-Schnittstellen geprüft: globale/lokale Wahl, gemischte Rechenkette, Binär-Ziffernblock, atomarer Abbruch ungültiger Formatwechsel, Fehlerzustände, Entfernen des ersten Schritts sowie CSV-Pfad, erfolgreicher Schreibablauf und simulierte Öffnungs-, Schreib-, Commit- und Desktopfehler. Keine Testdateien gespeichert oder ausgeliefert.

**Einschränkungen:** PySide6 ist in der Prüfumgebung nicht installiert; der Installationsversuch scheiterte am Netzwerkzugriff. Native Windows-Qt-Darstellung, tatsächliche Klicks, Zwischenablage und physischer Desktop-Export sind nicht geprüft. Die Simulation schreibt keine Dateien. Eine vollständige Engpassfreiheit der gesamten Toolbox ist nicht nachgewiesen; unveränderte Werkzeuge wurden nicht erneut interaktiv getestet.

**Historischer Prüfstand 1.10.5:** 180 Python-Dateien auf Syntax geprüft; 2.000 mathematische Vergleichsberechnungen und drei Langzahlfälle mit 30.000 Stellen bestanden. Mit simulierten Qt-Schnittstellen: 47 Ziffern-/Cursorfälle (alle zehn Ziffern, Anfang/Mitte/Ende, Auswahlersetzung, Fokuswechsel, Schreibschutz, Entfernen und Zurücksetzen), vier Operatorwechsel samt erneutem Klick ohne weitere Neuberechnung sowie Rechenverkettung und Stoppen geprüft. Alle 13 Bildverweise (einschließlich unverändertem Logo) und 31 internen Abschnittslinks geprüft. Der native Windows-/Qt-Oberflächentest konnte nicht durchgeführt werden: PySide6 ist in der Prüfumgebung nicht verfügbar; die Paketquelle stellte keine installierbare Version bereit. Die Simulation bestätigt weder echte Mausereignisse noch die tatsächliche grafische Darstellung oder Zwischenablageinteraktion.

Die bisherige Release-Reihe enthält statische, fachliche und simulierte Prüfungen sowie reale FFmpeg-Exporte und Langzahltests. Diese früheren Ergebnisse sind nicht mit einem nativen Windows-GUI-Test des aktuellen Releases gleichzusetzen. Die unveränderten Werkzeuge wurden nicht erneut vollständig interaktiv getestet. Keine Testdateien werden ausgeliefert. Eine vollständige Engpassfreiheit ist nicht nachgewiesen.

Bei sehr langen Zahlen, sehr vielen Tabellenzeilen/-spalten oder Medien mit hoher Auflösung können Rechenzeit, Speicherbedarf und Scrollen weiterhin relevant sein. Externe Medienkomponenten und lokale Montserrat-Installation hängen von der jeweiligen Windows-Umgebung ab.

## Technische Referenzen

- [Qt QTextDocument – Seitenformat und Seitenanzahl](https://doc.qt.io/qt-6/qtextdocument.html)
- [Qt QGraphicsTextItem – native Textinteraktion](https://doc.qt.io/qt-6/qgraphicstextitem.html)
- [Qt QAbstractTextDocumentLayout – Layoutsignale](https://doc.qt.io/qt-6/qabstracttextdocumentlayout.html)
- [Qt QFontComboBox – Systemschriftfamilien](https://doc.qt.io/qt-6/qfontcombobox.html)
- [Qt QTextCharFormat – Zeichenformatierung](https://doc.qt.io/qt-6/qtextcharformat.html)
- [Qt-Quellcode – Zeilenumbruch und wiederkehrende Seitenränder](https://codebrowser.dev/qt6/qtbase/src/gui/text/qtextdocumentlayout.cpp.html)

- [Python base64 – Standardkodierung und Validierung](https://docs.python.org/3/library/base64.html)
- [Python csv – CSV-Formatierung](https://docs.python.org/3/library/csv.html)
- [Qt QStandardPaths – DesktopLocation](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QStandardPaths.html)
- [Qt QSaveFile – atomarer Dateiexport](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QSaveFile.html)

- [Qt QTextCursor – Text und Auswahl](https://doc.qt.io/qt-6/qtextcursor.html)
- [Qt QTextEdit – Textbearbeitung und Fokus](https://doc.qt.io/qt-6/qtextedit.html)
- [Qt QFontDatabase – lokale Schriftfamilien](https://doc.qt.io/qt-6/qfontdatabase.html)
- [GitHub – README und relative Bildpfade](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)

- [Qt QWindow – native Fensteroperationen](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QWindow.html)
- [Qt QThreadPool](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QThreadPool.html)
- [Qt QCollator](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QCollator.html)
- [Qt QPropertyAnimation](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QPropertyAnimation.html)
- [Microsoft – Windows Script Host Desktopverknüpfungen](https://learn.microsoft.com/en-us/troubleshoot/windows-client/admin-development/create-desktop-shortcut-with-wsh)

- [Qt QScreen](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QScreen.html)
- [Qt QSettings](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QSettings.html)
- [Pillow – Bildformate](https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html)
- [NumPy](https://numpy.org/doc/stable/)
- [OpenCV](https://docs.opencv.org/4.x/)
- [Microsoft – Windows-Icon-Konstruktion](https://learn.microsoft.com/en-us/windows/apps/design/style/iconography/app-icon-construction)

- [Microsoft – Start-Process / RunAs](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/start-process?view=powershell-5.1)
- [pip – User Guide](https://pip.pypa.io/en/stable/user_guide/)

- [Qt QButtonGroup](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QButtonGroup.html)
- [Qt QScrollArea](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QScrollArea.html)

- [Qt QProcess – Prozesssteuerung](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QProcess.html)
- [Pillow ImageOps – EXIF-Orientierung](https://pillow.readthedocs.io/en/stable/reference/ImageOps.html)

- [Qt QDialog](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QDialog.html)
- [Qt QPixmap](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QPixmap.html)
- [Qt QPainter](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QPainter.html)

- [Qt – Layout Management](https://doc.qt.io/qt-6/layout.html)
- [Qt for Python – Drag and Drop](https://doc.qt.io/qtforpython-6/overviews/qtgui-dnd.html)
- [Qt for Python – Flow Layout Example](https://doc.qt.io/qtforpython-6.11/examples/example_widgets_layouts_flowlayout.html)
- [Qt for Python – QImageReader](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QImageReader.html)
- [Qt for Python – QTreeWidgetItem](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QTreeWidgetItem.html)
- [Qt for Python – Style Sheets Reference](https://doc.qt.io/qtforpython-6/overviews/qtwidgets-stylesheet-reference.html)
- [FFmpeg – Documentation](https://ffmpeg.org/documentation.html)
- [Microsoft – PE Format](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format)
- [mpv – Client API](https://github.com/mpv-player/mpv/blob/master/include/mpv/client.h)

- [Windows SHGetKnownFolderPath](https://learn.microsoft.com/en-us/windows/win32/api/shlobj_core/nf-shlobj_core-shgetknownfolderpath)

- [mpv – Referenzhandbuch](https://mpv.io/manual/stable/)
- [libmpv Client API / mpv_wakeup](https://github.com/mpv-player/mpv/blob/master/include/mpv/client.h)
- [mpv – Audio-Gain-Skalierung](https://github.com/mpv-player/mpv/blob/master/player/audio.c)
- [FFmpeg – Crossfade-Kurven](https://ffmpeg.org/ffmpeg-filters.html#acrossfade)
- [Qt QTimer](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QTimer.html)
- [FFmpeg – PCM und Medienformate](https://ffmpeg.org/ffmpeg-formats.html)
- [Qt QDockWidget](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QDockWidget.html)
- [Qt QMainWindow – splitDockWidget](https://doc.qt.io/qt-6/qmainwindow.html#splitDockWidget)
- [FFprobe – Metadaten und show_entries](https://ffmpeg.org/ffprobe.html)
- [Qt QWidget – native Widget-Ebenen, raise und setMask](https://doc.qt.io/qt-6/qwidget.html)
- [Qt QWidget – Vollbild und Fenstergeometrie](https://doc.qt.io/qt-6/qwidget.html)
- [Qt QShortcut](https://doc.qt.io/qt-6/qshortcut.html)
- [Qt QAbstractItemView – Drag & Drop](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QAbstractItemView.html)
- [Qt QListWidget](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QListWidget.html)

- [Qt QStyledItemDelegate](https://doc.qt.io/qt-6/qstyleditemdelegate.html)
- [Qt QListView](https://doc.qt.io/qt-6/qlistview.html)

- [Qt QPlainTextEdit](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QPlainTextEdit.html)
- [Microsoft – WordprocessingML-Dokumentstruktur](https://learn.microsoft.com/de-de/office/open-xml/word/structure-of-a-wordprocessingml-document)
- [Google Docs – Dateien herunterladen](https://support.google.com/docs/answer/49114)

## Versionshistorie

| Version | Änderungen |
| --- | --- |
| 1.17.0 | TEXT WRITER: Absatzausrichtung, sieben Listenarten, Unterlisten, Status-Badge und interaktives Lineal. |
| 1.16.1 | ExTREME_DJ: dauerhafte Dokumentation der Konzeption und Entwicklungsphilosophie; keine funktionalen Änderungen. |
| 1.16.0 | ExTREME_DJ: Symbolbuttons für JSON-Playlist-Speicherung und -Laden, Ordner PLAYLISTS, Pfadvalidierung und gebündelte Listenaktualisierung. |
| 1.15.0 | ExTREME_DJ: animiertes Metallic-Titel-Badge, TITELINFO_ON/OFF und TITELINFO_ALL, Titel-/Interpret-Tags aus vorhandener Medienanalyse. |
| 1.14.0 | ExTREME_DJ: unabhängige VIDEO_ON/OFF-Checkbox, stumme Dancing_Queen-Schleife und Standbild, keine Interpret-/Titelanzeige im VIDEO-Panel. |
| 1.13.1 | TEXT WRITER: kompakte einzeilige Formatierungsleiste. |
| 1.13.0 | TEXT WRITER als BETA_VERSION aktiviert: natives A4-Seitenlayout, 75/25-Arbeitsbereich, Systemschriftvorschau, Pixelgrößen 5–50, vier Formatierungsbuttons und IN-ARBEIT-Platzhalter; Anleitung und README aktualisiert. |
| 1.12.0 | ZEICHENZÄHLER aktiviert: 40/60-Layout, Unicode-Textstatistik, vollständige Worthäufigkeitstabelle, TXT-/Word-Import, Kopieren/Leeren, Hintergrundanalyse, Anleitung und README aktualisiert. |
| 1.11.0 | RECHNER: lokale und globale Zahlenformatwahl, verlustfreie HEX-/BASE64-/BINÄR-/DEZIMAL-Konvertierung, gemischte Rechenketten, vermiedene redundante Großzahlkonvertierungen und atomarer Desktop-CSV-Export. Anleitung und README aktualisiert. |
| 1.10.0–1.10.5 | Konsolidierte [Aktualisierungsübersicht](#aktualisierungsübersicht): MP3_TRIMMER, MP4-Import/Metadaten, native Anleitung, mehrzeilige Zahlen-/Tabellenansichten, Kurzprompts, lokale Schriftwahl und überarbeitete Rechnerbedienung sowie README. |
| 1.9.0–1.9.1 | Nativer MP4-Konverter mit Karten, Tags, Cover, Desktop-Ausgabe und responsivem Arbeitsbereich. |
| 1.8.0 | Einheitliches natives Projektdesign der vier Werkzeuge, Bookmark-Datei-Drops, Icons und Weblinks; gezielte Performanceänderungen. |
| 1.7.0 | Native Umstellung der vier bisherigen HTML-Werkzeuge; eingeschränkter Prüfstand. |
| 1.6.0 | LETZ_FETZ-Bildkompressionskern mit adaptiver SSIM-Grenze 0,98 als Standard, optional strikt verlustfrei, Ordnerimport/Drag-and-drop, JPG/JPEG, Ergebnisstatistik, NumPy/OpenCV und optimierte ICO-Kodierung. |
| 1.5.0 | ExTREME_DJ: Metallic-Playlist mit separater Nummerierung und gekürzten Dateinamen ohne horizontales Scrollen; Video-Vollbild ohne Dock-Titelleiste und Rahmen; kleineres MP3-Logo mit Interpret/Titel, Metadaten aus vorhandener Analyse und vermiedene redundante Zeilenaktualisierungen. |
| 1.4.0 | ExTREME_DJ: professionelle Playlist mit Mehrfach-Drop, Sortierung per Maus, Entfernen/Leeren, automatischer Deck-Zuweisung und Fortsetzung mit/ohne Übergang, Statusanzeige und gezielter Zeilenaktualisierung. |
| 1.3.0 | ExTREME_DJ: unabhängig entkoppelbare VIDEO- und PLAYLIST-Fenster, Video-Vollbild mit ESC-Rückkehr, feste vertikale Andockreihenfolge und bedarfsgesteuerte Dock-Layout-Aktualisierung. |
| 1.2.0 | ExTREME_DJ: vergrößerte Symbolbuttons, separate gemeinsame MP4-Videoanzeige, Logo_3.webp für MP3, responsive Videogeometrie und automatische Deckwahl; WEBP als Standardzielformat. |
| 1.1.0 | ExTREME_DJ: sechs Übergänge, 1–20 s (Standard 5 s), automatische Überblendung und NOW, Power-Deaktivierung, Wellenformkurven, Symbolbuttons, ereignisgesteuerte Mediensteuerung und reduzierte Leerlaufabfragen. |
| 1.0.0 | ExTREME_DJ aktiviert: zwei animierte Decks, MP3/MP4-Drag-and-drop, unabhängige libmpv-Wiedergabe, fortlaufende FFmpeg-Wellenformen, Zeitachsen und ab-/andockbarer Playlist-Platzhalter. |
| 0.8.0 | Header-Bereinigung BOOKMARK_MANAGER und TABLEVIEWER, einheitliche Bezeichnung SHORT_PROMPTS, parallele Bibliotheksprüfungen und Werkzeuginitialisierung, optimierte lokale Ressourcenlade- und Tabellenparserabläufe, entfallende doppelte JSON-/BigInt-Konvertierungen. |
| 0.7.0 | Vier Originalwerkzeuge (BOOKMARK_MANAGER, RECHNER, SHORTPROMPTS, TABLEVIEWER) in Qt WebEngine integriert, Metallicdesign, vollständige Installations- und Architekturdokumentation, native Exportanbindung und gezielte Performanceanpassungen. |
| 0.6.0 | FFmpeg-Dreierimport und libmpv-2-DLL-Import mit Prüfungen, responsive Footer-Statusfelder, korrigierte Kompressions-Prozentbuttons. |
| 0.5.0 | Thumbnails im Umbenennungsdialog, Footer-Beenden-Bestätigung, 150 × 150 px Werkzeugbuttons und animierte farbige Metallic-Badges innerhalb der Buttons. |
| 0.4.0 | Pfeilcursor, direkt beendbare Bildprozesse mit geschützter Ausgabe, Ausgabenamen, zerstörungsfreier Zuschnitt, abgedunkelte abgewählte Karten und asynchrone Zuschnittvorschau. |
| 0.3.0 | Responsive Bildkarten, Checkboxen, Sammelauswahl und Entfernen, animierte Optionsbuttons, sequenzielle Bildverarbeitung mit bildinterner Parallelisierung und optimierten Kompressionsprüfungen. |
| 0.2.1 | Systemweite Bibliotheksinstallation mit Windows-UAC, erneuter Importprüfung und Reparatur defekter Installationen. |
| 0.2.0 | Aktivierter Bild-Konverter/Kompressor, Auflösungsauswahl mit Speicherung, 60 × 60 px Hauptbuttons, responsive Oberfläche, systemweite Installation ohne venv. |
| 0.1.0 | Initiale Qt6-Anwendung, Hauptübersicht, Fenstersteuerung, Einstellungen, Logos, Datenbankinitialisierung, Desktopverknüpfung und Windows-Starter. |
