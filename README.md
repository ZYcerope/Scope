# Scope

**Scope** adalah backend riset berperforma tinggi untuk pemeriksaan integritas citra kuku, pengukuran kualitas tangkapan berbasis computer vision, dan pencatatan observasi longitudinal. **Scope** is a headless backend only: no user interface, no user experience layer, and no presentation code.

**Release:** 0.1.6-zeta  
**Maintainer:** ZYcerope (satu-satunya pemilik dan kontributor repositori ini)  
**Runtime:** Python 3.15 + Rust 1.101 + Blood 0.0.25  
**Status:** Alpha software untuk alur kerja riset. Ini bukan alat medis dan tidak mendiagnosis penyakit.

> Scope hanya mencatat pengamatan teknis citra. Scope tidak mengidentifikasi gangguan kuku, tidak memperkirakan risiko penyakit, tidak memberi resep pengobatan, dan tidak menentukan urgensi medis. Diagnosis penyakit dan rekomendasi pengobatan tetap dimatikan.

## Ringkasan singkat

Versi 0.1.6-zeta memperbesar seluruh backend: pipeline computer vision Rust dengan 35 metrik dasar dan lanjutan, sebelas kernel spesialis Blood untuk analisis eksposur, tone, warna, histogram, kontras, kuadran, fokus, noise, orientasi, keseragaman blok, dan grid, serta sidik jari perseptual dHash dan aHash dari Rust. Seluruh pekerjaan berat berada di Rust dan Blood; Python mengatur kontrak HTTP, validasi, orkestrasi, dan persistensi. Tidak ada kode antarmuka pengguna di repositori ini.

Seluruh alur kerja berangkat dari satu prinsip: **ukur citra secara teknis, jangan menafsirkan penyakit**. Nilai kecerahan, kontras, ketajaman, kepadatan tepi, warna, entropi, kebisingan, blokiness, dan rasio klip adalah sinyal kualitas tangkapan. Nilai tersebut tidak boleh diubah menjadi skor penyakit tanpa protokol riset tervalidasi dan tata kelola klinis terpisah.

## Sorotan 0.1.6-zeta

- **Rust sebagai mesin utama:** SATU lintasan native untuk metrik dasar dan SATU lintasan native untuk 22 metrik lanjutan, ditambah hash perseptual dan jarak Hamming native.
- **Metrik lanjutan baru:** skewness dan kurtosis luminans, keseimbangan iluminasi vertikal dan horizontal, estimasi noise Immerkaer, rasio residual tenang dan sibuk, blockiness JPEG, Harris corner response, entropi orientasi, uniform LBP, GLCM (contrast, homogeneity, energy), energi Laplacian, rasio kromatik, entropi hue, dan entropi histogram kasar.
- **Blood menjadi lebih sering dipakai:** sebelas kernel C ABI terpisah dijalankan pada setiap inspeksi citra, masing-masing dengan validasi trap, validasi keluaran hingga, dan fallback Python per kernel.
- **Kernel Blood:** `exposure`, `tone`, `color`, `histogram`, `contrast`, `quadrant`, `focus`, `noise`, `orientation`, `uniformity`, dan `grid`. Satu pustaka `libscope_blood.so` mengekspor kesebelas simbol.
- **Kebijakan kualitas tangkapan** dengan sembilan sinyal teknis dan skor kualitas 0–100.
- **Sidik jari perseptual:** dHash 64 bit dan aHash 64 bit, plus jarak Hamming untuk mendeteksi tangkapan yang hampir sama pada lini masa situs anatomi.
- **Analisis versi `cv-2`** dengan dokumen `advanced_metrics` lengkap pada setiap observasi.
- **Pengerasan keamanan:** pemeriksaan tanda tangan format berkas sebelum dekode, validasi versi format terhadap hasil Pillow, batas lama token JWT, header keamanan tambahan, pembatas laju token bucket, dan semaphore konkurensi inspeksi.
- **Disiplin rilis:** versi Python, Rust, Blood, README, dan changelog diperbarui bersama. Riwayat Git hanya memuat penulis ZYcerope dan seluruh rilis berada langsung di `main`.

