# Review: phase-2

- Angefordertes Modell: gpt-6.2-sol, Denkstufe high, codex-cli 0.172.0
- Erstellt: 2026-11-29T16:06:42+01:00
- Ausgangsstand: fc58d402c999f097d6efe7b6dddc61c96d286e84
- Geprüfter Stand: fc58d402c999f097d6efe7b6dddc61c96d286e84 und alle nicht committeten Änderungen
- Nicht im Diff: api/locks extraction/uv.lock web/package-lock.json extraction/evals/results/results.json

### Ergebnis

Phase 2 ist nicht vollständig erfüllt. Nach einem Neustart können sich Extraktionen überschneiden, und `make check` kann lokal ohne PostgreSQL-Integrationstests grün sein. Es gibt **2 hohe, 2 mittlere und 0 niedrige Befunde**.

### Befunde

**B1**

- **Schwere** hoch
- **Stelle** [api/src/Countersign.Api/Extraction/ExtractionWorker.cs:60](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Extraction/ExtractionWorker.cs:60)
- **Problem** Die Warteschlange garantiert beim Neustart keine durchgehend serielle Extraktion.
- **Beleg** Startet die .NET-API während einer Extraktion neu, wird die PostgreSQL-Sperre frei. Der synchrone Python-Aufruf an Ollama kann weiterlaufen. Der neue Worker setzt das Diktat auf `waiting` und sendet es erneut. Der Neustarttest legt nur einen Datensatz mit Status `running` an und lässt keinen alten Aufruf laufen. [app.py:56](/tmp/tmp.vtVB1a5oFT/files/extraction/src/countersign_extraction/app.py:56) · [ollama.py:270](/tmp/tmp.vtVB1a5oFT/files/extraction/src/countersign_extraction/ollama.py:270) · [ExtractionQueueTests.cs:145](/tmp/tmp.vtVB1a5oFT/files/api/tests/Countersign.Api.Tests/ExtractionQueueTests.cs:145)
- **Sicherheit** sicher

**B2**

- **Schwere** hoch
- **Stelle** [api/tests/Countersign.Api.Tests/TestDatabase.cs:47](/tmp/tmp.vtVB1a5oFT/files/api/tests/Countersign.Api.Tests/TestDatabase.cs:47)
- **Problem** Der lokale Pflichtcheck kann die wichtigsten API-Integrationstests überspringen.
- **Beleg** Ohne `COUNTERSIGN_TEST_DB` und `CI=true` markiert xUnit die Datenbanktests als übersprungen. `make check` und `make test` behandeln das als Erfolg. CI setzt die Variable. Der Auftrag verlangt alle Tests bei `make check`. [Makefile:60](/tmp/tmp.vtVB1a5oFT/files/Makefile:60) · [ci.yml:34](/tmp/tmp.vtVB1a5oFT/files/.github/workflows/ci.yml:34) · [projektauftrag.md:40](/tmp/tmp.vtVB1a5oFT/files/docs/projektauftrag.md:40)
- **Sicherheit** sicher

**B3**

- **Schwere** mittel
- **Stelle** [api/src/Countersign.Api/Extraction/ExtractionWorker.cs:112](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Extraction/ExtractionWorker.cs:112)
- **Problem** Eine fehlerhafte Antwort des Extraktionsdiensts kann die Warteschlange dauerhaft blockieren.
- **Beleg** Bei HTTP 200 mit `{"model":"m","suggestions":[null]}` lässt der JSON-Deserializer das `null`-Element zu. `ToSuggestion` löst eine `NullReferenceException` aus. Der Worker startet neu, setzt das älteste Diktat wieder auf `waiting` und verarbeitet es erneut. Bei derselben Antwort bleiben alle späteren Diktate liegen. [ExtractionClient.cs:26](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Extraction/ExtractionClient.cs:26) · [ExtractionWorker.cs:33](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Extraction/ExtractionWorker.cs:33) · [ExtractionWorker.cs:143](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Extraction/ExtractionWorker.cs:143)
- **Sicherheit** sicher

**B4**

- **Schwere** mittel
- **Stelle** [api/src/Countersign.Api/Extraction/ExtractionWorker.cs:48](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Extraction/ExtractionWorker.cs:48)
- **Problem** Beim ersten Start kann die API ein gültiges Diktat mit HTTP 500 abweisen.
- **Beleg** Die Migration läuft im Hintergrund. Trifft `POST /dictations` vor dem Anlegen der Tabelle ein, scheitert das Speichern. Der Starttest wiederholt `GET /dictations` bis zum ersten HTTP 200 und erkennt den Fehler beim ersten Schreibzugriff nicht. [CreateDictationEndpoint.cs:26](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Dictations/CreateDictationEndpoint.cs:26) · [ExtractionQueueTests.cs:167](/tmp/tmp.vtVB1a5oFT/files/api/tests/Countersign.Api.Tests/ExtractionQueueTests.cs:167)
- **Sicherheit** sicher

