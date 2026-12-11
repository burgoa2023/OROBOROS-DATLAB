"""Motor temporal de la simulación de dos cámaras."""

from __future__ import annotations

import math
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Literal

import pandas as pd

from simulation.chamber import Chamber, ChamberConfig
from simulation.components import get_component

Status = Literal["idle", "running", "paused"]

STATUS_LABELS = {
    "idle": "EN ESPERA",
    "running": "SIMULANDO",
    "paused": "EN PAUSA",
}

SPEED_OPTIONS = [0.5, 1.0, 2.0, 5.0, 10.0]

#: Minutos simulados por segundo real con velocidad 1×.
BASE_SIM_RATE = 1.0

#: Máximo de minutos simulados que se integran en una sola llamada a ``tick``.
#: Evita saltos enormes si la pestaña estuvo inactiva sin limitar la velocidad 10×.
MAX_TICK_MINUTES = 30.0

#: Tamaño máximo de cada subpaso de integración (minutos).
SUBSTEP_MINUTES = 0.5


@dataclass
class Event:
    """Evento de incorporación de un componente."""

    time: float
    chamber: int
    chamber_name: str
    component_key: str
    name: str
    category: str
    dose: float
    color: str


class SimulationEngine:
    """Orquesta el reloj, las dos cámaras, los eventos y los registros."""

    def __init__(self) -> None:
        self.chambers: list[Chamber] = [
            Chamber(ChamberConfig(name="Cámara 1")),
            Chamber(ChamberConfig(name="Cámara 2")),
        ]
        self.sim_time: float = 0.0
        self.status: Status = "idle"
        self.speed: float = 1.0
        self.events: list[Event] = []
        self.last_wall: float | None = None
        self.created_at: datetime = datetime.now()
        self.experiment_name: str = ""
        self.advance_interval: float = 5.0

    # ------------------------------------------------------------------
    # Reloj y transporte
    # ------------------------------------------------------------------
    def tick(self) -> float:
        """Avanza la simulación según el tiempo real transcurrido.

        Devuelve los minutos simulados avanzados en esta llamada. La primera
        llamada tras iniciar solo sincroniza el reloj interno.
        """
        now = time.monotonic()
        if self.status != "running":
            self.last_wall = None
            return 0.0
        if self.last_wall is None:
            self.last_wall = now
            return 0.0

        elapsed = max(now - self.last_wall, 0.0)
        self.last_wall = now
        if elapsed <= 1e-6:
            return 0.0

        sim_dt = min(elapsed * BASE_SIM_RATE * self.speed, MAX_TICK_MINUTES)
        self.step(sim_dt)
        return sim_dt

    def step(self, dt_min: float) -> None:
        """Integra ``dt_min`` minutos en subpasos y registra las cámaras."""
        if dt_min <= 0.0:
            return
        n_substeps = max(1, int(math.ceil(dt_min / SUBSTEP_MINUTES)))
        n_substeps = min(n_substeps, 120)
        sub_dt = dt_min / n_substeps
        for _ in range(n_substeps):
            for chamber in self.chambers:
                chamber.integrate(sub_dt)
            self.sim_time += sub_dt
            for chamber in self.chambers:
                chamber.record(self.sim_time)

    def advance(self, interval_min: float) -> None:
        """Avanza manualmente un intervalo, esté o no en marcha."""
        interval = float(np_clip(interval_min, 0.1, 120.0))
        self.step(interval)

    # ------------------------------------------------------------------
    # Controles
    # ------------------------------------------------------------------
    def start(self) -> None:
        if self.status == "running":
            return
        self.status = "running"
        self.last_wall = time.monotonic()

    def pause(self) -> None:
        if self.status == "running":
            self.tick()
        self.status = "paused"
        self.last_wall = None

    def resume(self) -> None:
        if self.status == "paused":
            self.status = "running"
            self.last_wall = time.monotonic()

    def reset(self) -> None:
        for chamber in self.chambers:
            chamber.reset()
        self.sim_time = 0.0
        self.status = "idle"
        self.events = []
        self.last_wall = None
        self.created_at = datetime.now()
        self.experiment_name = ""

    def restart_configs(self, configs: list[ChamberConfig]) -> None:
        self.chambers = [Chamber(cfg) for cfg in configs]
        self.reset()

    # ------------------------------------------------------------------
    # Configuración
    # ------------------------------------------------------------------
    def update_chamber_config(self, index: int, **changes) -> None:
        chamber = self.chambers[index]
        if "name" in changes:
            new_name = str(changes.pop("name")).strip()
            if new_name:
                self.rename_chamber(index, new_name)
        for key, value in changes.items():
            if hasattr(chamber.config, key):
                setattr(chamber.config, key, value)
        if (
            "initial_o2_umol_l" in changes
            and self.sim_time <= 1e-9
            and self.status == "idle"
        ):
            chamber.initial_o2 = float(changes["initial_o2_umol_l"])
            chamber.o2 = float(changes["initial_o2_umol_l"])
            chamber.record(0.0)

    def rename_chamber(self, index: int, name: str) -> None:
        name = name.strip() or self.chambers[index].config.name
        self.chambers[index].config.name = name
        for record in self.chambers[index].records:
            record["chamber"] = name
        for event in self.events:
            if event.chamber == index + 1:
                event.chamber_name = name

    def set_speed(self, speed: float) -> None:
        self.speed = float(np_clip(speed, 0.1, 20.0))

    # ------------------------------------------------------------------
    # Componentes y eventos
    # ------------------------------------------------------------------
    def add_component(self, chamber_index: int, component_key: str, dose: float | None = None) -> Event:
        chamber = self.chambers[chamber_index]
        spec = get_component(component_key)
        chamber.add_component(spec, dose)
        event = Event(
            time=float(self.sim_time),
            chamber=chamber_index + 1,
            chamber_name=chamber.config.name,
            component_key=spec.key,
            name=spec.name,
            category=spec.category,
            dose=float(spec.default_dose if dose is None else dose),
            color=spec.color,
        )
        self.events.append(event)
        chamber.record(self.sim_time)
        return event

    # ------------------------------------------------------------------
    # Series y estadísticas
    # ------------------------------------------------------------------
    def series_df(self) -> pd.DataFrame:
        rows: list[dict] = []
        for chamber in self.chambers:
            rows.extend(chamber.records)
        if not rows:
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
        return pd.DataFrame(rows)

    def events_df(self) -> pd.DataFrame:
        if not self.events:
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
        return pd.DataFrame([asdict(event) for event in self.events])

    def chamber_events(self, chamber_index: int) -> list[Event]:
        return [e for e in self.events if e.chamber == chamber_index + 1]

    # ------------------------------------------------------------------
    # Ayudas de presentación
    # ------------------------------------------------------------------
    @property
    def status_label(self) -> str:
        return STATUS_LABELS.get(self.status, self.status.upper())

    @property
    def clock_text(self) -> str:
        total_seconds = int(round(self.sim_time * 60))
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def o2_consumed(self, chamber_index: int) -> float:
        chamber = self.chambers[chamber_index]
        return max(chamber.initial_o2 - chamber.o2, 0.0)

    def o2_consumed_pct(self, chamber_index: int) -> float:
        chamber = self.chambers[chamber_index]
        initial = max(chamber.initial_o2, 1e-9)
        return self.o2_consumed(chamber_index) / initial * 100.0

    def elapsed_since_last_event(self) -> float | None:
        if not self.events:
            return None
        return self.sim_time - self.events[-1].time


def np_clip(value: float, low: float, high: float) -> float:
    """Evita importar NumPy solo para un recorte simple."""
    return max(low, min(high, float(value)))
