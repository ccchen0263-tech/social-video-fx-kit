"""使用者自己錄的旁白 → 清理（去低頻雜音、降噪、音量標準化）→ 依停頓切成 L1、L2…

用法：python scripts/prep_own_voice.py 錄音檔.m4a [預期句數] [輸出檔名.mp3]
  - 錄音檔可以是手機錄音（m4a）、Windows 錄音機（m4a）、mp3、wav。
  - 輸出：清理後的 vo.mp3，並印出 {"L1":[起,迄],…}，直接貼進 spec 的 vo_lines。
  - 句數對不上時會列出每一段的長度，方便判斷是哪一句重錄（重錄時取後一次）。
"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import need

need("ffmpeg"); need("ffprobe")
src = sys.argv[1]
expect = int(sys.argv[2]) if len(sys.argv) > 2 else None
out = sys.argv[3] if len(sys.argv) > 3 else "vo.mp3"

# 1) 清理：去 80Hz 以下嗡嗡聲、去高頻嘶聲、降噪、去頭尾靜音、標準化到旁白常用音量
af = ("highpass=f=80,lowpass=f=12000,afftdn=nf=-25,"
      "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.2,"
      "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.3,areverse,"
      "acompressor=threshold=-20dB:ratio=2.5:attack=5:release=150,loudnorm=I=-16:TP=-1.5:LRA=9")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-af", af, "-ar", "44100", "-ac", "1",
                "-b:a", "192k", out], check=True)

# 2) 依停頓切句（自己錄的停頓不一定整齊，門檻比 AI 配音寬一點）
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out],
                           capture_output=True, text=True).stdout)
log = subprocess.run(["ffmpeg", "-i", out, "-af", "silencedetect=noise=-38dB:d=0.8", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
segs, cur = [], 0.0
for s, e in zip(starts, ends):
    if s - cur > 0.4:
        segs.append([round(max(cur - 0.08, 0), 2), round(s + 0.08, 2)])
    cur = e
if dur - cur > 0.4:
    segs.append([round(max(cur - 0.08, 0), 2), round(dur, 2)])

print(f"清理完成：{out}（{dur:.1f} 秒）")
print(json.dumps({f"L{i + 1}": v for i, v in enumerate(segs)}, ensure_ascii=False))
if expect and expect != len(segs):
    print(f"注意：預期 {expect} 句，切出 {len(segs)} 段。各段長度（秒）：")
    for i, (a, b) in enumerate(segs, 1):
        print(f"  段{i}: {a}–{b}（{b - a:.1f} 秒）")
    print("多出來的通常是重錄：同一句念兩次時用後一次；少的通常是兩句之間停頓太短，請在 spec 手動分開。")
