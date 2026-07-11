import React, { useState } from "react";

interface ProviderStatusData {
  provider?: string;
  real_provider?: string;
  adapter?: string;
  is_configured?: boolean;
  is_delayed?: boolean;
  delay_minutes?: number;
  symbols?: number;
  data_provider_config?: string;
  real_data_provider_config?: string;
  market_timezone?: string;
  configured?: boolean;
}

interface TestConnectionResult {
  provider?: string;
  real_provider?: string;
  is_configured?: boolean;
  is_healthy?: boolean;
  message?: string;
  last_error?: string | null;
  tested_at?: string;
  details?: Record<string, unknown>;
}

interface Props {
  status: ProviderStatusData | null;
  onTest?: () => Promise<TestConnectionResult>;
}

const PROVIDER_LABELS: Record<string, string> = {
  mock: "DEMO",
  csv: "CSV",
  external: "HARICI",
  real: "GERÇEK",
};

const REAL_PROVIDER_LABELS: Record<string, string> = {
  finnet: "Finnet",
  matriks: "Matriks",
  foreks: "Foreks",
  ideal: "İdeal",
  dxfeed: "dxFeed",
  custom: "Custom API",
};

export function ProviderStatusCard({ status, onTest }: Props) {
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<TestConnectionResult | null>(null);
  const [testError, setTestError] = useState<string | null>(null);

  const handleTest = async () => {
    if (!onTest) return;
    setTesting(true);
    setTestResult(null);
    setTestError(null);
    try {
      const result = await onTest();
      setTestResult(result);
    } catch (err) {
      setTestError(err instanceof Error ? err.message : "Bağlantı testi başarısız");
    } finally {
      setTesting(false);
    }
  };

  const providerLabel = PROVIDER_LABELS[status?.data_provider_config ?? ""] ?? status?.provider ?? "—";
  const realProviderLabel =
    REAL_PROVIDER_LABELS[status?.real_data_provider_config ?? ""] ??
    status?.real_provider ?? null;

  const isReal = status?.data_provider_config === "real" || status?.provider === "real";
  const isConfigured = status?.configured !== false;
  const isDelayed = status?.is_delayed ?? false;

  return (
    <div className="provider-status-card">
      {/* Header */}
      <div className="psc-header">
        <div className="psc-title-row">
          <div className="psc-indicator-dot" data-status={isConfigured ? (isDelayed ? "delayed" : "live") : "unconfigured"} />
          <h3 className="psc-title">Veri Sağlayıcı Durumu</h3>
        </div>
        {onTest && (
          <button
            className="psc-test-btn"
            onClick={handleTest}
            disabled={testing}
            title="Bağlantıyı test et"
          >
            {testing ? (
              <span className="psc-spinner" />
            ) : (
              "Bağlantıyı Test Et"
            )}
          </button>
        )}
      </div>

      {/* Stat grid */}
      <div className="psc-grid">
        <div className="psc-stat">
          <span className="psc-stat-label">Veri Kaynağı</span>
          <span className="psc-stat-value psc-badge" data-type={status?.data_provider_config ?? "mock"}>
            {providerLabel}
          </span>
        </div>

        {isReal && realProviderLabel && (
          <div className="psc-stat">
            <span className="psc-stat-label">Alt Sağlayıcı</span>
            <span className="psc-stat-value">{realProviderLabel}</span>
          </div>
        )}

        <div className="psc-stat">
          <span className="psc-stat-label">Konfigürasyon</span>
          <span className={`psc-stat-value ${isConfigured ? "psc-ok" : "psc-warn"}`}>
            {isConfigured ? "✓ Hazır" : "⚠ Eksik"}
          </span>
        </div>

        <div className="psc-stat">
          <span className="psc-stat-label">Gecikme</span>
          <span className="psc-stat-value">
            {isDelayed
              ? `${status?.delay_minutes ?? 15} dk gecikmeli`
              : "Anlık"}
          </span>
        </div>

        {status?.symbols !== undefined && (
          <div className="psc-stat">
            <span className="psc-stat-label">Sembol Sayısı</span>
            <span className="psc-stat-value">{status.symbols}</span>
          </div>
        )}

        {status?.market_timezone && (
          <div className="psc-stat">
            <span className="psc-stat-label">Saat Dilimi</span>
            <span className="psc-stat-value">{status.market_timezone}</span>
          </div>
        )}

        {status?.adapter && (
          <div className="psc-stat">
            <span className="psc-stat-label">Adapter</span>
            <span className="psc-stat-value psc-mono">{status.adapter}</span>
          </div>
        )}
      </div>

      {/* Test sonucu */}
      {testResult && (
        <div className={`psc-test-result ${testResult.is_healthy ? "psc-result-ok" : "psc-result-fail"}`}>
          <div className="psc-result-row">
            <span className="psc-result-icon">{testResult.is_healthy ? "✓" : "✗"}</span>
            <span className="psc-result-msg">{testResult.message}</span>
          </div>
          {testResult.last_error && (
            <div className="psc-result-error">{testResult.last_error}</div>
          )}
          {testResult.tested_at && (
            <div className="psc-result-time">
              Test zamanı: {new Date(testResult.tested_at).toLocaleTimeString("tr-TR")}
            </div>
          )}
        </div>
      )}

      {testError && (
        <div className="psc-test-result psc-result-fail">
          <div className="psc-result-row">
            <span className="psc-result-icon">✗</span>
            <span className="psc-result-msg">{testError}</span>
          </div>
        </div>
      )}
    </div>
  );
}
