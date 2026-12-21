# Canlıya alma ve geri dönüş

Durum: dosyalar hazır; GitHub teslim dalı `fatih-feature/test-deploy`. Canlı deploy henüz yapılmadı. Canlı URL yok.

## Yerel tekrar

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe seed.py
.\.venv\Scripts\python.exe -m flask --app run db upgrade
.\.venv\Scripts\python.exe -m flask --app run run --port 5001 --no-reload
```

`seed.py` örnek hesapların parolalarını ve rollerini yeniden ayarlar. Yalnızca demo verisi için kullanın. İlk çalışmada iki örnek etkinlik ekler; tekrar çalıştırma uygulama geçmişini sıfırlamaz.

## Render ayarları

Önce yerel `fatih-feature/test-deploy` değişikliklerini ekibin deposuna kendi dalınızla gönderin ve PR açın. Mevcut `main` eski olduğundan onu seçerek deploy etmeyin; test edilen güncel commit'in deploy edildiğini doğrulayın.

| Ayar | Değer |
|---|---|
| Runtime | Python 3 |
| Build | `pip install -r requirements-prod.txt` |
| Start | `gunicorn --workers 1 --bind 0.0.0.0:$PORT --access-logfile - --error-logfile - run:app` |
| Health check | `/healthz` |
| ENVIRONMENT | `production` |
| SECRET_KEY | Hosting panelinde üretilen kalıcı, rastgele değer |
| SESSION_COOKIE_SECURE | `true` (HTTPS) |
| UNIVERSITY_EMAIL_DOMAIN | Ekipçe seçilen üniversite alanı |
| FLASK_DEBUG | `0` |

Gunicorn Linux/Render içindir; Windows'ta Flask ile yerel test yapılır. Uygulama başlangıçta şemayı oluşturup uyarladığı için bu sürüm tek worker kullanır. Çok worker'a geçmeden önce şema değişiklikleri başlangıçtan ayrılmalıdır.

## Verilerin kalıcı olması

Render'ın varsayılan dosya sistemi geçicidir. SQLite dosyasını veya yüklenen görselleri bu alanda bırakırsanız yeniden başlatma/deploy sonrası kaybolabilir. Kalıcı disk ücretli servis gerektirir. Hesap ve bütçe seçimi yapılmadan kaynak oluşturmayın.

Seçenek A - küçük demo için SQLite ve kalıcı disk:

- Disk mount path: `/var/data`
- `INSTANCE_PATH=/var/data/eventflow`
- `DATABASE_URL=sqlite:////var/data/eventflow/eventflow.db`
- Uygulama instance klasörünü açar; hem DB hem görseller bu disk üzerinde kalır.
- Tek instance/worker kullanın; SQLite üzerindeki testler eşzamanlı PostgreSQL satır kilidi garantisi değildir.

Seçenek B - PostgreSQL:

- Veritabanını servisle aynı bölgede oluşturun, iç bağlantı adresini `DATABASE_URL` olarak girin.
- `postgres://` ve `postgresql://` adresleri kurulu `psycopg` sürücüsüne dönüştürülür.
- PostgreSQL, kulüp görsellerini saklamaz. Görseller için yine kalıcı `INSTANCE_PATH` veya ileride nesne depolama entegrasyonu gerekir.
- PostgreSQL bağlantısı ve eşzamanlı kontenjan testi bu yerel Windows çalışmasında yapılmadı; canlı kabul öncesinde çalıştırılmalı.

## İlk demo hesabı

Üretimde seed varsayılan olarak engellidir. Demo ortamında bilerek çalıştırmak için hosting panelinde geçici olarak:

```text
ALLOW_DEMO_SEED=true
SEED_COORDINATOR_PASSWORD=<yerel demo parolasından farklı>
SEED_MANAGER_PASSWORD=<yerel demo parolasından farklı>
SEED_STUDENT_PASSWORD=<yerel demo parolasından farklı>
```

Ardından servis shell'inde `python seed.py` ve `python -m flask --app run db upgrade` çalıştırın. Başarılı olunca `ALLOW_DEMO_SEED` değerini kaldırın. Seed'i build/start komutuna eklemeyin. Servis planınızda shell imkânını önceden kontrol edin.

SMTP yapılandırılmazsa şifre sıfırlama e-postaları gönderilmez. Destek kayıtları yine DB'ye kaydedilir. SMTP bilgilerini hosting ortam değişkenlerine girin; repoya yazmayın.

## Canlı kabul ve geri dönüş

1. `/healthz` 200 olmalı; ana sayfa açılmalı.
2. Üç rol ile giriş, etkinlik onayı, başvuru ve başvuru onayını tekrar çalıştırın.
3. Çıkış/girişten sonra başvuru durumu değişmeden kalmalı.
4. Kontrollü restart sonrasında DB kayıtları ve yüklenen görseller korunmalı.
5. HTTPS cookie, istek logları ve hata loglarını kontrol edin.
6. Çalışan commit ve canlı URL'yi README'ye kaydedin.

Her şema değişikliğinden önce DB ve görsel yedeği alın. Başarısız deploy'da önceki çalışan commit'e dönün; kodu geri almak DB şemasını otomatik geri almaz. Mevcut migration downgrade'i tablo/sütun silebildiği için veri yedeği olmadan çalıştırmayın.

Resmî kaynaklar (bu çalışma sırasında kontrol edildi): [Flask deployment](https://render.com/docs/deploy-flask), [kalıcı diskler](https://render.com/docs/disks), [PostgreSQL](https://render.com/docs/postgresql-creating-connecting).
