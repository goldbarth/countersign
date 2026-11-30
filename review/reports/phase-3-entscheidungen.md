# Entscheidungen zum Review phase-3

Stand: 30.11.2026, Befunde aus [phase-3.md](phase-3.md).
Claude hat jeden Befund am Code geprüft.
B1 und B2 wurden mit Tests bestätigt, die vor der Korrektur rot waren.

| Befund | Entscheidung | Umsetzung |
|---|---|---|
| B1 | behoben | Im Formular lässt sich jetzt auch die Art ändern: Diagnose, Medikation oder Befund. Nach einem Wechsel ist der Status nicht vorausgewählt und muss gewählt werden. Gespeichert werden nur die Felder der neuen Art. Wechselt man zurück, sind die eingegebenen Werte noch da. |
| B2 | behoben | Das Formular vergleicht die Korrektur mit dem unveränderten Vorschlag. Dadurch zählt es als Änderung, wenn aus einem leeren Text `null` wird. |
| B3 | für Phase 3 abgelehnt | Der Befund stimmt: Bis 960 CSS-Pixel Fensterbreite (bei Standard-Schriftgröße) steht das Diktat über den Vorschlägen und bleibt beim Scrollen oben sichtbar. In breiteren Fenstern steht es links und die Vorschläge rechts, wie im Auftrag. Felix hat Navigation, Design und Farben auf später verschoben. Claude zählt das Layout schmaler Fenster dazu und hat es deshalb nicht geändert. |

## Was bei B3 bleibt

In schmalen Fenstern, zum Beispiel auf einem halben Bildschirm, ist die Vorgabe "links und rechts" noch nicht erfüllt.
Das gehört zur späteren Überarbeitung des Designs.
