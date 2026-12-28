# Arsitektur

## Tujuan desain

Scope adalah monolit modular dengan batas yang jelas antara HTTP, autentikasi, domain, database, orkestrasi computer vision, deteksi YOLO26, dan komputasi native. Repositori ini backend saja: tidak ada frontend, template, atau kode tampilan. Versi saat ini `0.1.8-smaga`.

Proyek ini tidak memakai microservice. Satu API yang bisa di-deploy lebih mudah dirawat, sementara batas antarmodul tetap dijaga supaya bagian bisa dipisah nanti kalau beban memang menuntut.

## Alur pemrosesan

1. Token bearer menentukan subjek. Tanda tangan, issuer, audience, peran, klaim wajib, dan umur token harus lolos.
2. Permintaan membawa izin proses, versi izin, dan kode lokasi kuku.
3. Middleware menerapkan pembatas laju token bucket per alamat klien, kecuali endpoint liveness.
4. Kunci sidik jari diperiksa lebih dulu. Kalau belum diatur, permintaan langsung ditolak dengan `503` sebelum gambar disentuh.
5. Panjang permintaan dicek dari header. Isi unggahan dibaca maksimal satu byte di atas batas.
6. Tanda tangan biner diperiksa sebelum decode. Hanya JPEG, PNG, dan WebP yang diterima, dan format Pillow harus sama.
7. Jumlah frame, dimensi, jumlah piksel, dan keterbacaan divalidasi. Orientasi EXIF diluruskan di memori.
8. Bila deteksi aktif, YOLO26 berjalan pada gambar RGB. Hasilnya dinormalkan ke koordinat 0–1 dan diurutkan berdasarkan keyakinan.
9. Thumbnail analisis dibuat dengan Lanczos memakai `SCOPE_VISION_ANALYSIS_MAX_EDGE`.
10. Kernel Rust dasar menghitung statistik luminans, gradien Sobel, varians Laplacian, colorfulness, saturasi, kontras lokal, dan keseimbangan eksposur dari buffer byte RGB sambil melepas GIL.
11. Kernel Rust lanjutan menghitung 22 metrik tambahan, dHash, dan aHash. Kernel histogram menghitung entropi 256 bin, rasio klip, median, dan persentil 5/95.
12. Kebijakan kualitas menghasilkan sinyal teknis, skor 0–100, dan nilai gate.
13. Byte gambar asli diberi sidik jari HMAC-SHA256 lalu dibuang.
14. Metadata observasi, metrik lanjutan, daftar deteksi, dan audit disimpan dalam satu transaksi. Nilai `created_at` diambil lewat `RETURNING`, jadi tidak ada SELECT tambahan setelah commit.

## Lapisan

### API

Mengurus rute, kontrak HTTP, validasi multipart, delta lini masa, dan skema respons. Pekerjaan berat seperti decode, YOLO26, dan Rust dikirim ke thread pool lewat semaphore di level aplikasi. Semaphore mencegah CPU jenuh dan event loop tetap bebas.

### Core

Mengurus verifikasi JWT, ID permintaan, log JSON terstruktur, dan pembatas laju. Pembatas laju membuang bucket yang sudah lama dan punya batas jumlah kunci.

### Domain

Mendefinisikan nama lokasi kuku, nama sinyal kualitas, nilai gate, dan versi analisis `cv-3` tanpa bergantung pada FastAPI atau SQLAlchemy.

### Services

Mengurus inspeksi gambar, sidik jari, dan kebijakan kualitas. Inspeksi memvalidasi seluruh payload, menjalankan deteksi bila ada, dan mengukur kualitas pada thumbnail terbatas. Sinyal kualitas adalah heuristik tangkapan, bukan fitur penyakit.

### Infrastructure

Mengurus sesi database async, model SQLAlchemy, transaksi repositori, dan siklus hidup engine. PostgreSQL memakai pool koneksi terbatas dengan pre-ping dan recycle. Kedua jenis engine memakai pool LIFO supaya koneksi hangat diambil lebih dulu. Engine dibuang saat aplikasi berhenti.

### Machine learning

#### Deteksi YOLO26

`src/scope_backend/ml/yolo.py` membungkus Ultralytics YOLO26. Model dimuat malas, satu instance di-cache per konfigurasi, dan prediksi diserialkan dengan kunci. Kalau model gagal dimuat atau gagal memproses gambar, detektor melempar `DetectionUnavailableError` dan rute observasi membalas `503`. Dengan begitu detektor yang hilang terlihat, bukan diam-diam mengembalikan daftar kosong.

