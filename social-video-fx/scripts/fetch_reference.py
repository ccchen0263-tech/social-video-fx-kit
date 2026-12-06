"""下載並分析「風格參考影片」，讓剪輯學到客戶喜歡的品味（受啟發，不照抄）。

用法：python scripts/fetch_reference.py <客戶資料夾> <網址或本機影片> [<網址或本機影片> ...]
  - 網址（YouTube、IG、FB…）用 yt-dlp 下載到 <客戶資料夾>/參考影片/；本機檔直接複製進去。
  - 每支片量出：長度、平均幾秒換一次畫面、音量（LUFS）、有沒有人聲停頓，並做一張總覽圖。
  - 結果寫進 <客戶資料夾>/參考影片/風格分析.md；寫腳本前讀這份，再用看圖工具看總覽圖補上字幕、配色、轉場的描述。

需要：ffmpeg；下載網址需要 pip install yt-dlp。
IG／FB 有時要登入才能下載：失敗時請使用者用手機螢幕錄影後把檔案放進「參考影片」資料夾。
參考影片只用來研究風格，不可剪進成品。
"""
import os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import need

need("ffmpeg"); need("ffprobe")
if len(sys.argv) < 3:
    sys.exit(__doc__)
root, items = sys.argv[1], sys.argv[2:]
ref = os.path.join(root, "參考影片")
os.makedirs(ref, exist_ok=True)


def get(item, i):
    if os.path.exists(item):
        dst = os.path.join(ref, f"ref{i:02d}{os.path.splitext(item)[1]}")
        shutil.copy(item, dst)
        return dst
    if not shutil.which("yt-dlp"):
        print("缺 yt-dlp：pip install yt-dlp")
        return None
    tmpl = os.path.join(ref, f"ref{i:02d}.%(ext)s")
    r = subprocess.run(["yt-dlp", "-f", "bv*[height<=1280]+ba/b[height<=1280]/b", "--merge-output-format", "mp4",
                        "-o", tmpl, item], capture_output=True, text=True)
    if r.returncode != 0:
        print(f"下載失敗（{item}）：{r.stderr.strip()[-200:]}\n→ 請用手機螢幕錄影後放進 {ref}")
        return None
    return next((os.path.join(ref, f) for f in os.listdir(ref) if f.startswith(f"ref{i:02d}.")), None)


def analyze(path):
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                               capture_output=True, text=True).stdout or 0)
    wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                         "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    cuts = subprocess.run(["ffmpeg", "-i", path, "-vf", "select='gt(scene,0.2)',showinfo", "-f", "null", "-"],
                          capture_output=True, text=True).stderr.count("pts_time:")
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS",
                      subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                                     capture_output=True, text=True).stderr)
    sil = subprocess.run(["ffmpeg", "-i", path, "-af", "silencedetect=noise=-35dB:d=0.5", "-f", "null", "-"],
                         capture_output=True, text=True).stderr.count("silence_start")
    sheet = os.path.splitext(path)[0] + "_總覽.jpg"
    fps = 24 / max(dur, 1)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", path, "-vf",
                    f"fps={fps},scale=240:-1,tile=6x4", "-frames:v", "1", sheet])
    return dict(dur=dur, wh=wh, cuts=cuts, shot=dur / (cuts + 1), lufs=lufs[-1] if lufs else "?", sil=sil, sheet=sheet)


rows = []
for i, it in enumerate(items, 1):
    path = get(it, i)
    if path:
        r = analyze(path)
        rows.append((it, os.path.basename(path), r))
        print(f"{os.path.basename(path)}：{r['dur']:.0f} 秒、平均 {r['shot']:.1f} 秒換畫面、{r['lufs']} LUFS")

md = os.path.join(ref, "風格分析.md")
with open(md, "a", encoding="utf-8") as fo:
    fo.write("\n## 參考影片量測\n\n| 檔案 | 來源 | 尺寸 | 長度 | 平均換畫面 | 音量 | 停頓次數 | 總覽圖 |\n|---|---|---|---|---|---|---|---|\n")
    for src, name, r in rows:
        fo.write(f"| {name} | {src} | {r['wh']} | {r['dur']:.0f} 秒 | {r['shot']:.1f} 秒 | {r['lufs']} LUFS | {r['sil']} | {os.path.basename(r['sheet'])} |\n")
    fo.write("\n### 看圖後補充（字幕位置與字型、配色、開場前 3 秒做了什麼、轉場、旁白語氣、片尾）\n\n- \n\n"
             "### 這個客戶要學的（受啟發，不照抄）\n\n- \n")
print(f"已寫入 {md}")
