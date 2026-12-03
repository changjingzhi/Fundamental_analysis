# -*- coding: utf-8 -*-
"""2026-12-03 工行关键日 OHLC 与历史分位查询。"""
import json
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")


def fetch_ps(url, retries=4):
    ps = (
        "$ProgressPreference='SilentlyContinue';"
        "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;"
        f"$r=Invoke-RestMethod -Uri '{url}' -Headers @{{'User-Agent'='Mozilla/5.0'}} -TimeoutSec 25;"
        "$r | ConvertTo-Json -Depth 12 -Compress"
    )
    last = None
    for _ in range(retries):
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                             capture_output=True, timeout=120)
        if out.returncode == 0 and out.stdout.strip():
            return json.loads(out.stdout.decode("utf-8", "ignore").strip())
        last = out.stderr.decode("utf-8", "ignore")[:200]
        time.sleep(2)
    raise RuntimeError(f"抓取失败: {last}")


fields2 = "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61"
url = ("https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=1.601398"
       "&ut=fa5fd1943c7b386f172d6893dbfba10b"
       f"&fields1=f1,f2,f3,f4,f5,f6&fields2={fields2}&klt=101&fqt=0"
       "&beg=20240101&end=20500101")
rows = []
for r in (fetch_ps(url).get("data") or {}).get("klines") or []:
    p = r.split(",")
    rows.append({"d": p[0], "o": float(p[1]), "c": float(p[2]), "h": float(p[3]),
                 "l": float(p[4]), "amt": float(p[6]) / 1e8, "pct": float(p[8]),
                 "turn": float(p[10]) if p[10] else 0})

print(f"{'日期':11s} {'开':>6s} {'高':>6s} {'低':>6s} {'收':>6s} {'涨跌%':>6s} "
      f"{'额(亿)':>7s} {'换手%':>5s} {'上影%':>5s} {'下影%':>5s}")
for r in rows:
    if r["d"] >= "2026-11-12":
        up = (r["h"] - max(r["o"], r["c"])) / r["c"] * 100
        dn = (min(r["o"], r["c"]) - r["l"]) / r["c"] * 100
        print(f"{r['d']:11s} {r['o']:>6.2f} {r['h']:>6.2f} {r['l']:>6.2f} {r['c']:>6.2f} "
              f"{r['pct']:>+6.2f} {r['amt']:>7.1f} {r['turn']:>5.2f} {up:>5.2f} {dn:>5.2f}")

# 250 日最高/最低出现在哪天
w = rows[-250:]
hi = max(w, key=lambda x: x["h"])
lo = min(w, key=lambda x: x["l"])
print(f"\n250日最高 {hi['h']:.2f} @ {hi['d']}；最低 {lo['l']:.2f} @ {lo['d']}")
# 当前价在 250 日收盘中的分位
cl = sorted(x["c"] for x in rows)
cur = rows[-1]["c"]
pctile = sum(1 for c in cl if c <= cur) / len(cl) * 100
print(f"12-03 盘中 {cur:.2f} 在 2024-01 以来全部收盘中的分位: {pctile:.0f}%")
cl250 = sorted(x["c"] for x in rows[-250:])
print(f"12-03 盘中 {cur:.2f} 在近 250 日收盘中的分位: {sum(1 for c in cl250 if c <= cur)/250*100:.0f}%")
# 2026 年至今涨幅
y0 = [x for x in rows if x["d"].startswith("2025-12-31") or x["d"].startswith("2026-01")]
if y0:
    base = y0[0]["c"]
    print(f"年初以来（{y0[0]['d']} 收 {base:.2f}）→ 现价 {(cur/base-1)*100:+.1f}%")
