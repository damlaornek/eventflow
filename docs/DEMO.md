# EventFlow - Sunum ve Canlı Demo Rehberi

## Sunum akışı

| Süre | İçerik |
|---|---|
| 0:00-1:00 | Problem, hedef kullanıcılar ve EventFlow'un amacı |
| 1:00-2:00 | Üç kullanıcı rolü, veri modeli ve iki ayrı onay süreci |
| 2:00-5:00 | Öğrenci, kulüp yöneticisi ve koordinatör akışlarının canlı gösterimi |
| 5:00-6:00 | Test yaklaşımı, doğrulanmış test sonuçları ve teknik mimari |
| 6:00-7:00 | Bilinen sınırlamalar, gelecek geliştirmeler ve sonuç |

## Önerilen demo sırası

1. Ana sayfada EventFlow'un amacını ve ekip künyesini gösterin.
2. Öğrenci hesabıyla giriş yapıp onaylanmış bir etkinliğin detayını açın ve başvuru yapın.
3. Öğrenci panelinde başvuru durumunu gösterin.
4. Kulüp yöneticisi hesabıyla giriş yapıp başvuruyu değerlendirin.
5. Öğrenci hesabına dönerek güncellenen başvuru durumunu gösterin.
6. Koordinatör hesabıyla etkinlik onay/red sürecini gösterin.
7. Sistem mimarisi, ER diyagramı ve test raporunu kısaca tanıtın.

## Demo hesapları

Canlı ortam demo hesaplarının gerçekten oluşturulduğu ve giriş yapabildiği teslim öncesinde ekip tarafından doğrulanmalıdır. Hesap parolalarını README, GitHub, kaynak kod veya herkese açık dokümana yazmayın. Sunum için kullanılacak test hesapları Mergen açıklamasında yalnızca dersin yetkili değerlendirme alanı izin veriyorsa paylaşılmalıdır.

Yerel demo verisi için proje kökünde `python seed.py` kullanılabilir. Bu komut yalnızca izole yerel/test veritabanında çalıştırılmalıdır; canlı veritabanında çalıştırılmamalıdır.

## Yapay zekâ destekli geliştirme

Yapay zekâ araçları gereksinimleri ayrıştırma, kod taslağı üretme, hata inceleme, test senaryosu hazırlama ve dokümantasyon süreçlerinde yardımcı olarak kullanılmıştır. Üretilen kod ekip tarafından incelenmiş ve mümkün olan yerlerde otomatik test, migration ve tarayıcı kontrolleriyle doğrulanmıştır. Test edilmeyen öneriler tamamlanmış özellik olarak sunulmamalıdır.

## Sunum öncesi kontrol

- [ ] Canlı URL farklı bir tarayıcıda açılıyor.
- [ ] Üç rol için giriş bilgileri hazır ve denenmiş.
- [ ] Demo etkinlikleri ve başvuru durumları sunum için uygun.
- [ ] Sunum yapan her üye kendi katkısını açıklayabiliyor.
- [ ] İnternet kesintisi ihtimaline karşı yerel proje ve ekran görüntüsü yedeği var.
