"use client";

import { useEffect, useMemo, useState } from "react";
import { Activity, CandlestickChart, ListFilter, Search, Star } from "@/components/icons";
import { ApiError, Change, SignalBadge, StockLink } from "@/components/ui";
import { api } from "@/lib/api";
import type { MarketItem, SymbolProfile } from "@/lib/types";

export default function StocksPage() {
  const [items, setItems] = useState<MarketItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [showFilters, setShowFilters] = useState(false);
  const [selectedSector, setSelectedSector] = useState("ALL");
  const [selectedSignal, setSelectedSignal] = useState("ALL");
  const [page, setPage] = useState(1);
  const [watchlist, setWatchlist] = useState<Set<string>>(new Set());

  // Load symbols and watchlist on mount
  useEffect(() => {
    let active = true;
    
    // Fetch symbols
    api<SymbolProfile[]>("/symbols")
      .then(symbols => {
        if (!active) return;
        setItems(symbols.map(symbol => ({
          symbol: symbol.symbol,
          name: symbol.name,
          sector: symbol.sector,
          price: 0,
          change_percent: 0,
          volume: 0,
          signal: "HOLD",
          confidence: 0,
          risk: "LOW",
        } as MarketItem)));
        setError("");
        setLoading(false);
      })
      .catch(reason => {
        if (active) {
          setError(reason instanceof Error ? reason.message : "Hisse verisi alınamadı");
          setLoading(false);
        }
      });

    // Fetch watchlist symbols
    api<any[]>("/watchlist")
      .then(wlItems => {
        if (!active) return;
        setWatchlist(new Set(wlItems.map(item => item.symbol.toUpperCase())));
      })
      .catch(() => {});
      
    return () => { active = false; };
  }, []);

  const sectors = useMemo(
    () => Array.from(new Set(items.map(item => item.sector).filter(Boolean))).sort(),
    [items]
  );

  const filtered = useMemo(() => {
    return items.filter(item => {
      const matchesQuery = `${item.symbol} ${item.name} ${item.sector}`.toLowerCase().includes(query.toLowerCase());
      const matchesSector = selectedSector === "ALL" || item.sector === selectedSector;
      const matchesSignal = selectedSignal === "ALL" || (item.confidence > 0 && item.signal === selectedSignal);
      return matchesQuery && matchesSector && matchesSignal;
    });
  }, [items, query, selectedSector, selectedSignal]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / 25));

  // Reset to first page when filter parameters change
  useEffect(() => {
    setPage(1);
  }, [query, selectedSector, selectedSignal]);

  // Page items
  const pageItems = useMemo(() => {
    const start = (page - 1) * 25;
    return filtered.slice(start, start + 25);
  }, [filtered, page]);

  // Dynamic quote fetch for items on the current page
  useEffect(() => {
    if (pageItems.length === 0) return;
    
    // Only fetch quotes for symbols on the current page that don't have prices loaded yet
    const symbolsToFetch = pageItems.filter(item => item.price === 0).map(item => item.symbol);
    if (symbolsToFetch.length === 0) return;

    api<MarketItem[]>(`/stocks/quotes/bulk?symbols=${symbolsToFetch.join(",")}&refresh=true`)
      .then(quotes => {
        const quotesMap = new Map(quotes.map(q => [q.symbol, q]));
        setItems(prev => prev.map(item => {
          const quote = quotesMap.get(item.symbol);
          return quote ? { ...item, ...quote } : item;
        }));
      })
      .catch(() => {});
  }, [pageItems]);

  const toggleWatchlist = async (symbol: string) => {
    const upperSym = symbol.toUpperCase();
    const isWatchlisted = watchlist.has(upperSym);
    
    if (isWatchlisted) {
      setWatchlist(prev => {
        const next = new Set(prev);
        next.delete(upperSym);
        return next;
      });
      await api(`/watchlist/${symbol}`, { method: "DELETE" }).catch(() => {
        // Revert on error
        setWatchlist(prev => new Set(prev).add(upperSym));
      });
    } else {
      setWatchlist(prev => {
        const next = new Set(prev);
        next.add(upperSym);
        return next;
      });
      await api(`/watchlist`, {
        method: "POST",
        body: JSON.stringify({ symbol, favorite: true, note: "Hisseler listesinden eklendi" })
      }).catch(() => {
        // Revert on error
        setWatchlist(prev => {
          const next = new Set(prev);
          next.delete(upperSym);
          return next;
        });
      });
    }
  };

  return (
    <>
      <div className="page-heading"><div><h1>Hisseler</h1><p>Borsa İstanbul hisselerini inceleyin ve teknik görünümü karşılaştırın.</p></div></div>
      {error && <ApiError message={error} />}
      <div className="card">
        <div className="card-header">
          <h2><CandlestickChart size={15} color="var(--green)" /> BIST Hisseleri <span className="badge signal-hold">{filtered.length}</span></h2>
          <div className="heading-actions">
            <label className="search" style={{ width: 260 }}><Search size={15} /><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Sembol veya şirket ara" /></label>
            <button className={`btn ${showFilters ? "btn-primary" : ""}`} onClick={() => setShowFilters(!showFilters)}><ListFilter size={14} /> Filtrele</button>
          </div>
        </div>
        
        {showFilters && (
          <div className="panel-body form-grid" style={{ borderBottom: "1px solid var(--border)", background: "rgba(0,0,0,0.05)", padding: 14 }}>
            <div className="field">
              <label>Sektör</label>
              <select className="input" value={selectedSector} onChange={e => setSelectedSector(e.target.value)}>
                <option value="ALL">Tüm Sektörler</option>
                {sectors.map(s => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
            <div className="field">
              <label>Sinyal Durumu</label>
              <select className="input" value={selectedSignal} onChange={e => setSelectedSignal(e.target.value)}>
                <option value="ALL">Tüm Sinyaller</option>
                <option value="BUY">BUY (Al)</option>
                <option value="SELL">SELL (Sat)</option>
                <option value="HOLD">HOLD (Tut)</option>
              </select>
            </div>
            <div className="field" style={{ alignSelf: "end" }}>
              <button className="btn" onClick={() => { setSelectedSector("ALL"); setSelectedSignal("ALL"); setQuery(""); }}>Filtreleri Temizle</button>
            </div>
          </div>
        )}

        <div className="table-wrap"><table className="table">
          <thead><tr><th style={{ width: 40 }}>Favori</th><th>Hisse</th><th>Sektör</th><th>Son Fiyat</th><th>Değişim</th><th>Hacim</th><th>Sinyal</th><th>Güven</th></tr></thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={8} style={{ textAlign: "center", padding: 40 }}><Activity size={24} className="spin" /><p style={{ marginTop: 12, color: "var(--muted)" }}>Hisseler yükleniyor...</p></td></tr>
            ) : pageItems.length === 0 ? (
              <tr><td colSpan={8} style={{ textAlign: "center", padding: 40, color: "var(--muted)" }}>Kriterlere uygun hisse bulunamadı.</td></tr>
            ) : (
              pageItems.map(item => (
                <tr key={item.symbol}>
                  <td style={{ textAlign: "center" }}>
                    <button 
                      className="btn" 
                      style={{ padding: 4, background: "none", border: "none", color: watchlist.has(item.symbol.toUpperCase()) ? "var(--amber)" : "var(--muted)", cursor: "pointer" }}
                      onClick={() => toggleWatchlist(item.symbol)}
                    >
                      <Star size={16} fill={watchlist.has(item.symbol.toUpperCase()) ? "var(--amber)" : "none"} />
                    </button>
                  </td>
                  <td><StockLink symbol={item.symbol}><span className="stock-name"><i className="stock-logo">{item.symbol.slice(0, 2)}</i><span><b>{item.symbol}</b><small>{item.name}</small></span></span></StockLink></td>
                  <td>{item.sector}</td>
                  <td>{item.price ? `₺${item.price.toLocaleString("tr-TR", { minimumFractionDigits: 2 })}` : "—"}</td>
                  <td>{item.price ? <Change value={item.change_percent} /> : "—"}</td>
                  <td>{item.volume ? `${(item.volume / 1_000_000).toFixed(1)} Mn` : "—"}</td>
                  <td>{item.price ? <SignalBadge signal={item.signal} /> : "—"}</td>
                  <td>{item.price ? `%${Math.round(item.confidence * 100)}` : "—"}</td>
                </tr>
              ))
            )}
          </tbody>
        </table></div>
        
        {totalPages > 1 && (
          <div style={{ display: "flex", justifyContent: "center", alignItems: "center", gap: 6, padding: "16px 0", borderTop: "1px solid var(--border)" }}>
            <button className="btn" disabled={page === 1} onClick={() => setPage(page - 1)}>Geri</button>
            <span style={{ margin: "0 10px", color: "var(--muted)" }}>Sayfa {page} / {totalPages}</span>
            <button className="btn" disabled={page === totalPages} onClick={() => setPage(page + 1)}>İleri</button>
          </div>
        )}
      </div>
    </>
  );
}
