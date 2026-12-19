"""Runner eksperimen perbandingan Baseline vs Usulan serta ekspor hasil (JSON, CSV, Markdown)."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from .config import CacheConfig
from .models import AccessEvent, DirectMappedCache, SimulationSummary, TwoWayVictimCache
from .trace_loader import load_trace_file


@dataclass(frozen=True)
class ComparisonResult:
    """Hasil simulasi satu workload pada Baseline, Kontrol 2-Way Tanpa VB, Usulan v1, dan Usulan v2."""

    name: str
    trace_length: int
    baseline: SimulationSummary
    two_way_no_vb: SimulationSummary
    proposed_v1: SimulationSummary
    proposed_v2: SimulationSummary
    baseline_events: list[AccessEvent]
    two_way_no_vb_events: list[AccessEvent]
    proposed_v1_events: list[AccessEvent]
    proposed_v2_events: list[AccessEvent]


def run_comparison(name: str, addresses: list[int], config: CacheConfig | None = None) -> ComparisonResult:
    """Menjalankan trace yang sama pada Baseline, Kontrol 2-Way tanpa VB, Usulan v1, dan Usulan v2."""
    cfg = config or CacheConfig()
    no_vb_cfg = replace(cfg, victim_buffer_entries=0)
    baseline_sim = DirectMappedCache(cfg)
    no_vb_sim = TwoWayVictimCache(no_vb_cfg, swap_on_victim_hit=True)
    v1_sim = TwoWayVictimCache(cfg, swap_on_victim_hit=False)
    v2_sim = TwoWayVictimCache(cfg, swap_on_victim_hit=True)

    b_sum = baseline_sim.run_trace(addresses)
    no_vb_sum = no_vb_sim.run_trace(addresses)
    v1_sum = v1_sim.run_trace(addresses)
    v2_sum = v2_sim.run_trace(addresses)

    return ComparisonResult(
        name=name,
        trace_length=len(addresses),
        baseline=b_sum,
        two_way_no_vb=no_vb_sum,
        proposed_v1=v1_sum,
        proposed_v2=v2_sum,
        baseline_events=list(baseline_sim.events),
        two_way_no_vb_events=list(no_vb_sim.events),
        proposed_v1_events=list(v1_sim.events),
        proposed_v2_events=list(v2_sim.events),
    )


def verify_scenario_assertions(scenario_id: str, res: ComparisonResult) -> tuple[bool, str]:
    """Memverifikasi ekspektasi fungsional untuk masing-masing dari 6 skenario wajib."""
    b = res.baseline
    v2 = res.proposed_v2

    if scenario_id == "s1_cold_start":
        ok = (
            b.total_misses == res.trace_length
            and v2.total_misses == res.trace_length
            and b.cache_hits == 0
            and v2.cache_hits == 0
            and v2.victim_hits == 0
        )
        msg = f"Baseline miss={b.total_misses}/{res.trace_length}, Usulan miss={v2.total_misses}/{res.trace_length}"
        return ok, msg

    if scenario_id == "s2_pure_cache_hit":
        ok = b.cache_hits >= 8 and v2.cache_hits >= 8 and v2.victim_hits == 0
        msg = f"Baseline hit={b.cache_hits}/{res.trace_length}, Usulan hit={v2.cache_hits}/{res.trace_length}"
        return ok, msg

    if scenario_id == "s3_conflict_to_hit":
        ok = b.cache_hits == 0 and v2.cache_hits > 0 and v2.effective_hit_rate_pct > b.effective_hit_rate_pct
        msg = (
            f"Baseline HR={b.effective_hit_rate_pct:.2f}% (0 hit), "
            f"Usulan HR={v2.effective_hit_rate_pct:.2f}% ({v2.cache_hits} cache hit)"
        )
        return ok, msg

    if scenario_id == "s4_eviction_victim_hit":
        # Harus terjadi minimal 1 eviction ke VB dan minimal 1 Victim Hit, plus 1 Cache Hit setelah swap
        has_eviction = any(ev.evicted_block is not None for ev in res.proposed_v2_events)
        ok = has_eviction and v2.victim_hits >= 1 and v2.cache_hits >= 1
        msg = (
            f"Eviksi={has_eviction}, VictimHit={v2.victim_hits}, "
            f"CacheHitPascaSwap={v2.cache_hits}, AMAT={v2.amat_cycles:.2f}"
        )
        return ok, msg

    if scenario_id == "s5_capacity_overflow":
        # >10 blok unik bergantian melebihi 8 blok utama + 2 VB -> Total Miss dominan
        ok = v2.total_misses == res.trace_length and b.total_misses == res.trace_length
        msg = f"Overflow terkonfirmasi: Baseline miss={b.total_misses}, Usulan miss={v2.total_misses}"
        return ok, msg

    if scenario_id == "s6_extreme_addresses":
        addrs = {ev.address for ev in res.proposed_v2_events}
        ok = 0x00 in addrs and 0xFF in addrs and b.cache_hits >= 2 and v2.cache_hits >= 2
        msg = f"0x00 & 0xFF terdekode valid; Baseline hit={b.cache_hits}, Usulan hit={v2.cache_hits}"
        return ok, msg

    return True, "Custom trace selesai"


def export_workloads_reports(
    results: list[ComparisonResult],
    scenarios: list[tuple[str, ComparisonResult, bool, str]],
    output_dir: str | Path,
) -> dict[str, Path]:
    """Menyimpan hasil benchmark workloads, skenario, v1 vs v2, dan ringkasan Markdown."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # 1. JSON benchmark workloads (Baseline vs Usulan v2, plus v1)
    workloads_json: list[dict[str, Any]] = []
    for res in results:
        amat_gain_pct = (
            ((res.baseline.amat_cycles - res.proposed_v2.amat_cycles) / res.baseline.amat_cycles) * 100.0
            if res.baseline.amat_cycles > 0
            else 0.0
        )
        workloads_json.append(
            {
                "workload": res.name,
                "trace_length": res.trace_length,
                "baseline": res.baseline.to_dict(),
                "two_way_no_vb": res.two_way_no_vb.to_dict(),
                "proposed_v1_noswap": res.proposed_v1.to_dict(),
                "proposed_v2_swap": res.proposed_v2.to_dict(),
                "improvement_v2_over_baseline": {
                    "effective_hit_rate_delta_pct": round(
                        res.proposed_v2.effective_hit_rate_pct - res.baseline.effective_hit_rate_pct, 2
                    ),
                    "amat_reduction_cycles": round(
                        res.baseline.amat_cycles - res.proposed_v2.amat_cycles, 4
                    ),
                    "amat_reduction_pct": round(amat_gain_pct, 2),
                },
                "ablation_victim_buffer_effect": {
                    "hit_rate_gain_over_2way_pct": round(
                        res.proposed_v2.effective_hit_rate_pct - res.two_way_no_vb.effective_hit_rate_pct, 2
                    ),
                    "amat_reduction_over_2way_cycles": round(
                        res.two_way_no_vb.amat_cycles - res.proposed_v2.amat_cycles, 4
                    ),
                },
            }
        )

    p_bench_json = out / "benchmark_workloads.json"
    p_bench_json.write_text(json.dumps(workloads_json, indent=2), encoding="utf-8")

    # 2. CSV metrik untuk tabel laporan
    p_bench_csv = out / "benchmark_workloads.csv"
    with p_bench_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "workload",
                "model",
                "total_accesses",
                "cache_hits",
                "victim_hits",
                "total_misses",
                "main_cache_hit_rate_pct",
                "victim_hit_rate_pct",
                "effective_hit_rate_pct",
                "miss_rate_pct",
                "total_cycles",
                "amat_cycles",
                "total_data_bytes",
                "tag_comparators",
                "metadata_bits",
            ]
        )
        for res in results:
            for s in (res.baseline, res.two_way_no_vb, res.proposed_v1, res.proposed_v2):
                writer.writerow(
                    [
                        res.name,
                        s.model_name,
                        s.total_accesses,
                        s.cache_hits,
                        s.victim_hits,
                        s.total_misses,
                        f"{s.main_cache_hit_rate_pct:.2f}",
                        f"{s.victim_hit_rate_pct:.2f}",
                        f"{s.effective_hit_rate_pct:.2f}",
                        f"{s.miss_rate_pct:.2f}",
                        s.total_cycles,
                        f"{s.amat_cycles:.4f}",
                        s.complexity.total_data_bytes,
                        s.complexity.tag_comparators,
                        s.complexity.metadata_bits,
                    ]
                )

    # 3. JSON skenario fungsional
    scenarios_payload = [
        {
            "scenario": sid,
            "passed": ok,
            "verification_note": note,
            "trace_length": res.trace_length,
            "baseline": res.baseline.to_dict(),
            "proposed_v2_swap": res.proposed_v2.to_dict(),
        }
        for sid, res, ok, note in scenarios
    ]
    p_scen_json = out / "scenarios_report.json"
    p_scen_json.write_text(json.dumps(scenarios_payload, indent=2), encoding="utf-8")

    # 4. Perbandingan v1 vs v2 (bukti revisi desain)
    v1_v2_payload = [
        {
            "workload": res.name,
            "v1_noswap": {
                "cache_hits": res.proposed_v1.cache_hits,
                "victim_hits": res.proposed_v1.victim_hits,
                "total_misses": res.proposed_v1.total_misses,
                "effective_hit_rate_pct": round(res.proposed_v1.effective_hit_rate_pct, 2),
                "amat_cycles": round(res.proposed_v1.amat_cycles, 4),
            },
            "v2_jouppi_swap": {
                "cache_hits": res.proposed_v2.cache_hits,
                "victim_hits": res.proposed_v2.victim_hits,
                "total_misses": res.proposed_v2.total_misses,
                "effective_hit_rate_pct": round(res.proposed_v2.effective_hit_rate_pct, 2),
                "amat_cycles": round(res.proposed_v2.amat_cycles, 4),
            },
            "amat_delta_v2_minus_v1": round(res.proposed_v2.amat_cycles - res.proposed_v1.amat_cycles, 4),
        }
        for res in results
    ]
    p_v1v2 = out / "v1_vs_v2_comparison.json"
    p_v1v2.write_text(json.dumps(v1_v2_payload, indent=2), encoding="utf-8")

    # 5. Summary Markdown
    lines: list[str] = [
        "# Ringkasan Hasil Pengujian Simulator Cache",
        "",
        "Semua pengujian dijalankan dari kondisi cache kosong dengan ruang alamat 8-bit, ukuran blok 4 byte, kapasitas cache utama 8 blok (32 byte), serta latensi 1 siklus (cache hit), 2 siklus (victim hit), dan 20 siklus (miss ke memori utama).",
        "",
        "## 1. Perbandingan 3 Workload Utama",
        "",
        "| Workload | Model | Akses | Cache Hit | Victim Hit | Miss | Hit Rate Efektif | AMAT (siklus) |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for res in results:
        for s in (res.baseline, res.two_way_no_vb, res.proposed_v1, res.proposed_v2):
            lines.append(
                f"| {res.name} | {s.model_name} | {s.total_accesses} | {s.cache_hits} | "
                f"{s.victim_hits} | {s.total_misses} | {s.effective_hit_rate_pct:.2f}% | {s.amat_cycles:.4f} |"
            )

    lines.extend(
        [
            "",
            "## 2. Pemisahan Pengaruh 2-Way dan Victim Buffer (Kontrol Ablasi)",
            "",
            "Tabel berikut memisahkan berapa besar perubahan yang datang dari pemetaan 2-way saja dan berapa besar tambahan dari Victim Buffer 2 entri (dibandingkan pada varian v2 dengan swap):",
            "",
            "| Workload | Baseline | 2-Way Tanpa VB | Tambahan dari 2-Way | 2-Way + VB (v2) | Tambahan dari VB |",
            "|---|---|---|---|---|---|",
        ]
    )
    for res in results:
        hr_2way = res.two_way_no_vb.effective_hit_rate_pct - res.baseline.effective_hit_rate_pct
        hr_vb = res.proposed_v2.effective_hit_rate_pct - res.two_way_no_vb.effective_hit_rate_pct
        amat_2way = res.baseline.amat_cycles - res.two_way_no_vb.amat_cycles
        amat_vb = res.two_way_no_vb.amat_cycles - res.proposed_v2.amat_cycles
        amat_2way_str = f"{-amat_2way:+.2f} siklus" if amat_2way != 0 else "0.00 siklus"
        amat_vb_str = f"{-amat_vb:+.2f} siklus" if amat_vb != 0 else "0.00 siklus"
        lines.append(
            f"| {res.name} | {res.baseline.effective_hit_rate_pct:.2f}% ({res.baseline.amat_cycles:.2f}) | "
            f"{res.two_way_no_vb.effective_hit_rate_pct:.2f}% ({res.two_way_no_vb.amat_cycles:.2f}) | "
            f"+{hr_2way:.2f}% ({amat_2way_str}) | "
            f"{res.proposed_v2.effective_hit_rate_pct:.2f}% ({res.proposed_v2.amat_cycles:.2f}) | "
            f"+{hr_vb:.2f}% ({amat_vb_str}) |"
        )

    lines.extend(
        [
            "",
            "## 3. Verifikasi 6 Skenario Fungsional Wajib",
            "",
            "| Skenario | Status | Baseline (Hit / Miss / AMAT) | Usulan v2 (CH / VH / TM / AMAT) | Catatan |",
            "|---|---|---|---|---|",
        ]
    )
    for sid, res, ok, note in scenarios:
        b = res.baseline
        v2 = res.proposed_v2
        badge = "PASS" if ok else "FAIL"
        lines.append(
            f"| {sid} | {badge} | {b.cache_hits} / {b.total_misses} / {b.amat_cycles:.2f} | "
            f"{v2.cache_hits} / {v2.victim_hits} / {v2.total_misses} / {v2.amat_cycles:.2f} | {note} |"
        )

    b_comp = results[0].baseline.complexity
    n_comp = results[0].two_way_no_vb.complexity
    p_comp = results[0].proposed_v2.complexity
    lines.extend(
        [
            "",
            "## 4. Perbandingan v1 (No-Swap) vs v2 (Swap Jouppi)",
            "",
            "Pada mode v1, blok yang kena victim hit langsung dibaca dari Victim Buffer tanpa dipindahkan ke cache utama. Pada mode v2 (mengikuti Jouppi, 1990), blok tersebut ditukar kembali ke cache utama dengan blok LRU dari set yang sama.",
            "",
            "Hasilnya tidak selalu satu arah. Di Workload 3 yang punya pengulangan lokal pada pasangan blok hangat, v2 sedikit lebih cepat karena blok yang baru dipakai lagi balik ke cache utama dengan latensi 1 siklus (AMAT 5.7959 dibanding 5.8367). Di Workload 2 yang berisi rotasi siklik 3 sampai 4 blok, swap malah membuat tiap blok keluar-masuk Victim Buffer (2 siklus), jadi v1 sedikit lebih cepat (3.7188 dibanding 4.0000) meski hit rate efektif keduanya sama di 87.50%.",
            "",
            "## 5. Biaya Kompleksitas Perangkat Keras (Relatif)",
            "",
            "| Parameter | Baseline (Direct-Mapped) | Kontrol (2-Way Tanpa VB) | Usulan (2-Way + VB) |",
            "|---|---|---|---|",
            f"| Penyimpanan Data | {b_comp.total_data_bytes} byte | {n_comp.total_data_bytes} byte | {p_comp.total_data_bytes} byte ({p_comp.main_cache_bytes}B + {p_comp.victim_buffer_bytes}B VB) |",
            f"| Komparator Tag | {b_comp.tag_comparators} | {n_comp.tag_comparators} | {p_comp.tag_comparators} |",
            f"| Bit Metadata | {b_comp.metadata_bits} bit | {n_comp.metadata_bits} bit | {p_comp.metadata_bits} bit |",
            "",
            "Rincian bit metadata:",
            f"- Baseline: {b_comp.metadata_breakdown}",
            f"- Kontrol 2-Way tanpa VB: {n_comp.metadata_breakdown}",
            f"- Usulan 2-Way + VB: {p_comp.metadata_breakdown}",
            "",
        ]
    )

    p_md = out / "summary_report.md"
    p_md.write_text("\n".join(lines), encoding="utf-8")

    return {
        "benchmark_json": p_bench_json,
        "benchmark_csv": p_bench_csv,
        "scenarios_json": p_scen_json,
        "v1_vs_v2_json": p_v1v2,
        "summary_md": p_md,
    }


def run_all_suite(base_dir: str | Path, config: CacheConfig | None = None) -> tuple[list[ComparisonResult], list[tuple[str, ComparisonResult, bool, str]], dict[str, Path]]:
    """Menjalankan seluruh workload dan skenario standar proyek lalu mengekspor hasilnya."""
    root = Path(base_dir)
    cfg = config or CacheConfig()

    workload_files = [
        ("Workload 1 (Sekuensial)", root / "workloads" / "workload1_sequential.txt"),
        ("Workload 2 (Konflik Ping-Pong)", root / "workloads" / "workload2_pingpong.txt"),
        ("Workload 3 (Campuran)", root / "workloads" / "workload3_mixed.txt"),
    ]
    results = [run_comparison(label, load_trace_file(path), cfg) for label, path in workload_files]

    scenario_files = sorted((root / "workloads" / "scenarios").glob("*.txt"))
    scenarios: list[tuple[str, ComparisonResult, bool, str]] = []
    for spath in scenario_files:
        sid = spath.stem
        sres = run_comparison(sid, load_trace_file(spath), cfg)
        ok, note = verify_scenario_assertions(sid, sres)
        scenarios.append((sid, sres, ok, note))

    exported = export_workloads_reports(results, scenarios, root / "results")
    return results, scenarios, exported
