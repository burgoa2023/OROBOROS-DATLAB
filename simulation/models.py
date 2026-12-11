"""Modelos matemáticos del motor de respirometría.

MODELO (ILUSTRATIVO, NO VALIDADO EXPERIMENTALMENTE)
===================================================

Variables de estado por cámara
------------------------------
- ``O2``  : concentración de oxígeno disuelto  [µmol·L⁻¹]
- ``S_i`` : nivel activo del sustrato *i*      [u.a.]
- ``A``   : nivel activo de ADP                [u.a.]
- ``I_j`` : nivel activo del inhibidor *j*     [u.a.]
- ``U_k`` : nivel activo del desacoplador *k*  [u.a.]

Ecuaciones
----------
Factor de temperatura (Q10 = 2)::

    f_T = 2 ** ((T - 25) / 10)

Saturación de oxígeno (aproximación lineal ilustrativa)::

    O2_sat(T) = 250 - 2.0 * (T - 25)      [µmol·L⁻¹]

Flujo respiratorio::

    R = (R_basal + Σ_i Rmax_i · S_i / (Ks_i + S_i))
        · f_masa · f_volumen · f_T
        · (1 + g_ADP · A / (K_ADP + A))
        · 1 / (1 + Σ_j fuerza_j · I_j)
        · (1 + Σ_k ganancia_k · U_k)
        · O2 / (O2 + K_O2)

Balance de oxígeno::

    dO2/dt = -R + k_leak · (O2_sat - O2)

Cinéticas de los componentes::

    dS_i/dt = -k_uso_i · S_i
    dA/dt   = -k_decay_ADP · A
    dI_j/dt = -k_decay_j · I_j
    dU_k/dt = -k_decay_k · U_k

donde::

    f_masa    = (masa_muestra + biomasa_añadida) / 2.0
    f_volumen = 2.0 / volumen_ml

Unidades y supuestos
--------------------
- Tiempo en **minutos**.
- El flujo respiratorio se expresa en µmol·L⁻¹·min⁻¹.
- La cámara se considera bien mezclada (concentración homogénea).
- La temperatura solo modula la velocidad mediante un factor Q10.
- La limitación por oxígeno se modela con una saturación suave (K_O2 = 5).
- Los niveles de componentes son magnitudes relativas (u.a.); no son
  concentraciones químicas reales.
- Todos los coeficientes del catálogo son ilustrativos y configurables.

Limitaciones
------------
- No se modelan explícitamente ATP, potencial de membrana ni estequiometría
  de la cadena respiratoria.
- No hay difusión espacial ni gradientes dentro de la cámara.
- Las constantes no provienen de un ajuste experimental.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from simulation.components import (
    EFFECT_ADP,
    EFFECT_BIOMASS,
    EFFECT_INHIBITOR,
    EFFECT_REOXYGENATION,
    EFFECT_SUBSTRATE,
    EFFECT_UNCOUPLER,
    get_component,
)

if TYPE_CHECKING:  # pragma: no cover
    from simulation.chamber import Chamber

Q10 = 2.0
REFERENCE_TEMPERATURE_C = 25.0
O2_SAT_REFERENCE = 250.0
O2_SAT_TEMPERATURE_COEFF = 2.0
O2_HALF_SATURATION = 5.0


def temperature_factor(temperature_c: float) -> float:
    """Factor de Arrhenius simplificado tipo Q10."""
    return Q10 ** ((temperature_c - REFERENCE_TEMPERATURE_C) / 10.0)


def oxygen_saturation(temperature_c: float) -> float:
    """Saturación de oxígeno aproximada para la temperatura dada."""
    return max(O2_SAT_REFERENCE - O2_SAT_TEMPERATURE_COEFF * (temperature_c - 25.0), 80.0)


def mass_factor(chamber: "Chamber") -> float:
    sample_mass = max(chamber.config.sample_mass_mg, 0.0) + chamber.biomass_mg
    return max(sample_mass / 2.0, 0.0)


def volume_factor(chamber: "Chamber") -> float:
    return 2.0 / max(chamber.config.volume_ml, 0.1)


def substrate_contribution(chamber: "Chamber", state: dict[str, float]) -> float:
    total = 0.0
    for key in chamber.substrates:
        level = max(state.get(f"sub:{key}", 0.0), 0.0)
        try:
            spec = get_component(key)
        except KeyError:
            continue
        rmax = float(spec.params.get("rmax", 0.0))
        ks = max(float(spec.params.get("ks", 0.3)), 1e-6)
        total += rmax * level / (ks + level)
    return total


def inhibition_factor(chamber: "Chamber", state: dict[str, float]) -> float:
    load = 0.0
    for key in chamber.inhibitors:
        level = max(state.get(f"inh:{key}", 0.0), 0.0)
        try:
            strength = float(get_component(key).params.get("strength", 0.0))
        except KeyError:
            strength = 0.0
        load += strength * level
    return 1.0 / (1.0 + load)


def uncoupling_factor(chamber: "Chamber", state: dict[str, float]) -> float:
    load = 1.0
    for key in chamber.uncouplers:
        level = max(state.get(f"unc:{key}", 0.0), 0.0)
        try:
            gain = float(get_component(key).params.get("gain", 0.0))
        except KeyError:
            gain = 0.0
        load += gain * level
    return load


def adp_factor(chamber: "Chamber", state: dict[str, float]) -> float:
    level = max(state.get("adp", 0.0), 0.0)
    try:
        spec = get_component("adp")
    except KeyError:
        return 1.0
    gain = float(spec.params.get("adp_gain", 0.9))
    kadp = max(float(spec.params.get("kadp", 0.4)), 1e-6)
    return 1.0 + gain * level / (kadp + level)


def oxygen_limitation_factor(o2: float) -> float:
    if o2 <= 0.0:
        return 0.0
    return o2 / (o2 + O2_HALF_SATURATION)


def respiration_rate(chamber: "Chamber", state: dict[str, float]) -> float:
    """Flujo respiratorio instantáneo R [µmol·L⁻¹·min⁻¹]."""
    o2 = max(state.get("o2", 0.0), 0.0)
    basal = max(chamber.config.basal_rate, 0.0)
    substrates = substrate_contribution(chamber, state)
    rate = (
        (basal + substrates)
        * mass_factor(chamber)
        * volume_factor(chamber)
        * temperature_factor(chamber.config.temperature_c)
        * adp_factor(chamber, state)
        * inhibition_factor(chamber, state)
        * uncoupling_factor(chamber, state)
        * oxygen_limitation_factor(o2)
    )
    return max(rate, 0.0)


def respiration_breakdown(chamber: "Chamber", state: dict[str, float]) -> dict[str, float]:
    """Desglose de los factores que componen el flujo respiratorio."""
    o2 = max(state.get("o2", 0.0), 0.0)
    return {
        "basal": max(chamber.config.basal_rate, 0.0),
        "substrates": substrate_contribution(chamber, state),
        "mass_factor": mass_factor(chamber),
        "volume_factor": volume_factor(chamber),
        "temperature_factor": temperature_factor(chamber.config.temperature_c),
        "adp_factor": adp_factor(chamber, state),
        "inhibition_factor": inhibition_factor(chamber, state),
        "uncoupling_factor": uncoupling_factor(chamber, state),
        "oxygen_factor": oxygen_limitation_factor(o2),
        "rate": respiration_rate(chamber, state),
        "o2_saturation": oxygen_saturation(chamber.config.temperature_c),
    }


def derivatives(chamber: "Chamber", state: dict[str, float]) -> dict[str, float]:
    """Derivadas del sistema de EDO para la cámara y el estado dados."""
    rate = respiration_rate(chamber, state)

    leak = max(chamber.config.k_leak, 0.0) + max(chamber.extra_leak, 0.0)
    csat = oxygen_saturation(chamber.config.temperature_c)

    deriv: dict[str, float] = {
        "o2": -rate + leak * (csat - state.get("o2", 0.0)),
    }

    for key in chamber.substrates:
        try:
            k_use = float(get_component(key).params.get("k_use", 0.01))
        except KeyError:
            k_use = 0.01
        deriv[f"sub:{key}"] = -k_use * state.get(f"sub:{key}", 0.0)

    try:
        k_adp = float(get_component("adp").params.get("k_decay", 0.045))
    except KeyError:
        k_adp = 0.045
    deriv["adp"] = -k_adp * state.get("adp", 0.0)

    for key in chamber.inhibitors:
        try:
            k_decay = float(get_component(key).params.get("k_decay", 0.005))
        except KeyError:
            k_decay = 0.005
        deriv[f"inh:{key}"] = -k_decay * state.get(f"inh:{key}", 0.0)

    for key in chamber.uncouplers:
        try:
            k_decay = float(get_component(key).params.get("k_decay", 0.025))
        except KeyError:
            k_decay = 0.025
        deriv[f"unc:{key}"] = -k_decay * state.get(f"unc:{key}", 0.0)

    return deriv


def effect_summary(effect: str) -> str:
    """Etiqueta legible de un tipo de efecto."""
    return {
        EFFECT_SUBSTRATE: "Sustrato respiratorio",
        EFFECT_ADP: "Pulso de ADP",
        EFFECT_INHIBITOR: "Inhibición",
        EFFECT_UNCOUPLER: "Desacoplamiento",
        EFFECT_BIOMASS: "Aporte de biomasa",
        EFFECT_REOXYGENATION: "Reoxigenación",
    }.get(effect, "Efecto configurable")
