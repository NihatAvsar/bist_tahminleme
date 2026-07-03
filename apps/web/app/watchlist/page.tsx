"use client";

import { useEffect, useState } from "react";
import { Bell, Plus, Star, X } from "@/components/icons";
import { ApiError, Change, SignalBadge, StockLink } from "@/components/ui";
import { api } from "@/lib/api";
import type { Signal } from "@/lib/types";

interface Item {symbol:string;note:string;favorite:boolean;price:number;change_percent:number;volume:number;model_signal:Signal}
const fallback:Item[]=[{symbol:"THYAO",note:"Hacim ve trend takibi",favorite:true,price:291.25,change_percent:2.48,volume:4820000,model_signal:"BUY"},{symbol:"ASELS",note:"KAP duyurularını izle",favorite:true,price:84.45,change_percent:1.83,volume:6290000,model_signal:"BUY"},{symbol:"TUPRS",note:"Temettü dönemi",favorite:false,price:176.9,change_percent:-.76,volume:3840000,model_signal:"HOLD"}];

export default function WatchlistPage(){
  const [items,setItems]=useState(fallback); const [symbol,setSymbol]=useState("KCHOL");
  const [error,setError]=useState("");
  useEffect(()=>{api<Item[]>("/watchlist").then(setItems).catch(reason=>setError(reason instanceof Error?reason.message:"Takip listesi alınamadı"))},[]);
  async function add(){setError("");try{await api("/watchlist",{method:"POST",body:JSON.stringify({symbol,note:"Yeni takip",favorite:false})});setItems(await api<Item[]>("/watchlist"))}catch(reason){setError(reason instanceof Error?reason.message:"Hisse eklenemedi")}}
  async function remove(value:string){const previous=items;setItems(items.filter(x=>x.symbol!==value));setError("");try{await api(`/watchlist/${value}`,{method:"DELETE"})}catch(reason){setItems(previous);setError(reason instanceof Error?reason.message:"Hisse silinemedi")}}
  return <>
    <div className="page-heading"><div><h1>Takip Listesi</h1><p>İlgilendiğiniz hisseleri, notları ve uygulama içi alarmları tek yerde izleyin.</p></div><div className="heading-actions"><select className="input" value={symbol} onChange={e=>setSymbol(e.target.value)}>{["KCHOL","EREGL","BIMAS","SISE","GARAN","AKBNK","ISCTR"].map(x=><option key={x}>{x}</option>)}</select><button className="btn btn-primary" onClick={add}><Plus size={14}/> Ekle</button></div></div>
    {error&&<ApiError message={error}/>}
    <div className="card"><div className="card-header"><h2><Star size={15} color="var(--amber)"/> İzlenen Hisseler</h2><span className="updated">{items.length} sembol</span></div><div className="table-wrap"><table className="table"><thead><tr><th>Hisse</th><th>Not</th><th>Fiyat</th><th>Değişim</th><th>Hacim</th><th>Sinyal</th><th></th></tr></thead><tbody>{items.map(item=><tr key={item.symbol}><td><StockLink symbol={item.symbol}><span className="stock-name"><i className="stock-logo">{item.symbol.slice(0,2)}</i><span><b>{item.symbol}</b><small>{item.favorite?"Favori":"Takipte"}</small></span></span></StockLink></td><td>{item.note}</td><td>₺{item.price}</td><td><Change value={item.change_percent}/></td><td>{(item.volume/1e6).toFixed(1)} Mn</td><td><SignalBadge signal={item.model_signal}/></td><td><button className="icon-button" onClick={()=>remove(item.symbol)}><X size={14}/></button></td></tr>)}</tbody></table></div></div>
    <div id="alarms" className="card" style={{marginTop:14}}><div className="card-header"><h2><Bell size={15}/> Aktif Alarmlar</h2><button className="btn"><Plus size={13}/> Alarm Kur</button></div><div className="panel-body reason-list"><div className="reason"><Bell size={14}/> THYAO fiyatı 300,00 ₺ seviyesini geçerse bildir <span className="badge signal-buy" style={{marginLeft:"auto"}}>Aktif</span></div><div className="reason"><Bell size={14}/> ASELS RSI 70 üzerine çıktığında bildir <span className="badge signal-buy" style={{marginLeft:"auto"}}>Aktif</span></div></div></div>
  </>;
}
