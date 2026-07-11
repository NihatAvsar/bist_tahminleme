import { BookOpen, ShieldCheck } from "@/components/icons";

export default function DisclaimerPage(){
  return <>
    <div className="page-heading"><div><h1>Metodoloji ve Yasal Uyarı</h1><p>BIST Pusula&apos;nın sınırları, veri yaklaşımı ve paper trading güvenlik rehberi.</p></div></div>
    <div className="content-grid">
      <div className="section-stack">
        <div className="card"><div className="card-header"><h2><ShieldCheck size={15} color="var(--blue)"/> Yasal Uyarı</h2></div><div className="panel-body" style={{color:"var(--muted-2)",lineHeight:1.8,fontSize:12}}>Bu uygulamada yer alan analizler, sinyaller, backtest ve paper trading sonuçları yalnızca eğitim ve bilgilendirme amacı taşır. Buradaki bilgiler yatırım danışmanlığı kapsamında değildir ve yatırım tavsiyesi olarak değerlendirilmemelidir.</div></div>
        <div className="card"><div className="card-header"><h2><BookOpen size={15}/> Sinyal Metodolojisi</h2></div><div className="panel-body reason-list"><div className="reason">1. SMA, RSI, MACD, hacim ve momentum gibi teknik göstergeler hesaplanır.</div><div className="reason">2. Açıklanabilir kural motoru ile basit model olasılığı birlikte değerlendirilir.</div><div className="reason">3. Oynaklık, likidite ve aşırı bölge koşulları risk filtresinden geçirilir.</div><div className="reason">4. Yüksek risk, AL eğilimli ham sinyali TUT seviyesine çekebilir.</div></div></div>
        <div className="card"><div className="card-header"><h2><ShieldCheck size={15}/> Paper Trading Uyarısı</h2></div><div className="panel-body reason-list"><div className="reason">Sanal işlem ekranında gerçek emir gönderilmez.</div><div className="reason">Komisyon, slippage ve RiskGuard simülasyonu eğitim amaçlıdır.</div><div className="reason">Sinyalden emir akışı kullanıcı onayı olmadan otomatik emir oluşturmaz.</div></div></div>
      </div>
      <div className="section-stack">
        <div className="card market-comment"><div><span className="spark"><ShieldCheck size={15}/></span><span><h3>Veri Uyarısı</h3><small>MVP ortamı</small></span></div><p>Üretim kullanımında Borsa İstanbul için lisanslı veya yetkilendirilmiş veri sağlayıcı zorunludur. Veri sağlayıcı yanıt vermezse fiyat alanları boş kalır.</p></div>
        <div className="card market-comment"><div><span className="spark"><BookOpen size={15}/></span><span><h3>Geçmiş Performans</h3><small>Garanti değildir</small></span></div><p>Backtest ve paper trading sonuçları gelecekteki performansın göstergesi veya garantisi değildir. Piyasa koşulları değişebilir.</p></div>
        <div className="card market-comment"><div><span className="spark"><ShieldCheck size={15}/></span><span><h3>Gerçek Trade Bot Yok</h3><small>Güvenli placeholder</small></span></div><p>Gerçek broker entegrasyonu, API key saklama ve canlı trade bot bu sürümde bilinçli olarak kapalıdır. Real trading varsayılan olarak disabled ve kill switch aktiftir.</p></div>
      </div>
    </div>
  </>;
}
