"""短影音特效庫：轉場、調色、運鏡、畫面特效、字卡動畫、標註圖卡、音效。

全部用 FFmpeg 濾鏡＋ASS 字幕向量圖做出來，不需要另外安裝軟體。
分類參考 EditKin 攻略站的特效清單（只參考名稱與用途，程式是自己寫的）。

用法（給人看的）：
  python scripts/fx_library.py list            列出全部特效（中文名、代號、白話說法）
  python scripts/fx_library.py find 紅框        用白話找特效
  python scripts/fx_library.py sfx             產生全部音效到 assets/sfx/
  python scripts/fx_library.py md > 特效清單.md  輸出 Markdown 清單

用法（給 video_build.py）：
  LOOKS[id]["vf"]                         調色濾鏡字串
  TRANSITIONS[id]                         轉場（xfade 名稱或自訂公式）
  MOVES[id]                               zoompan 運鏡公式
  vfx_chain(id, d, W, H, p)               畫面特效濾鏡（單一輸入→單一輸出）
  text_event(fx, style, text, a, b, x, y, ks, W, H)   字卡動畫 → ASS 事件
  anno_events(id, a, b, p, ctx)           標註圖卡 → ASS 事件列表
  STYLE_LINES(W, H, sub_fs)               ASS 樣式（含所有字卡樣式）
"""
import json, math, os, random, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
SFX_DIR = os.path.join(SKILL_DIR, "assets", "sfx")

# ───────────────────────── 1. 調色 LOOKS ─────────────────────────
# vf 套在已合成好的畫面上；強度都偏保守，避免食物變色
LOOKS = {
 "none":            dict(name="原色不調", ali="不調色 原色", vf="null"),
 "food_warm":       dict(name="美食・暖香食慾", ali="美食 暖色 食慾 好吃 燒烤 炙燒", vf="eq=contrast=1.06:saturation=1.16:gamma=0.98,colorbalance=rs=0.05:gs=0.01:bs=-0.05:rm=0.04:bm=-0.04:rh=0.02:bh=-0.03,unsharp=5:5:0.4"),
 "food_bright":     dict(name="美食・明亮乾淨", ali="明亮 乾淨 甜點 咖啡廳", vf="eq=brightness=0.04:contrast=1.04:saturation=1.10,colorbalance=rs=0.02:bs=-0.02:rh=0.02,unsharp=5:5:0.3"),
 "food_amber":      dict(name="美食・暖琥珀", ali="琥珀 暖黃 老派 燉滷", vf="eq=contrast=1.08:saturation=1.08,colortemperature=temperature=4600:mix=0.55,unsharp=5:5:0.3"),
 "glossy":          dict(name="油亮質感", ali="油亮 光澤 醬汁 晶瑩", vf="eq=contrast=1.12:saturation=1.12:gamma=0.96,unsharp=7:7:0.8,curves=preset=increase_contrast"),
 "travel_clear":    dict(name="旅遊・清透空氣", ali="清透 空氣感 日系 清新", vf="eq=brightness=0.05:contrast=0.96:saturation=0.92,colorbalance=bs=0.03:bh=0.02,curves=all='0/0.04 0.5/0.56 1/1'"),
 "golden_hour":     dict(name="金色時刻", ali="夕陽 黃金時刻 溫暖 浪漫", vf="eq=contrast=1.05:saturation=1.10,colortemperature=temperature=4200:mix=0.7,colorbalance=rh=0.06:bh=-0.06"),
 "forest_calm":     dict(name="森林靜綠", ali="綠色 自然 森林 戶外", vf="eq=saturation=0.95,colorbalance=gs=0.04:gm=0.03:bh=-0.02,curves=all='0/0.03 0.5/0.5 1/0.97'"),
 "night_neon":      dict(name="夜景・霓虹", ali="夜景 霓虹 夜市 賽博", vf="eq=contrast=1.15:saturation=1.30:gamma=0.92,colorbalance=bs=0.08:rh=0.05:bh=0.04"),
 "teal_orange":     dict(name="電影青橙", ali="電影感 青橙 城市 大片", vf="eq=contrast=1.08:saturation=1.08,colorbalance=rs=-0.06:bs=0.08:rh=0.08:bh=-0.08"),
 "tech_cool":       dict(name="科技・冷調精準", ali="冷調 科技 儀器 精準 診所", vf="eq=contrast=1.06:saturation=0.90,colortemperature=temperature=8200:mix=0.5,unsharp=5:5:0.4"),
 "product_white":   dict(name="產品高級白", ali="高級白 電商 產品 乾淨診所", vf="eq=brightness=0.06:contrast=1.02:saturation=0.88,colortemperature=temperature=7200:mix=0.4"),
 "vlog_soft":       dict(name="Vlog・柔和底片", ali="柔和 底片 vlog 日常", vf="curves=all='0/0.06 0.5/0.52 1/0.94',eq=saturation=0.90,noise=alls=6:allf=t"),
 "daylight":        dict(name="自然日光", ali="日光 自然 白天 戶外", vf="eq=brightness=0.03:contrast=1.03:saturation=1.03,colortemperature=temperature=6000:mix=0.3"),
 "teaching":        dict(name="教學・清晰中性", ali="教學 中性 清楚 醫師衛教", vf="eq=contrast=1.04:saturation=0.98,unsharp=5:5:0.5"),
 "hype_vivid":      dict(name="高能・鮮豔", ali="鮮豔 高能 活潑 年輕", vf="eq=contrast=1.12:saturation=1.38,vibrance=intensity=0.25"),
 "film_cream":      dict(name="奶油底片", ali="奶油 溫柔 底片 文青", vf="curves=all='0/0.07 0.5/0.53 1/0.95',colorbalance=rs=0.03:bs=-0.03:rh=0.03:bh=-0.04,eq=saturation=0.88"),
 "soft_peach":      dict(name="柔霧蜜桃", ali="蜜桃 粉嫩 少女 醫美 柔霧", vf="curves=all='0/0.06 0.5/0.55 1/0.97',colorbalance=rs=0.05:bs=0.02:rm=0.03:bm=0.01,eq=saturation=0.92"),
 "pastel_air":      dict(name="空氣粉彩", ali="粉彩 夢幻 清淡", vf="curves=all='0/0.10 0.5/0.57 1/0.95',eq=saturation=0.80:brightness=0.03"),
 "documentary":     dict(name="溫暖紀實", ali="紀實 紀錄片 故事 老店", vf="eq=contrast=1.06:saturation=0.85,colorbalance=rs=0.03:gs=0.02:bs=-0.04,vignette=PI/5"),
 "old_shop":        dict(name="懷舊老店", ali="懷舊 復古 老店 古早 黑白泛黃", vf="colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131,eq=contrast=1.05,noise=alls=10:allf=t,vignette=PI/4"),
 "cny_red":         dict(name="年節紅金", ali="過年 年節 紅色 喜氣 送禮", vf="eq=contrast=1.08:saturation=1.20,colorbalance=rs=0.06:rm=0.05:bm=-0.04:rh=0.03:gh=0.02:bh=-0.05"),
 "dense_print":     dict(name="深色印刷感", ali="深色 質感 高級 暗調", vf="eq=contrast=1.14:brightness=-0.03:saturation=0.92,vignette=PI/4.5"),
 "moonlit":         dict(name="月光鋼藍", ali="冷 藍 夜晚 月光", vf="eq=contrast=1.08:saturation=0.80,colortemperature=temperature=9500:mix=0.6"),
 "mono":            dict(name="銀灰黑白", ali="黑白 單色 回憶", vf="hue=s=0,eq=contrast=1.12"),
 "retro_vhs":       dict(name="復古 VHS", ali="vhs 錄影帶 復古 90年代", vf="eq=saturation=1.25:contrast=1.05,rgbashift=rh=3:bh=-3,noise=alls=14:allf=t,curves=preset=vintage"),
}

