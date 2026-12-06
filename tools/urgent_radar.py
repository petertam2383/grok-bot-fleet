"""急件通道:寫一張 URGENT 單入 outbox-grok,再向狀態頻道發訊號,
Sentry 每小時巡查見到就即刻叫 Radar 處理。每日(台北時間)最多 3 次。

用法:
  python urgent_radar.py "主題" "任務內容(可多行)"
  python urgent_radar.py "主題" --file 任務.md
  python urgent_radar.py --status            # 今日用咗幾次
  加 --dry-run:只寫單唔發訊號、唔計次數
"""
import argparse, json, os, re, sys, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
GROK_HOME = Path(os.environ.get("GROKBOT_HOME") or Path.home() / "Grok")

DAILY_CAP = 3
TZ = timezone(timedelta(hours=8))
HERE = Path(__file__).resolve().parent
STATE = HERE / "_urgent_state.json"
OUTBOX = Path(os.environ.get("GROKBOT_OUTBOX") or GROK_HOME / "outbox-grok")
CHANNEL_FILE = Path(os.environ.get("GROKBOT_CHANNEL_FILE") or Path.home() / ".grokbot-channel")


def channel_url() -> str:
    topic = CHANNEL_FILE.read_text(encoding="utf-8-sig").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,64}", topic):
        sys.exit("頻道檔格式唔啱(唔會顯示內容)")
    return f"https://ntfy.sh/{topic}"


def load_state(today: str) -> dict:
    try:
        st = json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        st = {}
    return st if st.get("date") == today else {"date": today, "used": []}


def show_paste_prompt(name: str):
    prompt = (f"Radar,急件:即刻去 outbox-grok/ root 讀「{name}」,照單執行(或即時派發俾單入面寫嘅目標 bot),"
              f"唔使等 09:00/21:00 巡檢。做完搬去 _done/(受阻就搬 _blocked/ 兼留說明),"
              f"3 行內回我:做咗咩、結果喺邊、有冇要我決定嘅嘢。")
    try:
        import subprocess
        subprocess.run("clip", input=prompt.encode("utf-16-le"), check=True)
        copied = "(已複製到剪貼簿)"
    except Exception:
        copied = ""
    print()
    print(f"如需立即執行,請即時將以下 prompt 貼俾 Radar{copied}:")
    print("-" * 60)
    print(prompt)
    print("-" * 60)
    print("備註:即時貼俾 Radar 會多用少少每週額度(weekly limits);唔貼就等 Sentry 每小時巡查轉交。")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("topic", nargs="?")
    ap.add_argument("body", nargs="?")
    ap.add_argument("--file")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    now = datetime.now(TZ)
    today = now.strftime("%Y-%m-%d")
    st = load_state(today)
    if a.status:
        print(f"{today}:已用 {len(st['used'])}/{DAILY_CAP}")
        for u in st["used"]:
            print(f"  {u['time']}  {u['file']}")
        return
    if not a.topic or not (a.body or a.file):
        ap.error("要俾主題同任務內容(或 --file)")
    if len(st["used"]) >= DAILY_CAP and not a.dry_run:
        sys.exit(f"今日急件已用盡 {DAILY_CAP}/{DAILY_CAP}。請改用普通 outbox(Radar 09:00/21:00 巡),或者直接喺 Grok 搵 Radar。")

    body = Path(a.file).read_text(encoding="utf-8") if a.file else a.body
    slug = re.sub(r'[\/:*?"<>|\s]+', "-", a.topic).strip("-")[:40]
    seq = len(st["used"]) + 1
    name = f"{today}_Radar_URGENT_{slug}.md"
    path = OUTBOX / name
    if path.exists():
        sys.exit(f"已有同名急件:{name}")
    path.write_text(
        f"# 急件:{a.topic}\n\n"
        f"- 目標 bot:Radar\n- 優先級:急件通道(今日第 {seq}/{DAILY_CAP} 次)\n"
        f"- 來源:使用者(經本機 urgent_radar.py)\n- 發出時間:{now:%Y-%m-%d %H:%M}(台北)\n"
        f"- 回覆位置:inbox-grok/Radar/(預設)\n\n## 任務\n\n{body.strip()}\n",
        encoding="utf-8")
    print(f"已寫單:{name}")
    show_paste_prompt(name)

    if a.dry_run:
        print("dry-run:冇發訊號、冇計次數")
        return
    payload = {"bot": "Devin", "status": "working",
               "step": f"URGENT {seq}/{DAILY_CAP} → Radar: {name}"[:80], "local": True}
    req = urllib.request.Request(channel_url(), data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "text/plain; charset=utf-8"})
    try:
        resp = json.loads(urllib.request.urlopen(req, timeout=10).read())
        if not resp.get("id"):
            raise RuntimeError("回應冇 id")
    except Exception as e:
        sys.exit(f"單已寫入,但訊號發唔出({type(e).__name__});Radar 下次定時巡檢仍會見到。今日次數未扣。")
    st["used"].append({"time": f"{now:%H:%M}", "file": name})
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"已發訊號(今日 {seq}/{DAILY_CAP})。Sentry 下次每小時巡查會叫 Radar 處理。")


if __name__ == "__main__":
    main()
