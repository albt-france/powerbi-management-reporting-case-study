# Urgent request runbook (support and short-notice KPIs)

For a request due the same day (e.g. R01 "gross margin % by country, today 5 pm", R11 "store alert").

## 1. Take it (5 minutes)
- Log it in the request log: time received, requester role, need in one sentence, deadline, priority.
- Reply within 15 minutes: "Received, I will confirm the definition by <time> and deliver by <deadline>."

## 2. Clarify with 3 questions (15 minutes)
1. **Definition:** which formula and which scope? (e.g. product margin or after freight & duty? comparable stores only?)
2. **Grain and filters:** by what (country, month, category) and for which period?
3. **Use:** which decision or meeting? Who else will see it? (Decides the level of checking.)
Write the answers as a testable requirement in `docs/requirements_log.md` (definition, grain, filters, acceptance criterion).

## 3. Build (most of the time)
- Reuse an existing measure if the definition matches (`docs/kpi_dictionary.md`); otherwise add one explicit measure
  with a description and a format string.
- Run `python tools/impact_analysis.py` if an existing measure changes: every visual listed must be re-checked.

## 4. Check before sending (never skipped, even at 4.55 pm)
- Recompute the number in SQL (`sql/02_reference_values.sql` pattern) and compare with Power BI (`tests/dax_validation.dax`).
- Totals = sum of rows; same number on every page that shows it; the period and the unit are written on the visual.
- If something looks surprising, find the cause first (closure, duplicates, version, mix): R11 was a planned closure, not an alert.

## 5. Deliver and communicate
- Send the number with its definition, scope, source and the time of the data refresh, in 3 lines.
- State what was not checked if time was short, and when it will be.
- Close the request in the log (delivered time, hours spent) and add the KPI to the dictionary.

## Escalate when
The definition is disputed, the number changes a decision already taken, or the deadline cannot be met with the checks above:
say so before the deadline, never after.
