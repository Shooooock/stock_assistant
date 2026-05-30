# Daily Stock 本地投研工作台开发蓝图

更新时间：2026-05-29

## 1. 项目定位

Daily Stock 是一个面向个人散户学习和辅助决策的本地投研工作台。它不是高频交易终端，也不是荐股软件。第一阶段目标是把 A 股的行情、财报、估值、资金流、技术指标和 AI 综合分析组织成一个清晰、可解释、可学习的桌面级体验。

核心原则：

- 数据先落本地，避免每次打开都打 API。
- 指标必须可解释，每个指标旁边提供 `!` 说明。
- 结论必须显示依据，不输出“无理由买卖建议”。
- 所有阈值先作为启发式规则，最终要结合行业、历史分位、市场环境。
- 先做 Web 本地版，后续用 Tauri 打包 Windows 客户端。

## 2. 推荐技术栈

### 2.1 第一阶段：本地 Web 版

| 层级 | 技术 | 说明 |
|---|---|---|
| 前端 | React + TypeScript + Vite | 快速开发，后续可复用到 Tauri |
| UI | CSS Modules 或 Tailwind CSS | 做克制、有高级感的投研界面 |
| K 线图 | TradingView Lightweight Charts | 专门做金融 K 线，轻量、交互好 |
| 财务图表 | Apache ECharts | 做 ROE、营收、净利、估值分位、资金流图 |
| 后端 | FastAPI | 本地 REST API，给前端提供统一数据 |
| 数据采集 | Python | 接入 Tushare、AKShare、Baostock |
| 数据库 | SQLite 起步，DuckDB 作为分析增强 | SQLite 简单稳定；DuckDB 后续适合大表分析 |
| 指标计算 | pandas + numpy | 技术指标、财务指标、分位数、评分 |
| 大模型 | 豆包 REST API 适配器 | 基于结构化报告做综合分析 |
| 开发启动 | PowerShell 脚本 | `.\scripts\dev.ps1` 一键启动前后端 |

### 2.2 第二阶段：Windows 客户端

| 层级 | 技术 | 说明 |
|---|---|---|
| 桌面壳 | Tauri v2 | 打包 Windows 应用，体积较小 |
| 数据服务 | Python sidecar | 用 PyInstaller 打包成 exe，由 Tauri 启动 |
| 前端 | 复用 React/Vite | Web 版界面基本不重写 |

Tauri 官方支持把外部二进制作为 sidecar 打包，常见场景包括用 PyInstaller 打包 Python CLI 或 API server。

## 3. 总体架构

```mermaid
flowchart LR
    UI["React 前端"] --> API["FastAPI 本地服务"]
    API --> DB["SQLite / DuckDB 本地库"]
    API --> CALC["指标计算服务"]
    API --> LLM["豆包大模型适配器"]
    SYNC["数据同步任务"] --> TUSHARE["Tushare Pro"]
    SYNC --> AK["AKShare"]
    SYNC --> BAO["Baostock"]
    TUSHARE --> DB
    AK --> DB
    BAO --> DB
    CALC --> DB
    LLM --> API
```

### 数据流

1. 用户搜索股票。
2. 前端请求本地 FastAPI。
3. FastAPI 优先读本地数据库。
4. 如果数据缺失或过期，触发同步任务。
5. 同步任务从 Tushare/AKShare/Baostock 拉取数据并落库。
6. 指标计算服务生成财务、估值、资金、技术、风险评分。
7. 前端展示 K 线、功能区、解释说明和综合结论。
8. 用户点击“AI 分析”，后端生成结构化报告，调用豆包 API。

## 4. 目标界面结构

参考你的草图，第一版布局如下：

