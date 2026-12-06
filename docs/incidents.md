# Incidents

Each entry: what we saw, why it happened, what changed. Dates are Asia/Taipei.

## 1. Reports arrived as empty `.gdoc` shortcuts (2026-11-24 to 11-27)

**Seen.** The local index showed the coordinator's daily security summaries as 188-byte `.md.gdoc` files. On the PC they looked empty.

**Cause.** The bot's Drive upload call did not set `disableConversionToGoogleType` and left `targetMimeType` free, so Drive converted Markdown into Google Docs. The text was intact in Drive, but a Docs file is only a pointer on the local disk. The 11-23 summary was fine; the change started the next day.

**Fix.** The coordinator exported each document, re-saved it as `text/markdown`, checked type and size, and only then trashed the original. A team-wide sweep found the same problem in three morning-brief files and one release report; all eight were repaired. Standing rule: set the text MIME type, never a Google target type, disable conversion, and verify type and size after every upload.

## 2. Status pusher silent for 117 hours (2026-11-23 to 11-28)

**Seen.** Sentry reported in every summary that the coding-agent status had not changed since 11-23 23:02.

**Cause.** The local loop process had exited. Nothing restarted it.

**Fix.** Restarted, then moved behind a login launcher (`start_agent_status.pyw`) registered in the user's Run key. The launcher takes a named mutex so only one copy runs, and waits up to 30 minutes for the Drive mount before starting. Verified after the next reboot: the pusher reported four minutes after login.

## 3. Paper-trading fire drill (2026-11-28)

**Seen.** Two weeks of the pre-registered experiment (50-day moving average on a Hong Kong index ETF, HK$5,000 virtual, 25% target position) produced only "stay flat" signals. The buy, sizing, cost and exit path had never executed.

**Drill.** The coordinator hand-computed three historical scenarios with the same rules: a one-day reversal, a 38-day hold, and a whipsaw with three round trips in 19 days, including an ex-dividend day where the sale happened at the open.

**Findings.**
- The account can never buy one real board lot. One lot is 500 units, roughly HK$11,000 to HK$14,000 over the year; HK$5,000 is below even the year's low. The paper ledger's "47 units" are notional.
- The daily ledger had no lot-size field and no flag for "this fill would be impossible".
- "Already holding, buy signal again, do nothing" had no explicit event type yet.
- When a dividend and a sale fall on the same day, the order (income first, then trade) has to be written into the event.

**Change.** The research track starts from a lot-size scan at three account sizes, and any new ledger records `board_lot` and a `fill_impossible` outcome rather than a pretend fill.

## 4. Independent signal recheck (2026-11-28)

The 50-day averages for five days were recomputed from a fresh pull using only closes up to each day. Relative error 0.000000% on all five; using the next day's close would have reproduced the following day's value exactly, and the ledger did not do that, so no look-ahead. A second public source (one was blocked by a bot check) agreed on closes and volumes.

## 5. Handover that happened only in chat (2026-11-28)

**Seen.** The collector's first scheduled run gathered 50 new items, de-duplicated correctly against the earlier 100 and stayed under its cap. It sent the file paths and hashes to the analyst in conversation. The analyst confirmed receipt and then waited to be asked for the analysis. Nothing reached Drive.

**Change.** A handover counts only when the file is in the bot's Drive folder. The analyst starts on receipt.

## 6. Channel name visible in a screenshot (2026-12-05)

**Seen.** A screenshot of the message that gave Sentry the new channel name was shared in a local agent conversation.

**Risk.** Read access to agent status, and the ability to post fake status. Not the ability to make bots act, because the fast lane also requires a matching file in Drive.

**Change.** `rotate_channel.py`: generates a new topic, keeps a rollback copy, clears the pusher's de-duplication state so it re-announces within five minutes, and copies the hand-over message to the clipboard. The name is never printed. Guidance added: crop the channel line before sharing screenshots.

## 7. False alarm at 02:14 (2026-12-06)

**Seen.** Sentry: "both agents silent for over 45 minutes, the pusher may have stopped."

**Cause.** The PC shut down at 00:48. The pusher came back four minutes after the next login.

**Change.** If both agents go quiet at about the same time, Sentry reports "possibly powered off" and adds a "recovered" note later. Only one agent going quiet while the other keeps reporting is treated as a pusher fault.

## 8. A viral "leaked prompt" (2026-12-06)

**Seen.** A widely shared post offered a paste-in prompt that builds a six-role trading desk (scout, analyst, skeptic, risk, executor, logger).

**Handling.** The coordinator and Trader read it as data only. The text was archived and reviewed for external URLs, wallet addresses, data-exfiltration requests, permission grabs and instructions to ignore existing rules. Rating: suspicious. The role-separation idea (the agent that finds a trade never approves it) was kept as a design note; nothing was pasted into any bot.

## 9. An order for a bot that did not exist (2026-11-22)

**Seen.** A work order targeted "Sentry". The monitoring bot was still called 千里眼 at the time.

**Handling.** Radar checked its list of reachable bots, found no Sentry, and would not treat a bot with similar duties as the same one. It blocked the order and wrote the reason, the list of bots it could reach, and what it needed (the correct name or a link). No schedule was created.

**Outcome.** When the bot was renamed Sentry on 11-28, the order was already out of date (monitoring had moved to the status channel) and was closed. Rule kept: unknown targets are never dispatched.
