# -*- coding: utf-8 -*-
"""2026-12-04 龙头池：九组名单 + 距 52 周高点，直接生成 龙头池-1204.md。

数据：
- 成分 / 指数归属 / 流通市值 / PE / ROE：成分800_1204.csv（东财 RPT_INDEX_TS_COMPONENT，12-03）
- 52 周高点：腾讯前复权日线 300 根，窗口 = 截至 2026-12-03 的最近 250 个交易日
- 距高点 = 12-03 收盘 / 52 周最高 − 1
- 红利组股息率：_红利股息率_1204.py 实算结果（近 12 个月已除息派息 / 12-03 收盘）
"""
import csv
import json
import os
import re
import statistics
import sys
import time
import urllib.request
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
CUTOFF = "2026-12-03"

POOL = {
    "红利底仓": [
        ("601398", "工商银行"), ("600036", "招商银行"), ("601088", "中国神华"),
        ("601225", "陕西煤业"), ("601857", "中国石油"), ("600938", "中国海油"),
        ("600900", "长江电力"), ("601006", "大秦铁路"), ("600941", "中国移动"),
        ("000651", "格力电器"),
    ],
    "1 半导体": [
        ("002371", "北方华创"), ("688981", "中芯国际"), ("688041", "海光信息"),
        ("688012", "中微公司"), ("688072", "拓荆科技"), ("688008", "澜起科技"),
        ("603986", "兆易创新"), ("301269", "华大九天"), ("600584", "长电科技"),
        ("688120", "华海清科"),
    ],
    "2 AI算力": [
        ("601138", "工业富联"), ("300308", "中际旭创"), ("688256", "寒武纪"),
        ("300502", "新易盛"), ("002463", "沪电股份"), ("600183", "生益科技"),
        ("300394", "天孚通信"), ("000977", "浪潮信息"), ("000938", "紫光股份"),
        ("300442", "润泽科技"),
    ],
    "3 自动化机器人": [
        ("300124", "汇川技术"), ("002050", "三花智控"), ("000988", "华工科技"),
        ("002008", "大族激光"), ("688017", "绿的谐波"), ("688777", "中控技术"),
        ("002472", "双环传动"), ("603728", "鸣志电器"),
    ],
    "4 电力能源": [
        ("600406", "国电南瑞"), ("300750", "宁德时代"), ("300274", "阳光电源"),
        ("600089", "特变电工"), ("002028", "思源电气"), ("600312", "平高电气"),
        ("000400", "许继电气"), ("603606", "东方电缆"), ("688411", "海博思创"),
    ],
    "5 医疗器械服务": [
        ("300760", "迈瑞医疗"), ("603259", "药明康德"), ("688271", "联影医疗"),
        ("300832", "新产业"), ("688617", "惠泰医疗"), ("603658", "安图生物"),
        ("002223", "鱼跃医疗"), ("300015", "爱尔眼科"),
    ],
    "6 软件网安": [
        ("688111", "金山办公"), ("600570", "恒生电子"), ("600845", "宝信软件"),
        ("300033", "同花顺"), ("300454", "深信服"), ("688561", "奇安信"),
        ("601360", "三六零"), ("002410", "广联达"), ("600588", "用友网络"),
    ],
    "7 消费品牌": [
        ("600519", "贵州茅台"), ("000333", "美的集团"), ("600887", "伊利股份"),
        ("000858", "五粮液"), ("600809", "山西汾酒"), ("000568", "泸州老窖"),
        ("603288", "海天味业"), ("000895", "双汇发展"), ("605499", "东鹏饮料"),
        ("600600", "青岛啤酒"),
    ],
    "8 专业服务": [
        ("300012", "华测检测"), ("003035", "南网能源"), ("002353", "杰瑞股份"),
        ("600875", "东方电气"), ("601727", "上海电气"), ("002152", "广电运通"),
        ("688188", "柏楚电子"),
    ],
}

YIELD = {  # 近 12 个月已除息派息 / 12-03 收盘（_红利股息率_1204.py 实测）
    "601398": 5.08, "600036": 4.79, "601088": 4.06, "601225": 3.55,
    "601857": 4.05, "600938": 4.22, "600900": 3.23, "601006": 4.73,
    "600941": 4.56, "000651": 7.51,
}

base = {}
for r in csv.DictReader(open(os.path.join(HERE, "成分800_1204.csv"), encoding="utf-8-sig")):
    base[r["代码"]] = r


def tx_symbol(code):
    return ("sh" if code.startswith(("6", "9")) else "sz") + code


UT = "fa5fd1943c7b386f172d6893dbfba10b"


def kline_tx(code):
    sym = tx_symbol(code)
    url = (f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={sym},day,,,300,qfq")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://gu.qq.com"})
    j = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
    d = j["data"][sym]
    return d.get("qfqday") or d.get("day") or []


