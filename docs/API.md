# EventFlow API sözleşmesi

Kaynak: mevcut Flask route'ları. Yerel varsayılan adres `http://127.0.0.1:5000`.
Bu çalışma sırasında tarayıcı kontrolü `http://127.0.0.1:5001` üzerinde yapıldı.

## Oturum ve yanıt biçimi

JWT kullanılmaz. `POST /login` veya `POST /register` sonrası sunucunun `session` cookie'sini sonraki isteklerde koruyun. Postman cookie jar açık olmalı; tarayıcı same-origin istekleri cookie'yi gönderir.

JSON gövdelerinde `Content-Type: application/json` kullanın. HTML formları için sayfadan alınan CSRF token gerekir. Yanlış Origin istekleri 403 döner. CSV içe aktarma ve görsel yükleme kendi içerik türünü kullanır.

Genel kodlar: 200 başarılı; 201 oluşturuldu; 400 geçersiz alan/iş kuralı; 401 oturum yok; 403 yetki yok; 404 bulunamadı; 413 istek fazla büyük; 429 giriş denemesi sınırı. API hataları genellikle `{"error":"..."}` veya `{"errors":["..."]}` biçimindedir. Flask'ın genel 403/404/413 cevapları HTML olabilir; her hatanın JSON olacağını varsaymayın.

## Kimlik ve hesap

| Yöntem / yol | Alanlar / parametreler | Yetki / sonuç |
|---|---|---|
| POST `/register` | `full_name`, `email`, `password`, `accepted_terms:true` | 201; her zaman student, otomatik oturum |
| POST `/login` | `email`, `password`, isteğe bağlı `login_role` | 200, `user`; yanlış parola 401 |
| POST `/logout` | JSON `{}` | 200; cookie oturumu temizlenir |
| GET `/api/me` | - | 200 `{authenticated:true,user:{...}}`; yoksa 401 |
| POST `/api/password-reset/request` | `email` | 200; hesap varlığını açıklamayan mesaj; SMTP gerekir |
| POST `/api/password-reset/confirm` | `token`, `password` | Geçerli tek kullanımlık token gerekir |
| GET `/api/users` | `role`, `include_inactive=true` | Koordinatör, `users` dizisi |
| PUT `/api/users/{id}/status` | `is_active`: boolean | Koordinatör; kendi hesabını kapatamaz |
| GET `/api/audit` | `limit` 1-500, varsayılan 100 | Koordinatör, `logs` dizisi |

Kayıtta e-posta `UNIVERSITY_EMAIL_DOMAIN` veya alt alanıyla eşleşmelidir; varsayılan `anadolu.edu.tr`. Seed hesaplarının `uni.edu.tr` olması giriş yapmalarını engellemez; alan kısıtı yeni kayıt içindir. Parola 8-128 karakter. Beş başarısız girişten sonra IP/e-posta çifti için 15 dakikalık kilit uygulanır.

## Etkinlik ve başvuru

| Yöntem / yol | Gövde / parametre | Sonuç / yetki |
|---|---|---|
| GET `/api/events` | `q`, `status`, `page`, `per_page` | `events`, `pagination`; rol filtresi uygulanır |
| GET `/api/events/{id}` | - | `event`; yönetici kendi kulübüyle sınırlı |
| POST `/api/events` | Aşağıdaki örnek | 201; yönetici/koordinatör |
| PUT `/api/events/{id}` | Değişecek `title`, `description`, `location`, `starts_at`, `capacity` | 200; sahibi/koordinatör |
| DELETE `/api/events/{id}` | - | 200; sahibi/koordinatör; başvuruları da siler |
| POST `/api/events/{id}/review` | `status`, red için `rejection_reason` | Koordinatör |
| POST `/api/events/{id}/apply` | `{}` | 201; öğrenci; `application` |
| GET `/api/my-applications` | `status`, `page`, `per_page` | Öğrencinin kendi `applications` listesi |
| GET `/api/events/{id}/applications` | - | Sahibi/koordinatör; `applications` |
| POST `/api/applications/{id}/status` | `status`: `approved` veya `rejected` | Sahibi/koordinatör; `application` |
| GET `/api/dashboard/summary` | - | Role göre sayaçlar |

Etkinlik oluşturma örneği (tarihi çalıştırma gününden en az bir gün sonraya ayarlayın):