```text
+--------------------------------------------------------------------------------+
| 顶部按钮栏：搜索 / 自选 / 周期 / 复权 / 指标 / 刷新 / AI 分析 / 设置             |
+---------------------------------------------------------------+----------------+
|                                                               |                |
| K 线图区                                                       | 右侧功能区 2    |
| - 日 K / 周 K / 月 K                                           | - 股票摘要      |
| - MA / BOLL                                                    | - 自选列表      |
| - 成交量                                                       | - 综合评分      |
| - MACD / RSI / KDJ                                             | - 风险提示      |
|                                                               | - AI 摘要       |
+---------------------------------------------------------------+----------------+
| 底部功能区 1                                                                    |
| Tabs: 基本面 / 财报 / 估值 / 资金流 / 技术指标 / 事件 / AI 报告                  |
+--------------------------------------------------------------------------------+
```

### 视觉风格

- 整体基调：安静、清爽、专业，有轻松感但不花哨。
- 背景：浅灰白或深色主题二选一，第一版建议浅色。
- 主色：克制蓝绿，红绿用于涨跌。
- 卡片：只用于具体信息块，不做层层嵌套。
- 字体：数值使用等宽或 tabular nums，方便对齐。
- 交互：指标旁放 `!` 或信息图标，hover/click 展开解释。

## 5. 推荐文件结构

```text
daily_stock/
├─ app/
│  ├─ main.py
│  ├─ core/
│  │  ├─ config.py
│  │  ├─ database.py
│  │  └─ logging.py
│  ├─ api/
│  │  ├─ routes_stocks.py
│  │  ├─ routes_market.py
│  │  ├─ routes_financials.py
│  │  ├─ routes_indicators.py
│  │  ├─ routes_score.py
│  │  ├─ routes_report.py
│  │  └─ routes_settings.py
│  ├─ data_sources/
│  │  ├─ tushare_client.py
│  │  ├─ akshare_client.py
│  │  ├─ baostock_client.py
│  │  └─ source_health.py
│  ├─ services/
│  │  ├─ sync_service.py
│  │  ├─ stock_service.py
│  │  ├─ market_service.py
│  │  ├─ financial_service.py
│  │  ├─ indicator_service.py
│  │  ├─ scoring_service.py
│  │  ├─ report_service.py
│  │  └─ llm_service.py
│  ├─ indicators/
│  │  ├─ fundamental.py
│  │  ├─ valuation.py
│  │  ├─ moneyflow.py
│  │  ├─ technical.py
│  │  ├─ dupont.py
│  │  └─ rules.py
│  ├─ models/
│  │  ├─ db_models.py
│  │  └─ schemas.py
│  └─ metadata/
│     └─ indicator_meta.yaml
├─ frontend/
│  ├─ package.json
│  ├─ index.html
│  └─ src/
│     ├─ app/
│     ├─ components/
│     │  ├─ layout/
│     │  ├─ charts/
│     │  ├─ panels/
│     │  ├─ tables/
│     │  └─ common/
│     ├─ pages/
│     │  └─ ResearchWorkspace.tsx
│     ├─ api/
│     │  └─ client.ts
│     ├─ hooks/
│     ├─ stores/
│     ├─ styles/
│     └─ types/
├─ data/
│  ├─ daily_stock.sqlite
│  └─ cache/
├─ docs/
├─ scripts/
│  ├─ dev.ps1
│  ├─ probe_data_sources.py
│  ├─ set_tushare_token.ps1
│  └─ sync_sample.py
├─ .env
├─ .env.example
├─ requirements.txt
└─ README.md
```

## 6. 数据源设计

### 6.1 Tushare 主库

Tushare 负责结构化主数据：

- `stock_basic`：股票基础信息
- `trade_cal`：交易日历
- `daily`：日线行情
- `daily_basic`：PE、PB、PS、市值、换手率等
- `adj_factor`：复权因子
- `income`：利润表
- `balancesheet`：资产负债表
- `cashflow`：现金流量表
- `fina_indicator`：ROE、毛利率、净利率、成长性、偿债能力等
- `forecast`：业绩预告
- `express`：业绩快报
- `dividend`：分红送转
- `moneyflow`：个股资金流
- `moneyflow_ths`：同花顺个股资金流
- `top_list`：龙虎榜
- `margin`：融资融券

