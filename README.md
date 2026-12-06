# 短影音特效剪輯包（social-video-fx）

把店家拍好的影片丟給 AI，用講的就能剪成 **IG Reels（9:16）、FB（4:5）、YouTube（16:9）** 三個版本。
內建 **209 種特效**：轉場、調色、運鏡、畫面特效、字卡動畫、標註圖卡、音效，適合餐廳、醫美、小店。

> 這是一個給 AI 用的「技能包」（skill）。你不用會寫程式，裝進你的 AI 之後，用聊天的方式下指令就好。

## 示範影片

<img src="demo/demo_preview.gif" width="270" alt="IG Reels 示範：轉場、字卡、標註、音效、片尾">

同一份素材一次剪出三個版本（點連結可以播放或下載）：
[IG Reels 9:16](demo/demo_IG-Reels_9x16.mp4)｜[FB 4:5](demo/demo_FB_4x5.mp4)｜[YouTube 16:9](demo/demo_YouTube_16x9.mp4)

示範用了：圓形擴散、菱形、波浪、甩鏡、閃光轉場；暖色調色；推近、側移、心跳運鏡；重擊、蓋章字卡；紅框、箭頭、價格吊牌、愛心、美食卡、評分星星、地點圖釘、金幣雨標註；滋滋、咻、叮等音效。
（示範畫面是 Noto Emoji 圖案，背景音樂由程式合成；沒有旁白，字幕寫的是效果名稱。）

## 下載

依你用的 AI，點表格裡的連結就會直接下載對應的 zip（也可以到 [download 資料夾](download/) 找）：

