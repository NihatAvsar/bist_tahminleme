"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Bell, Menu, Moon, Search } from "./icons";
import { Sidebar } from "./Sidebar";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [notificationsOpen,setNotificationsOpen]=useState(false);
  const [unread,setUnread]=useState(0);
  const [notifications,setNotifications]=useState<Array<{id:number;title:string;message:string;severity:string;related_symbol?:string;is_read:boolean}>>([]);
  const {user,logout,hydrated}=useAuth();
  useEffect(()=>{if(user){api<{unread_count:number}>("/notifications/unread-count").then(r=>setUnread(r.unread_count)).catch(()=>{});api<typeof notifications>("/notifications").then(setNotifications).catch(()=>{})}},[user]);
  async function readAll(){await api("/notifications/read-all",{method:"POST"});setUnread(0);setNotifications(items=>items.map(item=>({...item,is_read:true})))}
  return (
    <div className="app-shell">
      <Sidebar open={menuOpen} onClose={() => setMenuOpen(false)} isAdmin={user?.role==="ADMIN"} />
      <div className="main-shell">
        <header className="topbar">
          <button className="icon-button menu-button" onClick={() => setMenuOpen(true)} aria-label="Menü"><Menu size={20} /></button>
          <label className="search">
            <Search size={18} />
            <input placeholder="Hisse, endeks veya araç ara..." />
            <kbd>⌘ K</kbd>
          </label>
          <div className="topbar-actions">
            <div className="market-live"><i /> BIST Açık</div>
            <button className="icon-button" aria-label="Tema"><Moon size={18} /></button>
            <span style={{position:"relative"}}>
              <button className="icon-button notification" aria-label="Bildirimler" onClick={()=>setNotificationsOpen(!notificationsOpen)}><Bell size={18} />{unread>0&&<i />}</button>
              {unread>0&&<small className="badge signal-sell" style={{position:"absolute",right:-6,top:-6}}>{unread}</small>}
              {notificationsOpen&&<div className="card panel-body section-stack" style={{position:"absolute",right:0,top:38,width:330,zIndex:20}}>
                <div className="card-header"><h2>Bildirimler</h2><button className="btn" onClick={readAll}>Tümünü okundu yap</button></div>
                {notifications.length?notifications.slice(0,5).map(item=><div className={`reason ${item.is_read?"":"risk-reason"}`} key={item.id}><b>{item.title}</b><small>{item.message}</small></div>):<div className="empty-state"><b>Yeni bildiriminiz yok</b></div>}
                <a className="btn" href="/alerts">Bildirimleri görüntüle</a>
              </div>}
            </span>
            {hydrated && user ? (
              <div className="profile"><span>{user.full_name.slice(0,2).toUpperCase()}</span><div><b>{user.full_name}</b><small>{user.role}</small></div><button className="btn" onClick={logout}>Logout</button></div>
            ) : (
              <Link className="btn btn-primary" href="/login">Giriş yap</Link>
            )}
          </div>
        </header>
        <main className="page-content">{children}</main>
        <footer>
          <span>© 2026 BIST Pusula</span>
          <span>Bu uygulamadaki analiz ve sinyaller eğitim amaçlıdır, yatırım tavsiyesi değildir.</span>
        </footer>
      </div>
    </div>
  );
}
