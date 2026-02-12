from __future__ import annotations

from typing import List
import time
import random

import plotly.graph_objects as go
import streamlit as st

from assessment_engine import build_assessment_report, get_concept_label
from physics_schema import (
    InteractionEvent,
    InteractionType,
    SimulationType,
)
from domain_plugins import (
    route_problem,
    PhysicsKinematicsPlugin,
    MathRateGraphPlugin,
    BioPopulationPlugin,
)
from simulation_engine import (
    simulate_vertical_motion,
    simulate_vertical_motion_misconception,
    simulate_rate_graph,
    simulate_rate_graph_misconception,
    simulate_population_growth,
    simulate_population_growth_misconception,
)


st.set_page_config(
    page_title="STEM Visualiser – Word Problem to Simulation + Assessment",
    layout="wide",
)

st.title("Word Problem ➜ Interactive STEM Simulation ➜ Instant Skills Report")
st.caption(
    "Paste a STEM word problem (physics, math rate/graph, or population growth). "
    "The system will auto‑parse it, build a simulation, and infer your conceptual understanding from how you interact."
)


def get_interaction_buffer() -> List[InteractionEvent]:
    if "events" not in st.session_state:
        st.session_state["events"] = []
    return st.session_state["events"]


with st.sidebar:
    st.subheader("About this demo")
    st.markdown(
        "- **Step 1**: Enter a STEM word problem (e.g. ball thrown up, tank filling, population growth).\n"
        "- **Step 2**: Adjust sliders, make predictions, then run the simulation.\n"
        "- **Step 3**: Click **Generate Skills Report** to see concept‑wise feedback.\n"
        "- **Extra**: Flag tricky questions with notes and review them later."
    )
    view_mode = st.radio(
        "View",
        options=["Simulation", "Flagged questions"],
        index=0,
    )


if "flags" not in st.session_state:
    st.session_state["flags"] = []

# If user is on the flagged-questions view, show that and exit early (no problem input UI)
if view_mode == "Flagged questions":
    st.subheader("Flagged questions and notes")
    flags = st.session_state["flags"]
    if not flags:
        st.write("No questions have been flagged yet.")
    else:
        for i, item in enumerate(flags, start=1):
            st.markdown(f"**{i}. Subject:** {item['subject']}  |  **Title:** {item['title']}")
            st.write(f"**Problem:** {item['text']}")
            if item["note"]:
                st.write(f"**Note:** {item['note']}")
            st.write("---")
    st.stop()

# Simulation view: problem input + subject selection
problem_text = st.text_area(
    "Enter a STEM word problem",
    value="",
    height=120,
)

subject_choice = st.selectbox(
    "Select subject (for this word problem)",
    options=["Auto-detect", "Physics", "Math", "Biology"],
    index=0,
)

col_btn_gen, col_btn_clear = st.columns([3, 1])
with col_btn_gen:
    generate = st.button("Generate Simulation", type="primary")
with col_btn_clear:
    if st.button("Clear interactions"):
        st.session_state["events"] = []
        st.experimental_rerun()

if "last_problem_text" not in st.session_state:
    st.session_state["last_problem_text"] = problem_text
if "last_subject_choice" not in st.session_state:
    st.session_state["last_subject_choice"] = subject_choice

spec = st.session_state.get("spec")

# Parse / re-parse spec as needed
if (
    generate
    or problem_text != st.session_state["last_problem_text"]
    or subject_choice != st.session_state["last_subject_choice"]
):
    if not problem_text.strip():
        spec = None
    else:
        # Choose plugin based on explicit subject choice first
        if subject_choice == "Physics":
            plugin = PhysicsKinematicsPlugin()
        elif subject_choice == "Math":
            plugin = MathRateGraphPlugin()
        elif subject_choice == "Biology":
            plugin = BioPopulationPlugin()
        else:
            plugin = route_problem(problem_text)

        spec = plugin.parse(problem_text)
        st.session_state["spec"] = spec
    st.session_state["run_requested"] = False
    st.session_state["last_problem_text"] = problem_text
    st.session_state["last_subject_choice"] = subject_choice

