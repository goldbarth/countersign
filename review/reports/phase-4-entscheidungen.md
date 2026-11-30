# Entscheidungen zum Review phase-4

Stand: 30.11.2026, Befunde aus [phase-4.md](phase-4.md).
Claude hat jeden Befund am Code geprüft.
Alle vier wurden mit Tests bestätigt, die vor der Korrektur rot waren.

| Befund | Entscheidung | Umsetzung |
|---|---|---|
| B1 | behoben | Die Testsätze nutzen jetzt die feste Datei `extraction/evals/review-sets/answers.json`, die kein Eval-Lauf überschreibt. Ein Test führt erst `make eval` ohne Modell nach und lädt dann Satz 1. Alle vier Sätze sind gleich geblieben, und Satz 1 stimmt mit der Pilotmessung überein. |
| B2 | behoben | Das Protokoll enthält, welche Vorschläge kompakt angezeigt wurden, und der Bericht nutzt diese Angabe. Die Pilotmessung hat sie nicht gespeichert. Für sie gilt deshalb fest die damalige Grenze von 0,90, auch wenn sich die Grenze später ändert. |
| B3 | behoben | Die Prüfzeit beginnt erst, wenn der erste Vorschlag auf dem Bildschirm zu sehen ist. Ohne Vorschläge zählt der Hinweis darauf. |
| B4 | behoben | Die API lehnt die Prüfung eines Testdiktats ohne Protokoll mit 400 ab und speichert dabei nichts. Danach lässt sich die Prüfung mit Protokoll speichern. Normale Diktate brauchen weiterhin keins. |

## Was für die Pilotmessung gilt

Die Ergebnisse der Pilotmessung haben sich nicht geändert.
B3 kann ihre Prüfzeit verlängert haben, wenn das Fenster schmal war.
Die Fensterbreite wurde nicht gespeichert, deshalb lässt sich das nicht prüfen.
Auf die gefundenen Fehler hat das keinen Einfluss.
B3 wurde nur mit Web-Tests geprüft, nicht im Browser.

Die Änderungen an der Messung stehen in [messung.md](../../docs/messung.md).
