# -*- coding: utf-8 -*-
"""2026-12-01 补抓：① 指数今日开高低收 ② 新浪 ETF 日线 ③ 上证指数今日 1 分钟轨迹。"""
import json
import os
import re
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "code", "a_share_analyzer"))
import fetcher  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def sina_get(url):
    req = urllib.request.Request(url, headers={**UA, "Referer": "https://finance.sina.com.cn"})
    return urllib.request.urlopen(req, timeout=25).read().decode("gbk", "ignore")


# ---------- ① 指数今日开高低 ----------
QF = "f43,f44,f45,f46,f60,f170"
INDEXES = [
    ("1.000922", "中证红利"), ("1.000016", "上证50"), ("1.000300", "沪深300"),
    ("1.000001", "上证指数"), ("0.399001", "深证成指"), ("1.000852", "中证1000"),
    ("0.399006", "创业板指"), ("1.000688", "科创50"), ("0.399986", "中证银行"),
]
print("== 指数今日开/高/低/收 ==")
print(f"{'指数':8s} {'昨收':>9s} {'今开':>9s} {'开幅%':>7s} {'最高':>9s} {'最低':>9s} {'收盘':>9s} {'收幅%':>7s} {'高→收%':>7s}")
for sec, label in INDEXES:
    url = f"https://push2.eastmoney.com/api/qt/stock/get?secid={sec}&invt=2&fltt=2&fields={QF}"
    try:
        d = fetcher._get(url).get("data") or {}
        prev, op, hi, lo, cl = d.get("f60"), d.get("f46"), d.get("f44"), d.get("f45"), d.get("f43")
        opg = (op / prev - 1) * 100 if prev else 0
        h2c = (cl / hi - 1) * 100 if hi else 0
        print(f"{label:8s} {prev:>9.2f} {op:>9.2f} {opg:>+6.2f}% {hi:>9.2f} {lo:>9.2f} {cl:>9.2f} {d.get('f170'):>+6.2f}% {h2c:>+6.2f}%")
    except Exception as e:  # noqa: BLE001
        print(f"{label:8s} FAIL {str(e)[:60]}")

# ---------- ② 新浪 ETF 日线 ----------
ETFS = [
    ("sh512800", "银行ETF"), ("sh512000", "券商ETF"), ("sh515220", "煤炭ETF"),
    ("sh512480", "半导体ETF"), ("sh512760", "芯片ETF"), ("sh512660", "军工ETF"),
    ("sz159928", "消费ETF"), ("sh512170", "医疗ETF"), ("sh512400", "有色ETF"),
    ("sh515790", "光伏ETF"), ("sz159611", "电力ETF"), ("sh515210", "钢铁ETF"),
    ("sz159806", "新能源车ETF"), ("sh512980", "传媒ETF"), ("sh515120", "创新药ETF"),
    ("sh516160", "新能源ETF"),
]
print("\n== ETF 日线（新浪，近 8 日）==")
print(f"{'ETF':12s} " + " ".join(f"{d:>8s}" for d in ["11-20", "11-23", "11-24", "11-25", "11-26", "11-27", "11-30", "12-01"]))
out = {}
for code, label in ETFS:
    url = (f"https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
           f"CN_MarketData.getKLineData?symbol={code}&scale=240&ma=no&datalen=12")
    try:
        raw = sina_get(url)
        raw = re.sub(r'(\w+):', r'"\1":', raw)  # 非标准 JSON 键补引号
        arr = json.loads(raw)
    except Exception as e:  # noqa: BLE001
        print(f"{label:12s} FAIL {str(e)[:50]}")
        continue
    hist = {x["day"][5:]: x for x in arr}
    cells, prev_c = [], None
    for d in ["11-20", "11-23", "11-24", "11-25", "11-26", "11-27", "11-30", "12-01"]:
        if d in hist:
            c = float(hist[d]["close"])
            if prev_c:
                cells.append(f"{(c/prev_c-1)*100:>+7.2f}%")
            else:
                cells.append(f"{'—':>8s}")
            prev_c = c
        else:
            cells.append(f"{'-':>8s}")
    print(f"{label:12s} " + " ".join(cells))
    out[label] = hist

# 区间累计
print("\n== ETF 区间累计 ==")
print(f"{'ETF':12s} {'11-27→12-01':>12s} {'11-20→12-01':>12s}")
for label, hist in out.items():
    c27 = float(hist["11-27"]["close"]) if "11-27" in hist else None
    c20 = float(hist["11-20"]["close"]) if "11-20" in hist else None
    last = float(hist[max(hist)]["close"])
    s27 = f"{(last/c27-1)*100:+.2f}%" if c27 else "  -  "
    s20 = f"{(last/c20-1)*100:+.2f}%" if c20 else "  -  "
    print(f"{label:12s} {s27:>12s} {s20:>12s}")

# ---------- ③ 上证指数今日 1 分钟 ----------
print("\n== 上证指数 12-01 分时（关键时点）==")
url = ("https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=1.000001"
       "&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57,f58"
       "&klt=1&fqt=0&beg=20261201&end=20261201")
try:
    ks = (fetcher._get(url).get("data") or {}).get("klines") or []
    for r in ks:
        p = r.split(",")
        hhmm = p[0][11:16]
        if hhmm in ("09:31", "09:35", "10:00", "10:30", "11:00", "11:30",
                    "13:05", "13:30", "14:00", "14:30", "14:50", "15:00"):
            print(f"  {hhmm}  开{p[1]:>9} 收{p[2]:>9} 高{p[3]:>9} 低{p[4]:>9}")
except Exception as e:  # noqa: BLE001
    print("  FAIL", str(e)[:80])
