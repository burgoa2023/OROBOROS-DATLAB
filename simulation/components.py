"""Catálogo de componentes experimentales.

AVISO CIENTÍFICO
----------------
Todos los parámetros de este catálogo son **valores ilustrativos** pensados
para que el simulador tenga un comportamiento cualitativamente razonable.
No proceden de un ajuste experimental validado y no deben interpretarse como
constantes bioquímicas reales. Cuando se disponga de datos de respirometría
validados, basta con sustituir los valores de ``params`` sin tocar el motor.
"""

from __future__ import annotations

from dataclasses import dataclass, field

CATEGORY_SUBSTRATES = "Sustratos respiratorios"
CATEGORY_ADP = "ADP"
CATEGORY_INHIBITORS = "Inhibidores"
CATEGORY_UNCOUPLERS = "Desacopladores"
CATEGORY_OTHER = "Otros componentes"

CATEGORIES = [
    CATEGORY_SUBSTRATES,
    CATEGORY_ADP,
    CATEGORY_INHIBITORS,
    CATEGORY_UNCOUPLERS,
    CATEGORY_OTHER,
]

CATEGORY_COLORS = {
    CATEGORY_SUBSTRATES: "#22d3ee",
    CATEGORY_ADP: "#3b82f6",
    CATEGORY_INHIBITORS: "#f59e0b",
    CATEGORY_UNCOUPLERS: "#a78bfa",
    CATEGORY_OTHER: "#94a3b8",
}

EFFECT_SUBSTRATE = "substrate"
EFFECT_ADP = "adp"
EFFECT_INHIBITOR = "inhibitor"
EFFECT_UNCOUPLER = "uncoupler"
EFFECT_BIOMASS = "biomass"
EFFECT_REOXYGENATION = "reoxygenation"


@dataclass(frozen=True)
class ComponentSpec:
    """Definición inmutable de un componente experimental."""

    key: str
    name: str
    category: str
    effect: str
    description: str
    default_dose: float = 1.0
    dose_unit: str = "u.a."
    params: dict = field(default_factory=dict)

    @property
    def color(self) -> str:
        return CATEGORY_COLORS.get(self.category, "#94a3b8")


