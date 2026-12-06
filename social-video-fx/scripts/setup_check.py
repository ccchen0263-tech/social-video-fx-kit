"""檢查這台電腦能不能剪片：ffmpeg／ffprobe、字幕功能（libass）、字型、MiniMax key。

用法：python scripts/setup_check.py
"""
import os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import FONT_DIR

ok = True
for tool in ("ffmpeg", "ffprobe"):
    if shutil.which(tool):
        print(f"[OK] {tool}")
    else:
        ok = False
        print(f"[缺] {tool}")
if shutil.which("ffmpeg"):
    filters = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    for f in ("subtitles", "zoompan", "loudnorm", "silencedetect"):
        print(f"[{'OK' if f' {f} ' in filters else '缺'}] ffmpeg 濾鏡 {f}")
        ok &= f" {f} " in filters
fonts = [f for f in os.listdir(FONT_DIR) if f.lower().endswith((".ttc", ".otf", ".ttf"))] if os.path.isdir(FONT_DIR) else []
print(f"[{'OK' if len(fonts) >= 4 else '缺'}] 字型 {len(fonts)} 個（{FONT_DIR}）")
ok &= len(fonts) >= 4
key = os.environ.get("MINIMAX_API_KEY") or (
    os.path.exists(os.path.expanduser("~/.hermes/.env")) and "MINIMAX_API_KEY" in open(os.path.expanduser("~/.hermes/.env"), encoding="utf-8").read())
print(f"[{'OK' if key else '缺'}] MINIMAX_API_KEY")
# 選用工具（沒有也能剪片）
import importlib.util
opt = [("yt-dlp（下載參考影片）", bool(shutil.which("yt-dlp")), "pip install yt-dlp"),
       ("faster-whisper（自動字幕）", importlib.util.find_spec("faster_whisper") is not None, "pip install faster-whisper opencc-python-reimplemented"),
       ("Node.js／npx（HyperFrames 動態片尾卡）", bool(shutil.which("npx") or shutil.which("npx.cmd")), "安裝 Node.js 22 以上：https://nodejs.org")]
for name, has, how in opt:
    print(f"[{'OK' if has else '選用'}] {name}" + ("" if has else f" → {how}"))
if not ok:
    print("""
安裝 ffmpeg：
  Windows（PowerShell）：winget install --id Gyan.FFmpeg -e   （裝完關掉重開終端機）
  WSL / Ubuntu：sudo apt update && sudo apt install -y ffmpeg
  macOS：brew install ffmpeg
這些版本都內建 subtitles（libass）。""")
else:
    print("\n剪片工具全部就緒。" + ("" if key else "（配音要先設定 MINIMAX_API_KEY）"))
