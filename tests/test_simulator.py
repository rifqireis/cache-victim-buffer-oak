"""Unit dan integration test untuk simulator cache memory OAK."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.address import decode_address
from src.cli import main as cli_main
from src.config import CacheConfig, compute_complexity, load_config
from src.models import DirectMappedCache, TwoWayVictimCache
from src.runner import run_all_suite, run_comparison, verify_scenario_assertions
from src.trace_loader import load_trace_file


class TestAddressAndComplexity(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = CacheConfig()

    def test_decode_extremes_baseline_and_proposed(self) -> None:
        # 0x00 -> Tag=0, Index=0, Offset=0
        b0 = decode_address(0x00, self.cfg, self.cfg.baseline_index_bits, self.cfg.baseline_tag_bits)
        self.assertEqual((b0.block_addr, b0.tag, b0.index, b0.offset), (0, 0, 0, 0))

        # 0xFF (255) -> block_addr=63, offset=3
        # Baseline (3-3-2): tag=7, index=7, offset=3
        b255 = decode_address(0xFF, self.cfg, self.cfg.baseline_index_bits, self.cfg.baseline_tag_bits)
        self.assertEqual((b255.block_addr, b255.tag, b255.index, b255.offset), (63, 7, 7, 3))

        # Proposed (4-2-2): tag=15, index=3, offset=3
        p255 = decode_address(0xFF, self.cfg, self.cfg.proposed_index_bits, self.cfg.proposed_tag_bits)
        self.assertEqual((p255.block_addr, p255.tag, p255.index, p255.offset), (63, 15, 3, 3))

    def test_decode_out_of_range_raises(self) -> None:
        with self.assertRaises(ValueError):
            decode_address(-1, self.cfg, 3, 3)
        with self.assertRaises(ValueError):
            decode_address(256, self.cfg, 3, 3)

    def test_complexity_matches_revised_report(self) -> None:
        base_c = compute_complexity(self.cfg, "baseline")
        no_vb_c = compute_complexity(CacheConfig(victim_buffer_entries=0), "proposed")
        prop_c = compute_complexity(self.cfg, "proposed")

        self.assertEqual(base_c.total_data_bytes, 32)
        self.assertEqual(base_c.tag_comparators, 1)
        self.assertEqual(base_c.metadata_bits, 32)

        self.assertEqual(no_vb_c.model_name, "Kontrol (2-Way Tanpa Victim Buffer)")
        self.assertEqual(no_vb_c.total_data_bytes, 32)
        self.assertEqual(no_vb_c.victim_buffer_bytes, 0)
        self.assertEqual(no_vb_c.tag_comparators, 2)
        self.assertEqual(no_vb_c.metadata_bits, 44)

        self.assertEqual(prop_c.main_cache_bytes, 32)
        self.assertEqual(prop_c.victim_buffer_bytes, 8)
        self.assertEqual(prop_c.total_data_bytes, 40)
        self.assertEqual(prop_c.tag_comparators, 4)
        self.assertEqual(prop_c.metadata_bits, 59)

    def test_load_default_config_json(self) -> None:
        cfg = load_config("config/default_config.json")
        self.assertEqual(cfg, CacheConfig())


class TestCacheModels(unittest.TestCase):
    def test_direct_mapped_conflict_miss(self) -> None:
        dm = DirectMappedCache()
        # 0 (blk 0, idx 0) and 32 (blk 8, idx 0) ping-pong
        summary = dm.run_trace([0, 32, 0, 32, 32])
        self.assertEqual(summary.cache_hits, 1)
        self.assertEqual(summary.total_misses, 4)
        self.assertEqual([e.status for e in dm.events], ["MISS", "MISS", "MISS", "MISS", "HIT"])
        self.assertAlmostEqual(summary.amat_cycles, (4 * 20 + 1) / 5)

    def test_two_way_absorbs_two_way_conflict(self) -> None:
        prop = TwoWayVictimCache(swap_on_victim_hit=True)
        summary = prop.run_trace([0, 32, 0, 32, 0, 32])
        self.assertEqual(summary.total_misses, 2)
        self.assertEqual(summary.cache_hits, 4)
        self.assertEqual(summary.victim_hits, 0)
        self.assertAlmostEqual(summary.amat_cycles, (4 * 1 + 2 * 20) / 6)

    def test_victim_buffer_eviction_and_jouppi_swap_v2_vs_v1(self) -> None:
        # 0, 32 -> Set 0 penuh (MRU=32, LRU=0)
        # 64 -> Set 0 evict 0 ke VB[0], Set 0 = [64, 32] (MRU=64, LRU=32)
        # 0 -> VICTIM_HIT!
        #   v2 (swap): 0 masuk Set 0 menggusur 32 ke VB[0]; akses 0 lagi -> CACHE_HIT (1 siklus)!
        #   v1 (noswap): 0 dibaca dari VB; akses 0 lagi -> tetap VICTIM_HIT (2 siklus)!
        trace = [0, 32, 64, 0, 0]

        v2 = TwoWayVictimCache(swap_on_victim_hit=True)
        s2 = v2.run_trace(trace)
        self.assertEqual([e.status for e in v2.events], [
            "TOTAL_MISS", "TOTAL_MISS", "TOTAL_MISS", "VICTIM_HIT", "CACHE_HIT"
        ])
        self.assertEqual(s2.total_cycles, 20 + 20 + 20 + 2 + 1)

        v1 = TwoWayVictimCache(swap_on_victim_hit=False)
        s1 = v1.run_trace(trace)
        self.assertEqual([e.status for e in v1.events], [
            "TOTAL_MISS", "TOTAL_MISS", "TOTAL_MISS", "VICTIM_HIT", "VICTIM_HIT"
        ])
        self.assertEqual(s1.total_cycles, 20 + 20 + 20 + 2 + 2)

    def test_victim_buffer_fifo_eviction_and_post_swap_fifo_order(self) -> None:
        # Set 0: 0, 32 masuk. 64 evict 0 -> VB[0]=0. 96 evict 32 -> VB[1]=32.
        # Sekarang VB=[0 (oldest), 32 (newer)], fifo_ptr=0.
        # Akses 0 -> Victim Hit di VB[0], swap 64 (LRU di Set 0) ke VB[0].
        # Kini VB=[64 (newer), 32 (oldest)] -> fifo_ptr harus menunjuk 1 (32), bukan 0 (64)!
        # Berikutnya akses 128 -> evict 96 ke VB -> harus menimpa 32 (oldest di VB[1]), mempertahankan 64!
        sim = TwoWayVictimCache(swap_on_victim_hit=True)
        sim.run_trace([0, 32, 64, 96, 0, 128])
        self.assertIn(64 >> 2, sim.victim_buffer)
        self.assertIn(96 >> 2, sim.victim_buffer)
        self.assertNotIn(32 >> 2, sim.victim_buffer)


class TestWorkloadsScenariosAndCLI(unittest.TestCase):
    def test_all_six_scenarios_pass(self) -> None:
        root = Path(__file__).resolve().parent.parent
        scenario_files = sorted((root / "workloads" / "scenarios").glob("*.txt"))
        self.assertEqual(len(scenario_files), 6)
        for spath in scenario_files:
            res = run_comparison(spath.stem, load_trace_file(spath))
            ok, note = verify_scenario_assertions(spath.stem, res)
            self.assertTrue(ok, msg=f"{spath.stem} gagal: {note}")

    def test_workload2_and_workload3_proposed_beats_baseline(self) -> None:
        root = Path(__file__).resolve().parent.parent
        res2 = run_comparison("Workload 2", load_trace_file(root / "workloads" / "workload2_pingpong.txt"))
        self.assertEqual(res2.baseline.cache_hits, 0)
        self.assertLess(res2.baseline.effective_hit_rate_pct, res2.two_way_no_vb.effective_hit_rate_pct)
        self.assertLess(res2.two_way_no_vb.effective_hit_rate_pct, res2.proposed_v2.effective_hit_rate_pct)
        self.assertGreater(res2.baseline.amat_cycles, res2.two_way_no_vb.amat_cycles)
        self.assertGreater(res2.two_way_no_vb.amat_cycles, res2.proposed_v2.amat_cycles)

        res3 = run_comparison("Workload 3", load_trace_file(root / "workloads" / "workload3_mixed.txt"))
        self.assertLess(res3.baseline.effective_hit_rate_pct, res3.two_way_no_vb.effective_hit_rate_pct)
        self.assertLess(res3.two_way_no_vb.effective_hit_rate_pct, res3.proposed_v2.effective_hit_rate_pct)
        self.assertGreater(res3.baseline.amat_cycles, res3.two_way_no_vb.amat_cycles)
        self.assertGreater(res3.two_way_no_vb.amat_cycles, res3.proposed_v2.amat_cycles)
        # Pada Workload 3 (memiliki temporal locality), v2 (Jouppi Swap) unggul atas v1 (No-Swap)
        self.assertLess(res3.proposed_v2.amat_cycles, res3.proposed_v1.amat_cycles)

    def test_cli_run_and_benchmark_in_temp_dir(self) -> None:
        rc = cli_main(["run", "--addresses", "0", "32", "0", "32", "--verbose"])
        self.assertEqual(rc, 0)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            # Copy workloads into tmp_root to test export cleanly without touching repo
            (tmp_root / "workloads" / "scenarios").mkdir(parents=True)
            repo_root = Path(__file__).resolve().parent.parent
            for p in (repo_root / "workloads").glob("*.txt"):
                (tmp_root / "workloads" / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
            for p in (repo_root / "workloads" / "scenarios").glob("*.txt"):
                (tmp_root / "workloads" / "scenarios" / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")

            results, scenarios, exported = run_all_suite(tmp_root)
            self.assertEqual(len(results), 3)
            self.assertEqual(len(scenarios), 6)
            for path in exported.values():
                self.assertTrue(path.exists())


if __name__ == "__main__":
    unittest.main()
