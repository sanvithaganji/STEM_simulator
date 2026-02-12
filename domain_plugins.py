from __future__ import annotations

from dataclasses import dataclass
from typing import List, Protocol

from physics_schema import (
    MisconceptionDef,
    SimulationSpec,
    ConceptCode,
    SimulationType,
    Entity,
    EntityType,
    Parameter,
    Dimension,
)
from problem_parser import parse_word_problem


class DomainPlugin(Protocol):
    id: str
    subjects: List[str]
    boards: List[str]

    def parse(self, text: str) -> SimulationSpec: ...

    def misconceptions(self) -> List[MisconceptionDef]: ...


@dataclass
class PhysicsKinematicsPlugin:
    """Domain plugin for 1D vertical motion in school physics."""

    id: str = "physics_kinematics_vertical"
    subjects: List[str] = None
    boards: List[str] = None

    def __post_init__(self) -> None:
        if self.subjects is None:
            self.subjects = ["physics"]
        if self.boards is None:
            # Extendable – start with common Indian boards
            self.boards = ["CBSE", "ICSE", "STATE"]

    def parse(self, text: str) -> SimulationSpec:
        return parse_word_problem(text)

    def misconceptions(self) -> List[MisconceptionDef]:
        return [
            MisconceptionDef(
                id="no_gravity",
                title="Thinks velocity stays constant on the way up",
                description=(
                    "Student believes that once thrown upwards, the ball keeps moving up "
                    "with the same speed instead of slowing down under gravity."
                ),
                related_concepts=[ConceptCode.CONSTANT_ACCEL, ConceptCode.FREE_FALL],
                teacher_note="Common confusion between constant velocity and constant acceleration.",
            )
        ]


@dataclass
class MathRateGraphPlugin:
    """Domain plugin for simple rate/graph word problems in maths."""

    id: str = "math_rate_graph"
    subjects: List[str] = None
    boards: List[str] = None

    def __post_init__(self) -> None:
        if self.subjects is None:
            self.subjects = ["math"]
        if self.boards is None:
            self.boards = ["CBSE", "ICSE", "STATE"]

    def parse(self, text: str) -> SimulationSpec:
        # Very small heuristic parser:
        # - look for "X per Y" patterns like "5 km per hour"
        # - look for "over 10 hours/days/years" to set duration
        import re

        clean = " ".join(text.split())
        rate_match = re.search(r"(\d+(\.\d+)?)\s*(?:per|/)\s*(hour|hr|day|minute|min)", clean, re.IGNORECASE)
        if rate_match:
            rate = float(rate_match.group(1))
        else:
            rate = 5.0

        init_match = re.search(r"start(?:s|ed)? with (\d+(\.\d+)?)", clean, re.IGNORECASE)
        if init_match:
            y0 = float(init_match.group(1))
        else:
            y0 = 0.0

        # Duration: try to read "over N hours/days/years"
        dur_match = re.search(
            r"over\s+(\d+(\.\d+)?)\s*(hour|hours|hr|day|days|year|years)",
            clean,
            re.IGNORECASE,
        )
        if dur_match:
            duration = float(dur_match.group(1))
        else:
            duration = 10.0

        entity = Entity(
            name="quantity",
            label="Quantity",
            entity_type=EntityType.POINT_MASS,
            initial_position=y0,
            initial_velocity=rate,
        )

        params = [
            Parameter(
                name="initial_value",
                symbol="y0",
                value=y0,
                unit="units",
                min_value=0.0,
                max_value=max(y0 * 2, 50.0),
                step=1.0,
            ),
            Parameter(
                name="rate",
                symbol="r",
                value=rate,
                unit="units/time",
                min_value=0.5,
                max_value=max(rate * 2, 20.0),
                step=0.5,
            ),
        ]

        return SimulationSpec(
            title="Rate vs time – auto-parsed",
            original_text=text,
            dimension=Dimension.ONE_D,
            simulation_type=SimulationType.RATE_GRAPH,
            entities=[entity],
            parameters=params,
            duration=duration,
            time_step=0.1,
            gravity_direction="down",
            concepts=[ConceptCode.RATE_REASONING, ConceptCode.GRAPH_INTERPRETATION],
        )

    def misconceptions(self) -> List[MisconceptionDef]:
        return [
            MisconceptionDef(
                id="wrong_rate",
                title="Misreads the rate from the context",
                description="Student underestimates or overestimates the rate, leading to an incorrect slope.",
                related_concepts=[ConceptCode.RATE_REASONING, ConceptCode.LINEAR_MODELING],
                teacher_note="Check whether they understand 'per hour' / 'per day' as a rate.",
            )
        ]


