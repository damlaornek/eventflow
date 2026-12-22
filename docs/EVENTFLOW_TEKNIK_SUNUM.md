# EventFlow Teknik Sunum ve Backend Anlatım Notları

## 1. Proje nedir?

EventFlow, üniversite kulüplerinin etkinlik oluşturup onaya göndermesini, koordinatörlerin bu etkinlikleri değerlendirmesini ve öğrencilerin onaylanan etkinliklere başvurmasını sağlayan rol tabanlı bir web uygulamasıdır.

Temel hedef, etkinlik duyurusu, başvuru ve onay süreçlerini tek bir merkezde toplamaktır.

### MVP kapsamı

- Öğrenci, kulüp yöneticisi ve koordinatör hesapları
- Kulüp yöneticisinin etkinlik oluşturması
- Koordinatörün etkinlik onaylama/reddetmesi
- Öğrencinin etkinlik keşfetmesi ve başvurması
- Başvuruların kulüp yöneticisi veya koordinatör tarafından değerlendirilmesi
- Kulüp ve yönetici yönetimi
- Rol bazlı erişim kontrolü
- Şifre sıfırlama, denetim kayıtları ve destek talepleri

QR kodla yoklama bu sürümün kapsamı dışındadır.

## 2. Kullanılan teknolojiler ve nedenleri

| Teknoloji | Kullanım amacı | Neden seçildi? |
|---|---|---|
| Python 3.11+ | Arka uç dili | Hızlı geliştirme, okunabilirlik ve güçlü kütüphane ekosistemi |
| Flask | Web çatısı | Küçük/orta ölçekli MVP için esnek ve sade yapı |
| Flask uygulama fabrikası | Uygulama başlangıcı | Test ve farklı ortam yapılandırmalarını kolaylaştırır |
| Flask-SQLAlchemy | ORM/veritabanı erişimi | Python nesneleriyle güvenli ve okunabilir veri erişimi |
| Flask-Migrate/Alembic | Şema geçişleri | Veritabanı değişikliklerini kontrollü taşımak için |
| PostgreSQL | Paylaşılan/canlı veritabanı | Çok kullanıcılı üretim ortamı için dayanıklı ve ölçeklenebilir |
| SQLite | Yerel geliştirme/test | Kurulumsuz ve hızlı test veritabanı |
| Jinja2 | HTML şablonları | Flask ile doğal server-side rendering desteği |
| Vanilla JavaScript | Dinamik ekranlar ve API çağrıları | Ek bir ön yüz çatısı olmadan hafif MVP arayüzü |
| HTML/CSS | Arayüz | Duyarlı tasarım ve doğrudan tarayıcı desteği |
| Gunicorn | Üretim sunucusu | Flask uygulamasını production WSGI sunucusuyla çalıştırmak için |
| Render | Deployment | Git tabanlı, kolay ve hızlı yayınlama |
| pytest | Otomatik test | Backend davranışını tekrar edilebilir biçimde doğrulamak için |

## 3. Genel mimari

```text
Tarayıcı
   |
   | HTML sayfaları + fetch() ile JSON istekleri
   v
Flask route'ları / Blueprint'ler
   |
   | rol, oturum, kaynak sahipliği ve iş kuralı kontrolleri
   v
SQLAlchemy ORM
   |
   +--> SQLite (yerel)
   +--> PostgreSQL (canlı/paylaşılan)
```

Uygulama, sunucu tarafında oluşturulan HTML kullanır. Dinamik listeler ve form işlemleri, sayfalardaki JavaScript dosyaları aracılığıyla JSON API'lerine bağlanır.

## 4. Backend klasör yapısı

```text
app/
├── __init__.py          Uygulama factory'si ve blueprint kayıtları
├── models.py            SQLAlchemy modelleri
├── schema.py            Şema yardımcıları ve uyarlamalar
├── extensions.py        db/migrate gibi eklentiler
├── routes/
│   ├── auth.py          Kayıt, giriş, çıkış, roller, kullanıcı/audit
│   ├── events.py        Kulüp, etkinlik, başvuru ve gösterge paneli API'leri
│   ├── dashboard_pages.py Panel sayfaları
│   ├── event_pages.py   Etkinlik sayfaları
│   ├── applications.py  Öğrenci başvuru sayfası
│   └── support.py       Destek talepleri
├── templates/           Jinja HTML şablonları
└── static/              CSS ve JavaScript
migrations/              Alembic migration dosyaları
tests/                   pytest testleri
seed.py                  Yerel/demo verileri
config.py                Ortam ve veritabanı ayarları
run.py                   Uygulama giriş noktası
Procfile                 Gunicorn başlangıç komutu
```

## 5. Veri modeli

### User

Kullanıcı bilgilerini, parola hash'ini, rolü, aktiflik durumunu ve oluşturulma tarihini tutar. Roller:

- `student`
- `club_manager`
- `coordinator`

### Club

Kulüp adı, açıklaması, yönetici ilişkisi, başkanlık bilgileri ve görsel yollarını tutar. `manager_id` nullable ve unique'tir; bir kulübün yöneticisi olmayabilir, bir kullanıcı da aynı anda en fazla bir kulübü yönetir.

