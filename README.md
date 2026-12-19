# Simulator Cache Memory: 2-Way Set-Associative + Victim Buffer

Proyek Akhir Mata Kuliah **Organisasi dan Arsitektur Komputer (OAK)**  
Program Studi Informatika, Fakultas Teknik, Universitas Bengkulu (2025/2026)

**Judul Proyek:** *Optimalisasi Cache Memory Menggunakan Pemetaan 2-Way Set-Associative dan Victim Buffer untuk Mengurangi Conflict Miss*

---

## Anggota Kelompok

| Nama | NPM | Peran Utama |
|---|---|---|
| Rifqi Reis Ramadhan | `G1A025003` | Simulation / Architecture Team |
| Kevin Prasetiyo | `G1A025061` | Simulation / Performance Team |
| Rafif Naufal Hibatullah | `G1A025079` | Architecture Designer |

---

## Gambaran Arsitektur & Spesifikasi Model

Simulator memodelkan perilaku akses memori secara logis menggunakan Python (tanpa dependensi eksternal) untuk membandingkan dua arsitektur dengan kapasitas cache utama yang sama (**8 blok × 4 byte = 32 byte**) pada ruang alamat **8-bit (256 alamat, `0x00`–`0xFF`)**:

| Parameter Arsitektur | Model A — Baseline (Direct-Mapped) | Model B — Usulan (2-Way + Victim Buffer) |
|---|---|---|
| Kapasitas Cache Utama | 8 Blok × 4 Byte = 32 Byte | 4 Set × 2 Way × 4 Byte = 32 Byte |
| Pemetaan | 1-Way (Direct-Mapped) | 2-Way Set-Associative |
| Pemecahan Alamat (8-bit) | `Tag 3-bit \| Index 3-bit \| Offset 2-bit` | `Tag 4-bit \| Index 2-bit \| Offset 2-bit` |
| Kebijakan Penggantian | Langsung timpa | **LRU** (cache utama) & **FIFO** (Victim Buffer) |
| Penyangga Tambahan | Tidak ada | **Victim Buffer 2 entri** (8 Byte, tag blok 6-bit) |
| Total Penyimpanan Data | 32 Byte | 40 Byte (`32B + 8B`) |
| Jumlah Komparator Tag | 1 komparator (3-bit) | 4 komparator (`2 × 4-bit` cache + `2 × 6-bit` VB) |
| Total Bit Metadata | 32 bit (`8 × (3 + 1)`) | 59 bit (`40` cache + `4` LRU + `14` VB + `1` FIFO) |
| Latensi Model (Total/Akses) | Hit: `1` siklus \| Miss: `20` siklus | Cache Hit: `1` \| Victim Hit: `2` \| Total Miss: `20` siklus |

### Asumsi & Batasan Model
1. Simulasi memodelkan perilaku logis cache secara diskrit (bukan pengukuran waktu fisik perangkat keras).
2. Latensi `1`, `2`, dan `20` siklus adalah total waktu per akses (waktu pengecekan tag sudah tercakup di dalamnya).
3. Workload bersifat *read-only*, sehingga kebijakan tulis (*write-through*) tidak memengaruhi hasil komparasi.
4. Pada desain **v2** (mengacu Jouppi, 1990), saat terjadi **Victim Hit**, blok dari Victim Buffer ditukar (*swap*) dengan blok korban LRU dari set cache utama. Simulator juga mempertahankan mode **v1 (No-Swap)** untuk perbandingan bukti revisi desain.

---

## Struktur Repositori

```text
.
├── config/
│   └── default_config.json          # Parameter arsitektur & latensi simulator
├── docs/                            # Panduan, proposal, diagram blok (.drawio & .jpeg), laporan, & referensi
├── results/                         # Keluaran eksperimen (JSON, CSV, dan ringkasan Markdown)
├── src/
│   ├── address.py                   # Pemecahan bit alamat 8-bit (Tag, Index, Offset)
│   ├── cli.py                       # Antarmuka CLI (`run` & `benchmark`)
│   ├── config.py                    # Loader konfigurasi & kalkulator kompleksitas metadata
│   ├── models.py                    # Implementasi Model A (Direct-Mapped) & Model B (2-Way + Victim Buffer)
│   ├── runner.py                    # Orkestrasi workload, verifikasi 6 skenario, & ekspor laporan
│   └── trace_loader.py              # Parser file trace (desimal & heksadesimal 0x00..0xFF)
├── tests/
│   └── test_simulator.py            # Unit & integration tests (unittest)
├── workloads/
│   ├── workload1_sequential.txt     # Pola akses sekuensial (64 akses)
│   ├── workload2_pingpong.txt       # Pola konflik berulang pada indeks sama (32 akses)
│   ├── workload3_mixed.txt          # Pola campuran: sekuensial, strided, & pengulangan lokal (49 akses)
│   └── scenarios/                   # 6 skenario fungsional wajib (Cold Start s.d. Alamat Ekstrem)
└── main.py                          # Entrypoint CLI
```

