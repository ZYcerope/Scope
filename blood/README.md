# Scope Blood specialist kernel

Folder ini berisi kernel spesialis Scope yang ditulis dengan bahasa Blood. Kernel ini hanya menangani satu tugas sempit: laporan eksposur luminans dari buffer RGB8 yang sudah divalidasi oleh layanan Python.

## Kontrak

File `exposure.blood` mengekspor fungsi C ABI berikut:

~~~c
int32_t scope_blood_exposure_report(
    const uint8_t *rgb_ptr,
    size_t rgb_len,
    double *out_ptr,
    size_t out_len
);
~~~

Keluaran `out` berisi enam nilai `double`:

1. rasio piksel klip bayangan, luminans di bawah 8;
2. rasio piksel klip sorotan, luminans di atas 247;
3. entropi histogram luminans dalam bit;
4. median luminans ternormalisasi 0–1;
5. persentil 5 luminans ternormalisasi 0–1;
6. persentil 95 luminans ternormalisasi 0–1.

Kode kembali: `0` sukses, `-1` buffer keluaran terlalu kecil, `-2` masukan RGB tidak valid.

## Uji dan pembangunan

~~~bash
blood check
blood test --engine vm
blood build scope_blood.exposure.exposure_report \
  --emit cdylib --emit-header exposure.h -o libscope_blood.so
~~~

Persyaratan: Blood 0.0.25 dan Clang 16 atau lebih baru. Di Linux x86-64, arsitektur CPU harus mendukung AVX2 dan BMI2, atau bangun dengan `BLOOD_CPU=generic`.

## Isolasi dan fallback

Blood 0.0.25 adalah perangkat lunak pra-alpha. Scope memuat pustaka ini secara defensif melalui `ctypes`, memvalidasi trap dan keluaran, lalu memakai fallback Python bila pustaka tidak ada atau gagal. Layanan tidak pernah bergantung pada Blood untuk kebenaran hasil. Lihat `src/scope_backend/compute/blood.py`.
