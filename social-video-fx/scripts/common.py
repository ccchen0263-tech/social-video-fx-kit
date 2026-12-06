"""共用小工具：找 ffmpeg、字型資料夾、Windows 路徑在 ffmpeg 濾鏡裡的跳脫。"""
import os, shutil, subprocess, sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(SKILL_DIR, "assets", "fonts")
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
       "-r", "30", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]


def need(tool):
    p = shutil.which(tool)
    if not p:
        sys.exit(f"找不到 {tool}。請先執行：python scripts/setup_check.py")
    return p


def fpath(p):
    """把路徑轉成 ffmpeg 濾鏡（subtitles=…）看得懂的寫法：C:\\a\\b → 'C\\:/a/b'"""
    p = os.path.abspath(p).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    return f"'{p}'"


def subtitles_filter(ass):
    return f"subtitles=filename={fpath(ass)}:fontsdir={fpath(FONT_DIR)}"


def ts(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def run_ffmpeg(args):
    need("ffmpeg")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + args, check=True)


def write_ass(path, W, H, styles, events):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{styles.strip()}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "".join(f"Dialogue: 0,{ts(a)},{ts(b)},{s},,0,0,0,,{x}\n" for a, b, s, x in events))


def text_em(text):
    """估算一行字的寬度（以字級為單位）：中日韓全形字 1、英數半形約 0.6。會先拿掉 ASS 標籤 {...}。"""
    import re, unicodedata
    t = re.sub(r"\{[^}]*\}", "", text).replace("\\N", "\n")
    return max((sum(1.0 if unicodedata.east_asian_width(c) in "WF" else 0.6 for c in line) for line in t.split("\n")), default=0)


def fit_fs(text, fs, maxw, spacing=0):
    """字太長會超出畫面時，自動把字級縮小到 maxw 內（spacing＝每字額外間距，像素）。"""
    em = text_em(text)
    if em <= 0:
        return int(fs)
    n = len(text)
    return int(max(12, min(fs, (maxw - spacing * n) / em)))
