import { BookOpen, ShieldCheck } from "@/components/icons";

export default function DisclaimerPage(){
  return <>
    <div className="page-heading"><div><h1>Metodoloji ve Yasal Uyarı</h1><p>BIST Pusula&apos;nın sınırları, veri yaklaşımı ve model yorumlama rehberi.</p></div></div>
    <div className="content-grid"><div className="section-stack">
      <div className="card"><div className="card-header"><h2><ShieldCheck size={15} color="var(--blue)"/> Yasal Uyarı</h2></div><div className="panel-body" style={{color:"var(--muted-2)",lineHeight:1.8,fontSize:12}}>
        Bu uygulamada yer alan analizler, sinyaller, tahminler ve yorumlar yalnızca eğitim ve bilgilendirme amacı taşır. Buradaki bilgiler yatırım danışmanlığı kapsamında değildir ve yatırım tavsiyesi olarak değerlendirilmemelidir. Finansal kararlarınızı kendi araştırmanız ve yetkili kuruluşlardan alacağınız profesyonel destek doğrultusunda vermelisiniz.
      </div></div>
      <div className="card"><div className="card-header"><h2><BookOpen size={15}/> Sinyal Metodolojisi</h2></div><div className="panel-body reason-list"><div className="reason">1. SMA, RSI, MACD, hacim ve momentum gibi teknik göstergeler hesaplanır.</div><div className="reason">2. Açıklanabilir kural motoru ile basit model olasılığı birlikte değerlendirilir.</div><div className="reason">3. Oynaklık, likidite ve aşırı bölge koşulları risk filtresinden geçirilir.</div><div className="reason">4. Yüksek risk, AL eğilimli ham sinyali TUT seviyesine çekebilir.</div></div></div>
    </div><div className="section-stack"><div className="card market-comment"><div><span className="spark"><ShieldCheck size={15}/></span><span><h3>Veri Uyarısı</h3><small>MVP ortamı</small></span></div><p>Gösterilen fiyatlar deterministik demo verisidir. Üretim kullanımında Borsa İstanbul için lisanslı veri sağlayıcı zorunludur.</p></div><div className="card market-comment"><div><span className="spark"><BookOpen size={15}/></span><span><h3>Geçmiş Performans</h3><small>Garanti değildir</small></span></div><p>Backtest sonuçları gelecekteki performansın göstergesi veya garantisi değildir. Piyasa koşulları değişebilir.</p></div></div></div>
  </>;
}
