# video_build.py  用法：python scripts/video_build.py spec.json   （spec 裡的檔案路徑以 spec 檔所在資料夾為準）
# spec: {"layout":"reels|fb|yt","src":"src.mp4","vo":"vo.mp3","bgm":"bgm.mp3","out":"x.mp4","srt":null,
#   "title":["上過電視的","招牌料理"],
#   "cta":["你的店名","YOUR BRAND","○○區○○街","本店｜○○路一段1號","預約電話｜02-0000-0000"],
#   "cta_clip":"endcard_reels.mp4",            ← 選用：動態片尾卡（make_endcard.py）
#   "preset":"餐廳美食",                            ← 選用：特效預設（references/特效設定.json；也可 "fx_config":"自己的設定.json"）
#   "look":"food_warm",                         ← 選用：整支調色（蓋過 preset）
#   "vo_lines":{"L3":[16.0,19.4,["上過電視的招牌菜","主廚到底怎麼處理？"]]},
#   "orig":{"O1":[165.4,5.5,[[0,1.9,"這個食材有特別挑選過嗎？"],[2.0,5.5,"當然有…"]]]},
#   "items":[["vo","L3",[[192,1.5],[206,1.7]],{"text":"炙燒","x":540,"y":900,"fx":"slam","style":"gold"},
#               {"tr":"circleopen","move":["punch_in","pan_left"],"vfx":["shake"],"speed":1.0,
#                "anno":[{"id":"red_box","box":[340,760,400,300],"text":"重點","off":0.3,"hold":1.6}],
#                "sfx":[["sizzle",0.2]]}],
#            ["orig","O1",{"text":"雲林","x":250,"y":1270,"fx":"stamp","style":"stamp","fs":100,"rot":-6,"off":3.6,"hold":1.9}],
#            ["cta",2.5]]}
# items 第 5 格（orig／cta 是第 4、3 格）是選用的「特效 opt」。不寫就照 preset 自動輪替；preset 也沒有就是舊版效果。
# 座標一律寫「Reels 座標」（寬 1080、影片區 y=430~1510），程式會換算到 FB／YT。
# 特效代號：python scripts/fx_library.py list   或 references/特效清單.md
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ENC, run_ffmpeg, write_ass, subtitles_filter, SKILL_DIR, fit_fs
import fx_library as F

S = json.load(open(sys.argv[1], encoding="utf-8"))
os.chdir(os.path.dirname(os.path.abspath(sys.argv[1])))
LAY = {
 "reels": dict(W=1080,H=1920,crop="720:720:280:0",fgw=1080,fgh=1080,fx=0,fy=430,ks=1.0,big=(540,960,104),small=(540,250,76),sub_y=1545,sub_fs=54,cta_y=720,burn=True,title_end=None),
 "fb":    dict(W=1080,H=1350,crop="720:720:280:0",fgw=980,fgh=980,fx=50,fy=150,ks=0.9,big=(540,640,96),small=(540,78,60),sub_y=1160,sub_fs=50,cta_y=420,burn=True,title_end=None),
 "yt":    dict(W=1920,H=1080,crop="1280:720:0:0",fgw=1920,fgh=1080,fx=0,fy=0,ks=1.1,big=(960,520,110),small=(960,50,54),sub_y=None,sub_fs=50,cta_y=420,burn=False,title_end=4.5)}
N = S["layout"]; L = LAY[N]; W, H = L["W"], L["H"]
def kmap(x, y):
    sx, sy = 280 + x*720/1080, (y-430)*720/1080
    if N == "yt": return int(sx*1.5), int(sy*1.5)
    return int(L["fx"] + (sx-280)*L["fgw"]/720), int(L["fy"] + sy*L["fgh"]/720)

# 0) 特效預設
P = {}
if S.get("preset"):
    cfgp = S.get("fx_config") or os.path.join(SKILL_DIR, "references", "特效設定.json")
    P = json.load(open(cfgp, encoding="utf-8")).get(S["preset"], {})
