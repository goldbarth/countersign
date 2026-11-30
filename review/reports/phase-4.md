# Review: phase-4

- Angefordertes Modell: gpt-6.2-sol, Denkstufe high, codex-cli 0.172.0
- Erstellt: 2026-11-30T22:19:54+01:00
- Ausgangsstand: abcbb283b2baf825faa8dad9a534e576022bc392
- Geprüfter Stand: abcbb283b2baf825faa8dad9a534e576022bc392 und alle nicht committeten Änderungen
- Nicht im Diff: api/locks extraction/uv.lock web/package-lock.json extraction/evals/results/results.json extraction/evals/measurements/measurements.json

### Ergebnis

Phase 4 ist teilweise erfüllt. Es gibt 1 hohen, 3 mittlere und 0 niedrige Befunde. Die gespeicherten Berichte stimmen mit der Neuberechnung überein. Ob `make check` im vollständigen Projektstand grün ist, bleibt offen.

### Befunde

**B1. Der Baseline-Lauf macht den Prüfmodus und seine Tests unbrauchbar.**  
**Schwere** hoch · **Stelle** `extraction/src/countersign_extraction/review_sets.py:231`, `extraction/tests/test_review_sets.py:39`  
**Problem** Der Prüfmodus und seine Tests hängen von einer Datei ab, die der vorgesehene Offline-Eval überschreibt.  
**Beleg** `make eval` ohne `MODELS` speichert nur `rules` (`extraction/src/countersign_extraction/evaluation.py:414–430`). Mit diesem Ergebnisformat löste der Testsatzgenerator bei der Prüfung einen `KeyError` für `qwen3.8:27b` aus. Damit scheitern auch die neuen Tests in `make check-fast`.  
**Sicherheit** sicher.

**B2. Der Bericht kann Fehler dem falschen Anzeigebereich zuordnen.**  
**Schwere** mittel · **Stelle** `extraction/src/countersign_extraction/report.py:123`, `extraction/src/countersign_extraction/review_sets.py:65`  
**Problem** Der Bericht berechnet den Bereich mit einer festen Grenze von 0,90. Die gespeicherte Oberflächenversion fließt dabei nicht ein.  
**Beleg** `docs/messung.md:107` sieht vor, die Grenze anzuheben und erneut zu messen. Bei einer Grenze von 0,95 erscheint ein belegter Vorschlag mit 0,92 oben. Der Bericht zählt ihn weiter als kompakt. Wird auch die Grenze in Python angepasst, ändert sich beim Neuberechnen die Zuordnung alter Messungen. Der Python-Test an `extraction/tests/test_review_sets.py:236` erkennt Abweichungen zur Weboberfläche nicht.  
**Sicherheit** sicher.

**B3. Bei kleinen Fenstern kann die Prüfzeit vor dem ersten sichtbaren Vorschlag beginnen.**  
**Schwere** mittel · **Stelle** `web/app/components/DictationReview.vue:49`, `web/app/composables/useReviewTime.ts:31`  
**Problem** Der Timer startet bei `ready` in einem sichtbaren Tab. Ob ein Vorschlag im sichtbaren Ausschnitt liegt, wird nicht geprüft.  
**Beleg** Im schmalen Layout stehen Diktatliste und Diktattext über den Vorschlägen (`web/app/app.vue:256`, `web/app/components/DictationReview.vue:354`). Füllen sie das Fenster, läuft die Prüfzeit bereits beim Lesen vor dem Scrollen. Der Test an `web/tests/measurement.test.ts:59` prüft nur, ob die Vorschläge im DOM stehen.  
**Sicherheit** sicher anhand von Layout und Startbedingung. Im Browser nicht nachgestellt.

**B4. Ein Testdiktat kann ohne Ereignisprotokoll abgeschlossen werden.**  
**Schwere** mittel · **Stelle** `api/src/Countersign.Api/Reviews/ReviewDictationEndpoint.cs:108`, `extraction/src/countersign_extraction/report.py:262`  
**Problem** Die API akzeptiert auch bei Testdiktaten gültige Entscheidungen ohne `log`. Die fehlende Messung bleibt im Bericht unmarkiert.  
**Beleg** Sendet etwa ein älterer Client nur `decisions`, setzt die API `ReviewedAt` und sperrt eine zweite Prüfung. Der Export zählt das Diktat als abgeschlossen (`api/src/Countersign.Api/Measurements/GetMeasurementsEndpoint.cs:55`). Der Bericht lässt es bei Prüfzeit und Oberflächenversion weg.  
**Sicherheit** sicher.

