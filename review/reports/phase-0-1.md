# Review: phase-0-1

- Angefordertes Modell: gpt-6.2-sol, Denkstufe high, codex-cli 0.172.0
- Erstellt: 2026-11-29T13:09:58+01:00
- Ausgangsstand: root
- Geprüfter Stand: c73ed9c17436466a68136fd8cfa5922bcf52d6d0 und alle nicht committeten Änderungen
- Nicht im Diff: api/locks extraction/uv.lock web/package-lock.json extraction/evals/results/results.json

### Ergebnis

Phase 0 und Phase 1 sind nicht erfüllt. Es gibt **6 hohe, 1 mittleren und 1 niedrigen Befund**. Die gespeicherten Eval-Ergebnisse stimmen mit dem aktuellen Code überein. Der Code berechnet jedoch den Median falsch.

### Befunde

1. **B1 · Schwere hoch · Sicherheit sicher**  
   **Stelle** [review/review.sh:69](/tmp/tmp.NS2eOM0wZy/files/review/review.sh:69)  
   **Problem** Der geprüfte Stand kann den Review-Auftrag selbst ändern.  
   **Beleg** Das Skript lädt `reviewer-prompt.md` aus dem aktuellen Stand und übergibt seinen Inhalt vor dem Diff als Nutzerauftrag an Codex. Eine Änderung an dieser Datei wird so zur Anweisung an den Reviewer. Der Test verwendet einen festen Ersatzprompt und prüft diese Grenze nicht.

2. **B2 · Schwere hoch · Sicherheit sicher**  
   **Stelle** [.claude/hooks/stop_gate.py:19](/tmp/tmp.NS2eOM0wZy/files/.claude/hooks/stop_gate.py:19), [Makefile:67](/tmp/tmp.NS2eOM0wZy/files/Makefile:67)  
   **Problem** Das Stop-Gate vertraut einem Make-Ziel, das der Agent bearbeiten darf.  
   **Beleg** Entfallen die Prüfaufrufe aus `check-fast`, liefert Make auch bei einem Build- oder Testfehler Exit 0. Der Hook wertet allein diesen Exitcode aus.

3. **B3 · Schwere hoch · Sicherheit sicher**  
   **Stelle** [fact_check.py:19](/tmp/tmp.NS2eOM0wZy/files/extraction/src/countersign_extraction/fact_check.py:19)  
   **Problem** Der Faktencheck akzeptiert Teilstücke von Messwerten und Einheiten als ganze Angaben.  
   **Beleg** `90 mg` wird bei `Glukose 90 mg/dl` als belegt markiert. Auch `5 mmol/l` wird bei `Base Excess -5 mmol/l` als belegt markiert. Beide Beispiele wurden ausgeführt.

4. **B4 · Schwere hoch · Sicherheit sicher**  
   **Stelle** [.claude/settings.json:64](/tmp/tmp.NS2eOM0wZy/files/.claude/settings.json:64), [Makefile:122](/tmp/tmp.NS2eOM0wZy/files/Makefile:122)  
   **Problem** Der Format-Hook erfasst nicht jede Bearbeitung.  
   **Beleg** Nach einer Änderung per Bash startet er nicht. Nach einem `Edit` an `compose.yaml` startet er, aber `format-file` hat dafür keinen Zweig und meldet Erfolg ohne Formatierung.

5. **B5 · Schwere hoch · Sicherheit sicher**  
   **Stelle** [rules.py:152](/tmp/tmp.NS2eOM0wZy/files/extraction/src/countersign_extraction/rules.py:152), [rules.py:188](/tmp/tmp.NS2eOM0wZy/files/extraction/src/countersign_extraction/rules.py:188)  
   **Problem** Die Baseline verletzt die Annotationsregeln für unklare Dosen und den Geltungsbereich von Verneinungen.  
   **Beleg** Bei `Ibuprofen 200 mg oder 400 mg, Dosis unklar` gibt sie `200 mg` aus. Bei `Kein Fieber, Temperatur 38,5 °C, Asthma bekannt` markiert sie das Asthma als ausgeschlossen. Beide Beispiele wurden ausgeführt.

