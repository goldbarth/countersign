# Modellauswahl für Phase 1

Stand: 29.11.2026, Ollama 0.40.7, RTX 4080 Super (16 GB), 32 GB RAM.

## Entscheidung

- **Hauptkandidat:** `qwen3.8:27b`
- **Schneller Gegenkandidat:** `gemma4:26b-a4b-it-qat`
- **Kleiner Vergleich:** `gemma4:12b-it-qat`

Der Denkmodus bleibt aus (`think: false`).
Welches Modell genutzt wird, entscheidet die Auswertung mit den 40 Diktaten.
Sind Qwen und Gemma 26B dabei etwa gleich gut, gewinnt Gemma 26B, weil es etwa viermal so schnell ist.

## Messung

Gemessen wurde ein einziges synthetisches Diktat mit JSON-Schema, Temperatur 0 und 8192 Token Kontext.
Das zeigt, ob ein Modell läuft und wie schnell es ist, sagt aber kaum etwas über die Qualität.
Das Testdiktat darf deshalb nicht in das Eval-Set.
Die Zeiten gelten ohne Denkmodus und ohne das Laden des Modells.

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
  Ob sie sich als Konfidenz eignen, zeigt erst die Kalibrierung.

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
