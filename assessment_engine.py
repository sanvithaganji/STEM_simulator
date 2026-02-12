from __future__ import annotations

from typing import Dict, List

from physics_schema import (
    AssessmentReport,
    ConceptCode,
    ConceptMastery,
    InteractionEvent,
    InteractionType,
)


TASK_CONCEPT_MAP: Dict[str, ConceptCode] = {
    # Physics tasks
    "top_velocity": ConceptCode.CONSTANT_ACCEL,
    "phys_max_height": ConceptCode.CONSTANT_ACCEL,
    # Math tasks
    "graph_shape_math": ConceptCode.RATE_REASONING,
    "math_double_rate": ConceptCode.RATE_REASONING,
    # Biology tasks
    "graph_shape_bio": ConceptCode.POPULATION_GROWTH,
    "bio_carrying_capacity": ConceptCode.POPULATION_GROWTH,
}


CONCEPT_LABELS: Dict[ConceptCode, str] = {
    ConceptCode.CONSTANT_ACCEL: "vertical motion & acceleration",
    ConceptCode.FREE_FALL: "free fall",
    ConceptCode.RATE_REASONING: "rate and linear graph reasoning",
    ConceptCode.GRAPH_INTERPRETATION: "graph interpretation",
    ConceptCode.POPULATION_GROWTH: "population growth & carrying capacity",
    ConceptCode.PARAM_SENSITIVITY: "what-if parameter exploration",
}


def get_concept_label(concept: ConceptCode) -> str:
    """Human-friendly name for a concept code."""
    return CONCEPT_LABELS.get(concept, concept.name)


def compute_concept_scores(
    events: List[InteractionEvent],
) -> Dict[ConceptCode, ConceptMastery]:
    """Toy scoring layer using only interaction logs.

    Heuristics (for demo):
      - Correct answers on first try → high score for related concepts.
      - Many slider tweaks before run → lower score on param sensitivity.
    """
    # Aggregate simple counters
    task_attempts: Dict[str, int] = {}
    task_correct: Dict[str, bool] = {}

    slider_moves = 0

    for e in events:
        if e.event_type == InteractionType.SLIDER_CHANGE:
            slider_moves += 1
        elif e.event_type == InteractionType.ANSWER_SUBMIT:
            task_id = e.related_task_id or "generic"
            task_attempts[task_id] = task_attempts.get(task_id, 0) + 1
            is_correct = bool(e.payload.get("correct", False))
            # Only overwrite if we have not previously marked correct
            task_correct[task_id] = task_correct.get(task_id, False) or is_correct

    # Map these generic counters to a small concept set
    concept_mastery: Dict[ConceptCode, ConceptMastery] = {}

    def add_evidence(concept: ConceptCode, score: float, msg: str):
        if concept not in concept_mastery:
            concept_mastery[concept] = ConceptMastery(concept=concept, score=score, evidence=[msg])
        else:
            # simple running average
            c = concept_mastery[concept]
            c.score = (c.score + score) / 2.0
            c.evidence.append(msg)

    # Prediction tasks → qualitative understanding per subject
    for task_id, attempts in task_attempts.items():
        correct = task_correct.get(task_id, False)
        concept = TASK_CONCEPT_MAP.get(task_id, ConceptCode.GRAPH_INTERPRETATION)
        if correct and attempts == 1:
            add_evidence(
                concept,
                0.9,
                f"Answered task {task_id} correctly on first try.",
            )
        elif correct:
            add_evidence(
                concept,
                0.7,
                f"Answered task {task_id} correctly after {attempts} attempts.",
            )
        else:
            add_evidence(
                concept,
                0.4,
                f"Did not answer task {task_id} correctly.",
            )

    # Slider moves → parameter exploration
    # Here, more deliberate parameter changes give a higher score.
    if slider_moves <= 1:
        add_evidence(
            ConceptCode.PARAM_SENSITIVITY,
            0.4,
            "Barely changed any parameters.",
        )
    elif slider_moves <= 3:
        add_evidence(
            ConceptCode.PARAM_SENSITIVITY,
            0.6,
            "Changed parameters a few times to test 'what-if' scenarios.",
        )
    else:
        add_evidence(
            ConceptCode.PARAM_SENSITIVITY,
            0.8,
            "Actively explored the effect of changing parameters using the sliders.",
        )

    return concept_mastery


def build_assessment_report(
    problem_title: str,
    events: List[InteractionEvent],
    student_name: str | None = None,
) -> AssessmentReport:
    concept_mastery = compute_concept_scores(events)

    # Very lightweight misconception heuristics
    misconceptions: List[str] = []
    const_accel = concept_mastery.get(ConceptCode.CONSTANT_ACCEL)
    if const_accel and const_accel.score < 0.6:
        misconceptions.append(
            "Possible confusion between velocity and acceleration during vertical motion.",
        )

    param_sens = concept_mastery.get(ConceptCode.PARAM_SENSITIVITY)
    if param_sens and param_sens.score < 0.6:
        misconceptions.append(
            "Relies heavily on trial-and-error when changing parameters like initial speed or gravity.",
        )

    # High-level summaries
    strong = [
        get_concept_label(c.concept)
        for c in concept_mastery.values()
        if c.score >= 0.75
    ]
    weak = [
        get_concept_label(c.concept)
        for c in concept_mastery.values()
        if c.score < 0.6
    ]

    student_summary_parts: List[str] = []
    if strong:
        student_summary_parts.append("You are strong in: " + ", ".join(strong) + ".")
    if weak:
        student_summary_parts.append("You need more practice in: " + ", ".join(weak) + ".")
    if not student_summary_parts:
        student_summary_parts.append(
            "Keep exploring the simulation and try predicting before you press play.",
        )
    student_summary = " ".join(student_summary_parts)

    teacher_summary = (
        "Concept-level mastery has been estimated from interaction logs. "
        "Use the concept scores as a quick heatmap of where students may need follow-up instruction."
    )

    return AssessmentReport(
        student_name=student_name,
        problem_title=problem_title,
        concepts=list(concept_mastery.values()),
        misconceptions=misconceptions,
        summary_for_student=student_summary,
        summary_for_teacher=teacher_summary,
    )

