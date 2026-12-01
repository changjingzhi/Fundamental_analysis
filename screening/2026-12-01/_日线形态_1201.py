# -*- coding: utf-8 -*-
"""2026-12-01 补充：指数近 4 日 OHLC（新浪日线），用于 11-30 形态判断。"""
import json
import re
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

IDX = [
    ("sh000922", "中证红利"), ("sh000016", "上证50"), ("sh000300", "沪深300"),
    ("sh000001", "上证指数"), ("sz399001", "深证成指"), ("sh000852", "中证1000"),
    ("sz399006", "创业板指"), ("sh000688", "科创50"), ("sz399986", "中证银行"),
]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
      "Referer": "https://finance.sina.com.cn"}

print(f"{'指数':8s} {'日期':>6s} {'开':>9s} {'高':>9s} {'低':>9s} {'收':>9s} {'涨%':>7s} {'开幅%':>7s} {'高→收%':>7s}")
for code, label in IDX:
    url = (f"https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
           f"CN_MarketData.getKLineData?symbol={code}&scale=240&ma=no&datalen=5")
    try:
        req = urllib.request.Request(url, headers=UA)
        raw = urllib.request.urlopen(req, timeout=25).read().decode("gbk", "ignore")
        arr = json.loads(re.sub(r'(\w+):', r'"\1":', raw))
    except Exception as e:  # noqa: BLE001
        print(f"{label:8s} FAIL {str(e)[:50]}")
        continue
    prev = None
    for x in arr[-4:]:
        op, hi, lo, cl = (float(x["open"]), float(x["high"]), float(x["low"]), float(x["close"]))
        pct = (cl / prev - 1) * 100 if prev else 0
        opg = (op / prev - 1) * 100 if prev else 0
        h2c = (cl / hi - 1) * 100 if hi else 0
        print(f"{label:8s} {x['day'][5:]:>6s} {op:>9.2f} {hi:>9.2f} {lo:>9.2f} {cl:>9.2f} {pct:>+6.2f}% {opg:>+6.2f}% {h2c:>+6.2f}%")
        prev = cl
    print()