### Event

Etkinlik başlığı, açıklaması, konumu, zamanı, kapasitesi, durumu ve bağlı olduğu kulübü tutar. Durumlar:

- `pending`: koordinatör incelemesi bekleniyor
- `approved`: öğrencilerin görebileceği şekilde onaylandı
- `rejected`: reddedildi

### EventApplication

Öğrenci-etkinlik başvurusunu tutar. `(event_id, student_id)` unique olduğu için aynı öğrenci aynı etkinliğe iki kez başvuramaz. Durumlar `submitted`, `approved`, `rejected` şeklindedir.

### Güvenlik ve operasyon modelleri

- `LoginAttempt`: IP/e-posta bazlı başarısız giriş sayacı ve kilit süresi
- `PasswordResetToken`: tek kullanımlık ve süreli parola sıfırlama token'ı
- `AuditLog`: koordinatör işlemlerinin kim tarafından ve ne zaman yapıldığını kaydeder
- `SupportTicket`: destek taleplerini tutar

## 6. Roller ve yetkiler

| İşlem | Öğrenci | Kulüp yöneticisi | Koordinatör |
|---|---:|---:|---:|
| Onaylı etkinlikleri görme | Evet | Kendi kulübü/API kapsamı | Tümü |
| Etkinlik oluşturma | Hayır | Kendi kulübü | Evet |
| Etkinlik düzenleme/silme | Hayır | Kendi kulübü | Evet |
| Etkinlik onaylama/reddetme | Hayır | Hayır | Evet |
| Etkinliğe başvurma | Evet | Hayır | Hayır |
| Kendi başvurularını görme | Evet | Hayır | Hayır |
| Başvuruyu kabul/reddetme | Hayır | Kendi kulübü | Tümü |
| Kulüp yöneticisi atama | Hayır | Hayır | Evet |
| Kullanıcı aktif/pasif yapma | Hayır | Hayır | Evet |
| Audit ve destek yönetimi | Hayır | Hayır | Evet |

Yetki yalnızca arayüzde değil, arka uç uç noktalarında da kontrol edilir. Kullanıcı tarayıcıdan API'yi doğrudan çağırsa bile rol ve kaynak sahipliği kontrollerini geçmeden işlem yapamaz.

## 7. Ana iş akışı

1. Koordinatör kulübü oluşturur veya içe aktarır.
2. Koordinatör bir kullanıcıyı kulüp yöneticisi olarak atar.
3. Kulüp yöneticisi kendi kulübü adına etkinlik oluşturur.
4. Backend etkinliği `pending` durumunda kaydeder.
5. Koordinatör etkinliği onaylar veya gerekçeyle reddeder.
6. Öğrenci yalnızca `approved` etkinliği görür ve başvurur.
7. Başvuru `submitted` durumunda oluşur.
8. Kulüp yöneticisi veya koordinatör başvuruyu kabul/reddeder.
9. Öğrenci kendi panelinde sonucu görür.

Kapasite yalnızca kabul edilmiş başvurularla azalır. Bekleyen başvurular koltuk ayırmaz.

## 8. Önemli API'ler

### Kimlik doğrulama

- `POST /register`: Yeni kullanıcıyı öğrenci rolünde oluşturur.
- `POST /login`: Oturum cookie'si oluşturur.
- `POST /logout`: Oturumu temizler.
- `GET /api/me`: Mevcut oturumu ve kullanıcı rolünü döndürür.

JWT kullanılmıyor; Flask session cookie kullanılıyor. Tarayıcı same-origin isteklerinde cookie'yi otomatik gönderiyor.

### Etkinlikler

- `GET /api/events`
- `GET /api/events/<id>`
- `POST /api/events`
- `PUT /api/events/<id>`
- `DELETE /api/events/<id>`
- `POST /api/events/<id>/review`

Yeni etkinlik varsayılan olarak `pending` oluşturulur. Kulüp yöneticisi için kulüp, oturumdaki yönetici ilişkisine göre otomatik belirlenir.

### Başvurular

- `POST /api/events/<id>/apply`
- `GET /api/my-applications`
- `GET /api/events/<id>/applications`
- `POST /api/applications/<id>/status`

Başvuru tekrarları ve kapasite kontrolleri arka uçta yapılır; yalnızca ön yüze güvenilmez.

### Kulüpler ve kullanıcı yönetimi

- `GET /api/clubs`
- `POST /api/clubs/import`
- `PUT /api/clubs/<id>`
- `POST /api/clubs/<id>/manager`
- `DELETE /api/clubs/<id>/manager`
- `GET /api/users`
- `PUT /api/users/<id>/status`
- `GET /api/audit`

## 9. Güvenlik kararları

