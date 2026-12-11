"""Configuración global y rutas del proyecto."""

from __future__ import annotations

from pathlib import Path

APP_NAME = "OROBOROS DATALAB"
APP_TAGLINE = "Plataforma de simulación científica y respirometría"
APP_VERSION = "1.0.0"

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
EXPERIMENTS_DIR = DATA_DIR / "experiments"

SPEED_LABELS = {
    0.5: "0.5×",
    1.0: "1×",
    2.0: "2×",
    5.0: "5×",
    10.0: "10×",
}

DEFAULT_ADVANCE_INTERVAL = 5.0
DEFAULT_SNAPSHOT = 0.5

COLORS = {
    "bg": "#060a12",
    "panel": "#0d1424",
    "panel_alt": "#111a2d",
    "border": "#1c2a44",
    "text": "#e2e8f0",
    "muted": "#8ea0bd",
    "cyan": "#22d3ee",
    "blue": "#3b82f6",
    "white": "#f8fafc",
    "amber": "#f59e0b",
    "red": "#f87171",
    "green": "#34d399",
}

CHAMBER_COLORS = {
    "Cámara 1": "#22d3ee",
    "Cámara 2": "#3b82f6",
}

DISCLAIMER = (
    "Los parámetros bioquímicos del simulador son valores ilustrativos y "
    "configurables. No proceden de un ajuste experimental validado y no deben "
    "interpretarse como constantes científicas reales."
)


def ensure_data_dir() -> Path:
    EXPERIMENTS_DIR.mkdir(parents=True, exist_ok=True)
    return EXPERIMENTS_DIR
