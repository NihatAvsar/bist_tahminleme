"use client";

import { useEffect, useMemo, useState } from "react";
import { Bell, Play, Plus, ShieldCheck } from "@/components/icons";
import { ApiError, Disclaimer } from "@/components/ui";
import { api } from "@/lib/api";
import { ProtectedNotice } from "@/lib/auth";
import type { SymbolProfile } from "@/lib/types";

type AlertType="PRICE_ABOVE"|"PRICE_BELOW"|"RSI_ABOVE"|"RSI_BELOW"|"VOLUME_SPIKE"|"SIGNAL_CHANGED"|"BUY_SIGNAL"|"SELL_SIGNAL"|"HOLD_SIGNAL"|"SUPPORT_BROKEN"|"RESISTANCE_BROKEN"|"HIGH_RISK_SIGNAL";
interface Alert {id:number;symbol:string;alert_type:AlertType;label:string;threshold_value?:number;timeframe:string;is_active:boolean;trigger_once:boolean;created_at:string}
interface AlertEvent {id:number;symbol:string;alert_type:string;message:string;triggered_value:number|string;created_at:string;is_read:boolean}
interface Notification {id:number;title:string;message:string;severity:string;related_symbol?:string;is_read:boolean;created_at:string}

const fallbackSymbols=["THYAO","ASELS","KCHOL","EREGL","BIMAS","SISE","TUPRS","GARAN","AKBNK","ISCTR"];
const alertTypes:AlertType[]=["PRICE_ABOVE","PRICE_BELOW","RSI_ABOVE","RSI_BELOW","VOLUME_SPIKE","SIGNAL_CHANGED","BUY_SIGNAL","SELL_SIGNAL","HOLD_SIGNAL","SUPPORT_BROKEN","RESISTANCE_BROKEN","HIGH_RISK_SIGNAL"];

