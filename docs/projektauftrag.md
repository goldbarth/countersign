# Projektauftrag: Countersign

## Ziel

Eine kleine Anwendung, die aus einem medizinischen Diktat-Text strukturierte Vorschläge erzeugt (Diagnosen, Medikation, Befunde) und sie so anzeigt, dass ein Mensch sie schnell und sicher prüfen kann.

Leitfrage des Projekts: **Wie zeigt man KI-Vorschläge so an, dass die Prüfung an den richtigen Stellen passiert?** Gemeint ist: wenige Fehler, sichtbare Unsicherheit, schnelles Korrigieren und kein blindes Durchwinken.

Das Projekt ist gleichzeitig der Pilot für meine Agent-Harness.

## Arbeitsweise für den Agenten

- Entscheidungen, die sich rückgängig machen lassen, triffst du selbst nach deiner Empfehlung und listest sie am Ende jeder Phase auf.
- Frag nur bei Dingen, die sich nicht rückgängig machen lassen.
- Arbeite Phase für Phase. Nach jeder Phase hältst du an und zeigst kurz: was gebaut wurde, wie es geprüft wurde und was offen ist. Danach reviewe ich.
- Neues Verhalten bekommt zuerst einen fehlschlagenden Test, dann die Umsetzung.
- Eine Phase gilt erst als fertig, wenn `make check` grün ist. Nach dem Review committet Felix die Phase (ein Commit pro Phase).

## Feste Entscheidungen

| Bereich | Entscheidung |
|---|---|
| Frontend | Nuxt mit Vue 3 und TypeScript |
| API | C# / .NET 10 mit FastEndpoints, EF Core und xUnit |
| Extraktion | Python mit FastAPI, Pydantic und pytest |
| Datenbank | PostgreSQL über Docker Compose |
| Modell | Lokales Modell über Ollama, keine kostenpflichtige API. Das konkrete Modell wählst du nach meiner Hardware |
| Daten | Nur synthetische, selbst erstellte Diktat-Texte |
| Datenformat | An FHIR angelehnt (Condition, MedicationStatement, Observation), aber nicht streng validiert |
| Sprache der Texte | Deutsch |

## Nicht im Umfang

Login und Rechte, Kubernetes, Spracherkennung (Eingabe ist Text), echte Patientendaten, strenge FHIR-Konformität, Deployment.

## Phasen

### Phase 0: Repo und Harness

- Repo-Gerüst, `Makefile` mit `make dev`, `make test`, `make check` (Build mit Warnungen als Fehler, alle Tests, Lint, Format).
- `AGENTS.md` mit höchstens 80 Zeilen: Befehle, Definition of Done, Git-Regeln, Fallstricke. `CLAUDE.md` enthält nur `@AGENTS.md` und Claude-spezifische Ergänzungen.
- Hooks in `.claude/settings.json`:
  - **Format-Hook** nach jeder Bearbeitung.
  - **Stop-Gate:** führt `make check` in der schnellen Variante aus und blockiert mit Exit 2, solange etwas rot ist.
  - **Testschutz:** blockiert Änderungen an bestehenden Testdateien und am Eval-Goldstandard, sowohl über Edit/Write als auch über Bash. Die Freigabe liegt außerhalb dessen, was der Agent schreiben darf.
- Sicherheit in `.claude/settings.json`: Sandbox an, Domain-Allowlist nur für Paketregistries, Git-Host und Ollama, Deny-Regeln für Secrets (`.env*`, `~/.ssh`) und Schreiben außerhalb des Projekts. Prüfe die Schlüssel gegen die aktuelle Claude-Code-Doku.
- Jeder Hook und jede Sperre bekommt einen Test, der zeigt, dass ein absichtlich eingebauter Verstoß gestoppt wird.
- Baue alles so, dass Regeln, Hooks und Settings später in ein eigenes Harness-Repo herausgezogen werden können (keine projektspezifischen Pfade in den Hook-Skripten, Projektbefehle nur über `make`).
- `gitleaks` als Pre-Commit-Prüfung, CI-Workflow mit `make check`.

### Phase 1: Eval-Set und Extraktion (noch ohne Oberfläche)

