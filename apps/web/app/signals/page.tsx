"use client";

import { useEffect, useMemo, useState } from "react";
import { Activity, Check, ListFilter, Search, Sparkles } from "@/components/icons";
import { ApiError, Change, DataSourceNotice, Disclaimer, RiskBadge, SignalBadge, StockLink } from "@/components/ui";
import { api } from "@/lib/api";
import type { DataProviderMeta, MarketItem } from "@/lib/types";

type SignalItem=MarketItem & Partial<DataProviderMeta> & {reasons:string[];warnings?:string[];final_score?:number;rule_score?:number;ml_score?:number;timestamp?:string};

export default function SignalsPage() {
  const [signals,setSignals]=useState<SignalItem[]>([]);
  const [loading,setLoading]=useState(true);
  const [filter,setFilter]=useState("ALL");
  const [query,setQuery]=useState("");
  const [sector,setSector]=useState("ALL");
  const [minConfidence,setMinConfidence]=useState(.5);
  const [error,setError]=useState("");
  useEffect(()=>{setLoading(true);api<typeof signals>("/signals/latest").then(data=>{setSignals(data);setLoading(false)}).catch(reason=>{setError(reason instanceof Error?reason.message:"Sinyaller alınamadı");setLoading(false)})},[]);
  const sectors=useMemo(()=>Array.from(new Set(signals.map(item=>item.sector))).sort(),[signals]);
  const visible=signals.filter(item=>
    (filter==="ALL"||item.signal===filter||(filter==="HIGH_RISK"&&item.risk==="HIGH"))&&
    (sector==="ALL"||item.sector===sector)&&item.confidence>=minConfidence&&
    `${item.symbol} ${item.name}`.toLowerCase().includes(query.toLowerCase())
  );
  return <>
    <div className="page-heading"><div><h1>Model Sinyalleri</h1><p>Teknik kurallar, açıklanabilir model ve risk filtresinin birleşik sonuçları.</p></div><button className="btn"><ListFilter size={14}/> Gelişmiş filtre</button></div>
    {error&&<ApiError message={error}/>}
    <DataSourceNotice
      source={signals[0]?.source || "external"}
      isDelayed={signals[0]?.is_delayed ?? true}
      updatedAt={signals[0]?.timestamp || new Date().toISOString()}
      provider={signals[0]?.provider}
      delayMinutes={signals[0]?.delay_minutes}
    />
    <div className="tab-row card" style={{marginBottom:14}}>
      {[["ALL","Tümü"],["BUY","Güçlü BUY"],["SELL","Güçlü SELL"],["HOLD","HOLD"],["HIGH_RISK","Yüksek Risk"]].map(([key,label])=><button key={key} onClick={()=>setFilter(key)} className={`tab ${filter===key?"active":""}`}>{label}</button>)}
    </div>
    <div className="card panel-body" style={{marginBottom:14}}><div className="form-grid">
      <label className="search" style={{width:"100%"}}><Search size={15}/><input value={query} onChange={event=>setQuery(event.target.value)} placeholder="Sembol veya şirket ara"/></label>
      <select className="input" value={sector} onChange={event=>setSector(event.target.value)}><option value="ALL">Tüm sektörler</option>{sectors.map(value=><option key={value}>{value}</option>)}</select>
      <div className="field"><label>Minimum güven: %{Math.round(minConfidence*100)}</label><input type="range" min=".5" max=".9" step=".05" value={minConfidence} onChange={event=>setMinConfidence(+event.target.value)}/></div>
      <div className="stats-row" style={{gridTemplateColumns:"repeat(3,1fr)"}}><div className="stat"><span>BUY</span><b className="positive">{signals.filter(x=>x.signal==="BUY").length}</b></div><div className="stat"><span>SELL</span><b className="negative">{signals.filter(x=>x.signal==="SELL").length}</b></div><div className="stat"><span>HOLD</span><b>{signals.filter(x=>x.signal==="HOLD").length}</b></div></div>
    </div></div>
    <div className="section-stack">
      {loading?<div className="card panel-body" style={{textAlign:"center",padding:40}}><Activity size={24} className="spin"/><p style={{marginTop:12,color:"var(--muted)"}}>Sinyaller hesaplanıyor… Bu işlem ilk seferde 30 saniye sürebilir.</p></div>:
      visible.length===0?<div className="card panel-body" style={{textAlign:"center",padding:40}}><p style={{color:"var(--muted)"}}>Filtrelere uygun sinyal bulunamadı.</p></div>:
      visible.map(item=><div className="card panel-body" key={item.symbol}>
        <div style={{display:"grid",gridTemplateColumns:"minmax(180px,.7fr) 1fr auto",gap:25,alignItems:"center"}}>
          <StockLink symbol={item.symbol}><span className="stock-name"><i className="stock-logo" style={{height:38,width:38}}>{item.symbol.slice(0,2)}</i><span><b style={{fontSize:14}}>{item.symbol}</b><small>{item.name} · {item.sector}</small></span></span></StockLink>
          <div className="reason-list">{(item.reasons??["Teknik göstergeler birlikte değerlendirildi","Risk filtresi sonucu doğruladı"]).slice(0,2).map(reason=><div className="reason" key={reason}><Check size={14}/>{reason}</div>)}</div>
          <div style={{textAlign:"right"}}><div style={{marginBottom:8}}><SignalBadge signal={item.signal}/> <RiskBadge risk={item.risk}/></div><b>₺{item.price.toFixed(2)}</b> <Change value={item.change_percent}/><small style={{display:"block",color:"var(--muted)",marginTop:6}}>Güven %{Math.round(item.confidence*100)} · Skor {item.final_score??"—"}</small><div className="heading-actions" style={{justifyContent:"flex-end",marginTop:10,flexWrap:"wrap"}}><a className="btn" href={`/paper-trading?symbol=${item.symbol}&side=${item.signal==="SELL"?"SELL":"BUY"}`}>Sanal emir oluştur</a><a className="btn" href={`/backtest?symbol=${item.symbol}`}>Backtest sonucu gör</a><a className="btn" href={`/alerts?symbol=${item.symbol}&type=SIGNAL_CHANGED`}>Sinyal değişince bildir</a><a className="btn" href={`/alerts?symbol=${item.symbol}&type=HIGH_RISK_SIGNAL`}>Risk HIGH olursa bildir</a></div><small style={{display:"block",color:"var(--muted)",marginTop:6}}>Risk analizi: {item.risk} · Portföy etkisi paper trading ekranında simüle edilir.</small></div>
        </div>
      </div>)}
    </div>
    <div className="card market-comment" style={{marginTop:14}}><div><span className="spark"><Sparkles size={15}/></span><span><h3>Sinyaller nasıl okunmalı?</h3><small>Karar desteği, karar değil</small></span></div><p>Sinyal etiketi modelin mevcut teknik verilere göre eğilimini gösterir. Tek başına alım-satım kararı değildir; güven skoru, risk seviyesi ve geçersizleşme koşullarıyla birlikte değerlendirilmelidir.</p></div>
    <Disclaimer/>
  </>;
}
