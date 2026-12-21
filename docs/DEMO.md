# Üye 3 - sunum ve teslim

## Senin anlatacağın bölüm

“Ben sistem ilişkilerini ve rol yetkilerini belgeledim, API ve hata senaryolarını test ettim. Üç rolün birlikte çalıştığı akışı doğruladım. Bulduğum hataları regresyon testleriyle düzelttim ve deployment ayarlarını hazırladım.”

Canlı deploy tamamlanmadan “canlıya aldım” demeyin. Kendi katkınızın listesi `TEST_RAPORU.md` dosyasındadır.

## 5-7 dakikalık sunum iskeleti

| Süre | İçerik | Kim |
|---|---|---|
| 0:00-1:00 | Problem, hedef kullanıcılar ve arayüz | Üye 1 |
| 1:00-2:00 | Üç rol, veritabanı ve iki onay mekanizması | Üye 2 + sen |
| 2:00-5:00 | Canlı/yerel demo | Üç kişi |
| 5:00-6:00 | Test kanıtı, bulunan hatalar ve deployment | Sen |
| 6:00-7:00 | Sınırlamalar ve sonuç | Üç kişi |

## Demo sırası

1. `/manager/login`: README'deki demo kulüp yöneticisiyle giriş. Gelecek tarihli bir etkinlik açın.
2. Çıkış; `/coordinator/login`: koordinatör olarak etkinliği onaylayın.
3. Çıkış; `/login`: öğrenciyle etkinliğe başvurun, Başvurularım'da Beklemede gösterin.
4. Çıkış; yönetici girişi: Başvurular sayfasından Kabul et.
5. Çıkış; öğrenci girişi: Başvurularım'da Kabul edildi gösterin.
6. `docs/test-results.xml` / test raporunu ve ER diyagramını gösterin.

Her provada yeni etkinlik kullanın; aynı öğrenci eski etkinliğe yeniden başvuramaz. Bu çalışma sırasında yerel Teknoloji Zirvesi'ne öğrenci1 başvurusu onaylandı; Yapay Zeka Atölyesi de koordinatör tarafından onaylandı. İkinci öğrenci hesabı veya yeni etkinlik tekrar demo için kullanılabilir.

## Yapay zekâ kullanımı açıklaması

Yapay zekâ mevcut kodu inceleme, test üretme, dokümantasyon ve hata düzeltmede yardımcı oldu. Sonuçlar yalnızca AI beyanına göre kabul edilmedi: pytest, migration ve tarayıcı kontrolleri çalıştırıldı. Modül sahipliği frontend için Üye 1, backend için Üye 2, test/sistem/deploy için Üye 3'tedir.

## Son kontrol

- [x] Güncel frontend/backend birleşiminin incelenmesi
- [x] ER diyagramı, mimari, rol matrisi, API sözleşmesi
- [x] Otomatik kabul ve regresyon testleri
- [x] Yerel tarayıcıda öğrenci/yönetici/koordinatör akışı
- [x] Demo hesapları ve sunum senaryosu
- [x] Postman koleksiyonu dosyası
- [x] Postman koleksiyonunu Newman ile çalıştırma: 26 istek, 28 doğrulama
- [ ] GitHub'a Üye 3 dalını gönderme ve PR incelemesi
- [ ] Hosting hesabı ve veri kalıcılığı seçimi
- [ ] Canlı deployment, URL, yeniden başlatma sonrası kalıcılık testi
- [ ] Sunum ekran kaydı / video yedeği

İnternet kesilirse yerel kopya ve seed demo kullanılabilir. Ekran kaydı bu çalışmada hazırlanmadı.
