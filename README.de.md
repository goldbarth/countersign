<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/wordmark/countersign-wordmark-on-dark.svg">
  <img alt="Countersign" src="docs/assets/wordmark/countersign-wordmark-on-light.svg" width="380">
</picture>

Macht aus deutschen medizinischen Diktaten strukturierte Vorschläge, die ein Mensch am Text prüft.


[English](README.md) · **Deutsch**

**KI schlägt vor. Sie zeichnen gegen.**

Countersign macht aus deutschen medizinischen Diktaten strukturierte Vorschläge zu Diagnosen, Medikamenten und Befunden.
In der Prüfansicht lassen sie sich am Originaltext prüfen, ändern oder verwerfen.

</div>

![Zielentwurf der Prüfansicht mit markiertem Originaldiktat und ausgewähltem Medikationsvorschlag](docs/assets/mockups/countersign-pruefansicht.png)

*Zielentwurf der Prüfansicht. Bei Prednisolon sind Dosis, Häufigkeit und Dauer direkt mit der markierten Stelle im Diktat abgleichbar.*

> **Synthetische Daten.** Die Diktate wurden von KI erstellt und von einer zweiten KI gegengeprüft.
> Eine medizinische Fachprüfung fand nicht statt.
> Countersign ist für synthetische Testdaten vorgesehen.
> Es ist nicht für den klinischen Einsatz gedacht und darf nicht mit echten Patientendaten genutzt werden.
> [Prüfung des Goldstandards](docs/goldstandard-pruefung.md)

---

## Stand

Extraktion, API, Prüfoberfläche und Messung funktionieren, und die Pilotmessung ist abgeschlossen.
Ich setze den gezeigten Entwurf schrittweise in der bestehenden Prüfoberfläche um.
Danach kann ich mit einem anderen Testsatz erneut messen.

<details>
<summary>Aufgaben im Frontend-Meilenstein</summary>

