#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
push_agent_status — 把本機 Claude Code / Codex session 狀態推成檔案。

掃描 ~/.claude/projects + ~/.codex/sessions 的 JSONL session 檔,
推斷四種狀態(執行中/完成/報錯/需要批准),寫進
inbox-grok\agent-status\ 給 Drive 同步 → Sentry(Grok Bot)讀取。

用法:
    python _push_agent_status.py              # 掃一次寫檔
    python _push_agent_status.py --loop 300   # 每 5 分鐘重掃(背景跑)
    python _push_agent_status.py --loop 300 --post
        # 同上,外加把聚合狀態 POST 進 ntfy 頻道(dashboard 上牆 +
        # Sentry 免 Drive 讀取;只推工具級聚合數,不推任務標題)
    python _push_agent_status.py --days 3     # 只看近 3 天有動靜的 session
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
GROK_HOME = Path(os.environ.get("GROKBOT_HOME") or Path.home() / "Grok")

# 原則:Drive = 數據,本機 = code。本檔只在本機;只有輸出寫上 Drive。
DATA_DIR = GROK_HOME / "inbox-grok"

if sys.stdout is None:  # pythonw(開機自啟動)沒有 stdout → 寫 log
    sys.stdout = sys.stderr = open(DATA_DIR / "_push_agent_status.log",
                                   "a", encoding="utf-8", buffering=1)
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")

HOME = Path.home()
CLAUDE_DIR = HOME / ".claude" / "projects"
CODEX_DIR = HOME / ".codex" / "sessions"
OUT_DIR = DATA_DIR / "agent-status"

TAIL_BYTES = 262_144      # 只讀檔尾 256KB 判斷狀態
HEAD_LINES = 300          # 標題只看前 300 行
FRESH_MIN = 30            # mtime 30 分鐘內算「有動靜」
PAUSED_MIN = 240          # 中途停住超過 4 小時 = 已擱置,不再當「等你」

# Claude: 這些是雜訊事件,不是「最後實質動作」
CLAUDE_NOISE = {
    "api-request", "api-request-blob", "attachment", "atis-latch",
    "last-prompt", "mode", "session-owner", "permission-mode",
    "file-history-delta", "data-flow-records", "queue-operation",
    "ai-title", "summary",
}


