# -*- coding: utf-8 -*-
"""2026-12-01 指数补抓（新浪）：今日开/高/低/收 + 上证 5 分钟轨迹。"""
import json
import re
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def sina_get(url):
    req = urllib.request.Request(url, headers={**UA, "Referer": "https://finance.sina.com.cn"})
    return urllib.request.urlopen(req, timeout=25).read().decode("gbk", "ignore")


IDX = [
    ("sh000922", "中证红利"), ("sh000016", "上证50"), ("sh000300", "沪深300"),
    ("sh000001", "上证指数"), ("sz399001", "深证成指"), ("sh000852", "中证1000"),
    ("sz399006", "创业板指"), ("sh000688", "科创50"), ("sz399986", "中证银行"),
]
raw = sina_get("https://hq.sinajs.cn/list=" + ",".join(c for c, _ in IDX))
lines = {l.split("hq_str_")[1].split("=")[0]: l for l in raw.strip().split("\n") if '="' in l}

print("== 指数今日开/高/低/收（新浪收盘口径）==")
print(f"{'指数':8s} {'昨收':>9s} {'今开':>9s} {'开幅%':>7s} {'最高':>9s} {'最低':>9s} {'收盘':>9s} {'收幅%':>7s} {'高→收%':>7s}")
for code, label in IDX:
    line = lines.get(code)
    if not line:
        print(f"{label:8s} EMPTY")
        continue
    f = line.split('="')[1].rstrip('";').split(",")
    try:
        op, prev, cl, hi, lo = (float(f[1]), float(f[2]), float(f[3]), float(f[4]), float(f[5]))
        print(f"{label:8s} {prev:>9.2f} {op:>9.2f} {(op/prev-1)*100:>+6.2f}% {hi:>9.2f} {lo:>9.2f} {cl:>9.2f} {(cl/prev-1)*100:>+6.2f}% {(cl/hi-1)*100:>+6.2f}%")
    except (ValueError, IndexError):
        print(f"{label:8s} PARSE_FAIL {f[:6]}")

print("\n== 上证指数 12-01 五分钟轨迹 ==")
url = ("https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
       "CN_MarketData.getKLineData?symbol=sh000001&scale=5&ma=no&datalen=60")
try:
    raw = sina_get(url)
    arr = json.loads(re.sub(r'(\w+):', r'"\1":', raw))
    tgt = [x for x in arr if x["day"].startswith("2026-12-01")]
    prev = None
    for x in tgt:
        hhmm = x["day"][11:16]
        if hhmm in ("09:35", "10:00", "10:30", "11:00", "11:30", "13:05",
                    "13:30", "14:00", "14:30", "14:55", "15:00"):
            c = float(x["close"])
            d = f"{(c/prev-1)*100:+.2f}%" if prev else "—"
            print(f"  {hhmm}  收{c:>9.2f}  区间{d:>8s}  高{float(x['high']):>9.2f} 低{float(x['low']):>9.2f}")
        prev = float(x["close"])
    if tgt:
        first, last = tgt[0], tgt[-1]
        print(f"  → 全天: 首5m收 {float(first['close']):.2f} → 尾5m收 {float(last['close']):.2f}；"
              f"日高 {max(float(x['high']) for x in tgt):.2f} / 日低 {min(float(x['low']) for x in tgt):.2f}")
except Exception as e:  # noqa: BLE001
    print("  FAIL", str(e)[:120])
