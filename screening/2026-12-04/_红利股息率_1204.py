# -*- coding: utf-8 -*-
"""红利候选股：近 12 个月已除息分红 / 最新收盘价 = 静态股息率。

数据源：东财 datacenter RPT_SHAREBONUS_DET（分红送配明细）
  PRETAX_BONUS_RMB = 每 10 股派息（含税）
  EX_DIVIDEND_DATE = 除权除息日
价格：成分800_1204.csv 里的 2026-12-03 收盘价
"""
import csv
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

price = {}
for r in csv.DictReader(open(os.path.join(HERE, "成分800_1204.csv"), encoding="utf-8-sig")):
    price[r["代码"]] = (r["名称"], float(r["收盘"]), float(r["流通市值亿"]), r["指数"])

CODES = ["601398", "601288", "600036", "600919", "601088", "601225", "601857",
         "600938", "600028", "600900", "600025", "600886", "001965", "600377",
         "601006", "601816", "600941", "601728", "601318", "601601", "000333",
         "000651", "600690"]

end = datetime(2026, 12, 4)
beg = end - timedelta(days=365)


def divs(code):
    url = ("https://datacenter-web.eastmoney.com/api/data/v1/get?"
           "reportName=RPT_SHAREBONUS_DET&columns=SECURITY_CODE,SECURITY_NAME_ABBR,"
           "PRETAX_BONUS_RMB,EX_DIVIDEND_DATE,ASSIGN_PROGRESS,IMPL_PLAN_PROFILE"
           f"&pageSize=10&sortColumns=EX_DIVIDEND_DATE&sortTypes=-1"
           f"&filter=(SECURITY_CODE%3D%22{code}%22)")
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Referer": "https://data.eastmoney.com"})
    j = json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))
    return (j.get("result") or {}).get("data") or []


print(f"{'代码':6s}{'名称':8s}{'指数':7s}{'收盘':>8s}{'近12月每股派息':>12s}{'静态股息率':>10s}  明细")
for c in CODES:
    name, px, cap, idx = price.get(c, ("?", 0, 0, "?"))
    try:
        rows = divs(c)
    except Exception as e:  # noqa: BLE001
        print(f"{c:6s}{name:8s}  FAIL {str(e)[:60]}")
        continue
    dps, detail = 0.0, []
    for d in rows:
        ex = (d.get("EX_DIVIDEND_DATE") or "")[:10]
        if not ex or d.get("ASSIGN_PROGRESS") != "实施分配":
            continue
        dt = datetime.strptime(ex, "%Y-%m-%d")
        if beg <= dt <= end and d.get("PRETAX_BONUS_RMB"):
            dps += float(d["PRETAX_BONUS_RMB"]) / 10
            detail.append(f"{ex} 10派{d['PRETAX_BONUS_RMB']:.3f}")
    y = dps / px * 100 if px else 0
    print(f"{c:6s}{name:8s}{idx:7s}{px:>8.2f}{dps:>12.3f}{y:>9.2f}%  {' + '.join(detail)}")
