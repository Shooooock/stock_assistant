import { KeyboardEvent, useCallback, useEffect, useMemo, useState } from "react";
import {
  BarChart3,
  BrainCircuit,
  Check,
  ExternalLink,
  RefreshCw,
  Search,
  Settings,
  Star,
  StarOff,
  X
} from "lucide-react";
import { KLineChart } from "../components/charts/KLineChart";
import { Metric } from "../components/common/Metric";
import {
  addWatchlist,
  fetchAnalysis,
  fetchCandles,
  fetchEvents,
  fetchFinancialQuality,
  fetchFinancialStatements,
  fetchIndustryCompare,
  fetchLlmAnalysis,
  fetchOverview,
  fetchResearchConsensus,
  fetchResearchReports,
  fetchSettings,
  fetchStructuredReport,
  fetchValuationPercentiles,
  fetchWatchlist,
  removeWatchlist,
  searchStocks,
  syncStock
} from "../api/client";
import type {
  AnalysisResponse,
  Candle,
  EventResponse,
  FinancialQualityResponse,
  FinancialStatementsResponse,
  IndustryCompareResponse,
  MetricJudgement,
  ResearchConsensusResponse,
  ResearchReportsResponse,
  SettingsResponse,
  StockOverview,
  StockSearchItem,
  ValuationPercentilesResponse
} from "../types/api";

const PERIODS = [
  { key: "daily", label: "日K" },
  { key: "weekly", label: "周K" },
  { key: "monthly", label: "月K" }
];

const ADJUSTS = [
  { key: "none", label: "不复权" },
  { key: "qfq", label: "前复权" },
  { key: "hfq", label: "后复权" }
];

const TABS = ["基本面", "财报", "估值", "资金流", "技术指标", "事件", "AI 报告"];

const AI_PERSPECTIVES = [
  { key: "learner", label: "新手" },
  { key: "buffett", label: "巴菲特" },
  { key: "broker", label: "券商" },
  { key: "trader", label: "交易者" }
];

function metricText(metric?: MetricJudgement) {
  if (!metric) return "暂无解释";
  return [metric.verdict, metric.range_text, ...metric.reasoning, `注意：${metric.caveat}`].join("\n");
}

function formatValue(value?: number | null, unit = "") {
  if (value === null || value === undefined || Number.isNaN(value)) return "--";
  return `${value.toFixed(2)}${unit}`;
}

function formatMoney(value: unknown) {
  if (typeof value !== "number" || Number.isNaN(value)) return "--";
  return `${(value / 100000000).toFixed(2)} 亿`;
}

function formatPercentile(value?: number | null) {
  if (value === null || value === undefined || Number.isNaN(value)) return "--";
  return `${value.toFixed(1)}%`;
}

function statusLabel(status?: string) {
  if (status === "good") return "偏好";
  if (status === "watch") return "观察";
  if (status === "risk") return "警惕";
  return "未知";
}

function ReasonCard({ title, items }: { title: string; items: string[] }) {
  return (
    <article className="reasonCard">
      <h3>{title}</h3>
      <ul>
        {items.map((item) => <li key={item}>{item}</li>)}
      </ul>
    </article>
  );
}