6. **B6 · Schwere hoch · Sicherheit sicher**  
   **Stelle** [harness/live-check.sh:34](/tmp/tmp.NS2eOM0wZy/files/harness/live-check.sh:34), [harness/tests/test_hooks.py:387](/tmp/tmp.NS2eOM0wZy/files/harness/tests/test_hooks.py:387)  
   **Problem** Die Tests weisen die Wirkung mehrerer Sperren nicht nach.  
   **Beleg** Der Live-Test meldet einen blockierten SSH-Zugriff auch bei fehlendem oder leerem `.ssh`-Verzeichnis. Der Registrierungstest bleibt grün, wenn der Edit-Matcher falsch ist und der Skriptname weiter im JSON steht.

7. **B7 · Schwere mittel · Sicherheit sicher**  
   **Stelle** [evaluation.py:118](/tmp/tmp.NS2eOM0wZy/files/extraction/src/countersign_extraction/evaluation.py:118)  
   **Problem** Bei überlappenden Aliasnamen kann die Reihenfolge den F1-Wert ändern.  
   **Beleg** Haben `A` und `B` dieselben übrigen Felder und ist `A` auch Alias von `B`, kann der erste Vorschlag `A` den Gold-Eintrag für `B` belegen. Im ausgeführten Beispiel ergibt `[A, B]` einen Treffer und `[B, A]` zwei. Die gespeicherten Läufe sind davon unberührt.

8. **B8 · Schwere niedrig · Sicherheit sicher**  
   **Stelle** [evaluation.py:307](/tmp/tmp.NS2eOM0wZy/files/extraction/src/countersign_extraction/evaluation.py:307), [report.md:98](/tmp/tmp.NS2eOM0wZy/files/extraction/evals/results/report.md:98)  
   **Problem** Bei gerader Fallzahl verwendet der Bericht den oberen der beiden mittleren Werte als Median.  
   **Beleg** Aus den 40 gespeicherten Qwen-Laufzeiten ergeben sich 33,54 s. Im Bericht stehen 33,82 s.

### Geprüfte Anforderungen

