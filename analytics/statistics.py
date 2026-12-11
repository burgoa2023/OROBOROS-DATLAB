"""Análisis estadístico de las series de respirometría."""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

METRIC_LABELS = {
    "o2": "O₂ disuelto (µmol/L)",
    "respiration": "Flujo respiratorio (µmol·L⁻¹·min⁻¹)",
    "adp": "ADP activo (u.a.)",
    "substrate_load": "Carga de sustratos (u.a.)",
    "inhibitor_load": "Carga de inhibidores (u.a.)",
    "uncoupler_load": "Carga de desacopladores (u.a.)",
}

METRIC_SHORT = {
    "o2": "O₂ disuelto",
    "respiration": "Flujo respiratorio",
    "adp": "ADP activo",
    "substrate_load": "Sustratos",
    "inhibitor_load": "Inhibidores",
    "uncoupler_load": "Desacopladores",
}


def filter_time(df: pd.DataFrame, t0: float | None = None, t1: float | None = None) -> pd.DataFrame:
    """Filtra una serie temporal por intervalo."""
    if df.empty:
        return df
    result = df
    if t0 is not None:
        result = result[result["time"] >= t0]
    if t1 is not None:
        result = result[result["time"] <= t1]
    return result


def summarize(values) -> dict:
    """Estadísticos descriptivos de una serie."""
    arr = np.asarray(list(values), dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return {
            "n": 0,
            "mean": float("nan"),
            "median": float("nan"),
            "std": float("nan"),
            "variance": float("nan"),
            "min": float("nan"),
            "max": float("nan"),
            "first": float("nan"),
            "last": float("nan"),
            "delta": float("nan"),
        }
    return {
        "n": int(arr.size),
        "mean": float(np.mean(arr)),
        "median": float(np.median(arr)),
        "std": float(np.std(arr, ddof=1)) if arr.size > 1 else 0.0,
        "variance": float(np.var(arr, ddof=1)) if arr.size > 1 else 0.0,
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "first": float(arr[0]),
        "last": float(arr[-1]),
        "delta": float(arr[-1] - arr[0]),
    }


def linear_trend(times, values) -> dict:
    """Ajuste OLS de ``valor ~ tiempo`` usando statsmodels."""
    t = np.asarray(list(times), dtype=float)
    y = np.asarray(list(values), dtype=float)
    mask = np.isfinite(t) & np.isfinite(y)
    t, y = t[mask], y[mask]
    if t.size < 3 or np.ptp(t) == 0 or np.ptp(y) == 0:
        return {
            "slope": float("nan"),
            "intercept": float("nan"),
            "r2": float("nan"),
            "p_value": float("nan"),
            "stderr": float("nan"),
        }
    try:
        model = sm.OLS(y, sm.add_constant(t)).fit()
        return {
            "slope": float(model.params[1]),
            "intercept": float(model.params[0]),
            "r2": float(model.rsquared),
            "p_value": float(model.pvalues[1]),
            "stderr": float(model.bse[1]),
        }
    except Exception:
        return {
            "slope": float("nan"),
            "intercept": float("nan"),
            "r2": float("nan"),
            "p_value": float("nan"),
            "stderr": float("nan"),
        }


def summary_table(df: pd.DataFrame) -> pd.DataFrame:
    """Tabla de estadísticos por cámara y variable."""
    rows: list[dict] = []
    if df.empty:
        return pd.DataFrame()
    for chamber in df["chamber"].drop_duplicates():
        chamber_df = df[df["chamber"] == chamber].sort_values("time")
        for metric, label in METRIC_SHORT.items():
            if metric not in chamber_df:
                continue
            stats = summarize(chamber_df[metric])
            trend = linear_trend(chamber_df["time"], chamber_df[metric])
            rows.append(
                {
                    "Cámara": chamber,
                    "Variable": label,
                    "N": stats["n"],
                    "Media": stats["mean"],
                    "Mediana": stats["median"],
                    "Desv. est.": stats["std"],
                    "Varianza": stats["variance"],
                    "Mín.": stats["min"],
                    "Máx.": stats["max"],
                    "Δ total": stats["delta"],
                    "Tendencia/min": trend["slope"],
                    "R²": trend["r2"],
                    "p-valor": trend["p_value"],
                }
            )
    return pd.DataFrame(rows)


def pivot_metric(df: pd.DataFrame, metric: str) -> pd.DataFrame:
    """Tabla ancha ``tiempo × cámara`` para una variable."""
    if df.empty or metric not in df:
        return pd.DataFrame()
    return (
        df.pivot_table(index="time", columns="chamber", values=metric, aggfunc="mean")
        .sort_index()
        .dropna(how="all")
    )


def chamber_correlation(df: pd.DataFrame, metric: str, method: str = "pearson") -> float:
    """Correlación entre las dos cámaras para una variable dada."""
    pivot = pivot_metric(df, metric)
    if pivot.shape[1] < 2:
        return float("nan")
    valid = pivot.dropna()
    if len(valid) < 3:
        return float("nan")
    corr = valid.corr(method=method)
    if corr.shape[0] < 2:
        return float("nan")
    return float(corr.iloc[0, 1])


def correlation_matrix(df: pd.DataFrame, method: str = "pearson") -> pd.DataFrame:
    """Matriz de correlación de todas las variables y cámaras."""
    if df.empty:
        return pd.DataFrame()
    wide = pd.DataFrame(index=df["time"].drop_duplicates().sort_values())
    for chamber in df["chamber"].drop_duplicates():
        chamber_df = df[df["chamber"] == chamber].set_index("time")
        for metric, short in METRIC_SHORT.items():
            if metric in chamber_df:
                wide[f"{chamber} · {short}"] = chamber_df[metric]
    wide = wide.dropna(how="all")
    if wide.shape[1] < 2:
        return pd.DataFrame()
    return wide.corr(method=method)
