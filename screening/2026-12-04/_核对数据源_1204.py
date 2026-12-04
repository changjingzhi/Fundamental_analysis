# -*- coding: utf-8 -*-
"""核对 52 周高点：腾讯 / 东财 / 新浪 三源对比（以贵州茅台为例，可传其它代码）。"""
import json
import re
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
CUTOFF = "2026-12-03"


def em(code):
    secid = ("1." if code.startswith(("6", "9")) else "0.") + code
    url = (f"https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={secid}"
           "&fields1=f1,f2,f3&fields2=f51,f52,f53,f54,f55,f56&klt=101&fqt=1"
           "&end=20500101&lmt=300&ut=fa5fd1943c7b386f172d6893dbfba10b")
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Referer": "https://quote.eastmoney.com"})
    j = json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))
    return [x.split(",")[:6] for x in j["data"]["klines"]]


def sina(code):
    sym = ("sh" if code.startswith(("6", "9")) else "sz") + code
    url = ("https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketDataService.getKLineData?"
           f"symbol={sym}&scale=240&ma=no&datalen=260")
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Referer": "https://finance.sina.com.cn"})
    raw = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "ignore")
    raw = re.sub(r'(\w+):', r'"\1":', raw)
    return [[x["day"], x["open"], x["close"], x["high"], x["low"]] for x in json.loads(raw)]


def tx(code):
    sym = ("sh" if code.startswith(("6", "9")) else "sz") + code
    url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={sym},day,,,300,qfq"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://gu.qq.com"})
    j = json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))
    d = j["data"][sym]
    return d.get("qfqday") or d.get("day")


for code in (sys.argv[1:] or ["600519"]):
    print(f"\n=== {code} ===")
    for name, fn in (("EM", em), ("SINA", sina), ("TX", tx)):
        try:
            bars = [b for b in fn(code) if b[0] <= CUTOFF][-250:]
            highs = [(float(b[3]), b[0]) for b in bars]
            hi, d = max(highs)
            print(f"  {name:5s} bars={len(bars):3d} last={bars[-1][0]} close={float(bars[-1][2]):.2f} "
                  f"52wHigh={hi:.2f}@{d}")
        except Exception as e:  # noqa: BLE001
            print(f"  {name:5s} FAIL {str(e)[:70]}")
