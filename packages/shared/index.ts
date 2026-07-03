export type Signal = "BUY" | "SELL" | "HOLD";
export type RiskLevel = "LOW" | "MEDIUM" | "HIGH";

export interface SignalResult {
  symbol: string;
  signal: Signal;
  confidence: number;
  risk: RiskLevel;
  timeframe: "1D";
  label: string;
  rule_score: number;
  ml_score: number;
  risk_penalty: number;
  market_regime: string;
  final_score: number;
  reasons: string[];
  warnings: string[];
  invalidations: string[];
  disclaimer: string;
}

export type DataSource = "mock" | "csv" | "external" | "mixed" | "database";

export interface OHLCVBar {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface OHLCVResponse {
  symbol: string;
  interval: string;
  data: OHLCVBar[];
  source: DataSource | string;
  is_delayed: boolean;
  currency: string;
}
