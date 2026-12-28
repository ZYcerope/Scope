# Keselamatan klinis dan tujuan penggunaan

## Tujuan penggunaan di 0.1.8-smaga

Scope adalah backend teknis tahap riset. Layanan menerima gambar untuk dicek integritasnya, menjalankan detektor objek YOLO26, menghitung metrik kualitas tangkapan, mencatat metadata observasi, dan menyediakan lini masa teknis per lokasi kuku.

Scope tidak menafsirkan makna klinis.

Layanan ini tidak boleh disebut alat diagnosis, pengganti klinisi, alat yang memastikan atau menyingkirkan gangguan kuku, sumber obat atau pengobatan, atau model yang sudah tervalidasi klinis.

Respons kapabilitas API menyatakan dengan jelas bahwa diagnosis penyakit dan rekomendasi pengobatan dimatikan.

## Sinyal gambar dan deteksi

Kecerahan, kontras, kekuatan tepi, ketajaman, kepadatan tepi, colorfulness, entropi, rasio klip, keseimbangan eksposur, jarak perseptual, dan skor kualitas menjelaskan sifat tangkapan. Nilai itu bukan fitur penyakit dan tidak boleh diubah menjadi skor medis tanpa protokol riset tervalidasi yang terpisah.

Deteksi YOLO26 melaporkan kelas objek, keyakinan, dan kotak pembatas. Model bawaan `yolo26n.pt` adalah detektor objek COCO umum, bukan pengklasifikasi gangguan kuku. Model deteksi kuku buatan sendiri pun tetap menghasilkan deteksi teknis, bukan diagnosis, sampai lolos validasi klinis terpisah.

Gambar yang resolusinya rendah, gelap, terlalu terang, kontrasnya rendah, kabur, datar, terpotong, atau pencahayaannya tidak rata bisa ditandai untuk diambil ulang. Lolos pemeriksaan ini belum berarti foto layak secara klinis.

## Kenapa harus hati-hati

Studi prospektif 2026 yang membandingkan sistem AI umum dengan ahli medis untuk diagnosis gangguan kuku melaporkan keandalan diagnosis yang rendah pada sistem AI umum yang diuji. Tinjauan riset kesehatan kuku berbasis AI tahun 2026 juga menyebut dataset kecil, validasi eksternal terbatas, dan keterwakilan warna kulit serta bentuk kuku yang belum memadai.

Temuan itu membuat classifier yang belum tervalidasi tidak pantas dipasang sebagai endpoint diagnosis untuk konsumen.

## Syarat sebelum model diagnosis diaktifkan

1. Tetapkan pernyataan tujuan penggunaan yang sempit dan populasi sasaran.
2. Pastikan asal data sah dan ada catatan izin penggunaan.
3. Dapatkan label acuan yang dikonfirmasi ahli dan catat kualifikasi peninjaunya.
4. Pisahkan data latih, tuning, dan evaluasi di tingkat pasien.
5. Ukur sensitivitas, spesifisitas, nilai prediktif, kalibrasi, interval kepercayaan, dan mode kegagalan.
6. Evaluasi subkelompok klinis dan kondisi pencitraan yang relevan.
7. Lakukan validasi eksternal dengan data independen.
8. Definisikan sikap abstain untuk kasus berkualitas rendah, tidak pasti, dan di luar distribusi.
9. Minta telaah dari ahli dermatologi dan keselamatan klinis.
10. Selesaikan telaah privasi, keamanan, human factors, dan regulasi sesuai yurisdiksi.
11. Definisikan pemantauan, rollback, laporan insiden, dan kontrol perubahan model.

## Izin dan privasi

Endpoint observasi mewajibkan flag izin proses dan string versi izin. Ini kontrol teknis, bukan penentuan hukum bahwa izin cukup di semua yurisdiksi.

Versi ini tidak menyimpan gambar sumber. Yang disimpan adalah sidik jari, metadata teknis, dan hasil deteksi. Pemakaian produksi tetap butuh penilaian dampak privasi, jadwal retensi, alur penghapusan, audit akses, dan sistem identitas yang sudah ditelaah. Perlindungan tambahan diperlukan untuk anak-anak dan kelompok rentan lain.

## Telaah manusia

Setiap keluaran model di masa depan harus mencantumkan tujuan penggunaan, kualitas masukan, keterbatasan, ketidakpastian, versi model, ringkasan data latih, dan bukti validasi. Klinisi yang berkompeten harus menafsirkan temuan klinis apa pun secara independen.

## Referensi

- [Human expertise or artificial intelligence? A prospective study on nail disorder diagnosis, npj Digital Medicine (2026)](https://www.nature.com/articles/s41746-026-02850-9)
- [Reimagining Nail Health: The Next Frontier in Dermatologic Innovation (2026)](https://www.sciencedirect.com/science/article/pii/S2667026726000858)
- [FDA Clinical Decision Support Software Guidance, January 2026](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software)
