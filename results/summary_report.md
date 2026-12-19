# Ringkasan Hasil Simulasi & Pengujian Cache Memory

## 1. Perbandingan 3 Workload Utama

| Workload | Model | Akses | Cache Hit | Victim Hit | Total Miss | Effective Hit Rate | AMAT (siklus) |
|---|---|---:|---:|---:|---:|---:|---:|
| Workload 1 (Sekuensial) | Baseline (Direct-Mapped) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 1 (Sekuensial) | Usulan v1 (2-Way + VB No-Swap) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 1 (Sekuensial) | Usulan v2 (2-Way + VB Swap) | 64 | 56 | 0 | 8 | 87.50% | 3.3750 |
| Workload 2 (Konflik Ping-Pong) | Baseline (Direct-Mapped) | 32 | 0 | 0 | 32 | 0.00% | 20.0000 |
| Workload 2 (Konflik Ping-Pong) | Usulan v1 (2-Way + VB No-Swap) | 32 | 17 | 11 | 4 | 87.50% | 3.7188 |
| Workload 2 (Konflik Ping-Pong) | Usulan v2 (2-Way + VB Swap) | 32 | 8 | 20 | 4 | 87.50% | 4.0000 |
| Workload 3 (Campuran) | Baseline (Direct-Mapped) | 49 | 17 | 0 | 32 | 34.69% | 13.4082 |
| Workload 3 (Campuran) | Usulan v1 (2-Way + VB No-Swap) | 49 | 28 | 9 | 12 | 75.51% | 5.8367 |
| Workload 3 (Campuran) | Usulan v2 (2-Way + VB Swap) | 49 | 30 | 7 | 12 | 75.51% | 5.7959 |

## 2. Verifikasi 6 Skenario Fungsional Wajib

| Skenario | Status | Baseline (Hit / Miss / AMAT) | Usulan v2 (CH / VH / TM / AMAT) | Catatan Verifikasi |
|---|---|---|---|---|
| s1_cold_start | PASS | 0 / 4 / 20.00 | 0 / 0 / 4 / 20.00 | Baseline miss=4/4, Usulan miss=4/4 |
| s2_pure_cache_hit | PASS | 10 / 2 / 4.17 | 10 / 0 / 2 / 4.17 | Baseline hit=10/12, Usulan hit=10/12 |
| s3_conflict_to_hit | PASS | 0 / 6 / 20.00 | 4 / 0 / 2 / 7.33 | Baseline HR=0.00% (0 hit), Usulan HR=66.67% (4 cache hit) |
| s4_eviction_victim_hit | PASS | 1 / 4 / 16.20 | 1 / 1 / 3 / 12.60 | Eviksi=True, VictimHit=1, CacheHitPascaSwap=1, AMAT=12.60 |
| s5_capacity_overflow | PASS | 0 / 32 / 20.00 | 0 / 0 / 32 / 20.00 | Overflow terkonfirmasi: Baseline miss=32, Usulan miss=32 |
| s6_extreme_addresses | PASS | 4 / 2 / 7.33 | 4 / 0 / 2 / 7.33 | 0x00 & 0xFF terdekode valid; Baseline hit=4, Usulan hit=4 |

## 3. Perbandingan Revisi Desain: Usulan v1 (No-Swap) vs v2 (Jouppi Swap)

- **Desain v1 (No-Swap):** Blok yang ditemukan di Victim Buffer dibaca langsung (2 siklus) tanpa memindahkan isinya ke cache utama.
- **Desain v2 (Jouppi Swap):** Mengikuti mekanisme Jouppi (1990), saat terjadi *Victim Hit* blok di Victim Buffer ditukar dengan blok korban LRU di set cache utama (dan pointer FIFO diperbarui).
- **Temuan Eksperimen:** Pada **Workload 3 (Campuran)** yang memiliki pergeseran *hot working set* (*temporal locality*), v2 menurunkan AMAT dibanding v1 karena blok hangat kembali ke cache utama (1 siklus). Sebaliknya, pada rotasi siklik seragam 3–4 blok (**Workload 2**), *swap* menyebabkan setiap blok keluar-masuk Victim Buffer (2 siklus), sehingga v1 menghasilkan AMAT sedikit lebih rendah meskipun *effective hit rate* keduanya identik (87.50%).

## 4. Biaya Relatif Kompleksitas & Trade-off

| Parameter | Baseline (Direct-Mapped) | Usulan (2-Way + Victim Buffer) |
|---|---|---|
| Penyimpanan Data | 32 Byte | 40 Byte (32B + 8B VB) |
| Komparator Tag | 1 | 4 |
| Total Bit Metadata | 32 bit (8x(3b tag + 1b valid) = 32 bit) | 59 bit (40b cache (8x(4+1)) + 4b LRU + 14b VB (2x(6+1)) + 1b FIFO = 59 bit) |
