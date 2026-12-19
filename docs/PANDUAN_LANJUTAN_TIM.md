# Panduan Lanjutan Tim — Project Akhir OAK

**Judul Proyek:** Optimalisasi Cache Memory Menggunakan Pemetaan 2-Way Set-Associative dan Victim Buffer untuk Mengurangi Conflict Miss  
**Mata Kuliah:** Organisasi dan Arsitektur Komputer (Informatika, Universitas Bengkulu, 2025/2026)  
**Repositori GitHub:** https://github.com/rifqireis/cache-victim-buffer-oak

| Nama | NPM | Peran |
|---|---|---|
| Rifqi Reis Ramadhan | `G1A025003` | Simulation Engineer |
| Kevin Prasetiyo | `G1A025061` | Performance Analyst |
| Rafif Naufal Hibatullah | `G1A025079` | Architecture Designer |

Panduan ini disiapkan supaya setelah bagian simulator dan repositori selesai (`v2.1` + screenshot terminal), Kevin dan Rafif bisa langsung melanjutkan laporan, slide, peer review, serta persiapan demo tanpa bingung mencari file atau angka.

---

## 1. Berkas yang Sudah Siap Dipakai di Repositori

Semua file di bawah sudah ada dan terbaru di branch `main` (https://github.com/rifqireis/cache-victim-buffer-oak):

- **Data hasil & ringkasan (untuk Kevin — laporan & grafik):**
  - `results/benchmark_workloads.csv` — tabel mentah 3 workload x 4 model (bisa langsung dibuka di Excel / Google Sheets).
  - `results/summary_report.md` — ringkasan lengkap 3 workload, kontrol ablasi `2-Way Tanpa VB`, status 6 skenario wajib, perbandingan `v1` vs `v2`, dan rincian metadata.
  - `results/scenarios_report.json` & `results/v1_vs_v2_comparison.json` — data detail JSON jika perlu cek angka per skenario.
- **Screenshot terminal asli (untuk lampiran laporan & slide):**
  - `results/screenshots/terminal_benchmark.png` — output `python3 main.py benchmark`.
  - `results/screenshots/terminal_s4_victim_hit.png` — output trace langkah demi langkah `s4_eviction_victim_hit`.
- **Dokumen & diagram yang sudah dirapikan (untuk Rafif — laporan & slide):**
  - `docs/diagram_baseline.jpeg` & `docs/diagram_usulan.jpeg` — diagram blok final.
  - `docs/proposal_1_halaman.pdf` — proposal 1 halaman final.
  - `docs/Laporan_Project_Akhir_Oarkom_revisi.docx` — draf laporan sampai Bab 5 (siap dilanjutkan ke Bab 6–9).
  - `docs/referensi/` — jurnal Jouppi (1990), Yang et al., Zulfa et al. (2023), dan slide Chapter 5 Patterson & Hennessy.
  - `README.md` — spesifikasi ringkas, batasan model, cara menjalankan, dan catatan penggunaan AI.

---

## 2. Panduan Lanjutan untuk Kevin Prasetiyo (`G1A025061`) — Performance Analyst

### A. Cara menjalankan ulang simulator
Tidak perlu install library tambahan, cukup Python 3.10+:

```bash
git clone https://github.com/rifqireis/cache-victim-buffer-oak.git
cd cache-victim-buffer-oak
python3 -m unittest discover -s tests -v
python3 main.py benchmark
```

### B. Melanjutkan `docs/Laporan_Project_Akhir_Oarkom_revisi.docx` (target total 5–8 halaman)
Saat ini draf laporan baru sampai Bab 5 (Kontribusi Inovasi). Tambahkan bagian berikut:

1. **Bab 6. Implementasi Simulator dan Skenario Pengujian**
    - Jelaskan singkat simulator Python CLI (`DirectMappedCache`, kontrol `2-Way Tanpa VB`, dan `TwoWayVictimCache` mode `v1` no-swap / `v2` swap Jouppi), cantumkan tautan GitHub, serta tabel 6 skenario wajib (`s1` sampai `s6`, semuanya `PASS`).
    - Masukkan screenshot `results/screenshots/terminal_s4_victim_hit.png` sebagai bukti visual alur eviksi → *victim hit* → *swap*.
2. **Bab 7. Hasil Pengujian, Metrik Kinerja, dan Analisis Trade-off**
    - Masukkan tabel perbandingan 3 workload dari `results/benchmark_workloads.csv`.
    - Buat **2 grafik batang** dari CSV:
        - Grafik **Hit Rate Efektif (%)** per workload (Baseline vs Kontrol 2-Way Tanpa VB vs Usulan v2).
        - Grafik **AMAT (siklus)** per workload.
    - Bahas 3 poin utama secara jujur:
        - **Isolasi efek Victim Buffer:** di Workload 2, `2-Way` saja baru naik dari `0.00% → 25.00%` (`AMAT 20.00 → 15.25`), sedangkan Victim Buffer menambahkan `+62.50%` sampai `87.50%` (`AMAT 4.00`). Di Workload 3, `2-Way` menyumbang `+26.53%` dan Victim Buffer menambah `+14.29%` hingga `75.51%` (`AMAT 5.80`).
        - **Batas kapasitas:** Workload 1 (sekuensial 32 byte) identik di semua model (`87.50%`, `3.3750` siklus). Skenario 5 (16 blok unik) sama-sama 32/32 miss karena melewati kapasitas gabungan 10 blok.
        - **Trade-off perangkat keras:** data naik `32 → 40 byte`, komparator naik `1 → 4`, metadata naik `32 → 59 bit`, dan asumsi hit latency 1 siklus pada kedua desain menguntungkan model usulan dibanding perangkat keras nyata.
    - Sisipkan screenshot `results/screenshots/terminal_benchmark.png` di bagian hasil atau lampiran.
3. **Bab 8. Peer Review dan Revisi Desain (v1 → v2)**
    - Masukkan tabel masukan dari **2 teman di luar kelompok** beserta tindak lanjut kelompok.
    - Masukkan perbandingan `v1` (no-swap) vs `v2` (swap Jouppi) dari `results/v1_vs_v2_comparison.json`: di Workload 3 (`temporal locality`), `v2` unggul tipis (`5.7959` dibanding `5.8367` siklus); di Workload 2 (rotasi siklik 3–4 blok), `v1` sedikit lebih cepat (`3.7188` dibanding `4.0000` siklus).
4. **Bab 9. Kesimpulan dan Catatan Penggunaan AI**
    - Rangkum perubahan dari asumsi awal berdasarkan angka uji.
    - Salin catatan penggunaan AI & verifikasi dari `README.md` (diminta pada panduan resmi halaman 3).
5. **Daftar Pustaka**
    - Pertahankan Jouppi (1990) dan tambahkan Patterson & Hennessy (slide Chapter 5) serta paper lain di `docs/referensi/` yang ikut dikutip.

---

## 3. Panduan Lanjutan untuk Rafif Naufal Hibatullah (`G1A025079`) — Architecture Designer

### A. Sinkronisasi Bab 1–5
- Semua angka arsitektur (`3-3-2` vs `4-2-2`, `32B` vs `40B`, `1` vs `4` komparator, `32` vs `59` bit metadata, swap Jouppi) sudah cocok dengan simulator.
- Pastikan deskripsi **Workload 2** menyebut alamat kelipatan 32 (`0, 32, 64, 96`), **bukan** `0, 16, 32` seperti contoh awal di panduan kerja. Pada Direct-Mapped 8 blok x 4 byte (3-bit index), alamat `16` masuk ke Index 4 sehingga tidak bentrok dengan `0` dan `32` (Index 0).

### B. Rancangan 8 Slide Presentasi (untuk 5 menit paparan)
Susun bersama Kevin, maksimal 8 slide dan usahakan visual/ringkas:

| Slide | Judul / Isi Utama | Aset yang Dipakai |
|---|---|---|
| 1 | Judul proyek, nama/NPM/peran anggota, link GitHub | - |
| 2 | Masalah conflict miss, asumsi awal, 3 workload uji | Ringkasan Bab 1–2 |
| 3 | Arsitektur Baseline vs Usulan + pemecahan bit (`3-3-2` vs `4-2-2`) | `diagram_baseline.jpeg`, `diagram_usulan.jpeg` |
| 4 | Cara kerja Victim Buffer (eviksi LRU → FIFO 2 entri → swap Jouppi) | Potongan/callout `diagram_usulan.jpeg` |
| 5 | Verifikasi 6 skenario wajib (`s1`–`s6` PASS) & alur `s4` | `terminal_s4_victim_hit.png` |
| 6 | Hasil 3 workload & isolasi efek `2-Way` vs `Victim Buffer` | 2 grafik dari CSV + `terminal_benchmark.png` |
| 7 | Trade-off kompleksitas, perbandingan `v1` vs `v2`, hasil peer review | Tabel kompleksitas & peer review |
| 8 | Kesimpulan, batasan model, transisi ke demo CLI | - |

---

## 4. Panduan Tugas Bersama (Rifqi, Kevin, Rafif)

### A. Peer Review (Wajib 2 Mahasiswa Luar Kelompok)
Tunjukkan `docs/diagram_usulan.jpeg`, `results/summary_report.md`, dan demo singkat `python3 main.py benchmark` ke 2 teman di luar kelompok. Minta masukan soal:

1. Apakah alur diagram Baseline dan Usulan mudah diikuti.
2. Apakah perbandingan Baseline vs Usulan (termasuk biaya tambahan) sudah adil.
3. Apakah ada skenario atau batasan model yang perlu diperjelas.

Format tabel untuk laporan:

| Nama / NPM Reviewer | Masukan | Tindak Lanjut Kelompok |
|---|---|---|
| [Nama 1 / NPM] | [Catatan masukan] | [Perbaikan yang diterapkan] |
| [Nama 2 / NPM] | [Catatan masukan] | [Perbaikan yang diterapkan] |

### B. Urutan Demo Live (5 Menit)
1. `python3 -m unittest discover -s tests -v` — tunjukkan 11 tes lulus (`OK`).
2. `python3 main.py benchmark` — tunjukkan hasil 3 workload (4 model) dan 6 skenario wajib (`PASS`).
3. `python3 main.py run --trace workloads/scenarios/s4_eviction_victim_hit.txt --verbose` — jelaskan langkah 3 (eviksi Blok 0 ke VB), langkah 4 (`VICTIM_HIT` 2 siklus + swap), dan langkah 5 (`CACHE_HIT` 1 siklus).

### C. Antisipasi Pertanyaan Tanya Jawab Individu (5 Menit — Bobot 15%)
1. **Kenapa Victim Buffer memakai tag 6-bit, bukan 4-bit?**  
   Karena Victim Buffer bersifat *fully-associative* dan bisa menampung blok dari set mana saja (Set 0–3). Dibutuhkan 4-bit Tag + 2-bit Index = 6-bit alamat blok penuh agar tidak salah cocok antar set.
2. **Dari mana yakin lonjakan di Workload 2 karena Victim Buffer, bukan cuma karena 2-Way?**  
   Dari kontrol ablasi `2-Way Tanpa VB`. Di Workload 2, `2-Way` saja hanya naik ke Hit Rate `25.00%` (`AMAT 15.25`), sedangkan tambahan Victim Buffer menaikkannya `+62.50%` lagi menjadi `87.50%` (`AMAT 4.00`).
3. **Apakah perbandingannya adil jika total data jadi 40 byte vs 32 byte?**  
   Cache utama sama-sama 32 byte, tetapi total penyimpanan memang naik `+8 byte`, komparator naik `1 → 4`, dan metadata `32 → 59 bit`. Jadi ini disajikan sebagai *trade-off*, bukan perbandingan dengan sumber daya identik.
4. **Kenapa di Workload 2 mode `v1` (no-swap) sedikit lebih cepat dari `v2` (swap)?**  
   Fase 3 Workload 2 adalah rotasi siklik 4 blok (`96, 0, 32, 64`). Swap membuat tiap blok bergantian keluar-masuk Victim Buffer (2 siklus). Di Workload 3 yang punya *temporal locality*, swap justru unggul karena mempromosikan blok hangat kembali ke cache utama (1 siklus).
5. **Kapan desain Usulan tidak memberi peningkatan?**  
   Saat akses sekuensial muat di 32 byte (Workload 1, sama-sama `87.50%`) atau saat *working set* melebihi 10 blok unik bergantian (Skenario 5, sama-sama 32/32 miss).

### D. Logbook, Refleksi Individu (200–300 kata), & Penilaian Sejawat
Masing-masing anggota mengisi:

- Logbook aktivitas sesuai kontribusi nyata + tautan bukti (commit GitHub / file laporan / diagram).
- Refleksi individu 200–300 kata menjawab 6 poin Lampiran B: (1) asumsi awal, (2) bukti uji yang mengubahnya, (3) keputusan desain yang dikontribusikan, (4) trade-off yang ditemukan, (5) bagian yang direvisi, dan (6) rencana berbeda pada proyek berikutnya.
- Penilaian sejawat (skor 1–4) untuk 2 rekan lainnya beserta bukti singkat.

---

## 5. Ringkasan Angka Cepat (Acuan Laporan & Slide)

### Hasil 3 Workload Utama

| Workload | Model | Akses | CH | VH | Miss | Hit Rate Efektif | AMAT (siklus) |
|---|---|---:|---:|---:|---:|---:|---:|
| Workload 1 (Sekuensial) | Baseline (Direct-Mapped) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 1 (Sekuensial) | Kontrol (2-Way Tanpa VB) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 1 (Sekuensial) | Usulan v1 (No-Swap) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 1 (Sekuensial) | Usulan v2 (Swap Jouppi) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 2 (Ping-Pong) | Baseline (Direct-Mapped) | 32 | 0 | 0 | 32 | 0.00% | 20.0000 |
| Workload 2 (Ping-Pong) | Kontrol (2-Way Tanpa VB) | 32 | 8 | 0 | 24 | 25.00% | 15.2500 |
| Workload 2 (Ping-Pong) | Usulan v1 (No-Swap) | 32 | 17 | 11 | 4 | 87.50% | 3.7188 |
| Workload 2 (Ping-Pong) | Usulan v2 (Swap Jouppi) | 32 | 8 | 20 | 4 | 87.50% | 4.0000 |
| Workload 3 (Campuran) | Baseline (Direct-Mapped) | 49 | 17 | 0 | 32 | 34.69% | 13.4082 |
| Workload 3 (Campuran) | Kontrol (2-Way Tanpa VB) | 49 | 30 | 0 | 19 | 61.22% | 8.3673 |
| Workload 3 (Campuran) | Usulan v1 (No-Swap) | 49 | 28 | 9 | 12 | 75.51% | 5.8367 |
| Workload 3 (Campuran) | Usulan v2 (Swap Jouppi) | 49 | 30 | 7 | 12 | 75.51% | 5.7959 |

### Isolasi Efek 2-Way vs Victim Buffer

| Workload | Baseline | 2-Way Tanpa VB | Efek 2-Way | 2-Way + VB (v2) | Efek VB |
|---|---|---|---|---|---|
| Workload 1 (Sekuensial) | 87.50% (3.38) | 87.50% (3.38) | +0.00% (0.00 siklus) | 87.50% (3.38) | +0.00% (0.00 siklus) |
| Workload 2 (Ping-Pong) | 0.00% (20.00) | 25.00% (15.25) | +25.00% (-4.75 siklus) | 87.50% (4.00) | +62.50% (-11.25 siklus) |
| Workload 3 (Campuran) | 34.69% (13.41) | 61.22% (8.37) | +26.53% (-5.04 siklus) | 75.51% (5.80) | +14.29% (-2.57 siklus) |

### Biaya Kompleksitas Relatif

| Parameter | Baseline (Direct-Mapped) | Kontrol (2-Way Tanpa VB) | Usulan (2-Way + VB) |
|---|---|---|---|
| Penyimpanan Data | 32 byte | 32 byte | 40 byte (32B + 8B VB) |
| Komparator Tag | 1 (3-bit) | 2 (4-bit) | 4 (2x 4-bit + 2x 6-bit) |
| Bit Metadata | 32 bit | 44 bit | 59 bit |