LOOK = S.get("look", P.get("look", "none"))
TRS = P.get("transitions", ["cut"]); MOVES = P.get("moves", ["push_in", "pull_out"])
TSTY = P.get("text_styles", ["gold"]); TFX = P.get("text_fx", ["stamp"])
AUTO_SFX = S.get("auto_sfx", P.get("auto_sfx", False)); SFXV = P.get("sfx_volume", 0.45)
VFX_ALL = P.get("vfx_all", [])
def opt_of(it):
    n = {"vo": 5, "orig": 4, "cta": 3}[it[0]]
    return it[n-1] if len(it) >= n and isinstance(it[n-1], dict) else {}
def tr_sec(tid):
    return (F.TRANSITIONS.get(tid) or F.SPECIAL_TR.get(tid) or {}).get("sec", 0.4) or 0

# 1) 排時間軸
segs, subs, keys, annos, sfx, t = [], [], [], [], [], 0.0
ki = 0
for n_it, it in enumerate(S["items"]):
    op = opt_of(it); f0 = len(segs)
    if it[0] == "vo":
        a, b, lines = S["vo_lines"][it[1]]; dur = (b-a) + 0.2; vis = it[2]; tot = sum(d for _, d in vis)
        mv = op.get("move"); mv = mv if isinstance(mv, list) else [mv] * len(vis)
        for j, (st, d) in enumerate(vis):
            segs.append(dict(kind="vo", src=st, dur=d*dur/tot, move=mv[j] if j < len(mv) and mv[j] else MOVES[(f0 + j) % len(MOVES)],
                             speed=op.get("speed", 1.0), look=op.get("look", LOOK), vfx=list(VFX_ALL) + (op.get("vfx", []) if j == 0 or op.get("vfx_all") else [])))
        segs[f0]["vo"] = (a, b-a); step = (b-a)/len(lines)
        for k, ln in enumerate(lines): subs.append((t+k*step, t+(k+1)*step+0.05, "Sub", ln))
        kw = it[3] if len(it) > 3 else None
    elif it[0] == "orig":
        st, d, lines = S["orig"][it[1]]; dur = d
        segs.append(dict(kind="orig", src=st, dur=d, move=op.get("move") if isinstance(op.get("move"), str) else MOVES[f0 % len(MOVES)],
                         speed=1.0, look=op.get("look", LOOK), vfx=list(VFX_ALL) + op.get("vfx", [])))
        for a, b, ln in lines: subs.append((t+a, t+b, "Orig", ln))
        kw = it[2] if len(it) > 2 and isinstance(it[2], dict) and "text" in it[2] else None
    else:
        dur = it[1]; segs.append(dict(kind="cta", dur=dur, vfx=[], look="none")); kw = None
    # 轉場：opt 指定 > preset 輪替（每句換一次；第一句不用）
    tid = op.get("tr")
    if tid is None and n_it > 0 and P.get("tr_every", "sentence") == "sentence":
        tid = TRS[(n_it - 1) % len(TRS)]
    if n_it == 0 or not tid:
        tid = "cut"
    segs[f0]["tr"] = tid
    if tid in F.SPECIAL_TR:
        if tid == "flash": segs[f0]["vfx"] = ["flash_in"] + segs[f0]["vfx"]
        if tid == "punch" and segs[f0]["kind"] != "cta": segs[f0]["move"] = "snap_zoom"
        if tid == "lines": segs[f0]["vfx"] = ["flash_in"] + segs[f0]["vfx"]; annos.append((t, t + 0.4, "lines", {}))
        if tid == "whip": segs[f0]["vfx"] = ["shake"] + segs[f0]["vfx"]
    if AUTO_SFX and tid not in ("cut", "fade", "dissolve", "fadeslow", "fadeblack", "fadegrays"):
        sfx.append(("boom" if tid == "lines" else "whoosh", max(t - 0.18, 0)))
    if kw:
        kw = dict(kw)
        kw.setdefault("style", TSTY[ki % len(TSTY)]); kw.setdefault("fx", TFX[ki % len(TFX)]); ki += 1
        o = kw.get("off", 0.12); keys.append((t+o, min(t+o+kw.get("hold", 1.6), t+dur+0.3), kw))
        if AUTO_SFX:
            sfx.append(({"stamp": "stamp", "slam": "boom", "type": "type"}.get(kw["fx"], "pop"), t + o))
    for an in op.get("anno", []):
        o = an.get("off", 0.2); annos.append((t+o, min(t+o+an.get("hold", 1.8), t+dur+0.2), an["id"], an))
        if AUTO_SFX:
            s0 = {"red_box": "ding", "circle": "ding", "counter": "coin", "price": "coin", "rating": "sparkle", "steps": "pop", "checklist": "correct",
                  "confetti": "tada", "coin_rain": "coin", "pin": "pop", "check_x": "correct" if an.get("ok", True) else "wrong", "cta": "click",
                  "countdown": "drum", "heart": "bubble", "sparkle": "sparkle", "badge": "pop", "scan": "riser"}.get(an["id"])
            if s0: sfx.append((s0, t + o))
    for nm, o in op.get("sfx", []):
        sfx.append((nm, t + o))
    t += dur
