"use client";

import type { DataProviderMeta } from "@/lib/types";

interface DataSourceBadgeProps {
  meta: Partial<DataProviderMeta>;
  /** Kompakt mod — sadece simge gösterir */
  compact?: boolean;
  className?: string;
}

/**
 * DataSourceBadge
 * ================
 * Verinin hangi kaynaktan geldiğini gösterir.
 *
 * Durumlar:
 *  🟢 CANLI    — source=real, is_delayed=false
 *  🟡 GECİKMELİ — source=real, is_delayed=true
 *  🔵 MOCK     — source=mock
 *  ⚪ CSV      — source=csv
 */
export function DataSourceBadge({
  meta,
  compact = false,
  className = "",
}: DataSourceBadgeProps) {
  const { source, provider, is_delayed, delay_minutes, data_timestamp } = meta;

  const badge = resolveBadge(source, is_delayed);

  if (compact) {
    return (
      <span
        title={badge.tooltip}
        className={`data-source-badge data-source-badge--compact data-source-badge--${badge.variant} ${className}`}
        aria-label={badge.label}
      >
        <span className="data-source-badge__dot" aria-hidden="true" />
      </span>
    );
  }

  return (
    <div
      className={`data-source-badge data-source-badge--${badge.variant} ${className}`}
      title={badge.tooltip}
      role="status"
      aria-label={`Veri kaynağı: ${badge.label}`}
    >
      <span className="data-source-badge__dot" aria-hidden="true" />
      <span className="data-source-badge__label">{badge.label}</span>

      {!compact && provider && provider !== "unknown" && (
        <span className="data-source-badge__provider">{provider.toUpperCase()}</span>
      )}

      {!compact && is_delayed && delay_minutes != null && delay_minutes > 0 && (
        <span className="data-source-badge__delay" aria-label={`${delay_minutes} dakika gecikmeli`}>
          {delay_minutes}dk gecikmeli
        </span>
      )}

      {!compact && data_timestamp && (
        <span className="data-source-badge__timestamp" aria-label="Güncelleme zamanı">
          {formatTime(data_timestamp)}
        </span>
      )}
    </div>
  );
}

// ── Yardımcı ───────────────────────────────────────────────────────────────

type BadgeVariant = "live" | "delayed" | "demo" | "csv" | "external";

interface BadgeConfig {
  label: string;
  variant: BadgeVariant;
  tooltip: string;
}

function resolveBadge(
  source: string | undefined,
  is_delayed: boolean | undefined,
): BadgeConfig {
  const norm = source ? source.toLowerCase() : "";
  switch (norm) {
    case "real":
    case "database_real":
    case "database":
      return is_delayed
        ? {
            label: "GECİKMELİ",
            variant: "delayed",
            tooltip: "Bu veriler seçili veri sağlayıcıdan alınmaktadır.",
          }
        : {
            label: "CANLI",
            variant: "live",
            tooltip: "Bu veriler seçili veri sağlayıcıdan alınmaktadır.",
          };
    case "csv":
    case "csv-import":
      return {
        label: "CSV",
        variant: "csv",
        tooltip: "Yerel CSV dosyasından veri",
      };
    case "mixed":
      return {
        label: "KARIŞIK",
        variant: "external",
        tooltip: "Birden fazla veri kaynağının birleşimi.",
      };
    case "external":
      return {
        label: "HARİCİ",
        variant: "external",
        tooltip: "Harici API verisi",
      };
    case "mock":
      return {
        label: "GEÇERSİZ KAYNAK",
        variant: "external",
        tooltip: "Mock veri bu kurulumda kabul edilmez.",
      };
    default:
      return {
        label: "BİLİNMİYOR",
        variant: "external",
        tooltip: "Veri kaynağı doğrulanamadı.",
      };
  }
}

function formatTime(iso: string): string {
  try {
    return new Date(iso).toLocaleTimeString("tr-TR", {
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}
