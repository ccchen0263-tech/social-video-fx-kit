"""外語節目 → IG Reels 9:16，保留原聲與原字幕，下方加中文翻譯

用法：python scripts/translate_reels.py spec.json
spec 範例：
{
  "src": "src.mp4", "out": "店名_外國節目來訪_IG-Reels_9x16_中文字幕.mp4",
  "title": ["韓國料理節目", "來我們店吃飯了！"], "show": "《料理爺爺們的台灣旅行》",
  "segs": [
    [0.0, 4.3, [[0.1, 4.3, "韓國料理節目的爺爺們\\N台灣旅行的最後一餐，就選在我們店！", "vo"]]],
    [37.0, 6.0, [[0, 2.0, "爺爺苦思後點的菜是？", "zh"], [2.0, 6.0, "干貝XO醬拌麵", "dish"]]]
  ],
  "duck": {"0": 0.22},
  "vo": "vo.mp3",
  "vo_place": [{"from": 0.0, "to": 3.95, "at": 0.1}, {"from": 5.6, "to": null, "at": "cta+0.35"}],
  "cta": ["你的店名", "YOUR BRAND", "○○區○○街", "本店｜○○路一段1號", "預約電話｜02-0000-0000"],
  "cta_dur": 4.6
}
segs：[原片起點秒, 長度, [[片段內起, 片段內迄, 文字, 樣式]]]
樣式：zh＝白字翻譯、dish＝金色菜名彈出、vo＝金色旁白字幕
duck：第幾段的原聲音量（旁白蓋在上面時壓低）；vo、vo_place 可省略（不加旁白）
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ENC, run_ffmpeg, write_ass, subtitles_filter

S = json.load(open(sys.argv[1], encoding="utf-8"))
os.chdir(os.path.dirname(os.path.abspath(sys.argv[1])))
W, H, FW, FH, FY = 1080, 1920, 1080, 608, 640
CTA = S.get("cta_dur", 2.5)
duck = {int(k): v for k, v in S.get("duck", {}).items()}

inputs, fc, labels, ev, t = [], [], [], [], 0.0
for i, (st, d, subs) in enumerate(S["segs"]):
    inputs += ["-ss", f"{st:.3f}", "-t", f"{d + 0.1:.3f}", "-i", S["src"]]
    vol = f"volume={duck[i]:.2f}," if i in duck else ""
    fc += [f"[{i}:v]setpts=PTS-STARTPTS,fps=30,split[v{i}a][v{i}b]",
           f"[v{i}a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.25[g{i}]",
           f"[v{i}b]scale={FW}:{FH}[f{i}]",
           f"[g{i}][f{i}]overlay=0:{FY},setsar=1,trim=duration={d:.3f},setpts=PTS-STARTPTS[s{i}]",
           f"[{i}:a]asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,atrim=duration={d:.3f},"
           f"afade=t=in:d=0.08,{vol}afade=t=out:st={d - 0.12:.3f}:d=0.12,apad,atrim=duration={d:.3f}[a{i}]"]
    labels.append(f"[s{i}][a{i}]")
    for a, b, txt, sty in subs:
        tag = {"zh": "{\\an8\\pos(540,1290)\\fad(80,80)}",
               "vo": "{\\an8\\pos(540,1290)\\fad(120,120)}",
               "dish": "{\\an8\\pos(540,1275)\\fad(60,80)\\fscx150\\fscy150\\t(0,160,\\fscx100\\fscy100)}"}[sty]
        ev.append((t + a, t + b, {"zh": "Zh", "vo": "Vo", "dish": "Dish"}[sty], tag + txt))
    t += d
n = len(S["segs"])
total = t + CTA
fc += [f"color=c=0x8B1A1A:s={W}x{H}:d={CTA}:r=30,setsar=1[sc]",
       f"anullsrc=r=48000:cl=stereo,atrim=duration={CTA}[ac]",
       f"{''.join(labels)}[sc][ac]concat=n={n + 1}:v=1:a=1[cv][ca0]"]

# 旁白（可省略）
mix = ["[ca0]"]
if S.get("vo"):
    inputs += ["-i", S["vo"]]
    pl = S["vo_place"]
    fc.append(f"[{n}:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit={len(pl)}" + "".join(f"[vs{k}]" for k in range(len(pl))))
    for k, p in enumerate(pl):
        at = p["at"]
        if isinstance(at, str) and at.startswith("cta"):
            at = t + float(at[3:] or 0)
        ms = int(at * 1000)
        tr = f"atrim=start={p['from']}" + (f":end={p['to']}" if p.get("to") else "")
        fc.append(f"[vs{k}]{tr},asetpts=PTS-STARTPTS,adelay={ms}|{ms}[vo{k}]")
        mix.append(f"[vo{k}]")
    fc.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first[ca]")
else:
    fc.append("[ca0]anull[ca]")

t1, t2 = S["title"]
ev.append((0, t, "Title", f"{{\\an5\\pos(540,330)}}{t1}\\N{{\\c&H0035C8FF&}}{t2}"))
if S.get("show"):
    ev.append((0, t, "Small", f"{{\\an5\\pos(540,520)}}{S['show']}"))
cl = S["cta"]
for dy, fs, txt in [(0, 190, cl[0]), (160, 52, cl[1]), (290, 76, "{\\c&H0035C8FF&}" + cl[2]), (400, 52, cl[3]), (475, 52, cl[4])]:
    ev.append((t, total, "C", f"{{\\an5\\pos(540,{720 + dy})\\fs{fs}}}{txt}"))
styles = """
Style: Zh,Noto Sans CJK TC Black,66,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,1,0,1,6,2,8,50,50,0,1
Style: Vo,Noto Sans CJK TC Black,58,&H0035C8FF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,1,0,1,6,2,8,40,40,0,1
Style: Dish,Noto Serif CJK TC Black,92,&H0035C8FF,&H00FFFFFF,&H00101060,&H96000000,1,0,0,0,100,100,4,0,1,7,3,8,50,50,0,1
Style: Title,Noto Serif CJK TC Black,96,&H00FFFFFF,&H00FFFFFF,&H00101060,&H96000000,1,0,0,0,100,100,6,0,1,7,3,5,40,40,0,1
Style: Small,Noto Sans CJK TC Bold,46,&H00E0E0E0,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,2,0,1,3,1,5,40,40,0,1
Style: C,Noto Serif CJK TC Bold,60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,40,40,0,1
"""
ASS = os.path.splitext(S["out"])[0] + ".ass"
write_ass(ASS, W, H, styles, ev)
fc.append(f"[cv]{subtitles_filter(ASS)},fade=t=in:st=0:d=0.3,fade=t=out:st={total - 0.4:.3f}:d=0.4[v]")
fc.append(f"[ca]acompressor=threshold=-18dB:ratio=3:attack=5:release=120,loudnorm=I=-13:TP=-1.0:LRA=9,afade=t=out:st={total - 0.6:.3f}:d=0.6[a]")
run_ffmpeg(inputs + ["-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}"] + ENC + [S["out"]])
os.remove(ASS)
print(S["out"], round(total, 1))
