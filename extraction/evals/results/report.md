# Eval-Bericht

Erstellt: 2026-11-29T12:01:04+01:00, 40 Diktate.
Gespeicherte Antworten neu bewertet: 2026-11-29T14:03:43+01:00

Synthetische Daten, von KI erstellt und von einer zweiten KI gegengeprüft. Keine medizinische Fachprüfung.
Details: [Prüfung des Goldstandards](../../../docs/goldstandard-pruefung.md)

## Qualität

Precision, Recall und F1 zählen nur Vorschläge, bei denen alle Felder stimmen.
Bei "F1 Name" müssen nur Typ und Name stimmen.
Fehlgeschlagene Diktate zählen als komplett übersehen.

| Typ | Extraktor | Vorschläge | Erwartet | Precision | Recall | F1 | F1 Name |
|---|---|---|---|---|---|---|---|
| Gesamt | rules | 145 | 184 | 0,83 | 0,66 | 0,74 | 0,84 |
| Gesamt | qwen3.8:27b | 181 | 184 | 0,95 | 0,93 | 0,94 | 0,96 |
| Gesamt | gemma4:26b-a4b-it-qat | 184 | 184 | 0,89 | 0,89 | 0,89 | 0,96 |
| Gesamt | gemma4:12b-it-qat | 195 | 184 | 0,86 | 0,91 | 0,89 | 0,95 |
| Diagnosen | rules | 43 | 51 | 0,81 | 0,69 | 0,74 | 0,85 |
| Diagnosen | qwen3.8:27b | 51 | 51 | 0,92 | 0,92 | 0,92 | 0,92 |
| Diagnosen | gemma4:26b-a4b-it-qat | 52 | 51 | 0,79 | 0,80 | 0,80 | 0,95 |
| Diagnosen | gemma4:12b-it-qat | 55 | 51 | 0,89 | 0,96 | 0,92 | 0,92 |
| Medikation | rules | 40 | 41 | 0,70 | 0,68 | 0,69 | 0,91 |
| Medikation | qwen3.8:27b | 42 | 41 | 0,95 | 0,98 | 0,96 | 0,99 |
| Medikation | gemma4:26b-a4b-it-qat | 42 | 41 | 0,93 | 0,95 | 0,94 | 0,99 |
| Medikation | gemma4:12b-it-qat | 42 | 41 | 0,86 | 0,88 | 0,87 | 0,99 |
| Befunde | rules | 62 | 92 | 0,94 | 0,63 | 0,75 | 0,81 |
| Befunde | qwen3.8:27b | 88 | 92 | 0,97 | 0,92 | 0,94 | 0,97 |
| Befunde | gemma4:26b-a4b-it-qat | 90 | 92 | 0,93 | 0,91 | 0,92 | 0,96 |
| Befunde | gemma4:12b-it-qat | 98 | 92 | 0,85 | 0,90 | 0,87 | 0,95 |

## F1 nach Schwierigkeit

Gezählt werden alle Einträge der Diktate mit diesem Merkmal, nicht nur die schwierigen.

| Merkmal | Diktate | rules | qwen3.8:27b | gemma4:26b-a4b-it-qat | gemma4:12b-it-qat |
|---|---|---|---|---|---|
| abkuerzung | 12 | 0,75 | 0,90 | 0,87 | 0,85 |
| dosierung | 17 | 0,78 | 0,97 | 0,92 | 0,90 |
| einfach | 4 | 1,00 | 0,92 | 0,85 | 0,81 |
| mehrdeutig | 8 | 0,60 | 0,88 | 0,86 | 0,82 |
| tippfehler | 6 | 0,78 | 1,00 | 1,00 | 0,92 |
| verdacht | 9 | 0,68 | 0,98 | 0,95 | 0,97 |
| verneinung | 14 | 0,72 | 0,95 | 0,85 | 0,90 |

## Faktencheck

Die letzten beiden Spalten zeigen, wie viele Vorschläge jeweils falsch sind.

| Extraktor | Nicht belegt | Falsch, nicht belegt | Falsch, belegt |
|---|---|---|---|
| rules | 0 von 145 (0 %) | 0 von 0 | 24 von 145 |
| qwen3.8:27b | 5 von 181 (3 %) | 2 von 5 | 7 von 176 |
| gemma4:26b-a4b-it-qat | 4 von 184 (2 %) | 3 von 4 | 17 von 180 |
| gemma4:12b-it-qat | 15 von 195 (8 %) | 12 von 15 | 15 von 180 |

## Kalibrierung

Gut kalibriert heißt: Die mittlere Konfidenz entspricht etwa dem Anteil der richtigen Vorschläge.

| Extraktor | Konfidenz | Vorschläge | Mittlere Konfidenz | Anteil richtig |
|---|---|---|---|---|
| rules | unter 0,50 | 0 | - | - |
| rules | 0,50 bis 0,70 | 16 | 0,50 | 1,00 |
| rules | 0,70 bis 0,90 | 32 | 0,70 | 0,91 |
| rules | ab 0,90 | 97 | 0,90 | 0,78 |
| qwen3.8:27b | unter 0,50 | 8 | 0,41 | 0,62 |
| qwen3.8:27b | 0,50 bis 0,70 | 19 | 0,58 | 0,79 |
| qwen3.8:27b | 0,70 bis 0,90 | 21 | 0,82 | 0,95 |
| qwen3.8:27b | ab 0,90 | 133 | 0,98 | 0,99 |
| gemma4:26b-a4b-it-qat | unter 0,50 | 7 | 0,10 | 0,14 |
| gemma4:26b-a4b-it-qat | 0,50 bis 0,70 | 15 | 0,60 | 0,60 |
| gemma4:26b-a4b-it-qat | 0,70 bis 0,90 | 21 | 0,81 | 0,81 |
| gemma4:26b-a4b-it-qat | ab 0,90 | 141 | 0,99 | 0,97 |
| gemma4:12b-it-qat | unter 0,50 | 3 | 0,33 | 0,33 |
| gemma4:12b-it-qat | 0,50 bis 0,70 | 16 | 0,60 | 0,56 |
| gemma4:12b-it-qat | 0,70 bis 0,90 | 25 | 0,81 | 0,76 |
| gemma4:12b-it-qat | ab 0,90 | 151 | 0,99 | 0,92 |

Die Trennschärfe ist der Anteil der Paare aus einem falschen und einem richtigen Vorschlag, bei denen der falsche die niedrigere Konfidenz hat.
1,00 ist perfekt, 0,50 ist Zufall.

| Extraktor | Trennschärfe |
|---|---|
| rules | 0,37 |
| qwen3.8:27b | 0,92 |
| gemma4:26b-a4b-it-qat | 0,89 |
| gemma4:12b-it-qat | 0,82 |

## Laufzeit und Fehler

Das erste Diktat eines Modells kann das Laden des Modells enthalten.

| Extraktor | Median (s) | Maximum (s) | Fehlgeschlagen |
|---|---|---|---|
| rules | 0,00 | 0,01 | 0 |
| qwen3.8:27b | 33,54 | 85,36 | 0 |
| gemma4:26b-a4b-it-qat | 3,44 | 19,19 | 0 |
| gemma4:12b-it-qat | 3,99 | 10,87 | 0 |
