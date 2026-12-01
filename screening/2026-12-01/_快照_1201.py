# -*- coding: utf-8 -*-
"""2026-12-01 市场快照：政策拐点后首个交易日。

内容：
1) 指数实时（东财 push2）
2) 板块代理 ETF 实时（东财，失败自动回退新浪）
3) 指数日线（beg=20261113，横截面 + 两市成交额）
4) ETF 日线（beg=20261120，算 11-27 政策日 / 11-20 基准的累计）
"""
import os
import sys
import time
import urllib.request
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "code", "a_share_analyzer"))
import fetcher  # noqa: E402

print(f"抓取时间: {datetime.now():%Y-%m-%d %H:%M:%S}")

QF = "f43,f46,f47,f48,f58,f60,f169,f170"


def q(sec):
    url = (f"https://push2.eastmoney.com/api/qt/stock/get?secid={sec}"
           f"&invt=2&fltt=2&fields={QF}")
    try:
        return fetcher._get(url).get("data") or {}
    except Exception as e:  # noqa: BLE001
        return {"err": str(e)[:80]}


INDEXES = [
    ("1.000922", "中证红利"),
    ("1.000016", "上证50"),
    ("1.000300", "沪深300"),
    ("1.000001", "上证指数"),
    ("0.399001", "深证成指"),
    ("1.000852", "中证1000"),
    ("0.399006", "创业板指"),
    ("1.000688", "科创50"),
    ("0.399986", "中证银行"),
]

print("\n== 指数实时 ==")
print(f"{'指数':8s} {'现价':>10s} {'涨跌%':>8s} {'成交额(亿)':>10s}")
for sec, label in INDEXES:
    d = q(sec)
    if d.get("err"):
        print(f"{label:8s} FAIL {d['err']}")
    else:
        amt = d.get("f48")
        amt = f"{amt/1e8:,.0f}" if isinstance(amt, (int, float)) else "-"
        print(f"{label:8s} {d.get('f43'):>10} {d.get('f170'):>8}% {amt:>10s}")
    time.sleep(0.3)

# ---------- ETF：东财优先，失败回退新浪 ----------
ETFS = [
    ("1.512800", "sh512800", "银行ETF"),
    ("1.512000", "sh512000", "券商ETF"),
    ("1.515220", "sh515220", "煤炭ETF"),
    ("1.512480", "sh512480", "半导体ETF"),
    ("1.512760", "sh512760", "芯片ETF"),
    ("1.512660", "sh512660", "军工ETF"),
    ("0.159928", "sz159928", "消费ETF"),
    ("1.512170", "sh512170", "医疗ETF"),
    ("1.512400", "sh512400", "有色ETF"),
    ("1.515790", "sh515790", "光伏ETF"),
    ("0.159611", "sz159611", "电力ETF"),
    ("1.515210", "sh515210", "钢铁ETF"),
    ("0.159806", "sz159806", "新能源车ETF"),
    ("1.512980", "sh512980", "传媒ETF"),
    ("1.515120", "sh515120", "创新药ETF"),
    ("1.516160", "sh516160", "新能源ETF"),
]

print("\n== 板块代理 ETF 实时（东财）==")
etf_live = {}
for sec, sina, label in ETFS:
    d = q(sec)
    if d.get("err") or not isinstance(d.get("f43"), (int, float)):
        etf_live[label] = None
        print(f"{label:12s} FAIL")
    else:
        etf_live[label] = (d["f43"], d.get("f170"), (d.get("f48") or 0) / 1e8)
        print(f"{label:12s} {d.get('f43'):>8} {d.get('f170'):>+7.2f}% {(d.get('f48') or 0)/1e8:>8.2f}亿")
    time.sleep(0.3)

fail = [x for x in ETFS if etf_live.get(x[2]) is None]
if fail:
    print(f"\n== ETF 新浪补抓（东财失败 {len(fail)} 只）==")
    url = "https://hq.sinajs.cn/list=" + ",".join(s for _, s, _ in fail)
    req = urllib.request.Request(url, headers={
        "Referer": "https://finance.sina.com.cn",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    })
    raw = urllib.request.urlopen(req, timeout=20).read().decode("gbk", "ignore")
    for line in raw.strip().split("\n"):
        if '="' not in line:
            continue
        code = line.split("hq_str_")[1].split("=")[0]
        label = next((n for _, c, n in ETFS if c == code), code)
        f = line.split('="')[1].rstrip('";').split(",")
        if len(f) < 10 or not f[3]:
            print(f"{label:12s} EMPTY")
            continue
        try:
            price, prev, amount = float(f[3]), float(f[2]), float(f[9])
            pct = (price / prev - 1) * 100 if prev else 0
            etf_live[label] = (price, pct, amount / 1e8)
            print(f"{label:12s} {price:>8.3f} {pct:>+7.2f}% {amount/1e8:>8.2f}亿")
        except (ValueError, IndexError):
            print(f"{label:12s} PARSE_FAIL")

