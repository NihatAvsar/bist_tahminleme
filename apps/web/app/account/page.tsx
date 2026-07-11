"use client";

import { useEffect, useState } from "react";
import { ApiError } from "@/components/ui";
import { api } from "@/lib/api";
import { ProtectedNotice, useAuth } from "@/lib/auth";

export default function AccountPage(){
  const {user}=useAuth();
  const [account,setAccount]=useState<any>(null),[error,setError]=useState("");
  useEffect(()=>{if(user)api<any>("/account").then(setAccount).catch(e=>setError(e instanceof Error?e.message:"Hesap alınamadı"))},[user]);
  return <ProtectedNotice><div className="content-grid"><div className="card panel-body section-stack"><h1>Hesabım</h1>{error&&<ApiError message={error}/>}<div className="stats-row"><div className="stat"><span>Email</span><b>{account?.user?.email??user?.email}</b></div><div className="stat"><span>Rol</span><b>{account?.user?.role??user?.role}</b></div><div className="stat"><span>Durum</span><b>Aktif</b></div></div></div><div className="card"><div className="card-header"><h2>Kullanıcı Ayarları</h2></div><div className="panel-body reason-list">{account&&Object.entries(account.settings).slice(2,9).map(([k,v])=><div className="reason" key={k}><b>{k}</b><span style={{marginLeft:"auto"}}>{String(v)}</span></div>)}</div></div></div></ProtectedNotice>
}
