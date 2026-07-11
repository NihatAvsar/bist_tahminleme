"use client";

import React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Activity, ArrowLeft, BarChart3, Check, Clock3, Newspaper, Star, Target, TrendingUp, Zap } from "@/components/icons";
import { ApiError, Change, DataSourceNotice, Disclaimer, SignalSummaryCard } from "@/components/ui";
import { api } from "@/lib/api";
import type { Risk, Signal } from "@/lib/types";

interface Candle { time:string; open:number; high:number; low:number; close:number; volume:number }
interface Indicator { rsi14:number|null; macd_histogram:number|null; sma20:number|null; sma50:number|null; atr14:number|null; volume_ratio:number|null; volatility_score:number|null }
interface Detail {
  symbol:string; name:string; sector:string; price:number; change_percent:number; volume:number;
  source:string;is_delayed:boolean;timestamp:string;data_source?:{source:string;is_delayed:boolean;updated_at:string;warning?:string};
  financials:Record<string,number>; levels:{support:number;resistance:number;supports?:Array<{price:number;strength:string;touch_count:number;distance_percent:number}>;resistances?:Array<{price:number;strength:string;touch_count:number;distance_percent:number}>};
  signal:{signal:Signal;confidence:number;risk:Risk;reasons:string[];warnings?:string[];risk_factors:string[];invalidations:string[];support:number|null;resistance:number|null;rule_score?:number;ml_score?:number;risk_penalty?:number;final_score?:number;market_regime?:string;data_quality_score?:number};
}

interface TimeframeSignal {
  timeframe:"1H"|"1D"|"1W"; signal:Signal; confidence:number; risk:Risk;
  final_score:number; data_timestamp:string; is_delayed:boolean; warnings:string[];
}

interface TimeframeError { timeframe:"1H"|"1D"|"1W"; message:string }

function PriceChart({rows}:{rows:Candle[]}) {
  const values=rows.map(r=>r.close); const min=Math.min(...values); const max=Math.max(...values); const span=max-min||1;
  const maxVolume=Math.max(...rows.map(r=>r.volume),1);
  const points=values.map((v,i)=>`${i/(values.length-1)*900},${165-(v-min)/span*135}`).join(" ");
  const barWidth=Math.max(1,850/rows.length);
  return <div className="chart-box"><svg viewBox="0 0 900 240" preserveAspectRatio="none"><defs><linearGradient id="areaGradient" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#21d998" stopOpacity=".22"/><stop offset="1" stopColor="#21d998" stopOpacity="0"/></linearGradient></defs><g className="chart-grid">{[30,75,120,165,225].map(y=><line key={y} x1="0" y1={y} x2="900" y2={y}/>)}</g><polygon className="chart-area" points={`0,165 ${points} 900,165`}/><polyline className="chart-line" points={points}/><g className="volume-bars">{rows.map((row,i)=><rect key={`${row.time}-${i}`} x={i/(rows.length-1)*900-barWidth/2} y={230-row.volume/maxVolume*45} width={barWidth} height={row.volume/maxVolume*45}/>)}</g><text x="0" y="190" className="chart-label">HACİM</text></svg></div>;
}

