"use client";

import React from "react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Activity, ArrowRight, BarChart3, Clock3, Eye, Gauge, Sparkles, TrendingDown, TrendingUp } from "@/components/icons";
import { ApiError, Change, DataSourceNotice, Disclaimer, SignalBadge, StockLink } from "@/components/ui";
import { api } from "@/lib/api";
import type { MarketItem, MarketOverview } from "@/lib/types";

const demoItems: MarketItem[] = [
  { symbol: "THYAO", name: "Türk Hava Yolları", sector: "Ulaştırma", price: 291.25, change_percent: 2.48, volume: 4821000, signal: "BUY", confidence: .78, risk: "MEDIUM" },
  { symbol: "ASELS", name: "Aselsan", sector: "Savunma", price: 84.45, change_percent: 1.83, volume: 6290000, signal: "BUY", confidence: .74, risk: "LOW" },
  { symbol: "KCHOL", name: "Koç Holding", sector: "Holding", price: 186.80, change_percent: .94, volume: 3120000, signal: "HOLD", confidence: .61, risk: "MEDIUM" },
  { symbol: "TUPRS", name: "Tüpraş", sector: "Enerji", price: 176.90, change_percent: -.76, volume: 3840000, signal: "HOLD", confidence: .58, risk: "MEDIUM" },
  { symbol: "EREGL", name: "Ereğli Demir Çelik", sector: "Metal", price: 28.72, change_percent: -1.62, volume: 9120000, signal: "SELL", confidence: .71, risk: "HIGH" },
  { symbol: "GARAN", name: "Garanti BBVA", sector: "Bankacılık", price: 128.10, change_percent: -2.13, volume: 7210000, signal: "SELL", confidence: .76, risk: "HIGH" },
];

const fallback: MarketOverview = {
  index: { symbol: "XU100", name: "BIST 100", value: 10873.52, change_percent: 1.24, status: "Pozitif" },
  market_risk: "ORTA", advancers: 67, decliners: 31,
  top_gainers: demoItems.slice(0, 3), top_losers: demoItems.slice(-3).reverse(),
  volume_leaders: [demoItems[4], demoItems[5], demoItems[1]], signals: demoItems,
  updated_at: new Date().toISOString(), data_note: "15 dakika gecikmeli demo veri",
  source: "mock", is_delayed: true,
};