### Geprüfte Anforderungen

| Anforderung | Status | Fundstelle oder Grund |
|---|---|---|
| Lokales Protokoll mit Zeiten für Annahmen, Korrekturen und Verwerfungen | nicht erfüllt | Die Weboberfläche protokolliert auch geänderte Entscheidungen. Bei Testdiktaten bleibt das Protokoll optional (B4). |
| Prüfzeit beginnt mit sichtbaren Vorschlägen | nicht erfüllt | Der Timer prüft den sichtbaren Ausschnitt nicht (B3). |
| Wartezeit getrennt messen | erfüllt | `api/src/Countersign.Api/Extraction/ExtractionWorker.cs:127`, `extraction/src/countersign_extraction/report.py:298` |
| Prüfmodus mit eingestreuten Fehlern und getrenntem Probelauf | nicht erfüllt | Mit den mitgelieferten Daten lassen sich die Sätze erzeugen. Der vorgesehene Offline-Eval macht den Prüfmodus unbrauchbar (B1). |
| Gefundene Fehler zählen | erfüllt | Der Pilotwert stimmt mit den gespeicherten Entscheidungen und Lösungen überein. `extraction/src/countersign_extraction/report.py:135` |
| Gemeinsamer Bericht für Eval und Prüfmessung | nicht erfüllt | Der gespeicherte Bericht lässt sich exakt reproduzieren. Bei einer geänderten Anzeigegrenze kann die Auswertung pro Bereich falsch sein (B2). |
| README mit Leitfrage | erfüllt | `README.md:36`, `README.de.md:34` |
| README mit Architektur | erfüllt | `README.md:137`, `README.de.md:135` |
| README mit Ergebnissen und Zahlen | erfüllt | Die Zahlen stimmen mit den gespeicherten Ergebnissen überein. `README.md:76`, `README.de.md:74` |
| README mit Grenzen | erfüllt | `README.md:179`, `README.de.md:177` |
| README zur Entstehung mit Agent-Harness | erfüllt | `README.md:257`, `README.de.md:255` |
| Pflichthinweis mit Link zur Goldstandardprüfung | erfüllt | `README.md:27`, `README.de.md:27` |
| `make check` grün | nicht prüfbar | Der Lauf endete mit Exitcode 2. Die Kopie war schreibgeschützt und lokale Prüfwerkzeuge fehlten. |
| `make review` am Phasenende | erfüllt | Dieser Lauf ist der Review für Phase 4. |
| Befunde behoben oder begründet abgelehnt | nicht prüfbar | Die Bearbeitung dieses Berichts steht aus. |
| Neues Verhalten mit zuerst rotem Test | nicht prüfbar | Tests liegen vor. Frühere Testläufe fehlen. |
| Phasenzusammenfassung mit Prüfbefehl, Ausgabe, Entscheidungen und offenen Punkten | nicht prüfbar | In der Kopie liegt keine solche Zusammenfassung vor. |
| Änderungen uncommittet, Commit-Nachricht vorgeschlagen | nicht prüfbar | Git-Verlauf und vorgeschlagene Nachricht fehlen. |
| Felix prüft und erstellt einen Commit pro Phase | nicht prüfbar | Die Kopie enthält keinen Git-Verlauf. |

Im Diff ist keine Abschwächung von CI, Hooks oder Prüfeinstellungen erkennbar. `make check-fast` lässt PostgreSQL-Tests wie bisher aus. `make check` bindet sie über `test-db` ein. Die Regel-Baseline ließ sich für alle 40 Fälle reproduzieren. Die Modellantworten wurden aus den gespeicherten Daten neu bewertet. Es gab keinen Hinweis auf hartkodierte Ergebnisse oder neue Sonderregeln für einzelne Goldfälle.

### Nicht geprüft

219 Python-Tests bestanden im schreibfreien Teillauf. Die FastAPI-HTTP-Tests, der .NET-Build, die PostgreSQL-Tests und die Webtests wurden nicht erfolgreich ausgeführt. Eine Browserprüfung fand nicht statt. Ollama wurde für die Neuberechnung nicht erneut aufgerufen. Frühere Prüfausgaben, frühere Review-Berichte und der private Projektleitfaden fehlen in der Kopie. Die medizinische Richtigkeit des Goldstandards war ausgeschlossen.
