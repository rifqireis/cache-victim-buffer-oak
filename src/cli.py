"""Antarmuka Command-Line (CLI) untuk Simulator Cache Memory OAK."""

from __future__ import annotations

import argparse
from pathlib import Path

from .config import load_config
from .runner import ComparisonResult, run_all_suite, run_comparison
from .trace_loader import load_trace_file, parse_address_token


def _print_step_table(title: str, events: list) -> None:
    print(f"\n--- Trace Step-by-Step: {title} ---")
    print(f"{'Step':>4}  {'Addr':>6}  {'Blk':>3}  {'Tag':>3}  {'Idx':>3}  {'Off':>3}  {'Status':<11}  {'Cyc':>3}  Detail")
    print("-" * 92)
    for ev in events:
        print(
            f"{ev.step:>4}  {ev.address_hex:>6}  {ev.block_addr:>3}  {ev.tag:>3}  "
            f"{ev.index:>3}  {ev.offset:>3}  {ev.status:<11}  {ev.cycles:>3}  {ev.detail}"
        )


def _print_comparison_summary(res: ComparisonResult) -> None:
    print(f"\n=== Ringkasan: {res.name} ({res.trace_length} akses) ===")
    print(
        f"{'Model':<32} {'CH':>4} {'VH':>4} {'TM':>4} {'MainHR':>8} {'EffHR':>8} {'Cycles':>7} {'AMAT':>8}"
    )
    print("-" * 84)
    for s in (res.baseline, res.two_way_no_vb, res.proposed_v1, res.proposed_v2):
        print(
            f"{s.model_name:<32} {s.cache_hits:>4} {s.victim_hits:>4} {s.total_misses:>4} "
            f"{s.main_cache_hit_rate_pct:>7.2f}% {s.effective_hit_rate_pct:>7.2f}% "
            f"{s.total_cycles:>7} {s.amat_cycles:>8.4f}"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cache-sim",
        description="Simulator Cache Memory: Direct-Mapped (Baseline) vs 2-Way Set-Associative + Victim Buffer",
    )
    parser.add_argument(
        "--config",
        default="config/default_config.json",
        help="Path ke file konfigurasi JSON (default: config/default_config.json)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Jalankan satu file trace atau daftar alamat inline")
    group = p_run.add_mutually_exclusive_group(required=True)
    group.add_argument("--trace", help="Path ke file memory trace (.txt)")
    group.add_argument("--addresses", nargs="+", help="Daftar alamat inline (desimal atau 0x..)")
    p_run.add_argument("--name", default="Custom Trace", help="Nama label untuk laporan")
    p_run.add_argument("--verbose", action="store_true", help="Tampilkan log status tiap siklus akses")

    p_bench = sub.add_parser(
        "benchmark",
        help="Jalankan seluruh 3 workload dan 6 skenario wajib lalu ekspor hasil ke results/",
    )
    p_bench.add_argument("--root", default=".", help="Direktori root proyek (default: .)")
    p_bench.add_argument("--verbose", action="store_true", help="Tampilkan detail setiap skenario")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    cfg_path = Path(args.config)
    config = load_config(cfg_path if cfg_path.exists() else None)

    if args.command == "run":
        if args.trace:
            addresses = load_trace_file(args.trace)
            label = args.name if args.name != "Custom Trace" else Path(args.trace).stem
        else:
            addresses = [parse_address_token(tok) for tok in args.addresses]
            label = args.name

        res = run_comparison(label, addresses, config)
        _print_comparison_summary(res)
        if args.verbose:
            _print_step_table("Model A — Baseline (Direct-Mapped)", res.baseline_events)
            _print_step_table("Model B — Usulan v2 (2-Way + Victim Buffer Swap)", res.proposed_v2_events)
        return 0

    if args.command == "benchmark":
        results, scenarios, exported = run_all_suite(args.root, config)
        for res in results:
            _print_comparison_summary(res)
        print("\n=== Verifikasi 6 Skenario Fungsional Wajib ===")
        all_ok = True
        for sid, res, ok, note in scenarios:
            status = "PASS" if ok else "FAIL"
            all_ok = all_ok and ok
            print(f"[{status}] {sid:<26} -> {note}")
            if args.verbose:
                _print_step_table(f"Usulan v2 — {sid}", res.proposed_v2_events)
        print("\nBerkas hasil diekspor:")
        for key, path in exported.items():
            print(f"  - {key}: {path}")
        return 0 if all_ok else 1

    return 1