Model bawaan `yolo26n.pt` adalah model COCO umum. Deteksi kuku khusus butuh model YOLO26 yang dilatih sendiri dan diatur lewat `SCOPE_YOLO_MODEL_PATH`. Bobot tidak ikut di repo. Keluaran deteksi tetap kotak objek teknis, bukan diagnosis.

#### Registri model klinis

Registri memeriksa manifes, mengurung jalur artefak di dalam direktori manifes, menghitung digest secara bertahap, dan memblokir inferensi yang belum disetujui. Hash artefak hanya kontrol integritas. Tidak ada bobot klinis yang disertakan dan tidak ada endpoint diagnosis.

### Komputasi native (Rust)

Ekstensi Rust/PyO3 dibagi menjadi modul kecil. Versi 0.1.8-smaga membuang modul yang tidak pernah dipanggil pipeline.

| Modul | Tugas |
|---|---|
| `lib.rs` | Binding Python untuk `vision_metrics`, `extended_metrics`, dan `histogram_summary`, validasi buffer, pelepasan GIL |
| `stats.rs` | Momen daring yang stabil |
| `stats/histogram.rs` | Histogram 32/256 bin dan entropi |
| `image.rs` | Bidang luminans, downsample blok, dan resize bilinear sebagai fallback |
| `filter.rs` | Kernel 3x3 dan ringkasan Laplacian |
| `color.rs` | Konversi RGB dasar dan statistik hue |
| `texture.rs` | Histogram LBP, fitur GLCM, entropi kasar |
| `edges.rs` | Histogram orientasi gradien dan Harris corner |
| `descriptor.rs` | dHash, aHash |
| `quality.rs` | Estimasi noise, blockiness, eksposur, ringkasan histogram |
| `pipeline.rs` | Gabungan metrik lanjutan dan deskriptor |
| `vision.rs` | Kernel dasar dan tuple 13 nilai |

Buffer RGB disalin sekali ke memori milik Rust sebelum GIL dilepas. Rayon memparalelkan baris untuk luminans, gradien, Laplacian, dan warna. Buffer kecil tetap memakai reduksi serial supaya tidak membayar biaya penjadwalan.

Fallback Python memakai definisi yang sama dengan varians daring dan tanpa ekstensi. Uji paritas membandingkan fallback dengan kernel native saat verifikasi.

## Catatan riset

- Respons rute memakai `response_model` atau anotasi Pydantic, jadi serialisasi JSON langsung dilakukan Pydantic v2. Menukar library JSON tidak memberi manfaat di jalur ini, dan `ORJSONResponse` sudah ditandai usang untuk rute ber-`response_model`. Kompresi GZip dipakai untuk payload di atas 1024 byte.
- SQLAlchemy 2.1 mengambil default server lewat `RETURNING` saat insert pada PostgreSQL dan SQLite. Karena itu `session.refresh()` setelah commit dihapus. Pool memakai `pool_use_lifo=True` supaya koneksi yang baru dipakai lebih cepat dipinjam lagi.
- Pemeriksaan kunci sidik jari dipindah ke awal rute supaya konfigurasi yang belum lengkap gagal tanpa decode gambar.

Sumber: [FastAPI JSON performance](https://fastapi.tiangolo.com/advanced/custom-response/#json-performance), [Starlette GZipMiddleware](https://www.starlette.io/middleware/#gzipmiddleware), [SQLAlchemy INSERT](https://docs.sqlalchemy.org/en/20/tutorial/data_insert.html), [SQLAlchemy server defaults](https://docs.sqlalchemy.org/en/21/orm/persistence_techniques.html).

## Batas data

| Data | Perlakuan |
|---|---|
| Byte gambar asli | Didecode di memori lalu dibuang |
| Sidik jari gambar | HMAC-SHA256 dengan rahasia server |
| Deteksi YOLO26 | ID kelas, nama kelas, keyakinan, kotak ternormalisasi di JSON |
| Hash perseptual | dHash dan aHash 64 bit, terikat subjek |
| Dimensi dan format | Disimpan |
| Metrik teknis | Kolom tabel dan dokumen JSON `advanced_metrics` |
| Artefak model | Tidak disertakan, operator memasok bobot tepercaya |
