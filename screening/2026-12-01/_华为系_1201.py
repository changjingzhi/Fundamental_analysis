# -*- coding: utf-8 -*-
"""华为系核心标的（2026-12-01）：今日 / 近 5 日 / 近 20 日 + 市值估值，分组汇总。"""
import json
import re
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
      "Referer": "https://gu.qq.com"}

GROUPS = {
    "整车·鸿蒙智行": [
        ("601127", "赛力斯", "问界"),
        ("600733", "北汽蓝谷", "享界"),
        ("600418", "江淮汽车", "尊界"),
        ("000625", "长安汽车", "阿维塔/引望"),
    ],
    "昇腾算力": [
        ("002261", "拓维信息", "昇腾服务器"),
        ("000034", "神州数码", "神州鲲泰"),
        ("000628", "高新发展", "华鲲振宇"),
        ("600839", "四川长虹", "算力整机"),
        ("002152", "广电运通", "昇腾一体机"),
    ],
    "鸿蒙生态": [
        ("301236", "软通动力", "鸿蒙/昇腾"),
        ("000158", "常山北明", "鸿蒙"),
        ("300339", "润和软件", "鸿蒙/欧拉"),
        ("688609", "九联科技", "鸿蒙"),
        ("300598", "诚迈科技", "鸿蒙/统信"),
    ],
    "哈勃持股·芯片链": [
        ("688536", "思瑞浦", "哈勃持股·模拟"),
        ("688234", "天岳先进", "哈勃持股·SiC"),
        ("688141", "杰华特", "哈勃持股·电源"),
        ("688110", "东芯股份", "哈勃持股·存储"),
        ("688182", "灿勤科技", "哈勃持股·陶瓷"),
        ("688120", "华海清科", "哈勃持股·CMP"),
        ("688361", "中科飞测", "哈勃持股·量测"),
        ("688048", "长光华芯", "哈勃持股·激光"),
    ],
    "汽车零部件": [
        ("605333", "沪光股份", "线束"),
        ("603348", "文灿股份", "一体化压铸"),
        ("601799", "星宇股份", "车灯"),
        ("688533", "上声电子", "声学"),
        ("002463", "沪电股份", "服务器/汽车PCB"),
    ],
}


def tcode(c):
    return ("sh" if c.startswith(("6", "9")) else "sz") + c


def sina_kline(code, n=25):
    url = (f"https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
           f"CN_MarketData.getKLineData?symbol={tcode(code)}&scale=240&ma=no&datalen={n}")
    req = urllib.request.Request(url, headers={**UA, "Referer": "https://finance.sina.com.cn"})
    raw = urllib.request.urlopen(req, timeout=25).read().decode("gbk", "ignore")
    return json.loads(re.sub(r'(\w+):', r'"\1":', raw))


all_codes = [c for lst in GROUPS.values() for c, _, _ in lst]
quote = {}
for i in range(0, len(all_codes), 20):
    batch = all_codes[i:i + 20]
    raw = urllib.request.urlopen(
        urllib.request.Request("https://qt.gtimg.cn/q=" + ",".join(tcode(c) for c in batch), headers=UA),
        timeout=25).read().decode("gbk", "ignore")
    for seg in raw.strip().split(";"):
        if "v_" not in seg:
            continue
        b = seg.split('="')[1].rstrip('"').split("~")
        if len(b) > 46:
            quote[b[2]] = b

print(f"{'名称':10s} {'标签':16s} {'现价':>8s} {'今日%':>7s} {'5日%':>7s} {'20日%':>8s} {'市值(亿)':>9s} {'PE':>8s} {'PB':>6s}")
group_stats = {}
for gname, lst in GROUPS.items():
    print(f"\n--- {gname} ---")
    rets5, rets20, rets1 = [], [], []
    for code, name, tag in lst:
        b = quote.get(code)
        if not b:
            print(f"{name:10s} {tag:16s} 行情缺失")
            continue
        def fnum(idx):
            try:
                return float(b[idx])
            except (ValueError, IndexError):
                return None
        price, pct1 = fnum(3), fnum(32)
        mc, pe, pb = fnum(45), fnum(39), fnum(46)
        try:
            arr = sina_kline(code)
            close = [float(x["close"]) for x in arr]
            pct5 = (close[-1] / close[-6] - 1) * 100 if len(close) >= 6 else None
            pct20 = (close[-1] / close[0] - 1) * 100 if len(close) >= 20 else None
        except Exception:  # noqa: BLE001
            pct5 = pct20 = None
        time.sleep(0.15)
        s = lambda v, d=2: (f"{v:+.{d}f}" if v is not None else "-")  # noqa: E731
        print(f"{name:10s} {tag:16s} {price:>8.2f} {s(pct1):>7s} {s(pct5):>7s} {s(pct20):>8s} "
              f"{(f'{mc:,.0f}' if mc else '-'):>9s} {(f'{pe:.1f}' if pe else '-'):>8s} {(f'{pb:.2f}' if pb else '-'):>6s}")
        if pct1 is not None:
            rets1.append(pct1)
        if pct5 is not None:
            rets5.append(pct5)
        if pct20 is not None:
            rets20.append(pct20)
    group_stats[gname] = (rets1, rets5, rets20)

print("\n== 分组等权平均 ==")
print(f"{'分组':16s} {'今日%':>8s} {'5日%':>8s} {'20日%':>8s} {'样本':>4s}")
for g, (a, b5, b20) in group_stats.items():
    m = lambda x: f"{sum(x)/len(x):+.2f}" if x else "-"  # noqa: E731
    print(f"{g:16s} {m(a):>8s} {m(b5):>8s} {m(b20):>8s} {len(a):>4d}")
allr1 = [x for a, _, _ in group_stats.values() for x in a]
allr5 = [x for _, a, _ in group_stats.values() for x in a]
allr20 = [x for _, _, a in group_stats.values() for x in a]
m = lambda x: f"{sum(x)/len(x):+.2f}" if x else "-"  # noqa: E731
print(f"{'合计等权':16s} {m(allr1):>8s} {m(allr5):>8s} {m(allr20):>8s} {len(allr1):>4d}")
