"""Konfigurasi model simulasi cache dan perhitungan kompleksitas perangkat keras."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CacheConfig:
    """Parameter arsitektur dan latensi simulator cache 8-bit."""

    address_bits: int = 8
    block_size_bytes: int = 4
    main_cache_blocks: int = 8
    proposed_num_sets: int = 4
    proposed_ways: int = 2
    victim_buffer_entries: int = 2
    cache_hit_cycles: int = 1
    victim_hit_cycles: int = 2
    miss_penalty_cycles: int = 20

    def __post_init__(self) -> None:
        if self.address_bits <= 0 or (self.block_size_bytes & (self.block_size_bytes - 1)) != 0:
            raise ValueError("block_size_bytes harus pangkat dua positif.")
        if self.main_cache_blocks <= 0 or (self.main_cache_blocks & (self.main_cache_blocks - 1)) != 0:
            raise ValueError("main_cache_blocks harus pangkat dua positif.")
        if self.proposed_num_sets * self.proposed_ways != self.main_cache_blocks:
            raise ValueError("proposed_num_sets * proposed_ways harus sama dengan main_cache_blocks.")
        if self.victim_buffer_entries < 0:
            raise ValueError("victim_buffer_entries tidak boleh negatif.")

    @property
    def max_address(self) -> int:
        return (1 << self.address_bits) - 1

    @property
    def offset_bits(self) -> int:
        return self.block_size_bytes.bit_length() - 1

    @property
    def baseline_index_bits(self) -> int:
        return self.main_cache_blocks.bit_length() - 1

    @property
    def baseline_tag_bits(self) -> int:
        return self.address_bits - self.baseline_index_bits - self.offset_bits

    @property
    def proposed_index_bits(self) -> int:
        return self.proposed_num_sets.bit_length() - 1

    @property
    def proposed_tag_bits(self) -> int:
        return self.address_bits - self.proposed_index_bits - self.offset_bits

    @property
    def block_address_bits(self) -> int:
        return self.address_bits - self.offset_bits


@dataclass(frozen=True)
class ComplexityMetrics:
    """Biaya relatif kompleksitas arsitektur (penyimpanan, komparator, dan bit metadata)."""

    model_name: str
    main_cache_bytes: int
    victim_buffer_bytes: int
    total_data_bytes: int
    tag_comparators: int
    metadata_bits: int
    metadata_breakdown: str


def compute_complexity(config: CacheConfig, model_type: str) -> ComplexityMetrics:
    """Menghitung biaya relatif kompleksitas untuk Baseline atau Usulan."""
    main_bytes = config.main_cache_blocks * config.block_size_bytes
    if model_type == "baseline":
        # 8 blok * (3-bit tag + 1-bit valid) = 32 bit
        per_block_meta = config.baseline_tag_bits + 1
        meta_bits = config.main_cache_blocks * per_block_meta
        return ComplexityMetrics(
            model_name="Baseline (Direct-Mapped)",
            main_cache_bytes=main_bytes,
            victim_buffer_bytes=0,
            total_data_bytes=main_bytes,
            tag_comparators=1,
            metadata_bits=meta_bits,
            metadata_breakdown=(
                f"{config.main_cache_blocks}x({config.baseline_tag_bits}b tag + 1b valid) = {meta_bits} bit"
            ),
        )

    if model_type == "proposed":
        # Cache utama: 8 * (4-bit tag + 1-bit valid) = 40 bit
        # LRU: 4 set * 1 bit = 4 bit (untuk 2-way)
        # Victim Buffer: 2 * (6-bit block addr + 1-bit valid) = 14 bit
        # FIFO pointer: 1 bit (untuk 2 entri)
        main_meta = config.main_cache_blocks * (config.proposed_tag_bits + 1)
        lru_bits = config.proposed_num_sets if config.proposed_ways == 2 else config.proposed_num_sets * 2
        if config.victim_buffer_entries == 0:
            total_meta = main_meta + lru_bits
            return ComplexityMetrics(
                model_name="Kontrol (2-Way Tanpa Victim Buffer)",
                main_cache_bytes=main_bytes,
                victim_buffer_bytes=0,
                total_data_bytes=main_bytes,
                tag_comparators=config.proposed_ways,
                metadata_bits=total_meta,
                metadata_breakdown=(
                    f"{main_meta}b cache ({config.main_cache_blocks}x({config.proposed_tag_bits}+1)) + "
                    f"{lru_bits}b LRU = {total_meta} bit"
                ),
            )

        vb_bytes = config.victim_buffer_entries * config.block_size_bytes
        vb_meta = config.victim_buffer_entries * (config.block_address_bits + 1)
        fifo_bits = 1 if config.victim_buffer_entries == 2 else (config.victim_buffer_entries.bit_length())
        total_meta = main_meta + lru_bits + vb_meta + fifo_bits
        comparators = config.proposed_ways + config.victim_buffer_entries
        return ComplexityMetrics(
            model_name="Usulan (2-Way Set-Associative + Victim Buffer)",
            main_cache_bytes=main_bytes,
            victim_buffer_bytes=vb_bytes,
            total_data_bytes=main_bytes + vb_bytes,
            tag_comparators=comparators,
            metadata_bits=total_meta,
            metadata_breakdown=(
                f"{main_meta}b cache ({config.main_cache_blocks}x({config.proposed_tag_bits}+1)) + "
                f"{lru_bits}b LRU + {vb_meta}b VB ({config.victim_buffer_entries}x({config.block_address_bits}+1)) + "
                f"{fifo_bits}b FIFO = {total_meta} bit"
            ),
        )

    raise ValueError(f"Tipe model tidak dikenal: {model_type}")


def load_config(path: str | Path | None = None) -> CacheConfig:
    """Memuat konfigurasi cache dari file JSON (atau default jika None)."""
    if path is None:
        return CacheConfig()
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    lat = data.get("latencies", {})
    return CacheConfig(
        address_bits=int(data.get("address_bits", 8)),
        block_size_bytes=int(data.get("block_size_bytes", 4)),
        main_cache_blocks=int(data.get("main_cache_blocks", 8)),
        proposed_num_sets=int(data.get("proposed_num_sets", 4)),
        proposed_ways=int(data.get("proposed_ways", 2)),
        victim_buffer_entries=int(data.get("victim_buffer_entries", 2)),
        cache_hit_cycles=int(lat.get("cache_hit_cycles", 1)),
        victim_hit_cycles=int(lat.get("victim_hit_cycles", 2)),
        miss_penalty_cycles=int(lat.get("miss_penalty_cycles", 20)),
    )
