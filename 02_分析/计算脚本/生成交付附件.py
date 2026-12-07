# -*- coding: utf-8 -*-
"""生成数据字典.csv、质量规则清单.csv、对账表.csv、澄清清单.csv、README、AI记录等附件。
作者：沈鹤 / 202364106"""
from pathlib import Path
import csv, json, shutil

ROOT = Path(__file__).resolve().parents[2]
S = json.loads((ROOT / "02_分析/中间结果/summary.json").read_text(encoding="utf-8"))

def wcsv(rel, header, rows):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8-sig", newline="") as f:
        wr = csv.writer(f); wr.writerow(header); wr.writerows(rows)

# 从报告正文解析数据字典表格
md = (ROOT / "04_报告/报告正文.md").read_text(encoding="utf-8")
seg = md.split("# 附录 A 数据字典")[1].split("# 附录 B")[0]
lines = [l for l in seg.splitlines() if l.startswith("|")]
rows = [[x.strip() for x in l.strip("|").split("|")] for l in lines]
header = rows[0]
dd = [r for r in rows[2:] if len(r) == 11]
wcsv("02_分析/数据字典.csv", header, dd)
wcsv("02_分析/质量规则清单.csv",
     ["规则编号", "质量维度", "判定条件", "严重级别", "v1命中行数", "v2命中行数", "规则来源"],
     [
      ["R01", "完整性", "订单必填字段存在空值", "高", 0, 0, "人工台账归纳"],
      ["R02", "完整性", "customer_id/cost_amount空或线下store_id空", "中", 2301, 2301, "人工台账归纳"],
      ["R03", "唯一性", "(order_id,line_no)重复", "高", 500, 500, "人工台账归纳"],
      ["R04", "参照完整性", "customer_id非空但不在客户表", "高", 277, 277, "沟通记录Q5验证"],
      ["R05", "参照完整性", "product_id不在商品表", "高", 515, 515, "人工台账归纳"],
      ["R06", "有效性", "order_date非YYYY-MM-DD", "中", 792, 792, "数据说明口径"],
      ["R07", "有效性", "渠道不属于允许集合（v1六种/v2四类）", "低", 514, 0, "变更单CR-A-01"],
      ["R08", "一致性", "|实付−数量×单价×(1−折扣率)|>0.01", "高", 395, 395, "沟通记录Q6验证"],
      ["R09", "有效性", "数量/单价/实付/成本为非正值", "高", 1183, 1183, "人工台账归纳"],
      ["R10", "及时性", "created_at早于order_date", "中", 282, 282, "人工台账归纳"],
      ["R11", "及时性", "order_date或created_at晚于2026-12-01", "中", 195, 195, "数据说明基准日"],
      ["R12", "参照完整性(v2新增)", "退款记录无法关联订单行", "高", "未检查", 15, "变更单要求"],
      ["R13", "有效性(v2新增)", "退款金额为非正值", "高", "未检查", 10, "变更单要求"],
      ["R14", "一致性(v2新增)", "退款金额超过对应订单行实付", "高", "未检查", 3, "变更单要求"],
      ["R15", "完整性(v2新增)", "新增字段枚举非法或偏好渠道空值", "中", "未检查", "898空值/0非法", "变更单要求"],
     ])
wcsv("06_过程/对账表/手算-工具-报告三方对账表.csv",
     ["类别", "人工标记数", "工具命中数", "一致数", "漏报数", "误报数", "差异定位与解释"],
     [
      ["空值", 1, 1, 1, 0, 0, "—"],
      ["重复", 2, 2, 2, 0, 0, "—"],
      ["孤儿外键", 4, 4, 4, 0, 0, "R04=1、R05=3"],
      ["格式不一致", 5, 3, 3, 2, 0, "CSV第5668行OFFLINE、第19357行线上商城；v1规则允许6种原值"],
      ["金额异常", 1, 1, 1, 0, 0, "—"],
      ["时间倒挂", 1, 1, 1, 0, 0, "—"],
      ["按行合计", 13, 12, 12, 1, 0, "第19357行为唯一行级漏报；检出率92.31%"],
     ])
