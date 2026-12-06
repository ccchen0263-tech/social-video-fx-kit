# 在 Grok 使用

**能不能剪：⚠️ 不確定，請自己試試看。**
Grok 有「Skills（技能）」功能，可以上傳檔案建立技能，但 xAI 官方沒有說明它能不能執行剪片需要的 Python 和 FFmpeg。比較可能的結果是：Grok 可以照這份技能幫你**寫腳本、挑特效、做剪輯提案**，實際剪片要交給 Claude 或 Hermes。

## 步驟
1. 下載 [social-video-fx_Grok.zip](https://github.com/ccchen0263-tech/social-video-fx-kit/raw/main/download/social-video-fx_Grok.zip)。
2. 打開 grok.com → 找到 **Skills（技能）** → 建立新技能 → 上傳 zip。
   - 如果它不收 zip：把 zip 解開，至少上傳 `SKILL.md`、`references/特效清單.md`、`references/特效設定.json`、`references/strategy.md` 這四個檔案。
3. 開新對話測試：「用短影音特效剪輯技能，先跑 setup_check 看能不能剪片。」

## 測試結果怎麼看
- 它真的跑出 [OK] 清單：可以上傳影片試剪。
- 它說沒辦法執行程式：改用它做「先別剪，給我提案」和寫腳本，再把提案拿給 Claude 或 Hermes 剪。

（Grok Skills 是 2026 年才推出的功能，介面可能會變，找不到時直接問 Grok：「怎麼新增技能？」）

## 檢查還缺什麼
裝好後跟 AI 說：「幫我做 social-video-fx 的首次設定，檢查缺什麼。」它會列出能做到哪些、缺的怎麼補。完整清單見 [完整安裝教學.md](完整安裝教學.md)。
