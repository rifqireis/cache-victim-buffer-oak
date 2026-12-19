# Simulator Cache Memory: 2-Way Set-Associative + Victim Buffer

Repositori simulator untuk Project Akhir mata kuliah **Organisasi dan Arsitektur Komputer (OAK)**, Program Studi Informatika, Fakultas Teknik, Universitas Bengkulu (2025/2026).

Judul proyek: *Optimalisasi Cache Memory Menggunakan Pemetaan 2-Way Set-Associative dan Victim Buffer untuk Mengurangi Conflict Miss*.

## Anggota Kelompok

| Nama | NPM | Peran |
|---|---|---|
| Rifqi Reis Ramadhan | `G1A025003` | Simulation Engineer |
| Kevin Prasetiyo | `G1A025061` | Performance Analyst |
| Rafif Naufal Hibatullah | `G1A025079` | Architecture Designer |

## Spesifikasi Model

Simulator ditulis dengan Python standar (tanpa library tambahan) untuk membandingkan kinerja akses memori 8-bit (`0x00` sampai `0xFF`, 256 alamat) dengan ukuran blok 4 byte dan kapasitas cache utama sama-sama 8 blok (32 byte).

| Parameter | Baseline (Direct-Mapped) | Kontrol (2-Way Tanpa VB) | Usulan (2-Way + Victim Buffer) |
|---|---|---|---|
| Organisasi Cache Utama | 8 blok x 1 way (32 byte) | 4 set x 2 way (32 byte) | 4 set x 2 way (32 byte) |
| Pemecahan Alamat (8-bit) | Tag 3 / Index 3 / Offset 2 | Tag 4 / Index 2 / Offset 2 | Tag 4 / Index 2 / Offset 2 |
| Kebijakan Penggantian | Langsung timpa | LRU per set | LRU per set + FIFO (VB) |
| Penyangga Tambahan | Tidak ada | Tidak ada | Victim Buffer 2 entri (8 byte) |
| Total Penyimpanan Data | 32 byte | 32 byte | 40 byte (32 + 8) |
| Komparator Tag | 1 (3-bit) | 2 (4-bit) | 4 (2x 4-bit cache + 2x 6-bit VB) |
| Total Bit Metadata | 32 bit | 44 bit | 59 bit |
| Latensi per Akses | Hit 1 / Miss 20 siklus | Hit 1 / Miss 20 siklus | Hit 1 / Victim Hit 2 / Miss 20 siklus |

Model kontrol `2-Way Tanpa VB` disertakan supaya kita bisa melihat mana peningkatan yang berasal dari perubahan pemetaan ke 2-way dan mana tambahan dari Victim Buffer.

### Asumsi dan Batasan
1. Simulasi ini memodelkan logika hit/miss secara diskrit, bukan waktu eksekusi fisik pada perangkat keras.
2. Nilai latensi 1, 2, dan 20 siklus adalah total waktu per akses (sudah termasuk pengecekan tag, bukan 1 + 20 siklus).
3. Asumsi waktu hit cache utama sama-sama 1 siklus untuk kedua desain merupakan penyederhanaan yang cenderung menguntungkan desain usulan. Di perangkat keras nyata, Direct-Mapped biasanya lebih cepat karena tidak perlu memilih way dan hanya memakai satu komparator.
4. Trace uji hanya berisi operasi baca (*read-only*), sehingga kebijakan tulis (*write-through*) tidak memengaruhi hasil perbandingan.
5. Pada mode `v2` (mengacu Jouppi, 1990), saat terjadi *Victim Hit* blok dari Victim Buffer ditukar (*swap*) dengan blok LRU di set cache utama. Mode `v1` (*no-swap*) tetap disimpan untuk membandingkan efek perubahan desain.

## Struktur Folder

```text
.
├── config/
│   └── default_config.json
├── docs/
│   ├── A. Desain Baseline (Direct-Mapped Cache - 8 Blok).drawio.drawio
│   ├── B. Desain Usulan (2-Way Set-Associative + Victim Buffer).drawio.drawio
│   ├── Laporan_Project_Akhir_Oarkom_revisi.docx
│   ├── PANDUAN_LANJUTAN_TIM.md
│   ├── PANDUAN_LANJUTAN_TIM.pdf
│   ├── Panduan Kerja dan Proposal Project Akhir OAK.pdf
│   ├── Panduan_Project_Akhir_Organisasi_dan_Arsitektur_Komputer.pdf
│   ├── diagram_baseline.jpeg
│   ├── diagram_usulan.jpeg
│   ├── proposal_1_halaman.pdf
│   └── referensi/
├── results/
│   ├── screenshots/
│   │   ├── terminal_benchmark.png
│   │   └── terminal_s4_victim_hit.png
│   ├── benchmark_workloads.csv
│   ├── benchmark_workloads.json
│   ├── scenarios_report.json
│   ├── summary_report.md
│   └── v1_vs_v2_comparison.json
├── src/
│   ├── address.py
│   ├── cli.py
│   ├── config.py
│   ├── models.py
│   ├── runner.py
│   └── trace_loader.py
├── tests/
│   └── test_simulator.py
├── workloads/
│   ├── workload1_sequential.txt
│   ├── workload2_pingpong.txt
│   ├── workload3_mixed.txt
│   └── scenarios/
└── main.py
```

## Cara Menjalankan

Butuh Python 3.10 atau lebih baru.