total = t; has_cta = any(s["kind"] == "cta" for s in segs)
# 有 xfade 轉場的段：前一段多讀 T 秒當重疊
starts = []; t = 0.0
for i, s in enumerate(segs):
    starts.append(t); t += s["dur"]
    x = (F.TRANSITIONS.get(s.get("tr", "cut")) or {}).get("x") if s.get("tr") not in F.SPECIAL_TR else ("hblur" if s.get("tr") == "whip" else None)
    s["xf"] = x; s["T"] = min(tr_sec(s["tr"]) if s["tr"] != "whip" else 0.3, s["dur"] * 0.6, 0.8) if x else 0
    s["ext"] = 0.0
for i in range(1, len(segs)):
    if segs[i]["T"]:
        segs[i-1]["ext"] = segs[i]["T"]

# 2) 畫面＋原聲＋音樂
inp, fc = [], []
def add(a): inp.extend(a); return len([x for x in inp if x == "-i"]) - 1
bg = add(["-stream_loop","-1","-i",S["bgm"]]); auds, mus = [], []
NORM = "format=yuv420p,fps=30,settb=AVTB,setsar=1"
for i, s in enumerate(segs):
    d = s["dur"]; dv = d + s["ext"]; t0 = starts[i]
    if s["kind"] == "cta":
        if S.get("cta_clip"):
            k = add(["-t",f"{dv+0.1:.3f}","-i",S["cta_clip"]])
            has_a = subprocess.run(["ffprobe","-v","error","-select_streams","a","-show_entries","stream=index","-of","csv=p=0",S["cta_clip"]],capture_output=True,text=True).stdout.strip()
            aud = f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,apad,atrim=duration={d:.3f}[a{i}]" if has_a else f"anullsrc=r=48000:cl=stereo,atrim=duration={d:.3f}[a{i}]"
            fc += [f"[{k}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},{NORM},tpad=stop_mode=clone:stop_duration=2,trim=duration={dv:.3f},setpts=PTS-STARTPTS[s{i}]", aud]
        else:
            fc += [f"color=c=0x8B1A1A:s={W}x{H}:d={dv:.3f}:r=30,{NORM}[s{i}]", f"anullsrc=r=48000:cl=stereo,atrim=duration={d:.3f}[a{i}]"]
        bv = 0.40
    else:
        sp = s.get("speed", 1.0) or 1.0
        k = add(["-ss",f"{s['src']:.3f}","-t",f"{dv*sp+0.15:.3f}","-i",S["src"]])
        z, zx, zy = F.move_expr(s.get("move") or ("push_in" if i % 2 == 0 else "pull_out"), int(dv * 30))
        look = F.LOOKS.get(s.get("look") or "none", F.LOOKS["none"])["vf"]
        chain = f"[{k}:v]setpts=(PTS-STARTPTS)/{sp},fps=30,split[v{i}a][v{i}b];" \
                f"[v{i}a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.22[g{i}];" \
                f"[v{i}b]crop={L['crop']},zoompan=z='{z}':d=1:x='{zx}':y='{zy}':s={L['fgw']}x{L['fgh']}:fps=30[f{i}];" \
                f"[g{i}][f{i}]overlay={L['fx']}:{L['fy']},{look},tpad=stop_mode=clone:stop_duration=1,trim=duration={dv:.3f},setpts=PTS-STARTPTS"
        for j, vf in enumerate(s.get("vfx", [])):
            p = {}
            if vf == "mosaic" and s.get("mosaic"):
                bx, by, bw, bh = s["mosaic"]; (x0, y0), (x1, y1) = kmap(bx, by), kmap(bx+bw, by+bh); p = {"box": [x0, y0, x1-x0, y1-y0]}
            chain += f"[x{i}_{j}];[x{i}_{j}]" + F.vfx_chain(vf, dv, W, H, p)
        fc.append(chain + f",{NORM}[s{i}]")
        if s["kind"] == "orig":
            fc.append(f"[{k}:a]asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,atrim=duration={d:.3f},afade=t=in:d=0.06,afade=t=out:st={d-0.1:.3f}:d=0.1,apad,atrim=duration={d:.3f}[a{i}]"); bv = 0.08
        else:
            fc.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={d:.3f}[a{i}]"); bv = 0.20
    fc.append(f"[{bg}:a]atrim=start={t0:.3f}:duration={d:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,volume={bv}[m{i}]")
    auds.append(f"[a{i}]"); mus.append(f"[m{i}]")
