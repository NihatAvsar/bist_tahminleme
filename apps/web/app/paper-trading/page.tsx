"use client";

import { useEffect, useState } from "react";
import { Activity, CircleDollarSign, Play, ShieldCheck, WalletCards } from "@/components/icons";
import { ApiError, Disclaimer, DataSourceNotice } from "@/components/ui";
import { api } from "@/lib/api";
import type { SymbolProfile } from "@/lib/types";

interface Account {initial_cash:number;cash_balance:number;positions_value:number;total_equity:number;profit_loss:number;realized_pnl:number;unrealized_pnl:number;currency:string;warning:string}
interface Order {id:number;symbol:string;side:"BUY"|"SELL";order_type:string;quantity:number;price:number;filled_price:number|null;commission:number;slippage:number;status:string;reject_reason?:string;price_source?:string;message?:string;created_at:string;environment:string}
interface Position {symbol:string;quantity:number;average_price:number;current_price:number;market_value:number;unrealized_pnl:number;realized_pnl:number;unrealized_pnl_percent:number}
interface Performance {win_rate:number;profit_factor:number;max_drawdown:number;trade_count:number;average_gain:number;average_loss:number;equity_curve:Array<{timestamp:string;equity:number;event:string}>;best_trade:Order|null;worst_trade:Order|null}
interface Journal {id:number;symbol:string;order_id:number|null;note:string;emotion?:string;mistake_tags:string[];created_at:string}
interface Settings {commission_rate:number;slippage_rate:number;max_position_percent:number;max_open_positions:number;min_signal_confidence:number;trading_kill_switch:boolean;real_broker_status:string}

const initialAccount:Account={initial_cash:100000,cash_balance:100000,positions_value:0,total_equity:100000,profit_loss:0,realized_pnl:0,unrealized_pnl:0,currency:"TRY",warning:"Sanal işlem modundasınız. Bu ekranda gerçek emir gönderilmez."};
const fallbackSymbols=["THYAO","ASELS","KCHOL","EREGL","BIMAS","SISE","TUPRS","GARAN","AKBNK","ISCTR"];

