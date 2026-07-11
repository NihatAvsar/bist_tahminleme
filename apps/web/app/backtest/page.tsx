"use client";

import { useEffect, useState } from "react";
import { Activity, AlertTriangle, BarChart3, Play, TrendingUp } from "@/components/icons";
import { Disclaimer, DataSourceNotice } from "@/components/ui";
import { BacktestResultSummary, type BacktestResult as Result } from "@/components/BacktestResultSummary";
import { api } from "@/lib/api";
import type { SymbolProfile } from "@/lib/types";

interface Comparison {
  results:Result[]; best_performance:string; lowest_drawdown:string; most_stable:string;
}

function EquityChart({data}:{data:Array<{value:number}>}) {
  if(!data.length)return null;
  const values=data.map(x=>x.value),min=Math.min(...values),max=Math.max(...values),span=max-min||1;
  const points=values.map((value,index)=>`${index/(values.length-1)*900},${210-(value-min)/span*170}`).join(" ");
  return <div className="chart-box"><svg viewBox="0 0 900 230" preserveAspectRatio="none"><defs><linearGradient id="areaGradient" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#21d998" stopOpacity=".22"/><stop offset="1" stopColor="#21d998" stopOpacity="0"/></linearGradient></defs><g className="chart-grid">{[40,82,124,166,208].map(y=><line key={y} x1="0" y1={y} x2="900" y2={y}/>)}</g><polygon className="chart-area" points={`0,210 ${points} 900,210`}/><polyline className="chart-line" points={points}/></svg></div>;
}

const strategyLabels:Record<string,string>={
  rule_based:"Kural Tabanlı",ml_based:"ML Tabanlı",hybrid:"Hibrit",buy_and_hold:"Al ve Tut",
};
const fallbackSymbols=["THYAO","ASELS","KCHOL","EREGL","BIMAS","SISE","TUPRS","GARAN","AKBNK","ISCTR"];