---

## Cara Menjalankan (Reproducibility)

Prasyarat: **Python 3.10+** (tanpa pustaka pihak ketiga).

### 1. Menjalankan Seluruh Pengujian Otomatis (`unittest`)
```bash
python3 -m unittest discover -s tests -v
```

### 2. Menjalankan Benchmark Lengkap (3 Workload + 6 Skenario Wajib)
Perintah ini menjalankan seluruh eksperimen secara terkontrol dari state cache kosong dan mengekspor hasilnya ke direktori `results/`:
```bash
python3 main.py benchmark
```
Tambahkan `--verbose` untuk melihat log akses langkah demi langkah pada setiap skenario.

### 3. Menjalankan Trace File atau Alamat Kustom
```bash
# Dari file trace
python3 main.py run --trace workloads/workload2_pingpong.txt --verbose

# Dari daftar alamat inline (desimal maupun heksadesimal)
python3 main.py run --addresses 0 32 64 0 0 --verbose
```

---

## Ringkasan Hasil Eksperimen

| Workload | Model | Akses | Cache Hit | Victim Hit | Total Miss | Effective Hit Rate | AMAT (siklus) |
|---|---|---:|---:|---:|---:|---:|---:|
| Workload 1 (Sekuensial) | Baseline (Direct-Mapped) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 1 (Sekuensial) | Usulan v1 (No-Swap) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 1 (Sekuensial) | Usulan v2 (Jouppi Swap) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 2 (Konflik Ping-Pong) | Baseline (Direct-Mapped) | 32 | 0 | 0 | 32 | 0.00% | 20.0000 |
| Workload 2 (Konflik Ping-Pong) | Usulan v1 (No-Swap) | 32 | 17 | 11 | 4 | 87.50% | 3.7188 |
| Workload 2 (Konflik Ping-Pong) | Usulan v2 (Jouppi Swap) | 32 | 8 | 20 | 4 | 87.50% | 4.0000 |
| Workload 3 (Campuran) | Baseline (Direct-Mapped) | 49 | 17 | 0 | 32 | 34.69% | 13.4082 |
| Workload 3 (Campuran) | Usulan v1 (No-Swap) | 49 | 28 | 9 | 12 | 75.51% | 5.8367 |
| Workload 3 (Campuran) | Usulan v2 (Jouppi Swap) | 49 | 30 | 7 | 12 | 75.51% | 5.7959 |

### Verifikasi 6 Skenario Fungsional Wajib
Semua skenario (`s1_cold_start` hingga `s6_extreme_addresses`) terverifikasi **PASS** pada [results/summary_report.md](results/summary_report.md).

### Catatan Trade-off & Revisi Desain (v1 → v2)
- **Baseline vs Usulan:** Pada pola konflik berindeks sama (**Workload 2**), Direct-Mapped mengalami *conflict miss* 100% (`AMAT = 20.00` siklus), sedangkan arsitektur usulan menekan miss menjadi `12.50%` (`Effective Hit Rate = 87.50%`, `AMAT = 4.00` siklus pada v2). Peningkatan ini dibayar dengan tambahan penyimpanan data `+8 byte` (`32B -> 40B`), komparator tag (`1 -> 4`), dan metadata (`32 -> 59 bit`).
- **v1 (No-Swap) vs v2 (Jouppi Swap):** Pada **Workload 3** yang memiliki *temporal locality*, mekanisme *swap* pada v2 menurunkan AMAT (`5.8367 -> 5.7959` siklus) karena blok hangat kembali dipromosikan ke cache utama (`1` siklus). Pada rotasi siklik seragam (**Workload 2**), *swap* memindahkan blok keluar-masuk Victim Buffer sehingga v1 sedikit lebih cepat (`3.7188` vs `4.0000` siklus).

---

## Referensi Utama
- Jouppi, N. P. (1990). *Improving direct-mapped cache performance by the addition of a small fully-associative cache and prefetch buffers*. ISCA ’90, 364–373.
- Patterson, D. A., & Hennessy, J. L. *Computer Organization and Design (RISC-V Edition)*, Chapter 5: Exploiting Memory Hierarchy.
