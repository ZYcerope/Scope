# Scope

Scope adalah backend riset untuk mendeteksi objek pada foto kuku pakai **YOLO26**, mengukur kualitas teknis foto, dan menyimpan riwayat pengamatan per lokasi kuku. Repositori ini hanya berisi backend. Tidak ada antarmuka pengguna di sini.

- Versi: `0.1.8-smaga`
- Pemilik dan satu-satunya kontributor: ZYcerope
- Runtime: Python 3.15, Rust 1.101, Ultralytics YOLO26
- Status: alpha untuk riset. Ini bukan alat medis.

> Scope tidak mendiagnosis penyakit kuku, tidak memberi skor penyakit, tidak menyarankan pengobatan, dan tidak menentukan urgensi medis. Diagnosis dan terapi tetap dimatikan.

## Apa yang dikerjakan versi ini

Setiap foto yang masuk diperiksa dulu di memori. Format berkas harus cocok dengan tanda tangan binernya, ukurannya harus aman, dan orientasi EXIF diluruskan. Setelah itu model YOLO26 dijalankan untuk mencari objek. Foto juga dipotong ke ukuran analisis lalu dikirim ke modul Rust untuk dihitung statistiknya: 13 metrik dasar, 22 metrik lanjutan, ringkasan histogram, dHash, dan aHash.

Hasilnya disimpan sebagai metadata observasi: ukuran, format, metrik kualitas, kotak deteksi, sidik jari HMAC, dan versi analisis `cv-3`. Byte foto aslinya tidak pernah disimpan.

## Perubahan di 0.1.8-smaga

- **Kode mati dibersihkan.** Tujuh berkas Rust yang tidak dipakai pipeline dihapus, termasuk korelasi, kuantil, integral image, Sobel, blur, median, dan Hamming. Field yang tidak pernah dibaca juga ikut dibuang. Tes Rust sekarang 41 dan semuanya lulus.
- **Binding native dirampingkan.** Ekstensi Rust hanya mengekspor tiga fungsi: `vision_metrics`, `extended_metrics`, dan `histogram_summary`. Binding lama `luminance_statistics`, `perceptual_hash`, dan `hamming_distance` dihapus karena tidak dipakai layanan.
- **Simpan observasi lebih hemat satu query.** `ObservationRepository.create` tidak lagi memanggil `refresh()` setelah commit. SQLAlchemy 2.1 mengambil `created_at` dari database lewat `RETURNING` pada saat insert, jadi tidak ada SELECT tambahan.
- **Pool database memakai LIFO.** Koneksi yang baru dipakai dan masih hangat diambil lebih dulu. Untuk beban naik-turun ini mengurangi biaya membuka koneksi baru.
- **GZip untuk respons besar.** Respons di atas 1024 byte dikompres bila klien mengirim `Accept-Encoding: gzip`.
- **Gagal cepat.** Kunci sidik jari diperiksa sebelum foto dibaca dan dijalankan ke model. Kalau konfigurasi belum lengkap, permintaan langsung ditolak dengan `503` tanpa membuang CPU.
- **Kode rute lebih rapi.** Validasi `Content-Length`, pembacaan unggahan, dan pemeriksaan kunci dipisah ke fungsi kecil. Dekode gambar di `ImageInspector` juga dipisah dari pengukuran.
- **Skema lebih ketat.** Koordinat `bbox` pada respons deteksi dibatasi 0 sampai 1. Dua field kapabilitas yang duplikat (`extended_cv_metrics` dan `perceptual_hash_kernel`) dihapus karena sudah tercakup di `native_capabilities`.
- **Utilitas lama dibuang.** `verify_fingerprint`, `create_perceptual_hash`, dan modul warna lawan yang tidak terpakai sudah tidak ada.

## Catatan riset

Beberapa keputusan di 0.1.8-smaga diambil setelah membaca panduan terbaru, bukan sekadar mengikuti kebiasaan lama.

