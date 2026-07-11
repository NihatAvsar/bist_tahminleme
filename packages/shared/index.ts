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

export type PaperOrderSide = "BUY" | "SELL";
export type PaperOrderType = "MARKET" | "LIMIT" | "STOP_LOSS" | "TAKE_PROFIT";
export type PaperOrderStatus = "PENDING" | "FILLED" | "PARTIALLY_FILLED" | "CANCELLED" | "REJECTED";

export interface PaperAccount {
  id: number;
  user_id: number;
  initial_cash: number;
  cash_balance: number;
  equity: number;
  realized_pnl: number;
  unrealized_pnl: number;
  currency: "TRY";
  positions_value: number;
  total_equity: number;
  profit_loss: number;
}

export interface PaperOrder {
  id: number;
  account_id: number;
  symbol: string;
  side: PaperOrderSide;
  order_type: PaperOrderType;
  quantity: number;
  price: number;
  stop_price?: number | null;
  limit_price?: number | null;
  status: PaperOrderStatus;
  filled_price?: number | null;
  filled_quantity: number;
  commission: number;
  slippage: number;
  reject_reason?: string | null;
}

export interface PaperPosition {
  id: number;
  account_id: number;
  symbol: string;
  quantity: number;
  average_price: number;
  current_price: number;
  market_value: number;
  unrealized_pnl: number;
  unrealized_pnl_percent: number;
  realized_pnl: number;
}
