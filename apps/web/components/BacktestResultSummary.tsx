import { AlertTriangle, TrendingUp } from "./icons";

export interface BacktestTrade {
  entry_date:string; exit_date:string; entry_price:number; exit_price:number; quantity:number;
  return_percent:number; net_pnl:number; fees:number; duration_days:number; reason:string;
}

export interface BacktestResult {
  strategy_type:string; initial_cash:number; final_value:number; total_return_percent:number;
  benchmark_return_percent:number; max_drawdown_percent:number; win_rate:number; profit_factor:number;
  total_trades:number; average_trade_duration_days:number; sharpe_like_ratio:number;
  equity_curve:Array<{time:string;value:number}>; trades:BacktestTrade[];
  best_trade:BacktestTrade|null; worst_trade:BacktestTrade|null;
  warnings:string[]; benchmarks:{buy_and_hold:number;cash:number;bist100:number|null;bist100_note:string};
  missing_data_warnings?: string[];
}

export function BacktestResultSummary({result}:{result:BacktestResult}) {
  return <div className="panel-body section-stack" data-testid="backtest-result">
    {[
      ["Toplam Getiri",`%${result.total_return_percent.toFixed(2)}`,result.total_return_percent>=0],
      ["Al ve Tut",`%${result.benchmark_return_percent.toFixed(2)}`,result.benchmark_return_percent>=0],
      ["Maksimum Düşüş",`%${result.max_drawdown_percent.toFixed(2)}`,false],
      ["Kazanan İşlem",`%${(result.win_rate*100).toFixed(1)}`,result.win_rate>=.5],
      ["Profit Factor",result.profit_factor.toFixed(2),result.profit_factor>=1],
      ["Sharpe-benzeri",result.sharpe_like_ratio.toFixed(2),result.sharpe_like_ratio>=0],
      ["Final Değer",`₺${result.final_value.toLocaleString("tr-TR")}`,true],
      ["Toplam İşlem",String(result.total_trades),true],
    ].map(([label,value,good])=><div className="stat" key={String(label)}><span>{label}</span><b className={good?"positive":"negative"}>{value}</b></div>)}
    {result.best_trade&&<div className="reason"><TrendingUp size={14}/>En iyi işlem: %{result.best_trade.return_percent} · {result.best_trade.entry_date}</div>}
    {result.worst_trade&&<div className="reason risk-reason"><AlertTriangle size={14}/>En kötü işlem: %{result.worst_trade.return_percent} · {result.worst_trade.entry_date}</div>}
  </div>;
}
