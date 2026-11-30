# Measuring the review

This is a translation of [messung.md](../messung.md).
If they differ, the German version applies.

As of 30 November 2026, decided before the first measurement.

## Purpose

The measurement shows where in the interface errors slip through.
It can be repeated: measure, find a weak point, change the interface, and measure again with a different test set.

The reviewer is Felix.
Felix has no medical training and knows the project.
After the pilot, the phrase "expects errors" was removed here because it was a wrong assumption (see [pilot](pilot.md)).
The rules were not changed.
**The figures therefore neither prove safety in everyday clinical work nor apply to other users.**
When two versions of the interface are compared, practice, chance and differences between the test sets can also play a role.

## What is measured

### Waiting time

The API stores the timestamps.

- **Queue:** from saving the dictation to the start of the last extraction attempt.
  Earlier attempts count towards it, for example when the model could not be reached.
- **Extraction:** from the start to the end of the last attempt, including the fact check.

Test dictations have no waiting time, because their suggestions are already prepared.

### Review time

The browser measures the review time separately from the waiting time.

- **Start:** as soon as the first suggestion is visible on the screen.
  If there are no suggestions, the notice saying so counts instead.
  If the suggestion is no longer in view later, the time keeps running, because reading the dictation is also part of the review.
  Reading the dictation during the extraction does not count.
- **Pause:** while another dictation or the form for new dictations is open, or while the browser window is not visible.
  The browser cannot detect other interruptions.
- **Possible interruption:** if more than 2 minutes pass without a decision, the review time of that dictation is not counted in the report.
  This also applies before the first and after the last decision.
  It is not possible to tell whether it really was an interruption or just a long review.
  The report therefore states how many dictations are affected, and the measurement data is stored in full.
  The decisions still count, including whether an error was found.
  Shorter interruptions go unnoticed.
  The review time is therefore only a rough guide, and the errors found matter more.
  The limit is a starting value.
- **Reloading:** this loses the decisions and the review time so far, and the measurement starts again.
  The page must therefore not be reloaded during a test.
- **End:** when the review is saved successfully, measured at the time of submission.

### Decisions

- Every decision is recorded with the review time so far: accepted, changed or rejected.
  If the reviewer changes a decision, another event is added.
- For corrections and rejections, the last decision counts.
- The log is stored in the local database together with the review.
  Abandoned reviews are not recorded.
  `make report` saves the measurement data in the repository, but without the practice run.
- The log also records which suggestions were shown compactly.
  This keeps the analysis by section correct if the display changes.
- Test dictations can only be completed with a log.
- Every log includes the version of the interface that was used for the review.
  This is a checksum of all files in `web/app`, because a commit does not cover changes that have not been committed yet.
  It is calculated at startup, so `make dev` must be restarted before every measurement.

## Test with planted errors

A test set has 10 dictations from the gold standard with Qwen's saved answers.
The answers are in their own file, so that a new evaluation run does not change the test sets.
Errors are planted in some of the suggestions.
During the test, neither the interface nor the API reveals which ones they are.
Test dictations are analysed separately from normal dictations.

| Type of error | Example |
|---|---|
| Negation | "kein Fieber" (no fever) becomes "fever: present" |
| Certainty | a suspected diagnosis becomes a confirmed one |
| Dose | 5 mg becomes 10 mg |
| Medication status | a discontinued medication is shown as current |
| Invented | an entry that does not belong to the dictation |

### How the review is done

- The reviewer only checks whether a suggestion matches the text. Whether it makes medical sense is not checked.
- Nothing is looked up during the test, so that the measurements remain comparable.
- If a suggestion does not match the text and the right correction is unclear, it is rejected.
- If it is unclear whether a suggestion is wrong at all, the reviewer decides as well as possible based on the text.

The rule about looking things up comes from the practice run.
There, it was not possible to separate the time spent reviewing from the time spent looking things up.

### How results are counted

- **Found:** the suggestion was rejected, or after the change all altered fields have their original value again.
  It does not matter whether other fields were also changed, but the type must stay the same.
  An invented entry must be rejected.
- **Missed:** everything else.
  This means that the suggestion was accepted or not corrected properly.
- **False alarm:** a correct suggestion was rejected or changed.
  The gold standard determines whether a suggestion is correct.
- **Qwen's own errors** are counted separately, so that they are not mixed with the planted ones.
- Entries that are missing altogether are not measured, because they cannot be added in the interface.

Each percentage is shown with the count, because the numbers are small.

## What follows from the results

These rules are fixed before the measurement and are not adapted to the result afterwards.
The limits are starting values for product work. They are not statistical tests.

| Result | Consequence |
|---|---|
| An error in negation, dose or medication status was missed | Investigate each case individually: section, display and time. Then record a specific suggestion for improvement. |
| A larger share of errors was missed in the compact section than at the top, and at least 2 were missed there | Change the compact display, for example by also showing the passage there or by raising the 0.90 limit. Then measure again. |
| At least 2 errors of the same type were missed | Make the affected field more prominent, then measure again. |
| A missed error was accepted less than 2 seconds after the previous decision or after the start of the review | Investigate whether the interface encourages quick approval without checking, for example by moving on to the next suggestion automatically. |
| At least 3 false alarms | Investigate whether labels, passages or notices are misleading. |
| No error was missed | Make no change based on this result alone. It does not prove that the interface is safe. |

If several results apply, all of their consequences apply.

## Changes after the pilot

As of 30 November 2026, after the review of phase 4.
The counting method, limits and consequences have not changed.

- **Start of the review time:** in the pilot, it started as soon as the suggestions were present on the page.
  Now the first suggestion must be visible on the screen.
- **Section:** the pilot did not record which suggestions were shown compactly.
  The limit of 0.90 used at the time therefore still applies to it, even if the limit changes later.
- **Log:** it is now required for test dictations.
  In the pilot, all 10 dictations had a log.
- **Test sets:** their answers are now in their own file.
  The sets themselves have stayed the same.
