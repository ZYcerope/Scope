# Tata kelola data

## Versi saat ini

Scope 0.1.8-smaga tidak menyertakan dataset foto kuku, tidak menyimpan gambar asli yang diunggah, dan tidak melatih model dari kiriman pengguna.

API menyimpan sidik jari gambar berkunci, hash perseptual 64 bit per subjek, metadata teknis, dan daftar deteksi YOLO26 (ID kelas, nama kelas, keyakinan, kotak ternormalisasi). Kunci sidik jari harus terpisah dari database. Hash perseptual dan deteksi adalah metadata teknis perkiraan. Batasi aksesnya ke subjek pemilik dan jangan menyajikannya sebagai fitur klinis atau pengenal yang bisa dibalik.

## Bobot model

Tidak ada bobot yang di-commit ke repo. `yolo26n.pt` bawaan diunduh dari Ultralytics saat runtime dan merupakan model COCO umum. Bobot deteksi kuku khusus yang dipasok lewat `SCOPE_YOLO_MODEL_PATH` harus punya asal yang terdokumentasi, lisensi yang mengizinkan pemakaiannya, dan versi checkpoint yang tercatat. Bobot bisa memuat data latih yang terhafal. Perlakukan sebagai artefak sensitif dan tinjau sebelum didistribusikan.

## Sebelum menambah dataset

Setiap pengumpulan data butuh sumber yang terdokumentasi dan dasar hukum yang jelas, catatan lisensi atau izin yang sesuai, pemisahan antara akses publik dan izin untuk melatih atau mendistribusikan, telaah de-identifikasi dan privasi, metadata tangkapan bila ada, versi dataset dengan manifes tak berubah, rencana pemisahan di tingkat subjek untuk mencegah kebocoran pasien, serta kebijakan retensi dan penghapusan.

## Kontrol anotasi

Label klinis harus dibuat atau dikonfirmasi tenaga profesional yang berkompeten. Simpan definisi label, bukti, peran peninjau, waktu anotasi, riwayat adjudikasi, dan ketidakpastian. Jangan menyimpulkan diagnosis pasti hanya dari foto.

## Evaluasi

Pisahkan data di tingkat pasien. Sisihkan situs atau periode pengumpulan independen untuk validasi eksternal. Laporkan interval kepercayaan, kalibrasi, performa subkelompok, dan kasus gagal. Akurasi saja tidak cukup.

## Retensi unggahan

Fitur penyimpanan gambar di masa depan butuh telaah desain terpisah yang mencakup enkripsi, kontrol akses, masa retensi, penghapusan, siklus backup, audit, dan respons insiden. Fitur itu tidak boleh diaktifkan hanya dengan menambah URL bucket di environment.
