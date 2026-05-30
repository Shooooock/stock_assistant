import type {
  CandleResponse,
  AnalysisResponse,
  EventResponse,
  FinancialQualityResponse,
  FinancialStatementsResponse,
  IndustryCompareResponse,
  LlmAnalysisResponse,
  ResearchConsensusResponse,
  ResearchReportsResponse,
  ScoreResponse,
  SettingsResponse,
  StockOverview,
  StockSearchItem,
  SyncResponse,
  ValuationPercentilesResponse
} from "../types/api";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8020";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options?.headers ?? {}) },
    ...options
  });
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export function fetchOverview(tsCode: string) {
  return request<StockOverview>(`/api/stocks/${tsCode}/overview`);
}

export function searchStocks(q: string) {
  return request<StockSearchItem[]>(`/api/stocks/search?q=${encodeURIComponent(q)}`);
}

export function fetchWatchlist() {
  return request<StockSearchItem[]>("/api/stocks/watchlist");
}

export function addWatchlist(tsCode: string) {
  return request<{ ok: boolean }>("/api/stocks/watchlist", { method: "POST", body: JSON.stringify({ ts_code: tsCode }) });
}

export function removeWatchlist(tsCode: string) {
  return request<{ ok: boolean }>(`/api/stocks/watchlist/${tsCode}`, { method: "DELETE" });
}

export function fetchCandles(tsCode: string, period = "daily", adjust = "qfq") {
  return request<CandleResponse>(`/api/market/${tsCode}/candles?period=${period}&adjust=${adjust}`);
}

export function fetchScore(tsCode: string) {
  return request<ScoreResponse>(`/api/score/${tsCode}`);
}

export function fetchAnalysis(tsCode: string) {
  return request<AnalysisResponse>(`/api/analysis/${tsCode}`);
}

export function fetchEvents(tsCode: string) {
  return request<EventResponse>(`/api/events/${tsCode}`);
}

export function fetchFinancialQuality(tsCode: string) {
  return request<FinancialQualityResponse>(`/api/financials/${tsCode}/quality`);
}

export function fetchFinancialStatements(tsCode: string) {
  return request<FinancialStatementsResponse>(`/api/financials/${tsCode}/statements`);
}

export function fetchValuationPercentiles(tsCode: string) {
  return request<ValuationPercentilesResponse>(`/api/valuation/${tsCode}/percentiles`);
}

export function fetchIndustryCompare(tsCode: string) {
  return request<IndustryCompareResponse>(`/api/industry/${tsCode}/compare`);
}

export function fetchResearchReports(tsCode: string) {
  return request<ResearchReportsResponse>(`/api/research/${tsCode}/reports`);
}

export function fetchResearchConsensus(tsCode: string) {
  return request<ResearchConsensusResponse>(`/api/research/${tsCode}/consensus`);
}

export function fetchSettings() {
  return request<SettingsResponse>("/api/settings");
}

export function syncStock(tsCode: string) {
  return request<SyncResponse>(`/api/sync/${tsCode}`, { method: "POST" });
}

export function fetchStructuredReport(tsCode: string) {
  return request<unknown>(`/api/report/${tsCode}/structured`);
}

export function fetchLlmAnalysis(tsCode: string, perspective = "learner") {
  return request<LlmAnalysisResponse>(`/api/report/${tsCode}/llm-analysis?perspective=${encodeURIComponent(perspective)}`, { method: "POST" });
}
