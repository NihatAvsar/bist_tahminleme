"use client";

import React, { createContext, useContext, useEffect, useMemo, useState } from "react";

export interface AuthUser {
  id: number;
  email: string;
  full_name: string;
  role: "USER" | "ADMIN";
}

interface AuthContextValue {
  user: AuthUser | null;
  accessToken: string | null;
  refreshToken: string | null;
  hydrated: boolean;
  login: (tokens: {access_token:string;refresh_token:string;user:AuthUser}) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user,setUser]=useState<AuthUser|null>(null);
  const [accessToken,setAccessToken]=useState<string|null>(null);
  const [refreshToken,setRefreshToken]=useState<string|null>(null);
  const [hydrated,setHydrated]=useState(false);

  useEffect(()=>{
    setAccessToken(localStorage.getItem("bist_access_token"));
    setRefreshToken(localStorage.getItem("bist_refresh_token"));
    const raw=localStorage.getItem("bist_user");
    if(raw) setUser(JSON.parse(raw));
    setHydrated(true);
  },[]);

  const value=useMemo<AuthContextValue>(()=>({
    user,accessToken,refreshToken,hydrated,
    login(tokens){
      setUser(tokens.user);setAccessToken(tokens.access_token);setRefreshToken(tokens.refresh_token);
      localStorage.setItem("bist_access_token",tokens.access_token);
      localStorage.setItem("bist_refresh_token",tokens.refresh_token);
      localStorage.setItem("bist_user",JSON.stringify(tokens.user));
    },
    logout(){
      setUser(null);setAccessToken(null);setRefreshToken(null);
      localStorage.removeItem("bist_access_token");
      localStorage.removeItem("bist_refresh_token");
      localStorage.removeItem("bist_user");
    }
  }),[user,accessToken,refreshToken,hydrated]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(){
  const ctx=useContext(AuthContext);
  if(!ctx) throw new Error("useAuth AuthProvider içinde kullanılmalı");
  return ctx;
}

export function ProtectedNotice({ children }: { children: React.ReactNode }) {
  const {user,hydrated}=useAuth();
  if(!hydrated) return <div className="card panel-body">Yükleniyor...</div>;
  if(!user) return <div className="card market-comment"><h3>Giriş gerekli</h3><p>Bu sayfa kullanıcı hesabı gerektirir. Demo kullanıcıyla giriş yapabilirsiniz.</p><a className="btn btn-primary" href="/login">Giriş yap</a></div>;
  return <>{children}</>;
}
