# -*- coding: utf-8 -*-
"""半导体龙头清单（2026-12-01）：东财半导体板块成分股，按总市值排序。"""
import json
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    return json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))


# 1) 先列行业板块，定位"半导体"
try:
    d = get("https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=200&po=1&np=1"
            "&fltt=2&invt=2&fid=f3&fs=m:90+t:2&fields=f12,f14")
    boards = [(x["f12"], x["f14"]) for x in d["data"]["diff"]]
    print("== 行业板块中含『半导/芯片』的 ==")
    hit = [b for b in boards if ("半导" in b[1] or "芯片" in b[1])]
    for c, n in hit:
        print(f"  {c}  {n}")
except Exception as e:  # noqa: BLE001
    print("板块列表 FAIL", e)
    boards, hit = [], []

BK = hit[0][0] if hit else "BK1036"

# 2) 抓成分股，按总市值降序
FIELDS = "f12,f14,f2,f3,f9,f23,f20,f21,f62,f184,f115"
rows = []
for pn in (1, 2):
    try:
        d = get(f"https://push2.eastmoney.com/api/qt/clist/get?pn={pn}&pz=100&po=1&np=1"
                f"&fltt=2&invt=2&fid=f20&fs=b:{BK}&fields={FIELDS}")
        rows += d["data"]["diff"]
    except Exception as e:  # noqa: BLE001
        print("成分股 FAIL", pn, e)
        break

print(f"\n== {BK} 成分股共 {len(rows)} 只，按总市值前 25 ==")
print(f"{'代码':8s} {'名称':10s} {'现价':>8s} {'今日%':>7s} {'总市值(亿)':>10s} {'PE(TTM)':>9s} {'PB':>7s}")
for x in rows[:25]:
    def num(k, d=2):
        v = x.get(k)
        return f"{v:.{d}f}" if isinstance(v, (int, float)) else "-"
    mc = x.get("f20")
    mc = f"{mc/1e8:,.0f}" if isinstance(mc, (int, float)) else "-"
    print(f"{x.get('f12',''):8s} {x.get('f14','')[:9]:10s} {num('f2'):>8s} {num('f3'):>7s} "
          f"{mc:>10s} {num('f115'):>9s} {num('f23'):>7s}")
