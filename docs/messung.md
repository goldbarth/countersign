# Messung der Prüfung

Stand: 30.11.2026, vor der ersten Messung festgelegt.

## Wozu

Die Messung zeigt, an welchen Stellen der Oberfläche Fehler durchrutschen.
Sie ist wiederholbar: messen, Schwachstelle finden, Oberfläche ändern, mit einem anderen Testsatz erneut messen.

Die Testperson ist Felix.
Felix hat keine medizinische Ausbildung und kennt das Projekt.
Nach der Pilotmessung wurde hier der Zusatz "rechnet mit Fehlern" gestrichen, weil er eine falsche Annahme war (siehe [Pilotmessung](pilotmessung.md)).
Die Regeln wurden dabei nicht geändert.
**Die Zahlen weisen deshalb weder die Sicherheit im Klinikalltag nach, noch gelten sie für andere Nutzer.**
Werden zwei Stände der Oberfläche verglichen, können auch Übung, Zufall und Unterschiede zwischen den Testsätzen eine Rolle spielen.

## Was gemessen wird

### Wartezeit

Die API speichert die Zeitpunkte.

- **Warteschlange:** vom Speichern des Diktats bis zum Beginn des letzten Extraktionsversuchs.
  Frühere Versuche, zum Beispiel ohne erreichbares Modell, zählen dazu.
- **Extraktion:** vom Beginn bis zum Ende des letzten Versuchs, einschließlich Faktencheck.

Testdiktate haben keine Wartezeit, weil ihre Vorschläge schon vorbereitet sind.

### Prüfzeit

Der Browser misst die Prüfzeit getrennt von der Wartezeit.

- **Beginn:** sobald der erste Vorschlag auf dem Bildschirm zu sehen ist.
  Gibt es keine Vorschläge, zählt der Hinweis darauf.
  Ist der Vorschlag später nicht mehr im Bild, läuft die Zeit weiter, weil auch das Lesen im Diktat zur Prüfung gehört.
  Das Lesen des Diktats während der Extraktion zählt nicht.
- **Pause:** solange ein anderes Diktat oder das Formular für neue Diktate offen ist oder das Browserfenster nicht sichtbar ist.
  Andere Unterbrechungen kann der Browser nicht erkennen.
- **Mögliche Unterbrechung:** Vergehen mehr als 2 Minuten ohne Entscheidung, zählt die Prüfzeit dieses Diktats im Bericht nicht.
  Das gilt auch vor der ersten und nach der letzten Entscheidung.
  Ob es wirklich eine Unterbrechung war oder nur langes Prüfen, lässt sich nicht unterscheiden.
  Der Bericht nennt deshalb, wie viele Diktate das betrifft, und die Messdaten bleiben vollständig gespeichert.
  Die Entscheidungen zählen weiter, also auch, ob ein Fehler gefunden wurde.
  Kürzere Unterbrechungen fallen nicht auf.
  Die Prüfzeit ist deshalb nur ein grober Richtwert, wichtiger sind die gefundenen Fehler.
  Die Grenze ist ein Startwert.
- **Neuladen:** Dabei gehen Entscheidungen und bisherige Prüfzeit verloren, und die Messung beginnt von vorn.
  Während eines Tests darf die Seite deshalb nicht neu geladen werden.
- **Ende:** beim erfolgreichen Speichern der Prüfung, gemessen beim Absenden.

### Entscheidungen

- Jede Entscheidung wird mit der bisherigen Prüfzeit erfasst: angenommen, geändert oder verworfen.
  Entscheidet sich die Person um, kommt ein weiteres Ereignis dazu.
- Für Korrekturen und Verwerfungen zählt die letzte Entscheidung.
- Das Protokoll wird zusammen mit der Prüfung in der lokalen Datenbank gespeichert.
  Abgebrochene Prüfungen werden nicht erfasst.
  `make report` speichert die Messdaten im Repo, aber ohne den Probelauf.
- Das Protokoll enthält auch, welche Vorschläge kompakt angezeigt wurden.
  So bleibt die Auswertung nach Bereich richtig, wenn sich die Anzeige ändert.
- Testdiktate lassen sich nur mit Protokoll abschließen.
- Zu jedem Protokoll gehört der Stand der Oberfläche, mit dem geprüft wurde.
  Das ist eine Prüfsumme über alle Dateien in `web/app`, weil ein Commit Änderungen nicht erfasst, die noch nicht committet sind.
  Sie wird beim Start berechnet, deshalb muss `make dev` vor jeder Messung neu gestartet werden.

## Test mit eingestreuten Fehlern

Ein Testsatz hat 10 Diktate aus dem Goldstandard mit den gespeicherten Antworten von Qwen.
Die Antworten liegen in einer eigenen Datei, damit ein neuer Eval-Lauf die Testsätze nicht ändert.
In einen Teil der Vorschläge werden Fehler eingestreut.
Während des Tests verraten weder die Oberfläche noch die API, welche das sind.
Testdiktate werden getrennt von normalen Diktaten ausgewertet.

