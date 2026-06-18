"""Logika zapisu obrazów na kartę SD z raportowaniem postępu w czasie rzeczywistym.

Obsługiwane formaty: .img, .img.xz / .xz, .zip (zawierający .img).
Postęp jest odczytywany z wyjścia dd (status=progress) przekierowanego przez 2>&1.
"""

from __future__ import annotations

import asyncio
import re
import subprocess
from pathlib import Path
from typing import Any, AsyncGenerator


# ---------------------------------------------------------------------------
# Pomocnicze — metadane plików
# ---------------------------------------------------------------------------

def _xz_uncompressed_size(image: Path) -> int | None:
    """Zwraca rozmiar nieskompresowany obrazu .xz lub None gdy niedostępny."""
    try:
        result = subprocess.run(
            ["xz", "--list", "--robot", str(image)],
            capture_output=True,
            text=True,
            timeout=15,
        )
        for line in result.stdout.splitlines():
            parts = line.split()
            # Kolumny: file <blocks> <comp_size> <uncomp_size> ...
            if parts and parts[0] == "file" and len(parts) >= 5:
                return int(parts[4])
    except Exception:
        pass
    return None


def _zip_inner_image(image: Path) -> str | None:
    """Zwraca nazwę pierwszego pliku .img wewnątrz archiwum .zip lub None."""
    try:
        result = subprocess.run(
            ["unzip", "-Z1", str(image)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        for line in result.stdout.splitlines():
            if line.strip().endswith(".img"):
                return line.strip()
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------
# Odczyt strumienia dd
# ---------------------------------------------------------------------------

async def _read_stream(stream: asyncio.StreamReader) -> AsyncGenerator[str, None]:
    """Odczytuje strumień dd dzieląc na wiersze po \\r lub \\n.

    dd status=progress używa \\r (carriage return) do nadpisywania linii.
    """
    buf = b""
    while True:
        chunk = await stream.read(512)
        if not chunk:
            if buf.strip():
                yield buf.decode(errors="replace").strip()
            break
        buf += chunk
        parts = re.split(rb"[\r\n]+", buf)
        for part in parts[:-1]:
            text = part.decode(errors="replace").strip()
            if text:
                yield text
        buf = parts[-1]


# ---------------------------------------------------------------------------
# Główna logika zapisu
# ---------------------------------------------------------------------------

async def flash_image(
    image: Path,
    device: str,
) -> AsyncGenerator[dict[str, Any], None]:
    """Nagrywa obraz na urządzenie blokowe.

    Yields
    ------
    dict ze zdarzeniami:
        {"type": "log",      "message": str}
        {"type": "progress", "percent": int, "written": int, "total": int | None}
        {"type": "done",     "message": str}
        {"type": "error",    "message": str}
    """

    # 1. Odmontuj wszystkie partycje urządzenia
    yield {"type": "log", "message": "Odmontowywanie partycji..."}
    umount = await asyncio.create_subprocess_shell(
        f"umount '{device}'?* 2>/dev/null; umount '{device}' 2>/dev/null; true",
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    await umount.wait()
    yield {"type": "log", "message": "Partycje odmontowane."}

    # 2. Ustal polecenie i rozmiar obrazu
    name = image.name
    total_size: int | None = None
    shell_cmd: str

    if name.endswith(".img"):
        total_size = image.stat().st_size
        yield {
            "type": "log",
            "message": f"Obraz .img — {total_size // 1_048_576} MB",
        }
        shell_cmd = (
            f"dd if='{image}' of='{device}' bs=4M conv=fsync status=progress 2>&1"
        )

    elif name.endswith(".xz"):
        total_size = _xz_uncompressed_size(image)
        size_str = f"{total_size // 1_048_576} MB" if total_size else "nieznany"
        yield {"type": "log", "message": f"Obraz .xz — rozmiar po dekompresji: {size_str}"}
        shell_cmd = (
            f"xzcat '{image}' | dd of='{device}' bs=4M conv=fsync status=progress 2>&1"
        )

    elif name.endswith(".zip"):
        inner = _zip_inner_image(image)
        if not inner:
            yield {"type": "error", "message": "Plik .zip nie zawiera żadnego obrazu .img."}
            return
        yield {"type": "log", "message": f"Archiwum .zip zawiera: {inner}"}
        shell_cmd = (
            f"unzip -p '{image}' '{inner}' "
            f"| dd of='{device}' bs=4M conv=fsync status=progress 2>&1"
        )

    else:
        yield {"type": "error", "message": f"Nieobsługiwany format: {name}"}
        return

    yield {"type": "log", "message": "Rozpoczynam zapis — nie wyjmuj nośnika..."}

    # 3. Uruchom polecenie (dd/xzcat/unzip | dd), stdout = połączone 2>&1
    proc = await asyncio.create_subprocess_shell(
        shell_cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )

    # 4. Czytaj i parsuj postęp
    assert proc.stdout is not None
    async for line in _read_stream(proc.stdout):
        # Wzorzec dd status=progress: "123456789 bytes (123 MB, 117 MiB) copied, 5 s, 24.7 MB/s"
        m = re.match(r"(\d+)\s+bytes", line)
        if m:
            written = int(m.group(1))
            pct = min(99, int(written * 100 / total_size)) if total_size else 0
            yield {
                "type": "progress",
                "percent": pct,
                "written": written,
                "total": total_size,
            }
        else:
            yield {"type": "log", "message": line}

    rc = await proc.wait()
    if rc != 0:
        yield {
            "type": "error",
            "message": f"dd zakończył się błędem (kod wyjścia: {rc}).",
        }
        return

    # 5. Sync — opróżnij bufory zapisu
    yield {"type": "log", "message": "Synchronizacja bufora dysku (sync)..."}
    sync_proc = await asyncio.create_subprocess_exec("sync")
    await sync_proc.wait()

    yield {"type": "progress", "percent": 100, "written": total_size, "total": total_size}
    yield {
        "type": "done",
        "message": "Zapis zakończony pomyślnie! Można bezpiecznie wyjąć kartę.",
    }
