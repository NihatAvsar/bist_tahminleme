import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { Disclaimer, RiskBadge, SignalBadge, SignalSummaryCard } from "./ui";

describe("finansal durum bileşenleri", () => {
  it("BUY sonucunu kesin emir dili kullanmadan gösterir", () => {
    const html = renderToStaticMarkup(<SignalBadge signal="BUY" />);
    expect(html).toContain("AL Eğilimli");
    expect(html).not.toContain("Kesin");
  });

  it("risk ve yasal uyarıyı görünür kılar", () => {
    expect(renderToStaticMarkup(<RiskBadge risk="HIGH" />)).toContain("Yüksek Risk");
    expect(renderToStaticMarkup(<Disclaimer />)).toContain("Yatırım Tavsiyesi Değildir");
  });

  it("açıklanabilir sinyal özet kartını oluşturur", () => {
    const html = renderToStaticMarkup(
      <SignalSummaryCard signal="BUY" confidence={0.78} risk="MEDIUM" />,
    );
    expect(html).toContain("AL EĞİLİMLİ");
    expect(html).toContain("%78");
    expect(html).toContain("Orta Risk");
    expect(html).toContain("Yatırım Tavsiyesi Değildir");
  });
});