| Anforderung | Status | Fundstelle oder Grund |
|---|---|---|
| Repo-Gerüst mit .NET, FastAPI, Nuxt und PostgreSQL Compose | erfüllt | `api/Countersign.slnx`, `extraction/pyproject.toml`, `web/package.json`, `compose.yaml` |
| `make dev`, `make test`, `make check` mit Build, Tests, Lint und Formatprüfung | erfüllt | Ziele in `Makefile:45–91`. Warnungen schlagen bei .NET, pytest und ESLint fehl. `CA1707` ist für Testnamen ausgenommen. |
| `AGENTS.md` mit maximal 80 Zeilen und schlankes `CLAUDE.md` | erfüllt | 72 Zeilen. `CLAUDE.md` importiert `AGENTS.md` und enthält Claude-spezifische Ergänzungen. |
| Format-Hook nach jeder Bearbeitung | nicht erfüllt | B4 |
| Schnelles Stop-Gate blockiert bei Rot mit Exit 2 | nicht erfüllt | B2 |
| Bestehende Tests und Goldstandard gegen Edit, Write und Bash schützen. Befristete Freigabe außerhalb des Projekts | erfüllt | Statisch umgesetzt in `protect_tests.py`, `release.py` und `.claude/settings.json:27–33`. |
| Sandbox, Domain-Allowlist, Secrets und Schreibgrenzen | erfüllt | Regeln in `.claude/settings.json:3–45`, Schlüssel mit der Dokumentation abgeglichen. Die wirksame Gesamtkonfiguration wurde nicht live geprüft. [Claude-Code-Doku](https://code.claude.com/docs/en/sandboxing) |
| Jeder Hook und jede Sperre mit wirksamem Verstoßtest | nicht erfüllt | B6 |
| Harness ohne projektspezifische Pfade in den Hooks. Projektbefehle über Make | erfüllt | Pfade in `protected-paths` und `settings.json`. Hooks rufen Make-Ziele auf. |
| Gitleaks als Pre-Commit-Prüfung und CI mit `make check` | erfüllt | `.githooks/pre-commit:3`, `.github/workflows/ci.yml:31–32` |
| 40 synthetische deutsche Diktate mit Goldstandard und allen geforderten Schwierigkeiten | erfüllt | 40 verschiedene Texte und 184 Einträge. Alle sechs geforderten Schwierigkeiten sind vertreten. |
| Regelbasierte Baseline und lokales Ollama hinter derselben Schnittstelle | erfüllt | `models.py:71`, `rules.py:225`, `ollama.py:213`. Fehler bei der Baseline siehe B5. |
| Exakter Beleg und Konfidenz je Vorschlag | nicht erfüllt | Beide Felder sind vorhanden. Die Baseline liefert auch Belege, die den vorgeschlagenen Status nicht stützen. Siehe B5. |
| Deterministischer Faktencheck und Markierung ohne Verwerfen | nicht erfüllt | Auffällige Vorschläge bleiben erhalten. Der Check übersieht die Abweichungen in B3. |
| Eval-Bericht mit Precision, Recall und F1 je Typ, Anteil unbelegt und Kalibrierung im Modellvergleich | nicht erfüllt | Alle geforderten Kennzahlen sind vorhanden. Zuordnung und Laufzeitberechnung haben Fehler. Siehe B7 und B8. |
| Keine Sonderfälle für einzelne Gold-Diktate. Prompt und Annotationsregeln synchron | erfüllt | In Lexikon, Regeln und Prompt keine fallbezogenen Sonderfälle gefunden. Der Prompt bildet die Regeln ab. |
| DoD · `make check` grün | nicht prüfbar | Der ausgeführte Befehl endete hier mit Exit 2. Der Schreibschutz und fehlende Abhängigkeiten verhinderten die vollständige Prüfung. |
| DoD · Review je Phase, Befunde behoben oder begründet verworfen | nicht prüfbar | Frühere Berichte fehlen in der Kopie. Der Review-Schritt hat zusätzlich die Schwachstelle B1. |
| DoD · Neues Verhalten zuerst durch einen roten Test abgedeckt | nicht prüfbar | Frühere Testläufe fehlen. Die nachweisbare Lücke in der aktuellen Abdeckung steht in B6. |
| DoD · Phasenzusammenfassung mit Befehl, Ausgabe, Entscheidungen und offenen Punkten | nicht prüfbar | Keine Phasenzusammenfassung vorgelegt. |
| DoD · Änderungen uncommittet, Commit-Nachricht vorgeschlagen, Felix committet je Phase | nicht prüfbar | Kein Git-Verlauf und kein Commit-Vorschlag vorgelegt. |

### Nicht geprüft

- CI, Docker, Live-Claude-Code, echtes Ollama und die vollständigen Tests mit gesperrten Abhängigkeiten wurden nicht ausgeführt. Mit lokal verfügbaren Ersatzversionen bestanden **110 Extraktionstests** und **3 statische Harness-Tests**. Der FastAPI-Health-Test blieb mit diesen Ersatzversionen unverifiziert.
- Baseline, Faktencheck und Bewertungen wurden für alle gespeicherten Fälle nachgerechnet. Der erzeugte Bericht stimmt exakt mit `report.md` überein. Die ursprünglichen Ollama-Antworten und Logprobs lagen nicht vor.
- Die medizinische Richtigkeit des Goldstandards war nicht Teil der Prüfung.
