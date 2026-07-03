"use client";

import { useEffect, useState } from "react";
import { Activity, CircleDollarSign, Play, ShieldCheck, WalletCards } from "@/components/icons";
import { ApiError, Disclaimer } from "@/components/ui";
import { api } from "@/lib/api";

interface Account {initial_balance:number;cash_balance:number;positions_value:number;total_equity:number;profit_loss:number;real_trading_enabled:boolean}
interface Order {id:number;symbol:string;side:"BUY"|"SELL";quantity:number;fill_price:number;status:string;created_at:string;environment:string}
interface Position {symbol:string;quantity:number;average_cost:number;current_price:number;market_value:number;profit_loss:number}
const initial:Account={initial_balance:250000,cash_balance:250000,positions_value:0,total_equity:250000,profit_loss:0,real_trading_enabled:false};

export default function PaperTradingPage(){
  const [account,setAccount]=useState(initial),[orders,setOrders]=useState<Order[]>([]),[positions,setPositions]=useState<Position[]>([]);
  const [form,setForm]=useState({symbol:"THYAO",side:"BUY",quantity:10}); const [message,setMessage]=useState(""); const [error,setError]=useState("");
  async function refresh(){try{const [a,o,p]=await Promise.all([api<Account>("/paper-trading/account"),api<Order[]>("/paper-trading/orders"),api<Position[]>("/paper-trading/positions")]);setAccount(a);setOrders(o);setPositions(p);setError("")}catch(reason){setError(reason instanceof Error?reason.message:"Sanal hesap verisi alınamadı")}}
  useEffect(()=>{refresh()},[]);
  async function submit(){setMessage("");try{await api("/paper-trading/orders",{method:"POST",body:JSON.stringify(form)});setMessage("Sanal emir gerçekleşti.");await refresh()}catch(e){setMessage(e instanceof Error?e.message:"Emir reddedildi")}}
  return <>
    <div className="page-heading"><div><h1>Sanal İşlem</h1><p>Gerçek para kullanmadan emir ve pozisyon akışını deneyin.</p></div><span className="badge signal-buy"><ShieldCheck size={11}/> PAPER ortamı · Gerçek işlem kapalı</span></div>
    {error&&<ApiError message={error}/>}
    <div className="metric-grid">
      <div className="card metric-card"><div className="metric-label"><span><WalletCards size={14}/> Toplam Varlık</span></div><div className="metric-value">₺{account.total_equity.toLocaleString("tr-TR")}</div><div className="metric-sub">Başlangıç ₺{account.initial_balance.toLocaleString("tr-TR")}</div></div>
      <div className="card metric-card"><div className="metric-label"><span>Nakit Bakiye</span></div><div className="metric-value">₺{account.cash_balance.toLocaleString("tr-TR")}</div><div className="metric-sub">Kullanılabilir sanal bakiye</div></div>
      <div className="card metric-card"><div className="metric-label"><span>Pozisyon Değeri</span></div><div className="metric-value">₺{account.positions_value.toLocaleString("tr-TR")}</div><div className="metric-sub">{positions.length} açık pozisyon</div></div>
      <div className="card metric-card"><div className="metric-label"><span>Toplam K/Z</span></div><div className={`metric-value ${account.profit_loss>=0?"positive":"negative"}`}>₺{account.profit_loss.toLocaleString("tr-TR")}</div><div className="metric-sub">Gerçekleşen + gerçekleşmeyen</div></div>
    </div>
    <div className="content-grid">
      <div className="section-stack">
        <div className="card"><div className="card-header"><h2><Activity size={15}/> Açık Pozisyonlar</h2></div>{positions.length?<div className="table-wrap"><table className="table"><thead><tr><th>Hisse</th><th>Lot</th><th>Ort. Maliyet</th><th>Güncel</th><th>Piyasa Değeri</th><th>K/Z</th></tr></thead><tbody>{positions.map(p=><tr key={p.symbol}><td><b>{p.symbol}</b></td><td>{p.quantity}</td><td>₺{p.average_cost.toFixed(2)}</td><td>₺{p.current_price}</td><td>₺{p.market_value.toLocaleString("tr-TR")}</td><td className={p.profit_loss>=0?"positive":"negative"}>₺{p.profit_loss.toFixed(2)}</td></tr>)}</tbody></table></div>:<div className="empty-state"><div>◇</div><b>Açık sanal pozisyon yok</b><p>Sağdaki emir panelinden ilk sanal alımınızı oluşturabilirsiniz.</p></div>}</div>
        <div className="card"><div className="card-header"><h2>Emir Geçmişi</h2></div>{orders.length?<div className="table-wrap"><table className="table"><thead><tr><th>#</th><th>Hisse</th><th>Yön</th><th>Lot</th><th>Fiyat</th><th>Durum</th><th>Zaman</th></tr></thead><tbody>{orders.map(o=><tr key={o.id}><td>{o.id}</td><td><b>{o.symbol}</b></td><td><span className={`badge ${o.side==="BUY"?"signal-buy":"signal-sell"}`}>{o.side==="BUY"?"AL":"SAT"}</span></td><td>{o.quantity}</td><td>₺{o.fill_price}</td><td>{o.status}</td><td>{new Date(o.created_at).toLocaleTimeString("tr-TR")}</td></tr>)}</tbody></table></div>:<div className="empty-state"><div>≡</div><b>Henüz emir yok</b><p>Sanal emirler ve durumları burada görüntülenecek.</p></div>}</div>
      </div>
      <div className="section-stack">
        <div className="card"><div className="card-header"><h2><CircleDollarSign size={15}/> Yeni Sanal Emir</h2></div><div className="panel-body section-stack">
          <div className="field"><label>Hisse</label><select className="input" value={form.symbol} onChange={e=>setForm({...form,symbol:e.target.value})}>{["THYAO","ASELS","KCHOL","EREGL","BIMAS","SISE","TUPRS","GARAN","AKBNK","ISCTR"].map(x=><option key={x}>{x}</option>)}</select></div>
          <div className="field"><label>İşlem Yönü</label><select className="input" value={form.side} onChange={e=>setForm({...form,side:e.target.value})}><option value="BUY">AL</option><option value="SELL">SAT</option></select></div>
          <div className="field"><label>Lot</label><input className="input" type="number" min="1" value={form.quantity} onChange={e=>setForm({...form,quantity:+e.target.value})}/></div>
          <button className="btn btn-primary" onClick={submit}><Play size={14}/> Sanal Emri Gönder</button>
          {message&&<div className="reason"><ShieldCheck size={14}/>{message}</div>}
        </div></div>
        <div className="card market-comment"><div><span className="spark"><ShieldCheck size={15}/></span><span><h3>Güvenli Simülasyon</h3><small>Gerçek piyasa emri gönderilmez</small></span></div><p>Bu modüldeki bakiye, emir ve pozisyonlar tamamen sanaldır. Gerçek broker adaptörü varsayılan olarak ve yapılandırma düzeyinde kapalıdır.</p></div>
      </div>
    </div>
    <Disclaimer/>
  </>;
}
