# -*- coding: utf-8 -*-
"""
题目A｜企业数据资产目录与质量巡检助手 —— 数据清洗与主数据脚本
作者：沈鹤 / 202364106

功能（只读原始数据，结果另存，绝不改动源表）：
  1. 按 channel_map.csv 把 7 种渠道写法统一为 4 类标准枚举；
  2. 解析 5 种日期格式并输出标准日期 order_date_std；
  3. 按公式 数量×单价×(1-折扣) 重算应付金额，输出 pay_expect / pay_diff；
  4. 原样复制 customers_v2 与 refunds 到清洗后数据目录，供后续建模使用。

运行：python 01_数据/清洗脚本/清洗与主数据.py   （在项目根目录执行）
依赖：pandas
路径：全部基于脚本所在位置相对定位，无硬编码绝对路径，换电脑可直接运行。
"""
from pathlib import Path
from datetime import datetime
import pandas as pd

# 以脚本自身位置定位交付包根目录（parents[2] = 项目根目录）
ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "01_数据/原始数据包"
INC = RAW / "增量数据"
BASE = RAW / "90_原始数据"
OUT = ROOT / "01_数据/清洗后数据"
OUT.mkdir(parents=True, exist_ok=True)

# ---------- 1. 读取原始文件（dtype=str 防止前导零/编码被吞） ----------
orders = pd.read_csv(BASE / "orders.csv", dtype=str, keep_default_na=False)
cust_v2 = pd.read_csv(INC / "customers_v2.csv", dtype=str, keep_default_na=False)
refunds = pd.read_csv(INC / "refunds.csv", dtype=str, keep_default_na=False)
cmap = pd.read_csv(INC / "channel_map.csv", dtype=str, keep_default_na=False)
channel_map = dict(zip(cmap["旧值"], cmap["新值"]))

# ---------- 2. 渠道标准化 ----------
# 未出现在映射表中的值保持原样，便于巡检阶段识别非法枚举
orders["channel_raw"] = orders["channel"]
orders["channel"] = orders["channel"].map(lambda x: channel_map.get(x, x))

# ---------- 3. 日期标准化 ----------
# 业务材料中出现的 5 种写法；无法解析的返回空串并留待规则 R06 判定
def parse_date(s):
    s = str(s).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%d/%m/%Y", "%Y年%m月%d日"):
        try:
            return pd.Timestamp(datetime.strptime(s, fmt))
        except ValueError:
            continue
    return pd.NaT

orders["order_date_std"] = orders["order_date"].map(parse_date).dt.strftime("%Y-%m-%d").fillna("")

# ---------- 4. 金额勾稽 ----------
# 保留两位小数，阈值 0.01 元由分析脚本使用；此处仅输出差额
num = orders[["quantity", "unit_price", "discount_rate", "pay_amount", "cost_amount"]].apply(
    pd.to_numeric, errors="coerce"
)
orders["pay_expect"] = (num.quantity * num.unit_price * (1 - num.discount_rate)).round(2)
orders["pay_diff"] = (num.pay_amount - orders["pay_expect"]).round(2)

# ---------- 5. 输出（原始 CSV 不变） ----------
orders.to_csv(OUT / "orders_v2_映射后.csv", index=False, encoding="utf-8-sig")
cust_v2.to_csv(OUT / "customers_v2_副本.csv", index=False, encoding="utf-8-sig")
refunds.to_csv(OUT / "refunds_副本.csv", index=False, encoding="utf-8-sig")

print("清洗完成：")
print(f"  订单行 {len(orders)}，渠道映射 {len(channel_map)} 条，输出目录 {OUT}")
print(f"  渠道分布：{orders['channel'].value_counts().to_dict()}")
print(f"  日期无法解析 {int((orders['order_date_std'] == '').sum())} 行；"
      f"金额差额>0.01 元 {int((orders['pay_diff'].abs() > 0.01).sum())} 行")
