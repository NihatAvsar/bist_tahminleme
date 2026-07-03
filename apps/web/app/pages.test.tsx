import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  useParams: () => ({ symbol: "THYAO" }),
}));

import DashboardPage from "./dashboard/page";
import StockDetailPage from "./stocks/[symbol]/page";
import BacktestPage from "./backtest/page";
import { BacktestResultSummary, type BacktestResult as Result } from "@/components/BacktestResultSummary";

describe("temel sayfa render testleri", () => {
  it("dashboard demo veriyle boş kalmadan render olur", () => {
    const html = renderToStaticMarkup(<DashboardPage />);
    expect(html).toContain("Piyasa Genel Bakış");
    expect(html).toContain("BIST 100");
    expect(html).toContain("Öne Çıkan Model Sinyalleri");
    expect(html).toContain("THYAO");
    expect(html).toContain("Veri Kaynağı");
    expect(html).toContain("gerçek piyasa verisi değildir");
  });

  it("hisse detay ekranı grafik, indikatör ve sinyal kartını render eder", () => {
    const html = renderToStaticMarkup(<StockDetailPage />);
    expect(html).toContain("THYAO");
    expect(html).toContain("Fiyat Grafiği");
    expect(html).toContain("Teknik Göstergeler");
    expect(html).toContain("MODEL SİNYALİ");
    expect(html).toContain("Geçersizleşme Koşulları");
    expect(html).toContain("Risk Değerlendirmesi");
    expect(html).toContain("Demo / Mock Data");
    expect(html).toContain("Sinyal Nedenleri");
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
});
