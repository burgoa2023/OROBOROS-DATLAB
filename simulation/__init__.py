"""Motor de simulación científica de OROBOROS DATALAB."""

from simulation.chamber import Chamber, ChamberConfig
from simulation.engine import Event, SimulationEngine
from simulation.components import COMPONENTS, ComponentSpec, get_component, list_components

__all__ = [
    "Chamber",
    "ChamberConfig",
    "Event",
    "SimulationEngine",
    "COMPONENTS",
    "ComponentSpec",
    "get_component",
    "list_components",
]