```bash
# Jalankan unit test
python3 -m unittest discover -s tests -v

# Jalankan 3 workload utama + 6 skenario wajib dan simpan hasil ke results/
python3 main.py benchmark

# Jalankan satu file trace dengan log per langkah
python3 main.py run --trace workloads/scenarios/s4_eviction_victim_hit.txt --verbose

# Jalankan daftar alamat langsung (desimal atau hex 0x..)
python3 main.py run --addresses 0 32 64 0 0 --verbose
```

## Ringkasan Hasil Pengujian

| Workload | Model | Akses | Cache Hit | Victim Hit | Miss | Hit Rate Efektif | AMAT (siklus) |
|---|---|---:|---:|---:|---:|---:|---:|
| Workload 1 (Sekuensial) | Baseline (Direct-Mapped) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 1 (Sekuensial) | Kontrol (2-Way Tanpa VB) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 1 (Sekuensial) | Usulan v1 (2-Way + VB No-Swap) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 1 (Sekuensial) | Usulan v2 (2-Way + VB Swap) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 2 (Konflik Ping-Pong) | Baseline (Direct-Mapped) | 32 | 0 | 0 | 32 | 0.00% | 20.0000 |
| Workload 2 (Konflik Ping-Pong) | Kontrol (2-Way Tanpa VB) | 32 | 8 | 0 | 24 | 25.00% | 15.2500 |
| Workload 2 (Konflik Ping-Pong) | Usulan v1 (2-Way + VB No-Swap) | 32 | 17 | 11 | 4 | 87.50% | 3.7188 |
| Workload 2 (Konflik Ping-Pong) | Usulan v2 (2-Way + VB Swap) | 32 | 8 | 20 | 4 | 87.50% | 4.0000 |
| Workload 3 (Campuran) | Baseline (Direct-Mapped) | 49 | 17 | 0 | 32 | 34.69% | 13.4082 |
| Workload 3 (Campuran) | Kontrol (2-Way Tanpa VB) | 49 | 30 | 0 | 19 | 61.22% | 8.3673 |
| Workload 3 (Campuran) | Usulan v1 (2-Way + VB No-Swap) | 49 | 28 | 9 | 12 | 75.51% | 5.8367 |
| Workload 3 (Campuran) | Usulan v2 (2-Way + VB Swap) | 49 | 30 | 7 | 12 | 75.51% | 5.7959 |

Tabel lengkap (termasuk hasil 6 skenario wajib dan rincian bit metadata) ada di [results/summary_report.md](results/summary_report.md) dan data mentahnya di [results/benchmark_workloads.csv](results/benchmark_workloads.csv).

Beberapa hal yang terlihat dari hasil di atas:
- Pada Workload 1 (sekuensial 32 byte), keempat model sama persis karena seluruh blok muat di cache utama.
- Pada Workload 2 (konflik berulang kelipatan 32 di Index 0), Baseline mengalami miss 100%. Pemetaan 2-way saja menaikkan hit rate menjadi 25.00% (`AMAT 15.25`), dan tambahan Victim Buffer mendorong hit rate efektif sampai 87.50% (`AMAT 4.00` pada v2).
- Pada Workload 3 (campuran), 2-way menyumbang kenaikan `+26.53%` hit rate dan Victim Buffer menambah `+14.29%` lagi hingga total 75.51%.
- Perbandingan `v1` vs `v2` menunjukkan trade-off tergantung pola akses: `v2` (swap) unggul tipis di Workload 3 (`5.7959` dibanding `5.8367` siklus) karena blok hangat kembali ke cache utama, sedangkan di Workload 2 yang berisi rotasi siklik 3 sampai 4 blok, `v1` (no-swap) sedikit lebih cepat (`3.7188` dibanding `4.0000` siklus).
- Pada skenario `s5_capacity_overflow` (16 blok unik bergantian), kedua desain sama-sama mengalami 32/32 miss karena ukuran working set melebihi total kapasitas 10 blok (8 cache utama + 2 Victim Buffer).

Catatan teknis untuk tim: pada Workload 2 kita memakai alamat kelipatan 32 (`0, 32, 64, 96`), bukan `0, 16, 32` seperti contoh awal di panduan kerja. Alasannya, pada Direct-Mapped 8 blok x 4 byte (3-bit index), alamat `16` jatuh ke Index 4 sehingga tidak bentrok dengan `0` dan `32` (Index 0).

## Catatan Penggunaan AI dan Verifikasi

Selama pengembangan kode simulator dan perapihan dokumentasi, AI generatif digunakan sebagai alat bantu penulisan kode, penyusunan struktur pengujian, dan penyuntingan dokumen. Seluruh spesifikasi arsitektur, pemecahan bit alamat, perhitungan metadata (32 vs 44 vs 59 bit), rancangan trace uji, serta angka hasil eksperimen diperiksa ulang terhadap referensi kuliah dan diverifikasi lewat 11 unit test otomatis (`unittest`) serta pengecekan trace manual langkah demi langkah. Repositori ini dibuat untuk keperluan tugas kuliah (bebas dipakai ulang untuk referensi belajar).

## Referensi
- Jouppi, N. P. (1990). *Improving direct-mapped cache performance by the addition of a small fully-associative cache and prefetch buffers*. Proceedings of ISCA ’90, 364–373.
- Patterson, D. A., & Hennessy, J. L. *Computer Organization and Design (RISC-V Edition)*, Chapter 5: Exploiting Memory Hierarchy.
