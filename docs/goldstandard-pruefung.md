# Prüfung des Goldstandards

Stand: 29.11.2026

Alle Diktate sind erfunden und von KI (`claude-opus-5-5`) erstellt, die Einträge des Goldstandards ebenfalls.
Eine zweite KI hat sie unabhängig gegengeprüft.
**Es gab keine medizinische Fachprüfung.**
Die Ergebnisse zeigen, wie gut ein Modell die Annotationsregeln umsetzt, nicht, ob es klinisch einsetzbar ist.

## Vorgehen

- Als zweite KI diente `gpt-6.2-sol` von OpenAI über die Codex CLI 0.172.0.
  Eine Denkstufe war nicht eingestellt, laut Modellliste ist "low" der Standard.
  Das Protokoll des Laufs nennt kein Modell.
  Es wurde direkt danach mit einer Testanfrage und denselben Modelleinstellungen ermittelt.
- Codex bekam nur die Annotationsregeln und die 40 Texte in zufälliger Reihenfolge mit neutralen Nummern.
  Fallnamen, Tags und Einträge des Goldstandards waren nicht dabei.
- Laut Protokoll hat Codex keine Befehle ausgeführt und keine Dateien geöffnet.
- Ein Skript hat Typ, Name und alle Werte verglichen.
  Namen aus `aliases` galten als richtig, Groß- und Kleinschreibung und Satzzeichen wurden ignoriert.
  Bei den Belegen hat es nur geprüft, ob sie wörtlich im Text stehen, nicht, ob beide dieselbe Textstelle gewählt haben.
- Claude hat die Unterschiede anhand von Text und Regeln geklärt, ohne die Ergebnisse der getesteten Modelle anzusehen.
  Welches Claude-Modell das war, ist nicht festgehalten.

## Ergebnis vor den Korrekturen

| | Anzahl |
|---|---|
| Einträge im Goldstandard | 184 |
| davon bei Typ, Name und allen Werten gleich | 170 (92 %) |
| nur der Name weicht ab, gemeint ist dasselbe | 9 |
| Typ oder Wert weicht ab | 5 |
| nur im Goldstandard | 0 |
| nur bei Codex | 1 |
| Fälle ohne Unterschied und ohne Hinweis von Codex | 23 von 40 |

## Beschlossene Korrekturen

Alle Korrekturen wurden am 29.11.2026 umgesetzt, bevor der ausgewertete Eval-Lauf begann.

### Fehler im Goldstandard

- **32:** "nach INR" ist keine Häufigkeit.
  Bei Marcumar wird `frequency` leer, der Beleg ist nur noch "Marcumar".

### Geänderte Texte

Fünf Texte waren mehrdeutig, in Fall 20 war eine Dosierung ungewöhnlich.

- **03:** "Migräne seit der Jugend, aktuell zwei Attacken im Monat." wird zu "Migräne seit der Jugend."
  Die Einträge bleiben gleich.
- **10:** "nimmt er regelmäßig morgens" wird zu "nimmt er morgens".
  Der Beleg ist "Candesartan 8 mg nimmt er morgens".
- **20:** "Bisoprolol 1,25 mg 1-0-1" wird im Text und im Beleg zu "Bisoprolol 1,25 mg 1-0-0", `frequency` wird "1-0-0".
- **25:** "Keine Hypoglykämien." wird zu "Kein vermehrter Durst."
  Der Eintrag wird zur `Observation` "Vermehrter Durst" mit `presence` `absent`, `aliases` "Durst" und "Polydipsie" und dem Beleg "Kein vermehrter Durst".
  Die alten `aliases` entfallen.
- **31:** "Keine Angina pectoris." wird zu "Keine Brustschmerzen."
  Aus der Diagnose wird die `Observation` "Brustschmerzen" mit `presence` `absent`, `aliases` "Thoraxschmerzen" und dem Beleg "Keine Brustschmerzen".
- **36:** "Furosemid 40 mg, davon morgens eine halbe Tablette." wird zu "Furosemid 40 mg nimmt er morgens."
  `dose` wird "40", `dose_unit` "mg", `frequency` bleibt "morgens".
  Der Beleg ist "Furosemid 40 mg nimmt er morgens".

### Weitere richtige Namen (`aliases`)

- **02 und 38 (beide HbA1c-Einträge):** "Hämoglobin A1c"
- **09, TSH:** "Thyreoidea-stimulierendes Hormon"
- **10, LDL:** "Low-Density-Lipoprotein-Cholesterin"
- **11, Pneumonie:** "Rechtsbasale Pneumonie"
- **11, Rasselgeräusche:** "Rechtsseitige Rasselgeräusche"
- **33, Schub:** "Schub der Multiplen Sklerose"
- **37, Ohrenschmerzen:** "Rechtsseitige Ohrenschmerzen"

### Klarere Regeln

- Ist `dose` leer, bleibt auch `dose_unit` leer.
  Der Eintrag zu Ramipril in Fall 34 stimmt damit.
- Übliche Kurzformen von Laborwerten, Messwerten und Untersuchungen, zum Beispiel "CRP" oder "EKG", dürfen als Name stehen bleiben.

### Keine Änderung

In den Fällen 14, 19 und 40 sowie beim Hinterwandinfarkt in Fall 31 und beim Schub in Fall 33 war Codex unsicher, hat Typ, Status und Werte aber genauso eingetragen.
Diese Angaben bleiben unverändert, in Fall 33 kommt nur der oben genannte Name dazu.
Kein Fall wurde aus der Wertung genommen.

## Grenzen

- Zwei KIs können denselben Fehler machen.
  Ihre Übereinstimmung beweist nicht, dass ein Eintrag medizinisch richtig ist.
- Claude hat den Goldstandard erstellt und auch die Unterschiede geklärt.
  Unabhängig war nur die zweite Annotation.
- Durch die geänderten Texte sind einzelne Fälle leichter geworden.
- Die geänderten Texte wurden nicht noch einmal unabhängig annotiert.
