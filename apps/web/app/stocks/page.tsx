"use client";

import { useEffect, useMemo, useState } from "react";
import { CandlestickChart, ListFilter, Search } from "@/components/icons";
import { ApiError, Change, SignalBadge, StockLink } from "@/components/ui";
import { api } from "@/lib/api";
import type { MarketItem } from "@/lib/types";

const demo: MarketItem[] = [
  ["THYAO","Türk Hava Yolları","Ulaştırma",291.25,2.48,"BUY",.78,"MEDIUM"],
  ["ASELS","Aselsan","Savunma",84.45,1.83,"BUY",.74,"LOW"],
  ["KCHOL","Koç Holding","Holding",186.80,.94,"HOLD",.61,"MEDIUM"],
  ["EREGL","Ereğli Demir Çelik","Metal",28.72,-1.62,"SELL",.71,"HIGH"],
  ["BIMAS","BİM Birleşik Mağazalar","Perakende",512,.41,"BUY",.69,"LOW"],
  ["SISE","Şişecam","Cam",42.16,-.32,"HOLD",.55,"MEDIUM"],
  ["TUPRS","Tüpraş","Enerji",176.90,-.76,"HOLD",.58,"MEDIUM"],
  ["GARAN","Garanti BBVA","Bankacılık",128.10,-2.13,"SELL",.76,"HIGH"],
  ["AKBNK","Akbank","Bankacılık",67.35,1.14,"BUY",.72,"MEDIUM"],
  ["ISCTR","Türkiye İş Bankası C","Bankacılık",14.68,.24,"HOLD",.57,"LOW"],
].map(row => ({ symbol: row[0], name: row[1], sector: row[2], price: row[3], change_percent: row[4], signal: row[5], confidence: row[6], risk: row[7], volume: 2_400_000 } as MarketItem));

export default function StocksPage() {
  const [items, setItems] = useState(demo);
  const [query, setQuery] = useState("");
  const [error,setError]=useState("");
  useEffect(() => { api<MarketItem[]>("/signals/latest").then(setItems).catch(reason => setError(reason instanceof Error?reason.message:"Hisse verisi alınamadı")); }, []);
  const filtered = useMemo(() => items.filter(item => `${item.symbol} ${item.name} ${item.sector}`.toLowerCase().includes(query.toLowerCase())), [items, query]);
  return (
    <>
      <div className="page-heading"><div><h1>Hisseler</h1><p>Borsa İstanbul hisselerini inceleyin ve teknik görünümü karşılaştırın.</p></div></div>
      {error&&<ApiError message={error}/>}
      <div className="card">
        <div className="card-header">
          <h2><CandlestickChart size={15} color="var(--green)"/> BIST Hisseleri <span className="badge signal-hold">{filtered.length}</span></h2>
          <div className="heading-actions"><label className="search" style={{width:260}}><Search size={15}/><input value={query} onChange={event=>setQuery(event.target.value)} placeholder="Sembol veya şirket ara"/></label><button className="btn"><ListFilter size={14}/> Filtrele</button></div>
        </div>
        <div className="table-wrap"><table className="table">
          <thead><tr><th>Hisse</th><th>Sektör</th><th>Son Fiyat</th><th>Değişim</th><th>Hacim</th><th>Sinyal</th><th>Güven</th></tr></thead>
          <tbody>{filtered.map(item=><tr key={item.symbol}>
            <td><StockLink symbol={item.symbol}><span className="stock-name"><i className="stock-logo">{item.symbol.slice(0,2)}</i><span><b>{item.symbol}</b><small>{item.name}</small></span></span></StockLink></td>
            <td>{item.sector}</td><td>₺{item.price.toLocaleString("tr-TR",{minimumFractionDigits:2})}</td><td><Change value={item.change_percent}/></td>
            <td>{(item.volume/1_000_000).toFixed(1)} Mn</td><td><SignalBadge signal={item.signal}/></td><td>%{Math.round(item.confidence*100)}</td>
          </tr>)}</tbody>
        </table></div>
      </div>
    </>
  );
}