def ago(ts: float) -> str:
    m = int((time.time() - ts) // 60)
    if m < 60:
        return f"{m} 分鐘前"
    if m < 1440:
        return f"{m // 60} 小時前"
    return f"{m // 1440} 天前"


def clean_title(text: str) -> str:
    """剝掉注入段落,取真人第一句。"""
    lines = text.splitlines()
    skip_prefixes = ("#", "<system-reminder", "<local-command",
                     "<command-", "<environment_context", "<user_instructions",
                     "This session is being continued",
                     "The user started this conversation", "Caveat:",
                     "These instructions are for AI assistants",
                     "Respond to Master", "- Venv:", "<AGENTS")
    picked = []
    skipping_inject = False
    for l in lines:
        s = l.strip()
        if not s:
            continue
        if s.startswith(skip_prefixes) or s.startswith("<"):
            skipping_inject = True
            continue
        picked.append(s)
        if len(" ".join(picked)) > 90:
            break
    title = " ".join(picked).strip()
    if title.startswith("你:") or title.startswith("你："):
        title = title[2:].strip()
    return (title[:90] + "…") if len(title) > 90 else (title or "無標題")


def iter_jsonl(path: Path, tail: bool):
    data = path.read_bytes()
    if tail and len(data) > TAIL_BYTES:
        data = data[-TAIL_BYTES:]
        data = data[data.find(b"\n") + 1:]  # 對齊行首
    for raw in data.splitlines():
        try:
            yield json.loads(raw)
        except Exception:
            continue


def _claude_user_text(d: dict) -> tuple:
    """回傳 (是否 tool_result, 文字)。"""
    msg = d.get("message", {})
    c = msg.get("content")
    is_tool = isinstance(c, list) and any(
        isinstance(x, dict) and x.get("type") == "tool_result" for x in c)
    if isinstance(c, str):
        text = c
    elif isinstance(c, list):
        text = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
    else:
        text = ""
    return is_tool, text


MIN_TITLE_LEN = 15  # 「繼續」「ok」這類不算實質任務標題


def claude_session(path: Path) -> dict:
    title = "無標題"
    last_kind, last_err, last_ts = None, False, ""

    # 檔尾一過:狀態 + 最後一條實質 user 訊息當標題
    for d in iter_jsonl(path, tail=True):
        t = d.get("type")
        if t in CLAUDE_NOISE:
            continue
        if t == "user" and not d.get("isSidechain"):
            is_tool, text = _claude_user_text(d)
            if "<local-command-stdout>" in text:
                continue
            if is_tool:
                last_kind = "tool_result"
            else:
                last_kind = "user"
                cand = clean_title(text)
                if cand != "無標題" and len(cand) > MIN_TITLE_LEN:
                    title = cand
            last_ts = d.get("timestamp", last_ts)
        elif t == "assistant":
            last_kind = "assistant"
            last_ts = d.get("timestamp", last_ts)
        elif t == "system" and str(d.get("level", "")).lower() == "error":
            last_err = True

    # 檔尾找不到標題 → 前段第一條真人訊息
    if title == "無標題":
        for i, d in enumerate(iter_jsonl(path, tail=False)):
            if i > HEAD_LINES:
                break
            if d.get("type") == "user" and not d.get("isSidechain"):
                is_tool, text = _claude_user_text(d)
                if is_tool:
                    continue
                cand = clean_title(text)
                if cand != "無標題":
                    title = cand
                    break

    mtime = path.stat().st_mtime
    age_min = (time.time() - mtime) / 60
    fresh = age_min < FRESH_MIN
    if last_err:
        status = "error"
    elif last_kind in ("user", "tool_result"):
        status = "running" if fresh else ("waiting" if age_min < PAUSED_MIN else "paused")
    elif last_kind == "assistant":
        status = "done"
    else:
        status = "idle"
    return {
        "agent": "claude", "title": title,
        "project": path.parent.name.replace(f"C--Users-{Path.home().name}-", "").replace("-", "/") or path.parent.name,
        "status": status, "updated": ago(mtime), "updated_ts": mtime,
        "file": path.name,
    }


def codex_session(path: Path) -> dict:
    title, project = "無標題", ""
    last_evt, last_ts = None, ""
    pending_approval = False
    for d in iter_jsonl(path, tail=False):
        t = d.get("type")
        p = d.get("payload", {})
        if t == "response_item":
            pt = p.get("type")
            if pt == "message" and p.get("role") == "user":
                text = " ".join(x.get("text", "") for x in p.get("content", [])
                                if isinstance(x, dict))
                cand = clean_title(text)
                if cand != "無標題" and len(cand) > MIN_TITLE_LEN:
                    title = cand
            last_evt = pt or last_evt
        elif t == "event_msg":
            et = p.get("type")
            last_evt = et
            if et in ("exec_approval_request", "apply_patch_approval_request"):
                pending_approval = True
            elif et in ("task_complete",):
                pending_approval = False
            elif et in ("turn_aborted", "error"):
                last_evt = "error"
        elif t == "turn_context" and not project:
            project = p.get("cwd", "")
        last_ts = d.get("timestamp", last_ts)

    mtime = path.stat().st_mtime
    age_min = (time.time() - mtime) / 60
    fresh = age_min < FRESH_MIN
    stale_wait = "waiting" if age_min < PAUSED_MIN else "paused"
    if pending_approval:
        status = stale_wait
    elif last_evt == "error":
        status = "error"
    elif last_evt in ("task_complete", "task_started") and last_evt == "task_complete":
        status = "done"
    elif fresh:
        status = "running"
    else:
        status = stale_wait if last_evt not in ("task_complete",) else "done"
    return {
        "agent": "codex", "title": title,
        "project": project.replace("\\", "/").split("/")[-1] or "codex",
        "status": status, "updated": ago(mtime), "updated_ts": mtime,
        "file": path.name,
    }


def scan(days: int) -> list:
    cutoff = time.time() - days * 86400
    out = []
    if CLAUDE_DIR.exists():
        for p in CLAUDE_DIR.glob("*/*.jsonl"):
            try:
                if p.stat().st_mtime > cutoff:
                    out.append(claude_session(p))
            except Exception:
                continue
    if CODEX_DIR.exists():
        for p in CODEX_DIR.rglob("*.jsonl"):
            try:
                if p.stat().st_mtime > cutoff:
                    out.append(codex_session(p))
            except Exception:
                continue
    out.sort(key=lambda e: e["updated_ts"], reverse=True)
    return out


ICON = {"running": "🔵", "done": "✅", "error": "🔴", "waiting": "🟡",
        "paused": "⏸️", "idle": "⚪"}
LABEL = {"running": "執行中", "done": "完成", "error": "報錯",
         "waiting": "需要批准/中斷", "paused": "擱置超過4小時", "idle": "閒置"}


# ---------- ntfy 頻道推送(路線 B:免 Drive,Sentry 直接讀頻道) ----------

# 頻道名 = 密碼:只放本機檔,不可寫進本檔或任何會同步上 Drive 的檔案
CHANNEL_FILE = Path(os.environ.get("GROKBOT_CHANNEL_FILE") or HOME / ".grokbot-channel")


def safe_err(e) -> str:
    """log 會同步上 Drive:訊息內若夾帶頻道名,先遮掉。"""
    msg = f"{type(e).__name__}: {e}"
    try:
        topic = CHANNEL_FILE.read_text(encoding="utf-8-sig").strip()
    except OSError:
        topic = ""
    return msg.replace(topic, "<channel>") if topic else msg


def ntfy_url() -> str:
    """每次推送重新讀檔,換頻道不用重啟。錯誤訊息不含頻道名。"""
    try:
        topic = CHANNEL_FILE.read_text(encoding="utf-8-sig").strip()
    except OSError:
        raise RuntimeError("讀不到本機頻道檔 ~/.grokbot-channel") from None
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,64}", topic):
        raise RuntimeError("本機頻道檔內容格式不符")
    return f"https://ntfy.sh/{topic}"


