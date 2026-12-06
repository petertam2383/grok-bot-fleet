# Work orders: the cross-agent workflow

The bots and the local agents never share a screen, a disk or a chat. They share a folder of **work orders**: plain Markdown files, one per request, that any agent can write and Radar turns into work. This is the part of the system everything else hangs off.

## Who writes, who does

```mermaid
flowchart LR
  subgraph Local["Local agents (PC)"]
    Devin
    CC["Claude Code"]
    Owner["Owner"]
    UT["urgent_radar.py"]
  end
  subgraph Drive
    OB[("outbox-grok/<br/>work orders")]
    DONE[("_done/ · _blocked/")]
    IB[("inbox-grok/&lt;Bot&gt;/<br/>results")]
  end
  subgraph Cloud["Grok Bots"]
    Radar
    Bots["Trader · Git · Sentry · Nudge · ..."]
  end
  Devin --> OB
  CC --> OB
  Owner --> OB
  UT --> OB
  OB --> Radar -->|by name| Bots --> IB
  Radar --> DONE
  IB --> Relay["_relay.py → _digest.md"] --> Devin
  Relay --> CC
```

- **Writers:** the owner, and local coding agents acting for the owner (Devin, Claude Code). Each order states who sent it.
- **Dispatcher:** Radar, at 09:00 and 21:00, or at once when the owner pastes a one-line nudge or the fast lane fires.
- **Doers:** any bot named in the order. One order can name several (for example Radar to coordinate and Sentry to act).
- **Readback:** results land in the doer's inbox folder; `_relay.py` lists them for whichever local agent picks up next. The loop closes without anyone copying text between apps.

## The order format

File name: `YYYY-MM-DD_<TargetBot>_<topic>.md`. Template (translated; the live template is in Traditional Chinese):

```markdown
# Request: <one line: what is wanted>

- Target bot: Radar (or a named bot)
- Priority: normal | urgent
- From: <owner / Devin / Claude Code / ...>
- Reply to: inbox-grok/<target bot>/ (default)

## Task
<the action and its scope>

## Output
<format (md/csv/json), length, language, file name>

## Background
<links and context. Bots cannot open local files, so paste the content itself, not a path>
```

Four rules make this work:

1. **Self-contained.** Background carries the actual content. "See C:\…\notes.md" is useless to a bot in the cloud.
2. **Named target.** Radar dispatches only to a bot it can verify. Unknown names are blocked, not guessed (see below).
3. **Explicit boundaries.** Each order repeats what the bot must not do: submit, publish, log in, message outsiders, change pre-registered rules.
4. **Terminal state.** Every order ends in `_done/` or `_blocked/`. Blocked orders get a note in Radar's folder explaining why and what would unblock them.

## The record so far

Thirteen orders between 2026-11-22 and 2026-12-06: twelve done, one blocked and later closed.

| Date | Target | From | What it asked |
|---|---|---|---|
| 11-22 | Radar → content lead | Devin for owner | Document the short-video revenue trial |
| 11-22 | Sentry | Devin for owner | Watch public status pages (**blocked**, see below) |
| 11-23 | Trader | Devin for owner | Write a ledger file for every trading day |
| 11-24 | Radar → content lead | Devin for owner | Channel set-up status |
| 11-28 | Radar | Owner | Six-step team health check, run unattended, one report at the end |
| 11-30 | Radar + Sentry | Owner / Claude Code | Status channel replaced; new secrecy rules |
| 12-02 | Nudge via Radar | Devin, owner-authorised | Four payment reminders |
| 12-05 | Radar | Owner via fast lane | Fast-lane test |
| 12-05 | Radar + Sentry | Owner | Set up the fast lane |
| 12-05 | Trader | Owner | Open a quantitative research track |
| 12-06 | Git via Radar | Owner | Assess eligibility for Grok for Builders |
| 12-06 | Git | Owner via Devin | Review this write-up |
| 12-06 | Git | Owner via Devin | Second review, after the owner pointed out the work orders were the real story |

## Patterns that worked

**Long unattended runs.** The 11-28 health check gave Radar six steps (repair a file-format fault, verify a handover pipeline, fire-drill the trading ledger, recheck the trading signal, dry-run the morning brief, audit weekly usage) with three rules: do not ask mid-way, mark a step blocked and move on if stuck, report once at the end. Radar worked through the evening and delivered a 417-line report; the fire drill in it found the board-lot problem described in [incidents](incidents.md#3-paper-trading-fire-drill-2026-11-28).

**Step zero.** When a new order may conflict with something already running, it starts with a review step. The research-track order told Trader to compare an outside draft rulebook with its live experiment first, say where the draft was wrong, and only then begin, without waiting for a reply unless something needed the owner.

**Several agents, one trail.** The 11-30 channel change started in a Claude Code session, the fast lane in a Devin session, the Builders research in the owner's own words. All three became orders in the same folder, were dispatched by the same coordinator, and left results in predictable places for the next agent to read.

**Permission travels with the order.** Gen_P takes image orders only from the owner or via Radar. Nudge's reminders came "via Radar referral". The order records who authorised what.

## When Radar said no

On 11-22 an order targeted "Sentry". At the time the monitoring bot was named 千里眼 ("thousand-mile eye"); no bot called Sentry existed. Radar did not assume the two were the same because their duties matched. It blocked the order, wrote down why ("no verifiable bot with that name; unknown targets are not dispatched"), listed the bots it could reach, and asked for the correct name. When the owner later renamed 千里眼 to Sentry, the order was out of date and was closed rather than revived.

That refusal is the behaviour the whole workflow relies on: a coordinator that would rather stop than route work to the wrong place.

## Fast lane

Orders wait up to twelve hours for a patrol. For the rare thing that cannot, `urgent_radar.py` writes an order named `…_Radar_URGENT_…`, posts a signal, and copies a one-line prompt the owner can paste to Radar for an immediate start. Otherwise Sentry's hourly patrol passes it on. Radar acts only if the file exists in the outbox, so a signal alone does nothing. Three per day. Details in [architecture](architecture.md#fast-lane).
