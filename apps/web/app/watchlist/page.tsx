"use client";

import { useEffect, useState } from "react";
import { Bell, Plus, Star, X } from "@/components/icons";
import { ApiError, Change, SignalBadge, StockLink } from "@/components/ui";
import { api } from "@/lib/api";
import type { Signal } from "@/lib/types";

interface Item {symbol:string;note:string;favorite:boolean;price:number;change_percent:number;volume:number;model_signal:Signal;risk?:string}
interface Alert {id:number;symbol:string;is_active:boolean}

export default function WatchlistPage(){
  const [items,setItems]=useState<Item[]>([]),[alerts,setAlerts]=useState<Alert[]>([]),[symbol,setSymbol]=useState("KCHOL"),[error,setError]=useState("");
  async function refresh(){
    const [watchlistResult,alertsResult]=await Promise.allSettled([api<Item[]>("/watchlist?refresh=true"),api<Alert[]>("/alerts")]);
    if(watchlistResult.status==="rejected"){
      setError(watchlistResult.reason instanceof Error?watchlistResult.reason.message:"Takip listesi alınamadı");
      return;
    }
    setItems(watchlistResult.value);
    setError("");
    setAlerts(alertsResult.status==="fulfilled"?alertsResult.value:[]);
  }
  useEffect(()=>{refresh()},[]);
  async function add(){setError("");try{await api("/watchlist",{method:"POST",body:JSON.stringify({symbol,note:"Yeni takip",favorite:false})});await refresh()}catch(reason){setError(reason instanceof Error?reason.message:"Hisse eklenemedi")}}
  async function remove(value:string){const previous=items;setItems(items.filter(x=>x.symbol!==value));setError("");try{await api(`/watchlist/${value}`,{method:"DELETE"})}catch(reason){setItems(previous);setError(reason instanceof Error?reason.message:"Hisse silinemedi")}}
  return <>
    <div className="page-heading"><div><h1>Takip Listesi</h1><p>İlgilendiğiniz hisseleri, son sinyalleri, riskleri ve alarmları tek yerde izleyin.</p></div><div className="heading-actions"><select className="input" value={symbol} onChange={e=>setSymbol(e.target.value)}>{["KCHOL","EREGL","BIMAS","SISE","GARAN","AKBNK","ISCTR"].map(x=><option key={x}>{x}</option>)}</select><button className="btn btn-primary" onClick={add}><Plus size={14}/> Ekle</button></div></div>
    {error&&<ApiError message={error}/>}
    <div className="card"><div className="card-header"><h2><Star size={15} color="var(--amber)"/> İzlenen Hisseler</h2><span className="updated">{items.length} sembol</span></div><div className="table-wrap"><table className="table"><thead><tr><th>Hisse</th><th>Not</th><th>Fiyat</th><th>Değişim</th><th>Hacim</th><th>Sinyal</th><th>Alarm</th><th></th></tr></thead><tbody>{items.length?items.map(item=><tr key={item.symbol}><td><StockLink symbol={item.symbol}><span className="stock-name"><i className="stock-logo">{item.symbol.slice(0,2)}</i><span><b>{item.symbol}</b><small>{item.favorite?"Favori":"Takipte"}</small></span></span></StockLink></td><td>{item.note}</td><td>₺{item.price}</td><td><Change value={item.change_percent}/></td><td>{(item.volume/1e6).toFixed(1)} Mn</td><td><SignalBadge signal={item.model_signal}/></td><td>{alerts.filter(a=>a.symbol===item.symbol&&a.is_active).length} aktif · <a href={`/alerts?symbol=${item.symbol}&type=SIGNAL_CHANGED`}>Alarm ekle</a></td><td><button className="icon-button" onClick={()=>remove(item.symbol)}><X size={14}/></button></td></tr>):<tr><td colSpan={8} style={{textAlign:"center",padding:32,color:"var(--muted)"}}>Takip listenizde henüz hisse yok.</td></tr>}</tbody></table></div></div>
    <div id="alarms" className="card" style={{marginTop:14}}><div className="card-header"><h2><Bell size={15}/> Aktif Alarmlar</h2><a className="btn" href="/alerts"><Plus size={13}/> Alarm Kur</a></div><div className="panel-body reason-list">{alerts.filter(a=>a.is_active).length?alerts.filter(a=>a.is_active).map(a=><div className="reason" key={a.id}><Bell size={14}/> {a.symbol} alarmı aktif <span className="badge signal-buy" style={{marginLeft:"auto"}}>Aktif</span></div>):<div className="empty-state"><b>Henüz alarm yok</b><p>Takip listenizdeki hisseler için alarm kurabilirsiniz.</p></div>}</div></div>
  </>;
}
