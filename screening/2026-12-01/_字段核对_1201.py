# -*- coding: utf-8 -*-
"""打印个股原始字段，核对涨跌幅/市值索引。"""
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0", "Referer": "https://gu.qq.com"}

raw = urllib.request.urlopen(
    urllib.request.Request("https://qt.gtimg.cn/q=sh688981,sh688256,sz002371,sh688347",
                           headers=UA), timeout=25).read().decode("gbk", "ignore")
for seg in raw.strip().split(";"):
    if "v_" not in seg:
        continue
    b = seg.split('="')[1].rstrip('"').split("~")
    print(f"--- {b[1]} ({b[2]}) 字段数 {len(b)} ---")
    for i in (3, 4, 5, 30, 31, 32, 33, 34, 39, 44, 45, 46, 52, 53):
        print(f"  [{i:2d}] {b[i]}")
