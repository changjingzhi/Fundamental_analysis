# -*- coding: utf-8 -*-
"""2026-12-03 工商银行（601398）量价状态分析底稿。

口径（见 qa/2026-12-03-放量与缩量的判断口径.md）：
  量比5/20 = 当日成交额 / 前 5/20 日平均成交额
  分位      = 当日成交额在含当日过去 N 日中的百分位
  z20      = (当日 - 前20日均值) / 前20日标准差
  MACD      = EMA12 - EMA26 / DEA9 / 柱 = 2*(DIF-DEA)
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


def kline(sec, beg="20240101", end="20500101"):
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
            "vol": float(p[5]) if p[5] else 0.0,          # 手
            "amt": float(p[6]) / 1e8 if p[6] else 0.0,    # 亿元
            "pct": float(p[8]) if p[8] else 0.0,
            "turn": float(p[10]) if p[10] else 0.0,
        })
    return rows


def ema(vals, n):
    k = 2 / (n + 1)
    out, prev = [], vals[0]
    for v in vals:
        prev = prev + k * (v - prev)
        out.append(prev)
    return out


def analyze(name, rows, tail=45):
    print(f"\n{'='*20} {name} {'='*20}")
    n = len(rows)
    close = [r["close"] for r in rows]
    amt = [r["amt"] for r in rows]
    vol = [r["vol"] for r in rows]
    dif = [a - b for a, b in zip(ema(close, 12), ema(close, 26))]
    dea = ema(dif, 9)
    bar = [2 * (a - b) for a, b in zip(dif, dea)]

    def ma(k, i):
        return sum(close[i - k + 1:i + 1]) / k if i >= k - 1 else None

    print(f"{'日期':11s} {'收盘':>7s} {'涨跌%':>6s} {'额(亿)':>8s} {'量比5':>5s} {'量比20':>6s} "
          f"{'60分位':>5s} {'250分位':>6s} {'z20':>5s} {'柱':>6s} {'DIF':>6s} {'形态':>9s}")
    for i in range(max(0, n - tail), n):
        r5 = amt[i] / (sum(amt[i - 5:i]) / 5) if i >= 5 else None
        r20 = amt[i] / (sum(amt[i - 20:i]) / 20) if i >= 20 else None
        w60 = amt[max(0, i - 59):i + 1]
        w250 = amt[max(0, i - 249):i + 1]
        p60 = sum(1 for x in w60 if x <= amt[i]) / len(w60) * 100
        p250 = sum(1 for x in w250 if x <= amt[i]) / len(w250) * 100
        if i >= 20:
            m = sum(amt[i - 20:i]) / 20
            sd = (sum((x - m) ** 2 for x in amt[i - 20:i]) / 20) ** 0.5
            z = (amt[i] - m) / sd if sd else 0
        else:
            z = None
        r = rows[i]
        body = abs(r["close"] - r["open"])
        upper = r["high"] - max(r["open"], r["close"])
        lower = min(r["open"], r["close"]) - r["low"]
        rng = r["high"] - r["low"] if r["high"] > r["low"] else 1e-9
        if body / rng < 0.2:
            shape = "星/小实体"
        elif r["close"] >= r["open"]:
            shape = "阳带上影" if upper > body else "实体阳线"
        else:
            shape = "阴带下影" if lower > body else "实体阴线"
        f = lambda v, w, p=2: f"{v:>{w}.{p}f}" if v is not None else " " * (w - 1) + "-"  # noqa: E731
        print(f"{r['date']:11s} {r['close']:>7.2f} {r['pct']:>+6.2f} {amt[i]:>8.1f} "
              f"{f(r5, 5)} {f(r20, 6)} {p60:>5.0f} {p250:>6.0f} {f(z, 5)} "
              f"{bar[i]:>+6.2f} {dif[i]:>+6.2f} {shape:>9s}")

    # 全期分布（个股自己的阈值）
    r5s = sorted(amt[i] / (sum(amt[i - 5:i]) / 5) for i in range(5, n))
    q = lambda arr, p: arr[int(len(arr) * p)]  # noqa: E731
    print(f"  [量比5 分布] P10 {q(r5s,0.10):.2f} P25 {q(r5s,0.25):.2f} "
          f"中位 {q(r5s,0.50):.2f} P75 {q(r5s,0.75):.2f} P90 {q(r5s,0.90):.2f} P95 {q(r5s,0.95):.2f}")

    last = rows[-1]
    hi = max(r["high"] for r in rows[-250:])
    lo = min(r["low"] for r in rows[-250:])
    print(f"  52周区间 {lo:.2f} ~ {hi:.2f}，现价距高点 {(last['close']/hi-1)*100:+.1f}%")
    for k in (20, 60, 250):
        m = ma(k, n - 1)
        if m:
            print(f"  MA{k} {m:.2f}  现价{'上方' if last['close'] > m else '下方'} {(last['close']/m-1)*100:+.2f}%")
    for span, label in [(5, "近5日"), (10, "近10日"), (20, "近20日")]:
        base = rows[-span - 1]["close"]
        cum = (last["close"] / base - 1) * 100
        amt_avg = sum(amt[-span:]) / span
        print(f"  {label}: {cum:+.2f}%  日均额 {amt_avg:,.1f} 亿")
    # 金叉死叉
    print("  == 近 60 日 金叉/死叉 ==")
    for i in range(max(1, n - 60), n):
        if dif[i - 1] <= dea[i - 1] and dif[i] > dea[i]:
            print(f"    {rows[i]['date']}  金叉 DIF {dif[i]:+.2f} (零轴{'上' if dif[i] > 0 else '下'})")
        if dif[i - 1] >= dea[i - 1] and dif[i] < dea[i]:
            print(f"    {rows[i]['date']}  死叉 DIF {dif[i]:+.2f} (零轴{'上' if dif[i] > 0 else '下'})")
    return rows


icbc = kline("1.601398")
time.sleep(0.5)
bank = kline("0.399986")
analyze("工商银行 601398", icbc)
analyze("中证银行 399986", bank, tail=25)

# 相对强弱：工行 vs 中证银行 近 20 日
print("\n== 工行 vs 中证银行（近 20 日累计）==")
for name, rows in [("工商银行", icbc), ("中证银行", bank)]:
    last = rows[-1]["close"]
    for span in (5, 10, 20):
        base = rows[-span - 1]["close"]
        print(f"  {name} 近{span:2d}日 {(last/base-1)*100:+6.2f}%", end="")
    print()

# 实时估值（腾讯）
print("\n== 腾讯实时估值 ==")
try:
    url = "https://qt.gtimg.cn/q=sh601398,sh000001"
    ps = ("$ProgressPreference='SilentlyContinue';"
          "[Console]::OutputEncoding=[System.Text.Encoding]::GBK;"
          f"(Invoke-WebRequest -Uri '{url}' -Headers @{{'User-Agent'='Mozilla/5.0'}} -TimeoutSec 20).Content")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                         capture_output=True, timeout=60)
    txt = out.stdout.decode("gbk", "ignore")
    for line in txt.strip().splitlines():
        if "=" not in line:
            continue
        f = line.split("=")[1].strip('";').split("~")
        if len(f) > 46:
            print(f"  {f[1]}: 现价 {f[3]}  昨收 {f[4]}  涨跌 {f[32]}%  "
                  f"PE {f[39]}  PB {f[46]}  总市值 {f[45]} 亿  换手 {f[38]}%")
except Exception as e:  # noqa: BLE001
    print(f"  估值抓取失败: {e}")
