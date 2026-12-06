"""把特效庫每一種效果渲染成 2.4 秒小預覽（360×640），並做成可勾選的預覽網頁。

用法：python scripts/fx_preview.py <輸出資料夾> <素材A.mp4> <素材B.mp4> [<素材C.mp4>] [--only tr,look] [--sfx 音效資料夾]
素材請先裁成 9:16 360×640、30fps、3 秒以上。
"""
import argparse, concurrent.futures as cf, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx_library as F

W, H, D = 360, 640, 2.4
K = W / 1080
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart"]
mp = lambda x, y: (int(x * K), int(y * K))
CTX = dict(W=W, H=H, ks=K, mp=mp)

# 標註預覽用的示範參數（Reels 座標）
DEMO = {
 "red_box": dict(box=[300, 700, 480, 380], text="重點在這"), "circle": dict(box=[330, 720, 420, 360]),
 "arrow": dict(x=560, y=900, angle=60, text="看這裡"), "callout": dict(x=520, y=1000, text="手工現做"),
 "pin": dict(x=360, y=900, text="老街"), "tag": dict(x=540, y=1500, text="產地直送"),
 "steps": dict(items=["翻過來", "找血管", "看顏色"], x=110, y=700), "checklist": dict(items=["有血管", "色澤均勻", "不黏牙"], x=110, y=700),
 "quote": dict(text="好食材自己會說話", by="主廚", y=1250), "counter": dict(to=680, prefix="$", text="一片售價", x=540, y=900),
 "progress": dict(pct=85, text="熟成度", x=540, y=1500), "compare": dict(items=[["養殖", 45], ["野生", 92]], x=130, y=820),
 "checklist_": {}, "lines": {}, "speedlines": {}, "lower_third": dict(text="王主廚", sub="你的店名"),
 "chapter": dict(num=1, text="怎麼挑", x=540, y=900), "price": dict(text="$680", x=540, y=1350), "countdown": dict(n=3, x=540, y=960),
 "rating": dict(stars=5, x=540, y=1400), "heart": dict(x=540, y=1300), "sparkle": dict(x=540, y=1000), "confetti": {}, "coin_rain": {},
 "bubble": dict(x=540, y=600, text="好香喔！"), "sfx_word": dict(x=540, y=700, text="滋滋～"), "badge": dict(x=800, y=520, text="限定"),
 "location": dict(text="你的店名", sub="○○路一段1號", y=1400), "food_card": dict(text="招牌料理", sub="產地直送・現點現做", price="$380", y=1400),
 "cta": dict(text="收藏起來", x=540, y=1450), "check_x": dict(ok=True, x=540, y=900), "scan": dict(box=[260, 680, 560, 440], text="AI 偵測"),
}

def ass_file(path, events):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{F.STYLE_LINES(W, H, 18)}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ts = lambda t: f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "".join(f"Dialogue: {1 if s=='Draw' else 2},{ts(a)},{ts(b)},{s},,0,0,0,,{x}\n" for a, b, s, x in events))

def run(args):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + args, capture_output=True, text=True)
    return r.returncode == 0, r.stderr[-400:]

