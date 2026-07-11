"use client";

import Link from "next/link";
import { useState } from "react";
import { ShieldCheck } from "@/components/icons";
import { ApiError, Disclaimer } from "@/components/ui";
import { apiClient } from "@/lib/api-client";
import { useAuth } from "@/lib/auth";

export default function LoginPage(){
  const {login}=useAuth();
  const [email,setEmail]=useState(""),[password,setPassword]=useState(""),[error,setError]=useState("");
  async function submit(){
    setError("");
    try{const result=await apiClient<any>("/auth/login",{method:"POST",body:JSON.stringify({email,password})});login(result);window.location.href="/dashboard"}catch(e){setError(e instanceof Error?e.message:"Giriş yapılamadı")}
  }
  return <div className="content-grid"><div className="card panel-body section-stack"><h1>Giriş yap</h1>{error&&<ApiError message={error}/>}<div className="field"><label>Email</label><input className="input" value={email} onChange={e=>setEmail(e.target.value)}/></div><div className="field"><label>Şifre</label><input className="input" type="password" value={password} onChange={e=>setPassword(e.target.value)}/></div><button className="btn btn-primary" onClick={submit}><ShieldCheck size={14}/> Giriş yap</button><div className="heading-actions"><Link href="/register">Kayıt ol</Link><Link href="/forgot-password">Şifremi unuttum</Link></div></div><div className="card market-comment"><h3>Güvenli giriş</h3><p>JWT access token kısa süreli, refresh token daha uzun sürelidir. Gerçek trading varsayılan olarak kapalıdır.</p><Disclaimer compact/></div></div>
}
