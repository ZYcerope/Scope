# Scope

**Scope** adalah backend riset berperforma tinggi untuk deteksi objek pada citra kuku dengan **YOLO26**, pemeriksaan kualitas tangkapan berbasis computer vision, dan pencatatan observasi longitudinal. **Scope** hanya backend headless: tanpa antarmuka pengguna, tanpa lapisan UX, dan tanpa kode presentasi.

**Release:** 0.1.7-eta  
**Maintainer:** ZYcerope (satu-satunya pemilik dan kontributor repositori ini)  
**Runtime:** Python 3.15 + Rust 1.101 + Ultralytics YOLO26  
**Status:** Alpha software untuk alur kerja riset. Ini bukan alat medis dan tidak mendiagnosis penyakit.

> Scope hanya mendeteksi objek secara teknis dan mencatat pengamatan citra. Scope tidak mengidentifikasi gangguan kuku, tidak memperkirakan risiko penyakit, tidak memberi resep pengobatan, dan tidak menentukan urgensi medis. Diagnosis penyakit dan rekomendasi pengobatan tetap dimatikan.

## Ringkasan singkat

Versi 0.1.7-eta mengganti kernel eksperimen Blood dengan pipeline pendeteksi yang jelas. Setiap gambar yang diunggah didekode di memori, dijalankan melalui model **YOLO26** dari Ultralytics, lalu diukur kualitas teknisnya oleh Rust: 13 metrik dasar, 22 metrik lanjutan, ringkasan histogram luminans, serta sidik jari perseptual dHash dan aHash. Hasil deteksi (kelas, keyakinan, kotak pembatas ternormalisasi) disimpan bersama metadata observasi. Python mengatur kontrak HTTP, validasi, autentikasi, orkestrasi, dan persistensi. Tidak ada kode antarmuka pengguna di repositori ini.

Seluruh alur kerja berangkat dari satu prinsip: **deteksi objek dan ukur citra secara teknis, jangan menafsirkan penyakit**. Nilai kecerahan, kontras, ketajaman, kepadatan tepi, warna, entropi, kebisingan, dan rasio klip adalah sinyal kualitas tangkapan. Nilai tersebut tidak boleh diubah menjadi skor penyakit tanpa protokol riset tervalidasi dan tata kelola klinis terpisah.

## Sorotan 0.1.7-eta

- **YOLO26 sebagai pendeteksi utama:** modul `scope_backend.ml.yolo` memuat model Ultralytics secara malas, menjalankan prediksi di worker thread, menormalkan kotak pembatas ke rentang 0–1, mengurutkan hasil berdasarkan keyakinan, dan membatasi jumlah deteksi.
- **Pengaturan model:** `SCOPE_YOLO_MODEL_PATH` (bawaan `yolo26n.pt`), `SCOPE_YOLO_CONFIDENCE`, `SCOPE_YOLO_IMAGE_SIZE`, `SCOPE_YOLO_DEVICE`, `SCOPE_YOLO_MAX_DETECTIONS`, dan `SCOPE_YOLO_ENABLED`.
- **Bobot model tidak disertakan di repo:** nama resmi seperti `yolo26n.pt` diunduh otomatis oleh Ultralytics saat pertama dipakai. Untuk deteksi kuku khusus, latih model YOLO26 sendiri dan arahkan `SCOPE_YOLO_MODEL_PATH` ke berkas bobot tersebut, misalnya `models/nail-yolo26.pt`.
- **Hasil deteksi tersimpan:** kolom JSON `detections` pada tabel observasi, ditambahkan oleh migrasi `0004_scope_yolo_detection`, dan dikembalikan pada respons API.
- **Penghapusan total Blood:** sebelas kernel Blood, adaptor `ctypes`, fallback, skrip build, job CI, tahap Docker, dan dokumentasinya dihapus. Backend tidak lagi bergantung pada bahasa pra-alpha itu.
- **Rust tetap menjadi mesin kualitas citra:** metrik dasar, metrik lanjutan, ringkasan histogram luminans 256 bin (entropi, rasio klip, persentil), dHash, aHash, dan jarak Hamming dihitung native dengan GIL dilepas.
- **Analisis versi `cv-3`:** menambahkan deteksi YOLO26 ke dokumen observasi.
- **Pengerasan keamanan:** pemeriksaan tanda tangan format berkas sebelum dekode, validasi versi format terhadap Pillow, batas lama token JWT, header keamanan tambahan, pembatas laju token bucket, dan semaphore konkurensi inspeksi.
- **Disiplin rilis:** versi Python, Rust, README, dan changelog diperbarui bersama. Riwayat Git hanya memuat penulis ZYcerope dan seluruh rilis berada langsung di `main`.

