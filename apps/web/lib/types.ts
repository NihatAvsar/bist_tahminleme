export type Signal = "BUY" | "SELL" | "HOLD";
export type Risk = "LOW" | "MEDIUM" | "HIGH";

export interface MarketItem {
  symbol: string;
  name: string;
  sector: string;
  price: number;
  change_percent: number;
  volume: number;
  signal: Signal;
  confidence: number;
  risk: Risk;
}

export interface MarketOverview {
  index: { symbol: string; name: string; value: number; change_percent: number; status: string };
  market_risk: string;
  advancers: number;
  decliners: number;
  top_gainers: MarketItem[];
  top_losers: MarketItem[];
  volume_leaders: MarketItem[];
  signals: MarketItem[];
  updated_at: string;
  data_note: string;
  source: string;
  is_delayed: boolean;
}
