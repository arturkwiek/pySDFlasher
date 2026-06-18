"""pySDFlasher — webowy program do nagrywania obrazów systemowych na karty SD.

Uruchomienie:
    sudo .venv/bin/uvicorn app:app --host 0.0.0.0 --port 8080
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from disk_utils import is_safe_device, list_usb_removable_disks
from writer import flash_image

# ---------------------------------------------------------------------------
# Konfiguracja
# ---------------------------------------------------------------------------

IMAGE_DIR = Path("/srv/images")
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

SUPPORTED_SUFFIXES = frozenset({".img", ".xz", ".zip"})

# ---------------------------------------------------------------------------
# Aplikacja
# ---------------------------------------------------------------------------

app = FastAPI(title="pySDFlasher", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ---------------------------------------------------------------------------
# Pomocnicze
# ---------------------------------------------------------------------------

def _list_images() -> list[str]:
    try:
        return sorted(
            p.name
            for p in IMAGE_DIR.iterdir()
            if p.suffix in SUPPORTED_SUFFIXES
        )
    except (PermissionError, FileNotFoundError):
        return []


def _resolve_image(name: str) -> Path:
    """Bezpiecznie rozwiązuje ścieżkę obrazu — zapobiega path traversal."""
    resolved = (IMAGE_DIR / name).resolve()
    # Weryfikacja, że ścieżka leży wewnątrz IMAGE_DIR
    if not str(resolved).startswith(str(IMAGE_DIR.resolve()) + "/"):
        raise HTTPException(status_code=400, detail="Nieprawidłowa nazwa obrazu.")
    if not resolved.exists():
        raise HTTPException(status_code=404, detail="Obraz nie istnieje.")
    return resolved


# ---------------------------------------------------------------------------
# Endpointy
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def home(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "images": _list_images(),
            "disks": list_usb_removable_disks(),
        },
    )


@app.get("/api/disks")
async def api_disks() -> list[dict]:
    return list_usb_removable_disks()


@app.get("/api/images")
async def api_images() -> list[str]:
    return _list_images()


@app.get("/flash/stream")
async def flash_stream(request: Request, image: str, device: str) -> StreamingResponse:
    """Server-Sent Events — strumieniuje postęp nagrywania karty SD."""

    async def _error_event(message: str):
        yield "data: " + json.dumps({"type": "error", "message": message}) + "\n\n"

    # Walidacja urządzenia
    if not is_safe_device(device):
        return StreamingResponse(
            _error_event(
                f"Urządzenie '{device}' nie jest bezpiecznym dyskiem USB (TRAN=usb, RM=1)."
            ),
            media_type="text/event-stream",
        )

    # Walidacja obrazu (bezpieczna ścieżka)
    try:
        img_path = _resolve_image(image)
    except HTTPException as exc:
        return StreamingResponse(
            _error_event(exc.detail),
            media_type="text/event-stream",
        )

    async def _events():
        async for event in flash_image(img_path, device):
            if await request.is_disconnected():
                break
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(
        _events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
