"""Persistencia del historial de experimentos en disco."""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path

from utils.configuration import EXPERIMENTS_DIR, ensure_data_dir


def _slugify(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", normalized).strip("-").lower()
    return slug[:48] or "experimento"


def save_experiment(payload: dict) -> Path:
    """Guarda un experimento como JSON y devuelve su ruta."""
    ensure_data_dir()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filename = f"{stamp}_{_slugify(payload.get('name', 'experimento'))}.json"
    path = EXPERIMENTS_DIR / filename
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    return path


def list_saved_experiments() -> list[dict]:
    """Devuelve metadatos de los experimentos guardados, del más reciente al más antiguo."""
    ensure_data_dir()
    entries: list[dict] = []
    for path in sorted(EXPERIMENTS_DIR.glob("*.json"), reverse=True):
        try:
            with path.open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except Exception:
            continue
        entries.append(
            {
                "filename": path.name,
                "path": path,
                "name": payload.get("name", path.stem),
                "created_at": payload.get("created_at", ""),
                "duration_min": payload.get("duration_min", 0.0),
                "events": len(payload.get("events", [])),
                "chambers": payload.get("chambers", []),
                "payload": payload,
            }
        )
    return entries


def load_experiment(filename: str) -> dict | None:
    """Carga un experimento por nombre de archivo."""
    path = EXPERIMENTS_DIR / filename
    if not path.exists():
        return None
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:
        return None


def delete_experiment(filename: str) -> bool:
    """Elimina un experimento guardado."""
    path = EXPERIMENTS_DIR / filename
    try:
        path.unlink()
        return True
    except FileNotFoundError:
        return False