NTFY_STATE = OUT_DIR / "_ntfy_state.json"
REPOST_SEC = 1800            # 狀態不變也每 30 分鐘重推一次(存活信號)
TOOL_BOT = {"claude": "Claude-Code", "codex": "Codex"}
STATUS_RANK = {"error": 0, "waiting": 1, "running": 2, "done": 3, "paused": 4, "idle": 5}
STATUS_MAP = {"error": "error", "waiting": "waiting_user", "running": "working",
              "done": "done", "paused": "idle", "idle": "idle"}


def tool_lines(sessions: list) -> dict:
    """每個本機工具聚合成一行 {bot,status,step}(step 純 ASCII、不含任務標題)。"""
    out = {}
    for tool, bot in TOOL_BOT.items():
        ss = [s for s in sessions if s["agent"] == tool]
        if not ss:
            continue
        counts = {k: sum(1 for s in ss if s["status"] == k) for k in STATUS_RANK}
        present = [k for k, v in counts.items() if v]
        worst = min(present, key=lambda k: STATUS_RANK[k])
        step = " · ".join(f"{counts[k]} {k}" for k in present) + f" ({len(ss)} sessions)"
        out[tool] = {"bot": bot, "status": STATUS_MAP[worst], "step": step[:80], "local": True}
    return out


def post_ntfy(lines: dict):
    """變化才推;無變化時靠 REPOST_SEC 心跳。記住上次推送特徵到 _ntfy_state.json。"""
    try:
        last = json.loads(NTFY_STATE.read_text(encoding="utf-8"))
    except Exception:
        last = {}
    now = time.time()
    posted = 0
    for tool, payload in lines.items():
        sig = f"{payload['status']}|{payload['step']}|{payload.get('local')}"
        prev = last.get(tool, {})
        if prev.get("sig") == sig and now - prev.get("ts", 0) < REPOST_SEC:
            continue
        try:
            req = urllib.request.Request(
                ntfy_url(), data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "text/plain; charset=utf-8"})
            resp = json.loads(urllib.request.urlopen(req, timeout=10).read())
            if not resp.get("id"):
                raise RuntimeError("no id in response")
            last[tool] = {"sig": sig, "ts": now}
            posted += 1
        except Exception as e:
            print(f"  [ntfy] {tool} 推送失敗:{safe_err(e)}")
    try:
        OUT_DIR.mkdir(exist_ok=True)
        NTFY_STATE.write_text(json.dumps(last), encoding="utf-8")
    except Exception:
        pass
    return posted


def write_out(sessions: list):
    OUT_DIR.mkdir(exist_ok=True)
    now = datetime.now(timezone.utc).astimezone()
    counts = {k: sum(1 for s in sessions if s["status"] == k) for k in ICON}
    payload = {
        "generated_at": now.isoformat(timespec="seconds"),
        "counts": counts,
        "sessions": [{k: v for k, v in s.items() if k != "updated_ts"}
                     for s in sessions],
    }
    (OUT_DIR / "status.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# Agent 狀態(status.json 的人讀版)",
        "",
        f"產生:{now.strftime('%Y-%m-%d %H:%M:%S %z')}",
        "",
        " | ".join(f"{ICON[k]}{LABEL[k]} {v}" for k, v in counts.items() if v),
        "",
        "| 狀態 | Agent | 專案 | 任務 | 更新 |",
        "|---|---|---|---|---|",
    ]
    for s in sessions:
        lines.append(
            f"| {ICON[s['status']]} {LABEL[s['status']]} | {s['agent']} "
            f"| {s['project']} | {s['title'].replace('|', '/')} | {s['updated']} |")
    lines += ["", "給讀檔的 bot:狀態六種 running/done/error/waiting/paused/idle;",
              "paused=中途停住超過4小時,視為擱置不需通知;",
              "通知條件照你的既定規則(完成/報錯/需要批准才報)。"]
    (OUT_DIR / "status.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--loop", type=int, default=0,
                    help="每 N 秒重掃;0 = 只跑一次")
    ap.add_argument("--post", action="store_true",
                    help="聚合狀態 POST 進 ntfy 頻道(變化才推)")
    args = ap.parse_args()

    while True:
        try:
            sessions = scan(args.days)
            counts = write_out(sessions)
            summary = " ".join(f"{ICON[k]}{v}" for k, v in counts.items() if v)
            line = f"[{datetime.now():%H:%M:%S}] {len(sessions)} sessions → {summary or '無活動'}"
            if args.post:
                n = post_ntfy(tool_lines(sessions))
                line += f" · ntfy +{n}"
            print(line)
        except Exception as e:  # Drive 斷線之類:常駐模式下輪再試
            if not args.loop:
                raise
            try:
                print(f"[{datetime.now():%H:%M:%S}] 本輪失敗:{safe_err(e)}")
            except Exception:
                pass
        if not args.loop:
            break
        time.sleep(args.loop)


if __name__ == "__main__":
    main()
