# -*- coding: utf-8 -*-
"""类股「牛劲」排序（2026-12-01 收盘）：板块代理 ETF 的 5/20/60 日涨幅与相对沪深300 超额。"""
import json
import re
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
      "Referer": "https://finance.sina.com.cn"}

ETFS = [
    ("sh512480", "半导体"), ("sh512760", "芯片"), ("sh512660", "军工"),
    ("sh512400", "有色"), ("sh515220", "煤炭"), ("sh515210", "钢铁"),
    ("sh512000", "券商"), ("sh512800", "银行"), ("sh515120", "创新药"),
    ("sh512170", "医疗"), ("sh515790", "光伏"), ("sh516160", "新能源"),
    ("sz159806", "新能源车"), ("sz159611", "电力"), ("sh512980", "传媒"),
    ("sz159928", "消费"),
]
BENCH = ("sh510300", "沪深300")


def kline(sym, n=70):
    url = (f"https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
           f"CN_MarketData.getKLineData?symbol={sym}&scale=240&ma=no&datalen={n}")
    raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25).read().decode("gbk", "ignore")
    return json.loads(re.sub(r'(\w+):', r'"\1":', raw))


def rets(sym):
    arr = kline(sym)
    c = [float(x["close"]) for x in arr]
    r = {"last": c[-1], "date": arr[-1]["day"]}
    for n, label in ((5, "r5"), (20, "r20"), (60, "r60")):
        r[label] = (c[-1] / c[-1 - n] - 1) * 100 if len(c) > n else None
    return r


b = rets(BENCH[0])
print(f"基准 {BENCH[1]}：截至 {b['date']}，5日 {b['r5']:+.2f}% / 20日 {b['r20']:+.2f}% / 60日 {b['r60']:+.2f}%")

rows = []
for sym, name in ETFS:
    try:
        r = rets(sym)
        rows.append((name, r["r5"], r["r20"], r["r60"]))
    except Exception as e:  # noqa: BLE001
        print(f"{name} FAIL {str(e)[:50]}")
    time.sleep(0.2)

rows.sort(key=lambda x: (x[2] if x[2] is not None else -999), reverse=True)
print(f"\n{'板块':10s} {'5日%':>8s} {'20日%':>8s} {'20日超额':>9s} {'60日%':>8s} {'60日超额':>9s}")
for name, r5, r20, r60 in rows:
    f = lambda v: f"{v:+.2f}" if v is not None else "-"  # noqa: E731
    print(f"{name:10s} {f(r5):>8s} {f(r20):>8s} {f(r20 - b['r20']):>9s} {f(r60):>8s} {f(r60 - b['r60'] if r60 is not None else None):>9s}")
