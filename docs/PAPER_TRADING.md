# Sanal İşlem

Paper trading; sanal bakiye, piyasa emri, pozisyon ve işlem geçmişi sağlar. Emirler `PENDING`, `FILLED`, `CANCELLED` veya `REJECTED` durumlarını destekleyecek şekilde modellenmiştir; MVP piyasa emirlerini mevcut demo fiyattan doldurur.

Her işlem audit kaydına eklenir. Gerçek broker adaptörü uygulama ayarlarında kapalıdır. Gerçek entegrasyon öncesinde API anahtarı kasası, açık kullanıcı onayı, günlük zarar limiti, pozisyon limiti, emir öncesi risk kontrolü ve kill switch zorunludur.