if not spec:
    st.info("Enter a word problem, choose the subject, and click **Generate Simulation** to begin.")
    st.stop()

st.subheader("1. Parsed Scenario")
st.write(f"**Detected setup**: {spec.title}")
st.write(spec.original_text)

left, right = st.columns([1, 2])

with left:
    st.markdown("**Adjust parameters (what‑if exploration)**")

    if spec.simulation_type == SimulationType.VERTICAL_MOTION:
        v0_param = next(p for p in spec.parameters if p.symbol == "v0")
        g_param = next(p for p in spec.parameters if p.symbol == "g")

        v0 = st.slider(
            "Initial speed (m/s)",
            min_value=float(v0_param.min_value),
            max_value=float(v0_param.max_value),
            value=float(v0_param.value),
            step=float(v0_param.step),
            key="v0_slider",
        )
        g = st.slider(
            "Gravity g (m/s²)",
            min_value=float(g_param.min_value),
            max_value=float(g_param.max_value),
            value=float(g_param.value),
            step=float(g_param.step),
            key="g_slider",
        )
        slider_payload = {"v0": v0, "g": g}

    elif spec.simulation_type == SimulationType.RATE_GRAPH:
        y0_param = next(p for p in spec.parameters if p.symbol == "y0")
        r_param = next(p for p in spec.parameters if p.symbol == "r")

        y0 = st.slider(
            "Initial quantity",
            min_value=float(y0_param.min_value),
            max_value=float(y0_param.max_value),
            value=float(y0_param.value),
            step=float(y0_param.step),
            key="y0_slider",
        )
        rate = st.slider(
            "Rate per time unit",
            min_value=float(r_param.min_value),
            max_value=float(r_param.max_value),
            value=float(r_param.value),
            step=float(r_param.step),
            key="rate_slider",
        )
        slider_payload = {"y0": y0, "rate": rate}

    elif spec.simulation_type == SimulationType.POPULATION_GROWTH:
        N0_param = next(p for p in spec.parameters if p.symbol == "N0")
        r_param = next(p for p in spec.parameters if p.symbol == "r")
        K_param = next(p for p in spec.parameters if p.symbol == "K")

        N0 = st.slider(
            "Initial population N₀",
            min_value=float(N0_param.min_value),
            max_value=float(N0_param.max_value),
            value=float(N0_param.value),
            step=float(N0_param.step),
            key="N0_slider",
        )
        r = st.slider(
            "Growth rate r",
            min_value=float(r_param.min_value),
            max_value=float(r_param.max_value),
            value=float(r_param.value),
            step=float(r_param.step),
            key="r_slider",
        )
        K = st.slider(
            "Carrying capacity K",
            min_value=float(K_param.min_value),
            max_value=float(K_param.max_value),
            value=float(K_param.value),
            step=float(K_param.step),
            key="K_slider",
        )
        slider_payload = {"N0": N0, "r": r, "K": K}

    else:
        slider_payload = {}

    # Log slider changes lightly (only when user presses a button to run)
    if st.button("Run simulation ▶️"):
        events = get_interaction_buffer()
        events.append(
            InteractionEvent(
                timestamp_ms=0,
                event_type=InteractionType.SLIDER_CHANGE,
                payload=slider_payload,
            )
        )
        st.session_state["run_requested"] = True

