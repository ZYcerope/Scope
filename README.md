# Scope

**Scope** adalah backend riset berperforma tinggi untuk pemeriksaan integritas citra kuku, pengukuran kualitas tangkapan berbasis computer vision, dan pencatatan observasi longitudinal. **Scope** is a headless backend only: no user interface, no user experience layer, and no presentation code.

**Release:** 0.1.5-alpha  
**Maintainer:** ZYcerope (satu-satunya pemilik dan kontributor repositori ini)  
**Runtime:** Python 3.15 + Rust 1.101 + Blood 0.0.25  
**Status:** Alpha software untuk alur kerja riset. Ini bukan alat medis dan tidak mendiagnosis penyakit.

> Scope hanya mencatat pengamatan teknis citra. Scope tidak mengidentifikasi gangguan kuku, tidak memperkirakan risiko penyakit, tidak memberi resep pengobatan, dan tidak menentukan urgensi medis. Diagnosis penyakit dan rekomendasi pengobatan tetap dimatikan.

## Ringkasan singkat

Versi 0.1.5-alpha memperkuat seluruh backend: pipeline computer vision yang lebih kaya, kernel Rust yang lebih cepat dan paralel, kernel spesialis Blood untuk analisis eksposur, sidik jari perseptual untuk mendeteksi kemiripan tangkapan, kebijakan kualitas tangkapan yang eksplisit, pembatasan laju permintaan, pembatasan konkurensi inspeksi, serta pengerasan keamanan dan distribusi. Tidak ada kode antarmuka pengguna di repositori ini.

Seluruh alur kerja berangkat dari satu prinsip: **ukur citra secara teknis, jangan menafsirkan penyakit**. Nilai kecerahan, kontras, ketajaman, kepadatan tepi, warna, entropi, dan rasio klip adalah sinyal kualitas tangkapan. Nilai tersebut tidak boleh diubah menjadi skor penyakit tanpa protokol riset tervalidasi dan tata kelola klinis terpisah.

## Sorotan 0.1.5-alpha

- **Pipeline computer vision di Rust/PyO3** dengan pelepasan GIL, agregasi paralel Rayon, dan buffer byte RGB yang ringkas.
- **Metrik visual baru:** statistik luminans, gradien Sobel (rata-rata, persentil 95, Tenengrad, kepadatan tepi), varians Laplacian untuk fokus, colorfulness Hasler-Süsstrunk, saturasi, kontras lokal blok 8 × 8, dan keseimbangan eksposur kuadran.
- **Kernel spesialis Blood** untuk laporan eksposur: rasio klip bayangan, rasio klip sorotan, entropi histogram luminans, median, persentil 5, dan persentil 95. Kernel ini dipanggil melalui C ABI dan memiliki fallback Python.
- **Kebijakan kualitas tangkapan** dengan sembilan sinyal teknis dan skor kualitas 0–100.
- **Sidik jari perseptual dHash 64 bit** untuk membandingkan kemiripan teknis antar tangkapan pada lini masa situs anatomi yang sama.
- **Migrasi basis data 0003** untuk metrik baru, hash perseptual, versi analisis, dan detail metrik lanjutan.
- **Pengerasan keamanan:** pemeriksaan tanda tangan format berkas sebelum dekode, validasi versi format terhadap hasil Pillow, batas lama token JWT, header keamanan tambahan, pembatas laju berbasis token bucket, dan semaphore konkurensi inspeksi.
- **Disiplin rilis:** versi Python, Rust, Blood, README, dan changelog diperbarui bersama. Riwayat Git hanya memuat penulis ZYcerope.

## Prinsip bahasa dan pembagian peran

Scope membagi tanggung jawab menurut kekuatan setiap bahasa. Komposisi ditargetkan sekitar setengah Python, sisanya Rust dan Blood sesuai kebutuhan komputasi.

