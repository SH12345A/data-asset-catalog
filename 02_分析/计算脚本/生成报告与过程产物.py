# -*- coding: utf-8 -*-
"""
题目A 企业数据资产目录与质量巡检助手
生成：报告正文 Markdown、数据字典、质量规则清单、对账表、40行手算台账、
      质量分与敏感性表、清洗后数据、离线资产目录HTML。
作者：沈鹤 / 202364106
运行：python 生成报告与过程产物.py
依赖：pandas（仅用于复算；原始文件只读，不修改）
"""
from pathlib import Path
import re, json, csv
from datetime import datetime
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
# 优先读取交付包内自带的原始数据包（自包含，换电脑也能跑）；
# 若包内数据缺失，回退到课程素材原始目录。
_BUNDLED = ROOT / "01_数据/原始数据包"
SRC = _BUNDLED / "90_原始数据" if (_BUNDLED / "90_原始数据/orders.csv").exists() else ROOT.parent / "题目A_企业数据资产目录与质量巡检助手/90_原始数据"
INC = _BUNDLED / "增量数据" if (_BUNDLED / "增量数据/refunds.csv").exists() else ROOT.parent / "题目A_第三步增量数据"
OUT = ROOT
BASE_DATE = pd.Timestamp("2026-12-01")

p = pd.read_csv(SRC / "products.csv", dtype=str, keep_default_na=False)
c = pd.read_csv(SRC / "customers.csv", dtype=str, keep_default_na=False)
o = pd.read_csv(SRC / "orders.csv", dtype=str, keep_default_na=False)
c2 = pd.read_csv(INC / "customers_v2.csv", dtype=str, keep_default_na=False)
r = pd.read_csv(INC / "refunds.csv", dtype=str, keep_default_na=False)
cm = pd.read_csv(INC / "channel_map.csv", dtype=str, keep_default_na=False)
CHMAP = dict(zip(cm["旧值"], cm["新值"]))


def parse_date(s):
    s = str(s).strip()
    for f in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%d/%m/%Y", "%Y年%m月%d日"):
        try:
            return pd.Timestamp(datetime.strptime(s, f))
        except ValueError:
            pass
    return pd.NaT


od = o.order_date.map(parse_date)
cr = pd.to_datetime(o.created_at, format="%Y-%m-%d %H:%M:%S", errors="coerce")
num = o[["quantity", "unit_price", "discount_rate", "pay_amount", "cost_amount"]].apply(pd.to_numeric, errors="coerce")
expect = (num.quantity * num.unit_price * (1 - num.discount_rate)).round(2)
diff = (num.pay_amount - expect).round(2)
cust_set, prod_set = set(c.customer_id), set(p.product_id)
keydup = o.duplicated(["order_id", "line_no"], keep=False)
CANON = {"线上", "线下", "小程序", "电商"}
V1OK = {"线上", "线下", "小程序", "电商", "线上商城", "OFFLINE"}
N = len(o)

# ---------- 六类人工判定 ----------
def manual(row):
    i = row.name
    m1 = any(str(row[x]).strip() == "" for x in ["order_id", "line_no", "order_date", "product_id", "quantity", "unit_price", "discount_rate", "pay_amount", "channel", "order_status", "created_at"])
    m1 = m1 or str(row.customer_id).strip() == "" or str(row.cost_amount).strip() == "" or (row.channel.strip() == "线下" and str(row.store_id).strip() == "")
    m2 = bool(keydup[i])
    m3 = (str(row.customer_id).strip() != "" and row.customer_id not in cust_set) or (row.product_id not in prod_set)
    m4 = (not re.fullmatch(r"\d{4}-\d{2}-\d{2}", row.order_date.strip())) or (row.channel not in CANON)
    m5 = (abs(diff[i]) > 0.01) or any(num.loc[i, x] <= 0 for x in ["quantity", "unit_price", "pay_amount"]) or (str(row.cost_amount).strip() != "" and num.loc[i, "cost_amount"] <= 0)
    m6 = (pd.notna(od[i]) and pd.notna(cr[i]) and cr[i] < od[i]) or (pd.notna(od[i]) and od[i] > BASE_DATE) or (pd.notna(cr[i]) and cr[i] > BASE_DATE)
    return [int(m1), int(m2), int(m3), int(m4), int(m5), int(m6)]


MCOLS = ["空值", "重复", "孤儿外键", "格式不一致", "金额异常", "时间倒挂"]
man = pd.DataFrame(o.apply(manual, axis=1).tolist(), index=o.index, columns=MCOLS)

