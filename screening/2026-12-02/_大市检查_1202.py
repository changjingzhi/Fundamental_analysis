# -*- coding: utf-8 -*-
"""大市检查（2026-12-01 收盘）：主要指数相对 MA20/60/250 的位置 + 量能。"""
import json
import re
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0", "Referer": "https://finance.sina.com.cn"}

IDX = [("sh000001", "上证指数"), ("sh000300", "沪深300"),
       ("sz399006", "创业板指"), ("sh000688", "科创50"), ("sh000922", "中证红利")]


def kline(sym, n=260):
    url = (f"https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
           f"CN_MarketData.getKLineData?symbol={sym}&scale=240&ma=no&datalen={n}")
    raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25).read().decode("gbk", "ignore")
    return json.loads(re.sub(r'(\w+):', r'"\1":', raw))


print(f"{'指数':8s} {'收盘':>9s} {'MA20':>9s} {'MA60':>9s} {'MA250':>9s}  {'vs20':>5s} {'vs60':>5s} {'vs250':>6s}  {'20日%':>7s} {'60日%':>7s}")
for sym, name in IDX:
    arr = kline(sym)
    c = [float(x["close"]) for x in arr]
    last, date = c[-1], arr[-1]["day"]
    def ma(n):
        return sum(c[-n:]) / n if len(c) >= n else None
    m20, m60, m250 = ma(20), ma(60), ma(250)
    flag = lambda v: "上方" if v and last > v else ("下方" if v else "-")  # noqa: E731
    r20 = (last / c[-21] - 1) * 100 if len(c) > 21 else None
    r60 = (last / c[-61] - 1) * 100 if len(c) > 61 else None
    print(f"{name:8s} {last:>9.2f} {m20:>9.2f} {m60:>9.2f} {m250:>9.2f}  "
          f"{flag(m20):>5s} {flag(m60):>5s} {flag(m250):>6s}  {r20:>+7.2f} {r60:>+7.2f}")
    time.sleep(0.2)
print(f"\n（截至 {date}）")