_COMPONENTS: tuple[ComponentSpec, ...] = (
    # ------------------------------------------------------------------
    # Sustratos respiratorios
    # ------------------------------------------------------------------
    ComponentSpec(
        key="glutamate",
        name="Glutamato",
        category=CATEGORY_SUBSTRATES,
        effect=EFFECT_SUBSTRATE,
        description=(
            "Sustrato del complejo I. Aumenta el flujo respiratorio según una "
            "respuesta de saturación tipo Michaelis-Menten ilustrativa."
        ),
        params={"rmax": 1.15, "ks": 0.35, "k_use": 0.012},
    ),
    ComponentSpec(
        key="succinate",
        name="Succinato",
        category=CATEGORY_SUBSTRATES,
        effect=EFFECT_SUBSTRATE,
        description=(
            "Sustrato del complejo II. Genera un flujo respiratorio adicional "
            "con cinética de saturación configurable."
        ),
        params={"rmax": 1.35, "ks": 0.40, "k_use": 0.010},
    ),
    ComponentSpec(
        key="pyruvate",
        name="Piruvato",
        category=CATEGORY_SUBSTRATES,
        effect=EFFECT_SUBSTRATE,
        description=(
            "Sustrato glucolítico. Su efecto sobre el flujo respiratorio es "
            "modulado por los coeficientes del modelo."
        ),
        params={"rmax": 1.05, "ks": 0.30, "k_use": 0.015},
    ),
    ComponentSpec(
        key="palmitate",
        name="Palmitato",
        category=CATEGORY_SUBSTRATES,
        effect=EFFECT_SUBSTRATE,
        description=(
            "Sustrato lipídico de referencia. Respuesta más lenta y sostenida "
            "que los sustratos glucolíticos (valores ilustrativos)."
        ),
        params={"rmax": 0.95, "ks": 0.45, "k_use": 0.007},
    ),
    ComponentSpec(
        key="glucose",
        name="Glucosa",
        category=CATEGORY_SUBSTRATES,
        effect=EFFECT_SUBSTRATE,
        description=(
            "Sustrato energético general. Aporta un flujo respiratorio basal "
            "adicional al medio de la cámara."
        ),
        params={"rmax": 1.25, "ks": 0.38, "k_use": 0.013},
    ),
    # ------------------------------------------------------------------
    # ADP
    # ------------------------------------------------------------------
    ComponentSpec(
        key="adp",
        name="ADP",
        category=CATEGORY_ADP,
        effect=EFFECT_ADP,
        description=(
            "Pulso de ADP que incrementa transitoriamente el consumo de "
            "oxígeno (transición estado 4 → estado 3). El pulso decae con una "
            "cinética de primer orden configurable."
        ),
        params={"adp_gain": 0.90, "kadp": 0.40, "k_decay": 0.045},
    ),
    # ------------------------------------------------------------------
    # Inhibidores
    # ------------------------------------------------------------------
    ComponentSpec(
        key="rotenone",
        name="Rotenona",
        category=CATEGORY_INHIBITORS,
        effect=EFFECT_INHIBITOR,
        description=(
            "Inhibidor del complejo I. Reduce el flujo respiratorio mediante "
            "un factor de inhibición dependiente de su nivel activo."
        ),
        params={"strength": 0.70, "k_decay": 0.006},
    ),
    ComponentSpec(
        key="antimycin",
        name="Antimicina A",
        category=CATEGORY_INHIBITORS,
        effect=EFFECT_INHIBITOR,
        description=(
            "Inhibidor del complejo III. Su efecto se representa como una "
            "atenuación del flujo respiratorio total."
        ),
        params={"strength": 0.80, "k_decay": 0.005},
    ),
    ComponentSpec(
        key="cyanide",
        name="Cianuro",
        category=CATEGORY_INHIBITORS,
        effect=EFFECT_INHIBITOR,
        description=(
            "Inhibidor del complejo IV. En el modelo produce una inhibición "
            "fuerte y relativamente persistente del consumo de oxígeno."
        ),
        params={"strength": 0.90, "k_decay": 0.004},
    ),
    ComponentSpec(
        key="oligomycin",
        name="Oligomicina",
        category=CATEGORY_INHIBITORS,
        effect=EFFECT_INHIBITOR,
        description=(
            "Inhibidor de la ATP sintasa. Reduce el flujo respiratorio "
            "acoplado a la fosforilación (comportamiento ilustrativo)."
        ),
        params={"strength": 0.65, "k_decay": 0.004},
    ),
    # ------------------------------------------------------------------
    # Desacopladores
    # ------------------------------------------------------------------
    ComponentSpec(
        key="fccp",
        name="FCCP",
        category=CATEGORY_UNCOUPLERS,
        effect=EFFECT_UNCOUPLER,
        description=(
            "Desacoplador de la cadena respiratoria. Incrementa el flujo "
            "respiratorio de forma transitoria en el modelo."
        ),
        params={"gain": 0.90, "k_decay": 0.025},
    ),
    ComponentSpec(
        key="dnp",
        name="2,4-DNP",
        category=CATEGORY_UNCOUPLERS,
        effect=EFFECT_UNCOUPLER,
        description=(
            "Desacoplador químico clásico. Produce un incremento del flujo "
            "respiratorio con menor intensidad que FCCP en esta simulación."
        ),
        params={"gain": 0.60, "k_decay": 0.030},
    ),
    # ------------------------------------------------------------------
    # Otros
    # ------------------------------------------------------------------
    ComponentSpec(
        key="biomass",
        name="Muestra biológica",
        category=CATEGORY_OTHER,
        effect=EFFECT_BIOMASS,
        description=(
            "Añade material biológico a la cámara. En el modelo escala "
            "proporcionalmente el flujo respiratorio total."
        ),
        default_dose=1.0,
        dose_unit="u.a.",
        params={"mass_mg": 0.50},
    ),
    ComponentSpec(
        key="reoxygenation",
        name="Reoxigenación",
        category=CATEGORY_OTHER,
        effect=EFFECT_REOXYGENATION,
        description=(
            "Activa una transferencia de oxígeno hacia la cámara. Aumenta la "
            "constante de intercambio gaseoso del modelo."
        ),
        default_dose=1.0,
        dose_unit="u.a.",
        params={"leak_add": 0.0015},
    ),
)

COMPONENTS: dict[str, ComponentSpec] = {c.key: c for c in _COMPONENTS}


def get_component(key: str) -> ComponentSpec:
    """Devuelve la especificación de un componente o lanza ``KeyError``."""
    return COMPONENTS[key]


PARAM_LABELS = {
    "rmax": "Rmax (µmol·L⁻¹·min⁻¹)",
    "ks": "Ks (u.a.)",
    "k_use": "k_uso (min⁻¹)",
    "adp_gain": "Ganancia ADP",
    "kadp": "K_ADP (u.a.)",
    "k_decay": "k_decay (min⁻¹)",
    "strength": "Fuerza de inhibición",
    "gain": "Ganancia de desacoplamiento",
    "mass_mg": "Masa añadida (mg/u.a.)",
    "leak_add": "k_leak añadido (min⁻¹)",
}


def update_component_parameter(key: str, parameter: str, value: float) -> None:
    """Modifica un coeficiente del catálogo durante la sesión actual.

    El catálogo es global al proceso. Los cambios se aplican a las nuevas
    incorporaciones y a la evaluación dinámica de los componentes ya presentes.
    """
    spec = COMPONENTS[key]
    if parameter not in spec.params:
        raise KeyError(f"Parámetro desconocido: {parameter}")
    spec.params[parameter] = float(value)


def list_components(category: str | None = None) -> list[ComponentSpec]:
    """Lista los componentes del catálogo, opcionalmente filtrados."""
    if category is None:
        return list(_COMPONENTS)
    return [c for c in _COMPONENTS if c.category == category]
