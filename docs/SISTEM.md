# EventFlow - sistem ve rol dokümanı

Kaynak: `origin/cagatay-backend`, başlangıç commit'i `92394e2`.
Bu dal `damla-frontend` dalını içerir. `main` ve `integration` aynı tamamlanma seviyesinde değildir.

PDF'deki iki rol yerine uygulamanın üç rolü vardır: öğrenci (`student`), kulüp yöneticisi (`club_manager`), koordinatör (`coordinator`). İki ayrı onay bulunur: koordinatör etkinliği yayına alır; kulüp yöneticisi veya koordinatör öğrenci başvurusunu onaylar.

## Mimari

```mermaid
flowchart LR
    B[Tarayıcı: HTML / CSS / JavaScript] --> F[Flask sayfaları ve JSON API]
    F --> S[SQLAlchemy]
    S --> D[(SQLite veya PostgreSQL)]
    F --> I[instance/club-images: logo ve banner]
    F -. SMTP yapılandırılırsa .-> M[E-posta sunucusu]
```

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
        datetime created_at
    }
    clubs {
        int id PK
        string name UK
        int manager_id FK,UK
        string description
        string president_name
        string vice_president_name
        json board_members
        string logo_path
        string banner_path
    }
    events {
        int id PK
        int club_id FK
        string title
        string description
        string location
        datetime starts_at
        int capacity
        string status
        string rejection_reason
        datetime created_at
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
        string name
        string email
        string subject
        string message
        string status
        datetime created_at
    }
    password_reset_tokens {
        int id PK
        int user_id FK
        string token_hash UK
        datetime expires_at
        datetime used_at
        datetime created_at
    }
    audit_logs {
        int id PK
        int actor_id FK
        string action
        string target_type
        int target_id
        json detail
        datetime created_at
    }
    login_attempts {
        int id PK
        string ip_address
        string email
        int attempt_count
        datetime first_attempt_at
        datetime locked_until
    }
```

`(event_id, student_id)` ve `(ip_address, email)` çiftleri benzersizdir.
`manager_id` nullable ve benzersizdir: kulübün henüz yöneticisi olmayabilir; bir kullanıcı en fazla bir kulüp yönetir. `login_attempts` e-posta/IP ile izlenir, kullanıcıya foreign key içermez. `audit_logs.target_id` polymorphic hedef olduğundan foreign key değildir.

Bu Mermaid bloğu GitHub'da diyagram olarak görünür. diagrams.net'te Mermaid ekleme özelliğiyle de içe aktarılabilir.

## Yetki matrisi

| İşlem | Ziyaretçi | Öğrenci | Kulüp yöneticisi | Koordinatör |
|---|---|---|---|---|
| Onaylı etkinlik listesi | Evet | Evet | API kendi kulübüyle sınırlı | Tümü |
| Bekleyen etkinlik | Hayır | Hayır | Kendi kulübü | Tümü |
| Etkinlik oluştur/düzenle/sil | Hayır | Hayır | Kendi kulübü | Evet |
| Etkinlik onay/red | Hayır | Hayır | Hayır | Evet |
| Etkinliğe başvur | Hayır | Evet | Hayır | Hayır |
| Kendi başvurularını gör | Hayır | Evet | Hayır | Hayır |
| Başvuru listele/onayla/reddet | Hayır | Hayır | Kendi kulübü | Tümü |
| Kulüp içe aktar/yönetici ata | Hayır | Hayır | Hayır | Evet |
| Kulüp açıklaması/görseli | Hayır | Hayır | Kendi kulübü | Tümü |
| Kullanıcı durumu/audit/destek yönetimi | Hayır | Hayır | Hayır | Evet |

## Kabul edilecek ana akış

1. Yönetici gelecekteki bir etkinliği oluşturur: `pending`.
2. Koordinatör etkinliği `approved` yapar. Red için açıklama gerekir.
3. Öğrenci etkinliğe başvurur: `submitted`.
4. Kulüp yöneticisi veya koordinatör başvuruyu `approved` / `rejected` yapar.
5. Öğrenci başvurularında güncel durum görünür.

Kontenjanı yalnızca **onaylı başvurular** tüketir. Bekleyen başvurular koltuk ayırmaz. Aynı öğrenci/etkinlik için ikinci başvuru reddedilir. Yönetici onaylı etkinliği düzenlerse etkinlik tekrar `pending` olur.
