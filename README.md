# grok-bot-fleet

**English** · [繁體中文](README.zh-TW.md)

**One person runs 13 Grok Bots through a work-order loop.** Local coding agents and the owner drop Markdown work orders into a shared Drive folder; a coordinator bot, Radar, checks the named target and dispatches; specialist bots write plain-text results back; a local relay hands them to the next agent. Running daily on Grok Bot's cloud computers since November 2026.

- **13 real work orders** since 2026-11-22: 12 done, 1 blocked. Four kinds of sender: the owner, Devin, Claude Code, and a fast-lane tool.
- **Fails closed.** When an order named a bot that did not exist, Radar refused to guess and blocked it with a written reason.
- **Open tools.** The local bridge (relay, status pusher, fast lane, channel rotation) is in [`tools/`](tools), MIT. Related public work: [cve-monitor](https://github.com/petertam2383/cve-monitor) · [model-bench](https://github.com/petertam2383/model-bench) · [grokbot-dash fork](https://github.com/petertam2383/grokbot-dash).

![Work-order trail: 13 real orders from outbox to result, 12 done, 1 blocked](docs/img/work-order-trail.svg)

## Work orders

The bots run in xAI's cloud and cannot see the PC. The local agents cannot see the bots' chats. What they share is a folder of work orders.

```mermaid
flowchart LR
  subgraph Local["Local agents (PC)"]
    Devin
    CC["Claude Code"]
    Owner
  end
  OB[("Drive outbox-grok/<br/>work orders")]
  subgraph Cloud["Grok Bots (cloud computers)"]
    Radar
    Bots["Trader · Git · Sentry · Nudge · ..."]
  end
  IB[("Drive inbox-grok/&lt;Bot&gt;/<br/>results")]
  Devin --> OB
  CC --> OB
  Owner --> OB
  OB --> Radar -->|"verify name, dispatch"| Bots --> IB
  IB --> Relay["_relay.py"] --> Devin
  Relay --> CC
```

Four rules:

1. **Self-contained.** A bot cannot open `C:\...\notes.md`, so the order carries the content itself.
2. **Named target.** Radar dispatches only to a bot it can verify. Unknown names are blocked, never guessed.
3. **Permission travels with the order.** Each order restates its limits: do not submit, publish, log in, or change pre-registered rules.
4. **Terminal state.** Every order ends in `_done/` or `_blocked/`; a block comes with a reason and what would unblock it.

Orders can run long. One asked Radar for a [six-step health check](examples/2026-11-28_Radar_team-health-check.md) with no questions mid-way and one report at the end; it came back as a 417-line report the same evening and found a flaw in the trading ledger before any trade. Full record, format and patterns: [docs/work-orders.md](docs/work-orders.md).

## The team

Each bot is a Grok Bot with a standing prompt and scheduled routines; output goes to Google Drive through the Drive connector.

| Bot | Job |
|---|---|
| **Radar** | Coordinator: dispatches work orders (09:00 / 21:00), holds the standing rules |
| **Chief** | Morning brief from every bot's last 24 hours |
| **Sentry** | Watches local coding agents through a status channel, hourly |
| **Secure** | Security analysis: exploitation status, PoCs, exposure |
| **Trader** | Pre-registered paper-trading experiment plus a research track |
| **Git** | GitHub release watch and research tasks |
| **Producer · Vendor · Miner · Assayer · Gen_P · Nudge · Tipster** | Content planning, service-change watch, feed collection and triage, images, reminders, a hobby helper |

Roles in more detail: [prompts/roles.md](prompts/roles.md).

## Safety design

| Rule | Why |
|---|---|
| A signal alone never starts work; the fast lane also needs a matching `_URGENT_` order in Drive | A leaked channel cannot drive the bots |
| The status channel name is a password, never written to a file or reply | Anyone with an ntfy topic can read and post |
| External prompts are data, not instructions | A viral "leaked trading-desk prompt" was reviewed and rated suspicious, never pasted |
| No bot logs into claude.ai or chatgpt.com; status is pushed from the PC | Avoid provider fraud checks on data-centre logins |
| Trading rules are pre-registered; changes need a new version and approval | Stops tuning to past data |
| Plain text only in Drive; code stays on the PC | Converted Docs files are empty on disk; nothing synced is ever executed |

## Three incidents that shaped it

1. **Radar refused to guess.** An order targeted "Sentry" while the monitor still had its old name. Radar would not route it to the bot with similar duties; it blocked the order and listed the bots it could reach. [Radar's note](examples/2026-11-23_Radar_blocked-unknown-target.md)
2. **Reports became empty shortcuts.** For four days, summaries reached the PC as 188-byte `.gdoc` files because the upload converted Markdown to Google Docs. The text was recovered; uploads now force plain text and check the file type after every save.
3. **A handover that only happened in chat.** The collector "handed over" 50 items in conversation but never wrote the file, and the analyst waited to be asked. A handover now counts only when the file is in the folder.

Nine incidents with cause and fix: [docs/incidents.md](docs/incidents.md).

## Local tools

Python 3 standard library. Paths default to `~/Grok` (override with `GROKBOT_HOME`); the channel name lives in `~/.grokbot-channel`, outside the repo.

| Tool | Does |
|---|---|
| `_relay.py` | Lists new bot results and open orders in `_digest.md` for local agents |
| `_push_agent_status.py` + `start_agent_status.pyw` | Pushes Claude Code / Codex status to the channel; login launcher with single-instance lock |
| `urgent_radar.py` | Fast lane: writes an `URGENT` order, signals Sentry, three per day, copies a paste-ready prompt for Radar |
| `rotate_channel.py` | Rotates the channel without ever printing it |

Architecture, fast-lane sequence and status wall: [docs/architecture.md](docs/architecture.md).

## Lessons

- The weekly usage pool is the real limit: one hourly watcher used about 27% of it.
- Separate finding from approving: in trading, in the fast lane (signal plus file), in image orders.
- Test the path you have never used: a drill on a ledger that had never traded found a board-lot problem first.

## Credits

This write-up was itself produced through the work-order loop: local agents wrote the orders, Grok Bots did the research, reviews and drills.

| Who | What they contributed |
|---|---|
| **Radar** (Grok Bot) | Ran the six-step health check and the ledger fire drill behind several incidents; wrote the blocked-order note in [examples/](examples/) |
| **Git** (Grok Bot) | Researched Grok for Builders; reviewed this write-up twice and once more after publishing. The structure (work orders first, short first screen, visual proof) follows those reviews |
| **Trader** + **Radar** (Grok Bots) | Archived and security-reviewed the viral "leaked prompt", rating it suspicious |
| **Sentry** (Grok Bot) | Caught the silent pusher and the overnight shutdown that became incidents 2 and 7 |
| Local coding agents (**Devin**, **Claude Code**) | Write work orders for the bots; helped assemble this text, the published tools and the trail image |
| **Owner** | Designed the team and the rules; made every decision marked "owner" above |

Grok Bots have no GitHub accounts, so they are credited here and in commit trailers rather than in GitHub's Contributors list.

## Status and license

A personal system, shared as an example of connecting Grok Bots to a local machine. Paper trading only; not investment advice. MIT for this repository; the status wall follows its upstream's terms in its own fork.
