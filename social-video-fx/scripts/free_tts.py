"""免費旁白配音：不用申請金鑰、不用付費。輸出格式和付費版（minimax_tts.py＋split_vo.py）一樣，可以直接接剪片。

兩種引擎：
  edge    （預設）微軟 Edge「大聲朗讀」的線上語音，台灣腔自然，需要連網。
          要先安裝：pip install edge-tts
          注意：這是非官方的免費管道，微軟可能隨時改規則或停用；商業用途的授權沒有明確說明。
  system  電腦內建語音，不用連網、不用安裝，但聲音比較機械。
          Windows：要有「中文（台灣）」語音（設定 → 時間與語言 → 語音 → 新增語音）
          Mac：內建「美佳 Meijia」台灣腔女聲
          Linux：需要 espeak-ng（sudo apt install espeak-ng），聲音最機械

用法：
  python scripts/free_tts.py voices                         列出可用的中文聲音（edge）
  python scripts/free_tts.py say --text-file script.txt --out vo.mp3
        [--engine edge|system] [--voice zh-TW-HsiaoChenNeural] [--rate +12%] [--gap 1.5]

script.txt：一行一句旁白（L1、L2…照順序），空行會略過。
輸出：vo.mp3（句子之間留 --gap 秒空白），並印出 vo_lines 時間 {"L1":[起,迄],…}，
      可以直接填進 video_build.py 的 spec（字幕文字自己補）。也可以照付費版流程再跑 split_vo.py。

台灣腔推薦聲音（edge）：
  zh-TW-HsiaoChenNeural  女聲，明亮自然（預設）
  zh-TW-HsiaoYuNeural    女聲，較年輕
  zh-TW-YunJheNeural     男聲，穩重
"""
import argparse, asyncio, json, os, platform, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import need

p = argparse.ArgumentParser()
sub = p.add_subparsers(dest="cmd", required=True)
sub.add_parser("voices")
s = sub.add_parser("say")
s.add_argument("--text-file", required=True)
s.add_argument("--out", default="vo.mp3")
s.add_argument("--engine", choices=["edge", "system"], default="edge")
s.add_argument("--voice", default="zh-TW-HsiaoChenNeural")
s.add_argument("--rate", default="+12%", help="語速，例如 +10%、+15%、-5%（edge）")
s.add_argument("--gap", type=float, default=1.5, help="句子之間的空白秒數")
a = p.parse_args()


def edge_mod():
    try:
        import edge_tts
        return edge_tts
    except ImportError:
        sys.exit("缺套件：pip install edge-tts   （或改用 --engine system 電腦內建語音）")


if a.cmd == "voices":
    et = edge_mod()
    try:
        vs = asyncio.run(et.list_voices())
    except Exception as e:
        sys.exit(f"連不到微軟語音服務（{type(e).__name__}）。這個環境可能不能連外網；改用 --engine system，或自己錄音。")
    for v in vs:
        if v["Locale"].startswith("zh-"):
            print(f'{v["ShortName"]:32s} {v["Gender"]:6s} {v["Locale"]}')
    sys.exit(0)

need("ffmpeg")
lines = [l.strip() for l in open(a.text_file, encoding="utf-8") if l.strip()]
if not lines:
    sys.exit("script.txt 是空的")
tmp = tempfile.mkdtemp(prefix="freetts_")


def tts_edge(text, out):
    et = edge_mod()
    try:
        asyncio.run(et.Communicate(text, a.voice, rate=a.rate).save(out))
    except Exception as e:
        sys.exit(f"edge 配音失敗（{type(e).__name__}: {str(e)[:80]}）。可能是不能連網或微軟改了規則；改用 --engine system，或自己錄音。")


def tts_system(text, out_wav):
    osn = platform.system()
    if osn == "Windows":
        ps = ("Add-Type -AssemblyName System.Speech;"
              "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
              "$v=$s.GetInstalledVoices()|?{$_.VoiceInfo.Culture.Name -like 'zh-TW*'}|select -First 1;"
              "if(-not $v){$v=$s.GetInstalledVoices()|?{$_.VoiceInfo.Culture.Name -like 'zh-*'}|select -First 1};"
              "if(-not $v){exit 3};$s.SelectVoice($v.VoiceInfo.Name);$s.Rate=1;"
              f"$s.SetOutputToWaveFile('{out_wav}');$s.Speak([IO.File]::ReadAllText('{out_wav}.txt'));$s.Dispose()")
        open(out_wav + ".txt", "w", encoding="utf-8").write(text)
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps])
        if r.returncode == 3:
            sys.exit("這台 Windows 沒有中文語音：設定 → 時間與語言 → 語音 → 新增語音 → 選「中文（台灣）」，裝完再試。")
    elif osn == "Darwin":
        aiff = out_wav[:-4] + ".aiff"
        subprocess.run(["say", "-v", "Meijia", "-r", "200", "-o", aiff, text], check=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", aiff, out_wav], check=True)
    else:
        if not shutil.which("espeak-ng"):
            sys.exit("Linux 需要 espeak-ng：sudo apt install espeak-ng（聲音很機械，建議改用 edge 或自己錄音）")
        subprocess.run(["espeak-ng", "-v", "cmn", "-s", "190", "-w", out_wav, text], check=True)
    if not os.path.exists(out_wav) or os.path.getsize(out_wav) < 1000:
        sys.exit("電腦內建語音沒有產生聲音，請改用 edge 或自己錄音。")


def dur(f):
    import wave
    with wave.open(f, "rb") as w:
        return w.getnframes() / float(w.getframerate())


parts = []
for i, t in enumerate(lines, 1):
    raw = os.path.join(tmp, f"L{i}.mp3" if a.engine == "edge" else f"L{i}.wav")
    (tts_edge if a.engine == "edge" else tts_system)(t, raw)
    wav = os.path.join(tmp, f"L{i}_n.wav")   # 統一格式＋去頭尾靜音
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-af",
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
                    "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", wav], check=True)
    parts.append(wav)
    print(f"L{i} 完成：{t}")

gap = os.path.join(tmp, "gap.wav")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                "-t", str(a.gap), gap], check=True)
lst, t0, vo = os.path.join(tmp, "list.txt"), 0.0, {}
with open(lst, "w", encoding="utf-8") as f:
    for i, w in enumerate(parts, 1):
        d = dur(w)
        vo[f"L{i}"] = [round(t0, 2), round(t0 + d, 2)]
        f.write(f"file '{w}'\n")
        t0 += d
        if i < len(parts):
            f.write(f"file '{gap}'\n")
            t0 += a.gap
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-b:a", "192k", a.out], check=True)
shutil.rmtree(tmp, ignore_errors=True)
print(f"\n輸出：{a.out}（{t0:.1f} 秒，{len(parts)} 句）")
print("vo_lines 時間：" + json.dumps(vo, ensure_ascii=False))
