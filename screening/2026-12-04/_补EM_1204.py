# -*- coding: utf-8 -*-
"""用东财前复权口径刷新 _52周缓存.json（只覆盖成功项，失败保留原值）。

背景：新浪 KLineData 返回不复权价，除息前的高点会比前复权口径高出约一个股息率，
      混用会让「距52周高点」系统性偏深。本脚本把所有能取到的标的统一到 EM fqt=1。
"""
import json
import os
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
CUTOFF = "2026-12-03"
UT = "fa5fd1943c7b386f172d6893dbfba10b"
CACHE = os.path.join(HERE, "_52周缓存.json")

cache = json.load(open(CACHE, encoding="utf-8"))
print(f"缓存现有 {len(cache)} 只")


def em(code):
    secid = ("1." if code.startswith(("6", "9")) else "0.") + code
    url = (f"https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={secid}"
           "&fields1=f1,f2,f3&fields2=f51,f52,f53,f54,f55,f56&klt=101&fqt=1"
           f"&end=20500101&lmt=300&ut={UT}")
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Referer": "https://quote.eastmoney.com"})
    j = json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))
    lines = (j.get("data") or {}).get("klines") or []
    if not lines:
        raise RuntimeError("empty")
    return [[x.split(",")[i] for i in (0, 1, 2, 3, 4)] for x in lines]


def tx(code):
    sym = ("sh" if code.startswith(("6", "9")) else "sz") + code
    url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={sym},day,,,300,qfq"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://gu.qq.com"})
    j = json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))
    d = j["data"][sym]
    return d.get("qfqday") or d.get("day") or []


ok = fail = 0
targets = sys.argv[1:] or sorted(cache)
for i, code in enumerate(targets, 1):
    got = None
    for attempt in range(2):
        try:
            bars = [b for b in em(code) if b[0] <= CUTOFF][-250:]
            got = [float(bars[-1][2]),
                   max(float(x[3]) for x in bars),
                   min(float(x[4]) for x in bars)]
            break
        except Exception:  # noqa: BLE001
            time.sleep(1.2 + attempt)
    if not got:
        try:
            bars = [b for b in tx(code) if b[0] <= CUTOFF][-250:]
            got = [float(bars[-1][2]),
                   max(float(x[3]) for x in bars),
                   min(float(x[4]) for x in bars)]
        except Exception:  # noqa: BLE001
            pass
    if got:
        cache[code] = got
        ok += 1
        with open(CACHE, "w", encoding="utf-8") as fh:
            json.dump(cache, fh, ensure_ascii=False)
    else:
        fail += 1
        print(f"  ✗ {code} 保留原值")
    if i % 10 == 0:
        print(f"  进度 {i}/{len(targets)}  成功 {ok} 失败 {fail}")
    time.sleep(0.45)

print(f"完成：更新 {ok} 只，失败 {fail} 只")
