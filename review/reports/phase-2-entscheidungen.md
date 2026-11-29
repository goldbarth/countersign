# Entscheidungen zum Review phase-2

Stand: 29.11.2026, Befunde aus [phase-2.md](phase-2.md).
Claude hat jeden Befund am Code geprüft.
B1, B3 und B4 wurden mit Tests bestätigt, die vor der Korrektur rot waren.
Felix hat die Lösung für B2 gewählt und dafür das `Makefile` freigegeben.

| Befund | Entscheidung | Umsetzung |
|---|---|---|
| B1 | behoben | Der Python-Dienst nimmt immer nur eine Extraktion an und antwortet sonst mit 503. Läuft nach einem Neustart der API noch die alte Anfrage, wartet das Diktat und wird später erneut gesendet. |
| B2 | behoben | `make check` und `make test` führen mit `make test-db` immer auch die Tests mit PostgreSQL aus und scheitern ohne Datenbank. `make check-fast` überspringt sie weiterhin, weil das Stop-Gate kein Netzwerk hat. |
| B3 | behoben | `null` in der Liste der Vorschläge oder der Probleme macht die Antwort ungültig. Das Diktat wird als fehlgeschlagen markiert, und die Warteschlange läuft weiter. |
| B4 | behoben | Die Migration läuft jetzt, bevor die API Anfragen annimmt. Der Test sendet das erste Diktat sofort und ohne Wiederholung. |

## Was bei B4 bleibt

Ohne Datenbank startet die API trotzdem, und das Speichern scheitert dann mit 500.
Wird die Datenbank erst danach erreichbar, holt die Warteschlange die Migration beim nächsten Versuch nach.
Beim allerersten Start fehlen die Tabellen bis dahin noch.
Mit `make dev` tritt das normalerweise nicht auf, weil es zuerst auf die Datenbank wartet.