| 你用的 AI | 下載這個 | 能不能真的剪出影片 | 安裝說明 |
|---|---|---|---|
| **Claude**（claude.ai 網頁／桌面版） | [social-video-fx_Claude.zip](https://github.com/ccchen0263-tech/social-video-fx-kit/raw/main/download/social-video-fx_Claude.zip) | ✅ 可以（已實測） | [安裝_Claude.md](docs/安裝_Claude.md) |
| **Hermes Agent**（裝在自己電腦） | [social-video-fx_Hermes.zip](https://github.com/ccchen0263-tech/social-video-fx-kit/raw/main/download/social-video-fx_Hermes.zip) | ✅ 可以（要先裝 FFmpeg） | [安裝_Hermes.md](docs/安裝_Hermes.md) |
| **ChatGPT** | [social-video-fx_ChatGPT.zip](https://github.com/ccchen0263-tech/social-video-fx-kit/raw/main/download/social-video-fx_ChatGPT.zip) | ⚠️ 不確定，請自己試 | [安裝_ChatGPT.md](docs/安裝_ChatGPT.md) |
| **Grok** | [social-video-fx_Grok.zip](https://github.com/ccchen0263-tech/social-video-fx-kit/raw/main/download/social-video-fx_Grok.zip) | ⚠️ 不確定，請自己試 | [安裝_Grok.md](docs/安裝_Grok.md) |

**直白說：** 剪片要靠 AI 能「執行程式＋使用 FFmpeg（免費影音處理工具）」。Claude 和 Hermes 我們實際用過可以；ChatGPT 和 Grok 的環境我們沒辦法保證，最壞的情況是它們只能幫你寫腳本、挑特效，實際剪片還是要交給 Claude 或 Hermes。歡迎試完回報。

## 需要另外安裝什麼？

剪片一定要有 **FFmpeg**（免費的影音處理工具）。其他工具都是選用，沒有也能剪。

| 你用的 AI | FFmpeg 要自己裝嗎 |
|---|---|
| Claude（網頁／桌面版） | **不用**，Claude 的雲端環境已內建 |
| Hermes（裝在自己電腦） | **要**，見下面安裝方式 |
| ChatGPT、Grok | 沒辦法自己裝；它們的環境有就能剪，沒有就只能做提案和腳本 |

**完整安裝教學（Windows／Mac 一步一步）：[docs/完整安裝教學.md](docs/完整安裝教學.md)**

**最省事：** 裝好技能後跟 AI 說「幫我做 social-video-fx 的首次設定，檢查缺什麼，一步一步帶我裝。」它會自己檢查、一項一項帶你裝。

**不確定有沒有裝好？** 裝好技能後跟 AI 說：「幫我跑 setup_check 檢查能不能剪片。」它會列出每一項是 [OK] 還是 [缺]，缺的話也會告訴你怎麼裝。

**自己電腦安裝 FFmpeg：**
- Windows：開始 → 搜尋「PowerShell」→ 打開，貼上 `winget install --id Gyan.FFmpeg -e` 按 Enter，裝完把 PowerShell 關掉重開。
- Mac：先裝 Homebrew（https://brew.sh ），再在「終端機」輸入 `brew install ffmpeg`。

**選用工具（想要才裝）：**
- 自動字幕：`pip install faster-whisper opencc-python-reimplemented`
- 下載參考影片：`pip install yt-dlp`
- 動態片尾卡：Node.js 22 以上（https://nodejs.org ）
- 付費配音：自己的 MiniMax API 金鑰
- 免費配音：`pip install edge-tts`（付費、免費擇一即可；都沒有也能自己錄音）

## 裝好之後怎麼用（全部用講的）

1. **給影片＋講主題**：「這支影片幫我剪成三個平台，主題是年節禮盒。」
2. **第一次用**，AI 會先問你的店名、地址、電話、品牌風格，建一份你自己的「風格檔」，之後每支片自動套用。
3. **選一組特效風格**：「用餐廳美食這組」。內建四組：
   - **餐廳美食**：暖色調、柔和轉場、印章字卡、自動配音效
   - **醫美診所**：乾淨白色調、低調轉場、不做誇張效果
   - **年輕活潑**：鮮豔、快節奏、綜藝字卡
   - **預設**：最單純，只有基本推近和字卡
4. **想改某一段，也用講的**：「價格那段加吊牌」「這裡用紅框圈起來」「片尾音效小聲一點」。
5. **想先討論再剪**：「先別剪，給我提案」。AI 會看完影片給你 2～3 個方向，你選了才開始剪。
6. **想先看特效長怎樣**：「先做特效預覽給我看」。AI 會做出每種效果的短片和一個網頁讓你挑。

## 旁白配音：付費版 vs 免費版

不一定要用哪一家，選你喜歡的聲音就好。AI 會先幫你檢查哪幾種能用，也可以每種生成同一句讓你試聽再決定。

| | 方式 | 花費 | 效果 |
|---|---|---|---|
| 💰 **付費版** | **MiniMax**（內建，最推薦） | 依 MiniMax 計費，要申請 API 金鑰 | 最像真人：語氣有起伏、有情緒，像主持人在講；還可以複製店家本人的聲音（要本人同意） |
| 💰 付費版 | 其他 AI 配音服務（例：ElevenLabs、各家配音網站） | 依該服務 | 依服務而定。在網站上做好 mp3 交給 AI，它會自動切句、對字幕 |
| 🆓 **免費版** | **微軟 Edge 線上語音**（edge-tts） | 免費，不用申請 | 台灣腔自然、咬字清楚，但語氣比較平穩，像導覽廣播；不能複製聲音。要連網 |
| 🆓 免費版 | 電腦內建語音 | 免費，不用連網 | 比較機械，適合先看剪輯節奏、內部試看 |
| 🎙️ 免費版 | **自己錄音** | 免費 | 最有真人感和店家個性。AI 會給你錄音稿，錄好一個檔傳回去，它會自動去雜音、切句、對字幕 |

**直白說明：**
- 免費的 Edge 語音是透過非官方的方式使用微軟的朗讀服務，**微軟可能隨時改規則或停用**，商業用途的授權也沒有明確說明。給客戶的正式影片，建議用付費版或自己錄音。
- Claude、ChatGPT 的雲端環境通常不能連外網，付費 MiniMax 和免費 Edge 語音都可能用不了。這時候請在配音網站做好 mp3 上傳，或自己錄。用 Hermes 等裝在自己電腦的 AI，就沒有這個限制。

## 授權與注意事項

- 程式碼：MIT 授權，可免費使用、修改、商用。
- 字型：Google Noto Sans／Serif CJK 精簡版（約 7,000 個常用繁體字），SIL Open Font License 1.1，可商用、可轉送。罕見字如果變成方框，到 Google Fonts 下載完整字型放進 `assets/fonts/`。
- 音效：20 種全部由程式合成，沒有版權問題。
- **背景音樂、客人臉孔、電視節目畫面不在授權範圍內**，請自己確認有權使用。醫美影片不放術前術後對比、見證、療效保證。
- 這個工具不會自動發布到任何平台。

## 資料夾內容

```
social-video-fx/
  SKILL.md              ← AI 讀的說明書
  scripts/              ← 剪片程式（video_build.py、fx_library.py…）
  references/           ← 特效清單、特效預設、腳本策略、範例
  assets/fonts/         ← 字幕字型
  assets/sfx/           ← 20 種音效
  assets/hyperframes/   ← 動態片尾卡範本
```
