#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Relay — Grok Bot 產出的本機對接工具。

掃描 inbox-grok\ 中新到的報告檔,維護處理狀態,
產生 _digest.md 索引供 Devin/agent session 閱讀。

用法:
    python _relay.py                # 掃描新檔 + 更新 _digest.md
    python _relay.py --json         # 以 JSON 輸出待處理清單
    python _relay.py --mark FILE    # 把某檔標為已處理
    python _relay.py --unmark FILE  # 標回未處理
    python _relay.py --rescan       # 重新掃描全部檔案

檔名慣例: <Bot資料夾>/YYYY-MM-DD_主題.副檔名(bot 名由資料夾決定)
底線開頭(_)的檔案為 Relay 自產,不納入索引;agent-status/ 為本機推送產物,同樣不索引。
"""

import hashlib
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
GROK_HOME = Path(os.environ.get("GROKBOT_HOME") or Path.home() / "Grok")

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr and sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
    sys.stderr.reconfigure(encoding="utf-8")

# Drive = data, local = code: paths are fixed; this file must never live in the synced folder
INBOX_DIR = GROK_HOME / "inbox-grok"
OUTBOX_DIR = GROK_HOME / "outbox-grok"
STATE_FILE = INBOX_DIR / "_state.json"
DIGEST_FILE = INBOX_DIR / "_digest.md"

NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_([^_]+)_(.+)$")
PREVIEW_CHARS = 400
EXEC_EXTS = {".py", ".pyw", ".ps1", ".bat", ".cmd", ".vbs", ".exe", ".lnk"}


def sha1(path: Path) -> str:
    try:
        h = hashlib.sha1()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return ""  # 串流 placeholder(如 .gdoc)本機無實體內容


def parse_name(name: str):
    m = NAME_RE.match(Path(name).stem)
    if m:
        return m.group(1), m.group(2), m.group(3).replace("-", " ")
    return "", "unknown", Path(name).stem


def preview(path: Path) -> str:
    ext = path.suffix.lower()
    try:
        if ext in (".md", ".txt"):
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            picked = [l.strip() for l in lines if l.strip() and not l.strip().startswith("!")][:6]
            return " / ".join(picked)[:PREVIEW_CHARS]
        if ext == ".csv":
            lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
            rows = max(len([l for l in lines if l.strip()]) - 1, 0)
            head = lines[0].strip() if lines else ""
            return f"CSV {rows} 列;欄位: {head}"[:PREVIEW_CHARS]
        if ext == ".json":
            data = json.loads(path.read_text(encoding="utf-8-sig", errors="replace"))
            if isinstance(data, list):
                return f"JSON 陣列,{len(data)} 筆"
            if isinstance(data, dict):
                return f"JSON 物件;keys: {', '.join(list(data)[:10])}"
            return f"JSON {type(data).__name__}"
    except Exception as e:
        return f"(讀取失敗: {e})"
    return f"({ext or '無副檔名'},{path.stat().st_size} bytes)"


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"files": {}}


def save_state(state: dict):
    state["last_scan"] = datetime.now().isoformat(timespec="seconds")
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def iter_report_files():
    """Yield report files: root level + one level into bot folders.

    Skips `_`-prefixed files/dirs and `agent-status`(本機推送產物,非 bot 報告)。
    """
    for p in sorted(INBOX_DIR.iterdir()):
        if p.name.startswith("_") or p.name == "agent-status":
            continue
        if p.is_dir():
            for q in sorted(p.iterdir()):
                if q.is_file() and not q.name.startswith("_"):
                    yield q
        elif p.is_file():
            if p.suffix.lower() in (".cmd", ".log", ".py", ".json") and len(p.relative_to(INBOX_DIR).parts) == 1:
                continue  # root 層嘅本機工具/狀態檔,唔係 bot 報告
            yield p


def scan(state: dict, rescan: bool = False) -> list:
    new_files = []
    seen = set()
    for p in iter_report_files():
        rel = p.relative_to(INBOX_DIR).as_posix()
        seen.add(rel)
        if rescan and rel in state["files"]:
            del state["files"][rel]
        if rel in state["files"]:
            continue
        date, bot, topic = parse_name(p.name)
        parts = p.relative_to(INBOX_DIR).parts
        if len(parts) > 1:
            bot = parts[0]  # bot 資料夾為準,檔名唔使再帶 bot 名
        entry = {
            "file": rel,
            "date": date,
            "bot": bot,
            "topic": topic,
            "sha1": sha1(p),
            "discovered": datetime.now().isoformat(timespec="seconds"),
            "handled": False,
            "handled_at": "",
            "preview": preview(p),
        }
        state["files"][rel] = entry
        new_files.append(entry)
    for name in list(state["files"]):
        if name not in seen:
            state["files"][name]["missing"] = True
    return new_files


def outbox_status() -> list:
    """List outbox-grok/ requests: root = 待處理;_done/ = 已結案;_blocked/ = 被擋。

    兼容舊制:root 內 DONE_/BLOCKED_ 前綴檔仍按前綴計。
    """
    if not OUTBOX_DIR.exists():
        return []
    rows = []

    def add(p: Path, status: str, display: str):
        date, bot, topic = parse_name(
            p.name.replace("DONE_", "").replace("BLOCKED_", ""))
        rows.append({"status": status, "target": bot, "topic": topic,
                     "file": display})

    for p in sorted(OUTBOX_DIR.iterdir()):
        if p.name.startswith("_"):
            continue
        if p.is_dir():
            continue
        if p.name.startswith("DONE_"):
            add(p, "已結案", p.name)
        elif p.name.startswith("BLOCKED_"):
            add(p, "被擋", p.name)
        else:
            add(p, "待 Radar 處理", p.name)
    for sub, status in (("_done", "已結案"), ("_blocked", "被擋")):
        d = OUTBOX_DIR / sub
        if d.is_dir():
            for p in sorted(d.iterdir()):
                if p.is_file() and not p.name.startswith("_"):
                    add(p, status, f"{sub}/{p.name}")
    return rows


def executable_warnings() -> list:
    """Drive 唔應該有 code:inbox/outbox 任何層(連 `_` 前綴、agent-status)見到 executable 都出警告。

    每次由頭掃,唔入 state,所以標記已處理都唔會令警告消失;掃唔到嘅資料夾亦會講,唔當冇事。
    """
    warns = []

    def unreadable(e):
        warns.append(f"⚠️ executable 檢查未能讀取: `{e.filename}` — 此處未檢查")

    for root in (INBOX_DIR, OUTBOX_DIR):
        for d, dirs, names in os.walk(root, onerror=unreadable):
            dirs.sort()
            for n in sorted(names):
                if os.path.splitext(n.rstrip(" ."))[1].lower() in EXEC_EXTS:
                    rel = (Path(root.name) / Path(d, n).relative_to(root)).as_posix()
                    rel = rel.replace("`", "'")
                    warns.append(f"⚠️ 發現 executable: `{rel}` — Drive 唔應該有 code,請檢查(唔好執行)")
    return warns


def render_digest(state: dict, warns: list):
    files = sorted(state["files"].values(),
                   key=lambda e: (e["date"], e["file"]), reverse=True)
    pending = [e for e in files if not e.get("handled")]
    done = [e for e in files if e.get("handled")]

    out = [
        "# inbox-grok 對接索引(Relay)",
        "",
        f"最後掃描:{state.get('last_scan', '—')}",
        "",
    ]
    if warns:
        out += [f"## ⚠️ 安全警告({len(warns)})", ""] + [f"- {w}" for w in warns] + [""]
    out += [
        f"## 待處理({len(pending)})",
        "",
    ]
    if not pending:
        out.append("(無)")
    for e in pending:
        miss = " ⚠️檔案已不見" if e.get("missing") else ""
        out.append(f"- **{e['date'] or '無日期'} | {e['bot']} | {e['topic']}**{miss}")
        out.append(f"  - `{e['file']}`")
        out.append(f"  - {e['preview']}")
    obox = outbox_status()
    obox_pending = [r for r in obox if r["status"] != "已結案"]
    out += ["", f"## outbox 請求({len(obox_pending)} 筆未完)", ""]
    if not obox:
        out.append("(outbox-grok\\ 無請求檔)")
    else:
        for r in obox:
            out.append(f"- [{r['status']}] → {r['target']} | {r['topic']} — `{r['file']}`")
    out += ["", "## 已處理", ""]
    if not done:
        out.append("(無)")
    for e in done:
        out.append(f"- {e['date']} | {e['bot']} | {e['topic']} — `{e['file']}`(標記於 {e.get('handled_at', '?')})")
    out += [
        "",
        "---",
        "收件:agent 讀待處理項 → 開檔案 → 轉入 pm-loop intake / ideas / 直接執行 → ",
        r"`python tools/_relay.py --mark <檔名>` 標記已處理。",
        "寄件:請求檔放 outbox-grok\\ root,檔名 `YYYY-MM-DD_目標bot_主題.md`,",
        "模板 `_request-template.md`;Radar 巡檢處理後搬入 `_done/` 或 `_blocked/`。",
    ]
    DIGEST_FILE.write_text("\n".join(out) + "\n", encoding="utf-8")


def set_handled(state: dict, name: str, handled: bool):
    if name not in state["files"]:
        # 允許用部分檔名匹配
        cands = [k for k in state["files"] if name in k]
        if len(cands) == 1:
            name = cands[0]
        else:
            print(f"找不到:{name}(候選:{cands or '無'})")
            return
    state["files"][name]["handled"] = handled
    state["files"][name]["handled_at"] = datetime.now().isoformat(timespec="seconds") if handled else ""
    print(f"{'已標記處理' if handled else '已標回未處理'}:{name}")


def main():
    args = sys.argv[1:]
    state = load_state()

    new = scan(state, rescan="--rescan" in args)
    if "--mark" in args:
        set_handled(state, args[args.index("--mark") + 1], True)
    if "--unmark" in args:
        set_handled(state, args[args.index("--unmark") + 1], False)

    save_state(state)
    warns = executable_warnings()
    render_digest(state, warns)
    for w in warns:
        print(w, file=sys.stderr)  # stderr:唔會整壞 --json 輸出

    pending = [e for e in state["files"].values() if not e.get("handled")]
    if "--json" in args:
        print(json.dumps(pending, ensure_ascii=False, indent=2))
        return

    print(f"掃描完成:新檔 {len(new)},待處理 {len(pending)},索引 → {DIGEST_FILE.name}")
    for e in new:
        print(f"  + {e['date']} | {e['bot']} | {e['file']}")


if __name__ == "__main__":
    main()