- 40 synthetische Diktate mit Goldstandard (erwartete Einträge je Text). Darunter bewusst schwierige Fälle: Verneinung ("kein Fieber"), Verdacht vs. gesicherte Diagnose, Dosierungen, Abkürzungen, Tippfehler, Mehrdeutigkeiten.
- Zwei Extraktoren hinter derselben Schnittstelle:
  - eine regelbasierte Baseline
  - die LLM-Extraktion über Ollama
- **Jeder Vorschlag enthält einen Beleg:** die exakte Textstelle, aus der er stammt, und eine Konfidenz.
- **Faktencheck (deterministisch):** Für jeden Vorschlag wird geprüft, ob die Textstelle wirklich im Diktat vorkommt und ob Werte wie Dosis und Einheit darin stehen. Was durchfällt, wird als "nicht belegt" markiert statt still verworfen.
- Eval-Skript mit Bericht: Precision, Recall und F1 je Eintragstyp, Anteil "nicht belegt", Kalibrierung (sind unsichere Vorschläge wirklich öfter falsch?), Vergleich Baseline gegen LLM.

### Phase 2: API

- .NET-API, die Diktate annimmt, die Extraktion aufruft und Diktate, Vorschläge und Prüfentscheidungen in PostgreSQL speichert.
- **Extraktion im Hintergrund:** Die API speichert das Diktat und antwortet sofort. Jedes Diktat hat einen Status: wartend, läuft, bereit oder fehlgeschlagen.
- **Warteschlange:** Sie liegt in PostgreSQL und wird von einem Hintergrunddienst in der .NET-API abgearbeitet, ohne zusätzliches System. Es läuft immer nur eine Extraktion gleichzeitig, weitere Diktate werden während der Prüfung vorbereitet. Nach einem Neustart werden abgebrochene Extraktionen wieder aufgenommen.
- **Modell vorladen:** Das Modell wird beim Öffnen der App geladen und bleibt über `keep_alive` im Speicher.
- Integrationstests für die wichtigsten Endpunkte.

### Phase 3: Prüfoberfläche

Ein einziger Bildschirm:
- links das Diktat, die Belegstellen farbig markiert
- rechts die Vorschläge, sortiert nach Prüfbedarf: "nicht belegt" und niedrige Konfidenz oben, sichere Vorschläge kompakt unten
- pro Vorschlag annehmen, ändern oder verwerfen, mit Tastatur bedienbar
- Klick auf einen Vorschlag springt zur Textstelle
- erst nach der Prüfung wird gespeichert

Wartezeit:
- Der Status der Diktate ist sichtbar. Das Diktat selbst kann schon gelesen werden, während die Extraktion läuft.
- Vorschläge erscheinen erst, wenn alle fertig sind und der Faktencheck durch ist. Sie werden nicht einzeln eingeblendet, damit die sortierte Liste nicht springt.
- Die regelbasierten Vorschläge werden nicht vorab als Platzhalter gezeigt, weil sie das Urteil beeinflussen können.

### Phase 4: Messung und README

- Lokales Ereignisprotokoll der Prüfung: Zeit bis zur Bestätigung, Korrekturen, Verwerfungen.
- Die Prüfzeit beginnt erst, wenn die Vorschläge sichtbar sind. Die Wartezeit wird getrennt gemessen.
- Prüfmodus mit absichtlich eingestreuten falschen Vorschlägen. Gemessen wird, wie viele davon beim Prüfen gefunden werden.
- Bericht, der Eval-Ergebnisse und Prüfmessungen zusammenfasst.
- README: Leitfrage, Architektur, Ergebnisse mit Zahlen, Grenzen, Entstehung mit Agent-Harness.
  Pflichthinweis mit Link auf [goldstandard-pruefung.md](goldstandard-pruefung.md): „Synthetische Daten, von KI erstellt und von einer zweiten KI gegengeprüft. Keine medizinische Fachprüfung.“

## Definition of Done (gilt für jede Phase)

`make check` grün, neues Verhalten durch zuerst roten Test abgedeckt, Belege der Prüfung (Befehl und Ausgabe) in der Phasenzusammenfassung, Commit-Nachricht vorgeschlagen.