### 6.2 AKShare 补充源

AKShare 用于补充公开页面型数据：

- 东方财富行情和资金流
- 新浪交易日历和指数数据
- 板块、概念、涨跌停、市场热度

注意：AKShare 的公开页面源可能受网络、反爬、接口变化影响，不能作为唯一主库。

### 6.3 Baostock 备份源

Baostock 用作免费备份和交叉校验：

- A 股历史日线
- 换手率、PE、PB、PS 等部分估值字段
- 部分财务数据

## 7. 数据库表设计

第一阶段使用 SQLite。

### 7.1 基础表

| 表 | 说明 |
|---|---|
| `stocks` | 股票基础资料 |
| `trade_calendar` | 交易日历 |
| `watchlist` | 自选股 |
| `source_sync_log` | 数据源同步日志 |
| `indicator_meta` | 指标解释、公式、阈值、风险提示 |

### 7.2 行情表

| 表 | 主键 | 说明 |
|---|---|---|
| `daily_bars` | `ts_code + trade_date + adj` | 日 K 数据 |
| `daily_basic` | `ts_code + trade_date` | 估值、市值、换手率 |
| `adj_factors` | `ts_code + trade_date` | 复权因子 |
| `technical_indicators` | `ts_code + trade_date` | MA、MACD、RSI 等 |

### 7.3 财报表

| 表 | 主键 | 说明 |
|---|---|---|
| `income_statement` | `ts_code + end_date + report_type` | 利润表 |
| `balance_sheet` | `ts_code + end_date + report_type` | 资产负债表 |
| `cashflow_statement` | `ts_code + end_date + report_type` | 现金流量表 |
| `financial_indicators` | `ts_code + end_date` | Tushare 财务指标 |
| `derived_fundamentals` | `ts_code + end_date` | 自算复合指标 |

### 7.4 资金与事件表

| 表 | 主键 | 说明 |
|---|---|---|
| `moneyflow_daily` | `ts_code + trade_date + source` | 资金流 |
| `top_list` | `ts_code + trade_date` | 龙虎榜 |
| `margin_trading` | `ts_code + trade_date` | 融资融券 |
| `corporate_events` | `event_id` | 分红、预告、公告等 |

## 8. 后端 REST API

### 8.1 股票与搜索

```http
GET /api/stocks/search?q=茅台
GET /api/stocks/{ts_code}/overview
GET /api/watchlist
POST /api/watchlist
DELETE /api/watchlist/{ts_code}
```

`/overview` 返回：

```json
{
  "ts_code": "600519.SH",
  "name": "贵州茅台",
  "industry": "白酒",
  "market": "主板",
  "latest_price": 0,
  "market_cap": 0,
  "pe_ttm": 0,
  "pb": 0,
  "roe": 0,
  "revenue_yoy": 0,
  "netprofit_yoy": 0,
  "score": 0
}
```

### 8.2 行情与图表

```http
GET /api/market/{ts_code}/candles?period=daily&adjust=qfq&start=20240101&end=20260529
GET /api/market/{ts_code}/daily-basic?start=20240101&end=20260529
GET /api/market/{ts_code}/technical?indicators=ma,macd,rsi,kdj,boll
```

### 8.3 财务与估值

```http
GET /api/financials/{ts_code}/statements?type=income&period=quarterly
GET /api/financials/{ts_code}/indicators
GET /api/valuation/{ts_code}/snapshot
GET /api/valuation/{ts_code}/percentiles?years=5
```

### 8.4 资金与情绪

```http
GET /api/moneyflow/{ts_code}?window=60
GET /api/moneyflow/{ts_code}/signals
GET /api/events/{ts_code}
```

### 8.5 综合评分与报告

```http
GET /api/score/{ts_code}
GET /api/report/{ts_code}/structured
POST /api/report/{ts_code}/llm-analysis
```

