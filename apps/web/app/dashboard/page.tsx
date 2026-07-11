"use client";

import React from "react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Activity, ArrowRight, BarChart3, Bell, Clock3, Eye, Gauge, Sparkles, TrendingDown, TrendingUp } from "@/components/icons";
import { ApiError, Change, DataSourceNotice, Disclaimer, SignalBadge, StockLink } from "@/components/ui";
import { api } from "@/lib/api";
import type { MarketItem, MarketOverview } from "@/lib/types";

const fallback: MarketOverview = {
  index: { symbol: "XU100", name: "BIST 100", value: 0, change_percent: 0, status: "Veri yok" },
  market_risk: "YOK", advancers: 0, decliners: 0,
  top_gainers: [], top_losers: [], volume_leaders: [], signals: [],
  updated_at: new Date(0).toISOString(), data_note: "Veri alınamadı",
  source: "external", provider: "unknown", is_delayed: true, delay_minutes: 15,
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
  const [personal,setPersonal]=useState({watchlistCount:0,unread:0,recentAlerts:0,paperEquity:100000});
  const [error,setError]=useState("");
  const updatedAt = new Date(data.updated_at);
  const updatedAtLabel = Number.isNaN(updatedAt.getTime())
    ? "Güncelleme zamanı bilinmiyor"
    : updatedAt.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
  const signalCounts = data.signals.reduce(
    (counts, item) => {
      counts[item.signal] += 1;
      return counts;
    },
    { BUY: 0, SELL: 0, HOLD: 0 },
  );
  useEffect(() => { api<MarketOverview>("/market/overview?refresh=true").then(setData).catch(reason => {setData(fallback);setError(reason instanceof Error?reason.message:"Piyasa verisi alınamadı")});Promise.all([api<any[]>("/watchlist"),api<{unread_count:number}>("/notifications/unread-count"),api<any[]>("/alerts/events"),api<{total_equity:number}>("/paper-trading/account")]).then(([w,n,e,p])=>setPersonal({watchlistCount:w.length,unread:n.unread_count,recentAlerts:e.length,paperEquity:p.total_equity})).catch(()=>{}); }, []);
  return (
    <>
      <div className="page-heading">
        <div><h1>Piyasa Genel Bakış</h1><p>Borsa İstanbul&apos;daki son hareketler ve model sinyallerine hızlı bakış.</p></div>
        <div className="heading-actions"><span className="updated"><Clock3 size={13} /> Son güncelleme {updatedAtLabel} · {data.data_note}</span><button className="btn"><Eye size={14} /> Görünümü düzenle</button></div>
      </div>
      {error&&<ApiError message={error}/>}
      <DataSourceNotice source={data.source} isDelayed={data.is_delayed} updatedAt={data.updated_at}/>

      <section className="metric-grid" style={{marginTop:14}}>
        <div className="card metric-card"><div className="metric-label"><span><Eye size={14}/> WatchlistSignalsWidget</span></div><div className="metric-value">{personal.watchlistCount}</div><div className="metric-sub">Takip listenizdeki hisse</div></div>
        <div className="card metric-card"><div className="metric-label"><span><Bell size={14}/> RecentAlertsWidget</span></div><div className="metric-value">{personal.recentAlerts}</div><div className="metric-sub">{personal.unread} okunmamış bildirim</div></div>
        <div className="card metric-card"><div className="metric-label"><span><Gauge size={14}/> PaperTradingSummaryWidget</span></div><div className="metric-value">₺{personal.paperEquity.toLocaleString("tr-TR")}</div><div className="metric-sub">Sanal portföy özeti</div></div>
        <div className="card metric-card"><div className="metric-label"><span><Sparkles size={14}/> TopSignalsWidget</span></div><div className="metric-value">{data.signals.length}</div><div className="metric-sub">En güçlü model sinyalleri</div></div>
      </section>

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
          <div className="metric-value"><span className="positive">{signalCounts.BUY}</span><small>AL eğilimli</small></div>
          <div className="metric-sub"><span className="negative">{signalCounts.SELL} SAT</span> · {signalCounts.HOLD} TUT sinyali</div>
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
            <p><b>{data.index.name}</b> için görünüm, bağlı veri sağlayıcıdan gelen son piyasa özeti ve model sinyallerine göre güncellenir. Veri alınamadığında yorum üretilmez.</p>
            <Disclaimer compact />
          </div>
        </div>
      </section>
      <Disclaimer />
    </>
  );
}
