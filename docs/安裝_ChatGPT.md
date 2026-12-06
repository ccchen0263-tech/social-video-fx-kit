# 在 ChatGPT 使用

**能不能剪：⚠️ 不確定，請自己試試看。**
ChatGPT 能執行 Python 程式，但它的環境有沒有 FFmpeg、有沒有字幕功能（libass）、能不能處理大影片，我們沒辦法保證。最壞的情況是它只能幫你寫腳本、挑特效、做提案，實際剪片要交給 Claude 或 Hermes。

## 步驟（用「專案 Projects」）
1. 下載 [social-video-fx_ChatGPT.zip](https://github.com/ccchen0263-tech/social-video-fx-kit/raw/main/download/social-video-fx_ChatGPT.zip)（不要解壓縮）。
2. ChatGPT 左側 → **新專案（New project）**，取名「短影音剪輯」。
3. 進專案 → **新增檔案（Add files）** → 上傳那個 zip。
4. 專案的 **指示（Instructions）** 貼上 zip 裡 `ChatGPT_專案指示.txt` 的內容（也附在下面）。
5. 在專案裡開新對話，第一句先說：「先解壓縮 social-video-fx 並跑 setup_check，告訴我缺什麼。」

## 測試結果怎麼看
- 全部 [OK]：可以直接剪，上傳影片試試。
- 顯示缺 ffmpeg 或 subtitles：這個 ChatGPT 環境剪不了影片，請改用它做「提案」和「腳本」，剪片交給 Claude 或 Hermes。

## 如果你的 ChatGPT 有「Skills／技能」功能
可以試著直接上傳 `social-video-fx_Claude.zip`，它用的是同一種格式（SKILL.md）。我們沒有實測，請自己試。

## 專案指示（複製貼上）
```
你是短影音剪輯助理。專案檔案裡的 social-video-fx zip 是剪片技能包：每次對話第一次需要時，先把它解壓縮到 /mnt/data/social-video-fx，然後讀 SKILL.md 並嚴格照做。
程式在 scripts/，特效清單在 references/特效清單.md，特效預設在 references/特效設定.json。
用繁體中文、白話回答，假設使用者不會寫程式；指令自己執行，不要叫使用者貼指令。
如果環境沒有 ffmpeg 或 subtitles 濾鏡，直接說明剪不了，改提供提案、腳本與特效建議。
第一次幫某個店家剪片前，先問店名、地址或電話、品牌風格；成品不可留下「你的店名」這類範本字。
```

## 檢查還缺什麼
裝好後跟 AI 說：「幫我做 social-video-fx 的首次設定，檢查缺什麼。」它會列出能做到哪些、缺的怎麼補。完整清單見 [完整安裝教學.md](完整安裝教學.md)。