`structured` 返回给大模型使用的结构化输入，不直接要求模型查数据库。

### 8.6 设置

```http
GET /api/settings
PUT /api/settings/tushare-token
PUT /api/settings/doubao
GET /api/source-health
POST /api/sync/{ts_code}
```

## 9. 前端功能模块

### 9.1 顶部按钮栏

功能：

- 股票搜索
- 自选股切换
- 周期：日 K / 周 K / 月 K
- 复权：不复权 / 前复权 / 后复权
- 指标开关：MA、BOLL、MACD、RSI、KDJ
- 数据刷新
- AI 分析
- 设置

### 9.2 K 线图区

功能：

- 蜡烛图
- 成交量
- 十字光标
- 缩放与拖动
- MA5、MA10、MA20、MA60
- BOLL
- MACD / RSI / KDJ 子图
- 关键事件标记：财报披露、分红、龙虎榜、业绩预告

### 9.3 底部功能区 1

Tabs：

- 基本面：核心指标卡片
- 财报：利润表、资产负债表、现金流
- 估值：PE/PB/PS、历史分位、行业对比
- 资金流：主力净流入、连续流入、换手率、龙虎榜
- 技术指标：趋势、动量、波动率
- 事件：公告、分红、业绩预告、解禁
- AI 报告：结构化摘要和大模型分析

### 9.4 右侧功能区 2

模块：

- 股票摘要
- 综合评分雷达图
- 自选股列表
- 风险提示
- 最近数据更新时间
- AI 分析结论摘要

## 10. 指标体系

### 10.1 指标展示原则

每个指标至少包含：

- 名称
- 数值
- 单位
- 同比/环比/历史分位
- 简短解释
- 公式
- 好坏判断逻辑
- 风险提示

前端用 `!` 或信息图标展示说明：

```yaml
pe_ttm:
  name: 市盈率 TTM
  formula: 总市值 / 最近四个季度归母净利润
  meaning: 市场愿意为公司每 1 元盈利支付多少价格。
  good_when: 低于行业中位数且盈利稳定增长时更有吸引力。
  bad_when: 极高可能透支增长预期；极低也可能是周期下行或市场不信任。
  warning: 亏损公司 PE 无意义，周期股要结合景气度。
```

### 10.2 盈利能力

| 指标 | 公式 | 解释 | 启发式判断 |
|---|---|---|---|
| ROE | 归母净利润 / 平均归母权益 | 股东权益赚钱能力 | `>15%` 强，`10%-15%` 良好，`5%-10%` 一般，`<5%` 偏弱 |
| ROA | 净利润 / 平均总资产 | 资产赚钱能力 | 越高越好，但金融、地产等行业需单独比较 |
| 毛利率 | 毛利 / 营业收入 | 产品或服务的利润空间 | 稳定或提升较好，快速下降需警惕竞争加剧 |
| 净利率 | 净利润 / 营业收入 | 每 1 元收入留下多少净利润 | 高且稳定较好，需结合行业 |
| ROIC | 税后经营利润 / 投入资本 | 资本投入回报 | 高于资本成本较好，长期高 ROIC 是优质公司特征 |

### 10.3 成长能力

| 指标 | 公式 | 解释 | 启发式判断 |
|---|---|---|---|
| 营收同比 | 本期营收 / 上年同期营收 - 1 | 业务规模是否增长 | `>15%` 较好，连续下降需警惕 |
| 归母净利同比 | 本期归母净利 / 上年同期 - 1 | 利润是否增长 | 高增长好，但要看是否可持续 |
| 扣非归母净利同比 | 本期扣非归母净利 / 上年同期 - 1 | 主业利润增长 | 比归母净利更能看主业 |
| EPS 同比 | 本期 EPS / 上年同期 EPS - 1 | 每股盈利增长 | 结合股本变化观察 |

### 10.4 利润质量