| Bahasa | Peran utama | Contoh modul |
|---|---|---|
| Python 3.15 | Kontrak HTTP, validasi, orkestrasi, domain, persistensi, autentikasi, kebijakan kualitas, adaptor native | `src/scope_backend/` |
| Rust 1.101 | Komputasi numerik padat: luminans, Sobel, Laplacian, colorfulness, kontras lokal, keseimbangan eksposur | `rust/src/lib.rs`, `rust/src/vision.rs`, `rust/src/stats.rs` |
| Blood 0.0.25 | Fungsi spesialis yang sempit: profil eksposur dan entropi histogram luminans melalui pustaka dinamis C ABI | `blood/exposure.blood` |

Keputusan integrasi Blood diambil dengan hati-hati. Blood 0.0.25 adalah rilis pra-alpha dari proyek `anomalyco/blood` dengan kompatibilitas yang belum stabil. Scope memperlakukan Blood sebagai **kernel terisolasi dan opsional**: pustaka dimuat secara defensif melalui `ctypes`, setiap kegagalan atau trap jatuh kembali ke implementasi Python, dan kebenaran layanan tidak bergantung pada Blood. Pustaka Blood dibangun di dalam image Docker produksi dan juga dapat dibangun secara lokal.

## Struktur repositori

~~~text
blood/
  package.blood            manifes paket Blood
  exposure.blood           kernel eksposur @export dan uji bawaan
  README.md                kontrak kernel dan cara membangun
rust/
  Cargo.toml               crate scope-compute 0.1.5-alpha
  src/lib.rs               binding PyO3 dan statistik luminans
  src/stats.rs             momen daring yang stabil secara numerik
  src/vision.rs            kernel computer vision paralel
src/
  scope_compute.pyi        deklarasi tipe untuk ekstensi native
  scope_backend/
    api/
      router.py            perakitan router API
      schemas.py           kontrak respons Pydantic
      routes/              health, capabilities, observations
    compute/
      native.py            adaptor Rust dan fallback Python
      blood.py             adaptor Blood melalui ctypes dan fallback Python
    core/
      auth.py              verifikasi JWT dan peran
      observability.py     log JSON terstruktur
      rate_limit.py        token bucket asinkron berbatas memori
    domain/
      observation.py       situs kuku, sinyal kualitas, gerbang kualitas
    infrastructure/
      database.py          mesin asinkron dan siklus hidup pool
      models.py            catatan SQLAlchemy
      repositories.py      transaksi observasi dan audit
    ml/
      registry.py          registri model fail-closed
      inference.py         penjaga inferensi yang belum tersedia
    services/
      image_inspection.py  orkestrasi pipeline citra
      quality.py           kebijakan kualitas tangkapan
      fingerprint.py       HMAC-SHA256 dan dHash perseptual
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
5. Buffer RGB ringkas dikirim ke Rust. Kernel menghitung dalam satu lintasan logis:
   - rata-rata dan varians luminans Rec. 709;
   - gradien Sobel: rata-rata magnitudo, persentil 95 dari histogram 1024 ember, Tenengrad, kepadatan tepi, serta rata-rata gradien horizontal dan vertikal;
   - varians Laplacian untuk indikasi fokus atau kekaburan;
   - colorfulness Hasler-Süsstrunk dan rata-rata saturasi HSV;
   - kontras lokal dari deviasi standar rata-rata blok 8 × 8;
   - keseimbangan eksposur dari perbedaan rata-rata empat kuadran.
6. Buffer RGB yang sama dikirim ke kernel Blood untuk histogram luminans 256 ember, entropi Shannon, rasio klip, median, persentil 5, dan persentil 95.
7. Gambar skala abu-abu 9 × 8 dibuat untuk hash perseptual dHash 64 bit.
8. Kebijakan kualitas menilai sinyal: resolusi rendah, kurang cahaya, terlalu terang, kontras rendah, kabur, tekstur datar, klip bayangan, klip sorotan, dan pencahayaan tidak merata. Skor 0–100 dan gerbang kualitas disimpan.
9. Sidik jari HMAC-SHA256 dihitung dari byte asli. Byte gambar tidak disimpan.
10. Metadata observasi, metrik lanjutan, dan peristiwa audit disimpan bersama dalam satu transaksi.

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

