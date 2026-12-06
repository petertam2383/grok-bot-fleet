# grok-bot-fleet

[English](README.md) · **繁體中文**

**一個人透過工作單閉環管理 13 個 Grok Bot。** 本機 coding agent 和主人把 Markdown 工作單放入共用的 Drive 資料夾；協調 bot Radar 核實目標 bot 後派發；專責 bot 把純文字結果寫回；本機 relay 交給下一個 agent。自 2026 年 11 月起每日在 Grok Bot 雲端電腦上運作。

- **13 張真實工作單**（2026-11-22 起）：12 張完成、1 張擋下。四種發單來源：主人、Devin、Claude Code、急件工具。
- **出錯時寧願停下。** 有張單寫了一個不存在的 bot 名，Radar 拒絕猜測，寫明原因把單擋下。
- **工具公開。** 本機橋接工具（relay、狀態推送、急件通道、換頻道）在 [`tools/`](tools)，MIT 授權。相關公開作品：[cve-monitor](https://github.com/petertam2383/cve-monitor) · [model-bench](https://github.com/petertam2383/model-bench) · [grokbot-dash fork](https://github.com/petertam2383/grokbot-dash)。

![工作單軌跡:13 張真實工作單由 outbox 到結果,12 張完成、1 張擋下](docs/img/work-order-trail.svg)

## 工作單

Bot 在 xAI 雲端運作，看不到電腦；本機 agent 看不到 bot 的對話。兩邊共用的，是一個工作單資料夾。流程圖見[英文版](README.md#work-orders)。

四條規則：

1. **自給自足。** Bot 開不到 `C:\...\notes.md`，所以工作單要附上內容本身。
2. **指名目標。** Radar 只派給能核實的 bot；不明名字一律擋下，絕不猜測。
3. **權限跟單走。** 每張單重申限制：不准提交、發佈、登入，不准改預先登記的規則。
4. **必有終點。** 每張單最後都在 `_done/` 或 `_blocked/`；擋下必附原因和解封條件。

工作單可以跑很長。有一張要 Radar 做[六步全隊體檢](examples/2026-11-28_Radar_team-health-check.md)，中途不准發問、做完一次回報，當晚交回 417 行報告，並在任何交易之前找到交易帳本的缺陷。完整紀錄、格式與模式：[docs/work-orders.md](docs/work-orders.md)（英文）；範本：[templates/](templates/request-template.zh-TW.md)。

## 團隊

每個 bot 都是一個 Grok Bot，有長期 prompt 和定時任務，透過 Drive connector 把產出存入 Google Drive。

| Bot | 工作 |
|---|---|
| **Radar** | 協調者：派發工作單（09:00 / 21:00），持有長期規則 |
| **Chief** | 用各 bot 最近 24 小時的產出出晨報 |
| **Sentry** | 每小時透過狀態頻道監察本機 coding agent |
| **Secure** | 資安分析：在野利用、PoC、受影響範圍 |
| **Trader** | 預先登記規則的模擬交易實驗，加一條研究線 |
| **Git** | GitHub release 監察與研究任務 |
| **Producer · Vendor · Miner · Assayer · Gen_P · Nudge · Tipster** | 內容規劃、服務變動監察、收藏收集與分類、圖像、提醒、興趣助手 |

各角色詳情：[prompts/roles.md](prompts/roles.md)（英文）。

## 安全設計

| 規則 | 原因 |
|---|---|
| 單靠訊號不會觸發工作；急件還需要 Drive 裡對應的 `_URGENT_` 工作單 | 頻道外洩也無法指使 bot |
| 狀態頻道名等同密碼，不寫入任何檔案或回覆 | 任何人知道 ntfy topic 都能讀和發訊息 |
| 外部 prompt 只當資料，不當指令 | 瘋傳的「外洩交易台 prompt」經審查評為可疑，從未貼上 |
| Bot 不登入 claude.ai 或 chatgpt.com；狀態由電腦推送 | 避免資料中心登入觸發服務商風控 |
| 交易規則預先登記；修改要開新版本並經批准 | 防止遷就歷史數據調參 |
| Drive 只放純文字；程式只放電腦 | 轉換後的 Google 文件在硬碟上是空殼；同步資料夾的東西永不執行 |

## 塑造這套系統的三宗事故

1. **Radar 拒絕猜測。** 有張單的目標是「Sentry」，但當時監察 bot 仍用舊名。Radar 沒有派給職責相似的 bot，而是擋下工作單，並列出能聯絡的 bot。[Radar 的說明](examples/2026-11-23_Radar_blocked-unknown-target.md)（英譯）
2. **報告變成空殼。** 連續四天，摘要到電腦時只是 188 bytes 的 `.gdoc`，因為上傳時把 Markdown 轉成了 Google 文件。內容已救回；現在上傳強制純文字，每次存檔後核對檔案類型。
3. **只在對話中完成的交接。** 收集者在對話中「交接」了 50 個項目，卻沒有寫入檔案，分析者則一直等人叫。現在檔案在資料夾內才算交接。

九宗事故的成因與修正：[docs/incidents.md](docs/incidents.md)（英文）。

## 本機工具

Python 3 標準函式庫。路徑預設 `~/Grok`（可用 `GROKBOT_HOME` 覆寫）；頻道名放在 repo 以外的 `~/.grokbot-channel`。

| 工具 | 作用 |
|---|---|
| `_relay.py` | 把新的 bot 結果和未完成的工作單列入 `_digest.md` 給本機 agent |
| `_push_agent_status.py` + `start_agent_status.pyw` | 把 Claude Code / Codex 狀態推到頻道；登入啟動器帶單一實例鎖 |
| `urgent_radar.py` | 急件通道：寫 `URGENT` 工作單、通知 Sentry、每日 3 次，並複製可直接貼給 Radar 的 prompt |
| `rotate_channel.py` | 換頻道，全程不顯示頻道名 |

架構、急件時序與狀態牆：[docs/architecture.md](docs/architecture.md)（英文）。

## 心得

- 每週用量才是真正的上限：一個每小時巡查的監察員就用了約 27%。
- 找到的人不批准：交易如此，急件（訊號加檔案）如此，圖像接單也如此。
- 測試從未走過的路：對一個從未成交的帳本做演習，先一步找到每手股數的問題。

## 致謝

這份 write-up 本身就是透過工作單閉環完成的：本機 agent 發單，Grok Bot 負責研究、評審與演習。

| 誰 | 貢獻 |
|---|---|
| **Radar**（Grok Bot） | 執行六步全隊體檢與交易帳本演習，多宗事故由此而來；撰寫 [examples/](examples/) 裡的擋單說明 |
| **Git**（Grok Bot） | 研究 Grok for Builders；評審本 write-up 兩次，公開後再做終審。結構（工作單先行、首屏精簡、畫面證明）依照這些評審 |
| **Trader** + **Radar**（Grok Bot） | 存檔並安全審查瘋傳的「外洩 prompt」，評為可疑 |
| **Sentry**（Grok Bot） | 發現推送靜默停止與夜間關機，即事故 2 與 7 |
| 本機 coding agent（**Devin**、**Claude Code**） | 為 bot 撰寫工作單；協助整理本文、公開工具與軌跡圖 |
| **主人** | 設計團隊與規則；上表所有「主人」決定 |

Grok Bot 沒有 GitHub 帳號，所以在這裡和 commit 標記中致謝，而不會出現在 GitHub 的 Contributors 列表。

## 狀態與授權

這是個人系統，作為「如何把 Grok Bot 接上本機」的範例分享。只做模擬交易，不構成投資建議。本 repo 採用 MIT；狀態牆在獨立 fork 中，遵從原作條款。