function StockRows({ items }: { items: MarketItem[] }) {
  return (
    <div className="table-wrap">
      <table className="table">
        <thead><tr><th>Hisse</th><th>Fiyat</th><th>Günlük</th><th>Model Sinyali</th><th>Güven</th></tr></thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.symbol}>
              <td><StockLink symbol={item.symbol}><span className="stock-name"><i className="stock-logo">{item.symbol.slice(0, 2)}</i><span><b>{item.symbol}</b><small>{item.name}</small></span></span></StockLink></td>
              <td>₺{item.price.toLocaleString("tr-TR", { minimumFractionDigits: 2 })}</td>
              <td><Change value={item.change_percent} /></td>
              <td><SignalBadge signal={item.signal} /></td>
              <td><span className="confidence"><i style={{ "--confidence": `${item.confidence * 100}%` } as React.CSSProperties} />%{Math.round(item.confidence * 100)}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function MiniChart({ positive }: { positive: boolean }) {
  const points = positive ? "0,21 8,18 16,20 24,11 32,14 40,5 48,8 56,2" : "0,4 8,8 16,6 24,14 32,11 40,19 48,16 56,23";
  return <svg viewBox="0 0 56 24" className={`mini-chart ${positive ? "positive" : "negative"}`}><polyline points={points} /></svg>;
}

export default function DashboardPage() {
  const [data, setData] = useState<MarketOverview>(fallback);
  const [error,setError]=useState("");
  useEffect(() => { api<MarketOverview>("/market/overview").then(setData).catch(reason => {setData(fallback);setError(reason instanceof Error?reason.message:"Piyasa verisi alınamadı")}); }, []);
  return (
    <>
      <div className="page-heading">
        <div><h1>Piyasa Genel Bakış</h1><p>Borsa İstanbul&apos;daki son hareketler ve model sinyallerine hızlı bakış.</p></div>
        <div className="heading-actions"><span className="updated"><Clock3 size={13} /> Son güncelleme 10:42 · {data.data_note}</span><button className="btn"><Eye size={14} /> Görünümü düzenle</button></div>
      </div>
      {error&&<ApiError message={error}/>}
      <DataSourceNotice source={data.source} isDelayed={data.is_delayed} updatedAt={data.updated_at}/>

      <section className="metric-grid">
        <div className="card metric-card">
          <div className="metric-label"><span><BarChart3 size={14} /> {data.index.name}</span><span className="badge signal-buy">{data.index.status}</span></div>
          <div className="metric-value">{data.index.value.toLocaleString("tr-TR")} <small><Change value={data.index.change_percent} /></small></div>
          <div className="metric-sub">Önceki kapanışa göre · XU100</div>
        </div>
        <div className="card metric-card">
          <div className="metric-label"><span><Activity size={14} /> Piyasa Genişliği</span></div>
          <div className="metric-value"><span className="positive">{data.advancers}</span><small>yükselen</small></div>
          <div className="breadth"><div className="up" /><div className="down" /></div>
          <div className="metric-sub">{data.decliners} düşen · 2 değişmeyen</div>
        </div>
        <div className="card metric-card">
          <div className="metric-label"><span><Gauge size={14} /> Genel Piyasa Riski</span></div>
          <div className="gauge"><i /></div><div className="gauge-label">{data.market_risk} RİSK</div>
        </div>
        <div className="card metric-card">
          <div className="metric-label"><span><Sparkles size={14} /> Bugünkü Sinyaller</span></div>
          <div className="metric-value"><span className="positive">12</span><small>AL eğilimli</small></div>
          <div className="metric-sub"><span className="negative">5 SAT</span> · 21 TUT sinyali</div>
        </div>
      </section>

      <section className="dashboard-grid">
        <div className="dashboard-left">
          <div className="card">
            <div className="card-header"><h2><Activity size={15} color="var(--green)" /> Öne Çıkan Model Sinyalleri</h2><Link href="/signals">Tüm sinyalleri gör <ArrowRight size={11} /></Link></div>
            <StockRows items={data.signals} />
          </div>
          <div className="card">
            <div className="card-header"><h2><Eye size={15} /> Takip Listem</h2><Link href="/watchlist">Listeyi yönet <ArrowRight size={11} /></Link></div>
            <StockRows items={data.signals.slice(0, 3)} />
          </div>
        </div>
        <div className="dashboard-right">
          <div className="card">
            <div className="card-header"><h2><TrendingUp size={15} color="var(--green)" /> En Çok Yükselenler</h2><button className="text-button">Tümü</button></div>
            {data.top_gainers.slice(0, 4).map(item => <div className="mover" key={item.symbol}><StockLink symbol={item.symbol}><span className="stock-name"><i className="stock-logo">{item.symbol.slice(0,2)}</i><span><b>{item.symbol}</b><small>{item.sector}</small></span></span></StockLink><MiniChart positive /><span className="mover-price">₺{item.price}<br/><Change value={item.change_percent}/></span></div>)}
          </div>
          <div className="card">
            <div className="card-header"><h2><TrendingDown size={15} color="var(--red)" /> En Çok Düşenler</h2><button className="text-button">Tümü</button></div>
            {data.top_losers.slice(0, 4).map(item => <div className="mover" key={item.symbol}><StockLink symbol={item.symbol}><span className="stock-name"><i className="stock-logo">{item.symbol.slice(0,2)}</i><span><b>{item.symbol}</b><small>{item.sector}</small></span></span></StockLink><MiniChart positive={false}/><span className="mover-price">₺{item.price}<br/><Change value={item.change_percent}/></span></div>)}
          </div>
          <div className="card market-comment">
            <div><span className="spark"><Sparkles size={15}/></span><span><h3>Piyasa Yorumu</h3><small>Model özeti · 10:40</small></span></div>
            <p><b>BIST 100 güne pozitif başladı.</b> Bankacılık endeksindeki hacim artışı görünümü desteklerken sanayi tarafında seçici hareket izleniyor. Volatilite nedeniyle risk yönetimi önemini koruyor.</p>
            <Disclaimer compact />
          </div>
        </div>
      </section>
      <Disclaimer />
    </>
  );
}
