# Portfolio Simulation

Projede iki ayrı portföy kavramı vardır:

## Manual Portfolio

Kullanıcının elle girdiği gerçek portföy takibidir. Sistem gerçek emir göndermez, yalnızca izleme ve risk görünümü sağlar.

## Paper Trading Portfolio

Uygulamadaki sanal emirlerden oluşur. Nakit, pozisyon, realized/unrealized PnL ve equity curve bu sanal işlemlerden hesaplanır.

Frontend `/portfolio` ekranında bu ayrım açıkça gösterilir.

Gösterilen başlıklar:

- Manuel portföy
- Sanal portföy
- Risk dağılımı
- En yüksek ağırlıklı hisseler
- Sinyal uyumsuzlukları
