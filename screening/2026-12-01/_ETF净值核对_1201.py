# -*- coding: utf-8 -*-
"""ETF 价格涨跌 vs 净值涨跌核对（腾讯字段 77=溢价率, 78=IOPV, 81=昨日净值）。"""
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0", "Referer": "https://gu.qq.com"}

ETFS = [
    ("sh512800", "银行ETF"), ("sh512000", "券商ETF"), ("sh515220", "煤炭ETF"),
    ("sh512480", "半导体ETF"), ("sh512760", "芯片ETF"), ("sh512660", "军工ETF"),
    ("sz159928", "消费ETF"), ("sh512170", "医疗ETF"), ("sh512400", "有色ETF"),
    ("sh515790", "光伏ETF"), ("sz159611", "电力ETF"), ("sh515210", "钢铁ETF"),
    ("sz159806", "新能源车ETF"), ("sh512980", "传媒ETF"), ("sh515120", "创新药ETF"),
    ("sh516160", "新能源ETF"),
]

print(f"{'ETF':12s} {'昨收':>8s} {'现价':>8s} {'价格涨跌':>9s} {'昨净值':>8s} {'今IOPV':>8s} {'净值涨跌':>9s} {'昨折溢价':>9s} {'今溢价':>7s}")
for code, label in ETFS:
    try:
        raw = urllib.request.urlopen(
            urllib.request.Request(f"https://qt.gtimg.cn/q={code}", headers=UA), timeout=20
        ).read().decode("gbk", "ignore")
        b = raw.strip().split('="')[1].rstrip('";').split("~")
        prev, price = float(b[4]), float(b[3])
        iopv, prev_nav, prem = float(b[78]), float(b[81]), float(b[77])
        p_pct = (price / prev - 1) * 100
        n_pct = (iopv / prev_nav - 1) * 100 if prev_nav else float("nan")
        prev_prem = (prev / prev_nav - 1) * 100 if prev_nav else float("nan")
        print(f"{label:12s} {prev:>8.3f} {price:>8.3f} {p_pct:>+8.2f}% {prev_nav:>8.4f} {iopv:>8.4f} "
              f"{n_pct:>+8.2f}% {prev_prem:>+8.2f}% {prem:>+6.2f}%")
    except Exception as e:  # noqa: BLE001
        print(f"{label:12s} FAIL {str(e)[:60]}")
