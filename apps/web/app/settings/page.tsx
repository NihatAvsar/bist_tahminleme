import { Bell, Moon, Settings, ShieldCheck } from "@/components/icons";

export default function SettingsPage(){
  return <>
    <div className="page-heading"><div><h1>Ayarlar</h1><p>Görünüm, veri ve sanal işlem yapılandırmasını izleyin.</p></div></div>
    <div className="content-grid">
      <div className="section-stack">
        <div className="card"><div className="card-header"><h2><Moon size={15}/> Görünüm</h2></div><div className="panel-body form-grid"><div className="field"><label>Tema</label><select className="input"><option>Koyu (varsayılan)</option><option>Sistem</option></select></div><div className="field"><label>Para Birimi</label><select className="input"><option>TRY — Türk Lirası</option></select></div></div></div>
        <div className="card"><div className="card-header"><h2><Bell size={15}/> Bildirimler</h2></div><div className="panel-body reason-list"><label className="reason"><input type="checkbox" defaultChecked/> Yeni model sinyalinde uygulama içi bildirim</label><label className="reason"><input type="checkbox" defaultChecked/> Fiyat alarmı tetiklendiğinde bildirim</label><label className="reason"><input type="checkbox"/> Günlük paper trading özeti (yakında)</label></div></div>
        <div className="card"><div className="card-header"><h2><Bell size={15}/> Bildirim Tercihleri</h2></div><div className="panel-body reason-list"><label className="reason"><input type="checkbox" defaultChecked/> Uygulama içi bildirimler açık</label><label className="reason"><input type="checkbox" defaultChecked/> Sinyal bildirimleri açık</label><label className="reason"><input type="checkbox" defaultChecked/> Fiyat alarm bildirimleri açık</label><label className="reason"><input type="checkbox" defaultChecked/> Paper trading bildirimleri açık</label><label className="reason"><input type="checkbox" defaultChecked/> Risk seviyesi HIGH olunca bildir</label><label className="reason"><input type="checkbox"/> Günlük özet bildirimi placeholder</label></div></div>
        <div className="card"><div className="card-header"><h2><Settings size={15}/> Paper Trading Ayarları</h2></div><div className="stats-row panel-body">{[["Paper trading","Açık"],["Komisyon oranı","%0.10"],["Slippage oranı","%0.05"],["Maks. pozisyon","%20"],["Maks. açık pozisyon","10"],["Min. sinyal güveni","%55"]].map(([k,v])=><div className="stat" key={k}><span>{k}</span><b>{v}</b></div>)}</div></div>
      </div>
      <div className="section-stack">
        <div className="card market-comment"><div><span className="spark"><ShieldCheck size={15}/></span><span><h3>İşlem Güvenliği</h3><small>Sistem durumu</small></span></div><p><b>Gerçek emir gönderimi kapalı.</b> Uygulamada girilen tüm işlemler PAPER ortamında simüle edilir. API anahtarı saklanmaz. Kill switch varsayılan olarak aktiftir.</p></div>
        <div className="card"><div className="card-header"><h2><Settings size={15}/> Veri Kaynağı</h2></div><div className="panel-body"><div className="reason"><span className="market-live"><i/> Bağlı</span> Gerçek piyasa sağlayıcısı · Yahoo Finance gecikmeli BIST verisi veya yapılandırılmış lisanslı sağlayıcı</div></div></div>
        <div className="card"><div className="card-header"><h2><ShieldCheck size={15}/> Real Broker Placeholder</h2></div><div className="panel-body reason-list"><div className="reason">Real trading is disabled in this version.</div><div className="reason">Gerçek aracı kurum API bağlantısı bu sürümde yoktur.</div><div className="reason">Gerçek trade bot için açık kullanıcı onayı, şifreli API key, zorunlu risk kontrolü ve audit log gerekir.</div></div></div>
      </div>
    </div>
  </>;
}
