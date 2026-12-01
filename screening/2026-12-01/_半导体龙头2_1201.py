# -*- coding: utf-8 -*-
"""A 股半导体各细分龙头（2026-12-01 收盘）：腾讯 qt.gtimg.cn 口径。"""
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
      "Referer": "https://gu.qq.com"}

STOCKS = [
    # 晶圆代工 / IDM
    ("688981", "中芯国际", "晶圆代工"),
    ("688347", "华虹公司", "晶圆代工"),
    ("688396", "华润微", "IDM·功率"),
    ("600460", "士兰微", "IDM·功率"),
    ("600745", "闻泰科技", "IDM·功率"),
    # 设备
    ("002371", "北方华创", "设备"),
    ("688012", "中微公司", "设备·刻蚀"),
    ("688072", "拓荆科技", "设备·薄膜"),
    ("688082", "盛美上海", "设备·清洗"),
    ("688120", "华海清科", "设备·CMP"),
    ("688037", "芯源微", "设备·涂胶显影"),
    ("300567", "精测电子", "设备·量测"),
    # 材料
    ("688126", "沪硅产业", "材料·硅片"),
    ("605358", "立昂微", "材料·硅片"),
    ("688019", "安集科技", "材料·CMP"),
    ("300054", "鼎龙股份", "材料·CMP"),
    ("300666", "江丰电子", "材料·靶材"),
    ("002409", "雅克科技", "材料·前驱体"),
    # 算力 / 数字设计
    ("688041", "海光信息", "设计·CPU/DCU"),
    ("688256", "寒武纪", "设计·AI芯片"),
    ("688047", "龙芯中科", "设计·CPU"),
    ("002049", "紫光国微", "设计·特种IC"),
    ("688385", "复旦微电", "设计·FPGA"),
    ("300474", "景嘉微", "设计·GPU"),
    # 存储
    ("603986", "兆易创新", "存储·NOR/DRAM"),
    ("300223", "北京君正", "存储·车规"),
    ("301308", "江波龙", "存储·模组"),
    ("688525", "佰维存储", "存储·模组"),
    # 模拟 / 电源
    ("300661", "圣邦股份", "模拟"),
    ("688536", "思瑞浦", "模拟"),
    ("688052", "纳芯微", "模拟·车规"),
    ("688798", "艾为电子", "模拟·消费"),
    # CIS
    ("603501", "韦尔股份", "CIS"),
    ("688213", "思特威", "CIS"),
    ("688728", "格科微", "CIS"),
    # 射频
    ("300782", "卓胜微", "射频"),
    ("688153", "唯捷创芯", "射频"),
    # 功率
    ("603290", "斯达半导", "功率·IGBT"),
    ("688187", "时代电气", "功率·IGBT"),
    ("605111", "新洁能", "功率·MOSFET"),
    ("300373", "扬杰科技", "功率·二极管"),
    # 封测
    ("600584", "长电科技", "封测"),
    ("002156", "通富微电", "封测"),
    ("002185", "华天科技", "封测"),
    ("688362", "甬矽电子", "封测·先进"),
    # 第三代半导体
    ("600703", "三安光电", "化合物·SiC/LED"),
    ("688234", "天岳先进", "化合物·SiC衬底"),
    # EDA
    ("301269", "华大九天", "EDA"),
    ("688206", "概伦电子", "EDA"),
    # 其他
    ("301095", "广立微", "EDA·良率"),
    ("300346", "南大光电", "材料·光刻胶"),
]


def tcode(code):
    return ("sh" if code.startswith(("6", "9")) else "sz") + code


data = {}
for i in range(0, len(STOCKS), 25):
    batch = STOCKS[i:i + 25]
    url = "https://qt.gtimg.cn/q=" + ",".join(tcode(c) for c, _, _ in batch)
    raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25).read().decode("gbk", "ignore")
    for seg in raw.strip().split(";"):
        if "v_" not in seg:
            continue
        body = seg.split('="')[1].rstrip('"').split("~")
        if len(body) < 47:
            continue
        data[body[2]] = body

rows = []
for code, name, seg in STOCKS:
    f = data.get(code)
    if not f:
        rows.append((name, seg, None, None, None, None))
        continue
    def num(idx):
        try:
            return float(f[idx])
        except (ValueError, IndexError):
            return None
    rows.append((name, seg, num(45), num(32), num(39), num(46)))

ok = [r for r in rows if r[2] is not None]
ok.sort(key=lambda r: r[2], reverse=True)

print("== 半导体细分龙头（按总市值排序，2026-12-01 收盘 / 腾讯口径）==")
print(f"{'名称':10s} {'细分':14s} {'总市值(亿)':>10s} {'今日%':>7s} {'PE(TTM)':>9s} {'PB':>7s}")
for name, seg, mc, pct, pe, pb in ok:
    s = lambda v, d=1: f"{v:,.{d}f}" if v is not None else "-"  # noqa: E731
    print(f"{name:10s} {seg:14s} {s(mc):>10s} {s(pct, 2):>7s} {s(pe):>9s} {s(pb, 2):>7s}")

miss = [r[0] for r in rows if r[2] is None]
if miss:
    print("\n未取到:", "、".join(miss))
