"""Paket simulator cache memory: Baseline Direct-Mapped vs 2-Way Set-Associative + Victim Buffer."""

from .config import CacheConfig, ComplexityMetrics, load_config
from .models import AccessEvent, DirectMappedCache, SimulationSummary, TwoWayVictimCache

__all__ = [
    "AccessEvent",
    "CacheConfig",
    "ComplexityMetrics",
    "DirectMappedCache",
    "SimulationSummary",
    "TwoWayVictimCache",
    "load_config",
]