## Prinsip bahasa dan pembagian peran

Scope membagi tanggung jawab menurut kekuatan setiap bahasa. Komputasi citra, statistik, tekstur, dan descriptor berada di Rust; kernel spesialis eksposur dan tone berada di Blood; Python memegang kontrak, validasi, orkestrasi, domain, dan persistensi.

| Bahasa | Peran utama | Contoh modul |
|---|---|---|
| Python 3.15 | Kontrak HTTP, validasi, orkestrasi, domain, persistensi, autentikasi, kebijakan kualitas, adaptor native | `src/scope_backend/` |
| Rust 1.101 | Statistik, bidang luminans, integral image, resize, filter, warna, tekstur, tepi, descriptor, kualitas, pipeline lanjutan | `rust/src/` |
| Blood 0.0.25 | Sebelas kernel spesialis sempit melalui pustaka dinamis C ABI | `blood/*.blood` |

Keputusan integrasi Blood diambil dengan hati-hati. Blood 0.0.25 adalah rilis pra-alpha dari proyek `anomalyco/blood`. Scope memperlakukan Blood sebagai **kernel terisolasi dan opsional**: pustaka dimuat secara defensif melalui `ctypes`, setiap kegagalan atau trap jatuh kembali ke implementasi Python, dan kebenaran layanan tidak bergantung pada Blood. Pustaka Blood dibangun di dalam image Docker produksi dan juga dapat dibangun secara lokal.

## Struktur repositori

~~~text
blood/
  package.blood            manifes paket Blood dengan sebelas simbol FFI
  exposure.blood           kernel eksposur
  tone.blood               kernel statistik tone
  color.blood              kernel warna dan colorfulness
  histogram.blood          kernel histogram 32 bin
  contrast.blood           kernel kontras dan klip per kanal
  quadrant.blood           kernel keseimbangan iluminasi
  focus.blood              kernel fokus dan gradien
  noise.blood              kernel noise lokal
  orientation.blood        kernel histogram orientasi gradien
  uniformity.blood         kernel keseragaman blok 8x8
  grid.blood               kernel grid luminans 4x4
  README.md                kontrak kernel dan cara membangun
rust/
  Cargo.toml               crate scope-compute 0.1.6-zeta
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
    quality.rs             noise, blockiness, eksposur
    pipeline.rs            metrik lanjutan gabungan
    vision.rs              kernel computer vision dasar
src/
  scope_compute.pyi        deklarasi tipe untuk ekstensi native
  scope_backend/
    api/                   router, skema, rute health/capabilities/observations
    compute/
      native.py            adaptor Rust dan fallback Python
      fallback.py          fallback Python untuk metrik lanjutan
      blood.py             adaptor sebelas kernel Blood melalui ctypes
      blood_kernels.py     tipe hasil kernel Blood
      blood_fallback.py    fallback Python untuk sebelas kernel Blood
    core/                  auth, observability, rate_limit
    domain/                situs kuku, sinyal kualitas, gate, versi analisis
    infrastructure/        database, model, repositori
    ml/                    registri model fail-closed
    services/              image_inspection, quality, fingerprint
    config.py              pengaturan berbasis lingkungan
    main.py                aplikasi FastAPI dan middleware keamanan
migrations/versions/       riwayat skema basis data
scripts/                   pemasangan native dan pembangunan Blood
tests/                     uji regresi unit dan integrasi
docs/                      arsitektur, API, pengembangan, keselamatan klinis
models/                    batas registri model, tanpa bobot model
~~~

## Pipeline computer vision

