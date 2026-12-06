"""Login launcher for _push_agent_status.py (HKCU Run: GrokAgentStatus).

Rule: Drive = data, local = code. Only the script next to this file is ever executed; nothing is imported or run
from the synced folder. The data folder is on Google Drive (G:), which is not mounted yet at login, so this waits
up to 30 min for it. Single instance.
"""
import ctypes
import runpy
import sys
import time
import os
from pathlib import Path
GROK_HOME = Path(os.environ.get("GROKBOT_HOME") or Path.home() / "Grok")

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "_push_agent_status.py"
DATA_DIR = GROK_HOME / "inbox-grok"

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
mutex = k32.CreateMutexW(None, False, "Local\\GrokAgentStatusPusher")
if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
    sys.exit(0)

for _ in range(360):
    if DATA_DIR.is_dir():
        break
    time.sleep(5)
else:
    sys.exit(1)

sys.argv = [str(SCRIPT), "--loop", "300", "--post"]
runpy.run_path(str(SCRIPT), run_name="__main__")
