# EventFlow - Üye 3 test raporu

Tarih: 19 Aralık 2026. Ortam: Windows, Python 3.14, Flask 3.1.3, SQLAlchemy 2.1.10, SQLite.
Kaynak commit: `92394e2` (`cagatay-backend`). Yerel çalışma dalı: `fatih-feature/test-deploy`.
Frontend dalının bu commit'in atası olduğu Git ile doğrulandı.

## Sonuçlar

| Kontrol | Sonuç | Kanıt |
|---|---|---|
| Başlangıçtaki otomatik testler | 29/29 geçti | Değişiklik öncesi pytest |
| Son otomatik test seti | 44/44 geçti, 12.70 sn | `test-results.xml` |
| Postman koleksiyonu / Newman | 26 istek, 28 assertion, 0 başarısız | `postman-results.xml` |
| Demo seed | Başarılı | `python seed.py` |
| SQLite migration | Başarılı, `dd30b1d99bb5` | `python -m flask --app run db upgrade` |
| Bağımlılık tutarlılığı | Sorun yok | `python -m pip check` |
| Değişiklik whitespace kontrolü | Başarılı | `git diff --check` |
| Yönetici JavaScript sözdizimi | Başarılı | `node --check app/static/js/manager.js` |
| Canlı hosting / PostgreSQL | Çalıştırılmadı | Hosting seçimi ve erişim bekliyor |

pytest bellek içi veritabanlarında çalışır. Newman yerel `http://127.0.0.1:5001` sunucusuna istek gönderdi; kendi QA etkinliğini ve ona bağlı test başvurusunu sonunda sildi. Yerel demo verilerinin geri kalanı korunmuştur. Bu temizlik kaydını yeniden üretmek için koleksiyonu tekrar çalıştırabilirsiniz.

## Tarayıcı kabul kontrolü

- Öğrenci1 girişi: başarılı.
- Teknoloji Zirvesi detayından başvuru: “Başvurunuz alındı”.
- Başvurularım: Beklemede, toplam 1.
- Kulüp yöneticisi girişi ve Başvurular / Kabul et: “Başvuru durumu güncellendi”.
- Öğrenci yeniden giriş: Kabul edildi, onaylı 1, bekleyen 0.
- Koordinatör girişi, Yapay Zeka Atölyesi / Etkinliği onayla: “Durum Onaylandı”.
- Test edilen akışta tarayıcı console error kaydı yok.
- Başvurularım sayfası 390 x 844 viewport'ta incelendi; belge genişliği 390 px, yatay taşma yok. Bu sonuç tüm ekranların mobil test edildiği anlamına gelmez.

## Bulunan ve düzeltilenler

| Bulgu | Düzeltme / doğrulama |
|---|---|
| `.env`, Config değerleri okununca yükleniyordu | Config dosyasında ortam okumadan önce yükleniyor; ayrı Python süreciyle test |
| Standart PostgreSQL URL'si kurulu psycopg sürücüsünü seçmiyordu | URL normalizasyonu ve iki URL biçimi testi; gerçek PostgreSQL bağlantısı ayrıca gerekli |
| Flask'ın mevcut `None` ayarları nedeniyle `setdefault` SameSite ve boyut sınırını uygulamıyordu | `Lax` ve 2 MiB gerçekten atanıyor; 413 testi |
| Pasifleştirilen yöneticinin eski cookie'si özel etkinliği okuyabiliyordu | Aktif kullanıcı kontrolü; pasif hesabın listesi/detayı testi |
| Red açıklaması sayı/liste/nesne olunca sunucu hatası | 400 doğrulama cevabı; üç parametreli regresyon testi |
| Şifre sıfırlama e-postası sayı/liste/nesne olunca sunucu hatası | 400 doğrulama cevabı; üç parametreli regresyon testi |
| Audit `limit=abc` sunucu hatası | 400 doğrulama cevabı; regresyon testi |
| Kalıcı yükleme klasörü ayarlanamıyordu | `INSTANCE_PATH` desteği; geçici klasör testi |
| Production varsayılan SECRET_KEY ile rastgele süreç anahtarı üretiyordu | Açıkça anahtar gerektiriyor; başlangıç testi |
| Ana sayfa yönetici/koordinatör bağlantıları öğrenci girişine gidiyordu | Ayrı rol giriş adresleri düzeltildi |
| Yönetici başvuru ekranında ham `submitted` görünüyordu | Türkçe `Beklemede` etiketi eklendi |

Eklenen `/healthz`, DB erişimini kontrol eder. Görsel yükleme endpoint'ine logo+banner için 5 MiB toplam istek sınırı tanımlandı; normal API için 2 MiB sınırı korunur.

## Bilinen sınırlamalar / tamamlanmayan kontroller

1. Bu yerel test raporu GitHub tesliminden önce üretildi. Güncel CI durumunu PR/Actions ekranından kontrol edin. Canlı deployment yapılmadı.
2. PostgreSQL, Linux Gunicorn, eşzamanlı başvuru yükü ve canlı yeniden başlatma sonrası kalıcılık burada test edilmedi.
3. Bazı arayüz listeleri API'nin yalnızca varsayılan ilk 20 kaydını alıyor; sonraki sayfaların UI dolaşımı eksik. Demo veri hacmi küçük; daha büyük veri için Üye 1/2 birlikte tamamlamalı.
4. Yönetici panelindeki “Tüm Etkinlikler” bağlantısı rol filtreli API nedeniyle yalnızca kendi kulübünün etkinliklerini gösterir. Bu davranış ekipçe netleştirilmeli.
5. Etkinlik tarih ayrıştırması saat dilimi bilgisini dönüştürmeden kaldırıyor; farklı saat dilimlerinden gönderilen tarihler için ortak zaman standardı gerekli.
6. Kulüp sayfalarının bazı yardımcı tanıtım alanları `app/mock_data/clubs.py` üzerinden tamamlanıyor; tüm tanıtım bilgileri DB kaynaklı değil.
7. Mevcut şema başlangıçta `create_all` + uyarlama koduyla hazırlanıyor. Eski eksik şemalar ve migration downgrade yolları bütünüyle test edilmedi; migration içindeki `column.type` kullanımının eski kulüp sütunlarını ekleme yolu ayrıca incelenmeli. Yeni SQLite kurulumu başarıyla geçti.
8. SMTP gönderimi ve şifre sıfırlama e-postasının gerçek gelen kutusuna ulaşması test edilmedi.
9. Kulüp görsel yüklemede bir dosya başarılı, diğer dosya geçersizse dosya/DB işlemlerinin atomikliği ayrıca ele alınmalı. Bu çalışma tam güvenlik denetimi veya üretime hazır sertifikası değildir.

## Tekrar çalıştırma

```powershell
.\.venv\Scripts\python.exe -m pytest -q --junitxml=docs/test-results.xml
.\.venv\Scripts\python.exe scripts/export_postman.py
```

Newman için koleksiyonu kullanın, base URL ve üç demo rolünün bilgilerini yerel environment olarak verin. Aynı rapor yolu: `--reporters cli,junit --reporter-junit-export docs/postman-results.xml`. Gerçek parolaları komut geçmişine veya repoya koymayın.
