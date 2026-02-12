from __future__ import annotations

import re
from typing import List

from physics_schema import (
    SimulationSpec,
    Entity,
    EntityType,
    Parameter,
    ConceptCode,
    Dimension,
    SimulationType,
)


def _extract_initial_speed(text: str) -> float:
    """Very small rule-based extractor for typical textbook phrasing."""
    # Look for patterns like "10 m/s", "10m/s", "10 m s^-1"
    matches = re.findall(r"(\d+(\.\d+)?)\s*m/?s", text)
    if matches:
        return float(matches[0][0])
    # Fallback: look for "speed of 10" or "velocity of 10"
    matches = re.findall(r"(?:speed|velocity)\s+of\s+(\d+(\.\d+)?)", text)
    if matches:
        return float(matches[0][0])
    return 10.0  # safe default for demo


def _detect_upwards(text: str) -> bool:
    text = text.lower()
    return "upward" in text or "upwards" in text or "straight up" in text


def _default_gravity(text: str) -> float:
    # Try to find "g = 9.8" style
    matches = re.findall(r"(\d+(\.\d+)?)\s*m/s\^?2", text)
    if matches:
        return float(matches[0][0])
    return 9.8


def parse_word_problem(text: str) -> SimulationSpec:
    """Convert a physics word problem into a structured 1D motion spec.

    This is deliberately conservative and tuned for problems like:
    "A ball is thrown straight up with a speed of 10 m/s ..."
    """
    clean = " ".join(text.split())
    v0 = _extract_initial_speed(clean)
    upward = _detect_upwards(clean)
    g = _default_gravity(clean)

    entity = Entity(
        name="ball",
        label="Ball",
        entity_type=EntityType.POINT_MASS,
        mass=1.0,
        initial_position=0.0,
        initial_velocity=v0 * (1.0 if upward else -1.0),
    )

    # Rough heuristic for total duration: time to go up and come back
    t_up = abs(entity.initial_velocity) / g
    duration = 2.2 * t_up  # leave some margin

    parameters: List[Parameter] = [
        Parameter(
            name="initial_speed",
            symbol="v0",
            value=abs(entity.initial_velocity),
            unit="m/s",
            min_value=0.0,
            max_value=max(2 * abs(entity.initial_velocity), 30.0),
            step=0.5,
        ),
        Parameter(
            name="gravity",
            symbol="g",
            value=g,
            unit="m/s^2",
            min_value=1.0,
            max_value=20.0,
            step=0.1,
        ),
    ]

    concepts = [
        ConceptCode.FREE_FALL,
        ConceptCode.CONSTANT_ACCEL,
        ConceptCode.GRAPH_INTERPRETATION,
        ConceptCode.PARAM_SENSITIVITY,
    ]

    spec = SimulationSpec(
        title="Vertical motion – auto‑parsed",
        original_text=text,
        dimension=Dimension.ONE_D,
        simulation_type=SimulationType.VERTICAL_MOTION,
        entities=[entity],
        parameters=parameters,
        duration=duration,
        time_step=0.02,
        gravity_direction="down",
        concepts=concepts,
    )
    return spec

