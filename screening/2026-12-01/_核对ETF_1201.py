# -*- coding: utf-8 -*-
"""核对 ETF / 指数今日涨跌（腾讯口径）。"""
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0", "Referer": "https://gu.qq.com"}

for u in ("https://qt.gtimg.cn/q=sh512480,sh512760,sh512800,sh512000,sh515220,sh515790",
          "https://qt.gtimg.cn/q=sh000688,sz399006,sh000001,sh000300"):
    raw = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25).read().decode("gbk", "ignore")
    for seg in raw.strip().split(";"):
        if "v_" not in seg:
            continue
        b = seg.split('="')[1].rstrip('"').split("~")
        print(f"{b[1]:12s} 现价 {b[3]:>9s}  昨收 {b[4]:>9s}  涨跌 {b[32]:>7s}%  时间 {b[30]}")
