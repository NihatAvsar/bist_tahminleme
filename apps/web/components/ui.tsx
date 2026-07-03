import React from "react";
import Link from "next/link";
import { ArrowDownRight, ArrowUpRight, ShieldCheck } from "./icons";
import type { Risk, Signal } from "@/lib/types";

export function SignalBadge({ signal }: { signal: Signal }) {
  const label = signal === "BUY" ? "AL Eğilimli" : signal === "SELL" ? "SAT Eğilimli" : "TUT";
  return <span className={`badge signal-${signal.toLowerCase()}`}>{label}</span>;
}

export function RiskBadge({ risk }: { risk: Risk | string }) {
  return <span className={`badge risk-${risk.toLowerCase()}`}>{risk === "LOW" ? "Düşük Risk" : risk === "HIGH" ? "Yüksek Risk" : "Orta Risk"}</span>;
}

export function Change({ value }: { value: number }) {
  const positive = value >= 0;
  return <span className={positive ? "positive" : "negative"}>{positive ? <ArrowUpRight size={15} /> : <ArrowDownRight size={15} />}{positive ? "+" : ""}{value.toFixed(2)}%</span>;
}

export function Disclaimer({ compact = false }: { compact?: boolean }) {
  return (
    <div className={`disclaimer ${compact ? "compact" : ""}`}>
      <ShieldCheck size={17} />
      <span><b>Yatırım Tavsiyesi Değildir.</b> Analizler yalnızca eğitim ve bilgilendirme amaçlıdır.</span>
    </div>
  );
}

export function ApiError({ message }: { message: string }) {
  return (
    <div className="api-error" role="alert">
      <span>!</span>
      <div>
        <b>Canlı API verisine ulaşılamadı</b>
        <p>{message} Ekranda güvenli demo verisi gösteriliyor.</p>
      </div>
    </div>
  );
}

export function DataSourceNotice({
  source,
  isDelayed,
  updatedAt,
}: {
  source: string;
  isDelayed: boolean;
  updatedAt: string;
}) {
  const normalized = source.toLowerCase();
  const label = normalized === "mock" ? "Demo / Mock Data" : normalized === "csv" ? "CSV" : normalized === "mixed" ? "Mock + CSV Import" : "External";
  const isDemo = ["mock", "csv", "mixed", "csv-import"].includes(normalized);
  return (
    <div className="data-source-notice">
      <span className={`source-dot ${isDemo ? "demo" : "external"}`} />
      <span><b>Veri Kaynağı:</b> {label}</span>
      <span>{isDelayed ? "Gecikmeli veri" : "Güncel veri"}</span>
      <span>Son güncelleme: {new Date(updatedAt).toLocaleString("tr-TR")}</span>
      {isDemo && <strong>Bu veriler gerçek piyasa verisi değildir.</strong>}
    </div>
  );
}

export function SignalSummaryCard({
  signal,
  confidence,
  risk,
}: {
  signal: Signal;
  confidence: number;
  risk: Risk;
}) {
  const label = signal === "BUY" ? "AL EĞİLİMLİ" : signal === "SELL" ? "SAT EĞİLİMLİ" : "TUT";
  return (
    <div className="card signal-hero">
      <div className="signal-hero-top">
        <span>
          <small className="metric-sub">MODEL SİNYALİ</small>
          <div className={`signal-word signal-word-${signal.toLowerCase()}`}>{label}</div>
          <SignalBadge signal={signal} /> <RiskBadge risk={risk} />
        </span>
        <div className="score-ring">
          <b>%{Math.round(confidence * 100)}</b>
          <small>GÜVEN</small>
        </div>
      </div>
      <Disclaimer compact />
    </div>
  );
}

export function EmptyState({ title, text }: { title: string; text: string }) {
  return <div className="empty-state"><div>◇</div><b>{title}</b><p>{text}</p></div>;
}

export function StockLink({ symbol, children }: { symbol: string; children: React.ReactNode }) {
  return <Link className="stock-link" href={`/stocks/${symbol}`}>{children}</Link>;
}