with right:
    st.markdown("**Prediction before you press play**")

    if spec.simulation_type == SimulationType.VERTICAL_MOTION:
        question = "At the top of the motion, what is the velocity of the ball?"
        options = [
            "Still positive (upwards)",
            "Exactly zero",
            "Negative (downwards)",
        ]
        correct_option = "Exactly zero"
        task_id = "top_velocity"
    elif spec.simulation_type == SimulationType.RATE_GRAPH:
        question = "How do you think the graph of the quantity over time will look?"
        options = [
            "Straight line",
            "Curving upwards (getting steeper)",
            "Curving then flattening out",
        ]
        correct_option = "Straight line"
        task_id = "graph_shape_math"
    elif spec.simulation_type == SimulationType.POPULATION_GROWTH:
        question = "How do you think the population vs time graph will look?"
        options = [
            "Straight line",
            "Curving upwards (getting steeper)",
            "Curving then flattening out (S-shape)",
        ]
        correct_option = "Curving then flattening out (S-shape)"
        task_id = "graph_shape_bio"
    else:
        question = "How do you think the graph of the quantity over time will look?"
        options = [
            "Straight line",
            "Curving upwards (getting steeper)",
            "Curving then flattening out",
        ]
        correct_option = "Straight line"
        task_id = "graph_shape_generic"

    pred_option = st.radio(
        question,
        options=options,
        index=0,
    )

    submitted = st.button("Submit prediction")
    if submitted:
        correct = pred_option == correct_option
        events = get_interaction_buffer()
        events.append(
            InteractionEvent(
                timestamp_ms=0,
                event_type=InteractionType.ANSWER_SUBMIT,
                related_task_id=task_id,
                payload={"answer": pred_option, "correct": correct},
            )
        )
        if correct:
            st.success("Nice prediction!")
        else:
            st.warning("Interesting guess—run the simulation to compare with the actual behaviour.")

    # Additional subject-specific micro-questions
    if spec.simulation_type == SimulationType.VERTICAL_MOTION:
        q2 = st.radio(
            "If we increase the initial speed, what happens to the maximum height (ignoring air resistance)?",
            options=[
                "It stays the same",
                "It increases",
                "It decreases",
            ],
            index=1,
            key="phys_q2",
        )
        if st.button("Submit physics follow-up", key="phys_q2_btn"):
            correct = q2 == "It increases"
            events = get_interaction_buffer()
            events.append(
                InteractionEvent(
                    timestamp_ms=0,
                    event_type=InteractionType.ANSWER_SUBMIT,
                    related_task_id="phys_max_height",
                    payload={"answer": q2, "correct": correct},
                )
            )
            if correct:
                st.success("Correct – larger initial speed gives a higher maximum height.")
            else:
                st.warning("Not quite – try comparing the simulations with different initial speeds.")

    elif spec.simulation_type == SimulationType.RATE_GRAPH:
        q2 = st.radio(
            "If we double the filling rate, after the same time the amount of water will be:",
            options=[
                "Less than before",
                "The same as before",
                "Exactly double",
                "More than double",
            ],
            index=2,
            key="math_q2",
        )
        if st.button("Submit math follow-up", key="math_q2_btn"):
            correct = q2 == "Exactly double"
            events = get_interaction_buffer()
            events.append(
                InteractionEvent(
                    timestamp_ms=0,
                    event_type=InteractionType.ANSWER_SUBMIT,
                    related_task_id="math_double_rate",
                    payload={"answer": q2, "correct": correct},
                )
            )
            if correct:
                st.success("Correct – with double rate, the amount after the same time doubles.")
            else:
                st.warning("Check how the line changes when you double the rate in the sliders.")

    elif spec.simulation_type == SimulationType.POPULATION_GROWTH:
        q2 = st.radio(
            "As the population gets close to the carrying capacity, the growth rate:",
            options=[
                "Stays the same",
                "Gets faster and faster",
                "Slows down",
            ],
            index=2,
            key="bio_q2",
        )
        if st.button("Submit biology follow-up", key="bio_q2_btn"):
            correct = q2 == "Slows down"
            events = get_interaction_buffer()
            events.append(
                InteractionEvent(
                    timestamp_ms=0,
                    event_type=InteractionType.ANSWER_SUBMIT,
                    related_task_id="bio_carrying_capacity",
                    payload={"answer": q2, "correct": correct},
                )
            )
            if correct:
                st.success("Correct – growth slows as it nears carrying capacity.")
            else:
                st.warning("Compare the correct and misconception models as the population gets large.")

st.subheader("2. Interactive Visualisation (Correct vs Misconception)")

