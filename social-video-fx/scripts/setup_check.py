"""檢查這台電腦（或 AI 的雲端環境）能不能剪出「完整配音＋特效」的影片，缺什麼就告訴你怎麼裝。

用法：
  python scripts/setup_check.py           一般檢查（給人看）
  python scripts/setup_check.py --json    輸出 JSON（給 AI 讀，用來一步一步帶使用者安裝）
  python scripts/setup_check.py --fix     自動補做不需要安裝的項目（例如重新產生音效檔）

每一項分成三級：
  必要  沒有就剪不了
  完整  沒有也能剪，但少了某個功能（AI 配音、自動字幕、動態片尾卡…）
  選用  加分功能
"""
import importlib.util, json, os, platform, re, shutil, subprocess, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import FONT_DIR, SKILL_DIR

OS = {"Windows": "windows", "Darwin": "mac"}.get(platform.system(), "linux")
OS_NAME = {"windows": "Windows", "mac": "Mac", "linux": "Linux／雲端環境"}[OS]
ARGS = set(sys.argv[1:])
items = []


def add(key, level, name, ok, what, install=None, detail=""):
    items.append(dict(key=key, level=level, name=name, ok=bool(ok), what=what, detail=detail,
                      install=(install or {}).get(OS) or (install or {}).get("all") or ""))


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return ""


PIP = "python -m pip install" if OS == "windows" else "python3 -m pip install"

# ── 必要 ──
py_ok = sys.version_info >= (3, 9)
add("python", "必要", "Python 3.9 以上", py_ok, "執行剪片程式", {
    "windows": "winget install -e --id Python.Python.3.12   （裝完關掉 PowerShell 重開）",
    "mac": "brew install python",
    "linux": "sudo apt update && sudo apt install -y python3 python3-pip"},
    detail=platform.python_version())

ff = shutil.which("ffmpeg") and shutil.which("ffprobe")
add("ffmpeg", "必要", "FFmpeg（影音處理工具）", ff, "剪接、字幕、混音、輸出", {
    "windows": "winget install -e --id Gyan.FFmpeg   （裝完關掉 PowerShell 重開）",
    "mac": "brew install ffmpeg   （沒有 brew 先到 https://brew.sh 安裝 Homebrew）",
    "linux": "sudo apt update && sudo apt install -y ffmpeg"},
    detail=(run(["ffmpeg", "-version"]).splitlines() or [""])[0][:60] if ff else "")

if ff:
    flt = run(["ffmpeg", "-hide_banner", "-filters"])
    need_f = ["subtitles", "zoompan", "xfade", "loudnorm", "silencedetect", "drawtext"]
    miss = [f for f in need_f if not re.search(rf"\s{f}\s", flt)]
    add("ffmpeg_filters", "必要", "FFmpeg 特效功能（字幕 libass、轉場 xfade…）", not miss,
        "字卡、轉場、運鏡、音量標準化", {
            "windows": "winget install -e --id Gyan.FFmpeg   （這個版本功能齊全）",
            "mac": "brew reinstall ffmpeg",
            "linux": "sudo apt install -y ffmpeg   （或下載 https://johnvansickle.com/ffmpeg/ 的完整版）"},
        detail="缺：" + "、".join(miss) if miss else "全部都有")

fonts = [f for f in os.listdir(FONT_DIR) if f.lower().endswith((".ttc", ".otf", ".ttf"))] if os.path.isdir(FONT_DIR) else []
add("fonts", "必要", "中文字型", len(fonts) >= 4, "字幕與字卡", {
    "all": "重新下載這個技能包；或到 Google Fonts 下載 Noto Sans TC、Noto Serif TC 放進 assets/fonts/"},
    detail=f"{len(fonts)} 個")

SFX_DIR = os.path.join(SKILL_DIR, "assets", "sfx")
sfx = [f for f in os.listdir(SFX_DIR) if f.endswith(".wav")] if os.path.isdir(SFX_DIR) else []
if len(sfx) < 20 and "--fix" in ARGS and ff:
    run([sys.executable, os.path.join(SKILL_DIR, "scripts", "fx_library.py"), "sfx"])
    sfx = [f for f in os.listdir(SFX_DIR) if f.endswith(".wav")] if os.path.isdir(SFX_DIR) else []
add("sfx", "必要", "20 種音效", len(sfx) >= 20, "咻、叮、滋滋等音效", {
    "all": "執行 python scripts/setup_check.py --fix（會用程式自動產生，不用下載）"}, detail=f"{len(sfx)} 個")

# ── 完整（配音、字幕、片尾）──
key = os.environ.get("MINIMAX_API_KEY") or any(
    os.path.exists(p) and "MINIMAX_API_KEY" in open(p, encoding="utf-8", errors="ignore").read()
    for p in [os.path.expanduser("~/.hermes/.env"), os.path.join(SKILL_DIR, ".env")])
add("minimax_key", "完整", "【付費配音】MiniMax API 金鑰", key, "最像真人的 AI 旁白（可複製聲音）；和免費配音二選一即可", {
    "all": "1. 到 https://platform.minimax.io 註冊並登入（國際版）→ 2. 左側 API Keys → Create new secret key"
           "（直接網址：https://platform.minimax.io/user-center/basic-information/interface-key）→ "
           "3. 複製金鑰，設成環境變數 MINIMAX_API_KEY（Hermes：寫進 ~/.hermes/.env，一行 MINIMAX_API_KEY=你的金鑰）。"
           "按量計費的金鑰可用語音；月租方案的金鑰在 Billing > M Plan，要確認方案有含語音。"
           "金鑰等於密碼，不要貼到公開的地方。不想用就改「自己錄音」或用其他配音網站做 mp3。"})

