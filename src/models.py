"""Implementasi Model A (Direct-Mapped Cache) dan Model B (2-Way Set-Associative + Victim Buffer)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from .address import decode_address
from .config import CacheConfig, ComplexityMetrics, compute_complexity


@dataclass(frozen=True)
class AccessEvent:
    """Rekaman hasil simulasi untuk satu akses memori."""

    step: int
    address: int
    address_hex: str
    block_addr: int
    tag: int
    index: int
    offset: int
    status: str  # "CACHE_HIT", "VICTIM_HIT", "MISS" / "TOTAL_MISS"
    cycles: int
    way_used: int | None
    evicted_block: int | None
    detail: str


@dataclass(frozen=True)
class SimulationSummary:
    """Ringkasan metrik kinerja setelah menjalankan seluruh trace pada satu model."""

    model_name: str
    variant: str
    total_accesses: int
    cache_hits: int
    victim_hits: int
    total_misses: int
    total_cycles: int
    main_cache_hit_rate_pct: float
    victim_hit_rate_pct: float
    effective_hit_rate_pct: float
    miss_rate_pct: float
    amat_cycles: float
    complexity: ComplexityMetrics

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["main_cache_hit_rate_pct"] = round(self.main_cache_hit_rate_pct, 2)
        data["victim_hit_rate_pct"] = round(self.victim_hit_rate_pct, 2)
        data["effective_hit_rate_pct"] = round(self.effective_hit_rate_pct, 2)
        data["miss_rate_pct"] = round(self.miss_rate_pct, 2)
        data["amat_cycles"] = round(self.amat_cycles, 4)
        return data


class DirectMappedCache:
    """Model A (Baseline): Direct-Mapped Cache 8 blok (3-bit Tag | 3-bit Index | 2-bit Offset)."""

    def __init__(self, config: CacheConfig | None = None) -> None:
        self.config = config or CacheConfig()
        self.blocks: list[int | None] = [None] * self.config.main_cache_blocks
        self.events: list[AccessEvent] = []
        self.cache_hits = 0
        self.misses = 0
        self.total_cycles = 0

    def reset(self) -> None:
        self.blocks = [None] * self.config.main_cache_blocks
        self.events.clear()
        self.cache_hits = 0
        self.misses = 0
        self.total_cycles = 0

    def access(self, address: int) -> AccessEvent:
        decoded = decode_address(
            address,
            self.config,
            index_bits=self.config.baseline_index_bits,
            tag_bits=self.config.baseline_tag_bits,
        )
        step = len(self.events) + 1
        current_block = self.blocks[decoded.index]

        if current_block == decoded.block_addr:
            self.cache_hits += 1
            cycles = self.config.cache_hit_cycles
            self.total_cycles += cycles
            event = AccessEvent(
                step=step,
                address=address,
                address_hex=f"0x{address:02X}",
                block_addr=decoded.block_addr,
                tag=decoded.tag,
                index=decoded.index,
                offset=decoded.offset,
                status="HIT",
                cycles=cycles,
                way_used=0,
                evicted_block=None,
                detail=f"Hit pada baris {decoded.index} (Blok {decoded.block_addr})",
            )
        else:
            self.misses += 1
            cycles = self.config.miss_penalty_cycles
            self.total_cycles += cycles
            evicted = current_block
            self.blocks[decoded.index] = decoded.block_addr
            if evicted is None:
                detail = f"Cold miss pada baris {decoded.index}; muat Blok {decoded.block_addr}"
            else:
                detail = (
                    f"Conflict/miss pada baris {decoded.index}; "
                    f"Blok {evicted} tertimpa Blok {decoded.block_addr}"
                )
            event = AccessEvent(
                step=step,
                address=address,
                address_hex=f"0x{address:02X}",
                block_addr=decoded.block_addr,
                tag=decoded.tag,
                index=decoded.index,
                offset=decoded.offset,
                status="MISS",
                cycles=cycles,
                way_used=0,
                evicted_block=evicted,
                detail=detail,
            )

        self.events.append(event)
        return event

    def run_trace(self, addresses: list[int]) -> SimulationSummary:
        self.reset()
        for addr in addresses:
            self.access(addr)
        return self.summary()

    def summary(self) -> SimulationSummary:
        n = len(self.events)
        hit_rate = (self.cache_hits / n * 100.0) if n > 0 else 0.0
        miss_rate = (self.misses / n * 100.0) if n > 0 else 0.0
        amat = (self.total_cycles / n) if n > 0 else 0.0
        return SimulationSummary(
            model_name="Baseline (Direct-Mapped)",
            variant="baseline",
            total_accesses=n,
            cache_hits=self.cache_hits,
            victim_hits=0,
            total_misses=self.misses,
            total_cycles=self.total_cycles,
            main_cache_hit_rate_pct=hit_rate,
            victim_hit_rate_pct=0.0,
            effective_hit_rate_pct=hit_rate,
            miss_rate_pct=miss_rate,
            amat_cycles=amat,
            complexity=compute_complexity(self.config, "baseline"),
        )


class TwoWayVictimCache:
    """
    Model B (Usulan): 2-Way Set-Associative Cache (4 Set x 2 Way, LRU) + Victim Buffer (2 Entri FIFO).

    Parameter `swap_on_victim_hit`:
    - True  (v2 / Jouppi 1990): Pada Victim Hit, blok dari Victim Buffer ditukar (swap) dengan
            blok korban LRU dari set cache utama.
    - False (v1 / No-Swap): Pada Victim Hit, data dibaca langsung dari Victim Buffer tanpa
            memindahkan blok ke cache utama.
    """

    def __init__(self, config: CacheConfig | None = None, swap_on_victim_hit: bool = True) -> None:
        self.config = config or CacheConfig()
        self.swap_on_victim_hit = swap_on_victim_hit
        self.sets: list[list[int | None]] = [
            [None for _ in range(self.config.proposed_ways)]
            for _ in range(self.config.proposed_num_sets)
        ]
        # 1-bit MRU per set (for 2-way, victim = 1 - mru_way)
        self.mru_way: list[int] = [0] * self.config.proposed_num_sets
        self.victim_buffer: list[int | None] = [None] * self.config.victim_buffer_entries
        self.fifo_ptr: int = 0
        self.events: list[AccessEvent] = []
        self.cache_hits = 0
        self.victim_hits = 0
        self.total_misses = 0
        self.total_cycles = 0

    def reset(self) -> None:
        self.sets = [
            [None for _ in range(self.config.proposed_ways)]
            for _ in range(self.config.proposed_num_sets)
        ]
        self.mru_way = [0] * self.config.proposed_num_sets
        self.victim_buffer = [None] * self.config.victim_buffer_entries
        self.fifo_ptr = 0
        self.events.clear()
        self.cache_hits = 0
        self.victim_hits = 0
        self.total_misses = 0
        self.total_cycles = 0

    def _insert_victim_fifo(self, evicted_block: int) -> int | None:
        """Memasukkan blok tergusur ke Victim Buffer dengan kebijakan FIFO."""
        if self.config.victim_buffer_entries == 0:
            return None
        dropped = self.victim_buffer[self.fifo_ptr]
        self.victim_buffer[self.fifo_ptr] = evicted_block
        self.fifo_ptr = (self.fifo_ptr + 1) % self.config.victim_buffer_entries
        return dropped

    def access(self, address: int) -> AccessEvent:
        decoded = decode_address(
            address,
            self.config,
            index_bits=self.config.proposed_index_bits,
            tag_bits=self.config.proposed_tag_bits,
        )
        step = len(self.events) + 1
        cache_set = self.sets[decoded.index]

        # 1. Cek Cache Utama (2-way paralel)
        if decoded.block_addr in cache_set:
            matched_way = cache_set.index(decoded.block_addr)
            self.mru_way[decoded.index] = matched_way
            self.cache_hits += 1
            cycles = self.config.cache_hit_cycles
            self.total_cycles += cycles
            event = AccessEvent(
                step=step,
                address=address,
                address_hex=f"0x{address:02X}",
                block_addr=decoded.block_addr,
                tag=decoded.tag,
                index=decoded.index,
                offset=decoded.offset,
                status="CACHE_HIT",
                cycles=cycles,
                way_used=matched_way,
                evicted_block=None,
                detail=f"Cache Hit di Set {decoded.index} Way {matched_way} (Blok {decoded.block_addr})",
            )
            self.events.append(event)
            return event

        # 2. Cek Victim Buffer (jika Cache Miss)
        if decoded.block_addr in self.victim_buffer:
            vb_idx = self.victim_buffer.index(decoded.block_addr)
            self.victim_hits += 1
            cycles = self.config.victim_hit_cycles
            self.total_cycles += cycles

            if self.swap_on_victim_hit:
                # Cari slot kosong di set atau pilih korban LRU untuk ditukar (Jouppi 1990)
                if None in cache_set:
                    target_way = cache_set.index(None)
                    evicted = None
                    cache_set[target_way] = decoded.block_addr
                    self.mru_way[decoded.index] = target_way
                    self.victim_buffer[vb_idx] = None
                    detail = (
                        f"Victim Hit (entri {vb_idx}); Blok {decoded.block_addr} "
                        f"dipindah ke Set {decoded.index} Way {target_way}"
                    )
                else:
                    evict_way = 1 - self.mru_way[decoded.index]
                    evicted = cache_set[evict_way]
                    cache_set[evict_way] = decoded.block_addr
                    self.mru_way[decoded.index] = evict_way
                    self.victim_buffer[vb_idx] = evicted
                    if self.config.victim_buffer_entries == 2:
                        # Entri vb_idx kini berisi blok tergusur terbaru, maka entri satunya adalah yang tertua
                        self.fifo_ptr = 1 - vb_idx
                    detail = (
                        f"Victim Hit (entri {vb_idx}); swap Blok {decoded.block_addr} "
                        f"ke Set {decoded.index} Way {evict_way} <-> Blok {evicted} ke VB[{vb_idx}]"
                    )
                way_used = target_way if evicted is None else evict_way
            else:
                evicted = None
                way_used = None
                detail = (
                    f"Victim Hit (entri {vb_idx}, mode v1 no-swap); "
                    f"Blok {decoded.block_addr} dibaca dari VB"
                )

            event = AccessEvent(
                step=step,
                address=address,
                address_hex=f"0x{address:02X}",
                block_addr=decoded.block_addr,
                tag=decoded.tag,
                index=decoded.index,
                offset=decoded.offset,
                status="VICTIM_HIT",
                cycles=cycles,
                way_used=way_used,
                evicted_block=evicted,
                detail=detail,
            )
            self.events.append(event)
            return event

        # 3. Total Miss -> Ambil dari Memori Utama
        self.total_misses += 1
        cycles = self.config.miss_penalty_cycles
        self.total_cycles += cycles

        if None in cache_set:
            target_way = cache_set.index(None)
            cache_set[target_way] = decoded.block_addr
            self.mru_way[decoded.index] = target_way
            evicted = None
            detail = (
                f"Total Miss (cold/fill) Set {decoded.index} Way {target_way}; "
                f"muat Blok {decoded.block_addr} dari Memori Utama"
            )
        else:
            target_way = 1 - self.mru_way[decoded.index]
            evicted = cache_set[target_way]
            cache_set[target_way] = decoded.block_addr
            self.mru_way[decoded.index] = target_way
            assert evicted is not None
            dropped = self._insert_victim_fifo(evicted)
            vb_note = (
                f"Blok {evicted} masuk VB"
                if dropped is None
                else f"Blok {evicted} masuk VB (menggantikan Blok {dropped})"
            )
            detail = (
                f"Total Miss Set {decoded.index} Way {target_way}; "
                f"muat Blok {decoded.block_addr}; eviksi LRU: {vb_note}"
            )

        event = AccessEvent(
            step=step,
            address=address,
            address_hex=f"0x{address:02X}",
            block_addr=decoded.block_addr,
            tag=decoded.tag,
            index=decoded.index,
            offset=decoded.offset,
            status="TOTAL_MISS",
            cycles=cycles,
            way_used=target_way,
            evicted_block=evicted,
            detail=detail,
        )
        self.events.append(event)
        return event

    def run_trace(self, addresses: list[int]) -> SimulationSummary:
        self.reset()
        for addr in addresses:
            self.access(addr)
        return self.summary()

    def summary(self) -> SimulationSummary:
        n = len(self.events)
        cache_hr = (self.cache_hits / n * 100.0) if n > 0 else 0.0
        victim_hr = (self.victim_hits / n * 100.0) if n > 0 else 0.0
        effective_hr = ((self.cache_hits + self.victim_hits) / n * 100.0) if n > 0 else 0.0
        miss_rate = (self.total_misses / n * 100.0) if n > 0 else 0.0
        amat = (self.total_cycles / n) if n > 0 else 0.0
        if self.config.victim_buffer_entries == 0:
            variant = "two_way_no_vb"
            label = "Kontrol (2-Way Tanpa VB)"
        elif self.swap_on_victim_hit:
            variant = "proposed_v2_swap"
            label = "Usulan v2 (2-Way + VB Swap)"
        else:
            variant = "proposed_v1_noswap"
            label = "Usulan v1 (2-Way + VB No-Swap)"
        return SimulationSummary(
            model_name=label,
            variant=variant,
            total_accesses=n,
            cache_hits=self.cache_hits,
            victim_hits=self.victim_hits,
            total_misses=self.total_misses,
            total_cycles=self.total_cycles,
            main_cache_hit_rate_pct=cache_hr,
            victim_hit_rate_pct=victim_hr,
            effective_hit_rate_pct=effective_hr,
            miss_rate_pct=miss_rate,
            amat_cycles=amat,
            complexity=compute_complexity(self.config, "proposed"),
        )