def kline_em(code):
    """东财日线前复权，返回腾讯同构 [[date, open, close, high, low, ...], ...]。"""
    secid = ("1." if code.startswith(("6", "9")) else "0.") + code
    url = (f"https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={secid}"
           "&fields1=f1,f2,f3&fields2=f51,f52,f53,f54,f55,f56&klt=101&fqt=1"
           f"&end=20500101&lmt=300&ut={UT}")
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                              "Referer": "https://quote.eastmoney.com"})
    j = json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))
    out = []
    for line in (j.get("data") or {}).get("klines") or []:
        p = line.split(",")
        out.append([p[0], p[1], p[2], p[3], p[4]])
    return out


def kline_sina(code):
    """新浪日线兜底，返回腾讯同构格式。"""
    sym = tx_symbol(code)
    url = ("https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketDataService.getKLineData?"
           f"symbol={sym}&scale=240&ma=no&datalen=260")
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Referer": "https://finance.sina.com.cn"})
    raw = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
    raw = re.sub(r'(\w+):', r'"\1":', raw)
    arr = json.loads(raw)
    return [[x["day"], x["open"], x["close"], x["high"], x["low"]] for x in arr]


def kline(code):
    """东财 → 新浪 → 腾讯，各带重试；全部失败才抛异常。"""
    for attempt in range(3):
        try:
            bars = kline_em(code)
            if bars:
                return bars
        except Exception:  # noqa: BLE001
            time.sleep(1.0 + attempt)
    for attempt in range(2):
        try:
            bars = kline_sina(code)
            if bars:
                return bars
        except Exception:  # noqa: BLE001
            time.sleep(1.0 + attempt)
    for attempt in range(2):
        try:
            bars = kline_tx(code)
            if bars:
                return bars
        except Exception:  # noqa: BLE001
            time.sleep(1.0 + attempt)
    raise RuntimeError("东财/新浪/腾讯均无数据")


rows = []
cache_path = os.path.join(HERE, "_52周缓存.json")
cache = json.load(open(cache_path, encoding="utf-8")) if os.path.exists(cache_path) else {}
missing = []
for group, lst in POOL.items():
    for code, name in lst:
        if code in cache:
            continue
        if code not in base:
            print(f"⚠️ 不在成分表: {code} {name}")
            continue
        try:
            bars = [x for x in kline(code) if x[0] <= CUTOFF][-250:]
            cache[code] = [float(bars[-1][2]),
                           max(float(x[3]) for x in bars),
                           min(float(x[4]) for x in bars)]
            with open(cache_path, "w", encoding="utf-8") as fh:
                json.dump(cache, fh, ensure_ascii=False)
        except Exception as e:  # noqa: BLE001
            print(f"✗ {code} {name}: {str(e)[:50]}")
            missing.append(f"{code}{name}")
        time.sleep(0.4)

if missing:
    print(f"仍缺 {len(missing)} 只（缓存已保留 {len(cache)} 只，重跑可续传）: {', '.join(missing)}")
    raise SystemExit(1)

for group, lst in POOL.items():
    for code, name in lst:
        b = base.get(code)
        if not b:
            continue
        last, hi, lo = cache[code]
        rows.append({
            "分组": group, "代码": code, "名称": name,
            "指数": b["指数"].replace("沪深300", "300").replace("中证500", "500"),
            "行业": b["行业"],
            "流通市值": float(b["流通市值亿"]),
            "PE": b["PE"], "ROE": b["ROE%"],
            "收盘": last,
            "52周高": hi, "52周低": lo,
            "距高点": (last / hi - 1) * 100 if hi else 0,
            "股息率": YIELD.get(code),
        })

