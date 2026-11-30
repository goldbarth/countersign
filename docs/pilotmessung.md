# Pilotmessung

Stand: 30.11.2026, Testsatz 1 mit 10 Diktaten, Stand der Oberfläche `509ea67361fa`.
Die Regeln standen vorher in [messung.md](messung.md), alle Zahlen stehen im [Messbericht](../extraction/evals/measurements/report.md).

Synthetische Daten, von KI erstellt und von einer zweiten KI gegengeprüft. Keine medizinische Fachprüfung.

## Ergebnis

| | Ergebnis |
|---|---|
| Gefundene eingestreute Fehler | 10 von 10 |
| davon im ausführlichen Bereich oben | 5 von 5 |
| davon im kompakten Bereich | 5 von 5 |
| Falsche Alarme | 1 von 38 |
| Angenommene Fehler von Qwen laut Goldstandard | 2 von 2 |
| Prüfzeit, Median pro Diktat | 65 Sekunden |
| Diktate mit möglicher Unterbrechung | 0 von 10 |

Die 8 veränderten Vorschläge wurden richtig korrigiert, die 2 erfundenen verworfen.
Keine Entscheidung wurde später geändert.

## Was das bedeutet

- Nach den Messregeln trifft nur "Kein Fehler wurde übersehen" zu.
  Allein deshalb wird die Oberfläche nicht geändert.
- **Das ist kein Nachweis, dass die Oberfläche sicher ist oder Fehler verringert.**
  Es gab keinen Vergleich mit einer anderen Oberfläche.
- Dass Fehler eingebaut waren, war Felix nach eigener Aussage vorher nicht bekannt.
  Felix hat die Diktate wie einen normalen Test geprüft.
  Projektauftrag, Messregeln und Anleitung nannten eingestreute Fehler, aber nicht, welche Vorschläge betroffen waren.
  Wie sich das auf das Ergebnis ausgewirkt hat, lässt sich nicht prüfen.
  Bei weiteren Messungen weiß Felix, dass es eingestreute Fehler gibt.
  Das kann den Vergleich beeinflussen.
- Die Prüfzeit begann, sobald die Vorschläge auf der Seite vorhanden waren, auch wenn sie noch nicht zu sehen waren.
  In einem schmalen Fenster kann sie deshalb zu lang sein.
  Die Fensterbreite wurde nicht gespeichert.
  Auf die gefundenen Fehler hat das keinen Einfluss.
- Bei 10 von 10 kann der Test keine Schwachstelle zeigen.
  Ob es keine gibt oder der Test zu leicht war, lässt sich daraus nicht ablesen.
- Eine bessere Oberfläche könnte in diesem Test nicht mehr Fehler finden.
  Vergleichen ließen sich dann nur noch falsche Alarme und, als grober Richtwert, die Prüfzeit.

## Einzelfälle

Laut Messregeln müssen diese Fälle nicht untersucht werden.
Sie wurden nach der Messung trotzdem angesehen, an der Zählung ändert sich nichts.

### Falscher Alarm: alter HbA1c-Wert

Im Text steht: "HbA1c 6,9 %, vor drei Monaten lag er noch bei 7,8 %."
Qwen schlug auch die 7,8 % als Befund vor, und der Goldstandard erwartet diesen Eintrag.
Felix hat ihn verworfen.

Das Datenformat hat kein Feld für den Zeitpunkt.
Ohne die Textstelle sieht der alte Wert deshalb wie ein aktueller aus.
Der Vorschlag stand im kompakten Bereich, der die Textstelle nicht direkt am Vorschlag zeigt.
Sie ist nur im Diktat markiert.
Felix hat den Grund nach der Messung erklärt:
Der aktuelle Wert war schon bestätigt, und für den früheren gab es keine passende Kategorie.
Deshalb schien der frühere Wert nicht dazuzugehören.

**Möglicher nächster Schritt:** einen Zeitpunkt im Datenformat ergänzen und anzeigen.
Das betrifft auch die Annotationsregeln, den Goldstandard, die Extraktion und die API und gehört nicht zu Phase 4.

### Zwei angenommene Fehler von Qwen

| Im Text | Vorschlag | Goldstandard |
|---|---|---|
| "Wasser in den Beinen hat er nicht" | Ödeme an den Beinen: nicht vorhanden | Beinödeme, Ödeme oder Wasser in den Beinen: nicht vorhanden |
| "Beinödeme rückläufig" | Beinödeme: vorhanden, Wert "rückläufig" | Beinödeme: vorhanden, ohne Wert |

Beide Vorschläge lassen sich mit dem Text vereinbaren.
Im ersten Fall fehlt nur der Name in der Liste erlaubter Namen, im zweiten ist nur das Feld "Wert" anders gefüllt.
Die Abweichung vom Goldstandard zeigt hier also nicht, dass bei der Prüfung ein inhaltlicher Fehler übersehen wurde.

Der Goldstandard wird wegen dieser Einzelfälle nicht geändert.
