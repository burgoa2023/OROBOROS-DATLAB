"""Comparación cuantitativa entre las dos cámaras."""

from __future__ import annotations

import numpy as np
import pandas as pd

from analytics.statistics import linear_trend, pivot_metric


def comparison_summary(df: pd.DataFrame, t0: float | None = None, t1: float | None = None) -> dict:
    """Resumen de diferencias entre cámaras para O₂ y flujo respiratorio."""
    empty = {
        "n": 0,
        "o2_mean_diff": float("nan"),
        "o2_final_diff": float("nan"),
        "o2_pct_diff": float("nan"),
        "o2_max_divergence": float("nan"),
        "o2_area_between": float("nan"),
        "flow_mean_diff": float("nan"),
        "flow_ratio": float("nan"),
        "o2_correlation": float("nan"),
        "flow_correlation": float("nan"),
        "slope_c1": float("nan"),
        "slope_c2": float("nan"),
    }
    if df.empty:
        return empty

    data = df
    if t0 is not None:
        data = data[data["time"] >= t0]
    if t1 is not None:
        data = data[data["time"] <= t1]
    if data.empty:
        return empty

    o2 = pivot_metric(data, "o2").dropna()
    flow = pivot_metric(data, "respiration").dropna()
    if o2.shape[1] < 2:
        return empty

    c1, c2 = o2.columns[0], o2.columns[1]
    diff = o2[c1] - o2[c2]
    flow_diff = (flow[c1] - flow[c2]) if flow.shape[1] >= 2 else pd.Series(dtype=float)

    final_diff = float(diff.iloc[-1]) if len(diff) else float("nan")
    base = float(o2[c1].iloc[-1]) if len(o2) else float("nan")
    pct = (final_diff / base * 100.0) if base and np.isfinite(base) else float("nan")

    area = float(np.trapezoid(np.abs(diff.to_numpy()), diff.index.to_numpy())) if len(diff) > 1 else 0.0
    corr_o2 = float(o2.corr().iloc[0, 1]) if len(o2) >= 3 else float("nan")
    corr_flow = float(flow.corr().iloc[0, 1]) if len(flow) >= 3 else float("nan")

    mean_flow_c2 = float(flow_diff.mean()) if len(flow_diff) else float("nan")
    flow_ratio = float(flow[c1].mean() / flow[c2].mean()) if len(flow) and flow[c2].mean() else float("nan")

    return {
        "n": int(len(o2)),
        "o2_mean_diff": float(diff.mean()),
        "o2_final_diff": final_diff,
        "o2_pct_diff": pct,
        "o2_max_divergence": float(diff.abs().max()),
        "o2_area_between": area,
        "flow_mean_diff": mean_flow_c2,
        "flow_ratio": flow_ratio,
        "o2_correlation": corr_o2,
        "flow_correlation": corr_flow,
        "slope_c1": linear_trend(o2.index, o2[c1])["slope"],
        "slope_c2": linear_trend(o2.index, o2[c2])["slope"],
    }


def comparison_table(summary: dict) -> pd.DataFrame:
    """Convierte el resumen en una tabla legible."""
    labels = {
        "o2_mean_diff": "Diferencia media de O₂ (C1 − C2)",
        "o2_final_diff": "Diferencia final de O₂ (C1 − C2)",
        "o2_pct_diff": "Diferencia final relativa a C1",
        "o2_max_divergence": "Máxima divergencia de O₂",
        "o2_area_between": "Área entre curvas de O₂",
        "flow_mean_diff": "Diferencia media de flujo (C1 − C2)",
        "flow_ratio": "Cociente de flujo medio (C1 / C2)",
        "o2_correlation": "Correlación de O₂ (Pearson)",
        "flow_correlation": "Correlación de flujo (Pearson)",
        "slope_c1": "Tendencia de O₂ en C1",
        "slope_c2": "Tendencia de O₂ en C2",
    }
    units = {
        "o2_mean_diff": "µmol/L",
        "o2_final_diff": "µmol/L",
        "o2_pct_diff": "%",
        "o2_max_divergence": "µmol/L",
        "o2_area_between": "µmol·min/L",
        "flow_mean_diff": "µmol·L⁻¹·min⁻¹",
        "flow_ratio": "—",
        "o2_correlation": "—",
        "flow_correlation": "—",
        "slope_c1": "µmol·L⁻¹·min⁻¹",
        "slope_c2": "µmol·L⁻¹·min⁻¹",
    }
    rows = []
    for key, label in labels.items():
        value = summary.get(key, float("nan"))
        rows.append({"Métrica": label, "Valor": value, "Unidad": units.get(key, "")})
    return pd.DataFrame(rows)
