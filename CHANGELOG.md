# Changelog

## Unreleased

### Added

#### Web

- Add a shared page layout with the Countersign wordmark, a new-dictation button, and a notice bar that identifies the data as synthetic and names the local Ollama model.
- Add Countersign icons for browser tabs and home-screen shortcuts.

#### API

- Return a text preview of up to 160 characters for each dictation in the list.
  For ready dictations, include the total number of suggestions and the number requiring closer review.
- Return `queue_position` in dictation list and detail responses.
  Position `1` means the dictation is next for extraction, and the field is `null` for dictations in any status other than waiting.

### Changed

#### Web

- Use the shared color tokens and locally hosted IBM Plex fonts, with the light theme as the default.
- Use yellow for evidence that needs closer review and teal for evidence shown with high confidence, with solid and dotted underlines to distinguish them.
- [Document the web palette and review colors](docs/farbwerte.md).
- Give the dictation list, the new-dictation form and each review their own URLs.
  The browser Back button returns to the list after opening a dictation from it.
- Share dictation loading and polling between pages, and stop polling when a page is no longer active.
- Group dictations by review state on the start page, show counts and mark test dictations.
- Complete the dictation list with a page title, a text preview and a status dot for each dictation.
  Sort each group newest first and hide empty groups.
  Show the queue position for waiting dictations and the suggestion counts for ready ones.
  Make each row a single link, show dictations to review as cards and stack the rows below 620 px.
- Show a sample dictation and require non-empty text and confirmation that the dictation is synthetic before sending.
  The form explains which conditions are missing and supports Ctrl+Enter under the same conditions as the send button.
  After a successful submission, return to the dictation list.
- Use shared typography and spacing tokens in the new-dictation form and align the sample and confirmation boxes with the text area.
- Style the review change form with shared field and button styles and keep it within the active suggestion card on narrow screens.
- Use shared theme colors for the example and synthetic-data confirmation boxes on the new-dictation page.

## 1.0.0 - 2026-11-30

### Added

#### Web

- Add a review screen with the dictation on the left and its suggestions on the right, stacked in windows up to 960 px wide.
- List dictations with their status, enter new ones, and poll the status every 2 seconds while ignoring outdated answers.
- Stop API requests after 10 seconds, except for loading the model.
- Order suggestions with unsupported ones first, then by rising confidence, and keep the order during the review.
- Show supported suggestions with a confidence of 0.90 or more compactly, all others with their evidence; round the confidence down.
- Convert evidence positions from Unicode code points to UTF-16, and mark identical and overlapping evidence without changing the text.
- Accept, change or reject suggestions by mouse or keyboard, with no preselection, no "accept all" and held keys ignored.
- Save a review only when every suggestion has a decision, save all decisions together and prevent double submission.
- Keep decisions and open changes after a failed save and while another dictation is open, but not after a reload.
- Show reviewed dictations read-only with the original suggestions.

#### API

- Store dictations in PostgreSQL, answer at once, and list them with text and status.
- Extract in the background, one dictation at a time, oldest first, and restart interrupted extractions after a restart.
- Keep dictations waiting while the model is unavailable, record the reason for a failed extraction and continue with the next one.
- Store suggestions with evidence, confidence, fact check and model, and expose them only when all are ready.
- Store the review of all suggestions at once and only once, reject incomplete reviews and keep the original suggestions.
- Load the model when the app opens and keep it in memory for 5 minutes.
- Use one snake_case JSON format across all services and the database.

#### Extraction

- Add a gold standard of 40 synthetic dictations, cross-checked by a second AI, without medical review.
- Add a rule-based baseline and an Ollama extractor with evidence, confidence and a deterministic fact check.
- Add `make eval` and `make eval-rescore`, and choose `qwen3.8:27b` for phase 1.

#### Review measurement

- Store when the last extraction attempt started and finished, so queue and extraction time are separate from review time.
- Start the review time when the first suggestion is visible, and pause it while another dictation or the new-dictation form is open or the window is hidden.
- Log every decision with its time, including later changes, the compactly shown suggestions and a checksum of the interface.
- Save the log with the review, reject invalid logs with a reason and require a log for test dictations; normal reviews without a log stay valid.
- Add `make review-test` with three comparable sets of 10 dictations and a practice set of 4, built from the gold standard and saved Qwen answers.
- Plant errors in negation, certainty, dose and medication status, and add invented entries.
- Add `make report` and `make report-rerender`, combining eval results with waiting times, review times, decisions, found errors and false alarms.
- Leave review times with more than 2 minutes between decisions out of the median, and leave the practice run out of the saved data and the report.

#### Tooling and documentation

- Scaffold the API, extraction and web services with one tested endpoint or page each, plus make targets, CI and secret scanning.
- Add an agent harness that formats edits, blocks stopping on a red check, and protects committed tests and gold data.
- Add `make review` for a Codex review of every phase, and `make test-db` for the API tests with PostgreSQL.
- Add English and German READMEs, the model choice for phase 1, the plan for background extraction, the measurement rules and the pilot analysis.
- Add the MIT License.
