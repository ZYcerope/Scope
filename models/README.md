# Kebijakan artefak model

Tidak ada bobot model terlatih yang disertakan di repositori ini.

## Deteksi YOLO26

`SCOPE_YOLO_MODEL_PATH=yolo26n.pt` bawaan memakai model COCO umum resmi yang diunduh Ultralytics saat pertama dipakai. Model ini mendeteksi objek umum dan bukan model gangguan kuku.

Untuk deteksi kuku khusus, latih atau dapatkan model YOLO26 dengan asal yang terdokumentasi, lalu taruh berkas bobotnya di direktori ini, misalnya `models/nail-yolo26.pt`. Berkas bobot di direktori ini diabaikan Git. Arahkan `SCOPE_YOLO_MODEL_PATH` ke berkas itu dan pastikan label serta perilaku keyakinannya sesuai tugas yang dimaksud.

## Registri model klinis

Manifes model klinis di masa depan harus menyebut nama model dan versi tetap, jalur artefak relatif dan digest SHA-256, tujuan penggunaan dan batasannya, ID dataset latih dan asalnya, definisi label dan proses anotasi ahli, dataset evaluasi internal dan eksternal, strategi pemisahan di tingkat pasien, metrik performa dengan interval kepercayaan, kalibrasi dan perilaku abstain, evaluasi subkelompok dan keterbatasan yang diketahui, model card dan referensi telaah klinis, status persetujuan, serta peninjau yang bertanggung jawab.

Registri menolak jalur absolut, mencegah artefak keluar dari direktori manifes, membatasi ukuran artefak, dan menghitung digest secara bertahap.

Digest yang cocok hanya kontrol integritas, bukan izin klinis. Deployment tetap diblokir sampai ada proses tata kelola independen yang berjalan dan terpasang.
