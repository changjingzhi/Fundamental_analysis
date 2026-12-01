# -*- coding: utf-8 -*-
"""核对 512480 / 512760 今日开高低、均价、折溢价，以及中证全指半导体指数官方涨跌。"""
import json
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0", "Referer": "https://gu.qq.com"}

raw = urllib.request.urlopen(
    urllib.request.Request("https://qt.gtimg.cn/q=sh512480,sh512760,sh588200,sz159995,sh512000",
                           headers=UA), timeout=25).read().decode("gbk", "ignore")
for seg in raw.strip().split(";"):
    if "v_" not in seg:
        continue
    b = seg.split('="')[1].rstrip('"').split("~")
    print(f"--- {b[1]} 字段数 {len(b)} ---")
    print(f"  现价 {b[3]}  昨收 {b[4]}  今开 {b[5]}  高 {b[33]}  低 {b[34]}")
    print(f"  涨跌 {b[32]}%  均价 {b[51] if len(b) > 51 else '-'}  换手 {b[38]}  量比 {b[49]}")
    # 打印后半段可疑字段（折溢价/IOPV 常在 70+）
    for i in range(60, len(b)):
        if b[i] not in ("", "0", "0.00", "0.000", "-1"):
            print(f"    [{i}] {b[i]}")

# 中证指数官网：中证全指半导体 H30184 官方行情
print("\n== 中证指数官网 H30184 ==")
for u in ("https://www.csindex.com.cn/csindex-home/indexInfo/index-info-detail?indexCode=H30184",
          "https://www.csindex.com.cn/csindex-home/indexInfo/index-detail-data?indexCode=H30184"):
    try:
        req = urllib.request.Request(u, headers={**UA, "Referer": "https://www.csindex.com.cn"})
        d = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
        print(u.split("/")[-1], "->", json.dumps(d, ensure_ascii=False)[:600])
    except Exception as e:  # noqa: BLE001
        print(u.split("/")[-1], "FAIL", str(e)[:80])
