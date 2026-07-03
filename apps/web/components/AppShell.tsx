"use client";

import { useState } from "react";
import { Bell, Menu, Moon, Search } from "./icons";
import { Sidebar } from "./Sidebar";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [menuOpen, setMenuOpen] = useState(false);
  return (
    <div className="app-shell">
      <Sidebar open={menuOpen} onClose={() => setMenuOpen(false)} />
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
            <button className="icon-button notification" aria-label="Bildirimler"><Bell size={18} /><i /></button>
            <div className="profile"><span>MD</span><div><b>Merhaba, Mert</b><small>Demo Hesap</small></div></div>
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