# ───────────────────────── 2. 轉場 TRANSITIONS ─────────────────────────
# 值：(中文名, 白話別名, xfade 名稱或 'expr:自訂公式', 建議秒數)
_X = lambda n, a, x, s=0.4: dict(name=n, ali=a, x=x, sec=s)
TRANSITIONS = {
 "cut":          _X("直接切", "硬切 不要轉場", None, 0),
 "fade":         _X("淡入淡出", "淡化 溶接 柔和", "fade", 0.45),
 "dissolve":     _X("顆粒溶接", "溶解 顆粒", "dissolve", 0.5),
 "fadeblack":    _X("暗場淡出淡入", "黑場 章節 換段落", "fadeblack", 0.6),
 "fadewhite":    _X("亮白閃切", "閃白 亮閃 成果揭示 驚喜", "fadewhite", 0.3),
 "fadegrays":    _X("黑白過渡", "回憶 灰階", "fadegrays", 0.6),
 "fadefast":     _X("快淡", "快速淡化", "fadefast", 0.3),
 "fadeslow":     _X("情緒慢淡", "慢淡 情緒", "fadeslow", 0.8),
 "slideleft":    _X("向左滑接", "左滑 方向 滑動", "slideleft", 0.35),
 "slideright":   _X("向右滑接", "右滑", "slideright", 0.35),
 "slideup":      _X("向上滑接", "上滑", "slideup", 0.35),
 "slidedown":    _X("向下滑接", "下滑", "slidedown", 0.35),
 "smoothleft":   _X("柔和左滑", "柔滑 左", "smoothleft", 0.45),
 "smoothright":  _X("柔和右滑", "柔滑 右", "smoothright", 0.45),
 "smoothup":     _X("柔和上滑", "柔滑 上", "smoothup", 0.45),
 "smoothdown":   _X("柔和下滑", "柔滑 下", "smoothdown", 0.45),
 "coverleft":    _X("覆蓋左推", "推入 覆蓋", "coverleft", 0.35),
 "coverright":   _X("覆蓋右推", "推入 右", "coverright", 0.35),
 "coverup":      _X("覆蓋上推", "推入 上", "coverup", 0.35),
 "coverdown":    _X("覆蓋下推", "推入 下", "coverdown", 0.35),
 "revealleft":   _X("揭開向左", "揭開 拉開", "revealleft", 0.35),
 "revealright":  _X("揭開向右", "揭開 右", "revealright", 0.35),
 "revealup":     _X("揭開向上", "揭開 上", "revealup", 0.35),
 "revealdown":   _X("揭開向下", "揭開 下", "revealdown", 0.35),
 "wipeleft":     _X("色塊掃換左", "掃換 擦除", "wipeleft", 0.4),
 "wiperight":    _X("色塊掃換右", "掃換 右", "wiperight", 0.4),
 "wipeup":       _X("液面上升", "液面 上升 倒滿", "wipeup", 0.5),
 "wipedown":     _X("顏料滴落", "滴落 往下", "wipedown", 0.5),
 "wipetl":       _X("斜角掃換↖", "斜角 對角", "wipetl", 0.4),
 "wipetr":       _X("斜角掃換↗", "斜角", "wipetr", 0.4),
 "wipebl":       _X("斜角掃換↙", "斜角", "wipebl", 0.4),
 "wipebr":       _X("斜角掃換↘", "斜角", "wipebr", 0.4),
 "diagtl":       _X("斜切掃換↖", "斜切", "diagtl", 0.45),
 "diagtr":       _X("斜切掃換↗", "斜切", "diagtr", 0.45),
 "diagbl":       _X("斜切掃換↙", "斜切", "diagbl", 0.45),
 "diagbr":       _X("斜切掃換↘", "斜切", "diagbr", 0.45),
 "circleopen":   _X("圓形擴散", "圓形 打開 光圈 揭曉", "circleopen", 0.5),
 "circleclose":  _X("圓形收合", "圓形 收", "circleclose", 0.5),
 "circlecrop":   _X("光圈快門", "快門 光圈", "circlecrop", 0.6),
 "rectcrop":     _X("方框收放", "方框", "rectcrop", 0.5),
 "horzopen":     _X("布幕拉開", "布幕 開幕 拉開", "horzopen", 0.5),
 "horzclose":    _X("布幕拉合", "布幕 合上", "horzclose", 0.5),
 "vertopen":     _X("左右開門", "開門 十字", "vertopen", 0.5),
 "vertclose":    _X("左右關門", "關門", "vertclose", 0.5),
 "radial":       _X("時鐘掃換", "時鐘 雷達 旋轉", "radial", 0.5),
 "pixelize":     _X("馬賽克閃切", "馬賽克 像素", "pixelize", 0.5),
 "hblur":        _X("水平模糊甩切", "甩 模糊 甩鏡 whip", "hblur", 0.35),
 "zoomin":       _X("衝擊拉近", "拉近 推近 衝擊", "zoomin", 0.4),
 "squeezeh":     _X("水平擠壓", "擠壓", "squeezeh", 0.4),
 "squeezev":     _X("垂直擠壓", "擠壓 上下", "squeezev", 0.4),
 "distance":     _X("扭曲溶接", "扭曲 夢境", "distance", 0.5),
 "hlslice":      _X("條帶洗牌左", "條帶 切片 百葉", "hlslice", 0.5),
 "hrslice":      _X("條帶洗牌右", "條帶", "hrslice", 0.5),
 "vuslice":      _X("柱狀掃換上", "柱狀 等化器", "vuslice", 0.5),
 "vdslice":      _X("柱狀掃換下", "柱狀", "vdslice", 0.5),
 "hlwind":       _X("橫風吹散左", "風 吹散", "hlwind", 0.5),
 "hrwind":       _X("橫風吹散右", "風", "hrwind", 0.5),
 "vuwind":       _X("直風吹散上", "風 上", "vuwind", 0.5),
 "vdwind":       _X("直風吹散下", "風 下", "vdwind", 0.5),
 # 自訂公式（P 從 1 變到 0；A=前段 B=後段）
 "diamond":      _X("菱形擴散", "菱形", "expr:if(lt(abs(X/W-0.5)+abs(Y/H-0.5),(1-P)*1.05),B,A)", 0.5),
 "checker":      _X("棋盤翻轉", "棋盤 方塊拼換 格子", "expr:if(gt(1-P,0.2+0.5*mod(floor(X/(W/6))+floor(Y/(H/10)),2)),B,A)", 0.5),
 "blinds":       _X("百葉窗", "百葉", "expr:if(gt(mod(Y,H/8)/(H/8),P),B,A)", 0.5),
 "zigzag":       _X("鋸齒分界", "鋸齒", "expr:if(gt(X/W+0.06*abs(mod(Y/(H/12),2)-1),P*1.15),A,B)", 0.45),
 "wave":         _X("波浪分界", "波浪 水波", "expr:if(gt(Y/H+0.04*sin(X/W*12.56),(1-P)*1.1-0.05),A,B)", 0.5),
 "ripple":       _X("漣漪擴散", "漣漪 水波紋", "expr:if(lt(hypot(X-W/2,Y-H/2)/hypot(W/2,H/2)+0.03*sin(hypot(X-W/2,Y-H/2)/18),(1-P)*1.1),B,A)", 0.6),
}
# 特殊轉場（不是 xfade，在後段開頭疊效果；video_build 會處理）
SPECIAL_TR = {
 "flash":   dict(name="衝擊閃光", ali="閃光 爆點 成果 亮閃 證據快閃", sec=0.25),
 "punch":   dict(name="推近切入", ali="語意推近 重點推近 快速推近", sec=0.3),
 "lines":   dict(name="集中線轉場", ali="集中線 漫畫 爆點", sec=0.35),
 "whip":    dict(name="甩鏡轉場", ali="甩入 甩鏡 能量滑接", sec=0.3),
}

# ───────────────────────── 3. 運鏡 MOVES（zoompan）─────────────────────────
# N = 本段總影格數；on = 目前影格
MOVES = {
 "push_in":    dict(name="緩推鏡頭", ali="緩推 推近 呼吸感 慢慢放大", z="min(1+0.0016*on,1.25)", x="iw/2-(iw/zoom/2)", y="ih/2-(ih/zoom/2)"),
 "pull_out":   dict(name="緩拉鏡頭", ali="拉遠 縮小 拉開", z="max(1.18-0.0016*on,1)", x="iw/2-(iw/zoom/2)", y="ih/2-(ih/zoom/2)"),
 "still":      dict(name="固定不動", ali="不動 靜止 固定", z="1", x="0", y="0"),
 "punch_in":   dict(name="重點推近", ali="重點 推近 關鍵字 放大 衝擊", z="if(lt(on,5),1+0.04*on,1.2)", x="iw/2-(iw/zoom/2)", y="ih/2-(ih/zoom/2)"),
 "snap_zoom":  dict(name="衝擊回縮", ali="回縮 彈 衝擊回彈", z="if(lt(on,8),1.3-0.0375*on,1)", x="iw/2-(iw/zoom/2)", y="ih/2-(ih/zoom/2)"),
 "push_settle":dict(name="推近回穩", ali="推近回穩 穩定", z="1+0.18*(1-exp(-on/10))", x="iw/2-(iw/zoom/2)", y="ih/2-(ih/zoom/2)"),
 "pan_left":   dict(name="空間側移←", ali="側移 平移 左移 橫搖", z="1.18", x="(iw-iw/zoom)*(1-on/{N})", y="ih/2-(ih/zoom/2)"),
 "pan_right":  dict(name="空間側移→", ali="側移 右移", z="1.18", x="(iw-iw/zoom)*on/{N}", y="ih/2-(ih/zoom/2)"),
 "pan_up":     dict(name="由下往上", ali="上移 往上 直搖", z="1.18", x="iw/2-(iw/zoom/2)", y="(ih-ih/zoom)*(1-on/{N})"),
 "pan_down":   dict(name="由上往下", ali="下移 往下", z="1.18", x="iw/2-(iw/zoom/2)", y="(ih-ih/zoom)*on/{N}"),
 "pulse":      dict(name="心跳脈動", ali="心跳 節拍 脈動 跳動", z="1.06+0.04*sin(on/30*2*PI*2)", x="iw/2-(iw/zoom/2)", y="ih/2-(ih/zoom/2)"),
 "drift_push": dict(name="斜推續動", ali="斜推 續動 漂移", z="min(1.05+0.0012*on,1.2)", x="(iw-iw/zoom)*(0.3+0.4*on/{N})", y="(ih-ih/zoom)*(0.6-0.2*on/{N})"),
}

def move_expr(mid, N):
    m = MOVES.get(mid) or MOVES["push_in"]
    return tuple(m[k].replace("{N}", str(max(N, 1))) for k in ("z", "x", "y"))

