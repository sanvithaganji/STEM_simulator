from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import numpy as np

from physics_schema import SimulationSpec


@dataclass
class Trajectory1D:
    t: np.ndarray
    y: np.ndarray
    v: np.ndarray


def simulate_vertical_motion(spec: SimulationSpec, v0: float | None = None, g: float | None = None) -> Dict[str, Trajectory1D]:
    """Simple 1D constant-acceleration solver for vertical motion.

    Coordinates:
      - y = 0 at launch point
      - positive y is "up"
      - gravity is applied with negative sign (downwards)
    """
    if not spec.entities:
        raise ValueError("SimulationSpec.entities is empty")

    entity = spec.entities[0]

    if v0 is None:
        v0_val = entity.initial_velocity
    else:
        v0_val = float(v0)

    if g is None:
        # default: pick gravity parameter from spec or 9.8
        g_param = next((p for p in spec.parameters if p.symbol == "g"), None)
        g_val = g_param.value if g_param is not None else 9.8
    else:
        g_val = float(g)

    # time array
    t = np.arange(0, spec.duration, spec.time_step, dtype=float)

    # acceleration is constant and downward
    a = -g_val

    # kinematics
    y = entity.initial_position + v0_val * t + 0.5 * a * t**2
    v = v0_val + a * t

    # stop when object hits ground (first time y<=0 after t>0)
    hits = np.where((t > 0) & (y <= 0))[0]
    if len(hits) > 0:
        idx = hits[0]
        t = t[: idx + 1]
        y = y[: idx + 1]
        v = v[: idx + 1]

    return {entity.name: Trajectory1D(t=t, y=y, v=v)}


def simulate_vertical_motion_misconception(
    spec: SimulationSpec,
    v0: float,
    g: float,
    model_id: str,
) -> Dict[str, Trajectory1D]:
    """Misconception-based variants of the vertical motion model.

    Currently implemented examples:
      - "no_gravity": student believes constant upward speed (no deceleration).
    """
    if not spec.entities:
        raise ValueError("SimulationSpec.entities is empty")

    entity = spec.entities[0]

    # include endpoint for nicer time axis (e.g. exactly 10 units)
    t = np.arange(0, spec.duration + spec.time_step * 0.5, spec.time_step, dtype=float)

    if model_id == "no_gravity":
        # Student thinks velocity remains constant upward: y = v0 * t
        a = 0.0
        y = entity.initial_position + v0 * t
        v = np.full_like(t, v0, dtype=float)
    else:
        # Fallback to correct model
        return simulate_vertical_motion(spec, v0=v0, g=g)

    return {entity.name: Trajectory1D(t=t, y=y, v=v)}


def simulate_rate_graph(
    spec: SimulationSpec,
    rate: float,
    y0: float,
) -> Dict[str, Trajectory1D]:
    """Simple linear rate model: y(t) = y0 + rate * t."""
    if not spec.entities:
        raise ValueError("SimulationSpec.entities is empty")

    entity = spec.entities[0]
    # include endpoint for nicer time axis (e.g. exactly 10 years)
    t = np.arange(0, spec.duration + spec.time_step * 0.5, spec.time_step, dtype=float)
    y = y0 + rate * t
    v = np.full_like(t, rate, dtype=float)  # here v represents rate (slope)
    return {entity.name: Trajectory1D(t=t, y=y, v=v)}


def simulate_rate_graph_misconception(
    spec: SimulationSpec,
    rate: float,
    y0: float,
    model_id: str,
) -> Dict[str, Trajectory1D]:
    """Misconception model for rate/graph problems.

    Example:
      - "wrong_rate": student misreads rate as half the true value.
    """
    if model_id == "wrong_rate":
        wrong_rate = 0.5 * rate
        return simulate_rate_graph(spec, rate=wrong_rate, y0=y0)
    return simulate_rate_graph(spec, rate=rate, y0=y0)


def simulate_population_growth(
    spec: SimulationSpec,
    r: float,
    K: float,
    N0: float,
) -> Dict[str, Trajectory1D]:
    """Logistic population growth model."""
    if not spec.entities:
        raise ValueError("SimulationSpec.entities is empty")

    entity = spec.entities[0]
    t = np.arange(0, spec.duration, spec.time_step, dtype=float)
    # Logistic: N(t) = K / (1 + ((K-N0)/N0) * exp(-r t))
    if N0 <= 0:
        N0 = 1.0
    A = (K - N0) / N0
    N = K / (1.0 + A * np.exp(-r * t))

    # Approximate "velocity" as dN/dt for consistency of interface
    dNdt = np.gradient(N, t)
    return {entity.name: Trajectory1D(t=t, y=N, v=dNdt)}


def simulate_population_growth_misconception(
    spec: SimulationSpec,
    r: float,
    K: float,
    N0: float,
    model_id: str,
) -> Dict[str, Trajectory1D]:
    """Misconception: treats population growth as purely linear."""
    if not spec.entities:
        raise ValueError("SimulationSpec.entities is empty")

    entity = spec.entities[0]
    t = np.arange(0, spec.duration, spec.time_step, dtype=float)
    N = N0 + r * t  # ignores carrying capacity
    dNdt = np.full_like(t, r, dtype=float)
    return {entity.name: Trajectory1D(t=t, y=N, v=dNdt)}