# ---------- v1 规则 ----------
R = {}
R["R01必填空值"] = o[["order_id", "line_no", "order_date", "product_id", "quantity", "unit_price", "discount_rate", "pay_amount", "channel", "order_status", "created_at"]].apply(lambda s: s.str.strip() == "").any(axis=1)
R["R02关键可选空值"] = (o.customer_id.str.strip() == "") | (o.cost_amount.str.strip() == "") | ((o.channel.str.strip() == "线下") & (o.store_id.str.strip() == ""))
R["R03主键重复"] = keydup
R["R04客户孤儿"] = (o.customer_id.str.strip() != "") & (~o.customer_id.isin(cust_set))
R["R05商品孤儿"] = ~o.product_id.isin(prod_set)
R["R06日期格式"] = ~o.order_date.str.strip().str.fullmatch(r"\d{4}-\d{2}-\d{2}")
R["R07渠道枚举"] = ~o.channel.isin(V1OK)
R["R08金额勾稽"] = diff.abs() > 0.01
R["R09金额非正值"] = (num.quantity <= 0) | (num.unit_price <= 0) | (num.pay_amount <= 0) | ((num.cost_amount <= 0) & (o.cost_amount.str.strip() != ""))
R["R10时间倒挂"] = pd.notna(od) & pd.notna(cr) & (cr < od)
R["R11未来日期"] = (od > BASE_DATE) | (cr > BASE_DATE)
rules = pd.DataFrame(R)
map_channel = o.channel.map(lambda x: CHMAP.get(x, x))
R2 = dict(R)
R2["R07渠道枚举"] = ~map_channel.isin(CANON)
rules2 = pd.DataFrame(R2)

DIMS = {
    "完整性": (["R01必填空值", "R02关键可选空值"], 0.20),
    "唯一性": (["R03主键重复"], 0.15),
    "有效性": (["R06日期格式", "R07渠道枚举", "R09金额非正值"], 0.20),
    "一致性": (["R08金额勾稽"], 0.15),
    "参照完整性": (["R04客户孤儿", "R05商品孤儿"], 0.20),
    "及时性": (["R10时间倒挂", "R11未来日期"], 0.10),
}


def calc_score(rs):
    sc, cnt = {}, {}
    for d, (cols, w) in DIMS.items():
        hit = rs[cols].any(axis=1)
        cnt[d] = int(hit.sum())
        sc[d] = 100 * (1 - cnt[d] / N)
    total = sum(sc[d] * w for d, (cols, w) in DIMS.items())
    return sc, cnt, total


sc1, cnt1, total1 = calc_score(rules)
sc2, cnt2, total2 = calc_score(rules2)
sens = []
for d, (cols, w0) in DIMS.items():
    for delta in (-0.10, 0.10):
        nw = {k: (v + delta if k == d else v * (1 - (w0 + delta)) / (1 - w0)) for k, (cc, v) in DIMS.items()}
        t = sum(sc1[k] * nw[k] for k in DIMS)
        sens.append((d, f"{delta:+.0%}", round(t, 3), round(t - total1, 3)))

# ---------- 抽样与对账 ----------
idx = sorted(o.sample(n=40, random_state=20261015).index.tolist())
ledger = pd.DataFrame({"CSV行号": [i + 2 for i in idx], "order_id": o.loc[idx, "order_id"].values,
                       "line_no": o.loc[idx, "line_no"].values, "channel": o.loc[idx, "channel"].values,
                       "order_date": o.loc[idx, "order_date"].values})
ledger = pd.concat([ledger.reset_index(drop=True), man.loc[idx].reset_index(drop=True), rules.loc[idx].reset_index(drop=True).astype(int).reset_index(drop=True)], axis=1)
m_any, r_any = man.any(axis=1), rules.any(axis=1)
sm, sr = m_any.loc[idx], r_any.loc[idx]
hit_n = int((sm & sr).sum()); miss_n = int((sm & ~sr).sum()); fp_n = int((~sm & sr).sum())
recall = hit_n / int(sm.sum())

# ---------- 退款 / v2 ----------
key_o = set(zip(o.order_id, o.line_no))
pay_map = o.groupby(["order_id", "line_no"])["pay_amount"].first().to_dict()
ref_link = r.apply(lambda x: (x.order_id, x.line_no) in key_o, axis=1)
ra = pd.to_numeric(r.refund_amount, errors="coerce")
pay_r = r.apply(lambda x: float(pay_map.get((x.order_id, x.line_no), float("nan"))), axis=1)
ref_badlink = int((~ref_link).sum())
ref_nonpos = int((ra <= 0).sum())
ref_over = int(((ra > 0) & (pay_r > 0) & (ra > pay_r + 0.01)).sum())
black_bad = int((~c2.is_blacklist.isin({"是", "否"})).sum())
pref_bad = int((~c2.prefer_channel.isin(CANON | {""})).sum())
pref_empty = int((c2.prefer_channel.str.strip() == "").sum())

