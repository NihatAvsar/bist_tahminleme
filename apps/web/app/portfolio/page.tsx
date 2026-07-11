"use client";

import { useEffect, useState } from "react";
import { BriefcaseBusiness, Plus, TrendingUp } from "@/components/icons";
import { ApiError, Change, Disclaimer, SignalBadge, StockLink } from "@/components/ui";
import { api } from "@/lib/api";
import type { Signal } from "@/lib/types";

interface Position {id:number;symbol:string;quantity:number;average_cost:number;current_price:number;current_value:number;profit_loss:number;return_percent:number;weight:number;signal:Signal}
interface Portfolio {total_value:number;total_cost:number;day_change:number;concentration_risk:string;positions:Position[]}
interface PaperAccount {total_equity:number;cash_balance:number;positions_value:number;profit_loss:number}

const fallback:Portfolio={total_value:79528,total_cost:64755,day_change:1038,concentration_risk:"ORTA",positions:[{id:1,symbol:"THYAO",quantity:120,average_cost:267.4,current_price:291.25,current_value:34950,profit_loss:2862,return_percent:8.92,weight:43.9,signal:"BUY"},{id:2,symbol:"ASELS",quantity:250,average_cost:76.25,current_price:84.45,current_value:21112.5,profit_loss:2050,return_percent:10.75,weight:26.5,signal:"BUY"},{id:3,symbol:"TUPRS",quantity:80,average_cost:169.8,current_price:176.9,current_value:14152,profit_loss:568,return_percent:4.18,weight:17.8,signal:"HOLD"}]};

export default function PortfolioPage(){
  const [data,setData]=useState(fallback);
  const [paper,setPaper]=useState<PaperAccount|null>(null);
  const [error,setError]=useState("");
  useEffect(()=>{api<Portfolio>("/portfolio").then(setData).catch(reason=>setError(reason instanceof Error?reason.message:"Portföy verisi alınamadı"));api<PaperAccount>("/paper-trading/account").then(setPaper).catch(()=>{})},[]);
  const totalPnl=data.total_value-data.total_cost;
  const topSymbols=data.positions.slice().sort((a,b)=>b.weight-a.weight).slice(0,3).map(p=>p.symbol).join(", ");
  return <>
    <div className="page-heading"><div><h1>Portföyüm</h1><p>Manuel portföyünüz ile paper trading portföyünü ayrı ayrı izleyin.</p></div><button className="btn btn-primary"><Plus size={14}/> Pozisyon Ekle</button></div>
    {error&&<ApiError message={error}/>}
    <div className="metric-grid">
      <div className="card metric-card"><div className="metric-label"><span><BriefcaseBusiness size={14}/> Manuel Toplam Değer</span></div><div className="metric-value">₺{data.total_value.toLocaleString("tr-TR")}</div><div className="metric-sub">Maliyet ₺{data.total_cost.toLocaleString("tr-TR")}</div></div>
      <div className="card metric-card"><div className="metric-label"><span>Manuel Kâr / Zarar</span></div><div className="metric-value positive">+₺{totalPnl.toLocaleString("tr-TR")}</div><div className="metric-sub">%{(totalPnl/data.total_cost*100).toFixed(2)} toplam getiri</div></div>
      <div className="card metric-card"><div className="metric-label"><span>Sanal Portföy</span></div><div className="metric-value">₺{(paper?.total_equity??100000).toLocaleString("tr-TR")}</div><div className="metric-sub">Paper Trading · gerçek emir yok</div></div>
      <div className="card metric-card"><div className="metric-label"><span>Yoğunlaşma Riski</span></div><div className="metric-value"><span className="badge signal-hold">{data.concentration_risk}</span></div><div className="metric-sub">En büyük pozisyon %{Math.max(...data.positions.map(x=>x.weight))}</div></div>
    </div>
    <div className="content-grid">
      <div className="card"><div className="card-header"><h2><BriefcaseBusiness size={15}/> Manuel Portföy Pozisyonları</h2></div><div className="table-wrap"><table className="table"><thead><tr><th>Hisse</th><th>Lot</th><th>Ort. Maliyet</th><th>Güncel</th><th>Değer</th><th>K/Z</th><th>Ağırlık</th><th>Sinyal</th></tr></thead><tbody>{data.positions.map(p=><tr key={p.id}><td><StockLink symbol={p.symbol}><span className="stock-name"><i className="stock-logo">{p.symbol.slice(0,2)}</i><span><b>{p.symbol}</b><small>Manuel pozisyon</small></span></span></StockLink></td><td>{p.quantity}</td><td>₺{p.average_cost}</td><td>₺{p.current_price}</td><td>₺{p.current_value.toLocaleString("tr-TR")}</td><td><Change value={p.return_percent}/><small style={{display:"block"}}>₺{p.profit_loss}</small></td><td>%{p.weight}</td><td><SignalBadge signal={p.signal}/></td></tr>)}</tbody></table></div></div>
      <div className="section-stack">
        <div className="card"><div className="card-header"><h2><TrendingUp size={15}/> Manuel Portföy Dağılımı</h2></div><div className="panel-body section-stack">{data.positions.map((p,i)=><div key={p.id}><div style={{display:"flex",justifyContent:"space-between",fontSize:10,marginBottom:6}}><b>{p.symbol}</b><span>%{p.weight}</span></div><div style={{height:7,borderRadius:4,background:"#1a2630",overflow:"hidden"}}><i style={{display:"block",height:"100%",width:`${p.weight}%`,background:["var(--green)","var(--blue)","var(--amber)"][i%3]}}/></div></div>)}</div></div>
        <div className="card market-comment"><div><span className="spark"><TrendingUp size={15}/></span><span><h3>Sanal Portföy Ayrımı</h3><small>Manual Portfolio ≠ Paper Trading Portfolio</small></span></div><p>Manual Portfolio, sizin elle girdiğiniz gerçek portföy takibidir. Paper Trading Portfolio ise yalnızca uygulamada oluşturulan sanal işlemlerden oluşur.</p><div className="stats-row" style={{marginTop:12}}><div className="stat"><span>Sanal nakit</span><b>₺{(paper?.cash_balance??100000).toLocaleString("tr-TR")}</b></div><div className="stat"><span>Sanal pozisyon</span><b>₺{(paper?.positions_value??0).toLocaleString("tr-TR")}</b></div><div className="stat"><span>Sanal K/Z</span><b className={(paper?.profit_loss??0)>=0?"positive":"negative"}>₺{paper?.profit_loss??0}</b></div></div><a className="btn" href="/paper-trading" style={{marginTop:12}}>Sanal portföye git</a></div>
        <div className="card"><div className="card-header"><h2>Risk Dağılımı</h2></div><div className="panel-body reason-list"><div className="reason">En yüksek ağırlıklı hisseler: {topSymbols}</div><div className="reason">Sektör dağılımı, yoğunlaşma ve sinyal uyumsuzlukları demo portföy üzerinden izlenir.</div><div className="reason">Sinyal uyumsuzlukları: SELL sinyalli manuel pozisyonlar ayrıca incelenmelidir.</div></div></div>
      </div>
    </div>
    <Disclaimer/>
  </>;
}
