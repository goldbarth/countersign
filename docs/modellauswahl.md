# Modellauswahl für Phase 1

Stand: 29.11.2026, Ollama 0.40.7, RTX 4080 Super (16 GB), 32 GB RAM.

## Entscheidung

**Genutzt wird `qwen3.8:27b`** mit `think: false` und `draft_num_predict: 0`.

- Vor der Auswertung galt: Sind Qwen und Gemma 26B etwa gleich gut, gewinnt das schnellere Gemma 26B.
  Sie sind nicht etwa gleich gut: Qwen macht weniger falsche Vorschläge (9 statt 20) und übersieht weniger Einträge (12 statt 20).
- Nur 1 der 9 falschen Vorschläge von Qwen hat eine Konfidenz ab 0,90, bei Gemma 26B sind es 4 von 20.
  Wahrscheinlich werden solche Fehler bei der Prüfung am leichtesten übersehen.
  Gemessen ist das noch nicht, das ist frühestens in Phase 4 möglich.
- Qwen braucht im Median 34 s pro Diktat, Gemma 26B 3 s.
  Das ist vertretbar, weil die Extraktion in Phase 2 im Hintergrund läuft.
- Ist die Wartezeit im Alltag zu lang, ist Gemma 26B die Alternative.

## Auswertung mit 40 Diktaten

Synthetische Daten, von KI erstellt und von einer zweiten KI gegengeprüft (`gpt-6.2-sol`). Keine medizinische Fachprüfung.
Details: [Prüfung des Goldstandards](goldstandard-pruefung.md), vollständiger Bericht: [report.md](../extraction/evals/results/report.md)

Die Werte gelten für 184 erwartete Einträge.
Richtig ist ein Vorschlag nur, wenn alle Felder stimmen.

| | Baseline | `qwen3.8:27b` | `gemma4:26b-a4b-it-qat` | `gemma4:12b-it-qat` |
|---|---|---|---|---|
| Precision | 0,83 | 0,95 | 0,89 | 0,86 |
| Recall | 0,66 | 0,93 | 0,89 | 0,91 |
| F1 | 0,74 | 0,94 | 0,89 | 0,89 |
| Falsche Vorschläge | 24 von 145 | 9 von 181 | 20 von 184 | 27 von 195 |
| davon mit Konfidenz ab 0,90 | 21 | 1 | 4 | 12 |
| Übersehene Einträge (von 184) | 63 | 12 | 20 | 16 |
| Nicht belegt | 0 | 5 | 4 | 15 |
| Trennschärfe der Konfidenz | 0,37 | 0,92 | 0,89 | 0,82 |
| Median pro Diktat | 0 s | 34 s | 3 s | 4 s |
| Fehlgeschlagene Diktate | 0 | 0 | 0 | 0 |

- Der F1-Vorsprung von Qwen auf Gemma 26B beträgt 0,05 (95-%-Intervall 0,01 bis 0,09).
  Das Intervall stammt aus einem einmaligen Bootstrap über die Diktate mit 5000 Stichproben und steht nicht im Bericht.
  Bei 40 Diktaten ist es breit und berücksichtigt keine Fehler im Goldstandard.
- Bei den LLMs sind Vorschläge mit niedriger Konfidenz öfter falsch.
  Bei der Baseline ist es umgekehrt, ihre Konfidenz taugt nicht zum Sortieren.
- Nach dem Codex-Review wurden Faktencheck, Zuordnung und Median korrigiert und die gespeicherten Antworten neu bewertet.
  Geändert haben sich nur die Mediane, um höchstens 0,3 s.
- Auch belegte Vorschläge können falsch sein: 7 bei Qwen, 17 bei Gemma 26B und 15 bei Gemma 12B.
- Goldstandard, Prompt und Baseline stammen von derselben KI (`claude-opus-5-5`).
  Die Baseline wurde nicht an die Ergebnisse angepasst.
  Der Prompt wurde vor dem Lauf anhand eigener Diktate außerhalb des Eval-Sets verbessert.
  Außerdem kamen zwei klarere Regeln aus der [Prüfung des Goldstandards](goldstandard-pruefung.md) dazu.

### Spekulatives Decoding

- Qwen nutzt es standardmäßig (`draft_num_predict 4`).
  Ollama 0.40.7 liefert dann aber nur einen einzigen Logprob, und ohne Logprobs gibt es keine Konfidenz.
