"use client";

import { useEffect, useState } from "react";
import { ApiError, DataSourceNotice } from "@/components/ui";
import { api } from "@/lib/api";
import { ProtectedNotice, useAuth } from "@/lib/auth";
import { ProviderStatusCard } from "@/components/ProviderStatusCard";

export default function AdminPage() {
  const { user } = useAuth();
  const [users, setUsers] = useState<any[]>([]);
  const [health, setHealth] = useState<any>(null);
  const [provider, setProvider] = useState<any>(null);
  const [alertSummary, setAlertSummary] = useState<any>(null);
  const [notificationSummary, setNotificationSummary] = useState<any>(null);
  const [jobsHistory, setJobsHistory] = useState<any[]>([]);
  const [error, setError] = useState("");
  const [actionSuccess, setActionSuccess] = useState("");
  const [runningAction, setRunningAction] = useState("");

  const refreshData = () => {
    if (user?.role === "ADMIN") {
      Promise.all([
        api<any[]>("/admin/users"),
        api<any>("/admin/system/health"),
        api<any>("/admin/data-provider/status"),
        api<any>("/admin/alerts/summary"),
        api<any>("/admin/notifications/summary"),
        api<any[]>("/admin/jobs/history").catch(() => []),
      ])
        .then(([u, h, p, a, n, j]) => {
          setUsers(u);
          setHealth(h);
          setProvider(p);
          setAlertSummary(a);
          setNotificationSummary(n);
          setJobsHistory(j || []);
        })
        .catch((e) =>
          setError(e instanceof Error ? e.message : "Admin verisi alınamadı")
        );
    }
  };

  useEffect(() => {
    refreshData();
  }, [user]);

  const runAction = async (name: string, url: string, body?: any) => {
    setRunningAction(name);
    setError("");
    setActionSuccess("");
    try {
      await api<any>(url, { method: "POST", body: body ? JSON.stringify(body) : undefined });
      setActionSuccess(`"${name}" işlemi başarıyla tetiklendi.`);
      refreshData();
    } catch (err) {
      setError(err instanceof Error ? err.message : `"${name}" işlemi başarısız.`);
    } finally {
      setRunningAction("");
    }
  };

  const handleTestConnection = async () => {
    return api<any>("/admin/data-provider/test-connection", { method: "POST" });
  };

  return (
    <ProtectedNotice>
      {user?.role !== "ADMIN" ? (
        <div className="card market-comment">
          <h1>Admin yetkisi gerekir</h1>
          <p>Bu sayfa yalnızca ADMIN rolü içindir.</p>
        </div>
      ) : (
        <div className="section-stack">
          <div className="page-heading">
            <div>
              <h1>Admin Panel</h1>
              <p>Kullanıcı, sistem sağlığı, data provider ve alarm izleme paneli.</p>
            </div>
          </div>

          {provider && (
            <DataSourceNotice
              source={provider.provider}
              isDelayed={provider.is_delayed}
              updatedAt={provider.last_successful_request_at || new Date().toISOString()}
              provider={provider.real_provider}
              delayMinutes={provider.delay_minutes}
            />
          )}

          {error && <ApiError message={error} />}
          {actionSuccess && (
            <div className="disclaimer" style={{ borderColor: "rgba(34,197,94,0.4)", color: "var(--green)", marginBottom: 14 }}>
              <span>✓ {actionSuccess}</span>
            </div>
          )}

          {/* Özet metrikler */}
          <div className="metric-grid">
            <div className="card metric-card">
              <span>Sistem</span>
              <div className="metric-value">{health?.status ?? "—"}</div>
            </div>
            <div className="card metric-card">
              <span>Provider</span>
              <div className="metric-value">{provider?.provider ?? "—"}</div>
            </div>
            <div className="card metric-card">
              <span>Kullanıcı</span>
              <div className="metric-value">{users.length}</div>
            </div>
            <div className="card metric-card">
              <span>Aktif Alarm</span>
              <div className="metric-value">{alertSummary?.active_alerts ?? 0}</div>
            </div>
            <div className="card metric-card">
              <span>Bugün Tetiklenen</span>
              <div className="metric-value">{alertSummary?.triggered_today ?? 0}</div>
            </div>
            <div className="card metric-card">
              <span>Bildirim</span>
              <div className="metric-value">{notificationSummary?.total_notifications ?? 0}</div>
            </div>
            <div className="card metric-card">
              <span>Okunmamış</span>
              <div className="metric-value">{notificationSummary?.unread_notifications ?? 0}</div>
            </div>
            <div className="card metric-card">
              <span>Trading</span>
              <div className="metric-value">disabled</div>
            </div>
          </div>

          {/* Provider Durum Kartı */}
          <ProviderStatusCard
            status={provider}
            onTest={handleTestConnection}
          />

          {/* Manuel İşlemler */}
          <div className="card">
            <div className="card-header">
              <h2>Manuel İşlemler</h2>
            </div>
            <div className="panel-body form-grid" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: "10px", padding: "15px" }}>
              <button className="btn btn-primary" onClick={() => runAction("Sembol Listesi Sync", "/admin/data-provider/sync-symbols")} disabled={!!runningAction}>
                {runningAction === "Sembol Listesi Sync" ? "Çalışıyor..." : "Sembol Listesini Sync Et"}
              </button>
              <button className="btn btn-primary" onClick={() => runAction("Tek Hisse Sync (THYAO)", "/admin/data-provider/sync-ohlcv", { symbol: "THYAO", interval: "1d" })} disabled={!!runningAction}>
                {runningAction === "Tek Hisse Sync (THYAO)" ? "Çalışıyor..." : "THYAO Günlük Sync"}
              </button>
              <button className="btn btn-primary" onClick={() => runAction("Tüm Hisseler Günlük Sync", "/admin/data-provider/sync-all-daily")} disabled={!!runningAction}>
                {runningAction === "Tüm Hisseler Günlük Sync" ? "Çalışıyor..." : "Tüm Hisseleri Sync Et"}
              </button>
              <button className="btn btn-primary" onClick={() => runAction("Quotes Refresh", "/admin/data-provider/refresh-quotes")} disabled={!!runningAction}>
                {runningAction === "Quotes Refresh" ? "Çalışıyor..." : "Fiyatları (Quote) Yenile"}
              </button>
              <button className="btn" onClick={() => runAction("İndikatörleri Yeniden Hesapla", "/admin/jobs/recalculate-indicators")} disabled={!!runningAction}>
                {runningAction === "İndikatörleri Yeniden Hesapla" ? "Çalışıyor..." : "İndikatörleri Yeniden Hesapla"}
              </button>
              <button className="btn" onClick={() => runAction("Sinyalleri Yeniden Üret", "/admin/jobs/generate-signals")} disabled={!!runningAction}>
                {runningAction === "Sinyalleri Yeniden Üret" ? "Çalışıyor..." : "Sinyalleri Yeniden Üret"}
              </button>
              <button className="btn" onClick={() => runAction("Alarmları Kontrol Et", "/admin/jobs/check-alerts")} disabled={!!runningAction}>
                {runningAction === "Alarmları Kontrol Et" ? "Çalışıyor..." : "Alarmları Kontrol Et"}
              </button>
            </div>
          </div>

          {/* Job Geçmişi */}
          <div className="card">
            <div className="card-header">
              <h2>Son Job Geçmişi</h2>
            </div>
            <div className="table-wrap">
              {jobsHistory.length ? (
                <table className="table">
                  <thead>
                    <tr>
                      <th>Job Tipi</th>
                      <th>Durum</th>
                      <th>Başlangıç</th>
                      <th>Süre</th>
                      <th>Yeni/Günc.</th>
                      <th>Hata/Warn</th>
                    </tr>
                  </thead>
                  <tbody>
                    {jobsHistory.map((j) => (
                      <tr key={j.id}>
                        <td><b>{j.job_type}</b></td>
                        <td>
                          <span className={`badge ${j.status === "SUCCESS" ? "signal-buy" : j.status === "FAILED" ? "signal-sell" : "signal-hold"}`}>
                            {j.status}
                          </span>
                        </td>
                        <td>{new Date(j.started_at).toLocaleString("tr-TR")}</td>
                        <td>{j.duration_ms ? `${j.duration_ms} ms` : "—"}</td>
                        <td>{j.inserted_count} / {j.updated_count}</td>
                        <td className={j.error_count > 0 ? "negative" : ""}>
                          {j.error_count} / {j.warnings?.length || 0}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <div className="empty-state" style={{ padding: "20px" }}>
                  <b>Henüz geçmiş job kaydı yok.</b>
                </div>
              )}
            </div>
          </div>

          {/* Kullanıcı Listesi */}
          <div className="card">
            <div className="card-header">
              <h2>Kullanıcı Listesi</h2>
            </div>
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Email</th>
                    <th>Ad</th>
                    <th>Rol</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td>{u.id}</td>
                      <td>{u.email}</td>
                      <td>{u.full_name}</td>
                      <td>{u.role}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </ProtectedNotice>
  );
}