# 畫面串接：有轉場用 xfade（offset = 該段起點），沒有就 concat
acc = "[s0]"
for i in range(1, len(segs)):
    s = segs[i]; out = f"[c{i}]"
    if s["xf"]:
        x = s["xf"]; xf = f"transition=custom:expr='{x[5:]}'" if x.startswith("expr:") else f"transition={x}"
        fc.append(f"{acc}[s{i}]xfade={xf}:duration={s['T']:.3f}:offset={starts[i]:.3f}{out}")
    else:
        fc.append(f"{acc}[s{i}]concat=n=2:v=1:a=0{out}")
    acc = out
fc.append(f"{acc}null[cv]")
fc.append(f"{''.join(auds)}concat=n={len(segs)}:v=0:a=1[ca]")
# 3) 旁白放到正確時間點
vos = []
for i, s in enumerate(segs):
    if s.get("vo"):
        a, d = s["vo"]; k = add(["-ss",f"{a:.3f}","-t",f"{d:.3f}","-i",S["vo"]]); ms = int(starts[i]*1000)+40
        fc.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=1.15,adelay={ms}|{ms}[vo{i}]"); vos.append(f"[vo{i}]")
# 音效
sfx_dir = os.path.join(SKILL_DIR, "assets", "sfx"); missing = [n for n, _ in sfx if not os.path.exists(os.path.join(sfx_dir, f"{n}.wav"))]
if missing:
    F.make_sfx(sfx_dir, only=set(missing))
for j, (nm, tt) in enumerate(sfx):
    if tt >= total - 0.05: continue
    k = add(["-i", os.path.join(sfx_dir, f"{nm}.wav")]); ms = int(tt * 1000)
    fc.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={SFXV},adelay={ms}|{ms}[fx{j}]"); vos.append(f"[fx{j}]")