# ---------- 写出过程产物 ----------
(OUT / "06_过程/手算稿").mkdir(parents=True, exist_ok=True)
ledger.to_csv(OUT / "06_过程/手算稿/40行人工问题台账.csv", index=False, encoding="utf-8-sig")
rules.assign(命中=rules.any(axis=1).astype(int)).to_csv(OUT / "02_分析/质量巡检结果_v1.csv", index=False, encoding="utf-8-sig")
rules2.assign(命中=rules2.any(axis=1).astype(int)).to_csv(OUT / "02_分析/质量巡检结果_v2.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(sens, columns=["维度", "权重变化", "调整后总分", "较v1变化"]).to_csv(OUT / "02_分析/质量分敏感性.csv", index=False, encoding="utf-8-sig")
pd.DataFrame([
    {"口径": "完整性", "v1命中": cnt1["完整性"], "v2命中": cnt2["完整性"], "v1得分": round(sc1["完整性"], 3), "v2得分": round(sc2["完整性"], 3), "权重": "20%"},
    {"口径": "唯一性", "v1命中": cnt1["唯一性"], "v2命中": cnt2["唯一性"], "v1得分": round(sc1["唯一性"], 3), "v2得分": round(sc2["唯一性"], 3), "权重": "15%"},
    {"口径": "有效性", "v1命中": cnt1["有效性"], "v2命中": cnt2["有效性"], "v1得分": round(sc1["有效性"], 3), "v2得分": round(sc2["有效性"], 3), "权重": "20%"},
    {"口径": "一致性", "v1命中": cnt1["一致性"], "v2命中": cnt2["一致性"], "v1得分": round(sc1["一致性"], 3), "v2得分": round(sc2["一致性"], 3), "权重": "15%"},
    {"口径": "参照完整性", "v1命中": cnt1["参照完整性"], "v2命中": cnt2["参照完整性"], "v1得分": round(sc1["参照完整性"], 3), "v2得分": round(sc2["参照完整性"], 3), "权重": "20%"},
    {"口径": "及时性", "v1命中": cnt1["及时性"], "v2命中": cnt2["及时性"], "v1得分": round(sc1["及时性"], 3), "v2得分": round(sc2["及时性"], 3), "权重": "10%"},
    {"口径": "总分", "v1命中": int(r_any.sum()), "v2命中": int(rules2.any(axis=1).sum()), "v1得分": round(total1, 3), "v2得分": round(total2, 3), "权重": "100%"},
]).to_csv(OUT / "02_分析/质量分与v1v2对比.csv", index=False, encoding="utf-8-sig")

# 清洗后数据（映射后，不修改原始文件）
o2 = o.copy()
o2["channel"] = map_channel
o2["channel_raw"] = o.channel
o2["order_date_std"] = od.dt.strftime("%Y-%m-%d").fillna("")
o2["pay_expect"] = expect
o2["pay_diff"] = diff
o2.to_csv(OUT / "01_数据/清洗后数据/orders_v2_映射后.csv", index=False, encoding="utf-8-sig")
c2.to_csv(OUT / "01_数据/清洗后数据/customers_v2_副本.csv", index=False, encoding="utf-8-sig")
r.to_csv(OUT / "01_数据/清洗后数据/refunds_副本.csv", index=False, encoding="utf-8-sig")

summary = {
    "rows": {"products": len(p), "customers": len(c), "orders": len(o), "refunds": len(r), "customers_v2": len(c2)},
    "unique_order_id": int(o.order_id.nunique()), "keydup_rows": int(keydup.sum()), "keydup_groups": int(o.duplicated(["order_id", "line_no"], keep="first").sum()),
    "channel_raw": {k: int(v) for k, v in o.channel.value_counts().items()},
    "channel_mapped": {k: int(v) for k, v in map_channel.value_counts().items()},
    "empty": {"customer_id": int((o.customer_id.str.strip() == "").sum()), "cost_amount": int((o.cost_amount.str.strip() == "").sum()), "store_id": int((o.store_id.str.strip() == "").sum()), "phone": int((c.phone.str.strip() == "").sum()), "email": int((c.email.str.strip() == "").sum()), "city": int((c.city.str.strip() == "").sum())},
    "orphan_customer": int((o.customer_id == "C99999").sum()), "orphan_product": int((o.product_id == "P9999").sum()),
    "amount_diff_rows": int((diff.abs() > 0.01).sum()), "amount_diff_abs_sum": round(float(diff[diff.abs() > 0.01].abs().sum()), 2),
    "time_inversion": int(R["R10时间倒挂"].sum()), "future": int(R["R11未来日期"].sum()),
    "score_v1": round(total1, 3), "score_v2": round(total2, 3), "recall": round(recall * 100, 2),
    "sample_rows": [i + 2 for i in idx], "manual_any": int(sm.sum()), "machine_any": int(sr.sum()), "miss_rows": miss_n, "fp_rows": fp_n,
    "refund": {"orphan": ref_badlink, "nonpos": ref_nonpos, "over": ref_over},
    "v2_fields": {"is_blacklist_invalid": black_bad, "prefer_channel_invalid": pref_bad, "prefer_channel_empty": pref_empty},
}
(OUT / "02_分析/中间结果/summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

print(json.dumps(summary, ensure_ascii=False, indent=2))
