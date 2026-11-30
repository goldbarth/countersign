# Messbericht

Messdaten gespeichert: 2026-11-30T20:22:56+01:00

Synthetische Daten, von KI erstellt und von einer zweiten KI gegengeprüft. Keine medizinische Fachprüfung.
Details: [Prüfung des Goldstandards](../../../docs/goldstandard-pruefung.md)

Die einzige Testperson ist Felix.
Felix hat keine medizinische Ausbildung und kennt das Projekt.
Die Zahlen weisen deshalb weder die Sicherheit im Klinikalltag nach, noch gelten sie für andere Nutzer.

## Eval der Extraktion

40 Diktate. Gezählt werden nur Vorschläge, bei denen alle Felder stimmen.
Mehr dazu im [Eval-Bericht](../results/report.md).

| Extraktor | Vorschläge | Precision | Recall | F1 | Nicht belegt |
|---|---|---|---|---|---|
| rules | 145 | 0,83 | 0,66 | 0,74 | 0 von 145 (0 %) |
| qwen3.8:27b | 181 | 0,95 | 0,93 | 0,94 | 5 von 181 (3 %) |
| gemma4:26b-a4b-it-qat | 184 | 0,89 | 0,89 | 0,89 | 4 von 184 (2 %) |
| gemma4:12b-it-qat | 195 | 0,86 | 0,91 | 0,89 | 15 von 195 (8 %) |

## Normale Diktate

Nur geprüfte Diktate. Ältere haben noch keine Zeiten.

- Warteschlange: Median 77,6 s (3 Diktate)
- Extraktion: Median 39,7 s (3 Diktate)
- Prüfzeit: Median 33,0 s pro Diktat (3 Diktate)
- Mögliche Unterbrechung, nicht in der Prüfzeit: 0 von 3 (0 %)
- Entscheidungen: 24 angenommen, 1 geändert, 0 verworfen (5 Diktate)

## Test mit eingestreuten Fehlern

### Testsatz 1

Geladen am 30.11.2026, 10 Diktate. Stand der Oberfläche: `509ea67361fa`

- Gefundene Fehler: 10 von 10 (100 %)
- Falsche Alarme: 1 von 38 (3 %)
- Fehler von Qwen geändert oder verworfen: 0 von 2 (0 %)
- Entscheidungen: 39 angenommen, 8 geändert, 3 verworfen
- Prüfzeit: Median 65,0 s pro Diktat (10 Diktate)
- Mögliche Unterbrechung, nicht in der Prüfzeit: 0 von 10 (0 %)

| Fehlerart | Gefunden |
|---|---|
| Verneinung | 2 von 2 (100 %) |
| Sicherheit | 2 von 2 (100 %) |
| Dosis | 2 von 2 (100 %) |
| Einnahme | 2 von 2 (100 %) |
| Erfunden | 2 von 2 (100 %) |

| Bereich | Gefunden |
|---|---|
| Oben | 5 von 5 (100 %) |
| Kompakt | 5 von 5 (100 %) |

Diese vorher festgelegten Ergebnisse treffen zu. Die Folgen stehen in den [Messregeln](../../../docs/messung.md):

- Kein Fehler wurde übersehen
