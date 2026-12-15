"""Demo student applications linked to the shared event mock collection."""

APPLICATION_STATUS = {
    # ``submitted`` matches the initial EventApplication model value.
    "submitted": {"label": "Beklemede", "filter": "pending", "style": "pending"},
    "accepted": {"label": "Kabul edildi", "filter": "accepted", "style": "approved"},
    "rejected": {"label": "Reddedildi", "filter": "rejected", "style": "rejected"},
}

APPLICATION_FILTERS = [
    {"key": "all", "label": "Tümü"},
    {"key": "pending", "label": "Beklemede"},
    {"key": "accepted", "label": "Kabul edildi"},
    {"key": "rejected", "label": "Reddedildi"},
]

# Temporary sample records only. No application is persisted or submitted.
DEMO_APPLICATIONS = [
    {"id": 501, "event_id": 101, "status": "submitted", "applied_at": "08 Aralık 2026"},
    {"id": 502, "event_id": 102, "status": "accepted", "applied_at": "05 Aralık 2026"},
    {"id": 503, "event_id": 103, "status": "rejected", "applied_at": "02 Aralık 2026"},
    {"id": 504, "event_id": 104, "status": "submitted", "applied_at": "10 Aralık 2026"},
    {"id": 505, "event_id": 105, "status": "accepted", "applied_at": "11 Aralık 2026"},
    {"id": 506, "event_id": 106, "status": "rejected", "applied_at": "12 Aralık 2026"},
]
