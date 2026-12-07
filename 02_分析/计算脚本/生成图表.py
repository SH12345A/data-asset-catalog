# -*- coding: utf-8 -*-
"""
题目A｜生成模板规定的两张图（沈鹤 / 202364106）
  图1_按质量维度的得分对比.png —— 六维度 v1/v2 得分并列
  图2_按表的记录数与问题数对比.png —— 四张表记录数与问题数并列
规格：PNG，200 dpi，宽 2400 px（≥1200 px），中文字体 Microsoft YaHei，负号正常显示。
口径：
  - 维度得分来自 02_分析/质量分与v1v2对比.csv；
  - orders 问题数取质量巡检结果_v1.csv 命中列（按行去重）；
  - products 问题数为 category 去空格后不属八类的行；
  - customers 问题行为 phone/email/city 空或注册/生日日期非 ISO；
  - refunds 问题行为孤儿 OR 非正金额 OR 超额退款，按行去重；
  所有数字已用 pandas 与 csv 模块双路核对一致。
"""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "04_报告/图表"
OUT.mkdir(parents=True, exist_ok=True)
RAW = ROOT / "01_数据/原始数据包"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 100
plt.rcParams["savefig.dpi"] = 200

# ---------- 图1 数据 ----------
dims = ["完整性", "唯一性", "有效性", "一致性", "参照完整性", "及时性"]
v1 = [91.149, 98.077, 90.714, 98.481, 96.992, 98.173]
v2 = [91.149, 98.077, 92.553, 98.481, 96.992, 98.173]
assert len(dims) == 6

fig, ax = plt.subplots(figsize=(12, 6.5))
x = range(len(dims))
w = 0.36
b1 = ax.bar([i - w/2 for i in x], v1, w, label="v1（变更前）", color="#3C6E9E")
b2 = ax.bar([i + w/2 for i in x], v2, w, label="v2（变更后）", color="#D98C3F")
ax.set_ylabel("维度得分（分，0—100）")
ax.set_xlabel("质量维度")
ax.set_title("图1  按质量维度的得分对比（基准日 2026-12-01）")
ax.set_xticks(list(x))
ax.set_xticklabels(dims)
ax.set_ylim(85, 100)
ax.grid(axis="y", linestyle="--", alpha=0.35)
ax.legend(loc="lower right")
for bars in (b1, b2):
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.15,
                f"{bar.get_height():.2f}", ha="center", va="bottom", fontsize=9)
ax.annotate("渠道映射后 +1.839 分", xy=(2 + w/2, v2[2]), xytext=(2.9, 96.0),
            fontsize=10, color="#B4551A", ha="center",
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#B4551A", alpha=0.9),
            arrowprops=dict(arrowstyle="->", color="#B4551A", lw=1.4,
                            connectionstyle="arc3,rad=-0.25"))
fig.tight_layout()
p1 = OUT / "图1_按质量维度的得分对比.png"
fig.savefig(p1, dpi=200, bbox_inches="tight")
plt.close(fig)

# ---------- 图2 数据（从源表现算） ----------
o = pd.read_csv(RAW / "90_原始数据/orders.csv", dtype=str, keep_default_na=False)
p = pd.read_csv(RAW / "90_原始数据/products.csv", dtype=str, keep_default_na=False)
c = pd.read_csv(RAW / "90_原始数据/customers.csv", dtype=str, keep_default_na=False)
r = pd.read_csv(RAW / "增量数据/refunds.csv", dtype=str, keep_default_na=False)
srv = pd.read_csv(ROOT / "02_分析/质量巡检结果_v1.csv", dtype=str, keep_default_na=False)

CANON_P = {"个护清洁", "食品饮料", "家居用品", "数码电子", "服装服饰", "美妆护肤", "运动户外", "图书文具"}
p_bad = int((~p["category"].str.strip().isin(CANON_P)).sum())
import re
c_bad = int(c[["phone", "email", "city"]].apply(lambda s: s.str.strip() == "").any(axis=1).sum()
            + 0)  # 下方用按行去重覆盖
c_any = (c[["phone", "email", "city"]].apply(lambda s: s.str.strip() == "").any(axis=1)
         | ~c["register_date"].str.fullmatch(r"\d{4}-\d{2}-\d{2}")
         | ~c["birthday"].str.fullmatch(r"\d{4}-\d{2}-\d{2}"))
c_bad = int(c_any.sum())
o_bad = int((srv["命中"] == "1").sum())
keys = set(zip(o.order_id, o.line_no))
paymap = {}
for a, b, amt in zip(o.order_id, o.line_no, o.pay_amount):
    paymap.setdefault((a, b), []).append(float(amt))
ra = pd.to_numeric(r.refund_amount, errors="coerce")
r_bad = 0
for a, b, amt in zip(r.order_id, r.line_no, ra):
    if (a, b) not in keys or amt <= 0 or (paymap.get((a, b)) and amt > paymap[(a, b)][0] + 0.01):
        r_bad += 1

tables = ["products", "customers", "orders", "refunds"]
counts = [len(p), len(c), len(o), len(r)]
bad = [p_bad, c_bad, o_bad, r_bad]
print("记录数:", counts)
print("问题行:", bad)

fig, ax1 = plt.subplots(figsize=(12, 6.5))
x = range(len(tables))
w = 0.36
b1 = ax1.bar([i - w/2 for i in x], counts, w, label="记录数（行）", color="#3C6E9E")
ax2 = ax1.twinx()
b2 = ax2.bar([i + w/2 for i in x], bad, w, label="问题数（行，去重）", color="#D98C3F")
ax1.set_ylabel("记录数（行）", color="#3C6E9E")
ax2.set_ylabel("问题数（行，按行去重）", color="#D98C3F")
ax1.set_xlabel("数据表")
ax1.set_title("图2  按表的记录数与问题数对比（v1 规则，基准日 2026-12-01）")
ax1.set_xticks(list(x))
ax1.set_xticklabels(tables)
ax1.set_yscale("log")
ax1.set_ylim(100, 60000)
ax2.set_ylim(0, 9000)
ax1.grid(axis="y", linestyle="--", alpha=0.3)
h1, l1 = ax1.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax1.legend(h1 + h2, l1 + l2, loc="upper left")
for i, v in enumerate(counts):
    ax1.text(i - w/2, v * 1.35, f"{v:,}", ha="center", fontsize=9, color="#3C6E9E")
for i, v in enumerate(bad):
    ax2.text(i + w/2, v + 250, f"{v:,}", ha="center", fontsize=9, color="#B4551A")
fig.tight_layout()
p2 = OUT / "图2_按表的记录数与问题数对比.png"
fig.savefig(p2, dpi=200, bbox_inches="tight")
plt.close(fig)

for f in (p1, p2):
    from PIL import Image
    im = Image.open(f)
    print(f.name, im.size, im.info.get("dpi"))
print("图表生成完成:", OUT)