| Issue | Aufgabe | Status |
| --- | --- | --- |
| [#1](https://github.com/goldbarth/countersign/issues/1) | Design-Tokens und Schriften einbinden | ☑ Erledigt |
| [#2](https://github.com/goldbarth/countersign/issues/2) | Gemeinsamer Seitenrahmen mit Hinweisleiste und Kopfzeile | ☑ Erledigt |
| [#3](https://github.com/goldbarth/countersign/issues/3) | Einzelne Seiten statt einer gemeinsamen Ansicht | ☑ Erledigt |
| [#4](https://github.com/goldbarth/countersign/issues/4) | Seite für alle Diktate | ☑ Erledigt |
| [#5](https://github.com/goldbarth/countersign/issues/5) | Seite für neue Diktate | ☑ Erledigt |
| [#26](https://github.com/goldbarth/countersign/issues/26) | Alte Farb- und Schriftvariablen in allen Komponenten ersetzen | ☑ Erledigt|
| [#15](https://github.com/goldbarth/countersign/issues/15) | Diktatliste: Textvorschau und Anzahl der Vorschläge | ☑ Erledigt |
| [#23](https://github.com/goldbarth/countersign/issues/23) | API: Warteschlangenposition für wartende Diktate | ☑ Erledigt |
| [#24](https://github.com/goldbarth/countersign/issues/24) | Seite für alle Diktate vervollständigen | ☑ Erledigt |
| [#25](https://github.com/goldbarth/countersign/issues/25) | Seite für neue Diktate vervollständigen | ☐ Offen |
| [#6](https://github.com/goldbarth/countersign/issues/6) | Prüfansicht: Grundlayout und Fallkopf | ☐ Offen |
| [#7](https://github.com/goldbarth/countersign/issues/7) | Prüfansicht: Diktatblatt mit Textmarkierungen | ☐ Offen |
| [#8](https://github.com/goldbarth/countersign/issues/8) | Prüfansicht: Vorschlagskarte | ☐ Offen |
| [#9](https://github.com/goldbarth/countersign/issues/9) | Prüfansicht: Drei Entscheidungsoptionen | ☐ Offen |
| [#28](https://github.com/goldbarth/countersign/issues/28) | Prüfansicht: Formular zum Ändern von Vorschlägen gestalten | ☐ Offen |
| [#10](https://github.com/goldbarth/countersign/issues/10) | Prüfansicht: Markierung für offene Vorschläge | ☐ Offen |
| [#11](https://github.com/goldbarth/countersign/issues/11) | Prüfansicht: Fixierte Leiste zum Gegenzeichnen | ☐ Offen |
| [#12](https://github.com/goldbarth/countersign/issues/12) | Prüfansicht: Hinweis zur KI-Herkunft | ☐ Offen |
| [#13](https://github.com/goldbarth/countersign/issues/13) | Prüfansicht: Wartend, in Bearbeitung, fehlgeschlagen | ☐ Offen |
| [#27](https://github.com/goldbarth/countersign/issues/27) | Fehler- und Lademeldungen an das Design anpassen | ☐ Offen |
| [#16](https://github.com/goldbarth/countersign/issues/16) | Zeitstempel pro Entscheidung speichern | ☐ Offen |
| [#14](https://github.com/goldbarth/countersign/issues/14) | Prüfansicht: Gegengezeichnet | ☐ Offen |

[GitHub-Meilenstein öffnen](https://github.com/goldbarth/countersign/milestone/1)

</details>

---

## Ergebnisse

### Extraktion

Ausgewertet wurden 40 Diktate mit 184 erwarteten Einträgen.
Ein Vorschlag gilt nur als richtig, wenn alle Felder stimmen.

| | Precision | Recall | F1 | Falsche Vorschläge | davon mit Konfidenz ab 0,90 |
|---|---|---|---|---|---|
| Regeln (Baseline) | 0,83 | 0,66 | 0,74 | 24 von 145 | 21 |
| **Qwen (`qwen3.8:27b`)** | **0,95** | **0,93** | **0,94** | **9 von 181** | **1** |

- Bei Qwen sind unsichere Vorschläge öfter falsch, deshalb taugt die Konfidenz zum Sortieren.
  Bei der Baseline ist es umgekehrt.
- 5 der 181 Vorschläge von Qwen sind nicht belegt, 2 davon sind falsch.
- 7 der 176 belegten Vorschläge sind ebenfalls falsch.
  **Der Faktencheck zeigt, woher ein Vorschlag kommt. Ob er stimmt, zeigt er nicht.**
  "Kein Fieber" belegt auch den falschen Vorschlag "Fieber: vorhanden".

Quellen: [Eval-Bericht](extraction/evals/results/report.md), [Modellauswahl](docs/modellauswahl.md)

### Prüfung

In der Pilotmessung habe ich 10 Diktate mit eingestreuten Fehlern geprüft.

| | Ergebnis |
|---|---|
| Gefundene Fehler | 10 von 10 |
| davon im ausführlichen Bereich oben | 5 von 5 |
| davon im kompakten Bereich | 5 von 5 |
| Falsche Alarme | 1 von 38 richtigen Vorschlägen |
| Prüfzeit, grober Richtwert | Median 65 Sekunden pro Diktat |

- **Das ist kein Nachweis, dass die Oberfläche sicher ist.**
  Wären alle Fehler gleich schwer und unabhängig voneinander, könnte ich auf Dauer trotzdem bis zu rund 26 % übersehen (einseitige 95-%-Grenze).
- Nach den Messregeln wird die Oberfläche allein wegen dieses Ergebnisses nicht geändert.
- Der falsche Alarm zeigt eine Lücke im Datenformat.
  Ein HbA1c-Wert von vor drei Monaten hat kein Feld für den Zeitpunkt und sieht deshalb wie ein aktueller Wert aus.
- Laut Goldstandard enthielten die Diktate auch 2 Fehler von Qwen, beide wurden angenommen.
  Beide Vorschläge lassen sich mit dem Text vereinbaren und weichen nur beim Namen oder im Feld "Wert" vom Goldstandard ab.

Quellen: [Messbericht](extraction/evals/measurements/report.md), [Auswertung der Pilotmessung](docs/pilotmessung.md), [Messregeln](docs/messung.md)

### Wartezeit

Die Wartezeit wird getrennt von der Prüfzeit gemessen.
Dafür wurden 3 normale Diktate innerhalb von 14 Sekunden gesendet:

| | Median |
|---|---|
| Warteschlange | 77,6 Sekunden |
| Extraktion mit Qwen | 39,7 Sekunden |
| Prüfzeit | 33,0 Sekunden |

Es läuft immer nur eine Extraktion gleichzeitig, deshalb warten später gesendete Diktate länger.
Schon während der Extraktion kann man das Diktat lesen oder ein anderes prüfen.
Drei Diktate reichen nicht für allgemeine Aussagen.
Im Eval mit 40 Diktaten brauchte Qwen im Median 34 Sekunden pro Diktat, gemessen auf einer RTX 4080 Super mit 16 GB.

---

## Architektur

```mermaid
flowchart LR
    Web["Prüfoberfläche<br/>Nuxt, Vue 3"] -->|Diktate, Prüfungen| API["API und Warteschlange<br/>.NET 10, FastEndpoints"]
    API <--> DB[("PostgreSQL")]
    API -->|Diktattext| Extraction["Extraktion und Faktencheck<br/>Python, FastAPI"]
    Extraction --> Ollama["Ollama<br/>qwen3.8:27b"]
    Tools["Testsätze und Bericht<br/>Python"] <--> API

    classDef work fill:#0e3c36,stroke:#397d6e,color:#f5f5f5
    class Web,API,DB,Extraction,Ollama,Tools work
```

1. Die API speichert das Diktat und antwortet sofort.
   Die Warteschlange liegt in PostgreSQL, ein Dienst in der API arbeitet sie ab.
2. Der Python-Dienst lässt Qwen Vorschläge machen und prüft ihre Belege.
   Alle Vorschläge erscheinen gemeinsam, wenn der Faktencheck fertig ist.
3. Die Prüfentscheidungen werden zusammen gespeichert, und zwar nur einmal.
   Dazu kommt ein lokales Protokoll für die Messung.
   Die ursprünglichen Vorschläge bleiben erhalten.
4. Im Test erhält die Oberfläche nur die Vorschläge, nicht die Lösungen.
   In den Messdaten erscheinen sie erst, wenn alle Testdiktate geprüft sind.

Das Datenformat ist an FHIR angelehnt (Condition, MedicationStatement, Observation).
Werte bleiben so, wie sie diktiert wurden.

---

## Tech-Stack

| Bereich | Technik |
|---|---|
| Prüfoberfläche | Nuxt 4 · Vue 3 · TypeScript |
| API und Warteschlange | .NET 10 · FastEndpoints · EF Core |
| Extraktion und Faktencheck | Python 3.13 · FastAPI · Pydantic |
| Datenbank | PostgreSQL 18 mit Docker Compose |
| Modell | `qwen3.8:27b` mit Ollama, lokal |
| CI | GitHub Actions |

---

## Grenzen

- **Daten:** Alle Texte sind synthetisch und wurden nicht medizinisch geprüft.
  Echte Diktate können schwieriger sein.
- **Testperson:** Nur ich habe geprüft.
  Ich habe keine medizinische Ausbildung und kenne das Projekt.
  Ich wusste vorher nicht, dass Fehler eingebaut waren.
  Projektauftrag, Messregeln und Anleitung nannten sie aber, ohne die betroffenen Vorschläge zu verraten.
- **Umfang:** 10 Testdiktate sind wenig, und es gab keinen Vergleich mit einer anderen Oberfläche.
  Da alle Fehler gefunden wurden, zeigt der Test auch nicht, wo Schwachstellen liegen.
- **Prüfzeit:** Sie ist nur ein grober Richtwert.
  Vergehen mehr als 2 Minuten ohne Entscheidung, zählt die Prüfzeit dieses Diktats nicht, kürzere Unterbrechungen fallen aber nicht auf.
- **Übersehene Einträge:** Fehlt ein Vorschlag, kann man ihn beim Prüfen nicht ergänzen.
  Im Eval fehlten bei Qwen 12 der 184 erwarteten Einträge oder waren nicht ganz richtig.
- **Zeitbezug:** Befunde haben kein Feld für den Zeitpunkt.
- **Bedienung:** In Fenstern bis 960 Pixel Breite steht das Diktat über den Vorschlägen.
  Entscheidungen, die noch nicht gespeichert sind, gehen beim Neuladen der Seite verloren.
- **Betrieb:** Login, Rechte, Deployment, Spracherkennung und strenge FHIR-Konformität gehören nicht zum Projekt.
  Startet die API ohne Datenbank, scheitert das Speichern neuer Diktate.

---

## Starten

Voraussetzungen sind [mise](https://mise.jdx.dev), Docker mit Compose, `make` und [Ollama](https://ollama.com).
Mise installiert die übrigen Werkzeuge in den festgelegten Versionen.
Getestet wurde unter Linux auf einer RTX 4080 Super mit 16 GB und 32 GB RAM.

```bash
mise trust && mise install
make setup
ollama pull qwen3.8:27b
make dev
```

Ollama muss dabei laufen.
Die Oberfläche ist danach unter http://127.0.0.1:3000 erreichbar.

| Befehl | Zweck |
|---|---|
| `make check` | alle Prüfungen ausführen, braucht die Datenbank (`docker compose up -d --wait`) |
| `make eval MODELS="qwen3.8:27b"` | Baseline und Qwen neu auswerten, überschreibt die gespeicherten Eval-Ergebnisse |
| `make review-test SET=probe` | Probesatz laden, während `make dev` läuft; für die Messsätze `1`, `2` oder `3` |
| `make report` | Messdaten speichern und den Bericht schreiben, während `make dev` läuft |
| `make report-rerender` | Bericht ohne API aus den gespeicherten Daten neu erzeugen |

Jeden der Messsätze 1 bis 3 kann man pro Datenbank nur einmal laden, weil man seine Fehler danach kennt.
`make report` überschreibt die gespeicherten Messdaten mit denen aus der eigenen Datenbank.

---

## Tests

| Ebene | Umfang |
|---|---|
| API · xUnit | Endpunkte, Warteschlange, Neustarts und Prüfungen mit einer echten PostgreSQL-Datenbank |
| Extraktion · pytest | Regeln, Modellanbindung, Faktencheck, Eval, Testsätze und Bericht |
| Web · Vitest | Prüfablauf, Tastatur, Belegstellen, Zeitmessung und Polling mit simulierter API |
| Web · Playwright | URLs für Diktatliste, Formular und Prüfansicht, die Zurück-Navigation im Browser sowie das Layout der Diktatliste auf breiten und schmalen Bildschirmen |
| Harness · unittest | absichtliche Verstöße, die von den Hooks gestoppt werden müssen |

```bash
# Alle Prüfungen mit PostgreSQL und Chromium
make check

# Build, Lint, Format und Tests ohne Datenbank und Modell
make check-fast

# Routing-Tests im Browser
make check-web-routing
```

Starte vor `make check` PostgreSQL mit `docker compose up -d --wait`.
Installiere für die Routing-Tests nach `make setup` einmalig Chromium mit `(cd web && npx playwright install chromium)`.

---

## Wie es entstanden ist

Die erste Version ist mit Claude Code entstanden, Phase für Phase nach dem [Projektauftrag](docs/projektauftrag.md).
Ich habe die Ziele vorgegeben, geschützte Dateien freigegeben, im Browser getestet und committet.

Die aktuelle Überarbeitung der Oberfläche setze ich selbst um. [Frontend-Meilenstein](https://github.com/goldbarth/countersign/milestone/1)

Das Projekt ist gleichzeitig der Pilot für diese Harness:

- **Testschutz:** Geschützte Dateien wie bestehende Tests, der Goldstandard und das `Makefile` sind nach dem Commit für den Agenten gesperrt.
  Nur ich kann sie für eine Stunde freigeben.
- **Stop-Gate:** Wenn der Agent seine Arbeit beendet, läuft `make check-fast`.
  Solange dabei etwas rot ist, wird er blockiert.
- **Sandbox:** Für Shell-Befehle des Agenten sind Schreibrechte und Netzwerkzugriff eingeschränkt.
- **Rot vor Grün:** Neues Verhalten beginnt mit einem Test, der aus dem erwarteten Grund scheitert.
  Einzelne Testfälle passten schon vorher, zum Beispiel wenn nichts passieren soll.
  Bei wichtigen Stellen prüfen absichtlich eingebaute Fehler, ob die Tests sie finden.
- **Zweite KI:** Am Ende jeder Phase prüft Codex die Änderungen.
  In den Phasen 0 bis 3 gab es 15 Befunde: 12 wurden behoben und 3 mit Begründung abgelehnt.

Auch die Harness-Regeln werden getestet: mit absichtlichen Verstößen, die gestoppt werden müssen.
Befunde und Entscheidungen stehen in [review/reports](review/reports), die Regeln für Agenten in [AGENTS.md](AGENTS.md).

---

## Lizenz

[MIT](LICENSE) © Felix Wahl
