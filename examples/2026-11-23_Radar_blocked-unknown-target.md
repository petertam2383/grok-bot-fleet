# Example: Radar blocks an order for an unknown bot

*Radar's note from 2026-11-23, translated from Traditional Chinese. The original order (2026-11-22) asked a bot named "Sentry" to watch public status pages three times a day. Drive file IDs and links are removed.*

---

# Blocked: outbox request cannot be passed to Sentry

- Date: 2026-11-23, 23:11 (Asia/Taipei)
- Handled by: Radar
- Result: BLOCKED

## Original request

- File: `2026-11-22_Sentry_status-page-watch.md`
- Asked for: check public service status pages at 09:00 / 15:00 / 21:00 (Taipei), notify and save a record on any incident, and also read the local agent status files.

## Reason

The target bot "Sentry" has no verifiable match. Waiting for the owner to confirm the correct bot name or provide a link to the bot. Not dispatched; no monitoring schedule created.

Notes (these do not change the reason above):

- The bots I can currently message are: Chief, 千里眼, Git, Producer, Secure, Vendor, Miner, Trader, Assayer. None is named Sentry.
- My memory has no record of a bot called Sentry. Similar duties are not grounds to treat two bots as the same one.
- Under the standing rules, orders for unknown targets are not dispatched.
- Nothing was installed, no other bot was changed, and the monitoring schedule described in the request was not created.

Please confirm the correct bot name, or send a link to the bot, then resubmit or tell me how to proceed.

---

*Outcome: on 2026-11-28 the owner renamed 千里眼 to Sentry. By then monitoring had moved to the status channel, so Radar closed the order instead of reviving it.*