```json
{
  "title": "Yazılım Atölyesi",
  "description": "Örnek atölye açıklaması",
  "location": "Salon A",
  "starts_at": "2027-06-10T14:00:00",
  "capacity": 20
}
```

Kulüp yöneticisinin kulübü otomatik belirlenir. Koordinatör `club_id` gönderir; göndermezse mevcut kod ilk kulübü seçer. Yeni etkinlik `pending` olur. Başlık ve konum en fazla 180, açıklama en fazla 5000 karakter; kapasite verilirse en az 1. Oluştururken `null` kapasite sınırsızdır; güncelleme endpoint'i kapasite için tam sayı bekler.

Etkinlik nesnesi: `id`, `title`, `description`, `location`, `starts_at`, `capacity`, `status`, `rejection_reason`, `club_id`, `club_name`, `accepted_count`, `created_at`.

Başvuru yanıtı örneği (kimlikler/tarih örnektir):

```json
{
  "message": "Başvurunuz alındı.",
  "application": {
    "id": 1, "event_id": 1, "event_title": "Yazılım Atölyesi",
    "student_id": 3, "student_name": "Demo Öğrenci",
    "status": "submitted", "created_at": "2026-12-19T10:00:00"
  }
}
```

Liste sayfalaması: varsayılan `page=1`, `per_page=20`, üst sınır 100. `pagination` alanları `page`, `per_page`, `total`, `pages`. Kontenjan yalnızca onaylı başvuruları sayar; dolu etkinliğe yeni başvuru ve kapasiteyi aşan onay 400 döner. Mükerrer başvuru 400 döner.

## Kulüpler ve destek

| Yöntem / yol | Gövde / parametre | Yetki |
|---|---|---|
| GET `/api/clubs` | `q`, `page`, `per_page` | Herkes; `clubs`, `pagination` |
| POST `/api/clubs/import` | `{"clubs":[{"name":"Kulüp","description":"Açıklama"}]}` veya `text/csv` veya multipart `file` | Koordinatör; `created`, `updated` |
| PUT `/api/clubs/{id}` | `name`, `description`; kurul için `president_name`, `vice_president_name`, `board_members` | Sahibi/koordinatör; kurul sadece koordinatör |
| POST `/api/clubs/{id}/manager` | `user_id` | Koordinatör; bir kullanıcı en fazla bir kulüp |
| DELETE `/api/clubs/{id}/manager` | - | Koordinatör |
| POST `/api/clubs/{id}/images` | multipart `logo`, `banner` | Sahibi/koordinatör; PNG/JPEG/WebP; logo 1 MiB, banner 3 MiB |
| POST `/api/support` | `name`, `email`, `subject`, `message` | Herkes; 201, `ticket_id`, `email_sent` |
| GET `/api/support/tickets` | `status`, `page`, `per_page` | Koordinatör |
| PUT `/api/support/tickets/{id}` | `status`: `open` veya `closed` | Koordinatör |
| GET `/healthz` | - | 200 `{"status":"ok"}`; DB erişilemiyorsa 503 |

## Postman ile nasıl çalıştırılır?

1. `EventFlow.postman_collection.json` dosyasını Import ile açın.
2. Collection Variables içinde `base_url` ve üç rolün `*_email`, `*_password` alanlarını yerel olarak doldurun. Hesap adresleri `seed.py` içindedir; parolaları seed ortam değişkenleriyle yerelde belirleyin, canlıda farklı parolalar kullanın.
3. Temiz test ortamında Collection Runner ile 26 isteği sırayla çalıştırın. Çalışma kendi QA etkinliğini açar, onaylar, başvurur ve sonunda yalnızca bu etkinliği siler.
4. Runner başarısız olursa event ID'yi kontrol edin; temizlik isteği ancak doğru `event_id` varken çalıştırılmalıdır.
5. Canlı ortamda çalıştırmak veri oluşturur/değiştirir. Önce test/demo ortamını kullanın. Parolaları içeren environment dosyasını GitHub'a yüklemeyin.

Koleksiyon üreticisi: `python scripts/export_postman.py`. Koleksiyon Newman ile yerel sunucuda çalıştırıldı: 26 istek / 28 doğrulama geçti (`postman-results.xml`). Postman masaüstü uygulamasında elle Runner açılmadı; aynı koleksiyon içe aktarılıp tekrar kullanılabilir.