## Pembagian peran bahasa

| Bahasa | Peran utama | Contoh modul |
|---|---|---|
| Python 3.15 | Kontrak HTTP, validasi, orkestrasi, domain, persistensi, autentikasi, kebijakan kualitas, adaptor native, pembungkus YOLO26 | `src/scope_backend/` |
| Rust 1.101 | Statistik, bidang luminans, integral image, resize, filter, warna, tekstur, tepi, descriptor, kualitas, histogram, pipeline lanjutan | `rust/src/` |
| Ultralytics YOLO26 | Inferensi pendeteksi objek melalui paket `ultralytics` (PyTorch) | `src/scope_backend/ml/yolo.py` |

## Struktur repositori

~~~text
rust/
  Cargo.toml               crate scope-compute 0.1.7-eta
  src/
    lib.rs                 binding PyO3 dan validasi buffer
    stats.rs               momen daring yang stabil
    stats/                 histogram, kuantil, korelasi
    image.rs               tipe bidang luminans, integral image, resize
    filter.rs              kernel 3x3, Sobel, Laplacian, blur, median
    color.rs               konversi warna, kanal lawan, Hasler-Susstrunk
    texture.rs             LBP, GLCM, entropi
    edges.rs               orientasi gradien, Harris corner
    descriptor.rs          dHash, aHash, Hamming
    quality.rs             noise, blockiness, eksposur, histogram
    pipeline.rs            metrik lanjutan gabungan
    vision.rs              kernel computer vision dasar
src/
  scope_compute.pyi        deklarasi tipe untuk ekstensi native
  scope_backend/
    api/                   router, skema, rute health/capabilities/observations
    compute/
      native.py            adaptor Rust dan fallback Python
      fallback.py          fallback Python untuk metrik lanjutan dan histogram
    core/                  auth, observability, rate_limit
    domain/                situs kuku, sinyal kualitas, gate, versi analisis
    infrastructure/        database, model, repositori
    ml/
      registry.py          registri artefak model fail-closed
      yolo.py              pendeteksi YOLO26 dan status model
    services/              image_inspection, quality, fingerprint
    config.py              pengaturan berbasis lingkungan
    main.py                aplikasi FastAPI dan middleware keamanan
migrations/versions/       riwayat skema basis data
scripts/                   pemasangan ekstensi native
tests/                     uji regresi unit dan integrasi
docs/                      arsitektur, API, pengembangan, keselamatan klinis
models/                    direktori bobot model, tanpa bobot bawaan
~~~

## Pipeline computer vision

1. Permintaan masuk melewati pembatas laju dan batas ukuran berkas.
2. Tanda tangan biner berkas diperiksa: JPEG, PNG, atau WebP. Berkas lain ditolak sebelum dekode.
3. Pillow memvalidasi format sebenarnya, jumlah frame, dimensi, jumlah piksel, dan keterbacaan. Format hasil Pillow harus sama dengan tanda tangan biner.
4. Orientasi EXIF dinormalisasi di memori. Thumbnail dibatasi oleh `SCOPE_VISION_ANALYSIS_MAX_EDGE` (bawaan 1024 piksel) dengan filter Lanczos.
5. Jika deteksi aktif, model YOLO26 dijalankan pada citra RGB yang sudah dinormalisasi. Hasilnya berupa daftar kelas, keyakinan, dan kotak pembatas ternormalisasi.
6. Buffer RGB ringkas dikirim ke Rust. Kernel dasar menghitung luminans, gradien Sobel, persentil gradien, Tenengrad, Laplacian, colorfulness, saturasi, kontras lokal, dan keseimbangan eksposur.
7. Kernel Rust lanjutan menghitung skewness, kurtosis, noise, blockiness, Harris corner, entropi orientasi, LBP, GLCM, energi Laplacian, statistik hue, entropi kasar, dHash, dan aHash. Kernel histogram menghitung entropi 256 bin, rasio klip, median, dan persentil 5/95.
8. Kebijakan kualitas menilai sembilan sinyal teknis, lalu menyimpan skor 0–100 dan gerbang kualitas.
9. Sidik jari HMAC-SHA256 dihitung dari byte asli. Byte gambar tidak disimpan.
10. Metadata observasi, dokumen `advanced_metrics`, daftar `detections`, dan peristiwa audit disimpan bersama dalam satu transaksi.

