# -*- coding: utf-8 -*-
"""2026-12-01 指数补抓 v2（腾讯 qt.gtimg.cn）：今日开/高/低/收 + 上证 5 分钟轨迹。"""
import json
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
      "Referer": "https://gu.qq.com"}


def tencent_get(symbols):
    url = "https://qt.gtimg.cn/q=" + ",".join(symbols)
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=25).read().decode("gbk", "ignore")


IDX = [
    ("sh000922", "中证红利"), ("sh000016", "上证50"), ("sh000300", "沪深300"),
    ("sh000001", "上证指数"), ("sz399001", "深证成指"), ("sh000852", "中证1000"),
    ("sz399006", "创业板指"), ("sh000688", "科创50"), ("sz399986", "中证银行"),
]
raw = tencent_get([c for c, _ in IDX])
lines = {}
for seg in raw.strip().split(";"):
    if "v_" not in seg:
        continue
    code = seg.split("v_")[1].split("=")[0]
    body = seg.split('="')[1].rstrip('"')
    lines[code] = body.split("~")

print("== 指数今日开/高/低/收（腾讯收盘口径）==")
print(f"{'指数':8s} {'昨收':>9s} {'今开':>9s} {'开幅%':>7s} {'最高':>9s} {'最低':>9s} {'收盘':>9s} {'收幅%':>7s} {'高→收%':>7s} {'振幅%':>7s}")
for code, label in IDX:
    f = lines.get(code)
    if not f or len(f) < 35:
        print(f"{label:8s} EMPTY")
        continue
    try:
        cl, prev, op, hi, lo = float(f[3]), float(f[4]), float(f[5]), float(f[33]), float(f[34])
        print(f"{label:8s} {prev:>9.2f} {op:>9.2f} {(op/prev-1)*100:>+6.2f}% {hi:>9.2f} {lo:>9.2f} "
              f"{cl:>9.2f} {(cl/prev-1)*100:>+6.2f}% {(cl/hi-1)*100:>+6.2f}% {(hi/lo-1)*100:>6.2f}%")
    except (ValueError, IndexError):
        print(f"{label:8s} PARSE_FAIL")

print("\n== 上证指数 12-01 五分钟轨迹（腾讯）==")
url = "https://web.ifzq.gtimg.cn/appstock/app/kline/mkline?param=sh000001,m5,,320"
try:
    req = urllib.request.Request(url, headers=UA)
    data = json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "ignore"))
    bars = data["data"]["sh000001"]["m5"]
    tgt = [b for b in bars if b[0].startswith("20261201")]
    prev = None
    for b in tgt:
        hhmm = f"{b[0][8:10]}:{b[0][10:12]}"
        if hhmm in ("09:35", "10:00", "10:30", "11:00", "11:30", "13:05",
                    "13:30", "14:00", "14:30", "14:55", "15:00"):
            c = float(b[2])
            d = f"{(c/prev-1)*100:+.2f}%" if prev else "—"
            print(f"  {hhmm}  收{c:>9.2f}  该段{d:>8s}  高{float(b[3]):>9.2f} 低{float(b[4]):>9.2f}")
        prev = float(b[2])
    if tgt:
        print(f"  → 日高 {max(float(b[3]) for b in tgt):.2f} / 日低 {min(float(b[4]) for b in tgt):.2f}")
except Exception as e:  # noqa: BLE001
    print("  FAIL", str(e)[:120])
