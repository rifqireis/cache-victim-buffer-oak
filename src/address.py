"""Utilitas pemecahan bit alamat memori 8-bit menjadi Tag, Index, dan Offset."""

from __future__ import annotations

from dataclasses import dataclass

from .config import CacheConfig


@dataclass(frozen=True)
class DecodedAddress:
    """Hasil dekode alamat untuk pemetaan cache tertentu."""

    raw_address: int
    block_addr: int
    tag: int
    index: int
    offset: int
    tag_bits: int
    index_bits: int
    offset_bits: int

    def format_bits(self) -> str:
        return (
            f"Tag={self.tag:0{self.tag_bits}b}({self.tag}) "
            f"Idx={self.index:0{self.index_bits}b}({self.index}) "
            f"Off={self.offset:0{self.offset_bits}b}({self.offset})"
        )


def decode_address(address: int, config: CacheConfig, index_bits: int, tag_bits: int) -> DecodedAddress:
    """Memecah alamat memori menjadi Tag, Index, Offset sesuai lebar bit model."""
    if not (0 <= address <= config.max_address):
        raise ValueError(
            f"Alamat {address} (0x{address:02X}) di luar rentang {config.address_bits}-bit (0..{config.max_address})."
        )
    offset_mask = (1 << config.offset_bits) - 1
    index_mask = (1 << index_bits) - 1
    offset = address & offset_mask
    block_addr = address >> config.offset_bits
    index = block_addr & index_mask
    tag = block_addr >> index_bits
    return DecodedAddress(
        raw_address=address,
        block_addr=block_addr,
        tag=tag,
        index=index,
        offset=offset,
        tag_bits=tag_bits,
        index_bits=index_bits,
        offset_bits=config.offset_bits,
    )
