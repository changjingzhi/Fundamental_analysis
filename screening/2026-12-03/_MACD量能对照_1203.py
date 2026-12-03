# -*- coding: utf-8 -*-
"""2026-12-03 MACD × 量能对照：上证指数 DIF/DEA/柱 + 量比5 / 60日分位。

用于回答：量价状态、MACD、K线、成交量之间的层级关系。
"""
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


def kline(sec, beg="20241001", end="20500101"):
    fields2 = "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61"
    url = (f"https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={sec}"
           f"&ut=fa5fd1943c7b386f172d6893dbfba10b"
           f"&fields1=f1,f2,f3,f4,f5,f6&fields2={fields2}&klt=101&fqt=0"
           f"&beg={beg}&end={end}")
    data = fetch_ps(url).get("data") or {}
    rows = []
    for r in data.get("klines") or []:
        p = r.split(",")
        rows.append({
            "date": p[0], "open": float(p[1]), "close": float(p[2]),
            "high": float(p[3]), "low": float(p[4]),
            "amt": float(p[6]) / 1e8 if p[6] else 0.0,
            "pct": float(p[8]) if p[8] else 0.0,
        })
    return rows


def ema(vals, n):
    k = 2 / (n + 1)
    out, prev = [], vals[0]
    for v in vals:
        prev = prev + k * (v - prev)
        out.append(prev)
    return out


# 上证 + 深成（两市成交额口径，与 _量能口径_1203.py 一致）
sh = kline("1.000001")
time.sleep(0.5)
sz = {r["date"]: r for r in kline("0.399001")}

dates = [r["date"] for r in sh if r["date"] in sz]
close = [r["close"] for r in sh if r["date"] in sz]
amt = [r["amt"] + sz[r["date"]]["amt"] for r in sh if r["date"] in sz]
pct = [r["pct"] for r in sh if r["date"] in sz]

e12, e26 = ema(close, 12), ema(close, 26)
dif = [a - b for a, b in zip(e12, e26)]
dea = ema(dif, 9)
bar = [2 * (a - b) for a, b in zip(dif, dea)]

N = len(dates)
print(f"区间 {dates[0]} ~ {dates[-1]}，{N} 个交易日\n")
print(f"{'日期':11s} {'收盘':>9s} {'涨跌%':>7s} {'DIF':>7s} {'DEA':>7s} {'柱':>7s} "
      f"{'柱态':>4s} {'零轴':>3s} {'量比5':>6s} {'60分位':>5s} {'K线形态':>12s}")

for i in range(N - 30, N):
    a = amt[i]
    r5 = a / (sum(amt[i - 5:i]) / 5)
    win60 = amt[max(0, i - 59):i + 1]
    p60 = sum(1 for x in win60 if x <= a) / len(win60) * 100
    b = bar[i]
    if i >= 1:
        bstate = "长" if abs(b) > abs(bar[i - 1]) else "缩"
    else:
        bstate = "-"
    cross = "上" if dif[i] > 0 else "下"
    # 简单 K 线形态
    row = next(x for x in sh if x["date"] == dates[i])
    o, c, h, l = row["open"], close[i], row["high"], row["low"]
    body = abs(c - o)
    upper = h - max(o, c)
    lower = min(o, c) - l
    rng = h - l if h > l else 1e-9
    if body / rng < 0.2:
        shape = "十字/小实体"
    elif c > o and upper > body:
        shape = "阳线带上影"
    elif c > o:
        shape = "实体阳线"
    elif c < o and lower > body:
        shape = "阴线带下影"
    else:
        shape = "实体阴线"
    print(f"{dates[i]:11s} {c:>9.2f} {pct[i]:>+7.2f} {dif[i]:>+7.2f} {dea[i]:>+7.2f} "
          f"{b:>+7.2f} {bstate:>4s} {cross:>3s} {r5:>6.2f} {p60:>5.0f} {shape:>12s}")

# 找出最近 30 日中的金叉/死叉
print("\n== 最近 30 日金叉/死叉 ==")
for i in range(N - 30, N):
    if i >= 1 and dif[i - 1] <= dea[i - 1] and dif[i] > dea[i]:
        print(f"  {dates[i]}  金叉  DIF {dif[i]:+.2f} (零轴{'上' if dif[i] > 0 else '下'})  量比5 {amt[i]/(sum(amt[i-5:i])/5):.2f}")
    if i >= 1 and dif[i - 1] >= dea[i - 1] and dif[i] < dea[i]:
        print(f"  {dates[i]}  死叉  DIF {dif[i]:+.2f} (零轴{'上' if dif[i] > 0 else '下'})  量比5 {amt[i]/(sum(amt[i-5:i])/5):.2f}")