if st.session_state.get("run_requested"):
    entity_name = spec.entities[0].name

    if spec.simulation_type == SimulationType.VERTICAL_MOTION:
        trajs_correct = simulate_vertical_motion(spec, v0=slider_payload["v0"], g=slider_payload["g"])
        trajs_mis = simulate_vertical_motion_misconception(
            spec,
            v0=slider_payload["v0"],
            g=slider_payload["g"],
            model_id="no_gravity",
        )
        y_axis_title = "Height (m)"
        mis_label = "Misconception: constant velocity up"

    elif spec.simulation_type == SimulationType.RATE_GRAPH:
        trajs_correct = simulate_rate_graph(
            spec,
            rate=slider_payload["rate"],
            y0=slider_payload["y0"],
        )
        trajs_mis = simulate_rate_graph_misconception(
            spec,
            rate=slider_payload["rate"],
            y0=slider_payload["y0"],
            model_id="wrong_rate",
        )
        y_axis_title = "Quantity"
        mis_label = "Misconception: wrong rate"

    elif spec.simulation_type == SimulationType.POPULATION_GROWTH:
        trajs_correct = simulate_population_growth(
            spec,
            r=slider_payload["r"],
            K=slider_payload["K"],
            N0=slider_payload["N0"],
        )
        trajs_mis = simulate_population_growth_misconception(
            spec,
            r=slider_payload["r"],
            K=slider_payload["K"],
            N0=slider_payload["N0"],
            model_id="linear_growth",
        )
        y_axis_title = "Population"
        mis_label = "Misconception: linear growth"

    else:
        trajs_correct = {}
        trajs_mis = {}
        y_axis_title = "Value"
        mis_label = "Misconception model"

    if trajs_correct:
        traj_correct = trajs_correct[entity_name]
        traj_mis = trajs_mis[entity_name]

        # Choose time axis label based on scenario
        if spec.simulation_type == SimulationType.VERTICAL_MOTION:
            x_axis_title = "Time (s)"
        elif spec.simulation_type == SimulationType.RATE_GRAPH:
            x_axis_title = "Time (hours)"
        elif spec.simulation_type == SimulationType.POPULATION_GROWTH:
            x_axis_title = "Time (years)"
        else:
            x_axis_title = "Time"

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=traj_correct.t,
                y=traj_correct.y,
                mode="lines",
                name="Correct model",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=traj_mis.t,
                y=traj_mis.y,
                mode="lines",
                name=mis_label,
                line=dict(dash="dash"),
            )
        )
        fig.update_layout(
            xaxis_title=x_axis_title,
            yaxis_title=y_axis_title,
            height=400,
            legend_title="Models",
        )

        st.plotly_chart(fig, use_container_width=True)

        # Explain what the misconception curve means for this subject
        with st.expander("Why is there a dashed (misconception) curve?", expanded=True):
            if spec.simulation_type == SimulationType.VERTICAL_MOTION:
                st.markdown(
                    "- **Physics misconception:** assumes the ball keeps moving upward with almost "
                    "constant speed after it leaves the hand, instead of slowing down under gravity."
                )
                st.markdown(
                    "  - In the dashed curve, height keeps increasing nearly linearly.\n"
                    "  - In the solid correct curve, height vs time is curved and the slope "
                    "(velocity) decreases to 0 at the top."
                )
            elif spec.simulation_type == SimulationType.RATE_GRAPH:
                st.markdown(
                    "- **Math misconception:** misreads the rate from the problem (for example, "
                    "thinking 5 liters per hour is smaller), so the graph's slope is too small."
                )
                st.markdown(
                    "  - Dashed line: reaches a smaller value at the same time because it uses the "
                    "wrong rate.\n"
                    "  - Solid line: uses the correct rate from the word problem."
                )
            elif spec.simulation_type == SimulationType.POPULATION_GROWTH:
                st.markdown(
                    "- **Biology misconception:** treats population growth as a simple straight line "
                    "that never slows, even near the carrying capacity."
                )
                st.markdown(
                    "  - Dashed curve: keeps increasing roughly linearly and may overshoot the "
                    "carrying capacity.\n"
                    "  - Solid curve: logistic S-shape that flattens as it approaches the maximum "
                    "population the environment can support."
                )

        # Time slider for frame-by-frame view + play/pause controls
        if "time_value" not in st.session_state:
            st.session_state["time_value"] = float(traj_correct.t[0])
        if "playing" not in st.session_state:
            st.session_state["playing"] = False

        dt = float(traj_correct.t[1] - traj_correct.t[0]) if len(traj_correct.t) > 1 else 1.0

        time_val = st.slider(
            "Scrub through time",
            min_value=float(traj_correct.t[0]),
            max_value=float(traj_correct.t[-1]),
            value=st.session_state["time_value"],
            step=dt,
            key="frame_slider",
        )
        # Map time to nearest index
        t_idx = int(round((time_val - traj_correct.t[0]) / dt))
        t_idx = max(0, min(t_idx, len(traj_correct.t) - 1))
        st.session_state["time_value"] = float(traj_correct.t[t_idx])

        play_col, pause_col = st.columns(2)
        with play_col:
            if st.button("▶ Play"):
                st.session_state["playing"] = True
        with pause_col:
            if st.button("⏸ Pause"):
                st.session_state["playing"] = False

        if st.session_state["playing"]:
            current_idx = int(round((st.session_state["time_value"] - traj_correct.t[0]) / dt))
            if current_idx < len(traj_correct.t) - 1:
                next_idx = current_idx + 1
                st.session_state["time_value"] = float(traj_correct.t[next_idx])
                time.sleep(0.08)
                # Streamlit 1.40+ uses st.rerun; experimental_rerun is deprecated/removed
                try:
                    st.rerun()
                except AttributeError:
                    # Fallback for older versions
                    st.experimental_rerun()
            else:
                st.session_state["playing"] = False
        # Generic numeric readout with correct time units
        if spec.simulation_type == SimulationType.VERTICAL_MOTION:
            time_unit = "s"
        elif spec.simulation_type == SimulationType.RATE_GRAPH:
            time_unit = "hours"
        elif spec.simulation_type == SimulationType.POPULATION_GROWTH:
            time_unit = "years"
        else:
            time_unit = "time units"

        st.write(
            f"Correct model → t = {traj_correct.t[t_idx]:.2f} {time_unit}, "
            f"value = {traj_correct.y[t_idx]:.2f}, "
            f"rate/velocity = {traj_correct.v[t_idx]:.2f}."
        )
        st.write(
            f"Misconception model → t = {traj_mis.t[t_idx]:.2f} {time_unit}, "
            f"value = {traj_mis.y[t_idx]:.2f}, "
            f"rate/velocity = {traj_mis.v[t_idx]:.2f}."
        )

        # Scene-style visualisation using simple characters / objects
        st.markdown("**Scene visualisation of the situation**")

        if spec.simulation_type == SimulationType.VERTICAL_MOTION:
            # Physics: boy throwing a ball upwards
            y_corr = traj_correct.y[t_idx]
            y_mis = traj_mis.y[t_idx]

            # Compute max height from correct trajectory
            max_idx = int(traj_correct.y.argmax())
            max_h = float(traj_correct.y[max_idx])
            max_t = float(traj_correct.t[max_idx])

            y_min = min(0.0, y_corr, y_mis) - abs(max(y_corr, y_mis, 1.0)) * 0.1
            y_max = max(max_h, y_corr, y_mis, 0.0) + abs(max(max_h, 1.0)) * 0.1

            scene_fig = go.Figure()

            # Ground
            scene_fig.add_shape(
                type="line",
                x0=-1,
                x1=1,
                y0=0,
                y1=0,
                line=dict(color="black", width=2),
            )

            # Boy at the left on the ground
            scene_fig.add_trace(
                go.Scatter(
                    x=[-0.8],
                    y=[0],
                    mode="markers+text",
                    marker=dict(size=20, color="#8c564b"),
                    text=["Boy"],
                    textposition="top center",
                    name="Boy",
                )
            )

            # Correct ball position
            scene_fig.add_trace(
                go.Scatter(
                    x=[-0.2],
                    y=[y_corr],
                    mode="markers+text",
                    marker=dict(size=18, color="#1f77b4"),
                    text=["Ball"],
                    textposition="top center",
                    name="Ball (correct)",
                )
            )

            # Misconception ball position
            scene_fig.add_trace(
                go.Scatter(
                    x=[0.2],
                    y=[y_mis],
                    mode="markers+text",
                    marker=dict(size=18, color="#ff7f0e"),
                    text=["Ball (misconception)"],
                    textposition="top center",
                    name="Ball (misconception)",
                )
            )

            # Mark max height for the correct trajectory
            scene_fig.add_trace(
                go.Scatter(
                    x=[-0.2],
                    y=[max_h],
                    mode="markers+text",
                    marker=dict(size=10, color="green", symbol="triangle-up"),
                    text=["Max height"],
                    textposition="bottom center",
                    name="Max height",
                )
            )

            scene_fig.update_yaxes(range=[y_min, y_max], title="Height (m)")
            scene_fig.update_xaxes(visible=False)
            scene_fig.update_layout(
                height=320,
                showlegend=False,
                margin=dict(l=10, r=10, t=10, b=10),
            )

            st.plotly_chart(scene_fig, use_container_width=True)
            st.write(
                f"Max height (correct model): {max_h:.2f} m at t = {max_t:.2f} s."
            )

            with st.expander("How to read this scene (physics)", expanded=False):
                st.markdown(
                    "- The **Boy** dot is the thrower on the ground.\n"
                    "- The **blue Ball** shows where the ball really is at this time.\n"
                    "- The **orange Ball (misconception)** shows where it would be if it kept going up "
                    "almost at constant speed.\n"
                    "- The **Max height** marker shows the top point reached in the correct model."
                )

        elif spec.simulation_type == SimulationType.RATE_GRAPH:
            # Math: tank filling / quantity increasing over time
            level = traj_correct.y[t_idx]
            max_level = max(traj_correct.y.max(), 1.0)

            scene_fig = go.Figure()

            # Tank outline
            scene_fig.add_shape(
                type="rect",
                x0=-0.5,
                x1=0.5,
                y0=0,
                y1=max_level,
                line=dict(color="black", width=2),
                fillcolor="rgba(0,0,0,0)",
            )

            # Current fill level (correct)
            scene_fig.add_shape(
                type="rect",
                x0=-0.5,
                x1=0.0,
                y0=0,
                y1=level,
                fillcolor="rgba(31,119,180,0.6)",
                line=dict(width=0),
            )

            # Misconception fill level
            mis_level = traj_mis.y[t_idx]
            scene_fig.add_shape(
                type="rect",
                x0=0.0,
                x1=0.5,
                y0=0,
                y1=mis_level,
                fillcolor="rgba(255,127,14,0.6)",
                line=dict(width=0),
            )

            scene_fig.update_yaxes(range=[0, max_level * 1.1], title="Quantity")
            scene_fig.update_xaxes(visible=False)
            scene_fig.update_layout(
                height=320,
                showlegend=False,
                margin=dict(l=10, r=10, t=10, b=10),
            )

            st.plotly_chart(scene_fig, use_container_width=True)

            with st.expander("How to read this scene (math rate/tank)", expanded=False):
                st.markdown(
                    "- The left half of the tank (blue) shows the **correct amount of water** at this time.\n"
                    "- The right half (orange) shows the **misconception amount** using the wrong rate.\n"
                    "- As time increases, both levels rise, but the orange side rises **too slowly** "
                    "if the student has underestimated the rate."
                )

        elif spec.simulation_type == SimulationType.POPULATION_GROWTH:
            # Biology: deer represented as two clustered groups of dots (correct vs misconception)
            pop_corr = float(traj_correct.y[t_idx])
            pop_mis = float(traj_mis.y[t_idx])
            max_pop = float(max(traj_correct.y.max(), traj_mis.y.max(), 1.0))

            # We can't draw thousands of points; map population to up to 150 dots per model
            max_dots = 150
            scale = max_pop / max_dots if max_pop > max_dots else 1.0
            n_corr = int(max(pop_corr / scale, 1.0))
            n_mis = int(max(pop_mis / scale, 1.0))

            def make_cluster(n: int, x_center: float) -> tuple[list[float], list[float]]:
                cols = int((n**0.5) + 1)
                rows = (n + cols - 1) // cols
                xs, ys = [], []
                for i in range(n):
                    r = i // cols
                    c = i % cols
                    base_x = x_center - 0.4 + 0.8 * (c + 0.5) / cols
                    base_y = 0.1 + 0.8 * (r + 0.5) / max(rows, 1)
                    # Add small jitter so the cluster looks more natural
                    jitter_x = (random.random() - 0.5) * 0.05
                    jitter_y = (random.random() - 0.5) * 0.05
                    xs.append(base_x + jitter_x)
                    ys.append(base_y + jitter_y)
                return xs, ys

            xs_corr, ys_corr = make_cluster(n_corr, x_center=-0.5)
            xs_mis, ys_mis = make_cluster(n_mis, x_center=0.5)

            scene_fig = go.Figure()
            # Correct (blue) cluster
            scene_fig.add_trace(
                go.Scatter(
                    x=xs_corr,
                    y=ys_corr,
                    mode="markers",
                    marker=dict(size=10, color="#1f77b4"),
                    name="Deer (correct)",
                )
            )
            # Misconception (orange) cluster
            scene_fig.add_trace(
                go.Scatter(
                    x=xs_mis,
                    y=ys_mis,
                    mode="markers",
                    marker=dict(size=10, color="#ff7f0e"),
                    name="Deer (misconception)",
                )
            )

            scene_fig.update_xaxes(visible=False)
            scene_fig.update_yaxes(visible=False, range=[0, 1.2])
            scene_fig.update_layout(
                height=320,
                showlegend=False,
                margin=dict(l=10, r=10, t=10, b=10),
            )

            st.plotly_chart(scene_fig, use_container_width=True)
            st.write(
                f"At time t = {traj_correct.t[t_idx]:.2f} (years or chosen unit): "
                f"deer (correct model) ≈ {pop_corr:.0f}, "
                f"deer (misconception model) ≈ {pop_mis:.0f}."
            )

            with st.expander("How to read this scene (biology / population)", expanded=False):
                st.markdown(
                    "- Each dot is a **cluster of deer**, not one single animal, so we can visualise large numbers.\n"
                    "- The **blue cluster on the left** shows the number of deer from the correct logistic model.\n"
                    "- The **orange cluster on the right** shows the number from the linear misconception model.\n"
                    "- As time increases, compare how fast each cluster grows and how the correct one slows "
                    "as it nears carrying capacity."
                )