1. Permintaan masuk melewati pembatas laju dan batas ukuran berkas.
2. Tanda tangan biner berkas diperiksa: JPEG, PNG, atau WebP. Berkas lain ditolak sebelum dekode.
3. Pillow memvalidasi format sebenarnya, jumlah frame, dimensi, jumlah piksel, dan keterbacaan. Format hasil Pillow harus sama dengan tanda tangan biner.
4. Orientasi EXIF dinormalisasi di memori. Thumbnail dibatasi oleh `SCOPE_VISION_ANALYSIS_MAX_EDGE` (bawaan 1024 piksel) dengan filter Lanczos.
5. Buffer RGB ringkas dikirim ke Rust. Kernel dasar menghitung luminans, gradien Sobel, persentil gradien, Tenengrad, Laplacian, colorfulness, saturasi, kontras lokal, dan keseimbangan eksposur.
6. Kernel Rust lanjutan menghitung skewness, kurtosis, noise, blockiness, Harris corner, entropi orientasi, LBP, GLCM, energi Laplacian, statistik hue, entropi kasar, dHash, dan aHash.
7. Buffer RGB yang sama dikirim ke sebelas kernel Blood: eksposur, tone, warna, histogram, kontras per kanal, kuadran, fokus, noise, orientasi, keseragaman blok, dan grid.
8. Kebijakan kualitas menilai sembilan sinyal teknis, lalu menyimpan skor 0–100 dan gerbang kualitas.
9. Sidik jari HMAC-SHA256 dihitung dari byte asli. Byte gambar tidak disimpan.
10. Metadata observasi, dokumen `advanced_metrics`, dan peristiwa audit disimpan bersama dalam satu transaksi.

Semua pekerjaan Pillow dan native dijalankan di thread pool melalui semaphore konkurensi agar event loop asinkron tidak terblokir dan beban CPU tetap terbatas.

## Performa dan rekayasa

- Transfer data native memakai buffer byte, bukan daftar bilangan bulat Python.
- GIL dilepaskan selama komputasi Rust dan Blood.
- Rayon dipakai untuk buffer besar; buffer kecil memakai reduksi serial untuk menghindari biaya penjadwalan.
- Varians dihitung dengan momen daring dan penggabungan momen yang stabil secara numerik.
- Dekode dan ekstraksi fitur dibatasi pada thumbnail, bukan piksel penuh, sehingga biaya CPU dan memori terjaga.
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
- Kernel Blood dimuat secara defensif dengan validasi keluaran dan fallback; trap Blood tidak pernah membuat layanan gagal.
- CI berizin baca saja dan tidak membuat komit. Tidak ada Dependabot, tidak ada bot kontributor, dan tidak ada penulis otomatis.

Detail lengkap ada di [SECURITY.md](SECURITY.md).

## Batas klinis dan privasi

Layanan ini melaporkan properti teknis citra saja. Kecerahan, kontras, ketajaman, entropi, colorfulness, kebisingan, blockiness, dan kepadatan tepi adalah heuristik kualitas tangkapan, bukan fitur penyakit atau bukti klinis.

Tidak ada model terlatih yang disertakan atau diaktifkan. Registri model memeriksa manifes, mengurung jalur artefak, memverifikasi digest SHA-256 secara bertahap, dan memblokir inferensi yang belum disetujui. Hash artefak adalah kontrol integritas, bukan persetujuan klinis.

Byte gambar asli didekode di memori dan dibuang setelah permintaan. Basis data menyimpan metadata dan sidik jari berkunci. Ini bukan pengganti program privasi, keamanan, retensi, dan respons insiden yang lengkap.

Baca [Clinical Safety](docs/clinical-safety.md), [Data Governance](docs/data-governance.md), dan [Security](SECURITY.md) sebelum mengubah penanganan data atau tujuan penggunaan.

## Mulai cepat

Persyaratan:

- Python 3.15
- Rust 1.101.0 dengan komponen `rustfmt` dan `clippy`, serta toolchain build C
- Blood 0.0.25 dan Clang 16 atau lebih baru untuk kernel spesialis (opsional untuk pengembangan lokal karena fallback Python tersedia)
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

Bangun sebelas kernel Blood (memerlukan `blood` dan `clang` di `PATH`):

~~~bash
sh scripts/build_blood.sh
~~~

Jalankan API:

~~~bash
uvicorn scope_backend.main:app --reload
~~~