Semua pekerjaan Pillow, YOLO26, dan native dijalankan di thread pool melalui semaphore konkurensi agar event loop asinkron tidak terblokir dan beban CPU tetap terbatas. Inferensi model YOLO diserialkan dengan kunci internal agar satu model tidak dipanggil bersamaan.

## Performa dan rekayasa

- Transfer data native memakai buffer byte, bukan daftar bilangan bulat Python.
- GIL dilepaskan selama komputasi Rust.
- Rayon dipakai untuk buffer besar; buffer kecil memakai reduksi serial untuk menghindari biaya penjadwalan.
- Varians dihitung dengan momen daring dan penggabungan momen yang stabil secara numerik.
- Dekode dan ekstraksi fitur dibatasi pada thumbnail, bukan piksel penuh, sehingga biaya CPU dan memori terjaga. Deteksi YOLO memakai citra penuh karena model melakukan resize internal ke `SCOPE_YOLO_IMAGE_SIZE`.
- Docker memakai roda PyTorch CPU agar image tidak membawa paket CUDA yang tidak perlu.
- Fallback Python tersedia untuk lingkungan tanpa ekstensi native. Uji paritas memastikan hasil fallback mendekati kernel native.
- Scope tidak mengklaim persentase percepatan tanpa pengukuran yang dapat direproduksi. Untuk membandingkan build, catat perangkat keras, dimensi citra, konkurensi, waktu CPU, dan memori.

## Keamanan