### Geprüfte Anforderungen

| Anforderung | Ergebnis | Fundstelle oder Grund |
|---|---|---|
| .NET-API nimmt Diktate an und ruft die Extraktion auf | nicht erfüllt | Beim ersten Start kann die Annahme scheitern, B4 |
| Diktate, Vorschläge und Prüfentscheidungen in PostgreSQL speichern | erfüllt | [AppDbContext.cs:14](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Data/AppDbContext.cs:14) · [ReviewDictationEndpoint.cs:66](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Reviews/ReviewDictationEndpoint.cs:66) |
| Nach dem Speichern sofort antworten, Extraktion im Hintergrund | erfüllt | [CreateDictationEndpoint.cs:26](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Dictations/CreateDictationEndpoint.cs:26) · [ExtractionWorker.cs:92](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Extraction/ExtractionWorker.cs:92) |
| Vier Diktatstatus | erfüllt | [Dictation.cs:5](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Dictations/Dictation.cs:5) |
| PostgreSQL-Warteschlange und .NET-Hintergrunddienst ohne zusätzliches System | erfüllt | [Program.cs:19](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Program.cs:19) · [ExtractionWorker.cs:92](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Extraction/ExtractionWorker.cs:92) |
| Höchstens eine Extraktion gleichzeitig | nicht erfüllt | B1 |
| Weitere Diktate während der Prüfung vorbereiten | nicht erfüllt | Eine fehlerhafte Antwort kann alle späteren Diktate blockieren, B3 |
| Unterbrochene Extraktionen nach Neustart erneut abarbeiten | erfüllt | [ExtractionWorker.cs:60](/tmp/tmp.vtVB1a5oFT/files/api/src/Countersign.Api/Extraction/ExtractionWorker.cs:60) |
| Modell beim Öffnen vorladen und per `keep_alive` im Speicher halten | erfüllt | Aufruf und `keep_alive: 5m` im Code. [app.vue:5](/tmp/tmp.vtVB1a5oFT/files/web/app/app.vue:5) · [ollama.py:221](/tmp/tmp.vtVB1a5oFT/files/extraction/src/countersign_extraction/ollama.py:221) |
| Integrationstests für die wichtigsten Endpunkte | erfüllt | Tests für Anlegen, Lesen, Listen, Prüfen und Vorladen sind vorhanden. B1, B2 und B4 betreffen Abdeckung und Ausführung. |
| Vollständiger `make check` grün | nicht prüfbar | Kein vollständiger Lauf. Der lokale Check kann PostgreSQL-Tests auslassen, B2. |
| Phasenreview ausgeführt und Befunde erledigt oder begründet abgelehnt | nicht prüfbar | Review-Aufruf und Befundbearbeitung sind aus der Kopie nicht nachweisbar. |
| Neues Verhalten durch zuerst rote Tests abgedeckt | nicht prüfbar | Frühere Testläufe fehlen. |
| Phasenzusammenfassung mit Prüfbefehl, Ausgabe, Entscheidungen und offenen Punkten | nicht prüfbar | Zusammenfassung fehlt im Prüfmaterial. |
| Änderungen uncommittet, Commit-Nachricht vorgeschlagen | nicht prüfbar | Git-Verlauf und Commit-Vorschlag fehlen. |

Die Regel-Baseline lieferte für alle 40 Diktate dieselben Ergebnisse abzüglich Laufzeiten. Die Neubewertung der gespeicherten Antworten und der daraus erzeugte Bericht stimmen mit den Dateien überein. Der Diff enthält keine auf einzelne Goldfälle zugeschnittene Änderung an Regeln, Lexikon oder Prompt.

### Nicht geprüft

- Vollständiger Build, PostgreSQL- und Web-Integrationstests, CI-Lauf und reales Ollama-Vorladen. Die Kopie ist schreibgeschützt und enthält keine installierten Projektabhängigkeiten. Ein Teilprüflauf mit verfügbaren Python-Versionen und Paketen ergab 134 bestandene Tests. Die Python-HTTP-Tests blieben dabei offen.
- Neue Modellantworten und die medizinische Richtigkeit des Goldstandards. Die Eval-Prüfung verwendete die gespeicherten Modellantworten.
