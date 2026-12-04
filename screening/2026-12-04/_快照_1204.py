# -*- coding: utf-8 -*-
"""2026-12-04 市场快照：高开低走 / 天量前高无量突破失败。

内容：
1) 指数实时（腾讯 qt.gtimg.cn 批量：开 / 高 / 低 / 现价 / 涨跌% / 成交额）
2) 两市成交额日线（东财 push2his，带 ut）——11-30 天量以来的量能路径
3) 涨跌家数（东财 ulist.np f104 / f105 / f106）
4) 行业板块涨跌幅前后 10（东财 clist m:90 t:2，含主力净流入）
5) 权重股 + 化工链 + 农业 / 半导体代表（腾讯批量）
6) 外盘：美股 / 港股（腾讯）、商品与美元（东财）、富时 A50（新浪）

口径说明：
- 盘中运行 = 半日快照（打印抓取时间）；收盘后重跑 = 全天口径。
- 成交额：腾讯字段 37 单位为万元；东财日线 f57 单位为元。
- 本机 Python 直连时好时坏，JSON 接口失败会自动退回 PowerShell 通道。
"""
import json
import subprocess
import sys
import urllib.request
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


# ---------------- 通道 ----------------
def http_json(url, referer=None, timeout=25):
    headers = {"User-Agent": UA, "Accept": "*/*"}
    if referer:
        headers["Referer"] = referer
    try:
        req = urllib.request.Request(url, headers=headers)
        return json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8"))
    except Exception:  # noqa: BLE001 —— 退回 PowerShell
        h = f"$h=@{{'User-Agent'='{UA}';" + (f"'Referer'='{referer}';" if referer else "") + "};"
        ps = ("$ProgressPreference='SilentlyContinue';"
              "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;" + h +
              f"(Invoke-RestMethod -Uri '{url}' -Headers $h -TimeoutSec {timeout})"
              " | ConvertTo-Json -Depth 12 -Compress")
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                             capture_output=True, timeout=timeout + 60)
        if out.returncode != 0:
            raise RuntimeError(out.stderr.decode("utf-8", "ignore")[:200])
        return json.loads(out.stdout.decode("utf-8-sig"))


def tx_batch(codes):
    """腾讯批量行情：返回 {code: 字段数组}。字段 3=现价 4=昨收 5=今开
    32=涨跌% 33=高 34=低 37=成交额(万元) 30=时间。"""
    url = "https://qt.gtimg.cn/q=" + ",".join(codes)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://gu.qq.com"})
    raw = urllib.request.urlopen(req, timeout=20).read().decode("gbk", "ignore")
    out = {}
    for line in raw.strip().split("\n"):
        if '="' not in line:
            continue
        code = line.split("=")[0].split("_")[-1].strip()
        out[code] = line.split('="')[1].rstrip('";').split("~")
    return out


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


print(f"抓取时间: {datetime.now():%Y-%m-%d %H:%M:%S}")

# ---------------- 1. 指数实时 ----------------
INDEXES = [
    ("sh000001", "上证指数"), ("sz399001", "深证成指"), ("sz399006", "创业板指"),
    ("sh000300", "沪深300"), ("sh000688", "科创50"), ("sh000016", "上证50"),
    ("sz399905", "中证500"), ("sz399852", "中证1000"), ("sh000922", "中证红利"),
    ("sz399986", "中证银行"), ("bj899050", "北证50"),
]
print("\n== 1. 指数实时（腾讯）==")
print(f"{'指数':10s}{'今开':>10s}{'最高':>10s}{'最低':>10s}{'现价':>10s}"
      f"{'开盘%':>8s}{'涨跌%':>8s}{'高→现':>8s}{'成交额(亿)':>11s}")
