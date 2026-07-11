"use client";

import Link from "next/link";
import { useState } from "react";
import { ApiError } from "@/components/ui";
import { apiClient } from "@/lib/api-client";
import { useAuth } from "@/lib/auth";

export default function RegisterPage(){
  const {login}=useAuth();
  const [form,setForm]=useState({full_name:"",email:"",password:"",repeat:""}),[error,setError]=useState("");
  async function submit(){
    setError("");
    if(form.password!==form.repeat){setError("Şifreler eşleşmiyor.");return}
    try{const result=await apiClient<any>("/auth/register",{method:"POST",body:JSON.stringify({full_name:form.full_name,email:form.email,password:form.password})});login(result);window.location.href="/dashboard"}catch(e){setError(e instanceof Error?e.message:"Kayıt yapılamadı")}
  }
  return <div className="card panel-body section-stack"><h1>Kayıt ol</h1><p className="metric-sub">Şifre minimum 8 karakter, 1 büyük harf ve 1 rakam içermelidir.</p>{error&&<ApiError message={error}/>}<div className="field"><label>Ad soyad</label><input className="input" value={form.full_name} onChange={e=>setForm({...form,full_name:e.target.value})}/></div><div className="field"><label>Email</label><input className="input" value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/></div><div className="form-grid"><div className="field"><label>Şifre</label><input className="input" type="password" value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/></div><div className="field"><label>Şifre tekrar</label><input className="input" type="password" value={form.repeat} onChange={e=>setForm({...form,repeat:e.target.value})}/></div></div><button className="btn btn-primary" onClick={submit}>Kayıt ol</button><Link href="/login">Zaten hesabım var</Link></div>
}
