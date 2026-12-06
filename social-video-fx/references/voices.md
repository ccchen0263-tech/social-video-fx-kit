# 旁白聲音對照表（第一次使用時填）

用 MiniMax API 時，跑 `python scripts/minimax_tts.py voices` 列出你帳號裡的聲音，把要用的 voice_id 填進來。
每個客戶可以指定一個固定聲音；三個平台建議用同一個聲音。

| 名稱 | 用在哪個客戶／什麼影片 | voice_id |
|---|---|---|
| （例）明亮女聲 | 餐廳類影片 | （待填） |
| （例）穩重男聲 | 醫美、知識類影片 | （待填，系統聲音可用 --system --find CEO 找） |

提醒：複製真人聲音一定要本人書面同意，旁白稿先給本人看。

## 免費聲音（edge-tts，`python scripts/free_tts.py voices` 可列出全部）
| 名稱 | 特色 |
|---|---|
| zh-TW-HsiaoChenNeural | 女聲，明亮自然（預設） |
| zh-TW-HsiaoYuNeural | 女聲，較年輕 |
| zh-TW-YunJheNeural | 男聲，穩重 |
