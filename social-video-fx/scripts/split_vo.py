"""把一整檔旁白依停頓切成 L1、L2…，印出每句的起訖秒數（直接貼進 spec 的 vo_lines）。

用法：python scripts/split_vo.py vo.mp3 [句數]
"""
import json, re, subprocess, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import need

need("ffmpeg"); need("ffprobe")
f = sys.argv[1]
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                           capture_output=True, text=True).stdout)
log = subprocess.run(["ffmpeg", "-i", f, "-af", "silencedetect=noise=-35dB:d=0.9", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
lines, cur = [], 0.0
for s, e in zip(starts, ends):
    if s - cur > 0.3:
        lines.append([round(max(cur - 0.05, 0), 2), round(s + 0.05, 2)])
    cur = e
if dur - cur > 0.3:
    lines.append([round(max(cur - 0.05, 0), 2), round(dur, 2)])
out = {f"L{i + 1}": v for i, v in enumerate(lines)}
print(json.dumps(out, ensure_ascii=False))
if len(sys.argv) > 2 and int(sys.argv[2]) != len(lines):
    print(f"注意：預期 {sys.argv[2]} 句，切出 {len(lines)} 句。停頓太短的句子會黏在一起，請把 <#1.5#> 加長或手動調整。")
