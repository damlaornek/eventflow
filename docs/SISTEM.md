# EventFlow - Sistem Mimarisi ve Rol Dokümanı

Bu belge, GitHub deposunun teslim için birleştirilmiş `main` dalındaki uygulama yapısını özetler.

## Genel mimari

```mermaid
flowchart LR
    U[Tarayıcı] --> V[HTML / CSS / JavaScript]
    V --> F[Flask sayfaları ve JSON API]
    F --> O[SQLAlchemy ORM]
    O --> D[(SQLite / PostgreSQL)]
    F --> I[Instance dosyaları: kulüp görselleri]
    F -. SMTP yapılandırılırsa .-> M[E-posta sunucusu]
```

## Kullanıcı rolleri

| Rol | Sistem içi rol | Sorumluluk |
|---|---|---|
| Öğrenci | `student` | Onaylanmış etkinlikleri keşfeder, başvuru yapar ve başvuru durumunu takip eder. |
| Kulüp yöneticisi | `club_manager` | Sorumlu olduğu kulüp adına etkinlik oluşturur/düzenler ve başvuruları değerlendirir. |
| Koordinatör | `coordinator` | Etkinlikleri yayına almadan önce inceler; kulüp ve kullanıcı yönetimini yürütür. |

## Temel iş akışı

1. Kulüp yöneticisi etkinlik oluşturur ve değerlendirmeye gönderir.
2. Koordinatör etkinliği onaylar veya gerekçesiyle reddeder.
3. Onaylanan etkinlik öğrenciler tarafından görüntülenebilir.
4. Öğrenci etkinliğe başvurur.
5. Kulüp yöneticisi veya yetkili koordinatör başvuruyu kabul/reddeder.
6. Öğrenci kendi panelinde başvuru durumunu takip eder.

Etkinliğin yayına alınma onayı ile öğrencinin etkinliğe yaptığı başvurunun değerlendirilmesi iki ayrı süreçtir.

## Veri modeli

Temel varlıklar:
- `users`: kullanıcı adı, e-posta, parola özeti, rol ve hesap aktifliği
- `clubs`: kulüp bilgileri, yönetici ilişkisi, logo ve banner yolları
- `events`: kulüp ilişkisi, etkinlik bilgileri, tarih, kapasite ve yayın durumu
- `event_applications`: öğrenci-etkinlik ilişkisi ve başvuru durumu
- `support_tickets`: destek talepleri
- `password_reset_tokens`: parola sıfırlama token özetleri ve geçerlilik bilgisi
- `audit_logs`: aktör ve gerçekleştirilen işlem kayıtları
- `login_attempts`: başarısız giriş denemeleri için sınırlandırma kayıtları

## ER diyagramı

```mermaid
erDiagram
    users o|--o| clubs : manages
    clubs ||--o{ events : owns
    users ||--o{ event_applications : applies
    events ||--o{ event_applications : receives
    users o|--o{ support_tickets : opens
    users ||--o{ password_reset_tokens : requests
    users o|--o{ audit_logs : acts

    users {
      int id PK
      string full_name
      string email UK
      string password_hash
      string role
      boolean is_active
    }
    clubs {
      int id PK
      string name UK
      int manager_id FK
      string description
      string logo_path
      string banner_path
    }
    events {
      int id PK
      int club_id FK
      string title
      datetime starts_at
      int capacity
      string status
    }
    event_applications {
      int id PK
      int event_id FK
      int student_id FK
      string status
      datetime created_at
    }
    support_tickets {
      int id PK
      int user_id FK
      string subject
      string status
    }
    password_reset_tokens {
      int id PK
      int user_id FK
      string token_hash UK
      datetime expires_at
    }
    audit_logs {
      int id PK
      int actor_id FK
      string action
      string target_type
      int target_id
    }
```

## Yetki matrisi

| İşlem | Ziyaretçi | Öğrenci | Kulüp yöneticisi | Koordinatör |
|---|---:|---:|---:|---:|
| Herkese açık etkinlik/kulüp sayfaları | ✓ | ✓ | ✓ | ✓ |
| Etkinliğe başvurma | — | ✓ | — | — |
| Kendi başvurularını görüntüleme | — | ✓ | — | — |
| Etkinlik oluşturma/düzenleme | — | — | Kendi kulübü | ✓ |
| Etkinlik yayın onayı | — | — | — | ✓ |
| Kendi kulübünün başvurularını değerlendirme | — | — | ✓ | ✓ |
| Kulüp ve yönetici atama | — | — | — | ✓ |
| Kullanıcı ve destek yönetimi | — | — | — | ✓ |

## Güvenlik yaklaşımı

Uygulamada parola hashleme, oturum tabanlı kimlik doğrulama, CSRF/Origin kontrolleri, rol ve kaynak sahipliği kontrolleri, giriş denemesi sınırlandırması ve üretimde demo seed koruması bulunur. Bu açıklama bağımsız penetrasyon testi veya güvenlik sertifikası iddiası değildir.