else:
    st.info("Adjust parameters, make a prediction, then click **Run simulation ▶️**.")

st.markdown("---")
st.markdown("### Flag this question for later review")
note = st.text_area(
    "Add a note (e.g., 'students confused by rate', 'good for revision')",
    value="",
    height=80,
    key="flag_note_bottom",
)
if st.button("Flag this question", key="flag_btn_bottom"):
    flags = st.session_state["flags"]
    flags.append(
        {
            "subject": subject_choice,
            "title": spec.title,
            "text": spec.original_text,
            "note": note.strip(),
        }
    )
    st.success("Question flagged. You can review it under 'Flagged questions' in the sidebar.")

st.subheader("3. Auto‑Generated Skills Report")
if st.button("Generate Skills Report"):
    events = get_interaction_buffer()
    report = build_assessment_report(problem_title=spec.title, events=events)

    st.markdown("### Student view")
    st.write(report.summary_for_student)

    st.markdown("### Teacher view")
    st.write(report.summary_for_teacher)

    st.markdown(
        "_Scoring rule_: each concept score is based on mini‑tasks "
        "(0.9 if correct on first try, 0.7 if correct after retries, "
        "0.4 if never correct) averaged for that concept; the "
        "‘what‑if parameter exploration’ score is 0.4 for ≤1 slider move, "
        "0.6 for 2–3 moves, and 0.8 for >3 moves."
    )

    st.markdown("**Concept scores**")
    for c in report.concepts:
        label = get_concept_label(c.concept)
        st.write(f"- {label}: {c.score:.2f}")
        if c.evidence:
            with st.expander("How this score was calculated", expanded=False):
                for ev in c.evidence:
                    st.write(f"- {ev}")

    if report.misconceptions:
        st.markdown("**Possible misconceptions detected**")
        for m in report.misconceptions:
            st.write(f"- {m}")
    else:
        st.write("No strong misconceptions detected from this short interaction.")

