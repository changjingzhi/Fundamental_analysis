# -*- coding: utf-8 -*-
"""2026-12-03 量能口径对照：两市成交额（上证指数+深证成指）多口径量能指标。

口径：
  1) 环比      当日 / 前一日 - 1
  2) 量比5/20  当日 / 前 N 日均值（不含当日）
  3) 分位     当日成交额在含当日在内过去 N 日中的百分位
  4) z20      (当日 - 过去20日均值) / 过去20日标准差
"""
import json
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")


def fetch_ps(url, retries=4):
    """PowerShell 抓取（本机 requests 直连东财被掐，PowerShell 走系统代理可用）。"""
    ps = (
        "$ProgressPreference='SilentlyContinue';"
        "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;"
        f"$r=Invoke-RestMethod -Uri '{url}' -Headers @{{'User-Agent'='Mozilla/5.0'}} -TimeoutSec 25;"
        "$r | ConvertTo-Json -Depth 12 -Compress"
    )
    last = None
    for i in range(retries):
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                             capture_output=True, timeout=120)
        if out.returncode == 0 and out.stdout.strip():
            return json.loads(out.stdout.decode("utf-8", "ignore").strip())
        last = out.stderr.decode("utf-8", "ignore")[:200]
        time.sleep(2)
    raise RuntimeError(f"抓取失败: {last}")


def kline_amt(sec, beg="20241001", end="20500101"):
    fields2 = "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61"
    url = (f"https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={sec}"
           f"&ut=fa5fd1943c7b386f172d6893dbfba10b"
           f"&fields1=f1,f2,f3,f4,f5,f6&fields2={fields2}&klt=101&fqt=0"
           f"&beg={beg}&end={end}")
    data = fetch_ps(url).get("data") or {}
    out = {}
    for r in data.get("klines") or []:
        p = r.split(",")
        out[p[0]] = (float(p[2]), float(p[6]) / 1e8 if p[6] else 0.0, float(p[8]))  # close, 成交额亿, 涨跌%
    return out


sh = kline_amt("1.000001")
time.sleep(0.5)
sz = kline_amt("0.399001")
dates = sorted(set(sh) & set(sz))
amt = [sh[d][1] + sz[d][1] for d in dates]
pct = {d: sh[d][2] for d in dates}  # 上证涨跌作为参考

print(f"区间 {dates[0]} ~ {dates[-1]}，共 {len(dates)} 个交易日\n")

N = len(amt)
rows = []
for i in range(N):
    a = amt[i]
    mom = (a / amt[i - 1] - 1) * 100 if i >= 1 else None
    r5 = a / (sum(amt[i - 5:i]) / 5) if i >= 5 else None
    r20 = a / (sum(amt[i - 20:i]) / 20) if i >= 20 else None
    win60 = amt[max(0, i - 59):i + 1]
    win250 = amt[max(0, i - 249):i + 1]
    p60 = sum(1 for x in win60 if x <= a) / len(win60) * 100
    p250 = sum(1 for x in win250 if x <= a) / len(win250) * 100
    if i >= 20:
        m = sum(amt[i - 20:i]) / 20
        sd = (sum((x - m) ** 2 for x in amt[i - 20:i]) / 20) ** 0.5
        z20 = (a - m) / sd if sd else 0
    else:
        z20 = None
    rows.append((dates[i], a, mom, r5, r20, p60, p250, z20))

print(f"{'日期':10s} {'两市(亿)':>9s} {'环比%':>7s} {'量比5':>6s} {'量比20':>7s} "
      f"{'60分位':>6s} {'250分位':>7s} {'z20':>6s} {'上证%':>6s}")
for d, a, mom, r5, r20_, p60, p250, z20 in rows[-30:]:
    f = lambda v, w=6, p=2: f"{v:>{w}.{p}f}" if v is not None else " " * (w - 1) + "-"  # noqa: E731
    print(f"{d:10s} {a:>9,.0f} {f(mom, 7, 1)} {f(r5, 6)} {f(r20_, 7)} "
          f"{f(p60, 6, 0)} {f(p250, 7, 0)} {f(z20, 6)} {pct[d]:>+6.2f}")

# 分布参考：全样本量比5 / 量比20 的分位
r5s = sorted(r[3] for r in rows if r[3])
r20s = sorted(r[4] for r in rows if r[4])
q = lambda arr, p: arr[int(len(arr) * p)]  # noqa: E731
print("\n== 全样本分布（%d 日）==" % N)
for name, arr in [("量比5", r5s), ("量比20", r20s)]:
    print(f"{name}: P10 {q(arr,0.10):.2f}  P25 {q(arr,0.25):.2f}  "
          f"中位 {q(arr,0.50):.2f}  P75 {q(arr,0.75):.2f}  P90 {q(arr,0.90):.2f}  P95 {q(arr,0.95):.2f}")
moms = sorted(abs(r[2]) for r in rows if r[2] is not None)
print(f"|环比|: 中位 {q(moms,0.50):.1f}%  P75 {q(moms,0.75):.1f}%  P90 {q(moms,0.90):.1f}%")
print(f"环比幅度 >10% 的天数占比: {sum(1 for x in moms if x > 10)/len(moms)*100:.0f}%")
