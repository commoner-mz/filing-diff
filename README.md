# FilingDiff

**What changed in the numbers — and which filing proves it?**

财报变动侦探：对比两个年度的财务指标，保留计算过程、会计标签、报告期间和原始披露链接。

Python ≥ 3.10 · 零运行时依赖 · 无模型密钥 · 单文件 HTML 报告

## 30 秒离线演示

在本仓库目录运行：

```bash
python -m filingdiff --file examples/demo-facts.json --before 2023-12-31 --after 2024-12-31 --out out/demo.html
```

打开 `out/demo.html` 查看报告；同目录 JSON 保留可供程序读取的证据。演示数据是**明确标注的虚构公司和数字**，其中的文件链接仅用于展示格式。

| 演示指标 | 变化 | 工具行为 |
|---|---|---|
| 收入 | 8 亿 → 9.6 亿美元 | 复算 +20% |
| 净利润 | -2000 万 → 3000 万美元 | 展示绝对变化，不输出增长率 |
| 经营现金流 | 1 亿 → 7000 万美元 | 显示 -30% |
| 负债 | 缺少数据 | 明确标注 unavailable，不填零 |

## 真实 SEC 数据

PowerShell：

```powershell
$env:SEC_USER_AGENT = 'Your Name your-email@example.com'
python -m filingdiff --ticker AAPL --before 2023-09-30 --after 2024-09-28 --out out/apple.html
```

支持股票代码和数字 CIK。日期必须是公司**实际财年结束日**；并非所有公司都在 12 月 31 日结束财年。也可用 `--file` 载入已保存的 SEC Company Facts JSON。

加上 `--as-of 2025-01-01`，仅选择该日期及之前披露的数据。日期级截止不表示盘中时间精度，也不消除语言模型训练数据泄漏。

数据接口：[SEC EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)。请求使用可识别的 User-Agent，对 429/503 以及瞬时连接 / 超时错误做有限退避；运行时需要网络可访问 SEC。请使用自己的联系邮箱。

## 为什么数字可以追溯

- 两期必须匹配同一 US-GAAP 标签和 USD 单位；不会拼接不同标签制造增长率。
- 流量指标限定为 330–380 天的年度期间、10-K 表单；余额指标按时点取数。
- 每期取最早符合条件的披露，不静默用后来的重述覆盖原值。
- 披露日期早于报告期末的事实视为数据不自洽，直接丢弃。
- 同一文件出现冲突取值或期间时，标记不可比较。
- 不同年度天数会提示；零、负基数省略百分比。
- 每个值保留 accession、披露日期、期间及文件索引链接。

## 当前边界

v0.1 是确定性的年度结构化数字比较器。当前包含收入、净利润、经营现金流、资产和负债。来源定位到文件索引，尚未定位页码或表格单元格。相同标签不保证合并范围或会计政策完全一致，需要阅读原文件。

尚未实现 PDF/HTML 正文差异、风险条款变化、季度比较、币种换算、重述差异分析及 LLM 解释。没有数据时不会编造解释。真实网络接口仍需在可访问 SEC 的环境验证；离线演示和单元测试不代表真实披露覆盖率。

## 路线图

1. 加入可复现的真实披露案例，人工核验指标与来源。
2. 展示原始披露与后续重述的差异。
3. 解析相邻年报风险条款，区分模板变化与实质变化。
4. 提供证据约束的 Agent 工具接口，要求解释引用已有事实 ID。

## 开发

```bash
python -m unittest discover -s tests -v
```

测试覆盖历史截止、后续修订、季度误混、标签漂移、上下文冲突、负基数和 HTML 转义。MIT License。