live = tx_batch([c for c, _ in INDEXES])
for code, label in INDEXES:
    b = live.get(code)
    if not b or len(b) < 38:
        print(f"{label:10s}  FAIL")
        continue
    now, prev, op = fnum(b[3]), fnum(b[4]), fnum(b[5])
    hi, lo, amt = fnum(b[33]), fnum(b[34]), fnum(b[37])
    if None in (now, prev, op, hi, lo):
        print(f"{label:10s}  PARSE_FAIL")
        continue
    gapp = (op / prev - 1) * 100
    fade = (now / hi - 1) * 100 if hi else 0.0
    print(f"{label:10s}{op:>10.2f}{hi:>10.2f}{lo:>10.2f}{now:>10.2f}"
          f"{gapp:>+7.2f}%{fnum(b[32]):>+7.2f}%{fade:>+7.2f}%{amt/1e4:>11,.0f}")

# 开盘 = 最高 的“开盘即顶”标记
flag = [lb for c, lb in INDEXES
        if (b := live.get(c)) and fnum(b[3]) and fnum(b[5]) and fnum(b[33])
        and abs(fnum(b[5]) - fnum(b[33])) < 1e-6]
print(f"  开盘价=当日最高: {'、'.join(flag) if flag else '无'}")

# ---------------- 2. 两市成交额日线 ----------------
UT = "fa5fd1943c7b386f172d6893dbfba10b"
print("\n== 2. 两市成交额日线（东财，亿）==")


def kline(secid, lmt=8):
    url = (f"https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={secid}"
           f"&fields1=f1,f2,f3&fields2=f51,f53,f56,f57&klt=101&fqt=1"
           f"&end=20500101&lmt={lmt}&ut={UT}")
    return http_json(url, referer="https://quote.eastmoney.com").get("data", {}).get("klines", [])


amounts = {}
for secid, label in (("1.000001", "SH"), ("0.399001", "SZ")):
    for r in kline(secid):
        p = r.split(",")
        amounts.setdefault(p[0], {})[label] = (float(p[3]) / 1e8, float(p[1]), float(p[2]))

today = datetime.now().strftime("%Y-%m-%d")
is_halfday = datetime.now().hour < 15
prev_tot = None
for d in sorted(amounts):
    if "SH" not in amounts[d] or "SZ" not in amounts[d]:
        continue
    tot = amounts[d]["SH"][0] + amounts[d]["SZ"][0]
    if d == today and is_halfday:
        chg = "半日口径"
    else:
        chg = f"{(tot / prev_tot - 1) * 100:+.1f}%" if prev_tot else "—"
    print(f"  {d}  沪 {amounts[d]['SH'][0]:>6,.0f} + 深 {amounts[d]['SZ'][0]:>6,.0f}"
          f" = {tot:>7,.0f}   环比 {chg}")
    prev_tot = tot

if today in amounts and is_halfday:
    prev_day = max(k for k in amounts if k < today)
    ytot = sum(v[0] for v in amounts[prev_day].values())
    ttot = sum(v[0] for v in amounts[today].values())
    print(f"  ⚠️ 今日为盘中半日口径，已成交 {ttot / ytot:.0%} 于 {prev_day} 全天 "
          f"（{ttot:,.0f} / {ytot:,.0f} 亿），环比不可比")

# ---------------- 3. 涨跌家数 ----------------
print("\n== 3. 涨跌家数（东财）==")
ad_url = ("https://push2.eastmoney.com/api/qt/ulist.np/get?fltt=2"
          "&secids=1.000001,0.399001&fields=f12,f14,f104,f105,f106")
try:
    diff = http_json(ad_url, referer="https://quote.eastmoney.com")["data"]["diff"]
    up = sum(d["f104"] for d in diff)
    down = sum(d["f105"] for d in diff)
    flat = sum(d["f106"] for d in diff)
    print(f"  沪深合计  涨 {up} / 跌 {down} / 平 {flat}   涨跌比 1:{down / max(up, 1):.1f}")
except Exception as e:  # noqa: BLE001
    print(f"  FAIL {str(e)[:100]}")

