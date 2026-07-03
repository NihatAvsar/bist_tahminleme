"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BarChart3,
  Bell,
  BookOpen,
  BriefcaseBusiness,
  CandlestickChart,
  LayoutDashboard,
  LineChart,
  Settings,
  ShieldCheck,
  Star,
  WalletCards,
} from "./icons";

const sections = [
  {
    label: "PİYASA",
    items: [
      { href: "/dashboard", label: "Genel Bakış", icon: LayoutDashboard },
      { href: "/stocks", label: "Hisseler", icon: CandlestickChart },
      { href: "/signals", label: "Model Sinyalleri", icon: Activity },
    ],
  },
  {
    label: "PORTFÖYÜM",
    items: [
      { href: "/portfolio", label: "Portföy", icon: BriefcaseBusiness },
      { href: "/watchlist", label: "Takip Listesi", icon: Star },
      { href: "/watchlist#alarms", label: "Alarmlar", icon: Bell },
    ],
  },
  {
    label: "ARAÇLAR",
    items: [
      { href: "/backtest", label: "Geriye Dönük Test", icon: LineChart },
      { href: "/paper-trading", label: "Sanal İşlem", icon: WalletCards },
      { href: "/about-disclaimer", label: "Metodoloji", icon: BookOpen },
    ],
  },
];

export function Sidebar({ open, onClose }: { open: boolean; onClose: () => void }) {
  const pathname = usePathname();
  return (
    <>
      {open && <button className="sidebar-backdrop" onClick={onClose} aria-label="Menüyü kapat" />}
      <aside className={`sidebar ${open ? "sidebar-open" : ""}`}>
        <Link className="brand" href="/dashboard">
          <span className="brand-mark"><BarChart3 size={21} /></span>
          <span><b>BIST</b> PUSULA<small>ANALİZ PLATFORMU</small></span>
        </Link>
        <nav className="nav">
          {sections.map((section) => (
            <div className="nav-section" key={section.label}>
              <span className="nav-label">{section.label}</span>
              {section.items.map((item) => {
                const active = pathname === item.href || (item.href !== "/dashboard" && pathname.startsWith(item.href.split("#")[0]));
                const Icon = item.icon;
                return (
                  <Link className={`nav-item ${active ? "active" : ""}`} href={item.href} key={item.href} onClick={onClose}>
                    <Icon size={18} />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>
        <div className="sidebar-footer">
          <Link href="/settings" className="nav-item"><Settings size={18} /> Ayarlar</Link>
          <div className="security-note">
            <ShieldCheck size={18} />
            <span><b>Gerçek işlem kapalı</b><small>Yalnızca analiz ve simülasyon</small></span>
          </div>
        </div>
      </aside>
    </>
  );
}

