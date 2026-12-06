"""換狀態頻道(頻道名外洩時用)。全程唔喺螢幕顯示新舊頻道名。

用法:
  python rotate_channel.py              # 換新頻道 + 將交俾 Sentry 嘅 prompt 複製到剪貼簿
  python rotate_channel.py --dash-url   # 將狀態牆網址(帶新頻道)複製到剪貼簿
  python rotate_channel.py --rollback   # 還原上一個頻道(未確認成功前可用)
  python rotate_channel.py --forget-old # Sentry 確認成功後,刪走舊頻道備份
"""
import argparse, os, re, secrets, subprocess, sys
from pathlib import Path
GROK_HOME = Path(os.environ.get("GROKBOT_HOME") or Path.home() / "Grok")

CH = Path(os.environ.get("GROKBOT_CHANNEL_FILE") or Path.home() / ".grokbot-channel")
OLD = CH.with_name(CH.name + ".old")
NTFY_STATE = Path(os.environ.get("GROKBOT_NTFY_STATE") or GROK_HOME / "inbox-grok" / "agent-status" / "_ntfy_state.json")
VALID = re.compile(r"[A-Za-z0-9_-]{6,64}")


def clip(text: str):
    subprocess.run("clip", input=text.encode("utf-16-le"), check=True)


def read(p: Path) -> str:
    t = p.read_text(encoding="utf-8-sig").strip()
    if not VALID.fullmatch(t):
        sys.exit(f"{p.name} 格式唔啱(唔顯示內容)")
    return t


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--dash-url", action="store_true")
    g.add_argument("--rollback", action="store_true")
    g.add_argument("--forget-old", action="store_true")
    a = ap.parse_args()

    if a.dash_url:
        clip(f"http://127.0.0.1:8787/#{read(CH)}")
        print("狀態牆網址已複製到剪貼簿。開 dashboard server 後貼入瀏覽器。")
        return
    if a.rollback:
        if not OLD.exists():
            sys.exit("冇舊頻道備份,還原唔到")
        CH.write_text(read(OLD), encoding="utf-8")
        print("已還原上一個頻道。記得同 Sentry 講改返讀舊頻道。")
        return
    if a.forget_old:
        if OLD.exists():
            OLD.unlink()
        print("已刪走舊頻道備份。")
        return

    old = read(CH)
    new = "gbw-" + secrets.token_urlsafe(24)
    assert VALID.fullmatch(new) and new != old
    OLD.write_text(old, encoding="utf-8")
    CH.write_text(new, encoding="utf-8")
    try:
        NTFY_STATE.unlink()          # 清咗去重狀態,推送 loop 下一輪(5 分鐘內)即刻喺新頻道報到
    except FileNotFoundError:
        pass
    clip(f"Sentry,舊狀態頻道名已經外洩,作廢。新狀態頻道名:{new}\n"
         "請記住:由而家起改讀呢個新頻道,舊頻道即刻停用。每小時巡查、每晚總結、急件通道規則全部照舊,只係換頻道。"
         "頻道名等同密碼:唔准寫入任何檔案、報告、回覆,亦唔准轉述俾其他 bot。"
         "本機推送 5 分鐘內會喺新頻道出現。設好之後讀一次,3 行內回我:讀唔讀到、Claude-Code / Codex 最新狀態、急件通道係咪仍然生效(唔准覆述頻道名)。")
    print("已換新頻道(唔顯示名)。舊頻道備份喺 .grokbot-channel.old。")
    print("下一步:")
    print("  1. 去 Sentry 私人對話 Ctrl+V 送出(交新頻道名嘅 prompt 已喺剪貼簿)")
    print("  2. 等 Sentry 回覆讀到 Claude-Code / Codex → 執行 --forget-old 刪舊備份")
    print("  3. 用狀態牆嘅話:執行 --dash-url,將新網址貼入瀏覽器")
    print("  出問題:執行 --rollback 還原")


if __name__ == "__main__":
    main()