@dataclass
class BioPopulationPlugin:
    """Domain plugin for simple population growth problems in biology."""

    id: str = "bio_population_growth"
    subjects: List[str] = None
    boards: List[str] = None

    def __post_init__(self) -> None:
        if self.subjects is None:
            self.subjects = ["biology"]
        if self.boards is None:
            self.boards = ["CBSE", "ICSE", "STATE"]

    def parse(self, text: str) -> SimulationSpec:
        import re

        clean = " ".join(text.split())
        N0_match = re.search(r"(\d+(\.\d+)?)\s*(?:organisms|bacteria|animals|people)", clean, re.IGNORECASE)
        if N0_match:
            N0 = float(N0_match.group(1))
        else:
            N0 = 100.0

        r_match = re.search(r"(\d+(\.\d+)?)\s*%\s*(?:per|/)\s*(year|day|hour)", clean, re.IGNORECASE)
        if r_match:
            r = float(r_match.group(1)) / 100.0
        else:
            r = 0.2

        K = max(5 * N0, 1000.0)

        # Duration: look for "over N years" in the text
        dur_match = re.search(
            r"over\s+(\d+(\.\d+)?)\s*(year|years)",
            clean,
            re.IGNORECASE,
        )
        if dur_match:
            duration = float(dur_match.group(1))
        else:
            duration = 10.0

        entity = Entity(
            name="population",
            label="Population",
            entity_type=EntityType.POINT_MASS,
            initial_position=N0,
            initial_velocity=r,
        )

        params = [
            Parameter(
                name="initial_population",
                symbol="N0",
                value=N0,
                unit="individuals",
                min_value=10.0,
                max_value=max(2 * N0, 500.0),
                step=10.0,
            ),
            Parameter(
                name="growth_rate",
                symbol="r",
                value=r,
                unit="1/time",
                min_value=0.05,
                max_value=1.0,
                step=0.05,
            ),
            Parameter(
                name="carrying_capacity",
                symbol="K",
                value=K,
                unit="individuals",
                min_value=max(2 * N0, 200.0),
                max_value=max(10 * N0, 5000.0),
                step=50.0,
            ),
        ]

        return SimulationSpec(
            title="Population growth – auto-parsed",
            original_text=text,
            dimension=Dimension.ONE_D,
            simulation_type=SimulationType.POPULATION_GROWTH,
            entities=[entity],
            parameters=params,
            duration=duration,
            time_step=0.2,
            gravity_direction="down",
            concepts=[ConceptCode.POPULATION_GROWTH, ConceptCode.GRAPH_INTERPRETATION],
        )

    def misconceptions(self) -> List[MisconceptionDef]:
        return [
            MisconceptionDef(
                id="linear_growth",
                title="Thinks population grows linearly without limit",
                description="Student assumes population increases by a fixed amount each step instead of slowing as it approaches carrying capacity.",
                related_concepts=[ConceptCode.POPULATION_GROWTH],
                teacher_note="Highlight that growth slows near carrying capacity, forming an S-shaped curve.",
            )
        ]


def route_problem(text: str) -> DomainPlugin:
    """Very small heuristic router from raw text to a domain plugin."""
    t = text.lower()

    # Physics-like keywords
    if any(k in t for k in ["velocity", "speed", "force", "mass", "ball", "projectile", "throw", "gravity"]):
        return PhysicsKinematicsPlugin()

    # Math rate/graph keywords
    if any(k in t for k in ["per hour", "per day", "per minute", "graph", "line graph", "rate", "slope"]):
        return MathRateGraphPlugin()

    # Biology population/growth
    if any(k in t for k in ["population", "bacteria", "organisms", "carrying capacity", "ecosystem"]):
        return BioPopulationPlugin()

    # Fallback: physics plugin
    return PhysicsKinematicsPlugin()