# ───────────────────────── 4. 畫面特效 VFX ─────────────────────────
# 每個回傳一段「單一輸入→單一輸出」的濾鏡鏈（逗號串接），可放在 [in]…[out] 之間
VFX = {
 "shake":        dict(name="衝擊震動", ali="震動 搖晃 爆點 地震"),
 "flash_in":     dict(name="開頭閃白", ali="閃白 閃一下 亮閃"),
 "black_in":     dict(name="開頭淡入", ali="淡入 從黑出現"),
 "blur_in":      dict(name="模糊變清楚", ali="模糊 對焦 清楚"),
 "glitch":       dict(name="故障切片", ali="故障 雜訊 glitch 科技"),
 "rgb_split":    dict(name="色差分離", ali="色差 分離 RGB"),
 "grain":        dict(name="柔和底片顆粒", ali="顆粒 底片 質感"),
 "vignette":     dict(name="柔和聚焦暗角", ali="暗角 聚焦 四周變暗"),
 "spotlight":    dict(name="聚光燈", ali="聚光燈 只亮中間 主角"),
 "bloom":        dict(name="高調柔光", ali="柔光 夢幻 發光 光暈"),
 "detail_pop":   dict(name="產品細節增強", ali="銳利 細節 清楚 質感"),
 "denoise":      dict(name="乾淨降噪", ali="降噪 雜訊 乾淨"),
 "letterbox":    dict(name="電影黑邊", ali="黑邊 寬螢幕 電影"),
 "mono_flash":   dict(name="黑白轉彩色", ali="黑白變彩色 回憶 甦醒"),
 "light_leak":   dict(name="光斑漏光", ali="漏光 光斑 溫暖 底片"),
 "halftone":     dict(name="黑白網點", ali="網點 漫畫 印刷"),
 "mirror":       dict(name="左右鏡像", ali="鏡像 翻轉 反過來"),
 "freeze":       dict(name="定格", ali="定格 暫停 停住"),
 "mosaic":       dict(name="局部馬賽克", ali="馬賽克 打碼 遮蔽 個資 車牌 臉"),
 "scanline":     dict(name="掃描線", ali="掃描線 螢幕 監視器"),
}