net = False
try:
    urllib.request.urlopen("https://api.minimax.io", timeout=6)
    net = True
except urllib.error.HTTPError:
    net = True
except Exception:
    net = False
add("network", "完整", "【付費配音】能連到 MiniMax 伺服器", net, "付費配音要連網", {
    "all": "這個環境不能連外網（Claude／ChatGPT 雲端常見）。改用：在 minimax.io 網頁做好 mp3 上傳、或自己錄音。"})

edge = importlib.util.find_spec("edge_tts") is not None
add("edge_tts", "完整", "【免費配音】edge-tts（微軟線上語音）", edge,
    "免費、台灣腔自然的 AI 旁白（要連網；非官方管道，可能隨時失效）；和付費配音二選一即可",
    {"all": f"{PIP} edge-tts   （裝完跑 python scripts/free_tts.py voices 測試能不能連線）"})

fw = importlib.util.find_spec("faster_whisper") is not None
cc = importlib.util.find_spec("opencc") is not None
add("whisper", "完整", "faster-whisper＋OpenCC（自動字幕、對時間）", fw and cc,
    "自己錄的旁白自動切句對字幕、素材沒字幕時聽出內容",
    {"all": f"{PIP} faster-whisper opencc-python-reimplemented   （第一次使用會再下載約 500MB 的語音模型，需要連網）"},
    detail=("" if fw else "缺 faster-whisper ") + ("" if cc else "缺 opencc"))

node_v = run(["node", "--version"]).strip() if shutil.which("node") else ""
node_ok = bool(re.match(r"v(\d+)", node_v)) and int(re.match(r"v(\d+)", node_v).group(1)) >= 22
add("node", "完整", "Node.js 22 以上（動態片尾卡）", node_ok and (shutil.which("npx") or shutil.which("npx.cmd")),
    "HyperFrames 動態片尾地址卡（沒有就用靜態片尾卡）", {
        "windows": "winget install -e --id OpenJS.NodeJS.LTS   （裝完關掉 PowerShell 重開）",
        "mac": "brew install node",
        "linux": "curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt install -y nodejs"},
    detail=node_v)

chrome_paths = [os.environ.get("HYPERFRAMES_BROWSER_PATH", ""),
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
browser = any(p and os.path.exists(p) for p in chrome_paths) or any(
    shutil.which(b) for b in ("google-chrome", "chromium", "chromium-browser", "chrome"))
add("browser", "完整", "Chrome 或 Edge 瀏覽器（動態片尾卡）", browser, "HyperFrames 用瀏覽器把動畫轉成影片", {
    "all": "安裝 Google Chrome（https://www.google.com/chrome ）；或裝好 Node.js 後執行 npx --yes hyperframes@0.9 browser ensure"})

# ── 選用 ──
add("ytdlp", "選用", "yt-dlp（下載參考影片）", shutil.which("yt-dlp") or importlib.util.find_spec("yt_dlp"),
    "從網址下載客戶喜歡的參考影片來分析風格", {"all": f"{PIP} yt-dlp   （IG／FB 常需要登入，下載失敗就改用螢幕錄影）"})

# ── 輸出 ──
need_bad = [i for i in items if i["level"] == "必要" and not i["ok"]]
ok_of = {i["key"]: i["ok"] for i in items}
voice_ok = (ok_of["minimax_key"] and ok_of["network"]) or ok_of["edge_tts"]
full_bad = [i for i in items if i["level"] == "完整" and not i["ok"]
            and not (voice_ok and i["key"] in ("minimax_key", "network", "edge_tts"))]
summary = ("可以剪出完整配音＋特效的影片" if not need_bad and not full_bad else
           "可以剪特效影片，但有些功能要補裝" if not need_bad else "還不能剪片，先補裝「必要」項目")
if "--json" in ARGS:
    print(json.dumps(dict(os=OS_NAME, summary=summary, voice_ready=bool(voice_ok), items=items), ensure_ascii=False, indent=1))
    sys.exit(0)

print(f"系統：{OS_NAME}｜Python {platform.python_version()}\n")
for lv in ("必要", "完整", "選用"):
    print(f"【{lv}】")
    for i in [x for x in items if x["level"] == lv]:
        mark = "OK" if i["ok"] else ("缺" if lv != "選用" else "選用")
        print(f"  [{mark}] {i['name']}" + (f"（{i['detail']}）" if i["detail"] else ""))
    print()
print("結論：" + summary)
todo = need_bad + full_bad + [i for i in items if i["level"] == "選用" and not i["ok"]]
if todo:
    print("\n要補的項目（照順序一項一項來，每裝完一項再跑一次這個檢查）：")
    for n, i in enumerate(todo, 1):
        print(f"\n{n}. [{i['level']}] {i['name']} → 用途：{i['what']}\n   安裝：{i['install']}")
    print("\n沒裝「完整」項目時的替代做法：")
    print("  ・付費、免費配音都不能用 → 自己錄音（技能會給錄音稿）；或用電腦內建語音 free_tts.py --engine system；或在任何配音網站做好 mp3")
    print("  ・沒有自動字幕 → 給錄音稿，AI 依停頓切句")
    print("  ・沒有動態片尾卡 → 自動改用靜態片尾卡")
