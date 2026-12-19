"""Parser file trace alamat memori (mendukung desimal, heksadesimal 0x.., dan komentar #)."""

from __future__ import annotations

from pathlib import Path


def parse_address_token(token: str) -> int:
    """Mengonversi token string alamat (desimal atau hex 0x..) menjadi integer."""
    cleaned = token.strip()
    if cleaned.lower().startswith("0x"):
        return int(cleaned, 16)
    return int(cleaned, 10)


def load_trace_file(path: str | Path) -> list[int]:
    """Membaca file memory trace dan mengembalikan daftar alamat integer."""
    addresses: list[int] = []
    content = Path(path).read_text(encoding="utf-8")
    for line_no, raw_line in enumerate(content.splitlines(), start=1):
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        for token in line.replace(",", " ").split():
            try:
                addr = parse_address_token(token)
            except ValueError as exc:
                raise ValueError(f"Token alamat tidak valid pada {path}:{line_no}: '{token}'") from exc
            addresses.append(addr)
    if not addresses:
        raise ValueError(f"File trace kosong: {path}")
    return addresses