- FastAPI dengan Pydantic v2 menyerialisasi objek langsung ke byte JSON bila rute memakai `response_model` atau anotasi balik. Menukar encoder JSON tidak banyak menolong di jalur ini, dan `ORJSONResponse` sudah ditandai usang untuk rute ber-`response_model`. Karena itu Scope tetap memakai respons Pydantic biasa dan menambah kompresi GZip untuk payload besar. Sumber: [FastAPI JSON performance](https://fastapi.tiangolo.com/advanced/custom-response/#json-performance), [Starlette GZipMiddleware](https://www.starlette.io/middleware/#gzipmiddleware).
- SQLAlchemy 2.x dan 2.1 mengambil nilai default dari server, seperti `created_at`, lewat `RETURNING` saat insert untuk PostgreSQL dan SQLite. SELECT tambahan setelah commit tidak perlu. Sumber: [SQLAlchemy 2.0 INSERT](https://docs.sqlalchemy.org/en/20/tutorial/data_insert.html), [SQLAlchemy server defaults](https://docs.sqlalchemy.org/en/21/orm/persistence_techniques.html).
- Penulisan dokumentasi mengikuti saran penyuntingan yang jelas: kalimat pendek, kata kerja aktif, klaim yang bisa dicek, dan tanpa pembuka basa-basi. Sumber: [Panduan humanisasi dokumentasi teknis](https://techyorker.com/how-to-make-ai-generated-technical-documentation-sound-human-and-stay-accurate/).

## Pembagian tugas

Python mengurus kontrak HTTP, validasi, autentikasi, orkestrasi, dan database. Rust mengurus hitungan gambar supaya cepat dan melepas GIL selama bekerja. Ultralytics menangani inferensi YOLO26. Batasnya sengaja dijaga supaya tiap bagian bisa diuji sendiri.

## Struktur repositori

~~~text
rust/
  Cargo.toml               crate scope-compute 0.1.8-smaga
  src/
    lib.rs                 binding PyO3 untuk tiga fungsi utama
    stats.rs               momen daring yang stabil
    stats/histogram.rs     histogram sederhana dan entropi
    image/                 bidang luminans dan downsample blok
    filter/                kernel 3x3 dan ringkasan Laplacian
    color/                 konversi RGB dan statistik hue
    texture/               LBP, GLCM, entropi
    edges/                 orientasi gradien, Harris corner
    descriptor/            dHash dan aHash
    quality/               noise, blockiness, eksposur, histogram
    pipeline.rs            metrik lanjutan gabungan
    vision.rs              kernel computer vision dasar
src/
  scope_compute.pyi        deklarasi tipe ekstensi native
  scope_backend/
    api/                   router, skema, rute health/capabilities/observations
    compute/               adaptor Rust dan fallback Python
    core/                  auth, observability, rate_limit
    domain/                situs kuku, sinyal kualitas, gate, versi analisis
    infrastructure/        database, model, repositori
    ml/                    registry model dan pendeteksi YOLO26
    services/              inspeksi gambar, kualitas, sidik jari
    config.py              pengaturan dari environment
    main.py                aplikasi FastAPI dan middleware
migrations/versions/       migrasi skema 0001 sampai 0004
scripts/                   pemasang ekstensi native
tests/                     uji unit dan integrasi
docs/                      arsitektur, API, pengembangan, keselamatan klinis, data
models/                    tempat bobot model, tidak ada bobot bawaan
~~~

## Alur pemrosesan

1. Token JWT diperiksa: tanda tangan, issuer, audience, peran, klaim wajib, dan umur token.
2. Rute meminta izin proses, versi izin, dan kode lokasi kuku.
3. Pembatas laju token bucket mengecek alamat klien. Endpoint liveness tidak dibatasi.
4. Kunci sidik jari harus sudah diatur. Kalau belum, permintaan berhenti di sini dengan `503`.
5. Ukuran unggahan dibatasi lewat header dan pembacaan maksimal satu byte di atas batas.
6. Tanda tangan biner diperiksa sebelum decode. Hanya JPEG, PNG, dan WebP yang diterima, dan format Pillow harus sama dengan tanda tangan itu.
7. Jumlah frame, dimensi, jumlah piksel, dan keterbacaan gambar divalidasi. Gambar multi-frame ditolak. Orientasi EXIF diluruskan di memori.
8. Bila deteksi aktif, YOLO26 berjalan pada gambar RGB. Kotak pembatas dinormalkan ke 0–1 dan diurutkan berdasarkan keyakinan.
9. Thumbnail analisis dibuat dengan Lanczos, maksimal sebesar `SCOPE_VISION_ANALYSIS_MAX_EDGE`.
10. Buffer RGB dikirim ke Rust. Tiga fungsi native menghitung metrik dasar, metrik lanjutan, histogram, dHash, dan aHash sambil melepas GIL.
11. Kebijakan kualitas memberi sinyal teknis, skor 0–100, dan nilai gate.
12. Sidik jari HMAC-SHA256 dihitung dari byte asli. Byte gambar lalu dibuang.
13. Metadata, metrik lanjutan, daftar deteksi, dan audit disimpan dalam satu transaksi.

Pekerjaan Pillow, YOLO, dan Rust berjalan di thread pool lewat semaphore supaya event loop tidak terblokir. Pemanggilan model diserialkan dengan kunci internal.

## Keamanan dan privasi

- Batas ukuran unggahan, piksel terdecode, tepi analisis, dan jumlah inspeksi bersamaan.
- Tanda tangan berkas dicek sebelum decode. Peringatan decompression bomb dianggap error.
- JWT HS256 dengan satu algoritma, klaim wajib, peran terbatas, dan batas umur token.
- Data per subjek. Catatan subjek lain dijawab 404, sama seperti catatan yang tidak ada.
- Sidik jari HMAC-SHA256 memakai kunci sendiri. Perbandingan waktu-konstan sudah dihapus karena fungsi verifikasinya tidak dipakai API.
- Tidak ada penyimpanan gambar asli.
- Pembatas laju punya batas jumlah kunci supaya memori tidak membengkak.
- Header keamanan lengkap, termasuk CSP, kebijakan lintas asal, dan HSTS di produksi.
- Container jalan sebagai non-root, filesystem baca-saja, tanpa kapabilitas Linux, dan `no-new-privileges`.
- Bobot YOLO hanya dimuat dari jalur yang diatur operator. Hanya pakai berkas yang dipercaya karena pemuatan model menjalankan kode PyTorch.

Detail ada di [SECURITY.md](SECURITY.md).

## Batas klinis

Layanan ini melaporkan deteksi objek dan sifat teknis foto. Kotak pembatas dan skor keyakinan adalah keluaran model, bukan bukti penyakit. Model bawaan `yolo26n.pt` adalah model COCO umum yang mendeteksi objek sehari-hari, bukan gangguan kuku. Untuk deteksi kuku khusus, latih model YOLO26 sendiri lalu arahkan `SCOPE_YOLO_MODEL_PATH` ke bobot itu.

Registri model di `src/scope_backend/ml/registry.py` memeriksa manifes, mengurung jalur artefak, dan memverifikasi digest SHA-256. Hash hanya kontrol integritas, bukan izin klinis. Tidak ada model klinis yang disertakan atau diaktifkan.

Baca [Clinical Safety](docs/clinical-safety.md) dan [Data Governance](docs/data-governance.md) sebelum mengubah penanganan data.

## Mulai cepat

Yang dibutuhkan:

- Python 3.15
- Rust 1.101.0 dengan `rustfmt` dan `clippy`, plus toolchain build C
- PostgreSQL untuk pemakaian mirip produksi, atau SQLite untuk pengembangan lokal
- Docker bila ingin menjalankan lewat container

Siapkan lingkungan:

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
cp .env.example .env
~~~

Buat dua rahasia yang berbeda, satu untuk JWT dan satu untuk sidik jari:

~~~bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
~~~

Isi keduanya di `.env`. Jangan pernah commit berkas `.env`.

Jalankan semua pemeriksaan:

~~~bash
make verify
~~~

Bangun ekstensi Rust:

~~~bash
cargo build --manifest-path rust/Cargo.toml --release
python scripts/install_native.py
~~~

Jalankan API:

~~~bash
uvicorn scope_backend.main:app --reload
~~~

Alamat lokalnya `http://127.0.0.1:8000`. Dokumentasi interaktif aktif saat pengembangan dan mati di Compose produksi. Pada pemakaian pertama dengan `yolo26n.pt`, Ultralytics mengunduh bobot resmi sekitar 5,3 MB.

Kalau punya bobot kuku sendiri:

~~~bash
mkdir -p models
cp /path/to/best.pt models/nail-yolo26.pt
export SCOPE_YOLO_MODEL_PATH=models/nail-yolo26.pt
~~~

## Docker

Dockerfile membangun ekstensi Rust di tahap builder, memasang PyTorch CPU dan pustaka OpenCV di tahap runtime, lalu menjalankan layanan sebagai pengguna non-root. Bobot tidak ikut masuk ke image. Compose memasang `./models` secara baca-saja dan memakai `models/nail-yolo26.pt` sebagai bawaan, jadi taruh bobot di sana sebelum menjalankan:

~~~bash
docker compose up --build
~~~

Image berjalan di CPU x86-64 biasa. Untuk GPU, pasang wheel PyTorch CUDA dan setel `SCOPE_YOLO_DEVICE`.

## Endpoint

Awalan API adalah `/v1`.

| Metode | Endpoint | Fungsi |
|---|---|---|
| GET | `/v1/health/live` | Cek proses hidup, mesin komputasi, dan status deteksi |
| GET | `/v1/health/ready` | Cek koneksi database |
| GET | `/v1/capabilities` | Daftar kapabilitas, status YOLO26, dan status registri model |
| POST | `/v1/observations` | Validasi, deteksi, ukur, lalu simpan observasi |
| GET | `/v1/observations` | Daftar observasi milik subjek token |
| GET | `/v1/observations/timeline` | Lini masa per lokasi kuku dengan delta dan jarak perseptual |
| GET | `/v1/observations/{id}` | Baca satu observasi milik subjek |

Respons observasi memuat metrik dasar, metrik computer vision, dan daftar `detections`. Tiap deteksi berisi `class_id`, `class_name`, `confidence`, dan `bbox` ternormalisasi `[x_min, y_min, x_max, y_max]`. Metrik lanjutan tersimpan di dokumen `advanced_metrics`.

Kalau deteksi aktif tetapi model gagal dimuat atau memproses gambar, `POST /v1/observations` membalas `503`. Statusnya terlihat di `/v1/health/live` dan `/v1/capabilities`.

Lihat [API Guide](docs/api.md), [Architecture](docs/architecture.md), dan [Development Guide](docs/development.md).

## Pemeriksaan mutasi

~~~bash
ruff check .
mypy src
pytest
cargo fmt --manifest-path rust/Cargo.toml -- --check
cargo clippy --manifest-path rust/Cargo.toml --all-targets -- -D warnings
cargo test --manifest-path rust/Cargo.toml --release
alembic upgrade head
~~~

Semua perintah itu ada di `make verify`. Kode baru harus menjaga batas klinis, tidak menyimpan gambar asli, dan tidak menambah komentar sebaris. Kontrak perilaku ditulis di dokumentasi.

## Riwayat rilis

- `0.1.8-smaga` - 2026-12-28: pembersihan kode Rust dan binding yang tidak terpakai, simpan observasi tanpa SELECT tambahan, pool LIFO, GZip, gagal cepat, skema lebih ketat, dokumentasi ditulis ulang.
- `0.1.7-eta` - 2026-12-28: pendeteksi YOLO26, kolom `detections`, penghapusan total Blood, ringkasan histogram Rust, analisis `cv-3`.
- `0.1.6-zeta` - 2026-12-28: metrik lanjutan Rust, kernel Blood, dHash dan aHash native, analisis `cv-2`.
- `0.1.5-alpha` - 2026-12-28: pipeline computer vision Rust, kualitas tangkapan, rate limiter.
- `0.1.4-beta` - 2026-12-28: Rust compute, GIL dilepas, offload threadpool, pool PostgreSQL.
- `0.1.3-beta` - 2026-12-27: fondasi backend berlapis, observasi, JWT, migrasi.
- `0.1.2` - 2026-12-26: aplikasi FastAPI dan statistik luminans pertama.
- `0.1.1` - 2026-12-25: awal proyek dan batas keselamatan klinis.

Riwayat lengkap ada di [CHANGELOG.md](CHANGELOG.md).

## Kebijakan pemeliharaan

Scope dipelihara sendiri oleh ZYcerope pada tahap ini. Permintaan tarik dari luar tidak diterima. Tidak ada bot kontributor, tidak ada aksi GitHub yang membuat commit, dan tidak ada otomasi dependensi. Repositori publik, tetapi lisensi belum dipilih. Visibilitas publik bukan izin untuk memakai, mengubah, atau mendistribusikan kode.

## Referensi

- [Dokumentasi YOLO26 dari Ultralytics](https://docs.ultralytics.com/models/yolo26)
- [FastAPI JSON performance](https://fastapi.tiangolo.com/advanced/custom-response/#json-performance)
- [Starlette GZipMiddleware](https://www.starlette.io/middleware/#gzipmiddleware)
- [SQLAlchemy INSERT dan RETURNING](https://docs.sqlalchemy.org/en/20/tutorial/data_insert.html)
- [SQLAlchemy server defaults](https://docs.sqlalchemy.org/en/21/orm/persistence_techniques.html)
- Hasler, D. dan Süsstrunk, S. (2003), *Measuring Colourfulness in Natural Images*.
- Immerkaer, J. (1996), *Fast Noise Variance Estimation*.
- Ojala, T., Pietikäinen, M., dan Mäenpää, T. (2002), *Multiresolution Gray-Scale and Rotation Invariant Texture Classification with Local Binary Patterns*.
- Referensi klinis dan regulasi ada di [docs/clinical-safety.md](docs/clinical-safety.md).