- Batas byte unggahan, batas piksel terdekode, batas dimensi analisis, dan batas konkurensi inspeksi.
- Pemeriksaan tanda tangan biner sebelum dekode dan penolakan berkas multi-frame atau animasi.
- Penanganan peringatan decompression bomb sebagai kesalahan.
- Verifikasi JWT HS256 dengan daftar algoritma tunggal, klaim wajib `exp`, `iat`, `sub`, `iss`, dan `aud`, pemeriksaan peran, serta batas lama token.
- Isolasi data per subjek: catatan milik subjek lain tidak dapat dibedakan dari catatan yang tidak ada (404).
- Sidik jari HMAC-SHA256 dengan kunci terpisah dari basis data dan perbandingan waktu-konstan.
- Tanpa penyimpanan gambar asli; byte gambar dihapus setelah permintaan selesai.
- Pembatas laju token bucket dengan batas jumlah kunci untuk mencegah pembengkakan memori.
- Header keamanan: `X-Request-ID`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control`, `Permissions-Policy`, `Content-Security-Policy`, kebijakan lintas asal, dan HSTS pada produksi.
- Container non-root, filesystem akar baca-saja, semua kapabilitas Linux dilepas, dan `no-new-privileges`.
- Model YOLO dimuat dari jalur yang dikonfigurasi. Hanya muat berkas bobot yang tepercaya karena pemuatan model menjalankan kode pustaka PyTorch.
- CI berizin baca saja dan tidak membuat komit. Tidak ada Dependabot, tidak ada bot kontributor, dan tidak ada penulis otomatis.

Detail lengkap ada di [SECURITY.md](SECURITY.md).

## Batas klinis dan privasi

Layanan ini melaporkan deteksi objek dan properti teknis citra saja. Kotak pembatas, nama kelas, dan skor keyakinan adalah keluaran pendeteksi, bukan bukti penyakit. Model `yolo26n.pt` bawaan adalah model umum COCO yang mendeteksi objek umum, bukan gangguan kuku.

Registri model klinis di `src/scope_backend/ml/registry.py` memeriksa manifes, mengurung jalur artefak, memverifikasi digest SHA-256 secara bertahap, dan memblokir inferensi klinis yang belum disetujui. Hash artefak adalah kontrol integritas, bukan persetujuan klinis. Tidak ada model klinis terlatih yang disertakan atau diaktifkan.

Byte gambar asli didekode di memori dan dibuang setelah permintaan. Basis data menyimpan metadata, hasil deteksi, dan sidik jari berkunci. Ini bukan pengganti program privasi, keamanan, retensi, dan respons insiden yang lengkap.

Baca [Clinical Safety](docs/clinical-safety.md), [Data Governance](docs/data-governance.md), dan [Security](SECURITY.md) sebelum mengubah penanganan data atau tujuan penggunaan.

## Mulai cepat

Persyaratan:

- Python 3.15
- Rust 1.101.0 dengan komponen `rustfmt` dan `clippy`, serta toolchain build C
- Ultralytics dengan YOLO26 (dipasang otomatis dari `pyproject.toml`)
- PostgreSQL untuk penggunaan mirip produksi; SQLite tersedia untuk pengembangan lokal dan pengujian
- Docker untuk alur container

Siapkan lingkungan dan dependensi:

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
cp .env.example .env
~~~

Buat dua rahasia berbeda. Gunakan satu untuk verifikasi JWT dan satu lagi untuk sidik jari citra:

~~~bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
~~~

Ganti placeholder di `.env`. Jangan pernah melakukan komit berkas asli tersebut.

Jalankan pemeriksaan lokal:

~~~bash
make verify
~~~

Bangun ekstensi native Rust:

~~~bash
cargo build --manifest-path rust/Cargo.toml --release
python scripts/install_native.py
~~~

Jalankan API:

~~~bash
uvicorn scope_backend.main:app --reload
~~~

API lokal default berada di `http://127.0.0.1:8000`. Dokumentasi API interaktif aktif saat pengembangan dan dimatikan pada konfigurasi Compose produksi. Pada pemakaian pertama dengan `SCOPE_YOLO_MODEL_PATH=yolo26n.pt`, Ultralytics mengunduh bobot resmi 5,3 MB ke direktori kerja.

Untuk memakai model kuku sendiri:

~~~bash
mkdir -p models
cp /path/to/best.pt models/nail-yolo26.pt
export SCOPE_YOLO_MODEL_PATH=models/nail-yolo26.pt
~~~

## Docker

Dockerfile multi-tahap membangun ekstensi Rust di tahap builder, memasang roda Python dan PyTorch CPU di tahap runtime, lalu menjalankan layanan sebagai pengguna non-root dengan filesystem akar baca-saja dan kapabilitas Linux dilepas. Model tidak dibundel ke image. Compose memasang `./models` ke `/app/models` secara baca-saja dan memakai `SCOPE_YOLO_MODEL_PATH=models/nail-yolo26.pt` secara bawaan, sehingga letakkan bobot model di `models/nail-yolo26.pt` sebelum menjalankan Compose. Port publik terikat ke localhost secara default.

~~~bash
docker compose up --build
~~~

Image produksi berjalan pada CPU x86-64 umum; Rust dan PyTorch CPU tidak memerlukan GPU. Untuk akselerasi GPU, pasang roda PyTorch CUDA dan setel `SCOPE_YOLO_DEVICE`.

## Permukaan API

Awalan API adalah `/v1`.

| Metode | Titik akhir | Deskripsi |
|---|---|---|
| GET | `/v1/health/live` | Liveness proses, mesin komputasi aktif, dan status deteksi |
| GET | `/v1/health/ready` | Kesiapan basis data |
| GET | `/v1/capabilities` | Kapabilitas teknis, mesin komputasi, status YOLO26, dan status registri model |
| POST | `/v1/observations` | Validasi, deteksi YOLO26, analisis computer vision, dan simpan metadata observasi |
| GET | `/v1/observations` | Daftar catatan milik subjek terautentikasi |
| GET | `/v1/observations/timeline` | Lini masa teknis per situs anatomi dengan delta dan jarak perseptual |
| GET | `/v1/observations/{id}` | Baca satu observasi milik subjek |

