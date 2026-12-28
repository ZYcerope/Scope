# Scope Blood specialist kernel

Folder ini berisi sebelas kernel spesialis Scope yang ditulis dengan bahasa Blood. Setiap kernel menangani satu tugas sempit pada buffer RGB8 yang sudah divalidasi oleh layanan Python. Seluruh simbol diekspor dari satu pustaka dinamis `libscope_blood.so`.

## Daftar kernel

| Berkas | Simbol C ABI | Keluaran `f64` | Isi |
|---|---|---|---|
| `exposure.blood` | `scope_blood_exposure_report` | 6 | Rasio klip, entropi 256 bin, median, p05, p95 |
| `tone.blood` | `scope_blood_tone_report` | 10 | Rata-rata, simpangan baku, skewness, kurtosis, min, max, p10, p25, p75, p90 |
| `color.blood` | `scope_blood_color_report` | 8 | Saturasi, kanal lawan, colorfulness, rasio kromatik |
| `histogram.blood` | `scope_blood_histogram_report` | 36 | 32 bin ternormalisasi, rata-rata, simpangan baku, entropi, bin dominan |
| `contrast.blood` | `scope_blood_contrast_report` | 14 | Statistik dan rasio klip per kanal serta global |
| `quadrant.blood` | `scope_blood_quadrant_report` | 7 | Empat kuadran, keseimbangan, ketidakseimbangan vertikal dan horizontal |
| `focus.blood` | `scope_blood_focus_report` | 6 | Gradien Sobel, Tenengrad, varians Laplacian, kepadatan tepi, Laplacian absolut |
| `noise.blood` | `scope_blood_noise_report` | 5 | Residual lokal, estimasi noise, rasio tenang dan sibuk |
| `orientation.blood` | `scope_blood_orientation_report` | 9 | Delapan bin orientasi, bin dominan |
| `uniformity.blood` | `scope_blood_uniformity_report` | 6 | Statistik blok 8x8, rasio blok datar dan sibuk |
| `grid.blood` | `scope_blood_grid_report` | 16 | Rata-rata luminans grid 4x4 |

Kernel tanpa dimensi memakai tanda tangan berikut:

~~~c
int32_t scope_blood_exposure_report(
    const uint8_t *rgb_ptr,
    size_t rgb_len,
    double *out_ptr,
    size_t out_len
);
~~~

Kernel spasial menerima lebar dan tinggi di antara panjang buffer dan keluaran:

~~~c
int32_t scope_blood_quadrant_report(
    const uint8_t *rgb_ptr,
    size_t rgb_len,
    uint32_t width,
    uint32_t height,
    double *out_ptr,
    size_t out_len
);
~~~

Kode kembali: `0` sukses, `-1` buffer keluaran terlalu kecil, `-2` masukan atau dimensi tidak valid.

## Uji dan pembangunan

~~~bash
blood check
blood test --engine vm
blood build scope_blood \
  --emit cdylib --emit-header exposure.h -o libscope_blood.so
~~~

Persyaratan: Blood 0.0.25 dan Clang 16 atau lebih baru. Di Linux x86-64, arsitektur CPU harus mendukung AVX2 dan BMI2, atau bangun dengan `BLOOD_CPU=generic`. Skrip `scripts/build_blood.sh` menjalankan ketiga perintah di atas.

## Isolasi dan fallback

Blood 0.0.25 adalah perangkat lunak pra-alpha. Scope memuat pustaka ini secara defensif melalui `ctypes`, memeriksa trap dan kode kembali, memvalidasi keluaran hingga, lalu memakai fallback Python per kernel bila pustaka tidak ada atau gagal. Layanan tidak pernah bergantung pada Blood untuk kebenaran hasil. Lihat `src/scope_backend/compute/blood.py` dan `src/scope_backend/compute/blood_fallback.py`.
