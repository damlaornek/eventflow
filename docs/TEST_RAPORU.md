# EventFlow - Test Raporu

## Raporun kapsamı

Bu rapor, geliştirme sürecinde gerçekleştirilen yerel otomatik test ve kabul kontrollerinin özetidir. Test sonuçları çalıştırıldıkları ortam ve commit için geçerlidir; yeni commit veya canlı deployment üzerinde kendiliğinden yeniden çalıştırılmış sayılmaz.

## Kayıtlı test sonuçları

| Kontrol | Kayıtlı sonuç | Kanıt |
|---|---|---|
| Otomatik testler | 44/44 geçti | `docs/test-results.xml` |
| Postman/Newman | 26 istek, 28 assertion, 0 başarısız | `docs/postman-results.xml` |
| Demo seed | Başarılı | Yerel test kaydı |
| SQLite migration | Başarılı; migration `dd30b1d99bb5` | Yerel test kaydı |
| Bağımlılık tutarlılığı | Sorun yok | `pip check` |
| Değişiklik whitespace kontrolü | Başarılı | `git diff --check` |
| JavaScript sözdizimi | Başarılı | `node --check` |

Kayıtlı test raporu 19 Aralık 2026 tarihli yerel geliştirme doğrulamalarını içerir. Canlı hosting, gerçek PostgreSQL servisi, yüksek eşzamanlı trafik ve yeniden başlatma sonrası veri kalıcılığı bu rapordaki otomatik test sonuçlarıyla kanıtlanmış değildir.

## Tarayıcı kabul kontrolleri

Geliştirme sırasında aşağıdaki temel akışlar yerel tarayıcıda kontrol edilmiştir:

- Öğrenci hesabıyla giriş ve etkinlik başvurusu
- Öğrencinin başvuru durumunu görüntülemesi
- Kulüp yöneticisinin başvuruyu değerlendirmesi
- Öğrencinin güncellenmiş başvuru durumunu görmesi
- Koordinatörün etkinlik onay akışı
- Kontrol edilen akışta tarayıcı konsol hatası görülmemesi

Bu kontroller tüm tarayıcıları, cihazları ve ekran boyutlarını kapsayan kapsamlı bir uyumluluk testi değildir.

## Test dosyaları

- `tests/test_app.py`: uygulama ve API testleri
- `tests/test_release.py`: release/teslim kontrolleri
- `docs/EventFlow.postman_collection.json`: API koleksiyonu
- `docs/test-results.xml`: kayıtlı pytest çıktısı
- `docs/postman-results.xml`: kayıtlı Newman çıktısı

## Çalıştırma

Geliştirme bağımlılıklarını kurduktan sonra:

```bash
python -m pytest -q
```

Postman koleksiyonu Newman ile çalıştırılabilir. Koleksiyon içindeki yerel adres ve test kullanıcıları, test ortamına göre düzenlenmelidir.

## Bilinen doğrulama sınırları

- Canlı ortamda üç rolün uçtan uca kabul testi her deployment sonrasında ayrıca yapılmalıdır.
- PostgreSQL bağlantısı ve eşzamanlılık davranışı gerçek PostgreSQL ortamında ayrıca test edilmelidir.
- Render üzerinde kalıcı disk/veritabanı ve yüklenen görsellerin kalıcılığı panel ve yeniden başlatma testiyle doğrulanmalıdır.
- E-posta/parola sıfırlama akışı SMTP yapılandırmasıyla doğrulanmalıdır.
- Güvenlik maddeleri uygulama önlemlerinin özetidir; bağımsız penetrasyon testi veya güvenlik sertifikası anlamına gelmez.
