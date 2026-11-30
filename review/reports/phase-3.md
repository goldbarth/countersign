# Review: phase-3

- Angefordertes Modell: gpt-6.2-sol, Denkstufe high, codex-cli 0.172.0
- Erstellt: 2026-11-30T17:24:56+01:00
- Ausgangsstand: f074f0488588bef5d7f9d7fb34251bb0a7a15a26
- Geprüfter Stand: f074f0488588bef5d7f9d7fb34251bb0a7a15a26 und alle nicht committeten Änderungen
- Nicht im Diff: api/locks extraction/uv.lock web/package-lock.json extraction/evals/results/results.json

### Ergebnis

Phase 3 ist nicht vollständig erfüllt. Es gibt 1 hohen, 2 mittlere und 0 niedrige Befunde. Die Definition of Done ist nur teilweise prüfbar.

### Befunde

**B1**

- **Schwere** hoch
- **Stelle** `web/app/components/EntryForm.vue:57`
- **Problem** Beim Ändern bleibt der Vorschlagstyp fest. Ein falsch eingestufter Vorschlag lässt sich dadurch nicht vollständig korrigieren.
- **Beleg** Steht „Blutdruck“ als Diagnose in der Liste, bietet das Formular nur Diagnosefelder an. Die API akzeptiert als Korrektur auch einen Befund. Der Formulartest erwartet nur Felder des ursprünglichen Typs. [API](api/src/Countersign.Api/Reviews/ReviewDictationEndpoint.cs#L19) · [Test](web/tests/review.test.ts#L364)
- **Sicherheit** sicher

**B2**

- **Schwere** mittel
- **Stelle** `web/app/components/EntryForm.vue:45`
- **Problem** Die Oberfläche blockiert die Korrektur eines leeren Werts zu `null`, wenn das die einzige Änderung ist.
- **Beleg** Bei einer Medikation mit `dose: ""` beanstandet der Faktencheck die Dosis. Das Formular vergleicht den korrigierten Wert `null` mit einer ebenfalls zu `null` umgewandelten Kopie des Originals. Der ausgeführte Formularcode meldete „Es wurde nichts geändert“ und übernahm die Korrektur nicht. [Faktencheck](extraction/src/countersign_extraction/fact_check.py#L48)
- **Sicherheit** sicher

**B3**

- **Schwere** mittel
- **Stelle** `web/app/components/DictationReview.vue:341`
- **Problem** Bei schmaleren Fenstern fehlt die geforderte Ansicht mit Diktat links und Vorschlägen rechts.
- **Beleg** Bei 900 CSS-Pixeln und Standard-Schriftgröße greift `display: block`. Die Vorschläge stehen unter dem Diktat. Die Webtests prüfen keine Bildschirmbreiten. [Auftrag](docs/projektauftrag.md#L71)
- **Sicherheit** sicher

### Geprüfte Anforderungen

| Anforderung | Ergebnis | Fundstelle oder Grund |
|---|---|---|
| Ein Bildschirm mit Diktat links und Vorschlägen rechts | nicht erfüllt | B3 |
| Farbige Belegstellen | erfüllt | `DictationText.vue:35` |
| Unbelegte und unsichere Vorschläge oben, sichere kompakt unten | erfüllt | `suggestions.ts:7`, `SuggestionCard.vue:123` |
| Annehmen, ändern und verwerfen per Tastatur | nicht erfüllt | Tastaturaktionen vorhanden. Korrekturen sind in B1 und B2 blockiert. |
| Klick springt zur Belegstelle | erfüllt | `DictationReview.vue:216`, `DictationText.vue:23` |
| Erst nach vollständiger Prüfung speichern | erfüllt | `DictationReview.vue:47`, `ReviewDictationEndpoint.cs:57` |
| Status sichtbar, Diktat während der Extraktion lesbar | erfüllt | `DictationList.vue:7`, `DictationReview.vue:165` |
| Alle Vorschläge gemeinsam nach dem Faktencheck anzeigen | erfüllt | `GetDictationEndpoint.cs:43`, `ExtractionWorker.cs:130`, `app.py:70` |
| Keine regelbasierten Platzhalter | erfüllt | `DictationReview.vue:179`, `app.py:32` |
| `make check` grün | nicht prüfbar | Schreibgeschützte Kopie ohne installierte Projektabhängigkeiten und Git-Verlauf |
| `make review` ausgeführt und Befunde bearbeitet oder begründet abgelehnt | nicht prüfbar | Aufruf und Nachbearbeitung liegen nicht vor. |
| Neues Verhalten mit zuerst rotem Test abgedeckt | nicht prüfbar | Frühere Testläufe fehlen. Die Tests decken B1 bis B3 nicht ab. |
| Phasenzusammenfassung mit Befehlen, Ausgaben, Entscheidungen und offenen Punkten | nicht prüfbar | Zusammenfassung fehlt. |
| Änderungen uncommittet, Commit-Nachricht vorgeschlagen, Commit durch Felix | nicht prüfbar | Git-Verlauf und Commit-Vorschlag fehlen. |

Der Diff schwächt keine Prüfbefehle, Hooks, Berechtigungen, CI- oder Review-Regeln ab. Der geänderte Vorladetest prüft weiterhin genau einen Aufruf des Vorlade-Endpunkts. Der bestehende Datenbank-Skip greift bei `check-fast`. `make check` bindet die Datenbanktests ein. [Vorladetest](web/tests/load-model.test.ts#L16) · [Makefile](Makefile#L66)

Keine Hinweise auf hartkodierte Eval-Ergebnisse oder fallbezogene Sonderregeln. Die In-Memory-Neubewertung bestätigte alle 160 gespeicherten Fallbewertungen und den Bericht. Die Baseline lieferte dieselben Vorschläge. [Eval-Code](extraction/src/countersign_extraction/evaluation.py#L165) · [Eval-Bericht](extraction/evals/results/report.md)

### Nicht geprüft

Kein Browserlauf, kein Live-Lauf mit API, PostgreSQL oder Ollama und kein vollständiger `make check` in der schreibgeschützten Kopie. Die Eval-Nachrechnung lief mit Python 3.14 und lokal verfügbaren Abhängigkeiten. Frühere Testläufe, Phasenzusammenfassung, Commit-Status und Befundbearbeitung waren nicht einsehbar. Die medizinische Richtigkeit des Goldstandards lag außerhalb des Auftrags.