- Deshalb ist es für alle Modelle ausgeschaltet.
  Gemessen an einem kurzen eigenen Diktat schafft Qwen damit 8 Token/s, Gemma 26B 82 und Gemma 12B 71.
- Die Logprobs gelten anscheinend vor der Einschränkung durch das JSON-Schema.
  Deshalb zählen für die Konfidenz nur die Werte, nicht die erzwungenen Feldnamen.

## Erste Messung vor der Auswertung

Gemessen wurde ein einziges synthetisches Diktat mit JSON-Schema, Temperatur 0 und 8192 Token Kontext.
Das zeigt, ob ein Modell läuft und wie schnell es ist, sagt aber kaum etwas über die Qualität.
Das Testdiktat darf deshalb nicht in das Eval-Set.
Die Zeiten gelten ohne Denkmodus und ohne das Laden des Modells.
Spekulatives Decoding war dabei nicht ausdrücklich ausgeschaltet.

| Modell | Anteil auf der GPU | Token/s | Zeit | Inhalt |
|---|---|---|---|---|
| `qwen3.8:27b` | 63 % | 20 | 40 s | keine Fehler aufgefallen |
| `gemma4:26b-a4b-it-qat` | 97 % | 80 | 10 s | Einnahmedauer von Amoxicillin fehlt |
| `gemma4:12b-it-qat` | 100 % | 73 | 8 s | bekannte Hypertonie als "historical" eingeordnet |
| `granite4.2:8b-q8_0` | 100 % | 67 | 10 s | Hypertonie und Appendektomie fehlen, Blutdruck als Atemfrequenz eingetragen |

- Ohne Denkmodus lieferten alle vier Modelle gültiges JSON, und jeder Beleg stand wörtlich im Text.
  Auch die falschen Einträge hatten also einen korrekten Beleg, der Faktencheck allein erkennt solche Fehler nicht.
- Mit Denkmodus erreichten Gemma 26B und Granite das Limit von 6000 Token, ohne JSON auszugeben.
  Bei Qwen und Gemma 12B dauerte es länger, ohne den Inhalt zu verbessern.
- Ollama liefert Logprobs auch zusammen mit einem JSON-Schema.
  Bei Qwen gilt das nur ohne spekulatives Decoding, siehe oben.

## Deutsch laut EuroEval

Rangliste vom 27.11.2026, beim Rangwert ist niedriger besser, bei NER (GermEval) höher.
Getestet wurden nicht die komprimierten Ollama-Varianten, und medizinische Texte sind nicht enthalten.

| Modell | Rangwert | NER |
|---|---|---|
| Qwen3.8-27B | 1,76 | 76,8 |
| Gemma 4 12B | 2,05 | 72,9 |
| Gemma 4 26B-A4B | 2,13 | 74,4 |

Die Unsicherheitsbereiche der Rangwerte überschneiden sich teilweise.
Granite 4.2, Bonsai 2.5, Inkling 2 Mini und Kolibri 1.1 sind nicht gelistet.

## Später noch einmal prüfen

- **Kolibri 1.1** (Aleph Alpha, 23.11.2026): auf Deutsch und Englisch spezialisiert.
  Läuft erst nach dem Merge von <https://github.com/ggml-org/llama.cpp/pull/32891>, und Ollama muss die Änderung danach übernehmen.
  Q3 ist 36 GB groß und bräuchte neben der GPU viel RAM.
- **Ternary-Bonsai-2.5-27B** (24.11.2026): Ollama 0.40.7 kann die `Q2_0`-Datei nicht lesen (`unsupported tensor "output.weight" size overflows`).
- **Inkling 2 Mini** (20.11.2026): Ollama 0.40.7 ist zu alt.
  Laut Hersteller kann die Qualität außerhalb des Englischen schlechter sein.

## Quellen

- <https://euroeval.com/leaderboards/Monolingual/german/>
- <https://ollama.com/library/qwen3.8>
- <https://ollama.com/library/gemma4>
- <https://ollama.com/library/granite4.2>
- <https://huggingface.co/Aleph-Alpha/Kolibri-1.1-GGUF>
- <https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF>
- <https://thinkingmachines.ai/model-card/inkling-2-mini/>
