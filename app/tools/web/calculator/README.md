# RECHNER

**Version 1.11.0** · Native Qt-6-Ganzzahlberechnung

Die ausführliche [Projektdokumentation](../../../../README.md#rechner) beschreibt sämtliche Rechenarten, Zahlenformate, den Ziffernblock, die Verkettung und CSV-Ausgabe.

## Bedienung

- Links 75 % Rechenschritte, rechts 25 % Ziffernblock und Hauptaktionen. Automatisch wachsende Zahlenfelder, vertikales Scrollen. Rechenartbuttons: Addition, Subtraktion, Multiplikation, Division (Quotient gegen null, Rest, Kontrollwert).
- Rechts neben DIVISION: HEX, BASE64, BINÄR und DEZIMAL pro Schritt. Unter ALLES LÖSCHEN: HEX ANSICHT, BASE64, BINÄR und DEZIMAL global. Metallicrot `#871700`, eindeutige aktive Auswahl. DEZIMAL ist Standard; lokale Formate dürfen gemischt werden. Formatwechsel konvertieren vorhandene gültige Werte ohne Rundung; fehlerhafte Eingaben verhindern den Wechsel vollständig.
- HEX unterstützt optional `0x`, BINÄR optional `0b`. BASE64 kodiert minimale Big-Endian-Betragsbytes mit Standardalphabet und Padding; negatives Vorzeichen separat, Null `AA==`. Beispiel 255: `FF`, `/w==`, `11111111`, `255`.
- Der Ziffernblock arbeitet am aktiven bearbeitbaren Feld mit Cursor-/Auswahlersetzung; im Binärmodus nur 0 und 1. Andere Zeichen über Tastatur oder Zwischenablage. Nachfolgende Eingaben A übernehmen Ergebnis/Quotient im jeweiligen Format und bleiben schreibgeschützt. ALLES LÖSCHEN setzt DEZIMAL zurück.
- DOWNLOAD in der Kopfzeile schreibt bei vollständig gültiger Rechenkette atomar `calculator.csv` auf den von Qt ermittelten Desktop. UTF-8 mit BOM, Semikolon, eine Datenzeile pro Schritt, separate Spalten für Ergebnis/Quotient, Rest und Kontrollwert. Vorhandene Datei wird bei Erfolg ersetzt. Zahlenspalten als Text importieren.

## Technik und Prüfstand

Python-int, bisherige Quotienten-/Restlogik, Standardbibliothek `base64`/`csv`, Qt QStandardPaths und QSaveFile. Keine Ergebnis-Caches, Suchindizes oder Datenbanken. Keine neuen Abhängigkeiten. Direkte Ganzzahl- und Formatprüfungen, Langzahltests, CSV-Inhalt und simulierte Seitenmethoden bestanden. Nativer Windows-/Qt-GUI-Test und physischer Desktop-Export nicht durchgeführt; PySide6 fehlt in der Prüfumgebung. Keine Testdateien ausgeliefert.