export default function AlertsPage(){
  const [symbols,setSymbols]=useState(fallbackSymbols);
  const [alerts,setAlerts]=useState<Alert[]>([]),[events,setEvents]=useState<AlertEvent[]>([]),[notifications,setNotifications]=useState<Notification[]>([]);
  const [form,setForm]=useState({symbol:"THYAO",alert_type:"PRICE_ABOVE" as AlertType,threshold_value:"",timeframe:"1d",trigger_once:true,is_active:true});
  const [message,setMessage]=useState(""),[error,setError]=useState("");
  const requiresThreshold=useMemo(()=>["PRICE_ABOVE","PRICE_BELOW","RSI_ABOVE","RSI_BELOW","VOLUME_SPIKE"].includes(form.alert_type),[form.alert_type]);
  async function refresh(){try{const [a,e,n]=await Promise.all([api<Alert[]>("/alerts"),api<AlertEvent[]>("/alerts/events"),api<Notification[]>("/notifications")]);setAlerts(a);setEvents(e);setNotifications(n);setError("")}catch(err){setError(err instanceof Error?err.message:"Alarm verisi alınamadı")}}
  useEffect(()=>{const params=new URLSearchParams(window.location.search);const symbol=params.get("symbol"),type=params.get("type") as AlertType|null;if(symbol)setForm(f=>({...f,symbol:symbol.toUpperCase()}));if(type&&alertTypes.includes(type))setForm(f=>({...f,alert_type:type}));api<SymbolProfile[]>("/symbols").then(items=>setSymbols(items.map(item=>item.symbol))).catch(()=>{});refresh()},[]);
  async function createAlert(){setMessage("");if(requiresThreshold&&!form.threshold_value){setError("Bu alarm tipi için eşik değeri gerekli.");return}try{await api("/alerts",{method:"POST",body:JSON.stringify({...form,threshold_value:form.threshold_value?+form.threshold_value:null})});setMessage("Alarm oluşturuldu.");await refresh()}catch(e){setError(e instanceof Error?e.message:"Alarm oluşturulamadı")}}
  async function checkNow(){const result=await api<{checked:number;triggered:number}>("/alerts/check-now",{method:"POST"});setMessage(`${result.checked} alarm kontrol edildi, ${result.triggered} alarm tetiklendi.`);await refresh()}
  async function toggle(id:number){await api(`/alerts/${id}/toggle`,{method:"POST"});await refresh()}
  async function remove(id:number){if(!confirm("Alarm silinsin mi?"))return;await api(`/alerts/${id}`,{method:"DELETE"});await refresh()}
  async function readAll(){await api("/notifications/read-all",{method:"POST"});await refresh()}
  const unread=notifications.filter(item=>!item.is_read).length;
  return <ProtectedNotice><>
    <div className="page-heading"><div><h1>Alarmlar ve Bildirimler</h1><p>Fiyat, RSI, hacim, sinyal ve risk bazlı takip uyarıları oluşturun.</p></div><button className="btn btn-primary" onClick={checkNow}><Play size={14}/> Şimdi kontrol et</button></div>
    {error&&<ApiError message={error}/>}
    {message&&<div className="reason"><ShieldCheck size={14}/>{message}</div>}
    <div className="metric-grid">
      <div className="card metric-card"><span>Aktif Alarmlar</span><div className="metric-value">{alerts.filter(a=>a.is_active).length}</div></div>
      <div className="card metric-card"><span>Pasif Alarmlar</span><div className="metric-value">{alerts.filter(a=>!a.is_active).length}</div></div>
      <div className="card metric-card"><span>Okunmamış Bildirim</span><div className="metric-value">{unread}</div></div>
      <div className="card metric-card"><span>Alarm Geçmişi</span><div className="metric-value">{events.length}</div></div>
    </div>
    <div className="content-grid">
      <div className="section-stack">
        <div className="card"><div className="card-header"><h2><Bell size={15}/> Aktif / Pasif Alarmlar</h2></div>{alerts.length?<div className="table-wrap"><table className="table"><thead><tr><th>Hisse</th><th>Tip</th><th>Etiket</th><th>Durum</th><th></th></tr></thead><tbody>{alerts.map(a=><tr key={a.id}><td><b>{a.symbol}</b></td><td>{a.alert_type}</td><td>{a.label}</td><td>{a.is_active?"Aktif":"Pasif"}</td><td><button className="btn" onClick={()=>toggle(a.id)}>Toggle</button><button className="btn" onClick={()=>remove(a.id)}>Sil</button></td></tr>)}</tbody></table></div>:<div className="empty-state"><b>Henüz alarm oluşturmadınız</b><p>Sağdaki formdan ilk alarmınızı kurabilirsiniz.</p></div>}</div>
        <div className="card"><div className="card-header"><h2>Alarm Geçmişi</h2></div><div className="panel-body reason-list">{events.length?events.map(e=><div className="reason" key={e.id}><b>{e.symbol}</b>{e.message}<a className="btn" href={`/stocks/${e.symbol}`}>Hisseye git</a></div>):<div className="empty-state"><b>Henüz tetiklenen alarm yok</b></div>}</div></div>
        <div className="card"><div className="card-header"><h2>Bildirim Geçmişi</h2><button className="btn" onClick={readAll}>Tümünü okundu yap</button></div><div className="panel-body reason-list">{notifications.length?notifications.map(n=><div className={`reason ${n.is_read?"":"risk-reason"}`} key={n.id}><span className="badge signal-hold">{n.severity}</span><b>{n.title}</b>{n.message}{n.related_symbol&&<a className="btn" href={`/stocks/${n.related_symbol}`}>İlgili hisse</a>}</div>):<div className="empty-state"><b>Yeni bildiriminiz yok</b></div>}</div></div>
      </div>
      <div className="section-stack">
        <div className="card"><div className="card-header"><h2><Plus size={15}/> Alarm Oluştur</h2></div><div className="panel-body section-stack">
          <div className="field"><label>Hisse</label><select className="input" value={form.symbol} onChange={e=>setForm({...form,symbol:e.target.value})}>{symbols.map(s=><option key={s}>{s}</option>)}</select></div>
          <div className="field"><label>Alarm tipi</label><select className="input" value={form.alert_type} onChange={e=>setForm({...form,alert_type:e.target.value as AlertType})}>{alertTypes.map(t=><option key={t}>{t}</option>)}</select></div>
          {requiresThreshold&&<div className="field"><label>Eşik değeri</label><input className="input" value={form.threshold_value} onChange={e=>setForm({...form,threshold_value:e.target.value})} placeholder={form.alert_type.includes("RSI")?"70":form.alert_type==="VOLUME_SPIKE"?"2":"105.50"}/></div>}
          <div className="form-grid"><div className="field"><label>Zaman aralığı</label><input className="input" value={form.timeframe} onChange={e=>setForm({...form,timeframe:e.target.value})}/></div><label className="reason"><input type="checkbox" checked={form.trigger_once} onChange={e=>setForm({...form,trigger_once:e.target.checked})}/> Tek seferlik</label><label className="reason"><input type="checkbox" checked={form.is_active} onChange={e=>setForm({...form,is_active:e.target.checked})}/> Aktif</label></div>
          <button className="btn btn-primary" onClick={createAlert}><Plus size={14}/> Alarm oluştur</button>
        </div></div>
        <div className="card market-comment"><h3>Bildirim dili</h3><p>Alarmlar yalnızca analiz ve takip amaçlıdır; “kesin al/sat” dili kullanılmaz. E-posta ve Telegram kanalları bu aşamada placeholder’dır.</p></div>
      </div>
    </div>
    <Disclaimer/>
  </></ProtectedNotice>
}