wcsv("06_过程/澄清清单.csv",
     ["澄清编号", "问题描述", "涉及字段或文档", "已尝试的验证方式", "业务方回复", "收到日期", "处理结果"],
     [
      ["Q1", "渠道实际取值几种、是否有同义写法", "orders.channel", "value_counts得7种原值/6种去空格/4类语义", "材料包未提供", "", "待确认"],
      ["Q2", "唯一标识是order_id还是order_id+line_no", "orders.order_id/line_no", "分组计数18000订单号、250组组合重复", "材料包未提供", "", "待确认"],
      ["Q3", "cost_amount空值比例、空值是否代表0", "orders.cost_amount", "统计1327行空，占5.10%", "材料包未提供", "", "待确认"],
      ["Q4", "注册日期与下单日期格式是否一致", "customers.register_date/orders.order_date", "各统计出5种格式", "材料包未提供", "", "待确认"],
      ["Q5", "是否存在客户表找不到的订单", "orders.customer_id", "发现C99999共277行", "材料包未提供", "", "待确认"],
      ["Q6", "pay_amount与理论金额是否勾稽", "orders金额字段", "395行偏差>0.01元", "材料包未提供", "", "待确认"],
      ["Q7", "pay_amount是否含运费不含税", "orders.pay_amount", "源文件无运费/税额字段，不可数据反证", "材料包未提供", "", "待确认"],
      ["Q8", "新增字段业务含义与空值口径", "customers_v2.is_blacklist/prefer_channel", "是68行；prefer_channel空898行", "材料包未提供", "", "待确认"],
     ])

(ROOT / "06_过程/决策日志.md").write_text(md.split("# 附录 D 决策日志\n")[1].split("# 附录 E")[0], encoding="utf-8")
(ROOT / "06_过程/AI纠错记录.md").write_text(md.split("# 附录 E AI 使用与纠错记录\n")[1].split("# 附录 F")[0], encoding="utf-8")
(ROOT / "AI使用记录.md").write_text((ROOT / "06_过程/AI纠错记录.md").read_text(encoding="utf-8"), encoding="utf-8")
(ROOT / "06_过程/变更响应.md").write_text(md.split("# 五、变更响应（v1 → v2）\n")[1].split("# 六、整改建议")[0], encoding="utf-8")
(ROOT / "04_报告/一页纸摘要.md").write_text(
"""# 一页纸摘要（管理层版）

**问题**：三张业务表字段命名、日期格式、渠道枚举互不统一；业务方口述的“渠道三种”“order_id是主键”“成本不会空”均被数据反证。

**方法**：以 20261015 随机种子抽 40 行建立六类问题人工基准；归纳 11 条规则覆盖完整性、唯一性、有效性、一致性、参照完整性、及时性；按 20/15/20/15/20/10 权重建立 0—100 质量分；第三步响应变更单扩展至 4 张表。

**关键发现**：v1 质量分 95.072，v2 为 95.440。40 行样本检出率 92.31%、误报 0 条。全表金额勾稽异常 395 行、绝对差额 144,083.77 元；主键重复 250 组；孤儿外键 782 行；退款表 15 行无法关联订单。

**建议**：①优先修复金额与非正值异常（涉及 395 行 + 784 行负实付）；②统一渠道 4 类口径并明确门店填写规则（1,587 行非标写法）；③清理 250 组重复与 782 行孤儿外键（涉及实付 1,025,123.48 元）。

**限制**：不含运费/税额口径、偏好渠道空值含义等待业务确认；数据为模拟脱敏，仅用于课程分析。
""", encoding="utf-8")

# 复制最终报告（自包含：包内已有分析报告.docx 时跳过；否则从桌面原文件复制）
src_doc = ROOT.parent / "《人工智能工具应用实践》期末大作业-202364106-沈鹤-企业数据资产目录与质量巡检助手.docx"
dst_doc = ROOT / "04_报告/分析报告.docx"
if src_doc.exists():
    shutil.copy2(src_doc, dst_doc)
elif not dst_doc.exists():
    print("提示：桌面原报告与包内报告均不存在，跳过报告复制")