Layanan ini melaporkan properti teknis citra saja. Kecerahan, kontras, ketajaman, entropi, colorfulness, dan kepadatan tepi adalah heuristik kualitas tangkapan, bukan fitur penyakit atau bukti klinis.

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

Bangun kernel Blood (memerlukan `blood` dan `clang` di `PATH`):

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

Image produksi membutuhkan CPU x86-64 dengan AVX2 dan BMI2 untuk pustaka Blood hasil kompilasi bawaan, sesuai persyaratan Blood 0.0.25. Jika CPU target lebih lama, bangun Blood dengan `BLOOD_CPU=generic` pada tahap builder.

## Permukaan API

Awalan API adalah `/v1`.

| Metode | Titik akhir | Deskripsi |
|---|---|---|
| GET | `/v1/health/live` | Liveness proses dan nama mesin komputasi aktif |
| GET | `/v1/health/ready` | Kesiapan basis data |
| GET | `/v1/capabilities` | Kapabilitas teknis, mesin komputasi, kernel eksposur, dan status model |
| POST | `/v1/observations` | Validasi, analisis computer vision, dan simpan metadata observasi |
| GET | `/v1/observations` | Daftar catatan milik subjek terautentikasi |
| GET | `/v1/observations/timeline` | Lini masa teknis per situs anatomi dengan delta dan jarak perseptual |
| GET | `/v1/observations/{id}` | Baca satu observasi milik subjek |

Respons observasi mencakup metrik dasar dan metrik computer vision: `brightness_mean`, `contrast_stddev`, `edge_strength_mean`, `sharpness_laplacian`, `edge_density`, `colorfulness`, `luminance_entropy`, `shadow_clip_ratio`, `highlight_clip_ratio`, `quality_score`, `perceptual_hash`, `analysis_version`, `quality_signals`, dan `quality_gate`.

Lihat [API Guide](docs/api.md), [Architecture](docs/architecture.md), dan [Development Guide](docs/development.md).

## Kontrol mutasi dan kualitas

~~~bash
ruff check .
mypy src
pytest
cargo fmt --manifest-path rust/Cargo.toml -- --check
cargo clippy --manifest-path rust/Cargo.toml --all-targets -- -D warnings
cargo test --manifest-path rust/Cargo.toml --release
cd blood && blood check && blood test --engine vm
alembic upgrade head
~~~

Perintah lengkap tersedia melalui `make verify`. Semua kode baru harus mempertahankan batas klinis, tidak menyimpan gambar asli, dan tidak menambah komentar kode sebaris; kontrak perilaku ditulis di dokumentasi.

## Kebijakan pemeliharaan

Scope dipelihara oleh ZYcerope sendiri pada tahap ini. Permintaan tarik dari luar tidak diterima. Tidak ada bot kontributor, tidak ada aksi GitHub yang membuat komit, dan tidak ada otomasi dependensi yang membuka permintaan tarik. Repositori bersifat publik, tetapi belum ada lisensi yang dipilih; visibilitas publik tidak memberi izin untuk menggunakan, mengubah, atau mendistribusikan kode. Lisensi hanya ditambahkan setelah pemilik memilih ketentuannya.

## Referensi riset

- Proyek bahasa Blood, rilis 0.0.25: [anomalyco/blood](https://github.com/anomalyco/blood)
- Hasler, D. dan Süsstrunk, S. (2003), *Measuring Colourfulness in Natural Images*, Human Vision and Electronic Imaging.
- Dokumentasi PyO3, Rayon, Pillow, FastAPI, dan SQLAlchemy sesuai versi yang dikunci di `pyproject.toml` dan `rust/Cargo.toml`.
- Referensi klinis dan regulasi ada di [docs/clinical-safety.md](docs/clinical-safety.md).
