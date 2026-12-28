# Panduan pengembangan

## Kebutuhan

- Python 3.15
- PostgreSQL untuk pengembangan mirip produksi
- Rust 1.101.0 dan toolchain build C untuk ekstensi native
- Ultralytics YOLO26 lewat paket `ultralytics`
- Docker bila ingin mencoba alur container

## Pemasangan

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
cp .env.example .env
~~~

Isi rahasia JWT dan sidik jari dengan nilai baru yang berbeda. Jangan pakai nilai contoh.

Paket `ultralytics` ikut memasang PyTorch dan OpenCV. Di mesin tanpa GPU, pasang wheel PyTorch CPU lebih dulu:

~~~bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision
~~~

Di Linux minimal, OpenCV butuh pustaka `libgl1`, `libglib2.0-0`, dan `libxcb1`. Image Docker produksi sudah memasangnya.

## Database

Pakai URL PostgreSQL di `SCOPE_DATABASE_URL` untuk pekerjaan mirip produksi. Untuk lokal, URL SQLite bawaan cukup. Jalankan migrasi:

~~~bash
alembic upgrade head
~~~

Lihat riwayat migrasi:

~~~bash
alembic history
~~~

Migrasi `0003_scope_alpha_vision` menambah metrik computer vision, hash perseptual, versi analisis, metrik lanjutan, dan indeks hash per subjek. Migrasi `0004_scope_yolo_detection` menambah kolom JSON `detections`.

## Menjalankan layanan

~~~bash
uvicorn scope_backend.main:app --reload
~~~

Pada permintaan pertama dengan `SCOPE_YOLO_MODEL_PATH=yolo26n.pt`, Ultralytics mengunduh bobot resmi ke direktori kerja. Untuk bobot kuku sendiri, taruh di `models/` (diabaikan Git) lalu setel `SCOPE_YOLO_MODEL_PATH=models/nail-yolo26.pt`.

## Pemeriksaan kualitas

~~~bash
ruff check .
mypy src
pytest
cargo fmt --manifest-path rust/Cargo.toml -- --check
cargo clippy --manifest-path rust/Cargo.toml --all-targets -- -D warnings
cargo test --manifest-path rust/Cargo.toml --release
alembic upgrade head
~~~

Atau jalankan semuanya:

~~~bash
make verify
~~~

## Ekstensi native Rust

Bangun pustaka lalu pasang ke lingkungan Python aktif:

~~~bash
cargo build --manifest-path rust/Cargo.toml --release
python scripts/install_native.py
pytest tests/test_compute.py tests/test_extended_compute.py
~~~

Fallback Python tetap jalan kalau ekstensi native belum terpasang. Build Docker produksi mengompilasi dan memasang modul native otomatis.

Modul Rust ada di `rust/src`: `stats`, `image`, `filter`, `color`, `texture`, `edges`, `descriptor`, `quality`, `vision`, dan `pipeline`. Tiap modul punya tes sendiri. Versi 0.1.8-smaga membuang modul yang tidak dipakai pipeline sehingga tes Rust tinggal 41.

Tiga binding yang diekspor:

- `vision_metrics` mengembalikan 13 metrik dasar.
- `extended_metrics` mengembalikan 22 metrik lanjutan, dHash, dan aHash.
- `histogram_summary` mengembalikan rasio klip bayangan, rasio klip sorotan, entropi 256 bin, median, dan persentil 5/95.

Adaptor Python di `src/scope_backend/compute/native.py` memvalidasi bentuk hasil. `fallback.py` menyediakan versi Python yang setara.

## Deteksi YOLO26

Kode deteksi ada di `src/scope_backend/ml/yolo.py`.

- `YoloDetector` memuat model secara malas, menjalankan prediksi di bawah kunci, menormalkan kotak ke 0–1, mengurutkan berdasarkan keyakinan, dan membatasi jumlah hasil.
- `get_yolo_detector` menyimpan satu detektor per kombinasi konfigurasi.
- `status()` melaporkan `ready`, `disabled`, atau `unavailable` tanpa mengunduh bobot.
- Tes di `tests/test_yolo_detection.py` memakai model palsu, jadi tidak butuh bobot atau GPU.
- Untuk mencoba model asli, pakai berkas bobot tepercaya dan PyTorch CPU. Jangan commit bobot.

## Batas machine learning

Tidak ada bobot klinis yang disertakan dan tidak ada inferensi penyakit yang aktif. Registri model memeriksa integritas artefak dan memblokir model yang belum disetujui. Deteksi YOLO26 hanya objek teknis. Jangan menambah checkpoint klinis, dataset privat, kredensial API, atau foto pasien.

## Konfigurasi

Semua variabel lingkungan memakai awalan `SCOPE_`. Daftar lengkap ada di `.env.example` dan kelas `Settings` di `src/scope_backend/config.py`.

| Variabel | Bawaan | Fungsi |
|---|---|---|
| `SCOPE_YOLO_ENABLED` | `true` | Aktifkan deteksi YOLO26 saat membuat observasi |
| `SCOPE_YOLO_MODEL_PATH` | `yolo26n.pt` | Nama model resmi atau jalur bobot tepercaya |
| `SCOPE_YOLO_CONFIDENCE` | `0.25` | Ambang keyakinan minimum |
| `SCOPE_YOLO_IMAGE_SIZE` | `640` | Ukuran gambar inferensi untuk Ultralytics |
| `SCOPE_YOLO_DEVICE` | kosong | Perangkat Ultralytics, misalnya `cpu` atau `0` |
| `SCOPE_YOLO_MAX_DETECTIONS` | `100` | Jumlah deteksi maksimal per gambar |
| `SCOPE_VISION_ANALYSIS_MAX_EDGE` | `1024` | Tepi maksimal thumbnail analisis |
| `SCOPE_INSPECTION_CONCURRENCY_LIMIT` | `4` | Inspeksi bersamaan maksimal |
| `SCOPE_RATE_LIMIT_ENABLED` | `true` | Aktifkan pembatas laju token bucket |
| `SCOPE_RATE_LIMIT_REQUESTS` | `120` | Kapasitas bucket per jendela |
| `SCOPE_RATE_LIMIT_WINDOW_SECONDS` | `60` | Jendela pengisian token |
| `SCOPE_JWT_MAX_LIFETIME_SECONDS` | `86400` | Umur token maksimal |
| `SCOPE_MODEL_MANIFEST_PATH` | kosong | Manifes model klinis opsional untuk registri |
