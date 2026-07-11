export type Signal = "BUY" | "SELL" | "HOLD";
export type Risk = "LOW" | "MEDIUM" | "HIGH";

/** Veri kaynağı türü — backend'in döndürdüğü "source" alanına karşılık gelir */
export type DataSource = "real" | "mock" | "csv" | "external";

/** Gerçek veri alt sağlayıcısı adı */
export type RealProvider =
  | "finnet"
  | "matriks"
  | "foreks"
  | "ideal"
  | "dxfeed"
  | "custom"
  | "unknown";

/**
 * Tüm provider response'larında ortak bulunan meta alanlar.
 * Frontend bu bilgilere göre "CANLI" / "GECİKMELİ" / "DEMO" uyarısı gösterebilir.
 */
export interface DataProviderMeta {
  /** Veri kaynağı türü */
  source: DataSource;
  /** Alt sağlayıcı adı */
  provider: RealProvider | string;
  /** Veri gecikmeli mi? */
  is_delayed: boolean;
  /** Gecikme süresi (dakika) */
  delay_minutes: number;
  /** Verinin orijinal zaman damgası (ISO 8601, UTC+3) */
  data_timestamp?: string | null;
}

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

export interface MarketOverview extends DataProviderMeta {
  index: {
    symbol: string;
    name: string;
    value: number;
    change_percent: number;
    status: string;
  };
  market_risk: string;
  advancers: number;
  decliners: number;
  top_gainers: MarketItem[];
  top_losers: MarketItem[];
  volume_leaders: MarketItem[];
  signals: MarketItem[];
  updated_at: string;
  data_note: string;
}

export interface OHLCVBar {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface OHLCVResponse extends DataProviderMeta {
  symbol: string;
  interval: string;
  data: OHLCVBar[];
  currency: string;
}

export interface LatestQuote extends DataProviderMeta {
  symbol: string;
  price: number;
  change: number;
  change_percent: number;
  volume: number;
  timestamp: string;
  bid?: number | null;
  ask?: number | null;
  currency: string;
}

export interface SymbolProfile {
  symbol: string;
  name: string;
  market: string;
  sector: string;
  currency: string;
  is_active: boolean;
  provider: string;
}

export interface ProviderStatus {
  provider: string;
  real_provider?: string | null;
  adapter?: string | null;
  configured: boolean;
  fallback_active: boolean;
  is_delayed: boolean;
  delay_minutes: number;
  market_timezone: string;
  details?: Record<string, unknown>;
}
