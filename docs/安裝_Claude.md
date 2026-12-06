# 在 Claude 安裝（claude.ai 網頁版或桌面版）

**能不能剪：✅ 可以。** Claude 的程式執行環境內建 FFmpeg，我們實際用它剪過三平台影片。

## 步驟
1. 下載 [social-video-fx_Claude.zip](https://github.com/ccchen0263-tech/social-video-fx-kit/raw/main/download/social-video-fx_Claude.zip)（**不要解壓縮**）。
2. 打開 claude.ai → 左下角頭像 → **設定（Settings）** → **功能（Capabilities）**，確認「程式碼執行與檔案建立（Code execution and file creation）」是開的。
3. 在同一頁找到 **技能（Skills）** → **上傳技能（Upload skill）** → 選剛剛的 zip。
4. 看到「social-video-fx」出現在清單、開關是打開的，就完成了。

## 第一次使用
開一個新對話，上傳影片，說：「用 social-video-fx 幫我把這支剪成三個平台，主題是 ○○。」

## 可能遇到的狀況
- **找不到 Skills 選項**：免費方案可能沒有，或介面名稱不同，請到設定裡找找看「Skills」或「技能」。
- **上傳 zip 失敗、說檔案太大**：這個包約 20 多 MB；如果被擋，把 zip 解開，刪掉 `assets/hyperframes/fonts/` 資料夾再重新壓縮（只影響動態片尾卡，一般字幕不受影響）。
- **影片太大傳不上去**：先用手機或電腦把影片剪短一點，或壓成 720p 再傳。
- **AI 配音**：claude.ai 的雲端環境通常連不到外部配音網站。請在配音網站做好 mp3 傳給 Claude，或選「自己錄」。

## 檢查還缺什麼
裝好後跟 AI 說：「幫我做 social-video-fx 的首次設定，檢查缺什麼。」它會列出能做到哪些、缺的怎麼補。完整清單見 [完整安裝教學.md](完整安裝教學.md)。
