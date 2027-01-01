# Farbwerte der Weboberfläche

Countersign startet im hellen Farbschema.
[Nuxt](../web/nuxt.config.ts) setzt `data-theme="light"` auf `<html>` und lädt das generierte [Goldbarth-Stylesheet](../web/app/assets/css/token.css) sowie die [Countersign-Farben für den Review](../web/app/assets/css/app.css).
Im generierten Stylesheet liefert `:root` die dunklen Grundwerte, während `[data-theme="light"]` sie für die Anwendung überschreibt.

## Farben der Oberfläche

Die Spalte **Dunkel** dokumentiert die Werte im importierten Stylesheet.
Die Verwendungen beziehen sich auf die aktuelle Countersign-Oberfläche.

| Token | Hell (Standard) | Dunkel | Verwendung in Countersign |
| --- | --- | --- | --- |
| `--surface` | `#eaeeed` | `#1a1e1f` | Grundfläche der App und deaktivierte Schaltflächen |
| `--bg` | `#f4f6f5` | `#141718` | Review-Flächen, Vorschlagskarten, Eingabefelder sowie Beispiel- und Bestätigungsbox |
| `--text` | `#141718` | `#f5f5f5` | Standardtext und Fehlermeldungen |
| `--text-secondary` | `#3e4546` | `#cecece` | Zusatztext in der Diktatliste |
| `--text-tertiary` | `#5f6767` | `#a3a3a3` | Metadaten, deaktivierte Beschriftungen und Feldbeschriftungen im Änderungsformular |
| `--line` | `#a9b3b0` | `#46514e` | Rahmen und Trennlinien |
| `--accent` | `#0d6457` | `#71e2ca` | Auswahl in der Diktatliste, aktive Karte und aktive Textstelle, Hover-Rahmen bei Schaltflächen und Bestätigungs-Checkbox |
| `--focus` | `var(--accent)` | `var(--accent)` | Sichtbarer Fokusrahmen bei Tastaturbedienung |
| `--project-surface` | `#0e3c36` | `#0e3c36` | Fläche und Rand primärer Schaltflächen |
| `--project-text` | `#f5f5f5` | `#f5f5f5` | Beschriftung primärer Schaltflächen |

Die beiden neutralen Flächen gliedern die App und die Inhalte.
Der Türkiston für Auswahl und Fokus verbindet eine aktive Karte mit der zugehörigen Textstelle.
Primäre Schaltflächen verwenden einen dunkleren Türkiston mit heller Schrift.

## Farben im Review

Diese Farben stehen in `app.css` unter `:root` und haben daher dieselben Werte für beide Farbpaletten.
Die Markierungen behalten die geerbte Textfarbe.

| Token | Wert | Bedeutung und Einsatz |
| --- | --- | --- |
| `--marker` | `#fbe3a0` | Gelbe Fläche hinter Textstellen unter „Genau prüfen“, außerdem Seitenrand der ausführlichen Vorschlagskarte |
| `--marker-edge` | `#8a6400` | Durchgezogene Linie am Text und unter den Überschriften „Genau prüfen“ und „Zu prüfen“ |
| `--sure` | `#d6ebe6` | Türkisfarbene Fläche hinter Textstellen unter „Belegt mit hoher Konfidenz“ |
| `--sure-edge` | `#2c6f66` | Gepunktete Linie am Text und unter „Belegt mit hoher Konfidenz“, außerdem Seitenrand der kompakten Vorschlagskarte |

Linienmuster und Gruppenüberschriften machen den Unterschied auch ohne die Farbflächen sichtbar.
Die Farbstufen beschreiben, wie die Oberfläche die Vorschläge zur Prüfung anzeigt.
Die Entscheidung fällt im Review.
Siehe [Textmarkierungen](../web/app/components/DictationText.vue), [Gruppenüberschriften](../web/app/components/DictationReview.vue) und [Vorschlagskarten](../web/app/components/SuggestionCard.vue).

### Kontrastbeispiele im Light-Theme

Aus den sRGB-Werten berechnete Verhältnisse, jeweils für Text auf seiner Fläche.

| Text auf Fläche | Kontrast |
| --- | --- |
| `--text` auf `--marker` | 14,24:1 |
| `--text` auf `--sure` | 14,49:1 |
| `--project-text` auf `--project-surface` | 11,21:1 |

## Weitere Farbwerte im Import

Diese Variablen sind im gemeinsamen Stylesheet vorhanden und werden in den Vue-Komponenten aktuell nicht direkt verwendet.

| Token | Hell | Dunkel |
| --- | --- | --- |
| `--line-soft` | `#dde3e1` | `#282e2e` |
| `--mark-dim` | `#8c9794` | `#63706d` |
| `--accent-hover` | `#083f37` | `#a6f0e0` |
| `--amber` | `#8f5c0e` | `#efb86b` |
| `--project-inset` | `#092c28` | `#092c28` |
| `--project-text-secondary` | `#d4d4d4` | `#d4d4d4` |
| `--project-line` | `#397d6e` | `#397d6e` |
| `--project-accent` | `#71e2ca` | `#71e2ca` |
| `--status-live` | `#0b5247` | `#71e2ca` |
| `--status-rest` | `var(--text-tertiary)` | `var(--text-tertiary)` |
| `--selection-bg` | `var(--project-surface)` | `var(--project-surface)` |
| `--selection-text` | `var(--project-text)` | `var(--project-text)` |
| `--tag-text` | `#0d6457` | `#71e2ca` |
| `--tag-fill` | `#e2efec` | `#0e3c36` |
| `--tag-border` | `#b3d4cc` | `#0e3c36` |
| `--dot-live` | `0 0 0 2px #f4f6f5, 0 0 0 3px #397d6e` | `0 0 6px 1px rgba(113, 226, 202, 0.5)` |
