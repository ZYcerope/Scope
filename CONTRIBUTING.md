# Kebijakan pemeliharaan dan kontribusi

Scope saat ini dirawat sendiri oleh ZYcerope. Permintaan tarik dari luar belum diterima. Repositori punya satu kontributor dan satu identitas penulis di riwayatnya. Bot, penulis bersama otomatis, robot dependensi, dan commit dari GitHub Actions tidak diizinkan.

## Standar rekayasa

- Jaga batas antara HTTP, domain, layanan, persistensi, deteksi, dan komputasi.
- Pakai antarmuka bertipe, objek hasil yang tidak berubah, dan fungsi dengan tanggung jawab jelas.
- Jangan menambah komentar kode sebaris. Tulis kontrak perilaku dan alasan desain di dokumentasi.
- Jaga dependensi runtime tetap sedikit dan beri alasan untuk setiap tambahan.
- Pertahankan batas pemrosesan gambar dan akses per subjek.
- Komputasi native harus deterministik dan stabil secara numerik, dengan fallback Python bertipe.
- Pemuatan model YOLO26 harus malas, jalur model diatur operator, inferensi dibatasi, dan kegagalan harus terlihat jelas.
- Tambah tes regresi untuk perubahan perilaku.
- Jalankan Ruff, mypy, pytest, Cargo fmt, Clippy, tes Rust, dan migrasi Alembic sebelum mengubah branch utama.
- Jangan menambah keluaran model atau label diagnosis tanpa tata kelola klinis independen.
- Jangan menambah antarmuka pengguna atau kode presentasi ke repositori backend ini.

## Kebijakan data

Jangan menambah gambar pasien yang bisa diidentifikasi, rekam medis privat, data pribadi, kredensial, token API, atau dump database ke commit, issue, pull request, atau fixture tes. Pakai fixture sintetis atau materi dengan izin terdokumentasi.

## Disiplin rilis

Perubahan versi harus memperbarui metadata paket Python, versi paket, versi crate Rust, README, dan changelog bersamaan. CI memvalidasi kode dan membangun artefak; CI tidak boleh membuat atau mendorong commit. Commit memakai identitas pemilik repositori dan tanpa trailer penulis otomatis.

## Cakupan medis

Perangkat lunak ini hanya mencatat pengukuran teknis gambar dan deteksi objek. Perubahan di masa depan yang memengaruhi tafsiran klinis butuh pernyataan tujuan penggunaan, telaah ahli, bukti validasi, telaah privasi, dan penilaian regulasi sesuai yurisdiksi.