- Parolalar düz metin saklanmaz; Werkzeug password hash kullanılır.
- Yeni kayıtlar üniversite e-posta alan adıyla sınırlandırılır.
- Beş başarısız girişten sonra IP/e-posta çifti 15 dakika kilitlenir.
- Rol kontrolleri sunucu tarafında yapılır.
- Kulüp yöneticisi başka kulübün etkinlik veya başvurularına erişemez.
- HTML form ve mutasyon isteklerinde CSRF/Origin kontrolleri vardır.
- İstek gövdesi boyutu sınırlandırılmıştır.
- Parola sıfırlama token'ı hash'lenir, süreli ve tek kullanımlıktır.
- Üretimde demo seed varsayılan olarak kapalıdır.

## 10. Demo hesapları

Bu hesaplar yalnızca demo ve test ortamları içindir. Gerçek üretim parolaları kodda tutulmamalıdır.

| Rol | E-posta | Demo adı |
|---|---|---|
| Koordinatör | `admin@uni.edu.tr` | Sistem Koordinatörü |
| Kulüp yöneticisi | `kulup@uni.edu.tr` | Teknoloji Kulübü Yöneticisi |
| Öğrenci | `ogrenci1@uni.edu.tr` | Ayşe Öğrenci |
| Öğrenci | `ogrenci2@uni.edu.tr` | Mehmet Öğrenci |

Parolalar `SEED_COORDINATOR_PASSWORD`, `SEED_MANAGER_PASSWORD` ve `SEED_STUDENT_PASSWORD` ortam değişkenleriyle belirlenmelidir.

## 11. Yerel çalıştırma

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
python seed.py
python run.py
```

Uygulama varsayılan olarak `http://127.0.0.1:5000` adresinde açılır. Yerel geliştirmede SQLite, canlı/paylaşılan ortamda PostgreSQL kullanılabilir.

## 12. Test yaklaşımı

- Flask test client ile API ve sayfa testleri
- Rol bazlı olumlu/olumsuz senaryolar
- Başvuru tekrarını ve kapasite sınırını kontrol etme
- Etkinlik onay/red akışı
- Kulüp yöneticisi sahiplik kontrolleri
- Postman/Newman ile uçtan uca API akışı
- `/healthz` ile servis ve veritabanı sağlık kontrolü

Canlı kabul senaryosu: yönetici giriş yapar, etkinlik oluşturur; koordinatör onaylar; öğrenci başvurur; yönetici başvuruyu kabul eder; öğrenci kabul durumunu görür.

## 13. Deployment

Procfile, Gunicorn'u şu komutla başlatır:

```text
gunicorn --workers 1 --bind 0.0.0.0:$PORT --access-logfile - --error-logfile - run:app
```

Üretimde en az şu ayarlar kontrol edilmelidir:

- `ENVIRONMENT=production`
- Güçlü ve kalıcı `SECRET_KEY`
- PostgreSQL `DATABASE_URL`
- HTTPS için `SESSION_COOKIE_SECURE=true`
- Demo seed'in kapalı olması
- Kalıcı veritabanı ve dosya depolama
- `/healthz` sonucunun 200 dönmesi

Render'ın geçici dosya sistemi SQLite ve yüklenen görseller için kalıcı değildir. Üretimde PostgreSQL veya kalıcı disk kullanılmalıdır.

## 14. Sunumda arka ucu anlatma metni

> Arka uç tarafında Flask kullandık. Uygulama, uygulama fabrikası yapısıyla başlatılıyor; böylece test ve üretim yapılandırmalarını ayırabiliyoruz. SQLAlchemy ile kullanıcı, kulüp, etkinlik ve başvuru modellerini ilişkisel olarak tanımladık. API uç noktalarını blueprint'lere ayırdık. Her işlemden önce oturum, rol ve kaynak sahipliği kontrol ediliyor. Etkinlik oluşturulduğunda doğrudan yayınlanmıyor; `pending` durumunda koordinatör onayına gidiyor. Öğrenci yalnızca onaylanan etkinliklere başvurabiliyor. Başvurular da ayrıca kulüp yöneticisi veya koordinatör tarafından değerlendiriliyor. Böylece etkinlik onayı ile katılımcı başvuru onayını birbirinden ayırmış olduk.

> Güvenlik tarafında parolaları özetlenmiş biçimde saklıyoruz, oturum çerezi kullanıyoruz, başarısız girişleri sınırlıyoruz ve kaynak sahipliğini kontrol ediyoruz. Örneğin kulüp yöneticisi URL'yi değiştirerek başka bir kulübün etkinliğine erişemiyor; arka uç bunu tekrar kontrol edip 403 döndürüyor. Veritabanı değişiklikleri geçiş sistemiyle yönetiliyor, testlerde ise izole SQLite veritabanları kullanılıyor.

## 15. Bilinen sınırlamalar ve sonraki işler

- QR kodla yoklama henüz yok.
- SMTP yapılandırılmadığında parola sıfırlama e-postası gönderilemez.
- Canlı ortamda yüksek trafik ve eşzamanlılık ayrıca ölçülmelidir.
- Demo parolaları gerçek üretim parolası olarak kullanılmamalıdır.
- Deployment sonrası migration, health check ve kritik kullanıcı akışı tekrar çalıştırılmalıdır.

