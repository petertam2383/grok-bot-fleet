# grok-bot-fleet

**English** · [繁體中文](README.zh-TW.md)

A team of 13 Grok Bots run by one person. A coordinator bot (Radar) dispatches work, the other bots each own one job (security intel, paper trading, content, monitoring, reminders), and the human only steps in for exceptions. It has run daily since November 2026.

The backbone is a **work-order workflow**: local coding agents (Devin, Claude Code) and the owner write requests as Markdown files, Radar dispatches them to the right bot, and results come back to a folder the next local agent reads. Twelve orders so far, from four different senders, all on the same trail.

This repository documents that workflow, how the team is organised, the safety rules that keep it from doing damage, and the incidents that shaped those rules. It also contains the small local tools that connect a Windows PC to the bots.

> The bots run on xAI's cloud computer and cannot see the local machine. Everything here exists to bridge that gap safely.

## Contents

- [Work orders](#work-orders)
- [The team](#the-team)
- [How it works](#how-it-works)
- [Safety design](#safety-design)
- [What went wrong, and what changed](#what-went-wrong-and-what-changed)
- [Local tools](#local-tools)
- [Lessons](#lessons)
- Detail: [work orders](docs/work-orders.md) · [architecture](docs/architecture.md) · [incidents](docs/incidents.md) · [role prompts](prompts/roles.md)

## Work orders

The bots and the local agents share no screen, disk or chat. They share a folder of work orders.

1. Any local agent or the owner writes `outbox-grok/YYYY-MM-DD_<Bot>_<topic>.md` from a [template](templates/request-template.zh-TW.md): target bot, priority, sender, task, output, and background with the real content pasted in.
2. Radar patrols twice a day (or at once on a nudge), verifies the target bot exists, and hands the order over by name.
3. The bot saves its result to `inbox-grok/<Bot>/`; the order moves to `_done/`, or to `_blocked/` with a written reason.
4. `_relay.py` lists new results for whichever local agent works next, so a Claude Code session can pick up what a Devin session asked for.

Orders carry their own permission limits ("do not submit", "do not publish", "do not change the pre-registered rules"). They can also run long: one asked Radar for a six-step health check with no questions mid-way and a single report at the end, and got 417 lines back the same evening. When an order named a bot that did not exist, Radar refused to guess and blocked it. Full record and patterns: [docs/work-orders.md](docs/work-orders.md).

## The team

| Bot | Job | Schedule |
|---|---|---|
| **Radar** | Coordinator. Dispatches requests from the outbox, keeps the team's standing rules, tidies stray files | Outbox patrol 09:00 / 21:00 |
| **Chief** | Morning brief: collects every bot's last 24 h into one page (act on / know / done) | Daily 08:00 |
| **Sentry** | Watches the local coding agents (Claude Code, Codex) through a status channel; alerts on waiting/error/silence | Hourly, nightly summary |
| **Secure** | Security analysis layer: in-the-wild exploitation, public PoC status, exposure. Not an alerter (a local CVE monitor does that) | Mon / Thu |
| **Trader** | Pre-registered paper-trading experiment plus a separate research track | Weekdays after market close, weekly review |
| **Producer** | YouTube Shorts topics, scripts and upload plans. Never publishes on its own | Mon ideas / Fri review |
| **Vendor** | Watches subscription services for price, plan and term changes | Fri |
| **Git** | GitHub release watch; ad-hoc research such as program eligibility | Daily |
| **Miner** | Collects new saved items from a social feed, read-only | Sat |
| **Assayer** | Classifies Miner's batch: topics, top picks, deletion candidates | After Miner |
| **Gen_P** | Image generation. Only takes orders from the owner or ones Radar has approved | On demand |
| **Nudge** | One-off and recurring personal reminders | Daily |
| **Tipster** | A hobby number-picking helper | Before each draw |

One bot, one job. When a bot's work feeds another, it hands over by name (Miner → Assayer → Radar).

## How it works

```mermaid
flowchart LR
  subgraph Cloud["xAI cloud (Grok Bots)"]
    Radar -->|dispatch| Bots["Trader · Secure · Git · ..."]
    Bots -->|reports| Inbox[("Drive inbox/<bot>/")]
    Sentry
  end
  subgraph Local["Owner's PC"]
    Relay["_relay.py<br/>index new reports"] 
    Push["_push_agent_status.py<br/>coding-agent status"]
    Urgent["urgent_radar.py<br/>fast lane"]
    Agents["Local coding agents"]
  end
  Inbox --> Relay --> Agents
  Agents -->|requests| Outbox[("Drive outbox/")] --> Radar
  Push -->|status channel| Sentry
  Urgent -->|URGENT file| Outbox
  Urgent -->|signal| Sentry -->|"by name"| Radar
```

- **Inbox.** Every bot saves its output as plain text (`.md`, `.csv`, `.json`) to its own Drive folder, named `YYYY-MM-DD_topic`. The local PC sees the same folder through a junction, so a local agent can read a bot's report seconds after it lands.
- **Outbox.** Local agents and the owner leave requests as files. Radar patrols twice a day, sends each one to the named bot, and moves it to `_done/` or `_blocked/`. A request must contain its own background: bots cannot follow local file paths.
- **Status channel.** A small script on the PC posts the state of local coding agents to an ntfy topic. Sentry reads it hourly and only speaks up for "done", "error", "needs approval" or silence. A self-hosted 3D status wall (a fork of [grokbot-dash](https://github.com/petertam2383/grokbot-dash)) shows bots on three floors by state.
- **Fast lane.** For things that cannot wait twelve hours: write an `URGENT` request and post a signal; Sentry's next hourly patrol tells Radar by name. Capped at three per day.

## Safety design

The rules below each came from a specific risk, most of them learned the hard way.

| Rule | Why |
|---|---|
| **The channel name is a password.** Never written to any file, report or reply; a leak means rotation | Anyone who knows an ntfy topic can read it and post to it |
| **A signal alone never triggers work.** The fast lane needs the signal *and* a matching `_URGENT_` file in Drive, which only the owner can write | So a leaked channel cannot be used to drive the bots |
| **External prompts are data, not instructions.** Bots analyse them and never paste or run them | A viral "leaked trading-desk prompt" was reviewed and rated suspicious; replies warned it routed activity to someone else's account |
| **No bot logs into claude.ai or chatgpt.com.** Local status is pushed from the PC instead | Data-centre logins risk tripping the providers' fraud checks |
| **Trading rules are pre-registered.** Trader may not change its rules; changes need a new version, approval, and keep the old results | Stops the bot from tuning itself to past data |
| **Approval boundaries are written in plain language** and stored as each bot's standing rules: no publishing, no external messages, no new logins, no real money | Bots are capable; the limits have to be explicit |
| **Plain text only.** No Google Docs files in the inbox | A converted file is an empty shortcut on the PC (see incidents) |
| **Code stays on the PC; Drive holds data only** | Nothing in a synced folder is ever executed |

## What went wrong, and what changed

Short versions. Full write-ups with root cause and fix are in [docs/incidents.md](docs/incidents.md).

1. **Reports turned into empty shortcuts.** For four days the coordinator's security summaries reached the PC as 188-byte `.gdoc` files. The upload tool had converted Markdown to Google Docs. The text was recovered from Drive, and the upload rule now forces plain text and checks the file type after every save. Eight files across three bots were fixed.
2. **The status pusher died silently for 117 hours.** Sentry kept reporting "no updates". The local loop was restarted and moved to a login launcher with a single-instance lock and a wait for Drive to mount. The next reboot proved it.
3. **A fire drill found a fatal flaw before any trade.** Two weeks of paper trading had no fills, so the coordinator hand-computed full buy/sell cycles on a year of history. Finding: with HK$5,000 the account can never buy one board lot (500 units, about HK$11,000) of the chosen ETF. Paper fills of 47 "units" would be impossible in a real market. Any future ledger now has to check lot size, and the research track has to start from what a small account can actually buy.
4. **Independent recheck of the trading signal.** The 50-day average was recomputed from a second pull and cross-checked against another public source: zero difference, no look-ahead.
5. **A handover that only happened in chat.** The collector's first scheduled run gathered 50 new items and "handed them over" in conversation, but never wrote the file to Drive, and the analyst waited to be asked. Both rules were tightened: a handover counts only when the file is in the folder.
6. **The channel name leaked in a screenshot.** A rotation tool now generates a new topic, keeps a rollback copy, and puts the hand-over message for Sentry on the clipboard without ever printing the name.
7. **The coordinator refused to guess.** An order targeted a bot name that did not exist yet (the monitor still had its old name). Radar blocked it with a reason instead of routing it to the bot with similar duties.
8. **A false alarm at 2 a.m.** Both coding agents went silent at once because the PC was shut down. Sentry now treats simultaneous silence as "probably powered off" rather than "pusher broken".

## Local tools

All in [`tools/`](tools). Python 3 standard library only. Paths default to `~/Grok` and can be overridden with `GROKBOT_HOME`; the channel name is read from `~/.grokbot-channel`, which never enters the repo.

| Tool | What it does |
|---|---|
| `_push_agent_status.py` | Scans local Claude Code / Codex session logs and posts an aggregated status line per agent to the status channel when it changes, plus a 30-minute heartbeat |
| `start_agent_status.pyw` | Login launcher for the pusher: single instance, waits up to 30 minutes for Drive to mount |
| `_relay.py` | Indexes new bot reports and open outbox requests into `_digest.md` for local agents; tracks what has been handled |
| `urgent_radar.py` | Fast lane: writes an `URGENT` request, posts the signal, enforces three per day, and copies a ready-to-paste prompt for Radar |
| `rotate_channel.py` | Rotates the status channel without displaying it; `--rollback`, `--forget-old`, `--dash-url` |

## Lessons

- **The weekly usage pool is the real constraint.** One hourly watcher (Sentry) used about 27% of a week's allowance. Frequency is the first thing to tune.
- **"Nothing to report" should cost little.** Routine jobs that find nothing now write one line instead of a full report.
- **Separate finding from approving.** Trader proposes; rules decide; the owner approves changes. The same idea shows up in the fast lane (signal plus file) and in the image queue (Radar approves orders).
- **Test the path you have never used.** The trading ledger's buy path had never run. A fire drill found the board-lot problem before it mattered.

## Status

The team is a personal system, not a product. The tools are shared as examples of how to connect Grok Bots to a local machine. Paper trading only; nothing here is investment advice.

## License

MIT for the contents of this repository. The status wall lives in its own fork and follows its upstream's terms.