| 指标 | 公式 | 解释 | 启发式判断 |
|---|---|---|---|
| 经营现金流/净利润 | 经营活动现金流净额 / 净利润 | 利润是否变成现金 | `>1` 较好，长期 `<0.8` 警惕 |
| 扣非归母/归母 | 扣非归母净利润 / 归母净利润 | 主业利润占比 | `>80%` 较好，`<60%` 说明非经常项目影响大 |
| 非经常损益占比 | `(归母净利 - 扣非归母净利) / 归母净利` | 利润有多少不是来自主业 | `<10%` 健康，`>30%` 警惕 |
| 投资收益/利润总额 | 投资收益 / 利润总额 | 盈利是否依赖投资 | 过高说明主业解释力下降 |
| 应收账款/营收 | 应收账款 / 营业收入 | 收入是否及时回款 | 上升过快需警惕收入质量 |

你提到的“非母占比”更准确地说，应重点看：

- 归母净利润：属于母公司股东的利润。
- 扣非归母净利润：扣除非经常性损益后的归母利润。
- 非经常损益占比：越高，越说明当期利润可能来自投资收益、资产处置、政府补助等非主业项目。

### 10.5 估值

| 指标 | 公式 | 解释 | 启发式判断 |
|---|---|---|---|
| PE TTM | 总市值 / 最近四季度归母净利润 | 为每 1 元盈利支付多少钱 | 低于行业和自身历史中位数较好，但要防价值陷阱 |
| PB | 总市值 / 净资产 | 为每 1 元净资产支付多少钱 | 适合银行、地产、周期股；轻资产公司参考意义较弱 |
| PS TTM | 总市值 / 最近四季度营收 | 为每 1 元收入支付多少钱 | 亏损或成长股可用，需结合毛利率 |
| 股息率 | 每股分红 / 股价 | 现金回报 | 稳定高股息较好，但高股息可能来自股价下跌 |
| PEG | PE / 净利润增长率 | 估值与成长匹配度 | 接近或低于 1 较有吸引力，但增长率必须可靠 |
| EV/EBITDA | 企业价值 / EBITDA | 经营估值倍数 | 跨公司比较更稳，但数据计算更复杂 |

重点：估值不是越低越好。低 PE 可能是便宜，也可能是市场认为盈利会下滑。

### 10.6 杜邦分析

杜邦分析把 ROE 拆成三个驱动：

```text
ROE = 净利率 × 总资产周转率 × 权益乘数
```

含义：

- 净利率：公司卖东西是否赚钱。
- 总资产周转率：资产使用效率高不高。
- 权益乘数：是否靠高杠杆放大收益。

判断：

- ROE 高，且来自高净利率和高周转，是更健康的优秀。
- ROE 高，但主要来自权益乘数高，说明杠杆贡献大，风险也更大。
- ROE 稳定提升，同时净利率和周转率改善，是强信号。

### 10.7 资金流与主力行为

资金流不要当成事实真理，它是平台按成交单大小、主动买卖、盘口等口径加工出来的结果。不同平台结果可能不同。我们的做法是把资金流当作“行为线索”，和趋势、换手、成交量一起判断。

核心指标：

| 指标 | 公式/来源 | 解释 | 启发式判断 |
|---|---|---|---|
| 主力净流入 | 大单+特大单买入 - 大单+特大单卖出 | 大资金方向 | 连续多日净流入比单日更有意义 |
| 主力净流入率 | 主力净流入 / 成交额 | 资金强度 | `>3%` 偏强，`<-3%` 偏弱，需结合成交额 |
| 资金流连续性 | 最近 N 日净流入天数/累计金额 | 主力是否持续参与 | 连续流入且价格温和上行较好 |
| 换手率 | 成交股数 / 流通股本 | 股票筹码交换程度 | 低换手下跌可能是缩量调整；高换手滞涨可能是分歧或出货 |
| 量价背离 | 价格变化与成交量变化 | 趋势健康度 | 放量上涨强，缩量回调相对健康 |
| 龙虎榜出现 | Tushare `top_list` | 异常活跃资金 | 需看买卖席位和后续表现 |