def job(kind, fid, A, B, C, out, sfxdir):
    dst = os.path.join(out, f"{kind}__{fid}.mp4")
    ass = os.path.join(out, f"_{kind}_{fid}.ass")
    sub = f",subtitles={ass}:fontsdir=/usr/share/fonts/opentype/noto"
    if kind == "tr":
        T = F.TRANSITIONS.get(fid) or {}
        sp = F.SPECIAL_TR.get(fid)
        sec = (T.get("sec") or (sp or {}).get("sec") or 0.4)
        if fid == "cut":
            fc = f"[0]trim=0:1.2,setpts=PTS-STARTPTS[a];[1]trim=0:1.2,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1[v]"
        elif sp:
            bfx = {"flash": "fade=t=in:st=0:d=0.25:color=white", "punch": "zoompan=z='if(lt(on,8),1.3-0.0375*on,1)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=360x640:fps=30",
                   "lines": "fade=t=in:st=0:d=0.15:color=white", "whip": "null"}[fid]
            if fid == "whip":
                fc = f"[0]trim=0:1.5,setpts=PTS-STARTPTS[a];[1]trim=0:1.4,setpts=PTS-STARTPTS[b];[a][b]xfade=transition=hblur:duration=0.3:offset=1.2,rgbashift=rh=8:bh=-8:enable='between(t,1.15,1.5)'[v]"
            else:
                fc = f"[0]trim=0:1.2,setpts=PTS-STARTPTS[a];[1]trim=0:1.2,setpts=PTS-STARTPTS,{bfx}[b];[a][b]concat=n=2:v=1[v]"
            if fid == "lines":
                ass_file(ass, F.anno_events("lines", 1.2, 1.6, {}, CTX)); fc = fc.replace("[v]", "[w];[w]null" + sub + "[v]")
        else:
            x = T["x"]; xf = f"transition=custom:expr='{x[5:]}'" if x.startswith("expr:") else f"transition={x}"
            fc = f"[0]trim=0:{1.2+sec},setpts=PTS-STARTPTS[a];[1]trim=0:1.4,setpts=PTS-STARTPTS[b];[a][b]xfade={xf}:duration={sec}:offset=1.2[v]"
        ok, err = run(["-i", A, "-i", B, "-filter_complex", fc, "-map", "[v]", "-t", str(D)] + ENC + [dst])
    elif kind == "look":
        vf = F.LOOKS[fid]["vf"]; A = C
        fc = (f"[0]trim=0:{D},setpts=PTS-STARTPTS,split[o][l];[l]{vf}[g];[o]crop=iw/2:ih:0:0[L];[g]crop=iw/2:ih:iw/2:0[R];[L][R]hstack,"
              f"drawbox=x=iw/2-1:y=0:w=2:h=ih:c=white@0.9:t=fill[v]")
        ok, err = run(["-i", A, "-filter_complex", fc, "-map", "[v]", "-t", str(D)] + ENC + [dst])
    elif kind == "move":
        z, x, y = F.move_expr(fid, int(D * 30))
        fc = f"[0]trim=0:{D},setpts=PTS-STARTPTS,scale=720:1280,zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps=30[v]"
        ok, err = run(["-i", A, "-filter_complex", fc, "-map", "[v]", "-t", str(D)] + ENC + [dst])
    elif kind == "vfx":
        p = {"box": [130, 140, 140, 140]} if fid == "mosaic" else {}
        ch = F.vfx_chain(fid, D, W, H, p)
        src = C if fid == "mosaic" else A
        fc = f"[0]trim=0:{D+0.2},setpts=PTS-STARTPTS[i];[i]{ch}[v0];[v0]trim=0:{D},setpts=PTS-STARTPTS[v]"
        ok, err = run(["-i", src, "-filter_complex", fc, "-map", "[v]", "-t", str(D)] + ENC + [dst])
    elif kind in ("text_fx", "style"):
        fx, st = (fid, "gold") if kind == "text_fx" else ("pop", fid)
        txt = "招牌料理" if kind == "text_fx" else F.TEXT_STYLES[fid]["name"][:6]
        ev = F.text_event(fx, st, txt, 0.3, D, W // 2, int(H * 0.62), K, fs=int((150 if st in ("gold", "white", "variety", "neon", "serif", "stamp") else 110) * K))
        ass_file(ass, ev)
        ok, err = run(["-i", B, "-filter_complex", f"[0]trim=0:{D},setpts=PTS-STARTPTS,eq=brightness=-0.12{sub}[v]", "-map", "[v]", "-t", str(D)] + ENC + [dst])
    elif kind == "anno":
        ev = F.anno_events(fid, 0.3, D, DEMO.get(fid, {}), CTX)
        ass_file(ass, ev)
        src = C if fid in ("heart", "bubble", "lower_third", "sparkle", "rating") else A
        ok, err = run(["-i", src, "-filter_complex", f"[0]trim=0:{D},setpts=PTS-STARTPTS{sub}[v]", "-map", "[v]", "-t", str(D)] + ENC + [dst])
    elif kind == "sfx":
        wav = os.path.join(sfxdir, f"{fid}.wav")
        dst = os.path.join(out, f"sfx__{fid}.mp3")
        ok, err = run(["-i", wav, "-c:a", "libmp3lame", "-b:a", "96k", dst])
    else:
        return kind, fid, False, "?"
    if os.path.exists(ass):
        os.remove(ass)
    return kind, fid, ok, ("" if ok else err)

def gallery(out):
    cards = []
    for g, key, d in F.GROUPS:
        for k, v in d.items():
            f = f"{key}__{k}." + ("mp3" if key == "sfx" else "mp4")
            if os.path.exists(os.path.join(out, f)):
                cards.append(dict(g=g, key=key, id=k, name=v["name"], ali=v.get("ali", ""), p=v.get("p", ""), f=f))
    json.dump(cards, open(os.path.join(out, "cards.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return cards

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("A"); ap.add_argument("B"); ap.add_argument("C", nargs="?")
    ap.add_argument("--only", default=""); ap.add_argument("--sfx", default=F.SFX_DIR); ap.add_argument("--ids", default="")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); C = a.C or a.A
    only = set(a.only.split(",")) if a.only else None; ids = set(a.ids.split(",")) if a.ids else None
    jobs = []
    for g, key, d in F.GROUPS:
        if only and key not in only:
            continue
        for k in d:
            if ids and k not in ids:
                continue
            jobs.append((key, k))
    bad = []
    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        for kind, fid, ok, err in ex.map(lambda j: job(j[0], j[1], a.A, a.B, C, a.out, a.sfx), jobs):
            if not ok:
                bad.append((kind, fid, err)); print("失敗", kind, fid, err)
    cards = gallery(a.out)
    print(f"完成 {len(jobs) - len(bad)}／{len(jobs)}，網頁卡片 {len(cards)} 張")