Respons observasi mencakup metrik dasar, computer vision, dan deteksi: `brightness_mean`, `contrast_stddev`, `edge_strength_mean`, `sharpness_laplacian`, `edge_density`, `colorfulness`, `luminance_entropy`, `shadow_clip_ratio`, `highlight_clip_ratio`, `quality_score`, `perceptual_hash`, `analysis_version`, `quality_signals`, `quality_gate`, dan `detections`. Setiap deteksi berisi `class_id`, `class_name`, `confidence`, dan `bbox` ternormalisasi `[x_min, y_min, x_max, y_max]`. Metrik lanjutan tersimpan pada dokumen `advanced_metrics`.

Jika deteksi aktif tetapi model tidak dapat dimuat atau memproses gambar, `POST /v1/observations` mengembalikan `503`. Status model terlihat di `/v1/health/live` dan `/v1/capabilities`.

Lihat [API Guide](docs/api.md), [Architecture](docs/architecture.md), dan [Development Guide](docs/development.md).

## Kontrol mutasi dan kualitas

~~~bash
ruff check .
mypy src
pytest
cargo fmt --manifest-path rust/Cargo.toml -- --check
cargo clippy --manifest-path rust/Cargo.toml --all-targets -- -D warnings
cargo test --manifest-path rust/Cargo.toml --release
alembic upgrade head
~~~

Perintah lengkap tersedia melalui `make verify`. Semua kode baru harus mempertahankan batas klinis, tidak menyimpan gambar asli, dan tidak menambah komentar kode sebaris; kontrak perilaku ditulis di dokumentasi.

## Riwayat rilis

- `0.1.7-eta` - 2026-12-28: pendeteksi YOLO26, kolom `detections`, penghapusan total kernel Blood, ringkasan histogram Rust, analisis `cv-3`.
- `0.1.6-zeta` - 2026-12-28: metrik lanjutan Rust, sebelas kernel Blood, dHash dan aHash native, analisis `cv-2`.
- `0.1.5-alpha` - 2026-12-28: pipeline computer vision Rust, kernel eksposur Blood pertama, kualitas tangkapan, rate limiter.
- `0.1.4-beta` - 2026-12-28: Rust compute, GIL dilepas, offload threadpool, pool PostgreSQL.
- `0.1.3-beta` - 2026-12-27: fondasi backend berlapis Python/Rust, observasi, JWT, migrasi.
- `0.1.2` - 2026-12-26: aplikasi FastAPI, catatan observasi, statistik luminans pertama.
- `0.1.1` - 2026-12-25: awal proyek backend riset Scope dan batas keselamatan klinis.

Riwayat lengkap ada di [CHANGELOG.md](CHANGELOG.md).

## Kebijakan pemeliharaan

Scope dipelihara oleh ZYcerope sendiri pada tahap ini. Permintaan tarik dari luar tidak diterima. Tidak ada bot kontributor, tidak ada aksi GitHub yang membuat komit, dan tidak ada otomasi dependensi yang membuka permintaan tarik. Repositori bersifat publik, tetapi belum ada lisensi yang dipilih; visibilitas publik tidak memberi izin untuk menggunakan, mengubah, atau mendistribusikan kode. Lisensi hanya ditambahkan setelah pemilik memilih ketentuannya.

## Referensi riset

- Ultralytics YOLO26: [dokumentasi model YOLO26](https://docs.ultralytics.com/models/yolo26)
- Hasler, D. dan Süsstrunk, S. (2003), *Measuring Colourfulness in Natural Images*, Human Vision and Electronic Imaging.
- Immerkaer, J. (1996), *Fast Noise Variance Estimation*, Computer Vision and Image Understanding.
- Ojala, T., Pietikäinen, M., dan Mäenpää, T. (2002), *Multiresolution Gray-Scale and Rotation Invariant Texture Classification with Local Binary Patterns*.
- Dokumentasi PyO3, Rayon, Pillow, FastAPI, dan SQLAlchemy sesuai versi yang dikunci di `pyproject.toml` dan `rust/Cargo.toml`.
- Referensi klinis dan regulasi ada di [docs/clinical-safety.md](docs/clinical-safety.md).