API lokal default berada di `http://127.0.0.1:8000`. Dokumentasi API interaktif aktif saat pengembangan dan dimatikan pada konfigurasi Compose produksi.

## Docker

Dockerfile multi-tahap membangun ekstensi Rust dan pustaka Blood di tahap builder, lalu memasang roda Python dan pustaka Blood ke image runtime minimal. Pustaka Blood ditempatkan di `/app/lib/libscope_blood.so` dan ditunjuk oleh `SCOPE_BLOOD_LIBRARY`. Layanan berjalan sebagai pengguna non-root dengan filesystem akar baca-saja, kapabilitas Linux dilepas, dan port publik terikat ke localhost secara default.

~~~bash
docker compose up --build
~~~

Image produksi membutuhkan CPU x86-64 dengan AVX2 dan BMI2 untuk pustaka Blood hasil kompilasi bawaan, sesuai persyaratan Blood 0.0.25. Jika CPU target lebih lambat, bangun Blood dengan `BLOOD_CPU=generic` pada tahap builder.

## Permukaan API

Awalan API adalah `/v1`.

| Metode | Titik akhir | Deskripsi |
|---|---|---|
| GET | `/v1/health/live` | Liveness proses, mesin komputasi aktif, dan jumlah kernel Blood |
| GET | `/v1/health/ready` | Kesiapan basis data |
| GET | `/v1/capabilities` | Kapabilitas teknis, mesin komputasi, jumlah kernel Blood, dan status model |
| POST | `/v1/observations` | Validasi, analisis computer vision, dan simpan metadata observasi |
| GET | `/v1/observations` | Daftar catatan milik subjek terautentikasi |
| GET | `/v1/observations/timeline` | Lini masa teknis per situs anatomi dengan delta dan jarak perseptual |
| GET | `/v1/observations/{id}` | Baca satu observasi milik subjek |

Respons observasi mencakup metrik dasar dan computer vision: `brightness_mean`, `contrast_stddev`, `edge_strength_mean`, `sharpness_laplacian`, `edge_density`, `colorfulness`, `luminance_entropy`, `shadow_clip_ratio`, `highlight_clip_ratio`, `quality_score`, `perceptual_hash`, `analysis_version`, `quality_signals`, dan `quality_gate`. Metrik lanjutan tersimpan pada dokumen `advanced_metrics`.

Lihat [API Guide](docs/api.md), [Architecture](docs/architecture.md), dan [Development Guide](docs/development.md).

## Kontrol mutasi dan kualitas

~~~bash
ruff check .
mypy src
pytest
cargo fmt --manifest-path rust/Cargo.toml -- --check
cargo clippy --manifest-path rust/Cargo.toml --all-targets -- -D warnings
cargo test --manifest-path rust/Cargo.toml --release
cd blood && blood check && blood test --engine vm && blood build scope_blood --emit cdylib --emit-header exposure.h -o libscope_blood.so
alembic upgrade head
~~~

Perintah lengkap tersedia melalui `make verify`. Semua kode baru harus mempertahankan batas klinis, tidak menyimpan gambar asli, dan tidak menambah komentar kode sebaris; kontrak perilaku ditulis di dokumentasi.

## Riwayat rilis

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

- Proyek bahasa Blood, rilis 0.0.25: [anomalyco/blood](https://github.com/anomalyco/blood)
- Hasler, D. dan Süsstrunk, S. (2003), *Measuring Colourfulness in Natural Images*, Human Vision and Electronic Imaging.
- Immerkaer, J. (1996), *Fast Noise Variance Estimation*, Computer Vision and Image Understanding.
- Ojala, T., Pietikäinen, M., dan Mäenpää, T. (2002), *Multiresolution Gray-Scale and Rotation Invariant Texture Classification with Local Binary Patterns*.
- Dokumentasi PyO3, Rayon, Pillow, FastAPI, dan SQLAlchemy sesuai versi yang dikunci di `pyproject.toml` dan `rust/Cargo.toml`.
- Referensi klinis dan regulasi ada di [docs/clinical-safety.md](docs/clinical-safety.md).