# ---------- 日线 ----------
def kline_sec(sec, beg="20261113", end="20500101", fqt=0):
    fields2 = "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61"
    url = (f"https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={sec}"
           f"&fields1=f1,f2,f3,f4,f5,f6&fields2={fields2}&klt=101&fqt={fqt}"
           f"&beg={beg}&end={end}")
    try:
        data = fetcher._get(url).get("data")
        return data.get("klines") if data else []
    except Exception:  # noqa: BLE001
        return []


print("\n== 指数日线（beg=20261113）==")
daily = {}
for sec, label in INDEXES:
    rows = []
    for r in kline_sec(sec):
        p = r.split(",")
        rows.append({
            "date": p[0][5:],
            "close": float(p[2]),
            "amt": float(p[6]) / 1e8 if p[6] else 0.0,
            "pct": float(p[8]) if p[8] else 0.0,
        })
    daily[label] = rows
    print(f"\n-- {label} --")
    for r in rows[-7:]:
        print(f"  {r['date']}  收 {r['close']:>9.2f}  {r['pct']:>+7.2f}%  成交 {r['amt']:>9,.0f}亿")
    time.sleep(0.3)

print("\n== 两市成交额（上证+深成 口径，亿）==")
sh = {r["date"]: r["amt"] for r in daily.get("上证指数", [])}
sz = {r["date"]: r["amt"] for r in daily.get("深证成指", [])}
prev = None
for d in sorted(set(sh) & set(sz)):
    tot = sh[d] + sz[d]
    chg = f"{(tot/prev-1)*100:+.1f}%" if prev else "—"
    print(f"  {d}  {tot:>9,.0f}   环比 {chg}")
    prev = tot

print("\n== 指数累计涨跌（复利）==")
for label, rows in daily.items():
    if not rows:
        continue
    idx = {r["date"]: r["close"] for r in rows}
    last = rows[-1]
    base20, base27 = idx.get("11-20"), idx.get("11-27")
    s20 = f"{(last['close']/base20-1)*100:+.2f}%" if base20 else "  -  "
    s27 = f"{(last['close']/base27-1)*100:+.2f}%" if base27 else "  -  "
    print(f"  {label:8s} 11-20→{last['date']}: {s20:>8s}   11-27→{last['date']}: {s27:>8s}")

print("\n== ETF 日线区间（beg=20261120）==")
print(f"{'ETF':12s} {'11-27':>8s} {'12-01':>8s} {'两日累计':>9s} {'11-20起':>9s}")
etf_rows = []
for sec, _, label in ETFS:
    hist = {}
    for r in kline_sec(sec, beg="20261120", fqt=0):
        p = r.split(",")
        hist[p[0][5:]] = (float(p[8]), float(p[6]) / 1e8)
    dates = sorted(hist)
    if not dates:
        print(f"{label:12s} NO_DATA")
        etf_rows.append((label, None, None, None, None))
        continue
    d27, last = hist.get("11-27"), hist[dates[-1]]
    cum27 = (1 + d27[0] / 100) * (1 + last[0] / 100) - 1 if d27 else None
    cum20 = None
    if "11-20" in hist:
        chain = [hist[k][0] for k in dates if k > "11-20"]
        acc = 1.0
        for x in chain:
            acc *= 1 + x / 100
        cum20 = acc - 1
    f = lambda v: f"{v*100:+.2f}%" if v is not None else "   -  "  # noqa: E731
    print(f"{label:12s} {d27[0]:>+7.2f}% {last[0]:>+7.2f}% {f(cum27):>9s} {f(cum20):>9s}")
    etf_rows.append((label, d27[0], last[0], cum27, cum20))
    time.sleep(0.3)

print("\n== ETF 12-01 成交额（实时）==")
for label, _, _, _, _ in etf_rows:
    v = etf_live.get(label)
    if v:
        print(f"  {label:12s} {v[2]:>7.2f}亿")
