# Architecture

## System overview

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


## Where things live

| Place | Holds | Who writes |
|---|---|---|
| Drive `inbox-grok/<Bot>/` | Each bot's reports, plain text, `YYYY-MM-DD_topic` | That bot |
| Drive `outbox-grok/` | Requests to bots; `_done/`, `_blocked/` after handling | Owner and local agents |
| Drive `inbox-grok/agent-status/` | Backup copy of local agent status | Local pusher |
| PC `~/Grok/` | Junctions to the two Drive folders, the tools, the status wall | Owner |
| PC `~/.grokbot-channel` | The status channel name | Owner only |
| Status channel (ntfy) | One JSON line per state change: `{"bot","status","step"}` | Local pusher, bots, fast lane |

## Request lifecycle

1. A local agent writes `outbox-grok/YYYY-MM-DD_<Bot>_<topic>.md` using the request template: target bot, priority, task, output, and background with the actual content (bots cannot open local paths).
2. Radar's patrol (09:00 / 21:00) reads it, messages the target bot by name, and moves the file to `_done/` or `_blocked/` with a note.
3. The bot saves its output to `inbox-grok/<Bot>/`.
4. On the PC, `_relay.py` lists new files and open requests in `_digest.md`; a local agent reads, acts, and marks them handled.

## Fast lane

```mermaid
sequenceDiagram
  participant O as Owner / local agent
  participant D as Drive outbox
  participant C as Status channel
  participant S as Sentry
  participant R as Radar
  O->>D: write ..._Radar_URGENT_topic.md
  O->>C: {"bot":"Devin","step":"URGENT n/3 → Radar: <file>"}
  Note over O: optional: paste the copied prompt to Radar for an immediate start
  S->>C: hourly read
  S->>R: message by name with the file name
  R->>D: file exists and contains _URGENT_?
  R->>R: act, or dispatch to the bot named in the file
  R->>D: move to _done/
  R-->>O: three-line reply
```

Limits: three per day (Taipei date), enforced locally and by the bots. A fourth request is treated as a normal one. An urgent request gets no extra permissions.

## Status wall

A three-floor 3D office built on [grokbot-dash](https://github.com/saigonvb/grokbot-dash). The fork at [petertam2383/grokbot-dash](https://github.com/petertam2383/grokbot-dash) adds:

- 1F Commons for working, waiting and error, rebuilt into eight themed work stations; a `station` field assigns a bot to one
- 2F Rest floor for idle and done, with hourly rotating activities
- 3F Machine room for local agents (`"local": true`), which stay put regardless of state
- Ambient animation that only runs on the visible floor and respects reduced motion
- `waiting_user` and `error` stay visible past the idle timeout

The channel name travels in the URL fragment, which the browser never sends to a server.
