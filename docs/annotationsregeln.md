# Annotationsregeln

Diese Regeln legen fest, welche Einträge aus einem Diktat entstehen sollen.
Sie gelten für den Goldstandard, den Prompt und die regelbasierte Baseline.
Wie der Goldstandard geprüft wurde, steht in [goldstandard-pruefung.md](goldstandard-pruefung.md).

## Allgemein

- Jeder Eintrag braucht einen Beleg: eine zusammenhängende Textstelle, Zeichen für Zeichen aus dem Diktat kopiert, auch mit Tippfehlern.
- Der Beleg ist so kurz wie möglich, enthält aber den Namen, alle Werte und die Wörter, die den Status bestimmen, zum Beispiel "kein" oder "V. a.".
- Namen stehen ausgeschrieben und in korrigierter Schreibweise.
  Im Goldstandard gibt es dazu weitere Namen, die auch als richtig gelten (`aliases`).
- Übliche Kurzformen von Laborwerten, Messwerten und Untersuchungen, zum Beispiel "CRP" oder "EKG", dürfen als Name stehen bleiben.
- Werte, Einheiten, Häufigkeit und Dauer stehen genau so da wie im Diktat.
  Sie werden nicht umgerechnet, ergänzt oder korrigiert.
- Fehlt eine Angabe im Diktat oder ist sie unklar oder widersprüchlich, bleibt das Feld leer (`null`).
- Wird dieselbe Angabe wiederholt, entsteht nur ein Eintrag.

Nicht erfasst werden:

- Eingriffe und Operationen, weil das Datenformat dafür keinen Typ hat
- Allergien und Unverträglichkeiten
- Erkrankungen von Angehörigen
- geplante Untersuchungen und Kontrollen ohne Ergebnis

## Diagnosen (`Condition`)

Krankheiten und Verletzungen.
Symptome wie Fieber, Husten oder Schmerzen sind Befunde, keine Diagnosen.

| Im Diktat | `verification_status` | `clinical_status` |
|---|---|---|
| gesichert, bekannt oder ohne Einschränkung genannt | `confirmed` | `active` |
| Verdacht, "V. a.", "DD", "möglicherweise", "am ehesten" | `provisional` | `active` |
| "Z. n.", "Zustand nach", ausgeheilt | `confirmed` | `resolved` |
| ausgeschlossen, "kein Anhalt für", "kein Hinweis auf" | `refuted` | `null` |

Merkmale wie Seite, Stadium oder Lokalisation dürfen im Namen stehen, müssen es aber nicht.
Der Diabetestyp gehört zum Namen, wenn er genannt ist.

## Medikation (`MedicationStatement`)

| Im Diktat | `status` |
|---|---|
| wird eingenommen, auch nach einer Dosisänderung | `active` |
| wird neu verordnet, begonnen oder empfohlen | `intended` |
| abgesetzt oder pausiert | `stopped` |
| wird nicht eingenommen, obwohl verordnet, oder ausdrücklich verneint | `not-taken` |

- `name` ist das genannte Präparat oder der genannte Wirkstoff.
- `dose` und `dose_unit` sind die Dosis einer Einnahme.
  Bei einer Änderung zählt die neue Dosis.
  Ist keine Einheit genannt, bleibt `dose_unit` leer, auch wenn sie üblich wäre.
  Ist `dose` leer, bleibt auch `dose_unit` leer.
- `frequency` ist die Häufigkeit, zum Beispiel "1-0-1", "zweimal täglich" oder "bei Bedarf".
- `duration` ist nur die Zeitangabe ohne "für", zum Beispiel "7 Tage".

## Befunde (`Observation`)

- **Symptome und Zeichen:** `presence` ist `present` oder bei Verneinung `absent`.
  `value` und `unit` bleiben leer.
- **Messwerte und Laborwerte:** `presence` ist `present`, dazu kommen `value` und `unit`.
  Ein Blutdruck ist ein einziger Befund, zum Beispiel mit dem Wert "130/80".
- **Untersuchungen mit Ergebnis in Worten:** `name` ist das untersuchte Organ oder die Untersuchung, `value` das Ergebnis.
  Beispiel: "Lunge frei" wird zu `name` "Lunge" und `value` "frei".
- Wird in einer Untersuchung eine Krankheit gefunden oder ausgeschlossen, entsteht nur die Diagnose.
