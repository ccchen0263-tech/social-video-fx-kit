"""用 HyperFrames（HTML 轉影片）做「動態片尾地址卡」，取代原本的靜態紅底字卡。

用法：python scripts/make_endcard.py <輸出資料夾> [reels|fb|yt|all] [--dur 3] [--brand 你的店名] [--en "YOUR BRAND"]
        [--area ○○區○○街] [--addr1 "本店｜○○路一段1號"] [--addr2 "預約電話｜02-0000-0000"]
        [--stamp 老店] [--bg "#8B1A1A"] [--accent "#F5C842"]
預設會加三個音效（品牌名出現的「咻」、金線的「叮」、印章落下的「咚」）；加 --bgm 可再墊背景音樂。
輸出：endcard_reels.mp4（1080×1920）、endcard_fb.mp4（1080×1350）、endcard_yt.mp4（1920×1080）
接著在 video_build.py 的 spec 加 "cta_clip": "endcard_reels.mp4"，片尾就會換成這段動畫（音樂照常墊底）。

需要：Node.js 22 以上＋ffmpeg＋Chrome（第一次會自動安裝 HyperFrames；找不到 Chrome 時設環境變數
HYPERFRAMES_BROWSER_PATH 指向 chrome.exe 或執行 `npx hyperframes browser ensure`）。
做不出來時不影響剪片：spec 不加 cta_clip，就用原本的靜態字卡。
"""
import argparse, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SKILL_DIR, text_em

SIZES = {"reels": (1080, 1920), "fb": (1080, 1350), "yt": (1920, 1080)}
p = argparse.ArgumentParser()
p.add_argument("out")
p.add_argument("which", nargs="?", default="all")
p.add_argument("--dur", type=float, default=3)
p.add_argument("--brand", default="你的店名"); p.add_argument("--en", default="YOUR BRAND")
p.add_argument("--area", default="○○區○○街")
p.add_argument("--addr1", default="本店｜○○路一段1號"); p.add_argument("--addr2", default="預約電話｜02-0000-0000")
p.add_argument("--bgm", help="背景音樂檔（選用；單獨播放片尾卡時才需要）"); p.add_argument("--nosfx", action="store_true", help="不要音效")
p.add_argument("--stamp", default="老店"); p.add_argument("--bg", default="#8B1A1A"); p.add_argument("--accent", default="#F5C842")
a = p.parse_args()

npx = shutil.which("npx") or shutil.which("npx.cmd")
if not npx:
    sys.exit("找不到 Node.js（npx）。請安裝 Node.js 22 以上：https://nodejs.org ；或改用靜態字卡（spec 不加 cta_clip）。")
tpl = open(os.path.join(SKILL_DIR, "assets", "hyperframes", "endcard.html"), encoding="utf-8").read()
HF_FONTS = os.path.join(SKILL_DIR, "assets", "hyperframes", "fonts")   # 片尾卡專用（常用字精簡 OTF）
os.makedirs(a.out, exist_ok=True)
for name in (SIZES if a.which == "all" else [a.which]):
    W, H = SIZES[name]
    proj = os.path.join(a.out, f"_endcard_{name}")
    os.makedirs(os.path.join(proj, "fonts"), exist_ok=True)
    for f, alt in (("serif.otf", "NotoSerifCJKTCBlack.otf"), ("sans.otf", "NotoSansCJKTCBold.otf")):
        srcf = os.path.join(HF_FONTS, f)
        if not os.path.exists(srcf):   # 精簡版套件：直接用 assets/fonts 的 OTF
            srcf = os.path.join(SKILL_DIR, "assets", "fonts", alt)
        shutil.copy(srcf, os.path.join(proj, "fonts", f))
    html = tpl
    vals = dict(W=W, H=H, U=round(min(W, H) / 10.8 * (1.35 if H > W * 1.5 else 1)), DUR=a.dur, BRAND=a.brand, BRAND_EN=a.en, AREA=a.area,
                ADDR1=a.addr1, ADDR2=a.addr2, STAMP=a.stamp, BG=a.bg, ACCENT=a.accent)
    for k, v in vals.items():
        html = html.replace("{{" + k + "}}", str(v))
    # 文字太長時自動縮小，避免不同長寬版面超出畫面（寬度上限 86%）
    U, maxw = vals["U"], W * 0.86
    def k_of(text, size_u, spacing_u=0.0, extra_u=0.0):
        need = text_em(text) * size_u * U + len(text) * spacing_u * U + extra_u * U
        return min(1.0, maxw / need) if need > 0 else 1.0
    kb = k_of(a.brand, 2, 0.12, 1.3 if a.stamp else 0)
    ke = k_of(a.en, 0.5, 0.14); ka = k_of(a.area, 0.8); kd = min(k_of(a.addr1, 0.5), k_of(a.addr2, 0.5))
    fit_css = (f"<style>#brand{{font-size:calc(var(--u)*{2*kb:.3f})}}"
               f"#en{{font-size:calc(var(--u)*{0.5*ke:.3f})}}#area{{font-size:calc(var(--u)*{0.8*ka:.3f})}}"
               f".ad{{font-size:calc(var(--u)*{0.5*kd:.3f})}}</style>")
    html = html.replace("</style>", "</style>" + fit_css, 1)
    open(os.path.join(proj, "index.html"), "w", encoding="utf-8").write(html)
    out = os.path.abspath(os.path.join(a.out, f"endcard_{name}.mp4"))
    r = subprocess.run([npx, "--yes", "hyperframes@0.9", "render", "-o", out, "--quiet"], cwd=proj)
    if r.returncode != 0 or not os.path.exists(out):
        sys.exit(f"{name} 片尾卡渲染失敗；可改用靜態字卡（spec 不加 cta_clip）。")
    shutil.rmtree(proj, ignore_errors=True)
    # 加音效（與背景音樂）：咻 0 秒、叮 0.5 秒、咚 1.25 秒（對齊動畫）
    if not a.nosfx or a.bgm:
        sfx = os.path.join(SKILL_DIR, "assets", "sfx")
        ins, parts = ["-i", out], []
        if not a.nosfx:
            for n, (f, ms) in enumerate((("whoosh.wav", 0), ("ding.wav", 500), ("stamp.wav", 1250)), 1):
                ins += ["-i", os.path.join(sfx, f)]; parts.append(f"[{n}:a]adelay={ms}|{ms},aformat=channel_layouts=stereo[s{n}]")
        if a.bgm:
            ins += ["-i", a.bgm]; k = len(parts) + 1
            parts.append(f"[{k}:a]aformat=channel_layouts=stereo,volume=0.35,afade=t=out:st={a.dur - 0.6}:d=0.6[s{k}]")
        mix = "".join(f"[s{i}]" for i in range(1, len(parts) + 1))
        fc = ";".join(parts) + f";{mix}amix=inputs={len(parts)}:normalize=0:duration=longest,apad,atrim=0:{a.dur},loudnorm=I=-14:TP=-1.5[a]"
        tmp = out[:-4] + "_a.mp4"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + ins + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", str(a.dur), tmp], check=True)
        os.replace(tmp, out)
    print(out)
