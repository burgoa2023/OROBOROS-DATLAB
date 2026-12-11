"""Estado dinámico de una cámara experimental."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np
from scipy.integrate import solve_ivp

from simulation import models
from simulation.components import (
    EFFECT_BIOMASS,
    EFFECT_REOXYGENATION,
    ComponentSpec,
)


@dataclass
class ChamberConfig:
    """Parámetros configurables de una cámara."""

    name: str = "Cámara 1"
    temperature_c: float = 25.0
    initial_o2_umol_l: float = 250.0
    volume_ml: float = 2.0
    sample_mass_mg: float = 1.0
    basal_rate: float = 0.18
    k_leak: float = 0.002

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "ChamberConfig":
        allowed = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in data.items() if k in allowed})


@dataclass
class Chamber:
    """Cámara de respirometría con su propio estado y registro temporal."""

    config: ChamberConfig = field(default_factory=ChamberConfig)
    o2: float = 250.0
    initial_o2: float = 250.0
    substrates: dict[str, float] = field(default_factory=dict)
    adp_level: float = 0.0
    inhibitors: dict[str, float] = field(default_factory=dict)
    uncouplers: dict[str, float] = field(default_factory=dict)
    biomass_mg: float = 0.0
    extra_leak: float = 0.0
    records: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.reset()

    # ------------------------------------------------------------------
    # Estado
    # ------------------------------------------------------------------
    def reset(self) -> None:
        self.initial_o2 = self.config.initial_o2_umol_l
        self.o2 = self.config.initial_o2_umol_l
        self.substrates = {}
        self.adp_level = 0.0
        self.inhibitors = {}
        self.uncouplers = {}
        self.biomass_mg = 0.0
        self.extra_leak = 0.0
        self.records = []
        self.record(0.0)

    def state_dict(self) -> dict[str, float]:
        state: dict[str, float] = {"o2": self.o2, "adp": self.adp_level}
        for key, value in self.substrates.items():
            state[f"sub:{key}"] = value
        for key, value in self.inhibitors.items():
            state[f"inh:{key}"] = value
        for key, value in self.uncouplers.items():
            state[f"unc:{key}"] = value
        return state

    def apply_state(self, state: dict[str, float]) -> None:
        self.o2 = max(state.get("o2", self.o2), 0.0)
        self.adp_level = max(state.get("adp", 0.0), 0.0)
        for key in list(self.substrates):
            self.substrates[key] = max(state.get(f"sub:{key}", 0.0), 0.0)
        for key in list(self.inhibitors):
            self.inhibitors[key] = max(state.get(f"inh:{key}", 0.0), 0.0)
        for key in list(self.uncouplers):
            self.uncouplers[key] = max(state.get(f"unc:{key}", 0.0), 0.0)

    # ------------------------------------------------------------------
    # Componentes
    # ------------------------------------------------------------------
    def add_component(self, spec: ComponentSpec, dose: float | None = None) -> None:
        dose = spec.default_dose if dose is None else max(float(dose), 0.0)
        if dose <= 0.0:
            return
        if spec.effect == "substrate":
            self.substrates[spec.key] = self.substrates.get(spec.key, 0.0) + dose
        elif spec.effect == "adp":
            self.adp_level += dose
        elif spec.effect == "inhibitor":
            self.inhibitors[spec.key] = self.inhibitors.get(spec.key, 0.0) + dose
        elif spec.effect == "uncoupler":
            self.uncouplers[spec.key] = self.uncouplers.get(spec.key, 0.0) + dose
        elif spec.effect == EFFECT_BIOMASS:
            self.biomass_mg += float(spec.params.get("mass_mg", 0.5)) * dose
        elif spec.effect == EFFECT_REOXYGENATION:
            self.extra_leak += float(spec.params.get("leak_add", 0.0015)) * dose

    def active_components(self) -> dict[str, float]:
        """Niveles activos actuales, ordenados por tipo."""
        active: dict[str, float] = {}
        for key, value in self.substrates.items():
            active[key] = value
        if self.adp_level > 0:
            active["adp"] = self.adp_level
        for key, value in self.inhibitors.items():
            active[key] = value
        for key, value in self.uncouplers.items():
            active[key] = value
        return active

    def active_component_count(self) -> int:
        return sum(
            1
            for value in self.active_components().values()
            if value > 1e-6
        )

    # ------------------------------------------------------------------
    # Registro
    # ------------------------------------------------------------------
    def record(self, time_min: float) -> None:
        rate = models.respiration_rate(self, self.state_dict())
        record = {
            "time": float(time_min),
            "chamber": self.config.name,
            "o2": float(self.o2),
            "respiration": float(rate),
            "adp": float(self.adp_level),
            "substrate_load": float(sum(self.substrates.values())),
            "inhibitor_load": float(sum(self.inhibitors.values())),
            "uncoupler_load": float(sum(self.uncouplers.values())),
            "active_components": self.active_component_count(),
        }
        if self.records and abs(self.records[-1]["time"] - time_min) < 1e-9:
            self.records[-1] = record
        else:
            self.records.append(record)

    # ------------------------------------------------------------------
    # Integración numérica
    # ------------------------------------------------------------------
    def integrate(self, dt_min: float) -> None:
        """Avanza el estado ``dt_min`` minutos resolviendo el sistema de EDO."""
        if dt_min <= 0.0:
            return

        state = self.state_dict()
        keys = list(state)
        y0 = np.array([state[k] for k in keys], dtype=float)

        def rhs(_t: float, y: np.ndarray) -> list[float]:
            current = {k: float(v) for k, v in zip(keys, y)}
            deriv = models.derivatives(self, current)
            return [deriv.get(k, 0.0) for k in keys]

        try:
            solution = solve_ivp(
                rhs,
                (0.0, dt_min),
                y0,
                method="LSODA",
                rtol=1e-6,
                atol=1e-8,
                max_step=min(dt_min, 0.5),
            )
            if not solution.success or solution.y.shape[1] == 0:
                raise RuntimeError(solution.message)
            new_state = {k: float(v) for k, v in zip(keys, solution.y[:, -1])}
        except Exception:
            # Fallback determinista: Euler con subpasos pequeños.
            new_state = dict(state)
            steps = max(1, int(np.ceil(dt_min / 0.05)))
            h = dt_min / steps
            current = dict(state)
            for _ in range(steps):
                deriv = models.derivatives(self, current)
                for key in keys:
                    current[key] = max(current.get(key, 0.0) + h * deriv.get(key, 0.0), 0.0)
            new_state = current

        self.apply_state(new_state)
        csat = models.oxygen_saturation(self.config.temperature_c)
        upper = max(csat * 1.5, 400.0)
        self.o2 = float(np.clip(self.o2, 0.0, upper))
