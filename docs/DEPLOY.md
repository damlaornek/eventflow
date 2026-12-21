# EventFlow - Yayınlama ve Deployment Rehberi

## Canlı uygulama ve kaynak kod

- Canlı uygulama: https://eventflow-jdi0.onrender.com
- GitHub deposu: https://github.com/damlaornek/eventflow
- Teslim dalı: `main`

Canlı URL README ile eşleşecek şekilde güncellenmiştir. Servisin gerçekten hangi Git dalını izlediği, deployment commit'i ve veri kalıcılığı Render Dashboard üzerinden ayrıca doğrulanmalıdır. GitHub'daki `main` dalına yapılan commit, Render servisinin otomatik olarak bu dalı izlediğini tek başına kanıtlamaz.

## Render yapılandırması

| Ayar | Değer |
|---|---|
| Runtime | Python |
| Build komutu | `pip install -r requirements-prod.txt` |
| Start komutu | Procfile içindeki Gunicorn komutu |
| Health check | `/healthz` |
| Ortam | `ENVIRONMENT=production` |
| Debug | `FLASK_DEBUG=0` |
| Oturum anahtarı | Güçlü ve kalıcı `SECRET_KEY` |
| HTTPS cookie | `SESSION_COOKIE_SECURE=true` |

Procfile üretim başlangıç komutu:

```bash
gunicorn --workers 1 --bind 0.0.0.0:$PORT --access-logfile - --error-logfile - run:app
```

Gunicorn Linux tabanlı üretim ortamı içindir. Yerel geliştirmede `python run.py` kullanılabilir.

## Ortam değişkenleri

Üretim gizli değerleri Render Dashboard içinden tanımlanmalıdır; gerçek değerleri GitHub'a veya teslim arşivine eklemeyin.

- `SECRET_KEY`: güçlü ve kalıcı anahtar
- `DATABASE_URL`: veritabanı bağlantısı
- `ENVIRONMENT=production`
- `FLASK_DEBUG=0`
- `SESSION_COOKIE_SECURE=true`
- `UNIVERSITY_EMAIL_DOMAIN=anadolu.edu.tr`
- SMTP değişkenleri: parola sıfırlama e-postası kullanılacaksa

## Veritabanı ve dosya kalıcılığı

Render'ın geçici dosya sistemi üzerinde tutulan SQLite veritabanı ve yüklenen kulüp görselleri yeniden başlatma veya yeni deployment sonrasında kaybolabilir. Kalıcı veri için:

1. SQLite kullanılacaksa kalıcı disk bağlanmalı ve `INSTANCE_PATH` ile `DATABASE_URL` bu diske yönlendirilmelidir.
2. PostgreSQL kullanılacaksa `DATABASE_URL` PostgreSQL bağlantı adresi olmalı; kulüp görselleri için ayrıca kalıcı dosya depolama çözümü sağlanmalıdır.

Kalıcı disk veya PostgreSQL'in mevcut serviste etkin olduğu varsayılmamalı; panelden doğrulanmalıdır.

## Deployment sonrası kabul kontrolü

- [ ] Render servisi `main` dalını izliyor.
- [ ] Son deployment başarılı ve güncel commit'i içeriyor.
- [ ] Ana sayfa ve ekip bilgileri açılıyor.
- [ ] Öğrenci girişi ve etkinlik başvurusu kontrol edildi.
- [ ] Kulüp yöneticisi etkinlik/başvuru paneli kontrol edildi.
- [ ] Koordinatör etkinlik onay akışı kontrol edildi.
- [ ] `/healthz` yanıt veriyor.
- [ ] Yeniden başlatma sonrası veritabanı ve görsel kalıcılığı kontrol edildi.
- [ ] Demo hesapları güvenli biçimde doğrulandı.

## Güvenli geri dönüş

Yeni deployment sorun çıkarırsa Render Dashboard üzerinden son başarılı deployment'a geri dönün. Veritabanı migration'ları geri dönüş gerektiriyorsa önce yedek alın ve migration planını inceleyin. Canlı veritabanında `seed.py` çalıştırmayın.
