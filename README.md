<div align="center">

# EventFlow

### Üniversite etkinlikleri, tek bir akışta.

Öğrenciler için etkinlik keşfi ve başvuru; kulüpler için etkinlik yönetimi; koordinatörler için değerlendirme ve onay süreçleri.

[![Canlı Uygulama](https://img.shields.io/badge/Canlı_Uygulama-EventFlow-183B56?style=for-the-badge)](https://eventflow-jdi0.onrender.com)
[![Kaynak Kod](https://img.shields.io/badge/Kaynak_Kod-GitHub-24292F?style=for-the-badge&logo=github)](https://github.com/damlaornek/eventflow)

**Ders:** ÖYG-213 — Yapay Zekâ Destekli Yazılım Geliştirme  
**Proje:** EventFlow  
**Ekip:** Damla Nur Örnek · Çağatay Karakurt · Muhammed Fatih Karaca  
**Bölüm:** Büyük Veri Analistliği

</div>

---

## Proje Hakkında

EventFlow, üniversite kulüplerinin etkinlik oluşturma ve yönetim süreçleriyle öğrencilerin etkinlik keşfetme ve başvuru işlemlerini aynı platformda buluşturan web tabanlı bir etkinlik yönetim sistemidir.

Üniversite topluluklarında etkinlik duyurularının, başvuruların ve onay süreçlerinin farklı kanallarda yürütülmesi bilgi takibini zorlaştırabilir. EventFlow; bu adımları rol tabanlı, izlenebilir ve merkezi bir iş akışında bir araya getirmeyi amaçlar.

**Canlı uygulama:** [https://eventflow-jdi0.onrender.com](https://eventflow-jdi0.onrender.com)  
**Kaynak kod:** [GitHub deposu](https://github.com/damlaornek/eventflow)  
**Varsayılan dal:** `main`

## Kullanıcı Rolleri ve İş Akışı

| Rol | Temel yetkiler |
|---|---|
| **Öğrenci** | Onaylanmış etkinlikleri keşfeder, etkinlik detaylarını görüntüler, başvuru yapar ve başvuru durumunu takip eder. |
| **Kulüp yöneticisi** | Sorumlu olduğu kulüp adına etkinlik oluşturur ve düzenler; etkinliğe gelen öğrenci başvurularını değerlendirir. |
| **Koordinatör** | Etkinlikleri inceler, yayına alınması için onaylar veya reddeder; kulüp ve kullanıcı yönetimi işlemlerini yürütür. |

### Etkinlikten katılıma

1. **Etkinlik oluşturma:** Kulüp yöneticisi etkinlik bilgilerini girerek değerlendirmeye gönderir.
2. **Koordinatör onayı:** Koordinatör etkinliği inceler; onaylar veya gerekçesiyle reddeder.
3. **Öğrenci başvurusu:** Onaylanan etkinlik öğrenciler tarafından görüntülenebilir ve başvuruya açılır.
4. **Başvuru değerlendirme:** Kulüp yöneticisi veya yetkili koordinatör başvuruyu kabul eder ya da reddeder.
5. **Durum takibi:** Öğrenci kendi panelinden başvurusunun güncel durumunu takip eder.

> Etkinliğin yayınlanma onayı ile öğrencinin etkinliğe yaptığı başvurunun onayı birbirinden ayrı süreçlerdir.

## Öne Çıkan Özellikler

- Rol tabanlı kayıt, oturum açma ve yetkilendirme
- Etkinlik listeleme, arama, detay görüntüleme ve sayfalama API desteği
- Kulüp yöneticisi tarafından etkinlik oluşturma, düzenleme ve silme
- Koordinatör tarafından etkinlik onaylama ve reddetme
- Öğrenciler için etkinlik başvurusu ve başvuru geçmişi
- Kulüp yöneticisi ve koordinatör için başvuru değerlendirme
- Kulüp listeleme, kulüp bilgilerini düzenleme ve yönetici atama
- Kulüp logo ve banner görsellerini yükleme
- Kullanıcı hesabı etkinleştirme/pasifleştirme ve denetim kayıtları
- Destek talebi yönetimi
- Parola sıfırlama akışı için SMTP yapılandırma desteği
- Sağlık kontrolü endpoint'i: /healthz

**MVP kapsamı dışında:** QR kod ile etkinlik yoklama özelliği bu sürümde bulunmamaktadır.

## Teknoloji Yığını

| Katman | Kullanılan teknolojiler |
|---|---|
| Programlama dili | Python |
| Web çatısı | Flask |
| ORM ve veritabanı katmanı | Flask-SQLAlchemy, SQLAlchemy |
| Şema/migration altyapısı | Flask-Migrate, Alembic ve uygulama şema yardımcıları |
| Veritabanı | SQLite (yerel geliştirme), PostgreSQL bağlantı desteği |
| Arayüz | HTML, CSS, Jinja2, JavaScript |
| Üretim sunucusu | Gunicorn |
| Test | pytest, Flask test client, Postman/Newman |
| Sürüm kontrolü | Git, GitHub |
| Yayın ortamı | Render |

## Ekranlar ve Kullanım

Uygulama, kullanıcı rolüne göre ilgili akışa yönlendirir:

- **Genel alan:** Ana sayfa, kulüpler ve etkinliklerin keşfi
- **Öğrenci alanı:** Etkinlikler, etkinlik detayları, başvurularım
- **Kulüp yöneticisi alanı:** Kulüp etkinlikleri, etkinlik yönetimi ve başvuru değerlendirme
- **Koordinatör alanı:** Etkinlik onayları, kulüp/kullanıcı yönetimi ve destek süreçleri

## Yerel Kurulum

### Gereksinimler

- Python 3.11 veya üzeri
- Git
- Güncel bir web tarayıcısı

### 1. Depoyu klonlayın

~~~bash
git clone https://github.com/damlaornek/eventflow.git
cd eventflow
~~~

Projenin güncel ve birleştirilmiş teslim sürümü `main` dalında tutulur. Depoyu klonladığınızda varsayılan dalı kullanmanız yeterlidir:

~~~bash
git checkout main
~~~

### 2. Sanal ortam oluşturun

**Windows PowerShell:**

~~~powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
~~~

**macOS / Linux:**

~~~bash
python3 -m venv .venv
source .venv/bin/activate
~~~

### 3. Bağımlılıkları yükleyin

Geliştirme ve test bağımlılıklarıyla kurulum:

~~~bash
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
~~~

Yalnızca temel uygulama bağımlılıkları için:

~~~bash
pip install -r requirements.txt
~~~

### 4. Ortam dosyasını hazırlayın

**Windows PowerShell:**

~~~powershell
Copy-Item .env.example .env
~~~

**macOS / Linux:**

~~~bash
cp .env.example .env
~~~

.env dosyasında en azından yerel geliştirme için SECRET_KEY değerini değiştirin. Varsayılan veritabanı SQLite'tır; yerel hızlı başlangıç için ayrıca veritabanı sunucusu kurmanız gerekmez.

Önemli ortam değişkenleri:

| Değişken | Açıklama |
|---|---|
| SECRET_KEY | Oturum güvenliği için gizli anahtar. Üretimde güçlü ve kalıcı olmalıdır. |
| DATABASE_URL | Veritabanı bağlantısı. Varsayılan yerel SQLite kullanır. |
| ENVIRONMENT | Çalışma ortamı: development veya production. |
| UNIVERSITY_EMAIL_DOMAIN | Yeni öğrenci kayıtlarında kabul edilen e-posta alanı. Varsayılan: anadolu.edu.tr. |
| SESSION_COOKIE_SECURE | HTTPS üretim ortamında true olmalıdır. |
| INSTANCE_PATH | Veritabanı ve yüklenen dosyalar için kalıcı dizin ayarı. |
| SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, SMTP_USE_TLS | Parola sıfırlama ve e-posta işlevleri için SMTP ayarları. |

### 5. Uygulamayı başlatın

~~~bash
python run.py
~~~

Tarayıcıda yerel geliştirme sunucusunu açın:

[http://127.0.0.1:5000](http://127.0.0.1:5000)

Bu adres yalnızca uygulamayı kendi bilgisayarınızda çalıştırdığınızda kullanılır. Yayındaki sürümün adresi [EventFlow canlı uygulamasıdır](https://eventflow-jdi0.onrender.com).

Uygulama fabrikası başlangıçta gerekli tabloları ve uygulama şema uyarlamalarını hazırlar.

### 6. Yerel demo verilerini oluşturun (isteğe bağlı)

İzole yerel geliştirme ortamında örnek kullanıcılar, kulüp ve etkinlikler oluşturmak için:

~~~bash
python seed.py
~~~

Seed işlemi mevcut demo hesaplarının parola/rol bilgilerini de güncelleyebilir. Bu nedenle yalnızca yerel veya özel test veritabanında çalıştırın.

- Üretim ortamında seed varsayılan olarak engellenir.
- Gerçek kullanıcı verisi bulunan canlı veritabanında çalıştırmayın.
- Demo parolalarını ortam değişkenleriyle belirleyin: SEED_COORDINATOR_PASSWORD, SEED_MANAGER_PASSWORD, SEED_STUDENT_PASSWORD.
- Gerçek parola ve gizli anahtarları GitHub'a veya teslim dokümanlarına eklemeyin.

## Testler

Geliştirme bağımlılıklarını yükledikten sonra proje kök dizininde:

~~~bash
python -m pytest -q
~~~

JavaScript dosyalarının sözdizimi kontrolü için Node.js kuruluysa:

~~~bash
node --check app/static/js/manager.js
~~~

### Kayıtlı test sonuçları

19 Aralık 2026 tarihli yerel test raporunda aşağıdaki sonuçlar kayıt altına alınmıştır:

| Test | Kayıtlı sonuç |
|---|---:|
| Otomatik testler | 44/44 başarılı |
| Postman/Newman | 26 istek, 28 assertion, 0 başarısız |
| SQLite migration/şema kontrolü | Başarılı |
| pip check | Sorun yok |
| git diff --check | Başarılı |
| Yönetici JavaScript sözdizimi kontrolü | Başarılı |

Bu sonuçlar raporun oluşturulduğu yerel test ortamına aittir; canlı ortamda tüm senaryoların her deploy sonrasında yeniden test edildiği anlamına gelmez. Ayrıntılar için [Test Raporu](docs/TEST_RAPORU.md) dosyasına bakın.

## API ve Teknik Dokümantasyon

| Doküman | İçerik |
|---|---|
| [Sistem Mimarisi ve ER Diyagramı](docs/SISTEM.md) | Mimari, veri modeli, ilişkiler ve rol/yetki matrisi |
| [API Sözleşmesi](docs/API.md) | Endpoint'ler, istek/yanıt örnekleri, yetkiler ve Postman kullanımı |
| [Test Raporu](docs/TEST_RAPORU.md) | Otomatik testler, tarayıcı kabul kontrolleri ve bilinen sınırlamalar |
| [Deployment Rehberi](docs/DEPLOY.md) | Render yapılandırması, kalıcı veri ve canlı kabul adımları |
| [Demo Rehberi](docs/DEMO.md) | Sunum ve canlı demo akışı |
| [Kulüp Görselleri](docs/club-images.md) | Logo/banner yükleme notları |
| [Postman Koleksiyonu](docs/EventFlow.postman_collection.json) | API istekleriyle manuel/otomatik akış kontrolü |

## Proje Yapısı

~~~text
eventflow/
├── app/
│   ├── routes/          # Flask sayfa ve API rotaları
│   ├── templates/       # Jinja2 HTML şablonları
│   ├── static/          # CSS, JavaScript ve görseller
│   ├── models.py        # Veritabanı modelleri
│   ├── schema.py        # Şema uyarlama yardımcıları
│   └── extensions.py    # Flask eklentileri
├── docs/                # Sistem, API, test ve deployment dokümanları
├── migrations/          # Alembic migration dosyaları
├── tests/               # Otomatik testler
├── config.py            # Ortam ve uygulama yapılandırması
├── run.py               # Uygulama giriş noktası
├── seed.py              # Yerel demo verisi oluşturma
├── requirements.txt     # Temel bağımlılıklar
├── requirements-dev.txt # Test/geliştirme bağımlılıkları
├── requirements-prod.txt# Üretim sunucusu bağımlılıkları
└── Procfile             # Üretim başlangıç komutu
~~~

## Yayın ve Deployment

Canlı uygulama Render üzerinde yayınlanmaktadır:

**https://eventflow-jdi0.onrender.com**

Üretim başlangıç komutu Procfile içinde tanımlıdır. Render yapılandırmasında:

- Build komutu: pip install -r requirements-prod.txt
- Start komutu: Procfile içindeki Gunicorn komutu
- Health check yolu: /healthz

Üretimde ENVIRONMENT=production, FLASK_DEBUG=0, güçlü bir SECRET_KEY ve HTTPS için SESSION_COOKIE_SECURE=true ayarlanmalıdır.

**Veri kalıcılığı uyarısı:** Render'ın geçici dosya sistemi üzerinde tutulan SQLite veritabanı ve yüklenen görseller yeniden başlatma/deploy sonrasında kaybolabilir. Kalıcı disk veya uygun bir PostgreSQL ve dosya depolama yapılandırması yapılmadan üretim verisinin kalıcı olduğu varsayılmamalıdır. Ayrıntılı adımlar [Deployment Rehberi](docs/DEPLOY.md) içindedir.

## Güvenlik ve Gizli Bilgiler

- Parolalar düz metin yerine hash olarak saklanır.
- Oturum tabanlı kimlik doğrulama ve rol bazlı sunucu kontrolleri kullanılır.
- HTML form işlemlerinde CSRF koruması bulunur.
- Giriş denemeleri için sınırlandırma uygulanır.
- Kullanıcı/etkinlik/kulüp işlemlerinde rol ve kaynak sahipliği kontrolleri yapılır.
- Üretim ortamında demo seed varsayılan olarak engellenir.
- .env, veritabanı dosyaları, gerçek parolalar, token'lar ve API anahtarları sürüm kontrolüne eklenmemelidir.

Bu maddeler uygulamadaki mevcut önlemlerin özetidir; bağımsız penetrasyon testi veya güvenlik sertifikası iddiası değildir.

## Bilinen Sınırlamalar

- QR kod ile katılım/yoklama bu MVP sürümünde bulunmaz.
- SMTP ayarları yapılmadığında e-posta gönderimi gerektiren parola sıfırlama akışı tamamlanamaz.
- PostgreSQL, Linux üretim ortamı, eşzamanlı yüksek trafik ve yeniden başlatma sonrası veri kalıcılığı ayrıca canlı ortamda doğrulanmalıdır.
- Bazı arayüz listelerinde sayfalama deneyimi API desteğinin tamamını henüz kullanmayabilir.
- Bazı kulüp tanıtım alanları örnek/mock verilerle desteklenmektedir.

Bilinen sınırlamaların güncel listesi [Test Raporu](docs/TEST_RAPORU.md) içinde tutulur.

## Ekip

| İsim | Bölüm |
|---|---|
| Damla Nur Örnek | Büyük Veri Analistliği |
| Çağatay Karakurt | Büyük Veri Analistliği |
| Muhammed Fatih Karaca | Büyük Veri Analistliği |

## Ekip ve İş Bölümü

Proje geliştirme süreci ekip üyelerinin sorumluluk alanlarına göre yürütülmüştür:

- **Damla Nur Örnek — Frontend ve kullanıcı deneyimi:** HTML, CSS ve JavaScript ile kullanıcı arayüzlerinin geliştirilmesi; öğrenci, kulüp yöneticisi ve koordinatör ekranlarının hazırlanması; arayüzlerin backend API'leriyle entegre edilmesi ve kullanıcı akışlarının düzenlenmesi.
- **Çağatay Karakurt — Backend ve veritabanı:** Flask tabanlı sunucu tarafı uygulamanın geliştirilmesi; API uç noktalarının hazırlanması; veritabanı modelleri ve işlemlerinin oluşturulması; kimlik doğrulama, rol/yetki kontrolleri ve etkinlik/başvuru iş kurallarının uygulanması.
- **Muhammed Fatih Karaca — Entegrasyon, test ve dokümantasyon:** Uygulama bileşenlerinin entegrasyon sürecinin yürütülmesi; API ve otomatik testlerin hazırlanması/uygulanması; hata ve kalite kontrollerinin yapılması; sistem, API, test ve dağıtım dokümantasyonunun hazırlanması ve yayın/teslim sürecine destek verilmesi.

---

<div align="center">

**EventFlow — Üniversite toplulukları için daha düzenli, erişilebilir ve takip edilebilir etkinlik süreçleri.**

[Canlı Uygulamayı Aç](https://eventflow-jdi0.onrender.com) · [GitHub Kaynak Kodları](https://github.com/damlaornek/eventflow)

ÖYG-213 · Yapay Zekâ Destekli Yazılım Geliştirme

</div>
