"""Narzędzia do wykrywania i walidacji urządzeń blokowych."""

from __future__ import annotations

import json
import subprocess
from typing import Any


def get_block_devices() -> list[dict[str, Any]]:
    """Zwraca listę urządzeń blokowych z lsblk."""
    result = subprocess.run(
        ["lsblk", "-J", "-o", "NAME,TYPE,SIZE,MODEL,TRAN,RM,MOUNTPOINTS"],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(result.stdout)
    return data.get("blockdevices", [])


def list_usb_removable_disks() -> list[dict[str, str]]:
    """Zwraca wyłącznie dyski USB oznaczone jako wymienne (TRAN=usb, RM=1).

    Nigdy nie zwraca dysku systemowego Raspberry Pi (eMMC/SD wbudowany).
    """
    safe: list[dict[str, str]] = []
    try:
        devices = get_block_devices()
    except (subprocess.CalledProcessError, json.JSONDecodeError, FileNotFoundError):
        return safe

    for dev in devices:
        if (
            dev.get("type") == "disk"
            and dev.get("tran") == "usb"
            and str(dev.get("rm", "0")) in ("1", "true", "True")
        ):
            safe.append(
                {
                    "name": dev["name"],
                    "path": f"/dev/{dev['name']}",
                    "size": dev.get("size") or "?",
                    "model": (dev.get("model") or "Nieznany model").strip(),
                }
            )
    return safe


def is_safe_device(device: str) -> bool:
    """Sprawdza, czy podane urządzenie jest bezpiecznym dyskiem USB (RM=1, TRAN=usb)."""
    return device in {d["path"] for d in list_usb_removable_disks()}