export default function PaperTradingPage(){
  const [symbols,setSymbols]=useState(fallbackSymbols);
  const [providerStatus, setProviderStatus] = useState<any>(null);
  const [account,setAccount]=useState(initialAccount),[orders,setOrders]=useState<Order[]>([]),[positions,setPositions]=useState<Position[]>([]);
  const [performance,setPerformance]=useState<Performance|null>(null),[journal,setJournal]=useState<Journal[]>([]),[settings,setSettings]=useState<Settings|null>(null);
  const [form,setForm]=useState({symbol:"THYAO",side:"BUY",quantity:10,order_type:"MARKET",limit_price:"",stop_price:""});
  const [note,setNote]=useState({symbol:"THYAO",order_id:"",note:"",emotion:"sakin",mistake_tags:""});
  const [message,setMessage]=useState(""),[error,setError]=useState("");

  async function refresh(){
    try{
      const [a,o,p,perf,j,s]=await Promise.all([
        api<Account>("/paper-trading/account"),
        api<Order[]>("/paper-trading/orders"),
        api<Position[]>("/paper-trading/positions"),
        api<Performance>("/paper-trading/performance"),
        api<Journal[]>("/paper-trading/journal"),
        api<Settings>("/paper-trading/settings"),
      ]);
      setAccount(a);setOrders(o);setPositions(p);setPerformance(perf);setJournal(j);setSettings(s);setError("");
    }catch(reason){setError(reason instanceof Error?reason.message:"Sanal hesap verisi alınamadı")}
  }
  useEffect(()=>{
    const params=new URLSearchParams(window.location.search);
    const symbol=params.get("symbol"),side=params.get("side");
    if(symbol)setForm(prev=>({...prev,symbol:symbol.toUpperCase()}));
    if(side==="BUY"||side==="SELL")setForm(prev=>({...prev,side}));
    refresh();
    api<SymbolProfile[]>("/symbols")
      .then(items=>setSymbols(items.map(item=>item.symbol)))
      .catch(()=>{});
    
    api<any>("/admin/data-provider/status")
      .then(setProviderStatus)
      .catch(() => {});
  },[]);

  async function submit(){
    setMessage("");
    const payload={symbol:form.symbol,side:form.side,quantity:+form.quantity,order_type:form.order_type,limit_price:form.limit_price?+form.limit_price:undefined,stop_price:form.stop_price?+form.stop_price:undefined};
    try{const created=await api<Order>("/paper-trading/orders",{method:"POST",body:JSON.stringify(payload)});setMessage(created.status==="PENDING"?"Sanal emir beklemeye alındı.":"Sanal emir dolduruldu.");await refresh()}catch(e){setMessage(e instanceof Error?e.message:"Emir reddedildi")}
  }
  async function reset(){if(!confirm("Sanal hesabı 100.000 TL başlangıca sıfırlamak istiyor musunuz?"))return;await api("/paper-trading/account/reset",{method:"POST"});setMessage("Sanal hesap sıfırlandı.");await refresh()}
  async function cancel(id:number){await api(`/paper-trading/orders/${id}/cancel`,{method:"POST"});setMessage("Bekleyen sanal emir iptal edildi.");await refresh()}
  async function createJournal(){if(!note.note.trim())return;await api("/paper-trading/journal",{method:"POST",body:JSON.stringify({symbol:note.symbol,order_id:note.order_id?+note.order_id:null,note:note.note,emotion:note.emotion,mistake_tags:note.mistake_tags.split(",").map(x=>x.trim()).filter(Boolean)})});setNote({...note,note:"",mistake_tags:""});await refresh()}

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
    <div className="page-heading"><div><h1>Sanal İşlem / Paper Trading</h1><p>Sinyalleri gerçek para kullanmadan, komisyon ve risk kontrolleriyle deneyin.</p></div><span className="badge signal-buy"><CircleDollarSign size={11}/> PAPER ortamı · Gerçek emir gönderilmez</span></div>
    <div className="card market-comment" style={{marginBottom:14}}><div><span className="spark"><ShieldCheck size={15}/></span><span><h3>Sanal işlem modundasınız</h3><small>Bu ekranda gerçek emir gönderilmez.</small></span></div><p>{account.warning} Real broker placeholder kapalıdır: {settings?.real_broker_status??"Real trading is disabled in this version."}</p></div>
    {error&&<ApiError message={error}/>}
    <div className="metric-grid">
      <div className="card metric-card"><div className="metric-label"><span><WalletCards size={14}/> Toplam Portföy</span></div><div className="metric-value">₺{account.total_equity.toLocaleString("tr-TR")}</div><div className="metric-sub">Başlangıç ₺{account.initial_cash.toLocaleString("tr-TR")}</div></div>
      <div className="card metric-card"><div className="metric-label"><span>Nakit Bakiye</span></div><div className="metric-value">₺{account.cash_balance.toLocaleString("tr-TR")}</div><div className="metric-sub">Kullanılabilir sanal bakiye</div></div>
      <div className="card metric-card"><div className="metric-label"><span>Açık Pozisyon Değeri</span></div><div className="metric-value">₺{account.positions_value.toLocaleString("tr-TR")}</div><div className="metric-sub">{positions.length} açık pozisyon</div></div>
      <div className="card metric-card"><div className="metric-label"><span>Toplam K/Z</span></div><div className={`metric-value ${account.profit_loss>=0?"positive":"negative"}`}>₺{account.profit_loss.toLocaleString("tr-TR")}</div><div className="metric-sub">Realized ₺{account.realized_pnl} · Unrealized ₺{account.unrealized_pnl}</div></div>
    </div>
    <div className="content-grid">
      <div className="section-stack">
        <div className="card"><div className="card-header"><h2><Activity size={15}/> Açık Pozisyonlar</h2></div>{positions.length?<div className="table-wrap"><table className="table"><thead><tr><th>Hisse</th><th>Lot</th><th>Ort. Maliyet</th><th>Güncel</th><th>Piyasa Değeri</th><th>Unrealized PnL</th></tr></thead><tbody>{positions.map(p=><tr key={p.symbol}><td><b>{p.symbol}</b></td><td>{p.quantity}</td><td>₺{p.average_price.toFixed(2)}</td><td>₺{p.current_price.toFixed(2)}</td><td>₺{p.market_value.toLocaleString("tr-TR")}</td><td className={p.unrealized_pnl>=0?"positive":"negative"}>₺{p.unrealized_pnl.toFixed(2)} <small>%{p.unrealized_pnl_percent}</small></td></tr>)}</tbody></table></div>:<div className="empty-state"><div>◇</div><b>Açık sanal pozisyon yok</b><p>Sağdaki emir panelinden ilk sanal alımınızı oluşturabilirsiniz.</p></div>}</div>
        <div className="card"><div className="card-header"><h2>Bekleyen Emirler</h2></div><div className="table-wrap"><table className="table"><thead><tr><th>#</th><th>Hisse</th><th>Yön</th><th>Tip</th><th>Lot</th><th>Durum</th><th></th></tr></thead><tbody>{orders.filter(o=>o.status==="PENDING").map(o=><tr key={o.id}><td>{o.id}</td><td>{o.symbol}</td><td>{o.side}</td><td>{o.order_type}</td><td>{o.quantity}</td><td>{o.status}</td><td><button className="btn" onClick={()=>cancel(o.id)}>İptal</button></td></tr>)}</tbody></table></div></div>
        <div className="card"><div className="card-header"><h2>Emir Geçmişi</h2></div>{orders.length?<div className="table-wrap"><table className="table"><thead><tr><th>#</th><th>Hisse</th><th>Yön</th><th>Tip</th><th>Lot</th><th>Fiyat / Kaynak</th><th>Komisyon</th><th>Durum / Mesaj</th></tr></thead><tbody>{orders.map(o=><tr key={o.id}><td>{o.id}</td><td><b>{o.symbol}</b></td><td><span className={`badge ${o.side==="BUY"?"signal-buy":"signal-sell"}`}>{o.side==="BUY"?"AL":"SAT"}</span></td><td>{o.order_type}</td><td>{o.quantity}</td><td><div>{o.filled_price?`₺${o.filled_price}`:"—"}</div>{o.price_source && <div style={{fontSize:"10px",color:"var(--muted)"}}>{o.price_source === "real_latest_quote" ? "Anlık Fiyat" : "Günlük Kapanış"}</div>}</td><td>₺{o.commission}</td><td><div>{o.status}{o.reject_reason?` · ${o.reject_reason}`:""}</div>{o.message && <div style={{fontSize:"10px",color:"var(--amber)"}}>{o.message}</div>}</td></tr>)}</tbody></table></div>:<div className="empty-state"><b>Henüz emir yok</b><p>Sanal emirler ve durumları burada görüntülenecek.</p></div>}</div>
      </div>
      <div className="section-stack">
        <div className="card"><div className="card-header"><h2><CircleDollarSign size={15}/> Yeni Sanal Emir</h2></div><div className="panel-body section-stack">
          <div className="field"><label>Hisse</label><select className="input" value={form.symbol} onChange={e=>setForm({...form,symbol:e.target.value})}>{symbols.map(x=><option key={x}>{x}</option>)}</select></div>
          <div className="field"><label>İşlem Yönü</label><select className="input" value={form.side} onChange={e=>setForm({...form,side:e.target.value})}><option value="BUY">AL</option><option value="SELL">SAT</option></select></div>
          <div className="field"><label>Emir Tipi</label><select className="input" value={form.order_type} onChange={e=>setForm({...form,order_type:e.target.value})}><option value="MARKET">MARKET</option><option value="LIMIT">LIMIT</option><option value="STOP_LOSS">STOP_LOSS</option><option value="TAKE_PROFIT">TAKE_PROFIT</option></select></div>
          <div className="field"><label>Lot</label><input className="input" type="number" min="1" value={form.quantity} onChange={e=>setForm({...form,quantity:+e.target.value})}/></div>
          <div className="form-grid"><div className="field"><label>Limit Fiyat</label><input className="input" value={form.limit_price} onChange={e=>setForm({...form,limit_price:e.target.value})}/></div><div className="field"><label>Stop Fiyat</label><input className="input" value={form.stop_price} onChange={e=>setForm({...form,stop_price:e.target.value})}/></div></div>
          <button className="btn btn-primary" onClick={submit}><Play size={14}/> Sanal Emri Gönder</button><button className="btn" onClick={reset}>Sanal Hesabı Sıfırla</button>
          {message&&<div className="reason"><ShieldCheck size={14}/>{message}</div>}
        </div></div>
        <div className="card"><div className="card-header"><h2>Performans Metrikleri</h2></div><div className="stats-row panel-body">{[["Win Rate",performance?`%${(performance.win_rate*100).toFixed(0)}`:"—"],["Profit Factor",performance?.profit_factor??"—"],["Max Drawdown",performance?`%${performance.max_drawdown}`:"—"],["İşlem Sayısı",performance?.trade_count??0],["Ort. Kazanç",performance?`₺${performance.average_gain}`:"—"],["Ort. Kayıp",performance?`₺${performance.average_loss}`:"—"]].map(([k,v])=><div className="stat" key={k}><span>{k}</span><b>{v}</b></div>)}</div></div>
        <div className="card"><div className="card-header"><h2>Equity Curve</h2></div><div className="panel-body reason-list">{(performance?.equity_curve??[]).slice(-6).map((p,i)=><div className="reason" key={`${p.timestamp}-${i}`}><Activity size={14}/>{p.event}<span style={{marginLeft:"auto"}}>₺{p.equity.toLocaleString("tr-TR")}</span></div>)}</div></div>
        <div className="card"><div className="card-header"><h2>Trade Journal</h2></div><div className="panel-body section-stack"><div className="form-grid"><select className="input" value={note.symbol} onChange={e=>setNote({...note,symbol:e.target.value})}>{symbols.map(x=><option key={x}>{x}</option>)}</select><input className="input" placeholder="Order ID" value={note.order_id} onChange={e=>setNote({...note,order_id:e.target.value})}/><input className="input" placeholder="Duygu" value={note.emotion} onChange={e=>setNote({...note,emotion:e.target.value})}/></div><textarea className="input" placeholder="İşlem notu" value={note.note} onChange={e=>setNote({...note,note:e.target.value})}/><input className="input" placeholder="Hata etiketleri: FOMO, stop_loss_yok" value={note.mistake_tags} onChange={e=>setNote({...note,mistake_tags:e.target.value})}/><button className="btn" onClick={createJournal}>Not Ekle</button><div className="reason-list">{journal.map(j=><div className="reason" key={j.id}><b>{j.symbol}</b> {j.note}<span style={{marginLeft:"auto"}}>{j.emotion}</span></div>)}</div></div></div>
        <div className="card market-comment"><div><span className="spark"><ShieldCheck size={15}/></span><span><h3>RiskGuard</h3><small>Emir öncesi kontrol</small></span></div><p>Komisyon %{settings?settings.commission_rate*100:.1}, slippage %{settings?settings.slippage_rate*100:.05}, maksimum pozisyon %{settings?settings.max_position_percent*100:20}, maksimum açık pozisyon {settings?.max_open_positions??10}, minimum sinyal güveni %{settings?settings.min_signal_confidence*100:55}.</p></div>
      </div>
    </div>
    <Disclaimer/>
  </>;
}
