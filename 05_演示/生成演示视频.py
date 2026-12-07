# -*- coding: utf-8 -*-
"""
生成题目A演示视频（3—5 分钟 MP4）。
所有画面均来自本次真实交付物：index.html 真实截图、两张真实图表、
40 行人工台账与三方对账表真实数据；文字为解说字幕，不编造数据与截图。
依赖：Pillow、imageio-ffmpeg（提供 ffmpeg 二进制）。
运行：python 05_演示/生成演示视频.py
输出：05_演示/演示视频.mp4
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import subprocess, shutil, sys

ROOT = Path(__file__).resolve().parents[1]
WORK = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "05_演示" / "_frames"
WORK.mkdir(parents=True, exist_ok=True)
OUT = ROOT / "05_演示" / "演示视频.mp4"

W, H = 1280, 720
BAR_TOP, BAR_BOT = 76, 116
CONTENT_H = H - BAR_TOP - BAR_BOT
FONT = "C:/Windows/Fonts/msyh.ttc"
F_TITLE = ImageFont.truetype(FONT, 30)
F_SUB = ImageFont.truetype(FONT, 21)
F_FOOT = ImageFont.truetype(FONT, 15)
NAVY = "#12395F"
BLUE = "#3C6E9E"
ORANGE = "#B4551A"
LIGHT = "#F4F7FB"
GREY = "#5A6B7B"

# 视频素材目录（由 WorkBuddy 采集的真实截图）
SHOTS = Path("C:/Users/31271/AppData/Local/Temp/vidwork")
CATALOG = SHOTS / "catalog.png"
FULL = SHOTS / "full.png"
Q_CHANNEL = SHOTS / "q_channel.png"
Q_REFUND = SHOTS / "q_refund.png"
Q_AMOUNT = SHOTS / "q_amount.png"
CH1 = ROOT / "04_报告" / "图表" / "图1_按质量维度的得分对比.png"
CH2 = ROOT / "04_报告" / "图表" / "图2_按表的记录数与问题数对比.png"


def wrap(text, font, max_w, draw):
    """按像素宽度换行（中英文混排）。"""
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        t = cur + ch
        if draw.textlength(t, font=font) > max_w and cur:
            lines.append(cur); cur = ch
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def fit(img, box_w, box_h):
    """等比缩放居中贴到白底上，返回 (新图, 粘贴坐标)。"""
    iw, ih = img.size
    s = min(box_w / iw, box_h / ih)
    nw, nh = max(1, int(iw * s)), max(1, int(ih * s))
    im = img.resize((nw, nh), Image.LANCZOS).convert("RGB")
    canvas = Image.new("RGB", (box_w, box_h), "white")
    canvas.paste(im, ((box_w - nw) // 2, (box_h - nh) // 2))
    return canvas


def text_frame(title, lines, note=""):
    """纯文字说明页（真实数字，逐条可追溯到交付包文件）。"""
    im = Image.new("RGB", (W, H), LIGHT)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, BAR_TOP], fill=NAVY)
    d.text((32, 20), title, font=F_TITLE, fill="white")
    y = BAR_TOP + 28
    for ln in lines:
        d.text((48, y), ln, font=F_SUB, fill="#1D2C3A")
        y += 40
    if note:
        d.text((48, H - BAR_BOT - 34), note, font=F_FOOT, fill=GREY)
    return im


def shot_frame(title, path, caption, note=""):
    """真实截图页。"""
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, BAR_TOP], fill=NAVY)
    d.text((32, 20), title, font=F_TITLE, fill="white")
    src = Image.open(path).convert("RGB")
    inner = fit(src, W - 80, CONTENT_H - 20)
    im.paste(inner, (40, BAR_TOP + 10))
    d.rectangle([0, H - BAR_BOT, W, H], fill="#E8EFF7")
    d.rectangle([0, H - BAR_BOT, 8, H], fill=ORANGE)
    for i, ln in enumerate(wrap(caption, F_SUB, W - 90, d)[:3]):
        d.text((32, H - BAR_BOT + 12 + i * 30), ln, font=F_SUB, fill="#1D2C3A")
    if note:
        d.text((W - 320, H - 30), note, font=F_FOOT, fill=GREY)
    return im


def table_frame(title, headers, rows, caption, widths=None):
    """把真实 CSV 内容画成表格页。"""
    im = Image.new("RGB", (W, H), LIGHT)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, BAR_TOP], fill=NAVY)
    d.text((32, 20), title, font=F_TITLE, fill="white")
    n = len(headers)
    widths = widths or [int((W - 96) / n)] * n
    x0, y0 = 48, BAR_TOP + 34
    rowh = 42
    d.rectangle([x0, y0, x0 + sum(widths), y0 + rowh], fill=BLUE)
    x = x0
    for h, w in zip(headers, widths):
        d.text((x + 8, y0 + 10), h, font=F_FOOT, fill="white"); x += w
    for r, row in enumerate(rows):
        yy = y0 + rowh * (r + 1)
        if yy + rowh > H - BAR_BOT - 10: break
        d.rectangle([x0, yy, x0 + sum(widths), yy + rowh],
                    fill="white" if r % 2 == 0 else "#EDF3FA")
        x = x0
        for c, w in zip(row, widths):
            txt = str(c)
            while d.textlength(txt, font=F_FOOT) > w - 14 and len(txt) > 2:
                txt = txt[:-2] + "…"
            d.text((x + 8, yy + 12), txt, font=F_FOOT, fill="#1D2C3A"); x += w
    d.rectangle([0, H - BAR_BOT, W, H], fill="#E8EFF7")
    d.rectangle([0, H - BAR_BOT, 8, H], fill=ORANGE)
    for i, ln in enumerate(wrap(caption, F_SUB, W - 90, d)[:3]):
        d.text((32, H - BAR_BOT + 12 + i * 30), ln, font=F_SUB, fill="#1D2C3A")
    return im


# ---------- 14 页幻灯片，全部基于真实交付物 ----------
slides = []

slides.append(text_frame("题目A｜企业数据资产目录与质量巡检助手", [
    "演示视频 · 数据治理专员：沈鹤（202364106）",
    "",
    "基准日 2026-12-01　｜　脱敏模拟数据　｜　单机离线工具 + 静态报告",
    "",
    "内容：资产目录检索 → 血缘与质量分 → 40 行人工台账 → 对账 →",
    "质量分与敏感性 → 两张可视化 → 整改建议 → 一键复现",
    "",
    "本报告所有数字均可用包内脚本与计算表复现。",
], "交付包：202364106-沈鹤-企业数据资产目录与质量巡检助手"))

slides.append(text_frame("一、数据资产盘点（真实数据，双路交叉验证）", [
    "products.csv 400 行 / 8 列　customers.csv 2,500 行 / 9 列",
    "orders.csv 25,997 行 / 14 列　合计 31 个原始字段",
    "变更单新增：refunds.csv 200 行、customers_v2 两个新字段、channel_map",
    "",
    "关键判断：order_id 不是行级主键——25,997 行仅 18,000 个订单号；",
    "(order_id, line_no) 存在 250 组、500 行完全重复。",
    "该结论由分组计数得出，不是按字段名推测。",
    "",
    "读取方案：dtype=str, keep_default_na=False，日期按文本读入；",
    "pandas 与 Python 标准库 csv 模块两路复算一致。",
], "证据：02_分析/计算脚本/生成报告与过程产物.py、01_数据/原始数据说明.md"))

slides.append(shot_frame("二、资产目录界面（离线单文件，双击即用）",
    CATALOG,
    "39 个字段按主题域/表/字段展示，含业务含义、类型、必填、取值范围、敏感级别与判断依据；支持关键词检索。",
    "03_应用/index.html"))

slides.append(shot_frame("三、按字段检索：channel（真实运行结果）",
    Q_CHANNEL,
    "输入 channel 后过滤出 2 个字段：orders.channel 与 customers_v2.prefer_channel；下方同时显示血缘关系（v2）与质量分速览。",
    "真实截图 · 非摆拍"))

slides.append(shot_frame("四、血缘关系与质量分速览（v2）",
    Q_REFUND,
    "血缘：products→orders、customers→orders、orders→refunds（15 行无法关联）；v1 总分 95.072、v2 总分 95.440、40 行样本检出率 92.31%、误报 0 条。",
    "与 04_报告/分析报告.pdf 一致"))

slides.append(shot_frame("五、完整目录长页（含资产检索 / 血缘 / 质量分）",
    FULL,
    "同一页面自顶向下依次为检索区、血缘关系（v2）、质量分速览；线上版本见 sh12345a.github.io/data-asset-catalog/。",
    "可离线双击打开"))

# 40 行台账真实数据（读取交付包 CSV）
ledger = ROOT / "06_过程" / "手算稿" / "40行人工问题台账.csv"
import csv as _csv
with open(ledger, encoding="utf-8-sig", newline="") as f:
    lr = list(_csv.reader(f))
hdr = lr[0][:5]
sample = [r[:5] for r in lr[1:9]]
slides.append(table_frame("六、40 行人工问题台账（S1 手算基准）",
    hdr, sample,
    "抽样命令 orders.sample(n=40, random_state=20261015)，逐行判断空值/重复/孤儿外键/格式不一致/金额异常/时间倒挂；14 个标记落在 13 行上。",
    [150, 150, 240, 240, 240]))

rec = ROOT / "06_过程" / "对账表" / "手算-工具-报告三方对账表.csv"
with open(rec, encoding="utf-8-sig", newline="") as f:
    rr = list(_csv.reader(f))
slides.append(table_frame("七、手算—工具—报告三方对账",
    rr[0][:5], [r[:5] for r in rr[1:8]],
    "按行检出率 12/13 = 92.31%（要求≥83%），误报 0 条（要求≤3）；唯一漏报定位到 CSV 第 19,357 行，属口径差异，映射后自动消除。",
    [200, 200, 200, 200, 240]))

slides.append(text_frame("八、质量规则与质量分模型", [
    "11 条基础规则覆盖完整性、唯一性、有效性、一致性、参照完整性、及时性；",
    "变更单后新增 4 条：R12 退款关联、R13 退款非正、R14 退款超额、R15 新增字段枚举。",
    "",
    "质量分 = Σ(维度权重 × 维度得分)，维度得分 = 100 × (1 − 命中行数/25,997)。",
    "权重来源：相关方关注点 × 修复成本；维度命中按行去重，不重复计分。",
    "",
    "敏感性：单一维度权重 ±10pp，其余等比缩放，总分波动 94.527—95.617，",
    "没有任何单一调整能让总分跌破 94 分，结论稳健。",
], "证据：02_分析/质量规则清单.csv、质量分敏感性.csv"))

slides.append(shot_frame("九、图1　按质量维度的得分对比",
    CH1,
    "六维度 v1/v2 并列；唯一变化是有效性从 90.714 升至 92.553（+1.839 分），对应渠道枚举映射，说明变更收益集中在口径统一而非数据变干净。",
    "200 dpi / 2380 px"))

slides.append(shot_frame("十、图2　按表的记录数与问题数对比",
    CH2,
    "记录数 400 / 2,500 / 25,997 / 200；问题行 250 / 1,634 / 6,234 / 28（按行去重）。orders 问题密度与绝对量最大，应优先治理。",
    "双路交叉核对"))

slides.append(text_frame("十一、三条整改建议（按影响排序，含口径）", [
    "建议一 修复金额与非正值异常：395 行勾稽偏差 >0.01 元，绝对差额 144,083.77 元；",
    "　口径：仅这 395 行按行取绝对值求和，不含四舍五入行、不含估算。",
    "建议二 统一渠道口径与门店规则：消除 1,587 行非标准写法，7 类收敛为 4 类。",
    "建议三 清理主键重复与孤儿外键：冗余 250 行对应实付 886,540.03 元；",
    "　孤儿 782 行对应实付 1,025,123.48 元，占全表实付 89,042,174.45 元的 1.151%。",
    "　口径：金额为原表实付原值，未剔除负实付，是「涉及规模」而非「损失金额」。",
], "证据：04_报告/分析报告.pdf 第四章、02_分析/质量巡检结果_v1.csv"))

slides.append(text_frame("十二、AI 使用与纠错记录（红线②）", [
    "按课程模板 9 列填写，覆盖数据清洗、指标设计、建模检索、可视化、",
    "报告撰写、事实核验六个环节共 10 条；记录 6 处 AI 输出被修正。",
    "",
    "典型：①「渠道就三种」→ 实测 7 种写法/4 类语义；",
    "②「order_id 是主键」→ 25,997 行仅 18,000 订单号；",
    "③ pandas 默认解析 290 行倒挂 → 显式五格式后 282 行；",
    "④「空值填 0」→ 保留空值并标「待确认」。",
    "",
    "每条写明原文、修正、判断依据、核验方式与证据位置。",
], "06_过程/AI使用记录.md、06_过程/AI纠错记录.md"))

slides.append(text_frame("十三、一键复现（红线③：核心数字可复算）", [
    " cd 202364106-沈鹤-企业数据资产目录与质量巡检助手",
    " pip install pandas matplotlib",
    " python 01_数据/清洗脚本/清洗与主数据.py",
    " python 02_分析/计算脚本/生成报告与过程产物.py",
    " python 02_分析/计算脚本/生成图表.py",
    "",
    "脚本全部相对路径、只读原始 CSV，原始数据已随包附带；",
    "产出 summary.json、40 行台账、巡检结果 v1/v2、两张图表，",
    "可复现 95.072 / 95.440 / 92.31% 等报告核心数字。",
], "源码清单.md 列出全部 6 个脚本 + 1 个离线 HTML"))

slides.append(text_frame("十四、交付清单与说明", [
    "Word 报告 + PDF 报告（8—12 页，正文约 1.17 万字）",
    "交付包 zip：数据、脚本、图表、过程留痕、AI 记录、澄清与决策日志",
    "作品访问链接：sh12345a.github.io/data-asset-catalog/",
    "源代码仓库：github.com/SH12345A/data-asset-catalog",
    "",
    "说明：本视频由真实界面截图、真实图表与真实台账数据自动合成，",
    "配解说字幕，未伪造数据、截图或他人成果；局限与「待确认」项已在报告第七章如实标注。",
    "",
    "沈鹤　202364106　基准日 2026-12-01",
], "题目A｜企业数据资产目录与质量巡检助手"))

# ---------- 写帧 ----------
for i, im in enumerate(slides, 1):
    im.save(WORK / f"slide{i:02d}.png")
print(f"生成 {len(slides)} 帧")

SEC = 18  # 每页 18 秒 → 14×18 = 252 秒 = 4 分 12 秒
lst = WORK / "frames.txt"
with open(lst, "w", encoding="utf-8") as f:
    for i in range(1, len(slides) + 1):
        f.write(f"file '{(WORK / f'slide{i:02d}.png').as_posix()}'\n")
        f.write(f"duration {SEC}\n")
    f.write(f"file '{(WORK / f'slide{len(slides):02d}.png').as_posix()}'\n")

import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
cmd = [FF, "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
       "-vf", "fps=25,format=yuv420p", "-c:v", "libx264", "-preset", "medium",
       "-crf", "23", "-movflags", "+faststart", "-an", str(OUT)]
r = subprocess.run(cmd, capture_output=True, text=True)
if r.returncode != 0:
    print("FFMPEG ERROR:\n", r.stderr[-3000:]); raise SystemExit(1)
print("视频已生成:", OUT, OUT.stat().st_size, "bytes")
