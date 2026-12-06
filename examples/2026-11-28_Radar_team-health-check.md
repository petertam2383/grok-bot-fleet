# Example order: unattended six-step team health check

*A real work order from 2026-11-28, translated from Traditional Chinese and lightly trimmed. Internal file IDs and figures that only matter to the owner are removed. The order went to Radar at its 21:00 patrol; the 417-line report came back the same evening.*

---

# Request: full team health check, six steps in order, one report at the end

- Target bot: Radar
- Priority: urgent
- From: owner
- Reply to: inbox-grok/Radar/

## Full-effort mode

- The weekly usage pool resets tomorrow, so do not economise: pull more data, cross-check more, write in detail.
- Start as soon as the patrol picks this up. Working through the night is fine. Report only after all six steps.
- One-off task, not a new schedule. Do not create a routine for any step.

## Autonomy rules

- **Do not ask me anything mid-way.** Decide what you can and record the decision in the report. If a step cannot be done, write "blocked + reason + suggested fix" and **move on to the next step**.
- Aim for "done and recorded", not perfect.
- Only stop for: logging in to a new account, or sending anything outside. Mark that step blocked and skip it.

## Step 1: repair file-format violations and audit the team's folders

Four daily summaries in your folder are Google Docs shortcuts instead of plain text. Re-save each as `.md`; only trash the shortcut once the text file exists and is non-empty. Find which step chose the wrong format and remember the lesson. Then check every bot folder, the inbox and outbox roots: other Docs files, file names not in `YYYY-MM-DD_topic` form, images without their one-line note, files in the wrong place. Fix what you can.

## Step 2: verify the collector → analyst handover

Today is the collector's first scheduled run. Check whether it produced output, followed its de-duplication baseline and cap, and handed over to the analyst; whether the analyst produced a report. If not, say whether it did not run, ran and failed, or had nothing new, and on what evidence. **Do not redo their work.** Say where the pipeline broke.

## Step 3: fire drill for the paper-trading ledger

Two weeks of signals were all "stay flat", so the buy path has never run. Using a year of public daily data and the experiment's exact rules, hand-compute three scenarios: a quick reversal, a multi-week hold, and a whipsaw. Write each day as a table. Test the edge cases: a buy signal while already holding, dividends or splits in the period, and **whether the account can buy one board lot at all** (must answer). Conclude: ledger schema complete, or a list of gaps.

## Step 4: independent recheck of the signal and data source

Recompute the 50-day average for the last five trading days using only closes up to each day, compare with the ledger, flag any error over 0.5% or a different direction. Check for look-ahead. Cross-check three days' closes against a second public source.

## Step 5: morning-brief dry run

Build three daily briefs from the last 72 hours of team output (act on / know / done, source bot on every line). Judge whether a daily brief has enough material, and recommend daily, weekly or on-change.

## Step 6: usage audit

List every scheduled routine, its frequency and its share of the weekly pool; name the biggest consumers. Suggest what to slow down, merge or switch to "only when something happens". **Suggestions only; change no schedule.**

## Output

One plain-text report `inbox-grok/Radar/2026-11-28_team-health-check.md`, six sections, each opening with done / blocked / partly done. Chat reply in five lines or fewer: which steps finished, any alert, anything I must decide.
