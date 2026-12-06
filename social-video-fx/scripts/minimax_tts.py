"""MiniMax 國際版（api.minimax.io）配音：列出聲音、生成旁白。只用 Python 內建套件，不用另外安裝。

API key 讀取順序：環境變數 MINIMAX_API_KEY → ~/.hermes/.env 裡的 MINIMAX_API_KEY

  列出自己的聲音（複製／設計的）：
    python scripts/minimax_tts.py voices
  列出系統聲音並搜尋名字：
    python scripts/minimax_tts.py voices --system --find CEO
  生成旁白（一次生成整篇，句子之間用 <#1.5#> 停頓，之後用 split_vo.py 切句）：
    python scripts/minimax_tts.py say --voice <voice_id> --text-file script.txt --out vo.mp3 --speed 1.15
"""
import argparse, json, os, sys, urllib.request, urllib.error

BASE = "https://api.minimax.io/v1"


def api_key():
    k = os.environ.get("MINIMAX_API_KEY")
    if k:
        return k.strip()
    envf = os.path.join(os.path.expanduser("~"), ".hermes", ".env")
    if os.path.exists(envf):
        for line in open(envf, encoding="utf-8"):
            if line.strip().startswith("MINIMAX_API_KEY"):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("找不到 MINIMAX_API_KEY（環境變數或 ~/.hermes/.env）")


def post(path, body):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key()})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        sys.exit(f"MiniMax HTTP {e.code}: {e.read().decode('utf-8', 'ignore')[:500]}")


def check(res):
    br = res.get("base_resp", {})
    if br.get("status_code", 0) != 0:
        msg = {1004: "API key 錯誤或沒有權限", 1002: "太頻繁，稍後再試", 1039: "太頻繁，稍後再試",
               1008: "帳戶餘額／額度不足（API 額度可能跟網頁點數分開）", 2013: "參數錯誤"}.get(br.get("status_code"), "")
        sys.exit(f"MiniMax 錯誤 {br.get('status_code')}: {br.get('status_msg')} {msg}")
    return res


def voices(a):
    res = check(post("/get_voice", {"voice_type": "all"}))
    groups = [("voice_cloning", "複製的聲音"), ("voice_generation", "文字設計的聲音")]
    if a.system:
        groups.append(("system_voice", "系統聲音"))
    for key, label in groups:
        items = res.get(key) or []
        if a.find:
            items = [v for v in items if a.find.lower() in json.dumps(v, ensure_ascii=False).lower()]
        print(f"== {label}（{len(items)}）")
        for v in items:
            print(" ", v.get("voice_id"), "|", v.get("voice_name") or "", "|", (v.get("description") or [""])[0] if isinstance(v.get("description"), list) else v.get("description") or "")


def say(a):
    text = open(a.text_file, encoding="utf-8").read().strip() if a.text_file else a.text
    if not text:
        sys.exit("沒有文字")
    body = {"model": a.model, "text": text, "stream": False, "language_boost": a.lang, "output_format": "hex",
            "voice_setting": {"voice_id": a.voice, "speed": a.speed, "vol": 1, "pitch": a.pitch},
            "audio_setting": {"sample_rate": 44100, "bitrate": 128000, "format": "mp3", "channel": 1}}
    res = check(post("/t2a_v2", body))
    audio = res.get("data", {}).get("audio")
    if not audio:
        sys.exit("回傳沒有音檔：" + json.dumps(res, ensure_ascii=False)[:500])
    with open(a.out, "wb") as f:
        f.write(bytes.fromhex(audio))
    x = res.get("extra_info", {})
    print(f"{a.out}  長度 {x.get('audio_length', 0) / 1000:.1f} 秒  計費字數 {x.get('usage_characters')}")


p = argparse.ArgumentParser()
sp = p.add_subparsers(dest="cmd", required=True)
v = sp.add_parser("voices"); v.add_argument("--system", action="store_true"); v.add_argument("--find")
s = sp.add_parser("say")
s.add_argument("--voice", required=True); s.add_argument("--out", required=True)
s.add_argument("--text"); s.add_argument("--text-file")
s.add_argument("--speed", type=float, default=1.15); s.add_argument("--pitch", type=int, default=0)
s.add_argument("--model", default="speech-2.8-hd"); s.add_argument("--lang", default="Chinese")
a = p.parse_args()
voices(a) if a.cmd == "voices" else say(a)
