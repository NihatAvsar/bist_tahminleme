import { Bell, Moon, Settings, ShieldCheck } from "@/components/icons";

export default function SettingsPage(){
  return <>
    <div className="page-heading"><div><h1>Ayarlar</h1><p>Görünüm, veri ve bildirim tercihlerinizi yönetin.</p></div></div>
    <div className="content-grid"><div className="section-stack">
      <div className="card"><div className="card-header"><h2><Moon size={15}/> Görünüm</h2></div><div className="panel-body form-grid"><div className="field"><label>Tema</label><select className="input"><option>Koyu (varsayılan)</option><option>Sistem</option></select></div><div className="field"><label>Para Birimi</label><select className="input"><option>TRY — Türk Lirası</option></select></div></div></div>
      <div className="card"><div className="card-header"><h2><Bell size={15}/> Bildirimler</h2></div><div className="panel-body reason-list"><label className="reason"><input type="checkbox" defaultChecked/> Yeni model sinyalinde uygulama içi bildirim</label><label className="reason"><input type="checkbox" defaultChecked/> Fiyat alarmı tetiklendiğinde bildirim</label><label className="reason"><input type="checkbox"/> Günlük piyasa özeti (yakında)</label></div></div>
    </div><div className="section-stack"><div className="card market-comment"><div><span className="spark"><ShieldCheck size={15}/></span><span><h3>İşlem Güvenliği</h3><small>Sistem durumu</small></span></div><p><b>Gerçek emir gönderimi kapalı.</b> Uygulamada girilen tüm işlemler PAPER ortamında simüle edilir. API anahtarı saklanmaz.</p></div><div className="card"><div className="card-header"><h2><Settings size={15}/> Veri Kaynağı</h2></div><div className="panel-body"><div className="reason"><span className="market-live"><i/> Bağlı</span> MockDataProvider · Geliştirme verisi</div></div></div></div></div>
  </>;
}

