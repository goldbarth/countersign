# Review of the gold standard

This is a translation of [goldstandard-pruefung.md](../goldstandard-pruefung.md).
If they differ, the German version applies.
Quotations from the dictations and names from the gold standard stay in German.

As of 29 November 2026

All dictations are fictional and were created by AI (`claude-opus-5-5`), as were the entries of the gold standard.
A second AI cross-checked them independently.
**They were not reviewed by medical experts.**
The results show how well a model follows the annotation rules. They do not show whether it is suitable for clinical use.

## Procedure

- The second AI was `gpt-6.2-sol` by OpenAI, used through the Codex CLI 0.172.0.
  No reasoning level was set. According to the model list, "low" is the default.
  The log of the run does not name a model.
  The model was identified immediately afterwards with a test request and the same model settings.
- Codex was only given the annotation rules and the 40 texts, in random order and with neutral numbers.
  Case names, tags and entries of the gold standard were not included.
- According to the log, Codex did not run any commands or open any files.
- A script compared the type, name and all values.
  Names from `aliases` counted as correct, and upper and lower case and punctuation were ignored.
  For the evidence, it only checked whether it is in the text word for word. It did not check whether both had chosen the same passage.
- Claude resolved the differences based on the text and the rules, without looking at the results of the tested models.
  Which Claude model this was is not recorded.

## Result before the corrections

| | Count |
|---|---|
| Entries in the gold standard | 184 |
| of these, type, name and all values are the same | 170 (92%) |
| only the name differs, the meaning is the same | 9 |
| type or value differs | 5 |
| only in the gold standard | 0 |
| only from Codex | 1 |
| Cases without a difference and without a comment by Codex | 23 of 40 |

## Agreed corrections

All corrections were made on 29 November 2026, before the evaluated run started.

### Error in the gold standard

- **32:** "nach INR" (according to INR) is not a frequency.
  For Marcumar, `frequency` becomes empty, and the evidence is now only "Marcumar".

### Changed texts

Five texts were ambiguous, and in case 20 a dosage was unusual.

- **03:** "Migräne seit der Jugend, aktuell zwei Attacken im Monat." becomes "Migräne seit der Jugend."
  The entries stay the same.
- **10:** "nimmt er regelmäßig morgens" becomes "nimmt er morgens".
  The evidence is "Candesartan 8 mg nimmt er morgens".
- **20:** "Bisoprolol 1,25 mg 1-0-1" becomes "Bisoprolol 1,25 mg 1-0-0" in the text and in the evidence, and `frequency` becomes "1-0-0".
- **25:** "Keine Hypoglykämien." becomes "Kein vermehrter Durst."
  The entry becomes the `Observation` "Vermehrter Durst" with `presence` `absent`, `aliases` "Durst" and "Polydipsie", and the evidence "Kein vermehrter Durst".
  The old `aliases` are removed.
- **31:** "Keine Angina pectoris." becomes "Keine Brustschmerzen."
  The diagnosis becomes the `Observation` "Brustschmerzen" with `presence` `absent`, `aliases` "Thoraxschmerzen", and the evidence "Keine Brustschmerzen".
- **36:** "Furosemid 40 mg, davon morgens eine halbe Tablette." becomes "Furosemid 40 mg nimmt er morgens."
  `dose` becomes "40", `dose_unit` becomes "mg", and `frequency` stays "morgens".
  The evidence is "Furosemid 40 mg nimmt er morgens".

### More correct names (`aliases`)

- **02 and 38 (both HbA1c entries):** "Hämoglobin A1c"
- **09, TSH:** "Thyreoidea-stimulierendes Hormon"
- **10, LDL:** "Low-Density-Lipoprotein-Cholesterin"
- **11, "Pneumonie":** "Rechtsbasale Pneumonie"
- **11, "Rasselgeräusche":** "Rechtsseitige Rasselgeräusche"
- **33, "Schub":** "Schub der Multiplen Sklerose"
- **37, "Ohrenschmerzen":** "Rechtsseitige Ohrenschmerzen"

### Clearer rules

- If `dose` is empty, `dose_unit` stays empty too.
  This makes the entry for Ramipril in case 34 correct.
- Common short forms of laboratory values, measurements and examinations may be kept as names, for example "CRP" or "EKG" (ECG).

### No change

In cases 14, 19 and 40, as well as for the "Hinterwandinfarkt" (posterior myocardial infarction) in case 31 and the "Schub" (relapse) in case 33, Codex was unsure but entered exactly the same type, status and values.
This information stays unchanged. In case 33, only the name mentioned above is added.
No case was excluded from the scoring.

## Limitations

- Two AIs can make the same mistake.
  Their agreement does not prove that an entry is medically correct.
- Claude created the gold standard and also resolved the differences.
  Only the second annotation was independent.
- The changed texts made some cases easier.
- The changed texts were not annotated independently again.
