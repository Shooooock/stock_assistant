export type StockOverview = {
  ts_code: string;
  symbol: string;
  name: string;
  industry: string;
  market: string;
  latest_price: number;
  change_pct: number;
  market_cap: number;
  pe_ttm: number;
  pb: number;
  roe: number;
  revenue_yoy: number;
  netprofit_yoy: number;
  score: number;
  source: string;
  updated_at: string;
};

export type StockSearchItem = {
  ts_code: string;
  symbol: string;
  name: string;
  industry?: string | null;
  market?: string | null;
};

export type Candle = {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
};

export type CandleResponse = {
  ts_code: string;
  period: string;
  adjust: string;
  candles: Candle[];
  source: string;
  updated_at: string;
};

export type ScoreModule = {
  key: string;
  name: string;
  score: number;
  max_score: number;
  explanation: string;
};

export type ScoreResponse = {
  ts_code: string;
  total: number;
  grade: string;
  modules: ScoreModule[];
  top_strengths: string[];
  top_risks: string[];
  source: string;
  updated_at: string;
};

export type MetricJudgement = {
  key: string;
  name: string;
  value: number | null;
  unit: string;
  status: "good" | "watch" | "risk" | "unknown";
  range_text: string;
  verdict: string;
  reasoning: string[];
  caveat: string;
};

export type AnalysisResponse = {
  ts_code: string;
  metrics: MetricJudgement[];
  dupont: {
    net_margin: number | null;
    assets_turn: number | null;
    equity_multiplier: number | null;
    reasoning: string[];
    verdict: string;
  };
  moneyflow: {
    status: string;
    verdict: string;
    stats: Record<string, number>;
    reasoning: string[];
  };
  technical: {
    status: string;
    latest_close?: number;
    ma5?: number | null;
    ma20?: number | null;
    ma60?: number | null;
    rsi6?: number | null;
    reasoning: string[];
  };
  summary: string[];
};

export type StockEvent = {
  title: string;
  summary: string;
  published_at: string;
  source: string;
  url: string;
  type: string;
};

export type EventResponse = {
  ts_code: string;
  events: StockEvent[];
  source: string;
  updated_at: string;
  message?: string;
};

export type FinancialQualityResponse = {
  ts_code: string;
  latest: Record<string, number | string | null>;
  history: Record<string, number | string | null>[];
  reasoning: string[];
  source: string;
  updated_at: string;
};

export type FinancialStatementsResponse = {
  ts_code: string;
  income: Record<string, number | string | null>[];
  balance_sheet: Record<string, number | string | null>[];
  cashflow: Record<string, number | string | null>[];
  source: string;
  updated_at: string;
};

export type ValuationPercentilesResponse = {
  ts_code: string;
  items: Record<string, { current: number | null; percentile: number | null; sample_size: number; min: number | null; median: number | null; max: number | null }>;
  reasoning: string[];
  source: string;
  updated_at: string;
};

export type IndustryCompareResponse = {
  ts_code: string;
  industry: string | null;
  trade_date?: string;
  current?: Record<string, number | string | null>;
  peers: Record<string, number | string | null>[];
  percentiles: Record<string, number | null>;
  cache_status?: string;
  reasoning?: string[];
  source: string;
  updated_at: string;
};

export type ResearchReportsResponse = {
  ts_code: string;
  reports: Record<string, number | string | null>[];
  reasoning?: string[];
  message?: string;
  source: string;
  updated_at: string;
};

export type ResearchConsensusResponse = {
  ts_code: string;
  estimates: Record<string, number | string | null>[];
  institution_count: number;
  report_count: number;
  latest_report_date?: string | null;
  rating_distribution: Record<string, number>;
  reasoning?: string[];
  source: string;
  cache_status?: string;
  updated_at: string;
};

export type SyncResponse = {
  ts_code: string;
  status: string;
  result: Record<string, number> | null;
  message: string | null;
  source: string;
  updated_at: string;
};

export type SettingsResponse = {
  tushare_configured: boolean;
  doubao_configured: boolean;
  database: string;
  source: string;
  updated_at: string;
};

export type LlmAnalysisResponse = {
  analysis: string;
  source: string;
  report: unknown;
  perspective?: string;
};
