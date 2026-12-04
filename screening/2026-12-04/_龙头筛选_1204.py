# -*- coding: utf-8 -*-
"""在 成分800_1204.csv 里按申万二级行业挑龙头（流通市值排序）。

用法：python _龙头筛选_1204.py [行业名 ...]
不带参数 = 打印全部行业 + 九组候选行业的 Top10。
"""
import csv
import os
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "成分800_1204.csv"), encoding="utf-8-sig")))
for r in rows:
    r["流通市值亿"] = float(r["流通市值亿"] or 0)
    r["权重%"] = float(r["权重%"] or 0)

by_ind = defaultdict(list)
for r in rows:
    by_ind[r["行业"]].append(r)
for v in by_ind.values():
    v.sort(key=lambda x: -x["流通市值亿"])

args = [a for a in sys.argv[1:]]
if not args:
    print(f"共 {len(rows)} 只、{len(by_ind)} 个申万二级行业\n")
    for k in sorted(by_ind, key=lambda k: -len(by_ind[k])):
        print(f"{k:14s} {len(by_ind[k]):>3d}")
    args = ["半导体", "半导体设备", "通信设备", "计算机设备", "IT服务Ⅱ", "软件开发",
            "元件", "自动化设备", "通用设备", "专用设备", "电网设备", "电池",
            "医疗器械", "医疗服务", "白酒Ⅱ", "饮料乳品", "食品加工",
            "调味发酵品Ⅱ", "白色家电", "专业服务", "煤炭开采", "银行Ⅱ",
            "保险Ⅱ", "铁路公路", "炼化及贸易", "通信服务"]

for ind in args:
    lst = by_ind.get(ind, [])
    if not lst:
        print(f"\n=== {ind}（0 只，行业名不存在）===")
        continue
    print(f"\n=== {ind}（{len(lst)} 只）===")
    for r in lst[:10]:
        print(f"  {r['代码']} {r['名称']:8s} 流通{r['流通市值亿']:>8,.0f}亿 "
              f"权重{r['权重%']:>5.2f}% PE {str(r['PE']):>7s} ROE {str(r['ROE%']):>6s} "
              f"[{r['指数']}]")
