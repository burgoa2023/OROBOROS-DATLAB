"""Exportación de experimentos a CSV, Excel y JSON."""

from __future__ import annotations

import io
import json
from datetime import datetime

import pandas as pd

from analytics.statistics import summary_table


def build_payload(engine, name: str | None = None) -> dict:
    """Construye un diccionario serializable con todo el experimento."""
    series = engine.series_df()
    events = engine.events_df()
    stats = summary_table(series)
    created = datetime.now().isoformat(timespec="seconds")
    experiment_name = (name or engine.experiment_name or "").strip()
    if not experiment_name:
        experiment_name = f"Experimento {datetime.now().strftime('%d/%m/%Y %H:%M')}"

    return {
        "schema": "oroboros-datalab/experiment-v1",
        "name": experiment_name,
        "created_at": created,
        "duration_min": float(engine.sim_time),
        "speed": float(engine.speed),
        "status": engine.status,
        "chambers": [chamber.config.to_dict() for chamber in engine.chambers],
        "events": events.to_dict(orient="records"),
        "series": series.to_dict(orient="records"),
        "statistics": stats.to_dict(orient="records"),
        "model": "Modelo respiratorio ilustrativo (EDO, Q10, Michaelis-Menten)",
        "disclaimer": (
            "Parámetros ilustrativos, no validados experimentalmente."
        ),
    }


def series_df_from_payload(payload: dict) -> pd.DataFrame:
    """Reconstruye la serie temporal almacenada en un payload."""
    records = payload.get("series", [])
    if not records:
        return pd.DataFrame(
            columns=[
                "time",
                "chamber",
                "o2",
                "respiration",
                "adp",
                "substrate_load",
                "inhibitor_load",
                "uncoupler_load",
                "active_components",
            ]
        )
    return pd.DataFrame(records)


def events_df_from_payload(payload: dict) -> pd.DataFrame:
    records = payload.get("events", [])
    if not records:
        return pd.DataFrame(
            columns=[
                "time",
                "chamber",
                "chamber_name",
                "component_key",
                "name",
                "category",
                "dose",
                "color",
            ]
        )
    return pd.DataFrame(records)


def payload_to_json_bytes(payload: dict) -> bytes:
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def series_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def events_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def payload_to_excel_bytes(payload: dict) -> bytes:
    """Genera un libro Excel con resumen, series, eventos y estadísticos."""
    series = series_df_from_payload(payload)
    events = events_df_from_payload(payload)
    stats = pd.DataFrame(payload.get("statistics", []))

    summary_rows = [
        ("Experimento", payload.get("name", "")),
        ("Fecha", payload.get("created_at", "")),
        ("Duración (min)", payload.get("duration_min", 0.0)),
        ("Velocidad", payload.get("speed", 1.0)),
        ("Modelo", payload.get("model", "")),
        ("Aviso", payload.get("disclaimer", "")),
    ]
    for index, chamber in enumerate(payload.get("chambers", []), start=1):
        for key, value in chamber.items():
            summary_rows.append((f"Cámara {index} · {key}", value))
    summary = pd.DataFrame(summary_rows, columns=["Campo", "Valor"])

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        summary.to_excel(writer, sheet_name="Resumen", index=False)
        series.to_excel(writer, sheet_name="Serie_Temporal", index=False)
        events.to_excel(writer, sheet_name="Eventos", index=False)
        stats.to_excel(writer, sheet_name="Estadisticos", index=False)
    return buffer.getvalue()
