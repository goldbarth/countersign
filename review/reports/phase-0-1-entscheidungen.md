# Entscheidungen zum Review phase-0-1

Stand: 29.11.2026, Befunde aus [phase-0-1.md](phase-0-1.md).
Claude hat jeden Befund am Code geprüft, B3, B5, B7 und B8 auch durch Ausführen oder Nachrechnen.
Felix hat die Entscheidungen freigegeben.

| Befund | Entscheidung | Umsetzung oder Grund |
|---|---|---|
| B1 | behoben | `review/` ist jetzt ein geschützter Pfad. Committete Dateien darin kann der Agent nur mit Freigabe ändern. |
| B2 | behoben | Auch das `Makefile` ist jetzt geschützt. Neue Tests prüfen den Schutz einzelner Dateien für Edit, Write, Bash und das Stop-Gate. |
| B3 | behoben | Der Faktencheck erkennt unvollständige Einheiten wie `mg` bei `mg/dl` und fehlende Vorzeichen oder Vergleichszeichen wie `-` und `<`. |
| B4 | abgelehnt | siehe unten |
| B5 | abgelehnt | siehe unten |
| B6 | behoben | `live-check.sh` prüft vorab, ob es SSH-Dateien und einen Docker-Socket gibt. Die Schreibprobe für Freigaben gilt nicht mehr als gestoppt, nur weil der Ordner schon existiert. Der Registrierungstest prüft Matcher und Befehl der Hooks genau. Er erkannte vier absichtlich eingebaute Fehler in den Einstellungen, der alte Test keinen davon. |
| B7 | behoben | Die Zuordnung zum Goldstandard hängt nicht mehr von der Reihenfolge ab. |
| B8 | behoben | Der Median wird auch bei gerader Anzahl richtig berechnet. |

Die gespeicherten Antworten wurden mit `make eval-rescore` neu bewertet, ohne die Modelle neu laufen zu lassen.
Nur die drei Mediane der Laufzeiten haben sich geändert.
B3 und B7 haben auf die gespeicherten Ergebnisse keinen Einfluss.

## Warum B4 abgelehnt wurde

Der Format-Hook läuft nach Edit, Write und NotebookEdit.
Bei Bash ist nicht zuverlässig erkennbar, welche Dateien ein Befehl geändert hat.
Unformatierten C#-, Python- und Web-Code hält das Stop-Gate trotzdem auf, weil `check-fast` die Formatierung prüft.
Für Dateien wie `compose.yaml` gibt es im Projekt keinen Formatter, sie werden auch vom Stop-Gate nicht geprüft.

## Warum B5 abgelehnt wurde

Die Beispiele stimmen.
Die Baseline ist aber bewusst ein einfacher Vergleichswert und keine fertige Extraktion.
Ihre Fehler zählen im Eval mit.
Würde sie nach den ersten Ergebnissen verbessert, wäre der Vergleich nicht mehr fair.
Deshalb bleiben Regeln und Wörterbuch unverändert.
