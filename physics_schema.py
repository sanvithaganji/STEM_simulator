from __future__ import annotations

from enum import Enum
from typing import List, Dict, Optional, Literal

from pydantic import BaseModel, Field


class Dimension(str, Enum):
    ONE_D = "1d"
    TWO_D = "2d"


class QuantityType(str, Enum):
    SCALAR = "scalar"
    VECTOR_1D = "vector_1d"


class ConceptCode(str, Enum):
    """High-level STEM concept tags.

    Starts with physics but is extended to math/biology so that
    the assessment engine can stay subject-agnostic.
    """

    # Physics
    FREE_FALL = "C_FREE_FALL"
    CONSTANT_ACCEL = "C_CONSTANT_ACCEL"
    PROJECTILE_1D = "C_PROJECTILE_1D"
    NEWTON_2 = "C_NEWTON_2"
    ENERGY = "C_ENERGY"

    # Cross-topic representations
    GRAPH_INTERPRETATION = "C_GRAPH_INTERPRETATION"
    PARAM_SENSITIVITY = "C_PARAM_SENSITIVITY"

    # Math
    RATE_REASONING = "C_RATE_REASONING"
    LINEAR_MODELING = "C_LINEAR_MODELING"

    # Biology / population
    POPULATION_GROWTH = "C_POPULATION_GROWTH"


class MisconceptionDef(BaseModel):
    """Definition of a specific, research-backed misconception."""

    id: str
    title: str
    description: str
    related_concepts: List[ConceptCode]
    # Short teacher-facing note, e.g. "Heavier objects fall faster"
    teacher_note: Optional[str] = None


class Parameter(BaseModel):
    name: str
    symbol: str
    value: float
    unit: str
    min_value: float
    max_value: float
    step: float = 0.1


class EntityType(str, Enum):
    POINT_MASS = "point_mass"


class Entity(BaseModel):
    name: str
    label: str
    entity_type: EntityType = EntityType.POINT_MASS
    mass: Optional[float] = None
    initial_position: float = 0.0
    initial_velocity: float = 0.0


class SimulationType(str, Enum):
    VERTICAL_MOTION = "vertical_motion"
    HORIZONTAL_MOTION = "horizontal_motion"
    RATE_GRAPH = "rate_graph"
    POPULATION_GROWTH = "population_growth"


class SimulationSpec(BaseModel):
    """Structured representation produced from a word problem."""

    title: str
    original_text: str

    dimension: Dimension = Dimension.ONE_D
    simulation_type: SimulationType = SimulationType.VERTICAL_MOTION

    entities: List[Entity]
    parameters: List[Parameter]

    duration: float = Field(..., description="Total simulated time (s)")
    time_step: float = Field(0.02, description="Time resolution (s)")

    gravity_direction: Literal["up", "down"] = "down"

    concepts: List[ConceptCode] = Field(default_factory=list)


class MicroTaskType(str, Enum):
    PREDICTION = "prediction"
    ESTIMATION = "estimation"
    QUALITATIVE = "qualitative"


class MicroTask(BaseModel):
    id: str
    prompt: str
    task_type: MicroTaskType
    related_concepts: List[ConceptCode]
    correct_answer: Optional[float | str] = None
    tolerance: Optional[float] = None  # for numeric answers


class InteractionType(str, Enum):
    SLIDER_CHANGE = "slider_change"
    BUTTON_CLICK = "button_click"
    ANSWER_SUBMIT = "answer_submit"


class InteractionEvent(BaseModel):
    timestamp_ms: int
    event_type: InteractionType
    payload: Dict[str, float | str | bool]
    related_task_id: Optional[str] = None


class ConceptMastery(BaseModel):
    concept: ConceptCode
    score: float  # 0–1
    evidence: List[str] = Field(default_factory=list)


class AssessmentReport(BaseModel):
    student_name: Optional[str] = None
    problem_title: str
    concepts: List[ConceptMastery]
    misconceptions: List[str]
    summary_for_student: str
    summary_for_teacher: str