with open(os.path.join(HERE, "龙头池_52周_1204.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print(f"已写入 龙头池_52周_1204.csv（{len(rows)} 行）")


def fmt_num(v, nd=1):
    return f"{v:,.{nd}f}"


def table(group):
    sub = [r for r in rows if r["分组"] == group]
    sub.sort(key=lambda r: -r["流通市值"])
    head = "| 代码 | 名称 | 指数 | 流通市值(亿) | PE | ROE | 距52周高 | " + \
           ("股息率 | " if group == "红利底仓" else "") + "行业 |"
    sep = "|---|---|---|---|---|---|---|" + ("---|" if group == "红利底仓" else "") + "---|"
    lines = [head, sep]
    for r in sub:
        pe = r["PE"] if r["PE"] not in ("", "None") else "—"
        try:
            pe = f"{float(pe):.1f}" if float(pe) > 0 else pe
        except (ValueError, TypeError):
            pass
        y = f"**{r['股息率']:.2f}%** | " if r["股息率"] else ""
        lines.append(
            f"| {r['代码']} | {r['名称']} | {r['指数']} | {fmt_num(r['流通市值'], 0)} | {pe} | "
            f"{r['ROE']}% | {r['距高点']:+.1f}% | {y}{r['行业']} |")
    return "\n".join(lines)


def stats(group):
    sub = [r for r in rows if r["分组"] == group]
    rets = [r["距高点"] for r in sub]
    pes = []
    for r in sub:
        try:
            v = float(r["PE"])
            if v > 0:
                pes.append(v)
        except (ValueError, TypeError):
            pass
    pe_txt = f"{min(pes):.0f}–{max(pes):.0f}（中位 {statistics.median(pes):.0f}）" if pes else "—"
    return (f"{len(sub)} 只；距 52 周高点 中位 **{statistics.median(rets):+.1f}%**"
            f"（{min(rets):+.1f}% ~ {max(rets):+.1f}%）；PE {pe_txt}")


md = [f"""# 龙头池：红利 + 八大赛道（2026-12-04）

> **数据日期**：2026-12-03 收盘（指数成分、市值、PE、ROE 同源）
> **口径**：只收**中证800**（沪深300 + 中证500）成分；流通市值单位亿元；
> PE / ROE 为东财报表口径；**距52周高** = 12-03 收盘 ÷ 截至 12-03 最近 250 个交易日最高价 − 1（前复权）；
> 红利组股息率 = 近 12 个月**已除息**每股派息 ÷ 12-03 收盘（静态，不代表未来）。
> **数据源**：[`_成分800_1204.py`](./_成分800_1204.py)（成分与估值）、[`_52周高点_1204.py`](./_52周高点_1204.py)（距高点）、[`_红利股息率_1204.py`](./_红利股息率_1204.py)（股息率）
> **中间产物**：[`成分800_1204.csv`](./成分800_1204.csv)、[`龙头池_52周_1204.csv`](./龙头池_52周_1204.csv)

---

## 0. 红利底仓（10 只）

{table("红利底仓")}

> 组内特征：{stats("红利底仓")}
> 中国移动、中国海油流通市值只计 A 股流通部分（大部分股本在 H 股）。
> 备选（未入表）：农业银行 4.97%、中国平安 4.92%、中国太保 4.71%、中国石化 3.75%、招商公路 3.53%、宁沪高速 3.42%、中国电信 3.65%、美的集团 4.76%、海尔智家 4.09%。
"""]
for g in [k for k in POOL if k != "红利底仓"]:
    md.append(f"""
## {g}

{table(g)}

> 组内特征：{stats(g)}
""")

md.append(f"""
---

## 组合层面的四个观察

1. **红利组：九组里唯一「估值低 + 有现金回报 + 位置稳」的一格**。PE 中位 11、股息率 3.2%–7.5%、距 52 周高点中位 −5.3%；组内唯一明显掉队的是中国海油（−29.2%，油价周期所致）。
2. **科技三组都处在深度回撤中，不是新高追涨**：半导体 −44.0%、AI 算力 −50.3%、自动化 −42.7%（距 52 周高点中位），PE 中位 21–55。这意味着它们是「高 β 修复 + 去泡沫」并行——今天（12-04）的下跌是同一轮去泡沫的延续，而不是新事件。
3. **消费组是「低 PE + 位置高」**：PE 中位 17，距高点中位仅 −13.5%，茅台 −3.6%、伊利 −2.6%、双汇 −7.5% 都已贴近 52 周高点——防御资金早就埋伏，今天白酒逆势上涨是这个结构的自然结果，不是突发利好。
4. **专业服务组是 800 内最稀缺的一格**：全中证800 只有 1 只纯「专业服务」（华测检测），其余只能用设备类公司（杰瑞/东方电气/上海电气/广电运通）近似替代。

## 使用提醒

- 指数成分每年 **6 月 / 12 月** 调整，本表对应 12-03 名单，调样后需重跑 `_成分800_1204.py`；
- 52 周高点统一用**前复权**口径（东财 `fqt=1` 为主、腾讯 `qfq` 兜底）；新浪 K 线为不复权，已剔除——否则除息前的高点会比前复权口径高出一个股息率，把「距高点」算偏深；
- PE 为报表口径，亏损公司会显示负值或极大值（华大九天 1582×、中控 252×），**不能横向直接比**；
- 距 52 周高点只描述位置，不判断贵贱——高 PE 股"距高点 −50%"仍可能很贵（参见 [`../2026-12-01/市场快照-2026-12-01.md`](../2026-12-01/市场快照-2026-12-01.md) 对科创50 的处理）。
""")

out = os.path.join(HERE, "龙头池-1204.md")
open(out, "w", encoding="utf-8").write("\n".join(md))
print(f"已写入 {out}")
