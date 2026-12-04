# -*- coding: utf-8 -*-
"""2026-12-04 中证800 成分底稿（沪深300 + 中证500）。

东财 RPT_INDEX_TS_COMPONENT：
  TYPE=1 → 沪深300（300 只）
  TYPE=3 → 中证500（500 只）
字段：SECURITY_CODE / SECURITY_NAME_ABBR / INDUSTRY(申万二级) / WEIGHT(%) /
      ROE(%) / PE / FREE_CAP(亿) / CLOSE_PRICE / MAXTRADEDATE

产出：
  screening/2026-12-04/成分800_1204.csv
"""
import csv
import json
import os
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BASE = ("https://datacenter-web.eastmoney.com/api/data/v1/get?"
        "reportName=RPT_INDEX_TS_COMPONENT&columns=ALL")


def fetch(t, page, size=500):
    url = (f"{BASE}&pageNumber={page}&pageSize={size}"
           f"&sortColumns=WEIGHT&sortTypes=-1&filter=(TYPE%3D%22{t}%22)")
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Referer": "https://data.eastmoney.com"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))


rows = []
for t, tname in (("1", "沪深300"), ("3", "中证500")):
    first = fetch(t, 1)
    total = first["result"]["count"]
    data = list(first["result"]["data"])
    pages = (total + 499) // 500
    for p in range(2, pages + 1):
        data += fetch(t, p)["result"]["data"]
    print(f"{tname}: {total} 只")
    for d in data:
        rows.append({
            "指数": tname,
            "代码": d["SECURITY_CODE"],
            "名称": d["SECURITY_NAME_ABBR"],
            "行业": d.get("INDUSTRY") or "",
            "权重%": d.get("WEIGHT"),
            "ROE%": d.get("ROE"),
            "PE": d.get("PE"),
            "流通市值亿": d.get("FREE_CAP"),
            "收盘": d.get("CLOSE_PRICE"),
            "数据日期": (d.get("MAXTRADEDATE") or "")[:10],
        })

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "成分800_1204.csv")
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print(f"已写入 {out}（{len(rows)} 行）")

# 行业分布（申万二级），便于后续按行业挑龙头
from collections import Counter  # noqa: E402

cnt = Counter(r["行业"] for r in rows)
print(f"\n行业数: {len(cnt)}；前 40 个行业（成分数）：")
for k, v in cnt.most_common(40):
    print(f"  {k:14s} {v:>3d}")