# 离线资产目录
dd_json = json.dumps(dd, ensure_ascii=False)
html = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>企业数据资产目录与质量巡检助手 v2</title>
<style>
body{font-family:"Microsoft YaHei",sans-serif;margin:0;background:#f5f7fa;color:#222}
header{background:#1f3b63;color:#fff;padding:18px 28px}
header h1{margin:0 0 6px;font-size:22px} header p{margin:0;opacity:.85;font-size:13px}
.wrap{max-width:1200px;margin:20px auto;padding:0 20px}
input{padding:10px 12px;width:420px;border:1px solid #c8d0da;border-radius:6px;font-size:14px}
select{padding:10px;border:1px solid #c8d0da;border-radius:6px}
table{border-collapse:collapse;width:100%;background:#fff;margin-top:16px;font-size:12px}
th,td{border:1px solid #dde3ea;padding:7px 9px;text-align:left;vertical-align:top}
th{background:#eaf0f8;position:sticky;top:0}
.tag{display:inline-block;background:#e8f0fe;color:#1f3b63;padding:1px 6px;border-radius:3px;margin-right:4px}
.card{background:#fff;border:1px solid #dde3ea;border-radius:8px;padding:14px 18px;margin-top:16px;font-size:13px}
h2{font-size:16px;margin-top:26px;border-left:4px solid #1f3b63;padding-left:8px}
small{color:#666}
</style></head><body>
<header><h1>企业数据资产目录与质量巡检助手 · v2</h1><p>云栖生活用品有限公司｜数据治理专员：沈鹤 / 202364106｜基准日 2026-12-01｜脱敏教学数据</p></header>
<div class="wrap">
<h2>资产检索</h2>
<input id="q" placeholder="输入表名、字段名或业务含义检索，例如 channel、退款、实付金额">
<select id="domain"><option value="">全部主题域</option><option>商品域</option><option>客户域</option><option>交易域</option><option>售后域</option></select>
<table id="t"><thead><tr><th>主题域</th><th>表名</th><th>字段名</th><th>业务含义</th><th>类型</th><th>必填</th><th>取值范围或约束</th><th>敏感级别</th><th>判断依据</th></tr></thead><tbody></tbody></table>
<p><small id="cnt"></small></p>
<h2>血缘关系（v2）</h2>
<div class="card">
<div><span class="tag">商品域</span>products.product_id <b>1 : 0..N</b> orders.product_id</div>
<div style="margin-top:6px"><span class="tag">客户域</span>customers.customer_id <b>1 : 0..N</b> orders.customer_id</div>
<div style="margin-top:6px"><span class="tag">交易域</span>orders.(order_id,line_no) <b>1 : 0..N</b> refunds.(order_id,line_no)（v2新增，15行无法关联）</div>
<div style="margin-top:6px"><span class="tag">客户域</span>customers（9列）→ customers_v2（11列，新增 is_blacklist、prefer_channel）</div>
<div style="margin-top:6px"><span class="tag">口径变更</span>channel_map：线上商城→线上，OFFLINE→线下，尾部空格去除；映射后 4 类</div>
</div>
<h2>质量分速览</h2>
<div class="card">v1 总分 <b>95.072</b>｜v2 总分 <b>95.440</b>（渠道映射后 +0.368）｜40行样本检出率 <b>92.31%</b>｜误报 <b>0</b> 条</div>
</div>
<script>
const DATA = __DD__;
const dom = t => t==='products'?'商品域':(t.startsWith('customers')?'客户域':t==='refunds'?'售后域':'交易域');
function render(){
 const q=document.getElementById('q').value.trim().toLowerCase();
 const d=document.getElementById('domain').value;
 const rows=DATA.filter(r=>{
   const hay=(r[0]+' '+r[1]+' '+r[2]+' '+r[3]+' '+r[6]).toLowerCase();
   return (!q||hay.includes(q))&&(!d||dom(r[0])===d);
 });
 document.querySelector('#t tbody').innerHTML=rows.map(r=>`<tr><td><span class="tag">${dom(r[0])}</span>${dom(r[0])}</td><td>${r[0]}</td><td><b>${r[1]}</b></td><td>${r[2]}</td><td>${r[3]}</td><td>${r[4]}</td><td>${r[5]}</td><td>${r[9]}</td><td><small>${r[10]}</small></td></tr>`).join('');
 document.getElementById('cnt').textContent=`共 ${rows.length} 个字段（原始31 + 变更新增8）；数据字典口径见 02_分析/数据字典.csv`;
}
document.getElementById('q').addEventListener('input',render);
document.getElementById('domain').addEventListener('change',render);
render();
</script></body></html>""".replace("__DD__", dd_json)
(ROOT / "03_应用/index.html").write_text(html, encoding="utf-8")
(ROOT / "03_应用/启动说明.md").write_text(
"""# 启动说明

1. 直接双击 `index.html` 即可在浏览器打开离线资产目录（无需联网、无需 Python）。
2. 顶部输入框支持按表名、字段名、业务含义、约束检索；下拉框按主题域筛选。
3. 页面下方展示 v2 血缘关系与质量分速览。
4. 如需复算巡检结果：在项目根目录执行 `python 02_分析/计算脚本/生成报告与过程产物.py`，再执行 `python 02_分析/计算脚本/生成报告正文.py`。数据已随包复制到 `01_数据/原始数据包/`，换电脑也能跑。
5. 所有原始 CSV 只读，清洗结果写在 `01_数据/清洗后数据/`。
""", encoding="utf-8")
(ROOT / "01_数据/原始数据说明.md").write_text(
"""# 原始数据说明

- products.csv：400 行，8 字段，一行一个 SKU，商品中心导出。
- customers.csv：2,500 行，9 字段，一行一个客户，CRM 导出。
- orders.csv：25,997 行，14 字段，一行一个订单行，交易系统导出。
- 增量数据：refunds.csv 200 行 6 字段；customers_v2.csv 2,500 行 11 字段；channel_map.csv 7 行映射。
- 原始文件保持不变；清洗结果另存于 `清洗后数据/`。
- 数据为模拟脱敏数据，仅用于课程分析，不构成真实经营结论。
""", encoding="utf-8")
(ROOT / "README.md").write_text(
"""# 题目A｜企业数据资产目录与质量巡检助手

姓名：沈鹤　学号：202364106　班级：23级大数据（数据管理方向）3班

## 运行环境
- 操作系统：Windows 10/11；浏览器：Chrome/Edge（离线目录）
- Python 3.10+，依赖 pandas（复算脚本需要：`pip install pandas`）；离线 HTML 无需 Python
- 原始数据已随包附带，解压到任意目录均可运行，不依赖桌面课程素材

## 一键运行
1. 双击 `03_应用/index.html` 打开数据资产目录（离线可用）。
2. 复算：先装依赖 `pip install pandas`，再在项目根目录依次执行
   `python 02_分析/计算脚本/生成报告与过程产物.py` → `python 02_分析/计算脚本/生成报告正文.py`（可选 `python 02_分析/计算脚本/生成交付附件.py` 重建附件）。
3. 报告见 `04_报告/分析报告.docx`（同一份报告已写入桌面原文件名）。

## 目录结构
- `01_数据/`：原始数据说明、原始数据包（自包含）、清洗后数据、清洗脚本（清洗与主数据.py）
- `02_分析/`：数据字典.csv（39字段×9属性）、质量规则清单.csv（15条）、质量巡检结果_v1/v2.csv、质量分与敏感性.csv、计算脚本
- `03_应用/`：index.html 离线资产目录、启动说明.md
- `04_报告/`：分析报告.docx、一页纸摘要.md、报告正文.md
- `05_演示/`：演示说明.md（视频待补录）
- `06_过程/`：40行人工台账、三方对账表、决策日志、变更响应、AI纠错记录、澄清清单

## 数据来源与口径
数据来自课程素材包 90_原始数据/ 与 题目A_第三步增量数据/。字段口径来源：《数据说明》《业务方沟通记录》《变更单 CR-A-01》《channel_map.csv》及源表取值反证。基准日 2026-12-01。金额勾稽阈值 0.01 元（两位小数四舍五入上限）。

## 复现顺序
读数据 → 40行人工基准 → 11条v1规则 → 对账 → 质量分与敏感性 → 变更扩展4条规则 → v1/v2差异 → 报告与目录。

## 源代码
全部源码（4 个 Python 脚本 + 1 个单文件 HTML）及规范符合性自查见 `源码清单.md`。

## 已知限制
- pay_amount 含运费不含税、prefer_channel 空值含义等属业务口径，材料未提供回复，标“待确认”。
- 演示视频因出镜录制条件限制暂未提交，已在 05_演示 目录说明复现步骤。
- 数据为模拟脱敏数据，仅用于课程分析，不构成投资建议或真实经营结论。
""", encoding="utf-8")
(ROOT / "05_演示/演示说明.md").write_text(
"""# 演示说明（视频待补录）

3—5 分钟演示建议流程：
1. 打开 `03_应用/index.html`，演示按“channel”“退款”“实付金额”检索字段。
2. 展示血缘面板，说明 refunds→orders 的一对多关系与 15 行孤儿。
3. 运行 `python 02_分析/计算脚本/生成报告与过程产物.py`，展示 summary.json 中 v1=95.072、v2=95.440、检出率 92.31%。
4. 打开 `06_过程/手算稿/40行人工问题台账.csv`，定位 CSV 第19357行的唯一漏报并解释原因。
5. 打开 `06_过程/对账表/手算-工具-报告三方对账表.csv`，展示三方数字一致。
说明：当前交付暂缺 MP4 文件，不伪造截图或视频；补录后替换本文件。
""", encoding="utf-8")
print("附件生成完成")
