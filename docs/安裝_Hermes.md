# 在 Hermes Agent 安裝（裝在自己電腦）

**能不能剪：✅ 可以**，但電腦要先裝好 FFmpeg。這個版本可以直接用 MiniMax API 做 AI 配音。

## 步驟（Windows）
1. 下載 [social-video-fx_Hermes.zip](https://github.com/ccchen0263-tech/social-video-fx-kit/raw/main/download/social-video-fx_Hermes.zip)，按右鍵 →「解壓縮全部」。
2. 把解出來的 `social-video-fx` 資料夾，整個放到 Hermes 的 skills 資料夾裡（通常是 `C:\Users\你的使用者名稱\.hermes\skills\`；不確定位置的話，直接問 Hermes：「我的 skills 資料夾在哪？」）。
3. 安裝 FFmpeg：按開始 → 搜尋「PowerShell」→ 打開，貼上下面這行按 Enter：
   ```
   winget install --id Gyan.FFmpeg -e
   ```
   裝完把 PowerShell 關掉重開。
4. 跟 Hermes 說：「幫我跑 social-video-fx 的 setup_check 檢查電腦。」看到 ffmpeg、字型都是 [OK] 就可以了。

> 想一次裝齊配音、自動字幕、動態片尾卡：看 [完整安裝教學.md](完整安裝教學.md)，或跟 Hermes 說「幫我做 social-video-fx 的首次設定」。

## AI 配音（選用）
- 要用 MiniMax 配音，把你的 API 金鑰寫進 `C:\Users\你的使用者名稱\.hermes\.env`，加一行 `MINIMAX_API_KEY=你的金鑰`。
- 金鑰是你自己的，不要傳給別人，也不要放進要分享的資料夾。
- 沒有金鑰也能用：自己錄音，或用其他配音網站做好 mp3 給 Hermes。

## 選用工具（沒有也能剪）
- 自動字幕：`pip install faster-whisper opencc-python-reimplemented`
- 下載參考影片：`pip install yt-dlp`
- 動態片尾卡：安裝 Node.js 22 以上（https://nodejs.org）
