# EventFlow - Yayınlama ve Deployment Rehberi

## Canlı uygulama

- Canlı adres: https://eventflow-vcr2.onrender.com
- Kaynak kod deposu: https://github.com/damlaornek/eventflow
- Teslim dalı: `main`

Canlı adresin erişilebilirliği ve Render servisinin hangi Git dalını izlediği teslim öncesinde Render Dashboard üzerinden yeniden doğrulanmalıdır. GitHub'da `main` dalına yapılan merge, Render servisinin otomatik olarak `main` dalını izlediğini tek başına kanıtlamaz.

## Render yapılandırması

| Ayar | Değer |
|---|---|
| Runtime | Python |
| Build komutu | `pip install -r requirements-prod.txt` |
| Start komutu | `Procfile` içindeki Gunicorn komutu |
| Health check | `/healthz` |
| Üretim ortamı | `ENVIRONMENT=production` |
| Debug | `FLASK_DEBUG=0` |
| Oturum anahtarı | Hosting panelinde tanımlanmış güçlü ve kalıcı `SECRET_KEY` |
| HTTPS cookie | `SESSION_COOKIE_SECURE=true` |

Üretim başlangıç komutu:

```bash
gunicorn --workers 1 --bind 0.0.0.0:$PORT --access-logfile - --error-logfile - run:app
```

Gunicorn Linux tabanlı üretim ortamı içindir. Yerel Windows geliştirmesinde `python run.py` kullanılabilir.

## Ortam değişkenleri

Üretim değerleri Render Dashboard içindeki Environment bölümünde tanımlanmalıdır. Gerçek gizli değerleri GitHub deposuna veya teslim ZIP'ine eklemeyin.

- `SECRET_KEY`: güçlü ve kalıcı gizli anahtar
- `DATABASE_URL`: veritabanı bağlantısı
- `ENVIRONMENT=production`
- `FLASK_DEBUG=0`
- `SESSION_COOKIE_SECURE=true`
- `UNIVERSITY_EMAIL_DOMAIN=anadolu.edu.tr`
- SMTP ayarları: parola sıfırlama e-postası kullanılacaksa

## Veritabanı ve dosya kalıcılığı

Render'ın geçici dosya sistemi üzerinde tutulan SQLite veritabanı ve yüklenen kulüp görselleri yeniden başlatma veya yeni deployment sonrasında kaybolabilir. Kalıcı veri için aşağıdaki seçeneklerden biri yapılandırılmalıdır:

1. SQLite kullanılacaksa kalıcı disk bağlanmalı ve `INSTANCE_PATH` ile `DATABASE_URL` bu diske yönlendirilmelidir.
2. PostgreSQL kullanılacaksa `DATABASE_URL` PostgreSQL bağlantı adresi olmalı; kulüp görselleri için ayrıca kalıcı dosya depolama çözümü sağlanmalıdır.

Kalıcı disk veya PostgreSQL yapılandırmasının mevcut Render servisinde etkin olduğu varsayılmamalı; panelden kontrol edilmelidir.

## Deployment sonrası kontrol listesi

- [ ] Render servisi `main` dalını izliyor.
- [ ] Son deployment başarılı ve güncel commit'i içeriyor.
- [ ] Ana sayfa açılıyor ve ekip künyesi görünüyor.
- [ ] Öğrenci girişi ve etkinlik başvurusu kontrol edildi.
- [ ] Kulüp yöneticisi etkinlik/başvuru paneli kontrol edildi.
- [ ] Koordinatör etkinlik onay akışı kontrol edildi.
- [ ] `/healthz` yanıt veriyor.
- [ ] Yeniden başlatma sonrası veritabanı ve görsellerin kalıcılığı kontrol edildi.
- [ ] Demo hesaplarının parolaları yalnızca güvenli kanaldan paylaşılıyor.

## Güvenli geri dönüş

Yeni deployment sorun çıkarırsa Render Dashboard üzerinden son başarılı deployment'a geri dönün. Veritabanı migration'ları geri dönüş gerektiriyorsa önce yedek alın ve ilgili migration planını inceleyin. Canlı veritabanında `seed.py` çalıştırmayın.