fc.append(f"{''.join(mus)}concat=n={len(mus)}:v=0:a=1[bgm]")
fc.append(f"[ca]{''.join(vos)}[bgm]amix=inputs={len(vos)+2}:duration=first:dropout_transition=0:normalize=0,acompressor=threshold=-18dB:ratio=3:attack=5:release=120,loudnorm=I=-12.5:TP=-1.0:LRA=9,afade=t=out:st={total-0.6:.3f}:d=0.6[a]")
# 4) 字幕、標題、重點字、標註、片尾（ASS）
ev = []; be = total-2.5 if has_cta else total; t1, t2 = S["title"]
(bx, by, bf), (sx, sy, sf) = L["big"], L["small"]
MAXW = int(W * 0.88)   # 文字最寬只到畫面 88%，避免不同長寬版面超出邊框
bf = min(fit_fs(t1, bf, MAXW / 1.2), fit_fs(t2, bf, MAXW / 1.2))   # 開場會放大到 120%
sf = fit_fs(t1 + t2, sf, MAXW)
ev.append((0, 1.6, "Title", f"{{\\an5\\pos({bx},{by})\\fs{bf}\\fscx120\\fscy120\\t(0,200,\\fscx100\\fscy100)}}{t1}\\N{{\\c&H0035C8FF&}}{t2}"))
ev.append((1.6, L["title_end"] or be, "Title", f"{{\\an5\\pos({sx},{sy})\\fs{sf}}}{t1}{{\\c&H0035C8FF&}}{t2}"))
if L["burn"]:
    ev += [(a, b, st, f"{{\\an8\\pos({W//2},{L['sub_y']})\\fs{fit_fs(tx, L['sub_fs'], MAXW)}}}{tx}") for a, b, st, tx in subs]
for a, b, kw in keys:
    x, y = kmap(kw["x"], kw["y"]); ks = L["ks"]
    st = {"Stamp": "stamp", "Key": "gold", "KeyW": "white"}.get(kw["style"], kw["style"])
    room = 2 * min(x, W - x) * 0.94   # 重點字以 x 為中心，左右都不能出框
    ev += F.text_event(kw["fx"], st, kw["text"], a, b, x, y, ks, fs=fit_fs(kw["text"], int(kw.get("fs", 130) * ks), room), rot=kw.get("rot", 0))
ctx = dict(W=W, H=H, ks=L["ks"], mp=kmap)
for a, b, aid, p in annos:
    ev += F.anno_events(aid, a, b, p, ctx)
if has_cta and not S.get("cta_clip"):
    y0, c = L["cta_y"], W//2; cl = S["cta"]
    for dy, fs, txt in [(0,190,cl[0]),(160,52,cl[1]),(290,76,"{\\c&H0035C8FF&}"+cl[2]),(400,52,cl[3]),(475,52,cl[4])]:
        ev.append((be, total, "C", f"{{\\an5\\pos({c},{y0+dy})\\fs{fit_fs(txt, fs, MAXW)}}}{txt}"))
ASS = os.path.splitext(S["out"])[0] + ".ass"
write_ass(ASS, W, H, F.STYLE_LINES(W, H, L["sub_fs"]), ev)
fc.append(f"[cv]{subtitles_filter(ASS)},fade=t=out:st={total-0.4:.3f}:d=0.4[v]")
if S.get("srt"):
    f = lambda x: f"{int(x//3600):02d}:{int(x%3600//60):02d}:{int(x%60):02d},{int(round((x%1)*1000)):03d}"
    open(S["srt"],"w",encoding="utf-8").write("".join(f"{j}\n{f(a)} --> {f(b)}\n{tx}\n\n" for j, (a, b, _, tx) in enumerate(subs, 1)))
run_ffmpeg(inp + ["-filter_complex",";".join(fc),"-map","[v]","-map","[a]","-t",f"{total:.3f}"] + ENC + [S["out"]])
os.remove(ASS)
print(S["out"], round(total, 1), "｜轉場", sum(1 for s in segs if s.get("tr") not in (None, "cut")), "｜標註", len(annos), "｜音效", len(sfx))