你提到的场景可以形成一个规则：

```text
如果过去一段上涨趋势中主力持续净流入，
且当前短期下跌时换手率不高、成交量萎缩，
则可能是缩量调整，主力未明显撤出。
但必须同时检查：
1. 是否跌破关键均线或趋势线；
2. 是否出现放量长阴；
3. 后续是否重新放量修复；
4. 基本面是否没有恶化。
```

### 10.8 技术指标

| 指标 | 解释 | 启发式判断 |
|---|---|---|
| MA | 移动平均线 | 价格在 MA20/MA60 上方，趋势相对强 |
| MACD | 趋势动能 | 金叉偏强，死叉偏弱；零轴上方更强 |
| RSI | 超买超卖 | `>70` 偏热，`<30` 偏冷，但强趋势中会钝化 |
| KDJ | 短期动量 | 适合观察短线拐点，误报较多 |
| BOLL | 波动区间 | 突破上轨不一定卖，需看趋势和量能 |
| ATR | 波动率 | 用于观察风险和止损距离，不直接判断好坏 |

## 11. 综合评分设计

第一版采用 100 分制：

| 模块 | 权重 | 说明 |
|---|---:|---|
| 基本面质量 | 35 | ROE、毛利率、净利率、现金流、扣非质量 |
| 成长性 | 20 | 营收、归母净利、扣非净利增长 |
| 估值吸引力 | 20 | PE/PB/PS/股息率历史分位和行业分位 |
| 资金与趋势 | 15 | 主力流入、换手、量价、趋势结构 |
| 风险扣分 | 10 | 杠杆、利润质量、业绩下滑、异常事件 |

评分输出：

```json
{
  "total": 78,
  "grade": "B+",
  "modules": {
    "quality": 28,
    "growth": 15,
    "valuation": 14,
    "money_trend": 12,
    "risk_penalty": -3
  },
  "top_strengths": [
    "ROE 连续三年高于 15%",
    "经营现金流/净利润大于 1",
    "估值处于近五年 35% 分位"
  ],
  "top_risks": [
    "最近一季度扣非净利增速放缓",
    "资金流连续性不足"
  ]
}
```

注意：评分是辅助排序，不是买卖建议。

## 12. AI 报告设计

### 12.1 大模型输入结构

后端先生成结构化报告，再发给豆包 API：

```json
{
  "stock": {
    "ts_code": "600519.SH",
    "name": "贵州茅台",
    "industry": "白酒"
  },
  "snapshot": {
    "price": 0,
    "market_cap": 0,
    "pe_ttm": 0,
    "pb": 0,
    "ps_ttm": 0
  },
  "fundamentals": {
    "roe": 0,
    "gross_margin": 0,
    "net_margin": 0,
    "revenue_yoy": 0,
    "netprofit_yoy": 0,
    "deducted_profit_ratio": 0,
    "ocf_to_netprofit": 0
  },
  "dupont": {
    "net_margin": 0,
    "asset_turnover": 0,
    "equity_multiplier": 0,
    "interpretation": ""
  },
  "moneyflow": {
    "main_net_inflow_5d": 0,
    "main_net_inflow_20d": 0,
    "turnover_rate_latest": 0,
    "trend_context": ""
  },
  "technical": {
    "ma_trend": "",
    "macd_signal": "",
    "rsi": 0,
    "volume_price_signal": ""
  },
  "score": {
    "total": 0,
    "strengths": [],
    "risks": []
  }
}
```

### 12.2 大模型输出要求

大模型只做解释和总结：

- 公司基本面一句话
- 盈利质量判断
- 估值是否偏贵/偏便宜
- 资金和趋势是否配合
- 主要机会
- 主要风险
- 新手需要重点学习的 3 个指标
- 需要继续观察的数据

