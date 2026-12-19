# Ringkasan Hasil Pengujian Simulator Cache

Semua pengujian dijalankan dari kondisi cache kosong dengan ruang alamat 8-bit, ukuran blok 4 byte, kapasitas cache utama 8 blok (32 byte), serta latensi 1 siklus (cache hit), 2 siklus (victim hit), dan 20 siklus (miss ke memori utama).

## 1. Perbandingan 3 Workload Utama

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

## 2. Pemisahan Pengaruh 2-Way dan Victim Buffer (Kontrol Ablasi)

Tabel berikut memisahkan berapa besar perubahan yang datang dari pemetaan 2-way saja dan berapa besar tambahan dari Victim Buffer 2 entri (dibandingkan pada varian v2 dengan swap):

| Workload | Baseline | 2-Way Tanpa VB | Tambahan dari 2-Way | 2-Way + VB (v2) | Tambahan dari VB |
|---|---|---|---|---|---|
| Workload 1 (Sekuensial) | 87.50% (3.38) | 87.50% (3.38) | +0.00% (0.00 siklus) | 87.50% (3.38) | +0.00% (0.00 siklus) |
| Workload 2 (Konflik Ping-Pong) | 0.00% (20.00) | 25.00% (15.25) | +25.00% (-4.75 siklus) | 87.50% (4.00) | +62.50% (-11.25 siklus) |
| Workload 3 (Campuran) | 34.69% (13.41) | 61.22% (8.37) | +26.53% (-5.04 siklus) | 75.51% (5.80) | +14.29% (-2.57 siklus) |

## 3. Verifikasi 6 Skenario Fungsional Wajib

| Skenario | Status | Baseline (Hit / Miss / AMAT) | Usulan v2 (CH / VH / TM / AMAT) | Catatan |
|---|---|---|---|---|
| s1_cold_start | PASS | 0 / 4 / 20.00 | 0 / 0 / 4 / 20.00 | Baseline miss=4/4, Usulan miss=4/4 |
| s2_pure_cache_hit | PASS | 10 / 2 / 4.17 | 10 / 0 / 2 / 4.17 | Baseline hit=10/12, Usulan hit=10/12 |
| s3_conflict_to_hit | PASS | 0 / 6 / 20.00 | 4 / 0 / 2 / 7.33 | Baseline HR=0.00% (0 hit), Usulan HR=66.67% (4 cache hit) |
| s4_eviction_victim_hit | PASS | 1 / 4 / 16.20 | 1 / 1 / 3 / 12.60 | Eviksi=True, VictimHit=1, CacheHitPascaSwap=1, AMAT=12.60 |
| s5_capacity_overflow | PASS | 0 / 32 / 20.00 | 0 / 0 / 32 / 20.00 | Overflow terkonfirmasi: Baseline miss=32, Usulan miss=32 |
| s6_extreme_addresses | PASS | 4 / 2 / 7.33 | 4 / 0 / 2 / 7.33 | 0x00 & 0xFF terdekode valid; Baseline hit=4, Usulan hit=4 |

## 4. Perbandingan v1 (No-Swap) vs v2 (Swap Jouppi)

Pada mode v1, blok yang kena victim hit langsung dibaca dari Victim Buffer tanpa dipindahkan ke cache utama. Pada mode v2 (mengikuti Jouppi, 1990), blok tersebut ditukar kembali ke cache utama dengan blok LRU dari set yang sama.

Hasilnya tidak selalu satu arah. Di Workload 3 yang punya pengulangan lokal pada pasangan blok hangat, v2 sedikit lebih cepat karena blok yang baru dipakai lagi balik ke cache utama dengan latensi 1 siklus (AMAT 5.7959 dibanding 5.8367). Di Workload 2 yang berisi rotasi siklik 3 sampai 4 blok, swap malah membuat tiap blok keluar-masuk Victim Buffer (2 siklus), jadi v1 sedikit lebih cepat (3.7188 dibanding 4.0000) meski hit rate efektif keduanya sama di 87.50%.

## 5. Biaya Kompleksitas Perangkat Keras (Relatif)

| Parameter | Baseline (Direct-Mapped) | Kontrol (2-Way Tanpa VB) | Usulan (2-Way + VB) |
|---|---|---|---|
| Penyimpanan Data | 32 byte | 32 byte | 40 byte (32B + 8B VB) |
| Komparator Tag | 1 | 2 | 4 |
| Bit Metadata | 32 bit | 44 bit | 59 bit |

Rincian bit metadata:
- Baseline: 8x(3b tag + 1b valid) = 32 bit
- Kontrol 2-Way tanpa VB: 40b cache (8x(4+1)) + 4b LRU = 44 bit
- Usulan 2-Way + VB: 40b cache (8x(4+1)) + 4b LRU + 14b VB (2x(6+1)) + 1b FIFO = 59 bit