export default function BacktestPage(){
  const [providerStatus, setProviderStatus] = useState<any>(null);
  const [symbols,setSymbols]=useState(fallbackSymbols);
  const [form,setForm]=useState({
    symbol:"THYAO",start_date:"",end_date:"",initial_cash:100000,commission_rate:.001,
    slippage_rate:.0005,stop_loss_percent:.06,take_profit_percent:.12,max_position_percent:.5,
    strategy_type:"hybrid",timeframe:"1D",
    data_source:"database_real",
  });
  const [result,setResult]=useState<Result|null>(null);
  const [comparison,setComparison]=useState<Comparison|null>(null);
  const [loading,setLoading]=useState(false);
  const [error,setError]=useState("");
  
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const sym = params.get("symbol");
    if (sym) {
      setForm(prev => ({ ...prev, symbol: sym.toUpperCase() }));
    }
    
    api<any>("/admin/data-provider/status")
      .then(setProviderStatus)
      .catch(() => {});
    api<SymbolProfile[]>("/symbols")
      .then(items=>setSymbols(items.map(item=>item.symbol)))
      .catch(()=>{});
  }, []);

  const payload=()=>({...form,start_date:form.start_date||null,end_date:form.end_date||null});
  async function run(){
    setLoading(true);setError("");setComparison(null);
    try{setResult(await api<Result>("/backtest",{method:"POST",body:JSON.stringify(payload())}))}
    catch(reason){setError(reason instanceof Error?reason.message:"Test çalıştırılamadı")}
    finally{setLoading(false)}
  }
  async function compare(){
    setLoading(true);setError("");
    try{setComparison(await api<Comparison>("/backtest/compare",{method:"POST",body:JSON.stringify({...payload(),strategies:["rule_based","ml_based","hybrid","buy_and_hold"]})}))}
    catch(reason){setError(reason instanceof Error?reason.message:"Stratejiler karşılaştırılamadı")}
    finally{setLoading(false)}
  }
  return <>
    {providerStatus && (
      <DataSourceNotice
        source={providerStatus.provider}
        isDelayed={providerStatus.is_delayed}
        updatedAt={providerStatus.last_successful_request_at || new Date().toISOString()}
        provider={providerStatus.real_provider}
        delayMinutes={providerStatus.delay_minutes}
      />
    )}
    <div className="page-heading"><div><h1>Geriye Dönük Test</h1><p>Stratejileri komisyon, slippage ve risk kurallarıyla geçmiş veride sınayın.</p></div><span className="badge signal-hold">Look-ahead korumalı · Sonraki bar icrası</span></div>
    <div className="content-grid">
      <div className="section-stack">
        <div className="card">
          <div className="card-header"><h2><BarChart3 size={15}/> Test Parametreleri</h2></div>
          <div className="panel-body form-grid">
            <div className="field"><label>Hisse</label><select className="input" value={form.symbol} onChange={e=>setForm({...form,symbol:e.target.value})}>{symbols.map(x=><option key={x}>{x}</option>)}</select></div>
            <div className="field"><label>Strateji</label><select className="input" value={form.strategy_type} onChange={e=>setForm({...form,strategy_type:e.target.value})}>{Object.entries(strategyLabels).map(([value,label])=><option value={value} key={value}>{label}</option>)}</select></div>
            <div className="field"><label>Başlangıç Tarihi (opsiyonel)</label><input className="input" type="date" value={form.start_date} onChange={e=>setForm({...form,start_date:e.target.value})}/></div>
            <div className="field"><label>Bitiş Tarihi (opsiyonel)</label><input className="input" type="date" value={form.end_date} onChange={e=>setForm({...form,end_date:e.target.value})}/></div>
            <div className="field"><label>Başlangıç Sermayesi (₺)</label><input className="input" type="number" value={form.initial_cash} onChange={e=>setForm({...form,initial_cash:+e.target.value})}/></div>
            <div className="field"><label>Timeframe</label><select className="input" value={form.timeframe} onChange={e=>setForm({...form,timeframe:e.target.value})}><option>1D</option></select></div>
            <div className="field"><label>Veri Kaynağı</label><select className="input" value={form.data_source} onChange={e=>setForm({...form,data_source:e.target.value})}><option value="live_provider">Canlı Veri Sağlayıcısı</option><option value="database_real">Doğrulanmış Gerçek Veritabanı</option></select></div>
            <div className="field"><label>Komisyon Oranı</label><input className="input" type="number" step=".0001" value={form.commission_rate} onChange={e=>setForm({...form,commission_rate:+e.target.value})}/></div>
            <div className="field"><label>Slippage Oranı</label><input className="input" type="number" step=".0001" value={form.slippage_rate} onChange={e=>setForm({...form,slippage_rate:+e.target.value})}/></div>
            <div className="field"><label>Stop-loss</label><input className="input" type="number" step=".01" value={form.stop_loss_percent} onChange={e=>setForm({...form,stop_loss_percent:+e.target.value})}/></div>
            <div className="field"><label>Take-profit</label><input className="input" type="number" step=".01" value={form.take_profit_percent} onChange={e=>setForm({...form,take_profit_percent:+e.target.value})}/></div>
            <div className="field"><label>Maksimum Pozisyon</label><select className="input" value={form.max_position_percent} onChange={e=>setForm({...form,max_position_percent:+e.target.value})}><option value=".25">%25</option><option value=".5">%50</option><option value=".75">%75</option><option value="1">%100</option></select></div>
            <div className="heading-actions" style={{alignSelf:"end"}}><button className="btn btn-primary" onClick={run} disabled={loading}><Play size={14}/>{loading?"Hesaplanıyor...":"Backtest Başlat"}</button><button className="btn" onClick={compare} disabled={loading}>4 Stratejiyi Karşılaştır</button></div>
          </div>
        </div>
        {error&&<div className="disclaimer" role="alert" style={{borderColor:"rgba(255,89,100,.3)"}}><AlertTriangle size={16}/>{error}</div>}
        {result&&<>
          {result.missing_data_warnings && result.missing_data_warnings.map((warning: string, i: number) => (
            <div className="disclaimer" role="alert" key={i} style={{borderColor:"rgba(245,158,11,.3)", color:"var(--amber)", marginBottom: 14}}>
              <AlertTriangle size={15}/>
              <span>{warning}</span>
            </div>
          ))}
          <div className="card"><div className="card-header"><h2><TrendingUp size={15} color="var(--green)"/> Sermaye Eğrisi · {strategyLabels[result.strategy_type]}</h2><span className={result.total_return_percent>=0?"positive":"negative"}>%{result.total_return_percent.toFixed(2)}</span></div><EquityChart data={result.equity_curve}/></div>
          {result.warnings.length>0&&<div className="card"><div className="card-header"><h2><AlertTriangle size={15} color="var(--amber)"/> Backtest Uyarıları</h2></div><div className="panel-body reason-list">{result.warnings.map(warning=><div className="reason risk-reason" key={warning}><AlertTriangle size={14}/>{warning}</div>)}</div></div>}
          <div className="card"><div className="card-header"><h2><Activity size={15}/> İşlem Geçmişi</h2><span className="updated">{result.total_trades} kapanan işlem</span></div><div className="table-wrap"><table className="table"><thead><tr><th>Giriş</th><th>Çıkış</th><th>Giriş</th><th>Çıkış</th><th>Lot</th><th>Net K/Z</th><th>Getiri</th><th>Neden</th></tr></thead><tbody>{result.trades.map((trade,index)=><tr key={index}><td>{trade.entry_date}</td><td>{trade.exit_date}</td><td>₺{trade.entry_price}</td><td>₺{trade.exit_price}</td><td>{trade.quantity}</td><td className={trade.net_pnl>=0?"positive":"negative"}>₺{trade.net_pnl}</td><td className={trade.return_percent>=0?"positive":"negative"}>%{trade.return_percent}</td><td>{trade.reason}</td></tr>)}</tbody></table></div></div>
        </>}
        {comparison&&<div className="card"><div className="card-header"><h2>Strateji Karşılaştırması</h2><span className="updated">En iyi: {strategyLabels[comparison.best_performance]}</span></div><div className="table-wrap"><table className="table"><thead><tr><th>Strateji</th><th>Getiri</th><th>Drawdown</th><th>Win Rate</th><th>Profit Factor</th><th>Sharpe-benzeri</th><th>İşlem</th></tr></thead><tbody>{comparison.results.map(item=><tr key={item.strategy_type}><td><b>{strategyLabels[item.strategy_type]}</b></td><td className={item.total_return_percent>=0?"positive":"negative"}>%{item.total_return_percent}</td><td className="negative">%{item.max_drawdown_percent}</td><td>%{(item.win_rate*100).toFixed(1)}</td><td>{item.profit_factor}</td><td>{item.sharpe_like_ratio}</td><td>{item.total_trades}</td></tr>)}</tbody></table></div></div>}
      </div>
      <div className="section-stack">
        <div className="card"><div className="card-header"><h2>Test Sonuçları</h2></div>{result?<BacktestResultSummary result={result}/>:<div className="empty-state"><div>↗</div><b>Henüz test çalıştırılmadı</b><p>Parametreleri belirleyip testi başlattığınızda performans özeti burada görünecek.</p></div>}</div>
        <div className="card market-comment"><div><span className="spark"><AlertTriangle size={15}/></span><span><h3>Bias Koruması</h3><small>Sağlıklı yorumlama</small></span></div><p>Sinyal yalnızca önceki bar kapanışına kadar bilinen veriyle üretilir; işlem sonraki bar açılışında slippage ve komisyonla gerçekleşir. Geçmiş başarı gelecek performansı garanti etmez.</p></div>
      </div>
    </div>
    <Disclaimer/>
  </>;
}
