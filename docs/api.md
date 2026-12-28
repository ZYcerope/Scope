# Panduan API

Awalan API adalah `/v1`. Scope 0.1.8-smaga hanya menyediakan endpoint backend dan tidak melayani antarmuka pengguna.

## Autentikasi

Rute observasi butuh token bearer JWT dari penyedia identitas tepercaya. Scope memeriksa tanda tangan HS256, issuer, audience, masa berlaku, klaim `iat`, subjek, peran yang diizinkan, dan umur maksimal token (`SCOPE_JWT_MAX_LIFETIME_SECONDS`, bawaan 86400 detik).

Versi ini belum punya pendaftaran pengguna, reset kata sandi, atau penerbitan token. Siklus hidup identitas di produksi tetap tanggung jawab penyedia identitas yang sudah ditelaah.

Autentikasi gagal dibalas `401` dengan header `WWW-Authenticate: Bearer`. Peran yang tidak diizinkan dibalas `403`.

## Pembatas laju

Permintaan dibatasi per alamat klien memakai token bucket. Bawaannya 120 permintaan per 60 detik. Endpoint liveness bebas dari batas. Respons yang diterima membawa `X-RateLimit-Limit` dan `X-RateLimit-Remaining`. Permintaan yang ditolak dibalas `429` dengan `Retry-After` dan header batas yang sama.

Atur lewat `SCOPE_RATE_LIMIT_ENABLED`, `SCOPE_RATE_LIMIT_REQUESTS`, dan `SCOPE_RATE_LIMIT_WINDOW_SECONDS`.

## Kompresi dan header keamanan

Respons di atas 1024 byte dikompres dengan GZip bila klien mengirim `Accept-Encoding: gzip`.

Setiap respons membawa `X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`, `Cross-Origin-Resource-Policy`, dan `Content-Security-Policy` yang ketat. Produksi menambah `Strict-Transport-Security`.

## Health

~~~http
GET /v1/health/live
~~~

Mengembalikan status proses, mesin komputasi native, dan status YOLO26. Contoh:

~~~json
{
  "status": "ok",
  "native_compute": "rust",
  "detection_engine": "yolo26",
  "detection_model": "yolo26n.pt",
  "detection_status": "ready"
}
~~~

Nilai mesin native adalah `rust` atau `python_fallback`. Status deteksi bisa `ready`, `disabled`, atau `unavailable`.

~~~http
GET /v1/health/ready
~~~

Menjalankan query kesiapan database. Ini tidak membuktikan layanan model berikutnya siap.

## Kapabilitas

~~~http
GET /v1/capabilities
~~~

Melaporkan fitur teknis, mesin native aktif, `native_capabilities`, `detection_enabled`, `detection_engine`, `detection_model`, `detection_status`, `detection_reason`, status pembatas laju, versi analisis, status registri model, dan kapabilitas diagnosis serta pengobatan yang dimatikan.

`native_capabilities` berisi fungsi native yang tersedia: `vision_metrics`, `extended_metrics`, dan `histogram_summary`. Dua field lama `extended_cv_metrics` dan `perceptual_hash_kernel` sudah dihapus di 0.1.8-smaga karena hanya mengulang informasi yang sama.

## Buat observasi

~~~bash
curl -X POST "http://localhost:8000/v1/observations" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "consent_to_processing=true" \
  -F "consent_version=scope-observation-consent-v1" \
  -F "site_code=left_thumb" \
  -F "file=@sample-image.jpg"
~~~

Respons memuat ID observasi, waktu, kode lokasi, dimensi gambar, metrik kualitas, sinyal kualitas, skor, hash perseptual, versi analisis, dan deteksi YOLO26.

Field metrik:

| Field | Arti |
|---|---|
| `brightness_mean` | Rata-rata luminans Rec. 709 pada thumbnail analisis, 0–255 |
| `contrast_stddev` | Simpangan baku luminans |
| `edge_strength_mean` | Rata-rata besar gradien Sobel |
| `sharpness_laplacian` | Varians Laplacian 4 tetangga |
| `edge_density` | Porsi piksel dalam dengan gradien minimal 32 |
| `colorfulness` | Statistik colorfulness Hasler-Süsstrunk |
| `luminance_entropy` | Entropi Shannon histogram luminans 256 bin, dalam bit |
| `shadow_clip_ratio` | Porsi piksel dengan luminans terbulat di bawah 8 |
| `highlight_clip_ratio` | Porsi piksel dengan luminans terbulat di atas 247 |
| `quality_score` | Skor kualitas tangkapan teknis, 0–100 |
| `perceptual_hash` | 16 karakter heksadesimal dari dHash 64 bit |
| `analysis_version` | Versi pipeline, `cv-3` |

Field deteksi:

| Field | Arti |
|---|---|
| `detections[].class_id` | ID kelas dari model |
| `detections[].class_name` | Nama kelas dari metadata model |
| `detections[].confidence` | Keyakinan deteksi, 0–1 |
| `detections[].bbox` | `[x_min, y_min, x_max, y_max]` ternormalisasi 0–1 terhadap gambar asli |

Setiap nilai `bbox` divalidasi harus di antara 0 dan 1. Deteksi adalah keluaran model teknis. Model bawaan `yolo26n.pt` dilatih di COCO dan tidak mendeteksi gangguan kuku.

Kalau `SCOPE_YOLO_ENABLED=true` dan model gagal dimuat atau memproses gambar, endpoint membalas `503` dengan pesan aman. Cek `detection_status` dan `detection_reason` di `/v1/health/live` atau `/v1/capabilities`.

Nilai sinyal kualitas: `low_resolution`, `underexposed`, `overexposed`, `low_contrast`, `blurry`, `flat_texture`, `shadow_clipping`, `highlight_clipping`, dan `uneven_illumination`. Gate bernilai `basic_checks_passed` bila tidak ada sinyal dan `recapture_recommended` bila ada.

Nama berkas dan header MIME dari klien tidak dipercaya. Tanda tangan biner dicek sebelum decode. Hanya JPEG, PNG, dan WebP yang diterima. Berkas animasi atau multi-frame, format yang tidak cocok, berkas kebesaran, dan gambar di atas batas piksel ditolak.

Setiap observasi juga menyimpan dokumen pengukuran lanjutan: bentuk tonal, ringkasan histogram, estimasi noise, blockiness, statistik sudut, fitur tekstur LBP dan GLCM, statistik hue, serta dHash dan aHash. Semua itu heuristik tangkapan teknis.

Byte gambar asli tidak disimpan.

## Daftar observasi

~~~http
GET /v1/observations?site_code=left_thumb&limit=50&offset=0
Authorization: Bearer YOUR_ACCESS_TOKEN
~~~

Hanya catatan milik subjek token yang dikembalikan.

## Lini masa per lokasi

~~~http
GET /v1/observations/timeline?site_code=left_thumb&limit=50
Authorization: Bearer YOUR_ACCESS_TOKEN
~~~

Lini masa diurutkan dari tertua ke terbaru. `brightness_delta` dan `contrast_delta` membandingkan sifat teknis antara dua tangkapan. `perceptual_distance` adalah jarak Hamming (0–64) antara hash perseptual berurutan. Ini bukan skor perkembangan medis.

## Baca satu observasi

~~~http
GET /v1/observations/OBSERVATION_UUID
Authorization: Bearer YOUR_ACCESS_TOKEN
~~~

Catatan milik subjek lain dianggap tidak ada dan dibalas 404.
