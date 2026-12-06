"""Whisper 語音轉字幕（自動對時間）＋轉成繁體中文。

用法：python scripts/transcribe.py 檔案(mp3/m4a/mp4) [--model small] [--script 錄音稿.txt] [--words 店名,招牌菜,地名]
輸出（同資料夾）：<檔名>.srt、<檔名>.json（每句起訖秒數與文字）

三種用途：
1. 使用者自己錄的旁白：加 --script 錄音稿.txt → 用 Whisper 的時間＋錄音稿的正確文字，產生精準字幕與 vo_lines。
2. 素材原聲（沒有燒進字幕的影片）：找出「誰在幾秒說什麼」，挑 1–2 段原聲重點。
3. YouTube 版：直接輸出 .srt 上傳。

第一次執行會下載語音模型（small 約 460MB；電腦慢可用 base，較準可用 medium）。
需要套件：pip install faster-whisper opencc-python-reimplemented
（替代方案：已裝 HyperFrames 的電腦可用 `npx hyperframes transcribe 檔案 --model small --language zh`）
"""
import argparse, difflib, json, os, re, sys

p = argparse.ArgumentParser()
p.add_argument("file")
p.add_argument("--model", default="small")
p.add_argument("--lang", default="zh")
p.add_argument("--script", help="錄音稿（每行一句，可有 L1. 之類的編號）")
p.add_argument("--words", default="",
               help="容易聽錯的專有名詞，逗號分隔，會提示給 Whisper")
a = p.parse_args()

try:
    from faster_whisper import WhisperModel
except ImportError:
    sys.exit("缺套件：pip install faster-whisper opencc-python-reimplemented")
try:
    from opencc import OpenCC
    to_tw = OpenCC("s2twp").convert
except ImportError:
    to_tw = lambda s: s

model = WhisperModel(a.model, device="cpu", compute_type="int8")
prompt = "以下是繁體中文的旁白。" + "、".join(w for w in a.words.split(",") if w)
segs, info = model.transcribe(a.file, language=a.lang, initial_prompt=prompt, vad_filter=True,
                              vad_parameters={"min_silence_duration_ms": 500})
out = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": to_tw(s.text.strip())} for s in segs]

# 有錄音稿時：用錄音稿的文字取代辨識結果（辨識只拿來對時間）
if a.script:
    lines = [re.sub(r"^\s*(L?\d+[.、:：)\s]+)", "", l).strip() for l in open(a.script, encoding="utf-8")]
    lines = [l for l in lines if l]
    norm = lambda s: re.sub(r"[\s，。！？、,.!?「」：:；;…—-]", "", s)
    merged, used = [], 0
    for ln in lines:
        best, best_j, best_k = 0, None, None
        for j in range(used, len(out)):
            acc = ""
            for k in range(j, min(j + 4, len(out))):
                acc += out[k]["text"]
                r = difflib.SequenceMatcher(None, norm(ln), norm(acc)).ratio()
                if r > best:
                    best, best_j, best_k = r, j, k
            if best > 0.85:
                break
        if best_j is None or best < 0.4:
            merged.append({"start": None, "end": None, "text": ln, "match": round(best, 2)})
            continue
        merged.append({"start": out[best_j]["start"], "end": out[best_k]["end"], "text": ln, "match": round(best, 2)})
        used = best_k + 1
    out = merged
    weak = [m["text"] for m in out if m["match"] < 0.6]
    if weak:
        print("注意：以下句子對不太上，請人工確認時間（可能念錯或漏念）：", *weak, sep="\n  ")

base = os.path.splitext(a.file)[0]
f = lambda x: f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(round((x % 1) * 1000)):03d}"
with open(base + ".srt", "w", encoding="utf-8") as fo:
    n = 0
    for s in out:
        if s["start"] is None:
            continue
        n += 1
        fo.write(f"{n}\n{f(s['start'])} --> {f(s['end'])}\n{s['text']}\n\n")
json.dump(out, open(base + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"完成：{base}.srt、{base}.json（{len(out)} 句）")
vo = {f"L{i + 1}": [s["start"], s["end"], [s["text"]]] for i, s in enumerate(out) if s["start"] is not None}
print("可貼進 spec 的 vo_lines：")
print(json.dumps(vo, ensure_ascii=False))
