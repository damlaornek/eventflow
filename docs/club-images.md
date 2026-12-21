# Official club images

The local club catalog images are copied from Anadolu University's official
student-clubs pages. The source URLs and club names are recorded in
`app/mock_data/official_club_images.json`. Images are served from the app's
static files so pages do not depend on the university CDN at runtime.

The official page currently uses the same generic university emblem for
Yeniler Kulübü and Zeka Oyunları Kulübü rather than club-specific logos. Those
two entries are intentionally omitted; the catalog uses its initials fallback
until the clubs publish distinct images.

To refresh the local copies, run:

```powershell
py -3.13 scripts\download_club_images.py
```

The downloader verifies HTTPS source hosts, image signatures, and a 5 MiB
maximum per file before writing to `app/static/images/clubs`.