export default function StockDetailPage() {
  const {symbol}=useParams<{symbol:string}>(); const upper=symbol.toUpperCase();
  const [detail,setDetail]=useState<Detail|null>(null);
  const [rows,setRows]=useState<Candle[]>([]);
  const [indicator,setIndicator]=useState<Indicator>({rsi14:null,macd_histogram:null,sma20:null,sma50:null,atr14:null,volume_ratio:null,volatility_score:null});
  const [history,setHistory]=useState<Array<{created_at:string;signal:Signal;confidence:number;final_score:number;risk:Risk}>>([]);
  const [timeframeSignals,setTimeframeSignals]=useState<TimeframeSignal[]>([]);
  const [timeframeErrors,setTimeframeErrors]=useState<TimeframeError[]>([]);
  const [error,setError]=useState("");
  useEffect(()=>{let active=true;async function load(){setError("");try{const [nextDetail,nextRows,nextIndicators]=await Promise.all([api<Detail>(`/stocks/${upper}`),api<{data:Array<{timestamp:string;open:number;high:number;low:number;close:number;volume:number}>}>(`/stocks/${upper}/ohlcv?limit=120`),api<Indicator[]>(`/stocks/${upper}/indicators?limit=1`)]);if(!active)return;setDetail(nextDetail);setRows(nextRows.data.map(row=>({...row,time:row.timestamp})));if(nextIndicators[0])setIndicator(nextIndicators[0]);const signalHistory=await api<typeof history>(`/signals/history?symbol=${upper}&limit=8`);if(active)setHistory(signalHistory)}catch(reason){if(active)setError(reason instanceof Error?reason.message:"Hisse verisi alınamadı")}}load();return()=>{active=false}},[upper]);
  useEffect(()=>{let active=true;api<{signals:TimeframeSignal[];errors:TimeframeError[]}>(`/stocks/${upper}/signals/timeframes`).then(result=>{if(active){setTimeframeSignals(result.signals);setTimeframeErrors(result.errors)}}).catch(()=>{if(active){setTimeframeSignals([]);setTimeframeErrors([{timeframe:"1H",message:"Zaman dilimi verisi alınamadı."}])}});return()=>{active=false}},[upper]);
  if(!detail)return <>
    <Link href="/stocks" className="updated"><ArrowLeft size={13}/> Hisselere dön</Link>
    <div className="card panel-body" style={{textAlign:"center",padding:40}}>{error?<ApiError message={error}/>:<><Activity size={24} className="spin"/><p style={{marginTop:12,color:"var(--muted)"}}>Gerçek veriler yükleniyor…</p></>}</div>
  </>;
  const hourlySignal=timeframeSignals.find(item=>item.timeframe==="1H");
  return <>
    <Link href="/stocks" className="updated"><ArrowLeft size={13}/> Hisselere dön</Link>
    <div className="page-heading" style={{marginTop:14}}>
      <div className="stock-name"><i className="stock-logo" style={{height:44,width:44,fontSize:12}}>{upper.slice(0,2)}</i><span><h1 style={{marginBottom:3}}>{upper} <small style={{fontSize:12,color:"var(--muted)",fontWeight:500}}>· {detail.name}</small></h1><p>{detail.sector} · Borsa İstanbul · TRY</p></span></div>
      <div className="heading-actions"><button className="btn"><Star size={14}/> Takibe al</button><a className="btn" href={`/paper-trading?symbol=${upper}&side=${detail.signal.signal==="SELL"?"SELL":"BUY"}`}>Sanal emir oluştur</a><a className="btn" href={`/alerts?symbol=${upper}&type=PRICE_ABOVE`}><Zap size={14}/> Fiyat alarmı kur</a></div>
    </div>
    {hourlySignal&&<div className="card panel-body" style={{marginBottom:14,display:"flex",justifyContent:"space-between",alignItems:"center",gap:16}}><div><small style={{color:"var(--muted)"}}>SAATLİK MODEL SİNYALİ</small><div style={{marginTop:4,fontSize:18,fontWeight:700}} className={hourlySignal.signal==="BUY"?"positive":hourlySignal.signal==="SELL"?"negative":""}>{hourlySignal.signal==="BUY"?"AL":hourlySignal.signal==="SELL"?"SAT":"TUT"}</div></div><div style={{textAlign:"right"}}><small style={{color:"var(--muted)"}}>Güven · Risk</small><div style={{marginTop:4}}>%{Math.round(hourlySignal.confidence*100)} · {hourlySignal.risk}</div></div></div>}
    {error&&<ApiError message={error}/>}
    <DataSourceNotice source={detail.data_source?.source??detail.source} isDelayed={detail.data_source?.is_delayed??detail.is_delayed} updatedAt={detail.data_source?.updated_at??detail.timestamp}/>
    <div className="stats-row" style={{marginBottom:14}}>
      <div className="stat"><span>Son fiyat</span><b>₺{detail.price.toFixed(2)}</b><div><Change value={detail.change_percent}/></div></div>
      <div className="stat"><span>Günlük hacim</span><b>{(detail.volume/1e6).toFixed(2)} Mn</b><div className="metric-sub">Ortalamaya göre +%32</div></div>
      <div className="stat"><span>Destek</span><b>₺{detail.levels.support.toFixed(2)}</b><div className="metric-sub">20 günlük dip</div></div>
      <div className="stat"><span>Direnç</span><b>₺{detail.levels.resistance.toFixed(2)}</b><div className="metric-sub">20 günlük tepe</div></div>
    </div>
    <div className="content-grid">
      <div className="section-stack">
        <div className="card"><div className="card-header"><h2><BarChart3 size={15}/> Fiyat Grafiği</h2><div className="heading-actions"><button className="tab">1A</button><button className="tab active">3A</button><button className="tab">1Y</button></div></div><PriceChart rows={rows}/></div>
        <div className="card">
          <div className="card-header"><h2><Activity size={15}/> Teknik Göstergeler</h2><span className="updated"><Clock3 size={12}/> Günlük</span></div>
          <div className="stats-row panel-body">
            {[["RSI (14)",indicator.rsi14==null?"—":indicator.rsi14.toFixed(1),"Nötr"],["MACD Hist.",indicator.macd_histogram==null?"—":indicator.macd_histogram.toFixed(2),"Pozitif"],["SMA 20",indicator.sma20==null?"—":`₺${indicator.sma20.toFixed(2)}`,"Üzerinde"],["SMA 50",indicator.sma50==null?"—":`₺${indicator.sma50.toFixed(2)}`,"Üzerinde"],["ATR (14)",indicator.atr14==null?"—":indicator.atr14.toFixed(2),"Orta"],["Hacim Oranı",indicator.volume_ratio==null?"—":`${indicator.volume_ratio.toFixed(2)}x`,"Artan"],["Volatilite",indicator.volatility_score==null?"—":`%${indicator.volatility_score.toFixed(0)}`,"Orta"],["Momentum","Pozitif","+%4,8"]].map(([label,value,state])=><div className="stat" key={label}><span>{label}</span><b>{value}</b><div className="positive" style={{fontSize:9}}>{value==="—"?"Yetersiz veri":state}</div></div>)}
          </div>
        </div>
        <div className="card"><div className="card-header"><h2><Newspaper size={15}/> Şirket Görünümü</h2></div><div className="stats-row panel-body">{Object.entries(detail.financials).map(([key,val])=><div className="stat" key={key}><span>{{market_cap_billion:"Piyasa Değeri (Mr ₺)",pe_ratio:"F/K",pb_ratio:"PD/DD",dividend_yield:"Temettü Verimi"}[key]??key}</span><b>{val}{key==="dividend_yield"?"%":""}</b></div>)}</div></div>
      </div>
      <div className="section-stack">
        <SignalSummaryCard signal={detail.signal.signal} confidence={detail.signal.confidence} risk={detail.signal.risk}/>
        <div className="card"><div className="card-header"><h2><Clock3 size={15}/> Çoklu Zaman Dilimi Sinyalleri</h2><span className="updated">Teknik model</span></div><div className="stats-row panel-body">{timeframeSignals.length?timeframeSignals.map(item=><div className="stat" key={item.timeframe}><span>{item.timeframe === "1H" ? "Saatlik" : item.timeframe === "1D" ? "Günlük" : "Haftalık"}</span><b className={item.signal === "BUY" ? "positive" : item.signal === "SELL" ? "negative" : ""}>{item.signal === "BUY" ? "AL" : item.signal === "SELL" ? "SAT" : "TUT"}</b><div className="metric-sub">Güven %{Math.round(item.confidence * 100)} · {item.risk}</div></div>):<div className="empty-state"><p>{timeframeErrors[0]?.message ?? "Zaman dilimi sinyalleri yükleniyor…"}</p></div>}</div>{timeframeErrors.length>0&&<div className="panel-body"><small style={{color:"var(--muted)"}}>{timeframeErrors.map(item=>`${item.timeframe}: ${item.message}`).join(" · ")}</small></div>}</div>
        <div className="card"><div className="card-header"><h2><Activity size={15}/> Sinyal Skorları</h2><span className="updated">Rejim: {detail.signal.market_regime??"UNCERTAIN"}</span></div><div className="stats-row panel-body">
          {[["Kural Skoru",detail.signal.rule_score??0],["ML Skoru",detail.signal.ml_score??0],["Risk Cezası",detail.signal.risk_penalty??0],["Final Skor",detail.signal.final_score??0]].map(([label,value])=><div className="stat" key={String(label)}><span>{label}</span><b className={Number(value)>0?"positive":Number(value)<0?"negative":""}>{Number(value).toFixed(1)}</b></div>)}
        </div></div>
        <div className="card"><div className="card-header"><h2><TrendingUp size={15} color="var(--green)"/> Sinyal Nedenleri · Neden bu sinyal geldi?</h2></div><div className="panel-body reason-list">{detail.signal.reasons.map(reason=><div className="reason" key={reason}><Check size={14}/>{reason}</div>)}</div></div>
        <div className="card"><div className="card-header"><h2><Zap size={15}/> Hızlı Alarm Kur</h2></div><div className="panel-body heading-actions" style={{flexWrap:"wrap"}}>{[["PRICE_ABOVE","Fiyat alarmı kur"],["RSI_ABOVE","RSI alarmı kur"],["SIGNAL_CHANGED","Sinyal değişince bildir"],["VOLUME_SPIKE","Hacim artışı bildir"],["SUPPORT_BROKEN","Destek kırılırsa bildir"],["RESISTANCE_BROKEN","Direnç aşılırsa bildir"]].map(([type,label])=><a className="btn" key={type} href={`/alerts?symbol=${upper}&type=${type}`}>{label}</a>)}</div></div>
        <div className="card"><div className="card-header"><h2><Activity size={15} color="var(--amber)"/> Risk Değerlendirmesi</h2></div><div className="panel-body reason-list">{detail.signal.risk_factors.map(reason=><div className="reason risk-reason" key={reason}><Activity size={14}/>{reason}</div>)}</div></div>
        <div className="card"><div className="card-header"><h2><Target size={15} color="var(--amber)"/> Geçersizleşme Koşulları</h2></div><div className="panel-body reason-list">{detail.signal.invalidations.map(reason=><div className="reason risk-reason" key={reason}><Target size={14}/>{reason}</div>)}</div></div>
        <div className="card"><div className="card-header"><h2><Target size={15}/> Destek / Direnç Seviyeleri</h2></div><div className="panel-body reason-list">
          {(detail.levels.supports??[]).map(level=><div className="reason" key={`s-${level.price}`}><Check size={14}/><b>Destek ₺{level.price}</b><span style={{marginLeft:"auto"}}>{level.strength} · {level.touch_count} temas · %{level.distance_percent}</span></div>)}
          {(detail.levels.resistances??[]).map(level=><div className="reason risk-reason" key={`r-${level.price}`}><Target size={14}/><b>Direnç ₺{level.price}</b><span style={{marginLeft:"auto"}}>{level.strength} · {level.touch_count} temas · +%{level.distance_percent}</span></div>)}
        </div></div>
        <div className="card"><div className="card-header"><h2><Clock3 size={15}/> Geçmiş Sinyaller</h2><span className="updated">{history.length} kayıt</span></div>{history.length?<div className="table-wrap"><table className="table"><thead><tr><th>Tarih</th><th>Sinyal</th><th>Güven</th><th>Final Skor</th><th>Risk</th></tr></thead><tbody>{history.map((item,index)=><tr key={`${item.created_at}-${index}`}><td>{new Date(item.created_at).toLocaleString("tr-TR")}</td><td>{item.signal}</td><td>%{Math.round(item.confidence*100)}</td><td>{item.final_score}</td><td>{item.risk}</td></tr>)}</tbody></table></div>:<div className="empty-state"><b>Henüz geçmiş sinyal yok</b><p>Yeni sinyaller üretildikçe burada saklanacak.</p></div>}</div>
        <div className="card market-comment"><div><span className="spark"><BarChart3 size={15}/></span><span><h3>Mini Backtest Özeti</h3><small>Profesyonel test ekranı</small></span></div><p>Bu sinyali geçmiş veride komisyon, slippage ve risk kurallarıyla ölçmek veya portföydeki olası etkisini sanal işlem modunda görmek için aşağıdaki aksiyonları kullanın.</p><div className="heading-actions" style={{marginTop:12}}><Link className="btn" href={`/backtest?symbol=${upper}`}>Backtest sonucu gör</Link><Link className="btn" href={`/paper-trading?symbol=${upper}&side=${detail.signal.signal==="SELL"?"SELL":"BUY"}`}>Sanal emir oluştur</Link></div><small style={{display:"block",marginTop:10,color:"var(--muted)"}}>Risk analizi: {detail.signal.risk} · Portföyde varsa etkisi paper trading ekranında simüle edilir.</small></div>
      </div>
    </div>
    <Disclaimer/>
  </>;
}