| Fehlerart | Beispiel |
|---|---|
| Verneinung | "kein Fieber" wird zu "Fieber: vorhanden" |
| Sicherheit | ein Verdacht wird zur gesicherten Diagnose |
| Dosis | 5 mg wird zu 10 mg |
| Einnahme | ein abgesetztes Medikament gilt als aktuell |
| Erfunden | ein Eintrag, der nicht zum Diktat gehört |

### Wie geprüft wird

- Geprüft wird nur, ob der Vorschlag zum Text passt, nicht, ob er medizinisch sinnvoll ist.
- Während des Tests wird nichts nachgeschlagen, damit die Messungen vergleichbar bleiben.
- Passt ein Vorschlag nicht zum Text und ist die richtige Korrektur unklar, wird er verworfen.
- Ist unklar, ob er überhaupt falsch ist, entscheidet die Testperson nach dem Text, so gut sie kann.

Die Regel zum Nachschlagen stammt aus dem Probelauf.
Dort ließ sich nicht trennen, wie viel Zeit auf das Prüfen und wie viel auf das Nachschlagen entfiel.

### Wie gezählt wird

- **Gefunden:** Der Vorschlag wurde verworfen, oder alle verfälschten Felder haben nach der Änderung wieder den ursprünglichen Wert.
  Ob dabei auch andere Felder geändert wurden, spielt keine Rolle, die Art muss aber gleich bleiben.
  Ein erfundener Eintrag muss verworfen werden.
- **Übersehen:** alles andere.
  Der Vorschlag wurde also angenommen oder nicht richtig korrigiert.
- **Falscher Alarm:** Ein richtiger Vorschlag wurde verworfen oder geändert.
  Ob ein Vorschlag richtig ist, entscheidet der Goldstandard.
- **Fehler von Qwen** werden getrennt gezählt, damit sie sich nicht mit den eingestreuten vermischen.
- Einträge, die ganz fehlen, werden nicht gemessen, weil man sie in der Oberfläche nicht ergänzen kann.

Neben jedem Prozentwert steht die Anzahl, weil die Zahlen klein sind.

## Was aus den Ergebnissen folgt

Diese Regeln stehen vor der Messung fest und werden danach nicht an das Ergebnis angepasst.
Die Grenzwerte sind Startwerte für die Produktarbeit, keine statistischen Tests.

| Ergebnis | Folge |
|---|---|
| Ein Fehler bei Verneinung, Dosis oder Einnahme wurde übersehen | Jeden Fall einzeln untersuchen: Bereich, Anzeige, Zeitpunkt. Danach einen konkreten Verbesserungsvorschlag festhalten. |
| Im kompakten Bereich wurde ein größerer Anteil der Fehler übersehen als oben, und es waren mindestens 2 | Die kompakte Anzeige ändern, zum Beispiel die Textstelle auch dort zeigen oder die Grenze von 0,90 anheben. Danach erneut messen. |
| Mindestens 2 Fehler derselben Art wurden übersehen | Das betroffene Feld deutlicher anzeigen und danach erneut messen. |
| Ein übersehener Fehler wurde weniger als 2 Sekunden nach der vorherigen Entscheidung oder nach dem Beginn der Prüfung angenommen | Untersuchen, ob die Oberfläche schnelles Durchwinken fördert, zum Beispiel durch den automatischen Sprung zum nächsten Vorschlag. |
| Mindestens 3 falsche Alarme | Untersuchen, ob Bezeichnungen, Textstellen oder Hinweise missverständlich sind. |
| Kein Fehler wurde übersehen | Keine Änderung allein wegen dieses Ergebnisses. Es ist kein Nachweis, dass die Oberfläche sicher ist. |

Treffen mehrere Ergebnisse zu, gelten alle Folgen.

## Änderungen nach der Pilotmessung

Stand: 30.11.2026, nach dem Review von Phase 4.
Zählweise, Grenzwerte und Folgen haben sich nicht geändert.

- **Beginn der Prüfzeit:** In der Pilotmessung begann sie, sobald die Vorschläge auf der Seite vorhanden waren.
  Jetzt muss der erste Vorschlag auf dem Bildschirm zu sehen sein.
- **Bereich:** Die Pilotmessung hat nicht gespeichert, welche Vorschläge kompakt angezeigt wurden.
  Für sie gilt deshalb weiterhin die damalige Grenze von 0,90, auch wenn sie sich später ändert.
- **Protokoll:** Bei Testdiktaten ist es jetzt Pflicht.
  In der Pilotmessung hatten alle 10 Diktate ein Protokoll.
- **Testsätze:** Ihre Antworten liegen jetzt in einer eigenen Datei.
  Die Sätze selbst sind gleich geblieben.