# ---------------- 4. 行业板块前后 10 ----------------
print("\n== 4. 行业板块（东财 m:90 t:2）==")


def sectors(po, title):
    url = ("https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=10&po=" + str(po) +
           "&np=1&fltt=2&fid=f3&fs=m:90+t:2&fields=f3,f14,f62")
    try:
        for d in http_json(url, referer="https://quote.eastmoney.com")["data"]["diff"]:
            print(f"  {title} {d['f14']:10s} {d['f3']:>+6.2f}%  净流入 {d['f62'] / 1e8:>+7.2f}亿")
    except Exception as e:  # noqa: BLE001
        print(f"  {title} FAIL {str(e)[:80]}")


sectors(1, "涨")
sectors(0, "跌")

# ---------------- 5. 个股 ----------------
STOCKS = [
    ("sh601398", "工商银行"), ("sh601288", "农业银行"), ("sh600036", "招商银行"),
    ("sh600519", "贵州茅台"), ("sz000858", "五粮液"), ("sh601857", "中国石油"),
    ("sh601318", "中国平安"), ("sz300750", "宁德时代"), ("sh688981", "中芯国际"),
    ("sh600160", "巨化股份"), ("sh600096", "云天化"), ("sz000422", "湖北宜化"),
    ("sh600141", "兴发集团"), ("sh600371", "万向德农"),
]
print("\n== 5. 权重 / 化工链 / 农业 ==")
quotes = tx_batch([c for c, _ in STOCKS])
for code, label in STOCKS:
    b = quotes.get(code)
    pct = fnum(b[32]) if b and len(b) > 32 else None
    print(f"  {label:8s} {fnum(b[3]) if b else float('nan'):>9.2f}"
          f"  {pct:>+6.2f}%" if pct is not None else f"  {label:8s}  FAIL")

# ---------------- 6. 外盘 ----------------
print("\n== 6. 外盘 ==")
overseas = tx_batch(["usDJI", "usIXIC", "usINX", "hkHSI", "hkHSTECH"])
for code, label in (("usDJI", "道指"), ("usIXIC", "纳指"), ("usINX", "标普500"),
                    ("hkHSI", "恒生指数"), ("hkHSTECH", "恒生科技")):
    b = overseas.get(code)
    if b and len(b) > 32:
        print(f"  {label:8s} {fnum(b[3]):>10.2f}  {fnum(b[32]):>+6.2f}%   {b[30]}")

try:
    com = http_json("https://push2.eastmoney.com/api/qt/ulist.np/get?fltt=2"
                    "&secids=100.UDI,101.GC00Y,101.SI00Y,101.HG00Y,101.CL00Y"
                    "&fields=f12,f14,f2,f3", referer="https://quote.eastmoney.com")
    for d in com["data"]["diff"]:
        print(f"  {d['f14']:10s} {d['f2']:>10.2f}  {d['f3']:>+6.2f}%")
except Exception as e:  # noqa: BLE001
    print(f"  商品 FAIL {str(e)[:80]}")

try:
    req = urllib.request.Request("https://hq.sinajs.cn/list=hf_CHA50CFD", headers={
        "User-Agent": UA, "Referer": "https://finance.sina.com.cn"})
    raw = urllib.request.urlopen(req, timeout=15).read().decode("gbk", "ignore")
    f = raw.split('="')[1].rstrip('";').split(",")
    now, hi, lo, ref = fnum(f[0]), fnum(f[4]), fnum(f[5]), fnum(f[8])
    print(f"  A50期货    {now:>10.2f}  {(now / ref - 1) * 100 if ref else 0:>+6.2f}%"
          f"   高 {hi:.0f} 低 {lo:.0f}  {f[6]}")
except Exception as e:  # noqa: BLE001
    print(f"  A50 FAIL {str(e)[:80]}")

print("\n提示：盘中运行是半日口径，收盘后重跑本脚本即为全天口径。")