def vfx_chain(fid, d, W, H, p=None):
    p = p or {}
    if fid == "shake":
        a = p.get("amp", 18); s = p.get("sec", 0.6)
        return (f"scale={W+2*a}:{H+2*a},crop={W}:{H}:x='{a}+{a}*sin(t*61)*exp(-t*{3/s:.2f})':y='{a}+{a}*cos(t*47)*exp(-t*{3/s:.2f})'")
    if fid == "flash_in":
        return "fade=t=in:st=0:d=0.25:color=white"
    if fid == "black_in":
        return "fade=t=in:st=0:d=0.4"
    if fid == "blur_in":
        return "split[bA][bB];[bB]gblur=sigma=22,format=yuva420p,fade=t=out:st=0:d=0.45:alpha=1[bC];[bA][bC]overlay=format=auto"
    if fid == "glitch":
        return ("rgbashift=rh=14:bh=-14:gv=4:enable='lt(mod(t,0.9),0.12)+lt(t,0.18)',"
                "noise=alls=40:allf=t:enable='lt(mod(t,0.9),0.08)'")
    if fid == "rgb_split":
        return "rgbashift=rh=6:bh=-6"
    if fid == "grain":
        return "noise=alls=12:allf=t"
    if fid == "vignette":
        return "vignette=PI/4.5"
    if fid == "spotlight":
        return "vignette=angle=PI/2.6,eq=contrast=1.05"
    if fid == "bloom":
        return "format=gbrp,split[gA][gB];[gB]gblur=sigma=18[gC];[gA][gC]blend=all_mode=screen:all_opacity=0.3,format=yuv420p"
    if fid == "detail_pop":
        return "unsharp=7:7:1.0,eq=contrast=1.04"
    if fid == "denoise":
        return "hqdn3d=3:3:6:6"
    if fid == "letterbox":
        h = int(H * 0.11)
        return f"drawbox=x=0:y=0:w=iw:h={h}:c=black:t=fill,drawbox=x=0:y=ih-{h}:w=iw:h={h}:c=black:t=fill"
    if fid == "mono_flash":
        return "hue=s='min(t/0.9,1)'"
    if fid == "light_leak":
        return (f"null[lA];gradients=s={W}x{H}:c0=0xFF7A1Aff:c1=0x00000000:c2=0xFFC46Bff:n=3:speed=0.015:d={d+0.2:.2f}:r=30,"
                f"format=rgba,colorchannelmixer=aa=0.32[lC];[lA][lC]overlay=shortest=1:format=auto")
    if fid == "halftone":
        return "hue=s=0,eq=contrast=1.6,scale=iw/6:ih/6,scale=iw*6:ih*6:flags=neighbor"
    if fid == "mirror":
        return "hflip"
    if fid == "freeze":
        return "trim=end_frame=1,loop=loop=-1:size=1:start=0,setpts=N/30/TB"
    if fid == "mosaic":
        x, y, w, h = p.get("box", [W // 3, H // 3, W // 3, H // 6])
        return (f"split[mA][mB];[mB]crop={w}:{h}:{x}:{y},scale={max(2, w//24)}:{max(2, h//24)},scale={w}:{h}:flags=neighbor[mC];"
                f"[mA][mC]overlay={x}:{y}")
    if fid == "scanline":
        return "drawgrid=w=iw:h=4:t=1:c=black@0.25"
    return "null"

# ───────────────────────── 5. 字卡樣式與動畫 ─────────────────────────
# 樣式（ASS）：顏色 &HAABBGGRR
TEXT_STYLES = {
 "gold":    dict(name="金色書法大字", ali="金色 書法 老店 年節"),
 "white":   dict(name="白色粗黑", ali="白字 粗黑 簡單"),
 "stamp":   dict(name="紅底印章", ali="印章 紅底 蓋章"),
 "variety": dict(name="綜藝黃字", ali="綜藝 黃字 搞笑 誇張"),
 "neon":    dict(name="霓虹發光字", ali="霓虹 發光 夜晚"),
 "note":    dict(name="白底便條", ali="便條 白底 標籤"),
 "redbar":  dict(name="紅條白字", ali="紅條 新聞 快訊"),
 "pink":    dict(name="亮粉票券字", ali="粉紅 可愛 票券 醫美"),
 "cobalt":  dict(name="鈷藍系統字", ali="藍色 系統 科技"),
 "serif":   dict(name="雜誌襯線字", ali="雜誌 優雅 襯線 文青"),
 "elder":   dict(name="長輩大字", ali="長輩 大字 黑底白字 看得清楚"),
}

def STYLE_LINES(W, H, sub_fs=54):
    S, SB, SS = "Noto Sans CJK TC Bold", "Noto Sans CJK TC Black", "Noto Serif CJK TC Black"
    k = min(W, H) / 1080
    f = lambda n: int(n * k)
    rows = [
     ("Sub", S, sub_fs, "&H00FFFFFF", "&H00000000", "&H80000000", 1, 4, 1, 8),
     ("Orig", S, sub_fs, "&H0058D6FF", "&H00000000", "&H80000000", 1, 4, 1, 8),
     ("Key", SS, f(150), "&H0035C8FF", "&H00101060", "&H96000000", 1, 8, 4, 5),
     ("gold", SS, f(150), "&H0035C8FF", "&H00101060", "&H96000000", 1, 8, 4, 5),
     ("white", SB, f(130), "&H00FFFFFF", "&H00202020", "&H96000000", 1, 7, 3, 5),
     ("KeyW", SB, f(130), "&H00FFFFFF", "&H00202020", "&H96000000", 1, 7, 3, 5),
     ("stamp", SS, f(110), "&H00FFFFFF", "&H001E1EB4", "&H00000000", 3, 18, 0, 5),
     ("Stamp", SS, f(110), "&H00FFFFFF", "&H001E1EB4", "&H00000000", 3, 18, 0, 5),
     ("variety", SB, f(140), "&H0000E6FF", "&H00000000", "&H00000000", 1, 10, 6, 5),
     ("neon", SB, f(120), "&H00FFFFFF", "&H00FFE04A", "&H00FFE04A", 1, 5, 0, 5),
     ("note", SB, f(80), "&H00202020", "&H00F5F5F5", "&H00000000", 3, 16, 0, 5),
     ("redbar", SB, f(76), "&H00FFFFFF", "&H002020C8", "&H00000000", 3, 14, 0, 5),
     ("pink", SB, f(96), "&H00FFFFFF", "&H00B45AFF", "&H00000000", 3, 14, 0, 5),
     ("cobalt", SB, f(96), "&H00FFFFFF", "&H00C25012", "&H00000000", 3, 14, 0, 5),
     ("serif", SS, f(110), "&H00F0F5FA", "&H00202020", "&H96000000", 1, 3, 2, 5),
     ("elder", SB, f(86), "&H00FFFFFF", "&H00000000", "&H00000000", 3, 18, 0, 2),
     ("Title", SS, f(104), "&H00FFFFFF", "&H00101060", "&H96000000", 1, 7, 3, 5),
     ("C", "Noto Serif CJK TC Bold", f(60), "&H00FFFFFF", "&H00000000", "&H00000000", 1, 0, 0, 5),
     ("Draw", S, 20, "&H00FFFFFF", "&H00000000", "&H00000000", 1, 0, 0, 7),
     ("Label", SB, f(54), "&H00FFFFFF", "&H00000000", "&H64000000", 1, 3, 1, 5),
    ]
    return "\n".join(f"Style: {n},{fn},{fs},{c1},&H00FFFFFF,{c3},{c4},1,0,0,0,100,100,{2 if n in ('gold','Key','stamp','Stamp','Title') else 0},0,{bs},{o},{sh},{al},40,40,0,1"
                     for n, fn, fs, c1, c3, c4, bs, o, sh, al in rows)

TEXT_FX = {
 "pop":       dict(name="彈出", ali="彈出 跳出來"),
 "stamp":     dict(name="蓋章落下", ali="蓋章 印章 砰"),
 "slam":      dict(name="重擊落定", ali="重擊 砸下 大字"),
 "slide_l":   dict(name="左側滑入", ali="左邊滑入"),
 "slide_r":   dict(name="右側滑入", ali="右邊滑入"),
 "drop":      dict(name="落下回彈", ali="掉下來 落下"),
 "rise":      dict(name="上升浮現", ali="往上 浮現 上升"),
 "blur":      dict(name="模糊變清楚", ali="模糊 清楚 對焦"),
 "bounce":    dict(name="彈跳", ali="彈跳 Q彈 可愛"),
 "zoom_out":  dict(name="縱深推出", ali="從遠到近 推出 縱深"),
 "spin":      dict(name="旋轉登場", ali="旋轉 轉進來"),
 "flip":      dict(name="翻牌", ali="翻牌 翻轉 卡片"),
 "shake":     dict(name="顫抖平息", ali="顫抖 抖動 驚訝"),
 "heartbeat": dict(name="心跳脈動", ali="心跳 脈動 怦怦"),
 "flicker":   dict(name="霓虹閃爍", ali="閃爍 霓虹 一閃一閃"),
 "type":      dict(name="打字機", ali="打字 打字機 逐字 一個字一個字"),
 "cascade":   dict(name="逐字彈出", ali="逐字彈出 一字一字 跳出"),
 "wave":      dict(name="波浪字", ali="波浪 起伏"),
 "highlight": dict(name="螢光筆重點", ali="螢光筆 畫重點 底線 掃光"),
 "fade":      dict(name="淡入", ali="淡入 安靜 簡單"),
}

def _chars(t):
    return [c for c in t]

def text_event(fx, style, text, a, b, x, y, ks=1.0, fs=None, rot=0):
    """回傳 [(a,b,style,ass_text), ...]。x,y 是畫面實際座標（字中心）。"""
    m = int(500 * ks); fsz = f"\\fs{int(fs)}" if fs else ""
    base = f"\\an5{fsz}\\frz{rot}"
    out = lambda tag, body=text: [(a, b, style, f"{{{base}{tag}\\fad(0,150)}}{body}")]
    P = f"\\pos({x},{y})"
    if fx == "pop":    return out(P + "\\fscx170\\fscy170\\alpha&HFF&\\t(0,80,\\alpha&H00&)\\t(0,180,\\fscx100\\fscy100)")
    if fx == "slam":   return out(P + "\\fscx320\\fscy320\\alpha&HFF&\\t(0,90,\\alpha&H00&)\\t(0,120,\\fscx92\\fscy92)\\t(120,200,\\fscx100\\fscy100)")
    if fx == "slide_l":return out(f"\\move({x-m},{y},{x},{y},0,220)")
    if fx == "slide_r":return out(f"\\move({x+m},{y},{x},{y},0,220)")
    if fx == "drop":   return out(f"\\move({x},{y-int(220*ks)},{x},{y},0,200)\\t(200,260,\\fscy88)\\t(260,330,\\fscy100)")
    if fx == "rise":   return out(f"\\move({x},{y+int(90*ks)},{x},{y},0,300)\\alpha&HFF&\\t(0,300,\\alpha&H00&)")
    if fx == "blur":   return out(P + "\\blur18\\alpha&HFF&\\t(0,260,\\blur0\\alpha&H00&)")
    if fx == "bounce": return out(P + "\\fscx70\\fscy140\\t(0,110,\\fscx118\\fscy88)\\t(110,230,\\fscx96\\fscy104)\\t(230,320,\\fscx100\\fscy100)")
    if fx == "zoom_out":return out(P + "\\fscx20\\fscy20\\alpha&HFF&\\t(0,260,\\fscx100\\fscy100\\alpha&H00&)")
    if fx == "spin":   return out(P + f"\\frz{rot-200}\\fscx40\\fscy40\\t(0,320,\\frz{rot}\\fscx100\\fscy100)")
    if fx == "flip":   return out(P + "\\fry90\\t(0,300,\\fry0)")
    if fx == "shake":  return out(P + "".join(f"\\t({i*40},{i*40+40},\\frz{rot + (5 if i % 2 else -5) * (1 - i / 10):.1f})" for i in range(10)) + f"\\t(400,440,\\frz{rot})")
    if fx == "heartbeat":
        beats = int((b - a) / 0.55) + 1
        return out(P + "".join(f"\\t({int(i*550)},{int(i*550+90)},\\fscx115\\fscy115)\\t({int(i*550+90)},{int(i*550+250)},\\fscx100\\fscy100)" for i in range(beats)))
    if fx == "flicker":
        seq = [(0, 60, "FF"), (60, 120, "00"), (120, 170, "C0"), (170, 230, "00"), (380, 420, "A0"), (420, 470, "00")]
        return out(P + "\\alpha&HFF&" + "".join(f"\\t({s},{e},\\alpha&H{v}&)" for s, e, v in seq))
    if fx == "fade":   return [(a, b, style, f"{{{base}{P}\\fad(250,200)}}{text}")]
    if fx in ("type", "cascade", "wave"):
        cs = _chars(text); step = 70 if fx == "type" else 60; body = ""
        for i, c in enumerate(cs):
            t0 = i * step
            if fx == "type":    body += f"{{\\alpha&HFF&\\t({t0},{t0+1},\\alpha&H00&)}}{c}"
            if fx == "cascade": body += f"{{\\alpha&HFF&\\fscx40\\fscy40\\t({t0},{t0+80},\\alpha&H00&\\fscx125\\fscy125)\\t({t0+80},{t0+160},\\fscx100\\fscy100)}}{c}"
            if fx == "wave":    body += "".join([f"{{\\t({t0+k*600},{t0+k*600+300},\\fscy122)\\t({t0+k*600+300},{t0+k*600+600},\\fscy100)}}" for k in range(int((b-a)/0.6)+1)]) + c
        return [(a, b, style, f"{{{base}{P}\\fad(0,150)}}{body}")]
    if fx == "highlight":
        # 黃色螢光筆底線從左掃到右（向量圖），字在上層
        w = int(len(text) * (fs or 120 * ks) * 1.0); h = int((fs or 120 * ks) * 0.45)
        bar = (a, b, "Draw", f"{{\\an4\\pos({x - w//2},{y + int(h*0.45)})\\1c&H3CE6FF&\\1a&H50&\\bord0\\shad0\\p1\\fscx0\\t(0,350,\\fscx100)\\fad(0,150)}}m 0 0 l {w} 0 l {w} {h} l 0 {h}{{\\p0}}")
        return [bar, (a, b, style, f"{{{base}{P}\\fad(120,150)}}{text}")]
    # 預設：stamp（大→小蓋章）
    return out(P + "\\fscx230\\fscy230\\alpha&HFF&\\t(0,140,\\fscx100\\fscy100\\alpha&H00&)")

# ───────────────────────── 6. 標註圖卡 ANNOS（ASS 向量圖）─────────────────────────
ANNOS = {
 "red_box":     dict(name="紅框鎖定", ali="紅框 框起來 鎖定 重點位置", p="box=[x,y,w,h]"),
 "circle":      dict(name="紅圈圈起來", ali="圈起來 紅圈 圓圈", p="box=[x,y,w,h]"),
 "arrow":       dict(name="箭頭指示", ali="箭頭 指這裡 看這邊", p="x,y 箭頭尖端；angle 方向（0=指右，90=指下）；text 可加字"),
 "callout":     dict(name="拉線文字標註", ali="拉線 標註 說明 指物", p="x,y 目標點；text；side=left/right"),
 "pin":         dict(name="地點圖釘", ali="圖釘 地點 位置 在哪裡 定位", p="x,y；text 地名"),
 "tag":         dict(name="重點提示小卡", ali="小卡 提示 標籤 膠囊", p="x,y；text"),
 "steps":       dict(name="步驟清單卡", ali="步驟 1 2 3 清單 流程", p="items=[...]；x,y 左上"),
 "quote":       dict(name="金句引言卡", ali="金句 引言 名言 一句話", p="text；by 說話者"),
 "counter":     dict(name="數字跳動", ali="數字 跳動 計數 統計 數據", p="to=數字；from；prefix；suffix；x,y"),
 "progress":    dict(name="進度條", ali="進度 進度條 百分比", p="pct=0~100；text；x,y"),
 "compare":     dict(name="比較長條", ali="比較 長條 對比 前後", p="items=[[名稱,數值],...]"),
 "checklist":   dict(name="勾選清單", ali="打勾 清單 勾選 檢查", p="items=[...]"),
 "lines":       dict(name="漫畫集中線", ali="集中線 漫畫 爆點 震撼", p="（無）"),
 "speedlines":  dict(name="速度線", ali="速度線 衝刺 很快", p="（無）"),
 "lower_third": dict(name="人名資訊條", ali="人名 職稱 名牌 BAR 介紹", p="text 名字；sub 職稱"),
 "chapter":     dict(name="章節大數字", ali="章節 第一 第二 大數字", p="num；text"),
 "price":       dict(name="價格吊牌", ali="價格 價錢 售價 吊牌", p="text 例 $680；x,y"),
 "countdown":   dict(name="倒數計時", ali="倒數 3 2 1", p="n=3"),
 "rating":      dict(name="評分星星", ali="星星 評分 五顆星 推薦", p="stars=5；x,y"),
 "heart":       dict(name="愛心飄出", ali="愛心 喜歡 心 飄", p="x,y"),
 "sparkle":     dict(name="閃亮星星", ali="閃亮 亮晶晶 星星 bling", p="x,y"),
 "confetti":    dict(name="彩紙飄落", ali="彩紙 慶祝 恭喜 撒花", p="（無）"),
 "coin_rain":   dict(name="金幣雨", ali="金幣 發財 過年 紅包", p="（無）"),
 "bubble":      dict(name="對話泡泡", ali="對話 泡泡 說話 OS", p="x,y；text"),
 "sfx_word":    dict(name="效果音字", ali="效果音字 擬聲 咻 砰 滋滋", p="text 例 滋滋～；x,y"),
 "badge":       dict(name="爆炸標籤", ali="NEW 新品 限定 爆炸 標籤", p="text；x,y"),
 "location":    dict(name="地點卡片", ali="地點卡 店名 地址 位置卡", p="text 店名；sub 地址"),
 "food_card":   dict(name="美食卡", ali="美食卡 菜名 品項 介紹卡", p="text 菜名；sub 說明；price"),
 "cta":         dict(name="追蹤收藏按鈕", ali="追蹤 收藏 訂閱 按讚 按鈕", p="text 例 存起來"),
 "check_x":     dict(name="打勾打叉", ali="對 錯 打勾 打叉 正確 錯誤", p="ok=true/false；x,y"),
 "scan":        dict(name="科技掃描框", ali="掃描 科技 青光 偵測 儀器", p="box=[x,y,w,h]"),
}

def _ellipse(rx, ry):
    k = 0.5523
    return (f"m 0 {-ry} b {k*rx:.0f} {-ry} {rx} {-k*ry:.0f} {rx} 0 b {rx} {k*ry:.0f} {k*rx:.0f} {ry} 0 {ry} "
            f"b {-k*rx:.0f} {ry} {-rx} {k*ry:.0f} {-rx} 0 b {-rx} {-k*ry:.0f} {-k*rx:.0f} {-ry} 0 {-ry}")

def _rect(w, h, r=0):
    if not r:
        return f"m 0 0 l {w} 0 l {w} {h} l 0 {h}"
    return (f"m {r} 0 l {w-r} 0 b {w} 0 {w} 0 {w} {r} l {w} {h-r} b {w} {h} {w} {h} {w-r} {h} "
            f"l {r} {h} b 0 {h} 0 {h} 0 {h-r} l 0 {r} b 0 0 0 0 {r} 0")

def _star(R, r=None, n=5):
    r = r or R * 0.45; pts = []
    for i in range(2 * n):
        ang = -math.pi / 2 + i * math.pi / n; rr = R if i % 2 == 0 else r
        pts.append((rr * math.cos(ang), rr * math.sin(ang)))
    return "m " + " l ".join(f"{x:.0f} {y:.0f}" for x, y in pts)

def _heart(s):
    return (f"m 0 {-0.3*s:.0f} b {-0.2*s:.0f} {-0.62*s:.0f} {-0.75*s:.0f} {-0.45*s:.0f} {-0.5*s:.0f} 0 "
            f"l 0 {0.45*s:.0f} l {0.5*s:.0f} 0 b {0.75*s:.0f} {-0.45*s:.0f} {0.2*s:.0f} {-0.62*s:.0f} 0 {-0.3*s:.0f}")

def _d(a, b, tag, draw, layer_style="Draw"):
    return (a, b, layer_style, f"{{{tag}\\bord0\\shad0\\p1}}{draw}{{\\p0}}")

def _full_canvas(W, H):
    # 讓 \an7\pos(0,0) 的向量圖座標等於畫面座標（兩個 1px 角點撐住外框）
    return f"m 0 0 l 1 0 l 0 1 m {W} {H} l {W-1} {H} l {W} {H-1} "

def anno_events(aid, a, b, p, ctx):
    """ctx: dict(W,H,ks, mp=座標換算函式(x,y)->(x,y))；p 用 Reels 座標（寬1080、高1920）。"""
    W, H, ks = ctx["W"], ctx["H"], ctx.get("ks", 1.0)
    mp = ctx.get("mp", lambda x, y: (x, y)); s = lambda v: int(v * ks)
    x, y = mp(p.get("x", 540), p.get("y", 960))
    txt = p.get("text", ""); E = []
    GOLD, RED, WHITE, DARK = "&H35C8FF&", "&H2020E0&", "&HFFFFFF&", "&H202020&"
    if aid in ("red_box", "scan", "circle"):
        bx, by, bw, bh = p.get("box", [340, 760, 400, 300])
        x0, y0 = mp(bx, by); x1, y1 = mp(bx + bw, by + bh); w, h = x1 - x0, y1 - y0
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        if aid == "red_box":
            E.append((a, b, "Draw", f"{{\\an5\\pos({cx},{cy})\\1a&HFF&\\3c{RED}\\bord{s(9)}\\shad0\\fscx135\\fscy135\\3a&HFF&\\t(0,90,\\3a&H00&)\\t(0,200,\\fscx100\\fscy100)\\t(400,480,\\3a&H80&)\\t(480,560,\\3a&H00&)\\fad(0,150)\\p1}}{_rect(w, h, s(16))}{{\\p0}}"))
        elif aid == "circle":
            E.append((a, b, "Draw", f"{{\\an5\\pos({cx},{cy})\\1a&HFF&\\3c{RED}\\bord{s(9)}\\shad0\\fscx40\\fscy40\\3a&HFF&\\t(0,90,\\3a&H00&)\\t(0,220,\\fscx100\\fscy100)\\fad(0,150)\\p1}}{_ellipse(w//2, h//2)}{{\\p0}}"))
        else:  # scan：青色四角框＋掃描光
            c = s(80); t = s(14); col = "&HFFE040&"
            corners = (f"m 0 0 l {c} 0 l {c} {t} l {t} {t} l {t} {c} l 0 {c} "
                       f"m {w} 0 l {w} {c} l {w-t} {c} l {w-t} {t} l {w-c} {t} l {w-c} 0 "
                       f"m 0 {h} l 0 {h-c} l {t} {h-c} l {t} {h-t} l {c} {h-t} l {c} {h} "
                       f"m {w} {h} l {w-c} {h} l {w-c} {h-t} l {w-t} {h-t} l {w-t} {h-c} l {w} {h-c}")
            E.append(_d(a, b, f"\\an5\\pos({cx},{cy})\\1c{col}\\fscx120\\fscy120\\t(0,200,\\fscx100\\fscy100)\\fad(100,150)", corners))
            dur = int((b - a) * 1000)
            E.append(_d(a, b, f"\\an7\\1c{col}\\1a&H70&\\move({x0},{y0},{x0},{y1-s(6)},0,{min(dur,1200)})\\fad(100,150)", _rect(w, s(6))))
            if txt:
                E.append((a + 0.2, b, "cobalt", f"{{\\an1\\pos({x0},{y0-s(14)})\\fs{s(46)}\\fad(150,150)}}{txt}"))
        if txt and aid != "scan":
            E.append((a + 0.15, b, "redbar", f"{{\\an1\\pos({x0},{y0-s(14)})\\fs{s(50)}\\fad(150,150)}}{txt}"))
        return E
    if aid == "arrow":
        ang = p.get("angle", 90); L = s(p.get("len", 190)); t = s(26); hw = s(56); hl = s(70)
        draw = f"m 0 {-t} l {L-hl} {-t} l {L-hl} {-hw} l {L} 0 l {L-hl} {hw} l {L-hl} {t} l 0 {t}"
        rad = math.radians(ang); bx, by = x - math.cos(rad) * L, y - math.sin(rad) * L
        mx, my = bx - math.cos(rad) * s(60), by - math.sin(rad) * s(60)
        tag = f"\\an7\\org({bx:.0f},{by:.0f})\\frz{-ang}\\1c{RED}\\3c{WHITE}\\move({mx:.0f},{my:.0f},{bx:.0f},{by - t:.0f},0,220)"
        # 前後來回輕推
        tag += "".join(f"\\t({300+i*500},{550+i*500},\\fscx92)\\t({550+i*500},{800+i*500},\\fscx100)" for i in range(int((b-a)/0.5)))
        E.append((a, b, "Draw", f"{{{tag}\\bord{s(5)}\\shad0\\fad(0,150)\\p1}}{draw}{{\\p0}}"))
        if txt:
            tx, ty = bx - math.cos(rad) * s(80), by - math.sin(rad) * s(80) - s(40)
            E.append((a + 0.1, b, "note", f"{{\\an5\\pos({tx:.0f},{ty:.0f})\\fs{s(64)}\\fad(150,150)}}{txt}"))
        return E
    if aid == "callout":
        side = -1 if p.get("side", "right") == "left" else 1
        ex, ey = x + side * s(220), y - s(170)
        dot = _d(a, b, f"\\an5\\pos({x},{y})\\1c{GOLD}\\fscx0\\fscy0\\t(0,120,\\fscx100\\fscy100)\\fad(0,150)", _ellipse(s(16), s(16)))
        line = (a, b, "Draw", f"{{\\an7\\pos(0,0)\\1c{GOLD}\\bord0\\shad0\\clip({min(x,ex)-5},{ey-5},{min(x,ex)-5},{y+5})\\t(100,350,\\clip({min(x,ex)-5},{ey-5},{max(x,ex)+5},{y+5}))\\fad(0,150)\\p1}}"
                f"{_full_canvas(W,H)}m {x} {y-3} l {ex} {ey-3} l {ex} {ey+3} l {x} {y+3}{{\\p0}}")
        lab = (a + 0.3, b, "note", f"{{\\an{6 if side<0 else 4}\\pos({ex + side*s(10)},{ey})\\fs{s(64)}\\fad(150,150)}}{txt}")
        return [dot, line, lab]
    if aid == "pin":
        sz = s(70)
        body = f"m 0 {sz} l {-0.62*sz:.0f} {0.05*sz:.0f} b {-1.0*sz:.0f} {-0.55*sz:.0f} {-0.5*sz:.0f} {-1.05*sz:.0f} 0 {-1.05*sz:.0f} b {0.5*sz:.0f} {-1.05*sz:.0f} {1.0*sz:.0f} {-0.55*sz:.0f} {0.62*sz:.0f} {0.05*sz:.0f} l 0 {sz}"
        E.append((a, b, "Draw", f"{{\\an2\\pos({x},{y})\\1c{RED}\\3c{WHITE}\\bord{s(4)}\\shad0\\move({x},{y-s(160)},{x},{y},0,240)\\t(240,300,\\fscy85)\\t(300,380,\\fscy100)\\fad(0,150)\\p1}}{body}{{\\p0}}"))
        E.append(_d(a, b, f"\\an5\\pos({x},{y - int(1.1*sz)})\\1c{WHITE}\\move({x},{y-s(160)-int(1.1*sz)},{x},{y-int(1.1*sz)},0,240)\\fad(0,150)", _ellipse(int(sz*0.3), int(sz*0.3))))
        if txt:
            E.append((a + 0.25, b, "note", f"{{\\an4\\pos({x + s(70)},{y - sz})\\fs{s(66)}\\fad(150,150)}}{txt}"))
        return E
    if aid == "tag":
        return [(a, b, p.get("style", "pink"), f"{{\\an5\\pos({x},{y})\\fs{s(64)}\\fscx60\\fscy60\\alpha&HFF&\\t(0,90,\\alpha&H00&)\\t(0,180,\\fscx105\\fscy105)\\t(180,260,\\fscx100\\fscy100)\\fad(0,150)}}{txt}")]
    if aid in ("steps", "checklist"):
        items = p.get("items", ["第一步", "第二步", "第三步"]); x0, y0 = mp(p.get("x", 120), p.get("y", 760))
        gap = s(p.get("gap", 130)); every = p.get("every", 0.5)
        for i, it in enumerate(items):
            t0 = a + i * every; yy = y0 + i * gap
            if aid == "steps":
                E.append(_d(t0, b, f"\\an5\\pos({x0 + s(44)},{yy})\\1c{RED}\\fscx0\\fscy0\\t(0,160,\\fscx100\\fscy100)\\fad(0,150)", _ellipse(s(48), s(48))))
                E.append((t0, b, "white", f"{{\\an5\\pos({x0 + s(44)},{yy})\\fs{s(64)}\\bord0\\shad0\\fad(100,150)}}{i+1}"))
            else:
                E.append(_d(t0, b, f"\\an5\\pos({x0 + s(44)},{yy})\\1c{WHITE}\\fad(0,150)", _rect(s(70), s(70), s(12))))
                E.append((t0 + 0.15, b, "Draw", f"{{\\an5\\pos({x0 + s(44)},{yy})\\1c&H3CC83C&\\bord0\\shad0\\fscx0\\fscy0\\t(0,140,\\fscx120\\fscy120)\\t(140,220,\\fscx100\\fscy100)\\fad(0,150)\\p1}}m 0 {s(10)} l {s(14)} {s(26)} l {s(44)} {-s(14)} l {s(54)} {-s(4)} l {s(14)} {s(42)} l {-s(10)} {s(18)}{{\\p0}}"))
            E.append((t0, b, "note", f"{{\\an4\\move({x0 + s(150)},{yy},{x0 + s(110)},{yy},0,200)\\fs{s(72)}\\alpha&HFF&\\t(0,200,\\alpha&H00&)\\fad(0,150)}}{it}"))
        return E
    if aid == "quote":
        bw, bh = int(W * 0.84), s(330); cx, cy = mp(540, p.get("y", 1250))
        E.append(_d(a, b, f"\\an5\\pos({cx},{cy})\\1c&H101010&\\1a&H38&\\fscx90\\fscy90\\alpha&HFF&\\t(0,200,\\fscx100\\fscy100\\alpha&H38&)\\fad(0,200)", _rect(bw, bh, s(30))))
        E.append((a + 0.1, b, "gold", f"{{\\an7\\pos({cx - bw//2 + s(30)},{cy - bh//2 - s(40)})\\fs{s(190)}\\fad(150,150)}}“"))
        E.append((a + 0.2, b, "white", f"{{\\an5\\pos({cx},{cy - s(20)})\\fs{s(70)}\\fad(200,150)}}{txt}"))
        if p.get("by"):
            E.append((a + 0.4, b, "Label", f"{{\\an6\\pos({cx + bw//2 - s(40)},{cy + bh//2 - s(55)})\\fs{s(44)}\\1c{GOLD}\\fad(200,150)}}— {p['by']}"))
        return E
    if aid == "counter":
        v0, v1 = p.get("from", 0), p.get("to", 100); pre, suf = p.get("prefix", ""), p.get("suffix", "")
        dur = min(p.get("sec", 0.9), b - a); n = max(int(dur * 30), 2); st = p.get("style", "gold")
        for i in range(n):
            e = 1 - (1 - i / (n - 1)) ** 3; v = v0 + (v1 - v0) * e
            t0 = a + i / 30
            E.append((t0, t0 + 1 / 30 + 0.001, st, f"{{\\an5\\pos({x},{y})\\fs{s(p.get('fs',170))}}}{pre}{int(round(v)):,}{suf}"))
        E.append((a + dur, b, st, f"{{\\an5\\pos({x},{y})\\fs{s(p.get('fs',170))}\\t(0,80,\\fscx112\\fscy112)\\t(80,200,\\fscx100\\fscy100)\\fad(0,150)}}{pre}{v1:,}{suf}"))
        if txt:
            E.append((a, b, "Label", f"{{\\an5\\pos({x},{y + s(130)})\\fs{s(56)}\\fad(150,150)}}{txt}"))
        return E
    if aid == "progress":
        pct = p.get("pct", 80); bw, bh = int(W * 0.7), s(44); x0 = x - bw // 2
        E.append(_d(a, b, f"\\an4\\pos({x0},{y})\\1c{WHITE}\\1a&H90&\\fad(150,150)", _rect(bw, bh, bh // 2)))
        E.append(_d(a, b, f"\\an4\\pos({x0},{y})\\1c{GOLD}\\fscx0\\t(100,900,0.6,\\fscx{pct})\\fad(150,150)", _rect(bw, bh, bh // 2)))
        E.append((a, b, "Label", f"{{\\an5\\pos({x},{y - s(70)})\\fs{s(54)}\\fad(150,150)}}{txt} {pct}%"))
        return E
    if aid == "compare":
        items = p.get("items", [["養殖", 40], ["野生", 90]]); mx = max(v for _, v in items) or 1
        x0, y0 = mp(p.get("x", 160), p.get("y", 820)); bw = int(W * 0.62)
        for i, (nm, v) in enumerate(items):
            yy = y0 + i * s(150); col = GOLD if i == len(items) - 1 else "&HB0B0B0&"
            E.append((a, b, "Label", f"{{\\an4\\pos({x0},{yy - s(55)})\\fs{s(50)}\\fad(150,150)}}{nm}"))
            E.append(_d(a + i * 0.2, b, f"\\an4\\pos({x0},{yy})\\1c{col}\\fscx0\\t(0,700,0.5,\\fscx{100*v/mx:.0f})\\fad(0,150)", _rect(bw, s(56), s(12))))
            E.append((a + i * 0.2 + 0.7, b, "Label", f"{{\\an4\\pos({x0 + int(bw*v/mx) + s(16)},{yy})\\fs{s(52)}\\fad(150,150)}}{v}"))
        return E
    if aid in ("lines", "speedlines"):
        rnd = random.Random(7); E2 = []
        for k in range(int((b - a) / 0.08) + 1):
            t0 = a + k * 0.08; d = _full_canvas(W, H)
            for _ in range(46 if aid == "lines" else 30):
                if aid == "lines":
                    ang = rnd.uniform(0, 2 * math.pi); r0 = rnd.uniform(0.36, 0.52) * min(W, H); r1 = max(W, H)
                    wd = rnd.uniform(0.006, 0.02); cx, cy = W / 2, H / 2
                    p1 = (cx + r0 * math.cos(ang), cy + r0 * math.sin(ang))
                    p2 = (cx + r1 * math.cos(ang - wd), cy + r1 * math.sin(ang - wd)); p3 = (cx + r1 * math.cos(ang + wd), cy + r1 * math.sin(ang + wd))
                    d += f"m {p1[0]:.0f} {p1[1]:.0f} l {p2[0]:.0f} {p2[1]:.0f} l {p3[0]:.0f} {p3[1]:.0f} "
                else:
                    yy = rnd.uniform(0, H); ln = rnd.uniform(0.2, 0.5) * W; xx = rnd.uniform(-0.2, 1) * W; th = rnd.uniform(2, 6)
                    d += f"m {xx:.0f} {yy:.0f} l {xx+ln:.0f} {yy:.0f} l {xx+ln:.0f} {yy+th:.0f} l {xx:.0f} {yy+th:.0f} "
            E2.append((t0, min(t0 + 0.08, b), "Draw", f"{{\\an7\\pos(0,0)\\1c&HFFFFFF&\\1a&H{'30' if aid=='lines' else '70'}&\\bord0\\shad0\\p1}}{d}{{\\p0}}"))
        return E2
    if aid == "lower_third":
        x0, y0 = mp(p.get("x", 70), p.get("y", 1330)); bw = s(p.get("w", 620))
        E.append(_d(a, b, f"\\an7\\pos({x0},{y0})\\1c{RED}\\clip({x0},{y0},{x0},{y0+s(170)})\\t(0,260,\\clip({x0},{y0},{x0+bw+s(20)},{y0+s(170)}))\\fad(0,200)", _rect(bw, s(100), s(10))))
        E.append(_d(a, b, f"\\an7\\pos({x0},{y0 + s(100)})\\1c{WHITE}\\clip({x0},{y0},{x0},{y0+s(170)})\\t(80,340,\\clip({x0},{y0},{x0+bw+s(20)},{y0+s(170)}))\\fad(0,200)", _rect(int(bw*0.8), s(60), s(6))))
        E.append((a + 0.25, b, "white", f"{{\\an4\\pos({x0 + s(30)},{y0 + s(50)})\\fs{s(62)}\\bord0\\shad0\\fad(150,200)}}{txt}"))
        if p.get("sub"):
            E.append((a + 0.35, b, "white", f"{{\\an4\\pos({x0 + s(30)},{y0 + s(130)})\\fs{s(40)}\\1c&H202020&\\bord0\\shad0\\fad(150,200)}}{p['sub']}"))
        return E
    if aid == "chapter":
        E.append((a, b, "gold", f"{{\\an5\\pos({x},{y - s(60)})\\fs{s(300)}\\fscx60\\fscy60\\alpha&HFF&\\t(0,120,\\alpha&H00&)\\t(0,220,\\fscx100\\fscy100)\\fad(0,200)}}{p.get('num', 1):02d}"))
        if txt:
            E.append((a + 0.2, b, "white", f"{{\\an5\\pos({x},{y + s(130)})\\fs{s(80)}\\fad(150,200)}}{txt}"))
        return E
    if aid == "price":
        tw, th = s(330), s(140)
        tag = f"m {s(50)} 0 l {tw} 0 l {tw} {th} l {s(50)} {th} l 0 {th//2}"
        E.append(_d(a, b, f"\\an5\\pos({x},{y})\\frz{p.get('rot',-8)}\\1c{RED}\\org({x},{y-s(200)})\\frz-30\\t(0,250,\\frz{p.get('rot',-8)+4})\\t(250,420,\\frz{p.get('rot',-8)})\\fad(0,150)", tag))
        E.append((a, b, "white", f"{{\\an5\\pos({x + s(18)},{y})\\fs{s(76)}\\bord0\\shad0\\org({x},{y-s(200)})\\frz-30\\t(0,250,\\frz{p.get('rot',-8)+4})\\t(250,420,\\frz{p.get('rot',-8)})\\fad(0,150)}}{txt or '$680'}"))
        return E
    if aid == "countdown":
        n = p.get("n", 3); seg = (b - a) / n
        for i in range(n):
            t0 = a + i * seg
            E.append((t0, t0 + seg, "variety", f"{{\\an5\\pos({x},{y})\\fs{s(320)}\\fscx250\\fscy250\\alpha&HFF&\\t(0,90,\\alpha&H00&)\\t(0,160,\\fscx100\\fscy100)\\t({int(seg*1000)-150},{int(seg*1000)},\\alpha&HFF&)}}{n - i}"))
        return E
    if aid == "rating":
        n = p.get("stars", 5); gap = s(110); x0 = x - (n - 1) * gap // 2
        for i in range(n):
            t0 = a + i * 0.12
            E.append((t0, b, "Draw", f"{{\\an5\\pos({x0 + i*gap},{y})\\1c{GOLD}\\3c&H1060A0&\\bord{s(4)}\\shad0\\fscx0\\fscy0\\t(0,140,\\fscx125\\fscy125)\\t(140,240,\\fscx100\\fscy100)\\fad(0,150)\\p1}}{_star(s(50))}{{\\p0}}"))
        return E
    if aid in ("heart", "sparkle"):
        rnd = random.Random(3); E2 = []
        for i in range(p.get("n", 7)):
            t0 = a + i * 0.15; dx = rnd.randint(-s(120), s(120)); up = rnd.randint(s(250), s(450))
            draw = _heart(s(rnd.randint(50, 80))) if aid == "heart" else _star(s(rnd.randint(30, 55)), s(10), 4)
            col = "&H5A3CFF&" if aid == "heart" else rnd.choice([GOLD, WHITE])
            E2.append((t0, min(t0 + 1.2, b + 0.4), "Draw", f"{{\\an5\\move({x},{y},{x+dx},{y-up},0,1200)\\1c{col}\\bord0\\shad0\\fscx30\\fscy30\\t(0,200,\\fscx100\\fscy100)\\t(700,1200,\\alpha&HFF&)\\p1}}{draw}{{\\p0}}"))
        return E2
    if aid in ("confetti", "coin_rain"):
        rnd = random.Random(11); E2 = []; cols = ["&H3C3CFF&", GOLD, "&HFFC03C&", "&H50DC50&", "&HFF78DC&", WHITE]
        for i in range(p.get("n", 60 if aid == "confetti" else 40)):
            t0 = a + rnd.uniform(0, max(b - a - 0.8, 0.1)); xx = rnd.randint(0, W); dur = rnd.randint(1200, 2200)
            if aid == "confetti":
                draw = _rect(s(rnd.randint(14, 24)), s(rnd.randint(24, 40))); col = rnd.choice(cols)
            else:
                draw = _ellipse(s(30), s(30)); col = GOLD
            E2.append((t0, min(t0 + dur / 1000, b + 1), "Draw", f"{{\\an5\\move({xx},{-s(40)},{xx + rnd.randint(-s(150), s(150))},{H + s(60)},0,{dur})\\1c{col}\\3c&H1070C0&\\bord{s(3) if aid=='coin_rain' else 0}\\shad0\\frz{rnd.randint(0,360)}\\t(0,{dur},\\frz{rnd.randint(360,900)}\\fry{rnd.randint(180,720)})\\p1}}{draw}{{\\p0}}"))
        return E2
    if aid == "bubble":
        bw, bh = max(s(80) * len(txt) // 1 + s(80), s(260)), s(150)
        shape = _rect(bw, bh, s(40)) + f" m {s(60)} {bh-2} l {s(40)} {bh + s(60)} l {s(130)} {bh-2}"
        E.append(_d(a, b, f"\\an7\\pos({x - bw//2},{y - bh//2})\\1c{WHITE}\\fscx0\\fscy0\\org({x - bw//2 + s(40)},{y + bh//2 + s(60)})\\t(0,180,\\fscx105\\fscy105)\\t(180,260,\\fscx100\\fscy100)\\fad(0,150)", shape))
        E.append((a + 0.12, b, "note", f"{{\\an5\\pos({x},{y})\\fs{s(66)}\\3c&HFFFFFF&\\fad(120,150)}}{txt}"))
        return E
    if aid == "sfx_word":
        return [(a, b, "variety", f"{{\\an5\\pos({x},{y})\\fs{s(p.get('fs',130))}\\frz{p.get('rot',-10)}\\fscx30\\fscy30\\t(0,120,\\fscx130\\fscy130)\\t(120,220,\\fscx100\\fscy100)"
                 + "".join(f"\\t({260+i*120},{320+i*120},\\frz{p.get('rot',-10)+4})\\t({320+i*120},{380+i*120},\\frz{p.get('rot',-10)})" for i in range(int((b-a)/0.12)))
                 + f"\\fad(0,150)}}{txt or '滋滋～'}")]
    if aid == "badge":
        E.append((a, b, "Draw", f"{{\\an5\\pos({x},{y})\\1c&H00E6FF&\\3c&H2020E0&\\bord{s(6)}\\shad0\\fscx0\\fscy0\\t(0,160,\\fscx115\\fscy115)\\t(160,260,\\fscx100\\fscy100)\\t(0,{int((b-a)*1000)},\\frz-40)\\fad(0,150)\\p1}}{_star(s(120), s(92), 14)}{{\\p0}}"))
        E.append((a + 0.1, b, "white", f"{{\\an5\\pos({x},{y})\\fs{s(58)}\\1c&H2020E0&\\bord0\\shad0\\frz-10\\fad(100,150)}}{txt or 'NEW'}"))
        return E
    if aid in ("location", "food_card"):
        bw, bh = int(W * 0.8), s(220 if aid == "location" else 260); cx, cy = mp(540, p.get("y", 1350))
        E.append(_d(a, b, f"\\an5\\pos({cx},{cy})\\1c{WHITE}\\1a&H10&\\move({cx},{cy + s(80)},{cx},{cy},0,260)\\alpha&HFF&\\t(0,260,\\alpha&H10&)\\fad(0,200)", _rect(bw, bh, s(28))))
        E.append(_d(a, b, f"\\an5\\pos({cx - bw//2 + s(70)},{cy})\\1c{RED}\\move({cx - bw//2 + s(70)},{cy + s(80)},{cx - bw//2 + s(70)},{cy},0,260)\\fad(0,200)", _ellipse(s(40), s(40)) if aid == "location" else _star(s(42))))
        E.append((a + 0.15, b, "note", f"{{\\an4\\pos({cx - bw//2 + s(140)},{cy - s(40)})\\fs{s(66)}\\3c&HFFFFFF&\\fad(200,200)}}{txt}"))
        if p.get("sub"):
            E.append((a + 0.25, b, "note", f"{{\\an4\\pos({cx - bw//2 + s(140)},{cy + s(45)})\\fs{s(44)}\\3c&HFFFFFF&\\1c&H606060&\\fad(200,200)}}{p['sub']}"))
        if p.get("price"):
            E.append((a + 0.35, b, "redbar", f"{{\\an6\\pos({cx + bw//2 - s(30)},{cy - s(40)})\\fs{s(50)}\\fad(200,200)}}{p['price']}"))
        return E
    if aid == "cta":
        bw, bh = s(520), s(130)
        E.append(_d(a, b, f"\\an5\\pos({x},{y})\\1c{RED}\\fscx0\\fscy0\\t(0,180,\\fscx108\\fscy108)\\t(180,260,\\fscx100\\fscy100)\\t(700,800,\\fscx94\\fscy94)\\t(800,900,\\fscx100\\fscy100)\\fad(0,150)", _rect(bw, bh, bh // 2)))
        E.append((a + 0.1, b, "white", f"{{\\an5\\pos({x},{y})\\fs{s(62)}\\bord0\\shad0\\t(700,800,\\fscx94\\fscy94)\\t(800,900,\\fscx100\\fscy100)\\fad(100,150)}}{txt or '收藏起來'}"))
        # 手指點一下（白色圓點代表）
        E.append(_d(a + 0.55, min(a + 1.2, b), f"\\an5\\move({x + s(200)},{y + s(140)},{x + s(120)},{y + s(30)},0,200)\\1c{WHITE}\\1a&H40&\\t(150,250,\\fscx80\\fscy80)\\t(250,350,\\fscx100\\fscy100)\\fad(0,200)", _ellipse(s(34), s(34))))
        return E
    if aid == "check_x":
        ok = p.get("ok", True); col = "&H3CC83C&" if ok else RED; sz = s(110)
        draw = (f"m {-sz} 0 l {-sz*0.4:.0f} {sz*0.6:.0f} l {sz} {-sz*0.7:.0f} l {sz*0.82:.0f} {-sz*0.88:.0f} l {-sz*0.4:.0f} {sz*0.28:.0f} l {-sz*0.82:.0f} {-sz*0.18:.0f}" if ok
                else f"m {-sz} {-sz*0.8:.0f} l {-sz*0.8:.0f} {-sz} l 0 {-sz*0.2:.0f} l {sz*0.8:.0f} {-sz} l {sz} {-sz*0.8:.0f} l {sz*0.2:.0f} 0 l {sz} {sz*0.8:.0f} l {sz*0.8:.0f} {sz} l 0 {sz*0.2:.0f} l {-sz*0.8:.0f} {sz} l {-sz} {sz*0.8:.0f} l {-sz*0.2:.0f} 0")
        return [(a, b, "Draw", f"{{\\an5\\pos({x},{y})\\1c{col}\\3c{WHITE}\\bord{s(6)}\\shad0\\fscx0\\fscy0\\t(0,150,\\fscx120\\fscy120)\\t(150,250,\\fscx100\\fscy100)\\fad(0,150)\\p1}}{draw}{{\\p0}}")]
    return E

# ───────────────────────── 7. 音效 SFX（ffmpeg 合成，無版權）─────────────────────────
SFX = {
 "whoosh":   dict(name="咻（轉場）", ali="咻 轉場 呼嘯", src="anoisesrc=d=0.55:c=pink:a=0.9,bandpass=f=1200:width_type=h:w=1800,afade=t=in:d=0.25,afade=t=out:st=0.25:d=0.3"),
 "swoosh_up":dict(name="上升呼嘯", ali="上升 準備 揭曉前", src="aevalsrc='(random(0)*2-1)*0.6*(t/0.7)':d=0.75,bandpass=f=2500:width_type=h:w=3000,afade=t=out:st=0.65:d=0.1"),
 "ding":     dict(name="叮（重點）", ali="叮 重點 提示", src="aevalsrc='0.6*sin(2*PI*1568*t)*exp(-t*5)+0.3*sin(2*PI*3136*t)*exp(-t*7)':d=0.9"),
 "pop":      dict(name="啵（彈出）", ali="啵 彈出 字跳出", src="aevalsrc='0.8*sin(2*PI*(380+2600*exp(-t*45))*t)*exp(-t*28)':d=0.18"),
 "click":    dict(name="喀（點擊）", ali="點擊 喀 按鈕", src="aevalsrc='(random(0)*2-1)*exp(-t*280)':d=0.06,highpass=f=1500"),
 "stamp":    dict(name="咚（蓋章）", ali="咚 蓋章 落下", src="aevalsrc='0.9*sin(2*PI*(70+120*exp(-t*18))*t)*exp(-t*9)+0.3*(random(0)*2-1)*exp(-t*60)':d=0.5"),
 "boom":     dict(name="轟（重擊）", ali="轟 重擊 爆點 衝擊", src="aevalsrc='0.95*sin(2*PI*(45+110*exp(-t*7))*t)*exp(-t*3.2)+0.25*(random(0)*2-1)*exp(-t*14)':d=1.4,lowpass=f=900"),
 "shutter":  dict(name="喀嚓（拍照）", ali="拍照 快門 喀嚓", src="aevalsrc='(random(0)*2-1)*(exp(-t*120)+0.8*exp(-abs(t-0.09)*150)*gte(t,0.09))':d=0.22,highpass=f=800"),
 "coin":     dict(name="叮叮（金幣）", ali="金幣 叮叮 錢 優惠", src="aevalsrc='0.5*sin(2*PI*1976*t)*exp(-t*14)*lt(t,0.09)+0.5*sin(2*PI*2637*t)*exp(-(t-0.09)*5)*gte(t,0.09)':d=0.75"),
 "type":     dict(name="打字聲", ali="打字 鍵盤", src="aevalsrc='(random(0)*2-1)*exp(-mod(t,0.09)*220)*0.7':d=1.0,highpass=f=1200"),
 "sparkle":  dict(name="閃亮", ali="閃亮 bling 亮晶晶", src="aevalsrc='0.3*(sin(2*PI*2093*t)*exp(-t*6)+sin(2*PI*2637*t)*exp(-max(t-0.08,0)*6)*gte(t,0.08)+sin(2*PI*3136*t)*exp(-max(t-0.16,0)*6)*gte(t,0.16)+sin(2*PI*4186*t)*exp(-max(t-0.24,0)*6)*gte(t,0.24))':d=1.0"),
 "notify":   dict(name="提示音", ali="通知 提示 訊息", src="aevalsrc='0.5*sin(2*PI*880*t)*exp(-t*8)*lt(t,0.12)+0.5*sin(2*PI*1320*t)*exp(-(t-0.12)*6)*gte(t,0.12)':d=0.6"),
 "tada":     dict(name="登登（揭曉）", ali="揭曉 登登 完成 成功", src="aevalsrc='0.35*(sin(2*PI*523*t)*lt(t,0.12)+sin(2*PI*659*t)*between(t,0.12,0.24)+sin(2*PI*784*t)*between(t,0.24,0.36)+(sin(2*PI*1047*t)+0.5*sin(2*PI*784*t))*gte(t,0.36)*exp(-max(t-0.36,0)*2.5))':d=1.3"),
 "sizzle":   dict(name="滋滋（煎烤炙燒）", ali="滋滋 煎 烤 炙燒 油", src="anoisesrc=d=2:c=white:a=0.35,highpass=f=2500,lowpass=f=9000,tremolo=f=14:d=0.7,afade=t=in:d=0.1,afade=t=out:st=1.7:d=0.3"),
 "heartbeat":dict(name="心跳", ali="心跳 緊張 怦怦", src="aevalsrc='0.9*sin(2*PI*55*t)*(exp(-t*25)+0.7*exp(-abs(t-0.22)*25)*gte(t,0.22))':d=0.7"),
 "wrong":    dict(name="錯誤嗶", ali="錯 錯誤 不行 嗶", src="aevalsrc='0.35*sgn(sin(2*PI*160*t))*lt(t,0.18)+0.35*sgn(sin(2*PI*120*t))*between(t,0.22,0.5)':d=0.55,lowpass=f=2500"),
 "correct":  dict(name="答對", ali="答對 正確 對", src="aevalsrc='0.45*sin(2*PI*1047*t)*exp(-t*6)*lt(t,0.1)+0.45*sin(2*PI*1568*t)*exp(-(t-0.1)*4)*gte(t,0.1)':d=0.8"),
 "bubble":   dict(name="泡泡", ali="泡泡 可愛 啵啵", src="aevalsrc='0.6*sin(2*PI*(300+1800*t*4)*t)*exp(-t*20)':d=0.2"),
 "drum":     dict(name="鼓點", ali="鼓 節拍 咚", src="aevalsrc='0.9*sin(2*PI*(60+90*exp(-t*30))*t)*exp(-t*12)':d=0.4"),
 "riser":    dict(name="緊張上揚", ali="上揚 緊張 期待", src="aevalsrc='0.35*sin(2*PI*(200*t+700*t*t))*(t/1.5)':d=1.5,afade=t=out:st=1.4:d=0.1"),
}

def make_sfx(out_dir=SFX_DIR, only=None):
    os.makedirs(out_dir, exist_ok=True)
    for k, v in SFX.items():
        if only and k not in only:
            continue
        dst = os.path.join(out_dir, f"{k}.wav")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", v["src"],
                        "-af", "aformat=sample_rates=48000:channel_layouts=stereo,loudnorm=I=-16:TP=-1.5,alimiter=limit=0.9", "-ar", "48000", dst], check=True)
    return out_dir

# ───────────────────────── 8. 目錄與查詢 ─────────────────────────
GROUPS = [
 ("轉場", "tr", {**TRANSITIONS, **SPECIAL_TR}),
 ("調色", "look", LOOKS),
 ("運鏡", "move", MOVES),
 ("畫面特效", "vfx", VFX),
 ("字卡動畫", "text_fx", TEXT_FX),
 ("字卡樣式", "style", TEXT_STYLES),
 ("標註圖卡", "anno", ANNOS),
 ("音效", "sfx", SFX),
]

def catalog():
    rows = []
    for g, key, d in GROUPS:
        for k, v in d.items():
            rows.append(dict(group=g, key=key, id=k, name=v["name"], ali=v.get("ali", ""), p=v.get("p", "")))
    return rows

def find(q):
    q = q.strip()
    return [r for r in catalog() if q in r["name"] or q in r["ali"] or q.lower() in r["id"].lower()]

def md():
    out = ["# 短影音特效庫清單", "", f"共 {len(catalog())} 種。spec 裡寫代號即可；白話說法給人看、也給 AI 對照。", ""]
    for g, key, d in GROUPS:
        out += [f"## {g}（{len(d)}）　spec 欄位：`{key}`", "", "| 代號 | 名稱 | 白話說法 |" + (" 參數 |" if key == "anno" else ""), "|---|---|---|" + ("---|" if key == "anno" else "")]
        for k, v in d.items():
            out.append(f"| `{k}` | {v['name']} | {v.get('ali','')} |" + (f" {v.get('p','')} |" if key == "anno" else ""))
        out.append("")
    return "\n".join(out)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        for r in catalog():
            print(f"[{r['group']}] {r['id']:<14} {r['name']}　｜{r['ali']}")
        print(f"\n共 {len(catalog())} 種")
    elif cmd == "find":
        for r in find(" ".join(sys.argv[2:])):
            print(f"[{r['group']}] {r['key']}={r['id']}　{r['name']}")
    elif cmd == "sfx":
        print(make_sfx())
    elif cmd == "md":
        print(md())
    elif cmd == "json":
        print(json.dumps(catalog(), ensure_ascii=False, indent=1))