禁止输出：

- 保证收益
- 明确喊单
- 不带风险的买入建议

### 12.3 豆包 API 适配

后端新增：

```text
app/services/llm_service.py
app/api/routes_report.py
```

环境变量：

```env
DOUBAO_API_KEY=
DOUBAO_BASE_URL=
DOUBAO_MODEL=
```

## 13. 指标解释元数据

所有指标说明集中在：

```text
app/metadata/indicator_meta.yaml
```

示例：

```yaml
ocf_to_netprofit:
  name: 经营现金流/净利润
  unit: 倍
  formula: 经营活动现金流净额 / 净利润
  simple: 利润有没有变成真金白银。
  good: 长期大于 1 通常较好。
  weak: 长期低于 0.8 说明利润含金量可能不足。
  caveat: 周期性公司和扩张期公司要结合行业阶段观察。
```

前端展示：

- 表格列名旁显示 `!`
- 鼠标 hover 展示简短解释
- 点击打开完整说明

## 14. 开发阶段规划

### Phase 0：数据连通性

已开始：

- Tushare token 本地配置
- AKShare 连通性
- Baostock 连通性

验收：

- 能拉到 600519.SH 基础信息、日线、估值、财务指标。

### Phase 1：本地 Web 骨架

目标：

- FastAPI 启动
- React/Vite 启动
- `scripts/dev.ps1` 一键启动
- 前端完成草图布局
- K 线图显示贵州茅台日 K

### Phase 2：数据落库

目标：

- SQLite 建表
- 股票基础信息落库
- 日线和估值落库
- 财报指标落库
- 同步日志和错误重试

### Phase 3：指标与解释系统

目标：

- 财务指标计算
- 技术指标计算
- 杜邦分析
- 资金流信号
- 指标 `!` 说明系统

### Phase 4：综合评分

目标：

- 评分规则 v1
- 评分明细解释
- 风险扣分
- 右侧评分面板

### Phase 5：AI 报告

目标：

- 结构化报告生成
- 豆包 API 接入
- AI 分析结果展示
- 报告历史缓存

### Phase 6：客户端打包

目标：

- Tauri v2 壳
- Python sidecar
- Windows 安装包
- 本地启动和关闭进程管理

## 15. 开发命令设计

### 安装依赖

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend
npm install
```

### 启动开发环境

```powershell
.\scripts\dev.ps1
```

等价于：

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
cd frontend
npm run dev
```

访问：

```text
http://localhost:5173
```

## 16. 给 Codex / Claude Code 的开发规则

开发时必须遵守：

- 先保持 Web 本地版可运行，不提前引入 Tauri。
- 数据源 token 只读 `.env`，不要写死到代码。
- 每个接口都返回明确的 `source` 和 `updated_at`。
- 所有指标说明必须写入 `indicator_meta.yaml`。
- 任何评分规则必须能解释，不允许黑盒 magic number。
- 前端不要做营销页，第一屏就是投研工作台。
- K 线主图优先保证可读性，不做花哨动画。
- 大模型只分析后端提供的结构化事实，不让模型自行编造数据。
- 所有投资相关结论必须带风险提示。

## 17. 参考资料

- Tushare 接口权限说明：https://tushare.pro/document/1?doc_id=108
- Tushare 财务指标 `fina_indicator`：https://tushare.pro/document/2?doc_id=79
- Tushare 同花顺资金流接口：https://tushare.pro/document/2?doc_id=348
- TradingView Lightweight Charts：https://www.tradingview.com/lightweight-charts/
- Apache ECharts：https://echarts.apache.org/en/index.html
- FastAPI：https://fastapi.tiangolo.com/
- Tauri sidecar：https://v2.tauri.app/develop/sidecar/
- PE 解释参考：https://www.britannica.com/money/price-to-earnings-ratio
- 杜邦分析参考：https://www.investopedia.com/terms/d/dupontanalysis.asp
