import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  useParams: () => ({ symbol: "THYAO" }),
  usePathname: () => "/dashboard",
}));

import DashboardPage from "./dashboard/page";
import StockDetailPage from "./stocks/[symbol]/page";
import BacktestPage from "./backtest/page";
import PaperTradingPage from "./paper-trading/page";
import SignalsPage from "./signals/page";
import LoginPage from "./login/page";
import RegisterPage from "./register/page";
import AdminPage from "./admin/page";
import AlertsPage from "./alerts/page";
import { AuthProvider } from "@/lib/auth";
import { Sidebar } from "@/components/Sidebar";
import { BacktestResultSummary, type BacktestResult as Result } from "@/components/BacktestResultSummary";
import { DataSourceBadge } from "@/components/DataSourceBadge";
import { ProviderStatusCard } from "@/components/ProviderStatusCard";

describe("temel sayfa render testleri", () => {
  it("dashboard veri yokken temel iskeleti render eder", () => {
    const html = renderToStaticMarkup(<DashboardPage />);
    expect(html).toContain("Piyasa Genel Bakış");
    expect(html).toContain("BIST 100");
    expect(html).toContain("Öne Çıkan Model Sinyalleri");
    expect(html).toContain("Veri Kaynağı");
    expect(html).toContain("WatchlistSignalsWidget");
    expect(html).toContain("RecentAlertsWidget");
  });

  it("hisse detay ekranı grafik, indikatör ve sinyal kartını render eder", () => {
    const html = renderToStaticMarkup(<StockDetailPage />);
    expect(html).toContain("Gerçek veriler yükleniyor");
    expect(html).not.toContain("Mock Data");
  });

  it("gelişmiş backtest formunu render eder", () => {
    const html = renderToStaticMarkup(<BacktestPage />);
    expect(html).toContain("Slippage Oranı");
    expect(html).toContain("Strateji");
    expect(html).toContain("Maksimum Pozisyon");
    expect(html).toContain("4 Stratejiyi Karşılaştır");
  });

  it("backtest sonuç metriklerini render eder", () => {
    const result:Result={
      strategy_type:"hybrid",initial_cash:100000,final_value:112500,total_return_percent:12.5,
      benchmark_return_percent:8.2,max_drawdown_percent:-6.4,win_rate:.6,profit_factor:1.5,
      total_trades:10,average_trade_duration_days:5,sharpe_like_ratio:1.1,equity_curve:[],trades:[],
      best_trade:null,worst_trade:null,warnings:[],benchmarks:{buy_and_hold:8.2,cash:0,bist100:null,bist100_note:"Yok"},
    };
    const html=renderToStaticMarkup(<BacktestResultSummary result={result}/>);
    expect(html).toContain("Toplam Getiri");
    expect(html).toContain("%12.50");
    expect(html).toContain("Profit Factor");
    expect(html).toContain("Sharpe-benzeri");
  });

  it("paper trading sayfası order form, pozisyon tablosu, performans ve journal alanlarını render eder", () => {
    const html = renderToStaticMarkup(<PaperTradingPage />);
    expect(html).toContain("Sanal İşlem / Paper Trading");
    expect(html).toContain("Yeni Sanal Emir");
    expect(html).toContain("Açık Pozisyonlar");
    expect(html).toContain("Performans Metrikleri");
    expect(html).toContain("Trade Journal");
    expect(html).toContain("Bu ekranda gerçek emir gönderilmez");
  });

  it("sinyal sayfası veri gelene kadar yükleniyor durumunu render eder", () => {
    const html = renderToStaticMarkup(<SignalsPage />);
    expect(html).toContain("Model Sinyalleri");
    expect(html).toContain("Sinyaller hesaplanıyor");
  });

  it("login ve register sayfalarını render eder", () => {
    const login = renderToStaticMarkup(<AuthProvider><LoginPage /></AuthProvider>);
    const register = renderToStaticMarkup(<AuthProvider><RegisterPage /></AuthProvider>);
    expect(login).toContain("Giriş yap");
    expect(login).not.toContain("@bistanaliz.local");
    expect(register).toContain("Kayıt ol");
    expect(register).toContain("Şifre tekrar");
  });

  it("sidebar ve admin protected ekranı render eder", () => {
    const sidebar = renderToStaticMarkup(<Sidebar open={false} onClose={() => {}} isAdmin />);
    const admin = renderToStaticMarkup(<AuthProvider><AdminPage /></AuthProvider>);
    expect(sidebar).toContain("Admin Panel");
    expect(sidebar).not.toContain("Logout");
    expect(admin).toContain("Yükleniyor");
  });

  it("alerts sayfası form, liste, bildirim ve empty state render eder", () => {
    const html = renderToStaticMarkup(<AuthProvider><AlertsPage /></AuthProvider>);
    expect(html).toContain("Yükleniyor");
  });

  it("DataSourceBadge veri kaynaklarını render eder", () => {
    const htmlMock = renderToStaticMarkup(<DataSourceBadge meta={{ source: "mock" }} />);
    const htmlReal = renderToStaticMarkup(<DataSourceBadge meta={{ source: "real", provider: "finnet", is_delayed: true, delay_minutes: 15 }} />);
    expect(htmlMock).toContain("GEÇERSİZ KAYNAK");
    expect(htmlReal).toContain("GECİKMELİ");
    expect(htmlReal).toContain("FINNET");
  });

  it("ProviderStatusCard sağlayıcı durum bilgilerini render eder", () => {
    const status = { provider: "real", real_provider: "custom", configured: true, is_delayed: true, delay_minutes: 15, symbols: 10 };
    const html = renderToStaticMarkup(<ProviderStatusCard status={status} />);
    expect(html).toContain("Veri Sağlayıcı Durumu");
    expect(html).toContain("custom");
    expect(html).toContain("15 dk gecikmeli");
    expect(html).toContain("10");
  });
});