function MiniTable({ rows, columns }: { rows: Record<string, unknown>[]; columns: { key: string; label: string; format?: (value: unknown) => string }[] }) {
  return (
    <div className="miniTable">
      <table>
        <thead>
          <tr>{columns.map((column) => <th key={column.key}>{column.label}</th>)}</tr>
        </thead>
        <tbody>
          {rows.slice(0, 6).map((row, index) => (
            <tr key={index}>
              {columns.map((column) => <td key={column.key}>{column.format ? column.format(row[column.key]) : String(row[column.key] ?? "--")}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function MetricReason({ metric }: { metric: MetricJudgement }) {
  return (
    <article className={`metricReason ${metric.status}`}>
      <header>
        <h3>{metric.name}</h3>
        <span>{statusLabel(metric.status)}</span>
      </header>
      <strong>{formatValue(metric.value, metric.unit)}</strong>
      <p>{metric.verdict}</p>
      <small>{metric.range_text}</small>
      <ul>
        {metric.reasoning.map((item) => <li key={item}>{item}</li>)}
      </ul>
      <em>{metric.caveat}</em>
    </article>
  );
}

export function ResearchWorkspace() {
  const [tsCode, setTsCode] = useState("600519.SH");
  const [query, setQuery] = useState("贵州茅台 600519.SH");
  const [period, setPeriod] = useState("daily");
  const [adjust, setAdjust] = useState("qfq");
  const [showMa, setShowMa] = useState(true);
  const [overview, setOverview] = useState<StockOverview | null>(null);
  const [candles, setCandles] = useState<Candle[]>([]);
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [events, setEvents] = useState<EventResponse | null>(null);
  const [financialQuality, setFinancialQuality] = useState<FinancialQualityResponse | null>(null);
  const [financialStatements, setFinancialStatements] = useState<FinancialStatementsResponse | null>(null);
  const [valuation, setValuation] = useState<ValuationPercentilesResponse | null>(null);
  const [industryCompare, setIndustryCompare] = useState<IndustryCompareResponse | null>(null);
  const [researchReports, setResearchReports] = useState<ResearchReportsResponse | null>(null);
  const [researchConsensus, setResearchConsensus] = useState<ResearchConsensusResponse | null>(null);
  const [watchlist, setWatchlist] = useState<StockSearchItem[]>([]);
  const [settings, setSettings] = useState<SettingsResponse | null>(null);
  const [searchResults, setSearchResults] = useState<StockSearchItem[]>([]);
  const [activeTab, setActiveTab] = useState("基本面");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [aiPerspective, setAiPerspective] = useState("learner");
  const [aiText, setAiText] = useState("");
  const [structuredReport, setStructuredReport] = useState<unknown>(null);
  const [notice, setNotice] = useState("已连接本地 SQLite 数据库");

  const load = useCallback(async (code = tsCode) => {
    setLoading(true);
    try {
      const [
        nextOverview,
        nextCandles,
        nextAnalysis,
        nextEvents,
        nextFinancialQuality,
        nextFinancialStatements,
        nextValuation,
        nextIndustryCompare,
        nextResearchReports,
        nextResearchConsensus,
        nextWatchlist,
        nextSettings
      ] = await Promise.all([
        fetchOverview(code),
        fetchCandles(code, period, adjust),
        fetchAnalysis(code),
        fetchEvents(code),
        fetchFinancialQuality(code),
        fetchFinancialStatements(code),
        fetchValuationPercentiles(code),
        fetchIndustryCompare(code),
        fetchResearchReports(code),
        fetchResearchConsensus(code),
        fetchWatchlist(),
        fetchSettings()
      ]);
      setOverview(nextOverview);
      setCandles(nextCandles.candles);
      setAnalysis(nextAnalysis);
      setEvents(nextEvents);
      setFinancialQuality(nextFinancialQuality);
      setFinancialStatements(nextFinancialStatements);
      setValuation(nextValuation);
      setIndustryCompare(nextIndustryCompare);
      setResearchReports(nextResearchReports);
      setResearchConsensus(nextResearchConsensus);
      setWatchlist(nextWatchlist);
      setSettings(nextSettings);
      setNotice(`数据源：${nextCandles.source}，更新时间：${new Date(nextCandles.updated_at).toLocaleString()}`);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "数据加载失败");
    } finally {
      setLoading(false);
    }
  }, [adjust, period, tsCode]);

  useEffect(() => {
    void load();
  }, [load]);

  const metricMap = useMemo(() => {
    const map = new Map<string, MetricJudgement>();
    analysis?.metrics.forEach((metric) => map.set(metric.key, metric));
    return map;
  }, [analysis]);

  async function runSearch() {
    const results = await searchStocks(query);
    setSearchResults(results);
    if (results.length > 0) {
      selectStock(results[0]);
    }
  }

  function selectStock(item: StockSearchItem) {
    setTsCode(item.ts_code);
    setQuery(`${item.name} ${item.ts_code}`);
    setSearchResults([]);
  }

  function onSearchKey(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Enter") {
      void runSearch();
    }
  }

  async function toggleWatchlist() {
    if (!overview) return;
    setBusy(true);
    const exists = watchlist.some((item) => item.ts_code === overview.ts_code);
    try {
      if (exists) {
        await removeWatchlist(overview.ts_code);
        setNotice("已移出自选");
      } else {
        await addWatchlist(overview.ts_code);
        setNotice("已加入自选");
      }
      setWatchlist(await fetchWatchlist());
    } finally {
      setBusy(false);
    }
  }

  async function refreshData() {
    setBusy(true);
    setNotice("正在同步 Tushare 数据...");
    try {
      const result = await syncStock(tsCode);
      setNotice(result.status === "ok" ? `同步完成：${JSON.stringify(result.result)}` : `同步失败：${result.message}`);
      await load(tsCode);
    } finally {
      setBusy(false);
    }
  }

  async function runAiAnalysis() {
    setBusy(true);
    setActiveTab("AI 报告");
    setAiText("正在生成 AI 分析...");
    try {
      const [analysisResult, report] = await Promise.all([fetchLlmAnalysis(tsCode, aiPerspective), fetchStructuredReport(tsCode)]);
      const label = AI_PERSPECTIVES.find((item) => item.key === aiPerspective)?.label ?? "新手";
      setAiText(`分析视角：${label}\n\n${analysisResult.analysis}\n\n来源：${analysisResult.source}`);
      setStructuredReport(report);
    } catch (error) {
      setAiText(error instanceof Error ? error.message : "AI 分析失败");
    } finally {
      setBusy(false);
    }
  }

  const latestDate = useMemo(() => candles[candles.length - 1]?.time ?? "--", [candles]);
  const isWatched = overview ? watchlist.some((item) => item.ts_code === overview.ts_code) : false;

  const pe = metricMap.get("pe_ttm");
  const pb = metricMap.get("pb");
  const roe = metricMap.get("roe");
  const revenue = metricMap.get("revenue_yoy");
  const netprofit = metricMap.get("netprofit_yoy");
  const gross = metricMap.get("gross_margin");

  function renderTab() {
    if (!analysis) return <div className="chartLoading">分析数据加载中</div>;
    if (activeTab === "基本面") {
      return (
        <div className="reasonGrid">
          {[roe, revenue, netprofit, gross].filter(Boolean).map((metric) => <MetricReason key={metric!.key} metric={metric!} />)}
        </div>
      );
    }
    if (activeTab === "财报") {
      const latest = financialQuality?.latest ?? {};
      return (
        <div className="reasonGrid">
          <ReasonCard title="杜邦拆解" items={analysis.dupont.reasoning.concat(analysis.dupont.verdict)} />
          <article className="metricReason">
            <header><h3>利润质量</h3><span>{Number(latest.ocf_to_netprofit ?? 0) >= 1 ? "偏好" : "观察"}</span></header>
            <p>扣非净利润：{formatMoney(latest.profit_dedt)}</p>
            <p>扣非/归母净利润：{formatValue(typeof latest.deducted_profit_ratio === "number" ? latest.deducted_profit_ratio * 100 : null, "%")}</p>
            <p>经营现金流/净利润：{formatValue(latest.ocf_to_netprofit as number | null)}</p>
            <ul>{financialQuality?.reasoning.map((item) => <li key={item}>{item}</li>)}</ul>
          </article>
          <article className="reasonCard wide">
            <h3>三张财报原表摘要</h3>
            <MiniTable rows={financialStatements?.income ?? []} columns={[
              { key: "end_date", label: "报告期" },
              { key: "total_revenue", label: "营收", format: formatMoney },
              { key: "n_income_attr_p", label: "归母净利", format: formatMoney },
              { key: "basic_eps", label: "EPS" },
            ]} />
            <MiniTable rows={financialStatements?.balance_sheet ?? []} columns={[
              { key: "end_date", label: "报告期" },
              { key: "total_assets", label: "总资产", format: formatMoney },
              { key: "total_liab", label: "总负债", format: formatMoney },
              { key: "money_cap", label: "货币资金", format: formatMoney },
            ]} />
            <MiniTable rows={financialStatements?.cashflow ?? []} columns={[
              { key: "end_date", label: "报告期" },
              { key: "n_cashflow_act", label: "经营现金流", format: formatMoney },
              { key: "n_cashflow_inv_act", label: "投资现金流", format: formatMoney },
              { key: "free_cashflow", label: "自由现金流", format: formatMoney },
            ]} />
          </article>
        </div>
      );
    }
    if (activeTab === "估值") {
      return (
        <div className="reasonGrid">
          {[pe, pb].filter(Boolean).map((metric) => <MetricReason key={metric!.key} metric={metric!} />)}
          <article className="metricReason">
            <header><h3>自身历史分位</h3><span>已接入</span></header>
            {["pe_ttm", "pb", "ps_ttm"].map((key) => (
              <p key={key}>{key.toUpperCase()}：当前 {formatValue(valuation?.items[key]?.current)}，历史分位 {formatPercentile(valuation?.items[key]?.percentile)}，样本 {valuation?.items[key]?.sample_size ?? 0} 天</p>
            ))}
            <ul>{valuation?.reasoning.map((item) => <li key={item}>{item}</li>)}</ul>
          </article>
          <article className="reasonCard wide">
            <h3>行业对比：{industryCompare?.industry ?? "--"}</h3>
            <p>PE 行业分位：{formatPercentile(industryCompare?.percentiles.pe_ttm)}，PB 行业分位：{formatPercentile(industryCompare?.percentiles.pb)}</p>
            <p>缓存状态：{industryCompare?.cache_status ?? "--"}</p>
            <MiniTable rows={industryCompare?.peers ?? []} columns={[
              { key: "name", label: "公司" },
              { key: "pe_ttm", label: "PE" },
              { key: "pb", label: "PB" },
              { key: "total_mv", label: "市值", format: (value) => typeof value === "number" ? `${(value / 10000).toFixed(1)} 亿` : "--" },
            ]} />
          </article>
          <ReasonCard title="估值学习方法" items={[
            "估值不是越低越好，低 PE 可能是便宜，也可能是盈利下滑前的陷阱。",
            "好公司也可能因为买得太贵而长期收益一般。",
            "后续最该补的是行业分位和公司自身 5 年历史分位。",
          ]} />
        </div>
      );
    }
    if (activeTab === "资金流") {
      return (
        <div className="reasonGrid">
          <ReasonCard title="主力是否还在" items={[analysis.moneyflow.verdict, ...analysis.moneyflow.reasoning]} />
          <article className="metricReason">
            <header><h3>资金统计</h3><span>{statusLabel(analysis.moneyflow.status)}</span></header>
            <p>近 5 日净流入：{formatValue(analysis.moneyflow.stats.main_net_inflow_5d)} 万元</p>
            <p>近 20 日净流入：{formatValue(analysis.moneyflow.stats.main_net_inflow_20d)} 万元</p>
            <p>近 20 日净流入天数：{analysis.moneyflow.stats.positive_days_20d ?? "--"} 天</p>
          </article>
        </div>
      );
    }
    if (activeTab === "技术指标") {
      return (
        <div className="reasonGrid">
          <ReasonCard title="趋势与量能" items={analysis.technical.reasoning} />
          <article className="metricReason">
            <header><h3>技术指标</h3><span>{statusLabel(analysis.technical.status)}</span></header>
            <p>MA5：{formatValue(analysis.technical.ma5)}</p>
            <p>MA20：{formatValue(analysis.technical.ma20)}</p>
            <p>MA60：{formatValue(analysis.technical.ma60)}</p>
            <p>RSI6：{formatValue(analysis.technical.rsi6)}</p>
            <em>技术指标解释的是历史走势和交易拥挤度，不是预测器。</em>
          </article>
        </div>
      );
    }
    if (activeTab === "事件") {
      return (
        <div className="eventList">
          {events?.events.length ? events.events.map((event) => (
            <article className="eventItem" key={`${event.published_at}-${event.title}`}>
              <header>
                <h3>{event.title}</h3>
                <a href={event.url} target="_blank" rel="noreferrer" title="打开新闻链接"><ExternalLink size={16} /></a>
              </header>
              <strong className="eventType">{event.type}</strong>
              <p>{event.summary}</p>
              <span>{event.published_at} · {event.source}</span>
            </article>
          )) : <div className="chartLoading">{events?.message ?? "暂无事件数据"}</div>}
          <article className="reasonCard wide">
            <h3>研报一致预期</h3>
            <p>机构数：{researchConsensus?.institution_count ?? 0}，研报数：{researchConsensus?.report_count ?? 0}，最近报告：{researchConsensus?.latest_report_date ?? "--"}</p>
            <p>缓存状态：{researchConsensus?.cache_status ?? "--"}</p>
            <ul>{researchConsensus?.reasoning?.map((item) => <li key={item}>{item}</li>)}</ul>
            <MiniTable rows={researchConsensus?.estimates ?? []} columns={[
              { key: "year", label: "年份" },
              { key: "institution_count", label: "样本" },
              { key: "avg_eps", label: "平均 EPS" },
              { key: "min_eps", label: "EPS 下限" },
              { key: "max_eps", label: "EPS 上限" },
              { key: "avg_pe", label: "预测 PE" },
            ]} />
            <h3>研报明细</h3>
            <ul>{researchReports?.reasoning?.map((item) => <li key={item}>{item}</li>)}</ul>
            <MiniTable rows={researchReports?.reports ?? []} columns={[
              { key: "日期", label: "日期" },
              { key: "机构", label: "机构" },
              { key: "东财评级", label: "评级" },
              { key: "2026-盈利预测-收益", label: "2026 EPS" },
              { key: "2026-盈利预测-市盈率", label: "2026 PE" },
              { key: "报告名称", label: "报告" },
            ]} />
          </article>
        </div>
      );
    }
    if (activeTab === "AI 报告") {
      return (
        <article className="reportBlock">
          <header className="reportHeader">
            <h3>AI 分析结果</h3>
            <div className="perspectiveTabs">
              {AI_PERSPECTIVES.map((item) => (
                <button className={aiPerspective === item.key ? "active" : ""} key={item.key} onClick={() => setAiPerspective(item.key)} type="button">
                  {item.label}
                </button>
              ))}
            </div>
          </header>
          <pre>{aiText || "点击顶部 AI 分析生成报告。大模型只会分析后端提供的结构化事实；如果豆包密钥不可用，会显示本地规则研判和接口诊断。"}</pre>
        </article>
      );
    }
    return null;
  }

  return (
    <main className="workspace">
      <header className="topbar">
        <div className="searchShell">
          <div className="searchBox">
            <Search size={18} />
            <input value={query} aria-label="股票搜索" onChange={(event) => setQuery(event.target.value)} onKeyDown={onSearchKey} />
            <button className="iconButton small" aria-label="执行搜索" onClick={runSearch} type="button">
              <Check size={16} />
            </button>
          </div>
          {searchResults.length > 0 && (
            <div className="searchResults">
              {searchResults.map((item) => (
                <button key={item.ts_code} onClick={() => selectStock(item)} type="button">
                  <strong>{item.name}</strong>
                  <span>{item.ts_code} · {item.industry ?? "未分类"}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="toolbarGroup">
          {PERIODS.map((item) => (
            <button className={`segmented ${period === item.key ? "active" : ""}`} key={item.key} onClick={() => setPeriod(item.key)} type="button">
              {item.label}
            </button>
          ))}
          {ADJUSTS.map((item) => (
            <button className={`segmented ${adjust === item.key ? "active" : ""}`} key={item.key} onClick={() => setAdjust(item.key)} type="button">
              {item.label}
            </button>
          ))}
          <button className={`segmented ${showMa ? "active" : ""}`} onClick={() => setShowMa((next) => !next)} type="button">MA</button>
          <button className="iconTextButton" onClick={refreshData} disabled={busy} type="button"><RefreshCw size={17} />刷新</button>
          {AI_PERSPECTIVES.map((item) => (
            <button className={`segmented ${aiPerspective === item.key ? "active" : ""}`} key={item.key} onClick={() => setAiPerspective(item.key)} type="button">
              {item.label}
            </button>
          ))}
          <button className="primaryButton" onClick={runAiAnalysis} disabled={busy} type="button"><BrainCircuit size={18} />AI 分析</button>
          <button className="iconButton" title="设置" aria-label="设置" onClick={() => setSettingsOpen(true)} type="button"><Settings size={18} /></button>
        </div>
      </header>

      <div className="statusLine">{busy ? "正在处理..." : notice}</div>

      <section className="mainGrid">
        <div className="chartArea">
          <div className="chartHeader">
            <div>
              <div className="titleLine">
                <h1>{overview?.name ?? "加载中"}</h1>
                <button className="iconTextButton compact" onClick={toggleWatchlist} disabled={busy} type="button">
                  {isWatched ? <StarOff size={16} /> : <Star size={16} />}
                  {isWatched ? "移出自选" : "加入自选"}
                </button>
              </div>
              <span>{tsCode} · {overview?.industry ?? "未分类"} · {latestDate}</span>
            </div>
            <div className="priceBlock">
              <strong>{overview?.latest_price?.toFixed(2) ?? "--"}</strong>
              <span className={(overview?.change_pct ?? 0) >= 0 ? "up" : "down"}>
                {(overview?.change_pct ?? 0).toFixed(2)}%
              </span>
            </div>
          </div>
          {loading ? <div className="chartLoading">加载行情中</div> : <KLineChart candles={candles} showMa={showMa} />}
        </div>

        <aside className="sidePanel">
          <section className="summaryPanel">
            <h2>股票摘要</h2>
            <div className="metricGrid">
              <Metric label="PE TTM" value={formatValue(overview?.pe_ttm)} hint={metricText(pe)} />
              <Metric label="PB" value={formatValue(overview?.pb)} hint={metricText(pb)} />
              <Metric label="ROE" value={formatValue(overview?.roe, "%")} hint={metricText(roe)} tone="up" />
              <Metric label="营收同比" value={formatValue(overview?.revenue_yoy, "%")} hint={metricText(revenue)} tone="up" />
            </div>
          </section>

          <section className="analysisPanel">
            <h2>综合研判</h2>
            <ul>
              {analysis?.summary.map((item) => <li key={item}>{item}</li>)}
            </ul>
          </section>

          <section className="watchPanel">
            <h2>自选股</h2>
            <div className="watchList">
              {watchlist.length === 0 && <span>暂无自选</span>}
              {watchlist.map((item) => (
                <button key={item.ts_code} onClick={() => selectStock(item)} type="button">
                  <strong>{item.name}</strong>
                  <span>{item.ts_code}</span>
                </button>
              ))}
            </div>
          </section>
        </aside>
      </section>

      <section className="bottomPanel">
        <div className="tabs">
          {TABS.map((tab) => (
            <button className={activeTab === tab ? "activeTab" : ""} key={tab} onClick={() => setActiveTab(tab)} type="button">
              {tab}
            </button>
          ))}
        </div>
        <div className="tabContent">
          <div className="moduleList">{renderTab()}</div>
          <div className="aiBrief">
            <BarChart3 size={20} />
            <p>
              当前视图：{activeTab}。这个工具的目标是解释历史数据和推理过程，不预测未来价格。
              {structuredReport ? "AI 报告已生成结构化输入，可在说明书里查看字段含义。" : ""}
            </p>
          </div>
        </div>
      </section>

      {settingsOpen && (
        <div className="modalBackdrop" role="dialog" aria-modal="true" aria-label="设置">
          <section className="settingsModal">
            <header>
              <h2>设置</h2>
              <button className="iconButton" onClick={() => setSettingsOpen(false)} aria-label="关闭设置" type="button"><X size={18} /></button>
            </header>
            <dl>
              <dt>Tushare</dt>
              <dd>{settings?.tushare_configured ? "已配置" : "未配置"}</dd>
              <dt>豆包 API</dt>
              <dd>{settings?.doubao_configured ? "已配置，但当前 Key 格式需复核" : "未配置"}</dd>
              <dt>数据库</dt>
              <dd>{settings?.database ?? "data/daily_stock.sqlite"}</dd>
              <dt>当前股票</dt>
              <dd>{tsCode}</dd>
            </dl>
          </section>
        </div>
      )}
    </main>
  );
}
