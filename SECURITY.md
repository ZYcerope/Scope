# Kebijakan keamanan

## Cakupan

Laporan keamanan diterima untuk branch utama Scope 0.1.8-smaga.

## Pelaporan

Jangan menulis detail eksploit, data pasien, token akses, gambar privat, atau dump database di issue publik. Pakai pelaporan kerentanan privat GitHub bila tersedia, atau hubungi pemilik repositori lewat jalur privat.

Sertakan commit yang terdampak, komponen, dampak, dan langkah reproduksi minimal tanpa data pribadi atau medis.

## Perlindungan saat ini

- Batas ukuran unggahan, piksel terdecode, tepi analisis, dan inspeksi bersamaan.
- Pemeriksaan tanda tangan biner sebelum decode, verifikasi Pillow berbasis isi, dan penolakan frame yang tidak cocok dengan format terdeteksi.
- Peringatan decompression bomb diperlakukan sebagai error. Gambar multi-frame dan animasi ditolak.
- Validasi JWT: tanda tangan, issuer, audience, peran, klaim waktu, dan umur maksimal token dengan satu algoritma.
- Akses catatan dibatasi per subjek. Catatan subjek lain dibalas 404.
- Sidik jari HMAC-SHA256 dengan rahasia khusus. Fungsi verifikasi waktu-konstan yang tidak terpakai sudah dihapus di 0.1.8-smaga.
- Hash perseptual dHash dan aHash hanya untuk subjek pemilik. Input jarak Hamming divalidasi.
- Tidak ada penyimpanan gambar asli di API saat ini.
- Decode gambar dan inferensi YOLO26 dikirim lewat semaphore thread pool. Prediksi model diserialkan dengan kunci.
- Pembatas laju token bucket dengan memori kunci terbatas, `Retry-After`, dan header batas laju.
- ID korelasi permintaan, log JSON terstruktur, dan header keamanan lengkap termasuk HSTS di produksi. Respons besar dikompres dengan GZip bila diminta klien.
- Audit database untuk pembuatan observasi.
- Pool koneksi PostgreSQL terbatas dengan LIFO, pre-ping, dan recycle. Engine dibuang saat shutdown.
- Container non-root, filesystem baca-saja, kapabilitas Linux dilepas, dan `no-new-privileges`.
- Rahasia diberikan lewat environment.
- Registri model mengurung jalur artefak, membatasi ukuran, dan memverifikasi digest bertahap.
- CI hanya punya izin baca dan tidak membuat commit atau menjalankan bot.

## Keamanan berkas model

YOLO26 dimuat oleh Ultralytics dan PyTorch. Hanya muat berkas model tepercaya dari jalur yang dikendalikan operator. Jangan menerima jalur model dari klien; jalur model hanya konfigurasi operator. Simpan bobot di luar Git, catat sumber dan digest-nya, lalu tinjau sebelum deploy. `yolo26n.pt` bawaan diunduh Ultralytics dari aset rilis resmi saat pertama dipakai.

## Syarat deployment

Proyek ini belum disetujui untuk pemakaian klinis dan belum menjadi platform data medis yang tervalidasi penuh. Sebelum menangani data pengguna atau data kesehatan nyata, tambahkan dan tinjau penyedia identitas produksi, rotasi kunci, pembatas laju di tepi, enkripsi dan backup database, pemindaian dependensi dan container, peringatan operasional, kontrol retensi dan penghapusan, serta proses respons insiden.

Jangan pernah commit berkas `.env`, dataset privat, bobot berlisensi terbatas, atau gambar pengguna.
