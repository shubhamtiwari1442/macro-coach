"""Macro Coach - Interactive Streamlit & Plotly Nutrition Dashboard."""

from __future__ import annotations

from datetime import date
from typing import Any

import plotly.graph_objects as go
import streamlit as st

import ai_coach
import tracker

tracker.ensure_data_dirs()

# ---------------------------------------------------------------------------
# Page Config & Dark Gym-Tracker Theme CSS
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Macro Coach",
    page_icon="🏋️",
    layout="wide",
    initial_sidebar_state="expanded",
)

THEME_CSS = """
<style>
    .stApp {
        background: radial-gradient(circle at top right, #101A26 0%, #0B0F14 55%);
        color: #F0F6FC;
    }
    section[data-testid="stSidebar"] {
        background-color: #0E141C;
        border-right: 1px solid #1E293B;
    }
    .mc-hero {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 12px;
        background: linear-gradient(135deg, #111923 0%, #162230 100%);
        border: 1px solid #1F2D3D;
        border-radius: 14px;
        padding: 18px 24px;
        margin-bottom: 16px;
    }
    .mc-title {
        font-size: 1.75rem;
        font-weight: 800;
        letter-spacing: 0.03em;
        margin: 0;
        color: #F8FAFC;
    }
    .mc-accent { color: #00E676; }
    .mc-sub {
        color: #94A3B8;
        font-size: 0.92rem;
        margin: 2px 0 0 0;
    }
    .mc-badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        align-items: center;
    }
    .mc-badge {
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
    }
    .badge-gym {
        background: rgba(0, 230, 118, 0.16);
        color: #00E676;
        border: 1px solid rgba(0, 230, 118, 0.45);
    }
    .badge-rest {
        background: rgba(0, 229, 255, 0.14);
        color: #00E5FF;
        border: 1px solid rgba(0, 229, 255, 0.45);
    }
    .badge-cut {
        background: rgba(255, 82, 82, 0.15);
        color: #FF6B6B;
        border: 1px solid rgba(255, 82, 82, 0.45);
    }
    .badge-bulk {
        background: rgba(0, 230, 118, 0.15);
        color: #00E676;
        border: 1px solid rgba(0, 230, 118, 0.45);
    }
    .badge-lean_bulk {
        background: rgba(105, 240, 174, 0.14);
        color: #69F0AE;
        border: 1px solid rgba(105, 240, 174, 0.45);
    }
    .badge-maintain {
        background: rgba(255, 193, 7, 0.14);
        color: #FFD54F;
        border: 1px solid rgba(255, 193, 7, 0.45);
    }
    .badge-diet {
        background: rgba(148, 163, 184, 0.14);
        color: #E2E8F0;
        border: 1px solid rgba(148, 163, 184, 0.35);
    }
    .mc-swap-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-right: 6px;
    }
    .swap-add {
        background: rgba(0, 230, 118, 0.16);
        color: #00E676;
        border: 1px solid rgba(0, 230, 118, 0.4);
    }
    .swap-swap {
        background: rgba(255, 171, 64, 0.16);
        color: #FFAB40;
        border: 1px solid rgba(255, 171, 64, 0.4);
    }
    .mc-coach-card {
        background: linear-gradient(90deg, rgba(0, 230, 118, 0.09) 0%, rgba(0, 229, 255, 0.05) 100%);
        border: 1px solid rgba(0, 230, 118, 0.28);
        border-left: 4px solid #00E676;
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 18px;
    }
    .mc-coach-label {
        font-size: 0.72rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.09em;
        color: #00E676;
        margin-bottom: 4px;
    }
    .mc-coach-text {
        font-size: 1rem;
        color: #F1F5F9;
        margin: 0;
        line-height: 1.45;
    }
    .mc-metric-card {
        background: #141B24;
        border: 1px solid #1F2B3A;
        border-radius: 14px;
        padding: 16px 18px;
        margin-bottom: 8px;
    }
    .mc-metric-top {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        margin-bottom: 8px;
    }
    .mc-metric-label {
        font-size: 0.82rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94A3B8;
    }
    .mc-metric-pct {
        font-size: 0.9rem;
        font-weight: 800;
    }
    .mc-metric-value {
        font-size: 1.55rem;
        font-weight: 800;
        color: #F8FAFC;
        line-height: 1.15;
    }
    .mc-metric-target {
        font-size: 0.88rem;
        color: #64748B;
        font-weight: 600;
    }
    .mc-bar-track {
        width: 100%;
        height: 8px;
        background: #1E293B;
        border-radius: 999px;
        overflow: hidden;
        margin: 12px 0 8px 0;
    }
    .mc-bar-fill {
        height: 100%;
        border-radius: 999px;
        transition: width 0.3s ease;
    }
    .mc-metric-rem {
        font-size: 0.82rem;
        color: #CBD5E1;
    }
    .mc-rec-card {
        background: #141B24;
        border: 1px solid #1F2D3D;
        border-top: 3px solid #00E5FF;
        border-radius: 12px;
        padding: 14px 16px;
        height: 100%;
    }
    .mc-rec-title {
        font-size: 1rem;
        font-weight: 700;
        color: #F8FAFC;
        margin-bottom: 6px;
    }
    .mc-rec-macros {
        font-size: 0.82rem;
        font-weight: 700;
        color: #00E676;
        margin-bottom: 8px;
    }
    .mc-rec-why {
        font-size: 0.86rem;
        color: #CBD5E1;
        line-height: 1.4;
    }
    .mc-meal-row {
        background: #141B24;
        border: 1px solid #1F2937;
        border-radius: 10px;
        padding: 10px 14px;
        margin-bottom: 6px;
    }
    .mc-section-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #E2E8F0;
        margin: 6px 0 10px 0;
    }
</style>
"""
st.markdown(THEME_CSS, unsafe_allow_html=True)

DAY_LABELS = [d.title() for d in tracker.DAYS_OF_WEEK]
PLOT_BG = "rgba(0,0,0,0)"


# ---------------------------------------------------------------------------
# Plotly Chart Builders
# ---------------------------------------------------------------------------
def build_macro_donut(totals: dict[str, int], day_type: str) -> go.Figure:
    p_g = totals["protein"]
    c_g = totals["carbs"]
    f_g = totals["fats"]
    p_cal = p_g * 4
    c_cal = c_g * 4
    f_cal = f_g * 9
    total_cal = p_cal + c_cal + f_cal

    if total_cal == 0:
        fig = go.Figure(
            go.Pie(
                labels=["No meals logged"],
                values=[1],
                hole=0.62,
                marker=dict(colors=["#1E293B"], line=dict(color="#0B0F14", width=2)),
                textinfo="none",
                hoverinfo="none",
            )
        )
        fig.add_annotation(
            text="<b>0 kcal</b><br><span style='font-size:12px;color:#64748B'>Log a meal</span>",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(color="#94A3B8", size=18),
        )
    else:
        labels = ["Protein", "Carbs", "Fats"]
        calories = [p_cal, c_cal, f_cal]
        grams = [p_g, c_g, f_g]
        customdata = [[g, c, (c / total_cal) * 100] for g, c in zip(grams, calories)]
        fig = go.Figure(
            go.Pie(
                labels=labels,
                values=calories,
                hole=0.62,
                sort=False,
                customdata=customdata,
                marker=dict(
                    colors=["#00E676", "#00E5FF", "#FFAB40"],
                    line=dict(color="#0B0F14", width=3),
                ),
                texttemplate="%{label}<br>%{percent}",
                textfont=dict(color="#F8FAFC", size=12),
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Grams: %{customdata[0]} g<br>"
                    "Calories: %{customdata[1]} kcal<br>"
                    "Share: %{customdata[2]:.1f}%<extra></extra>"
                ),
            )
        )
        mode_tag = "GYM" if day_type == "gym" else "REST"
        fig.add_annotation(
            text=f"<b>{total_cal}</b><br><span style='font-size:11px;color:#94A3B8'>kcal • {mode_tag}</span>",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(color="#F8FAFC", size=20),
        )

    fig.update_layout(
        title=dict(text="Today's Macro Split", font=dict(color="#E2E8F0", size=16), x=0.02),
        paper_bgcolor=PLOT_BG,
        plot_bgcolor=PLOT_BG,
        margin=dict(t=46, b=16, l=16, r=16),
        height=310,
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.08,
            xanchor="center",
            x=0.5,
            font=dict(color="#CBD5E1", size=12),
        ),
    )
    return fig


def build_weekly_gauge(
    title: str,
    consumed: int,
    target: int,
    unit: str,
    bar_color: str,
) -> go.Figure:
    safe_target = max(1, target)
    pct = (consumed / safe_target) * 100.0
    max_axis = max(safe_target * 1.15, consumed * 1.05, 10)
    display_color = "#FF5252" if pct > 110 else bar_color

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number+delta",
            value=consumed,
            number=dict(
                suffix=f" {unit}",
                font=dict(color="#F8FAFC", size=22),
                valueformat=",.0f",
            ),
            delta=dict(
                reference=target,
                relative=False,
                valueformat=",.0f",
                increasing=dict(color="#FFAB40"),
                decreasing=dict(color="#64748B"),
                suffix=f" vs target",
                font=dict(size=12),
            ),
            title=dict(
                text=f"<b>{title}</b><br><span style='font-size:11px;color:#94A3B8'>Target: {target:,} {unit} ({pct:.0f}%)</span>",
                font=dict(color="#E2E8F0", size=13),
            ),
            gauge=dict(
                axis=dict(
                    range=[0, max_axis],
                    tickcolor="#475569",
                    tickfont=dict(color="#64748B", size=10),
                ),
                bar=dict(color=display_color, thickness=0.72),
                bgcolor="#141B24",
                borderwidth=1,
                bordercolor="#1E293B",
                steps=[
                    dict(range=[0, safe_target * 0.5], color="#17202C"),
                    dict(range=[safe_target * 0.5, safe_target], color="#1C2836"),
                    dict(range=[safe_target, max_axis], color="rgba(255, 82, 82, 0.12)"),
                ],
                threshold=dict(
                    line=dict(color="#FFFFFF", width=2),
                    thickness=0.82,
                    value=target,
                ),
            ),
        )
    )
    fig.update_layout(
        paper_bgcolor=PLOT_BG,
        plot_bgcolor=PLOT_BG,
        margin=dict(t=58, b=10, l=22, r=22),
        height=230,
    )
    return fig


def build_weekly_bar_chart(weekly: dict[str, Any]) -> go.Figure:
    days = weekly["days"]
    labels = [f"{d['day_label']} ({'G' if d['day_type']=='gym' else 'R'})" for d in days]
    consumed = [d["calories"] for d in days]
    targets = [d["cal_target"] for d in days]
    colors = []
    for d in days:
        if d["calories"] == 0:
            colors.append("#233042")
        elif d["calories"] > d["cal_target"] * 1.08:
            colors.append("#FF5252")
        elif d["day_type"] == "gym":
            colors.append("#00E676")
        else:
            colors.append("#00E5FF")

    hover_text = [
        (
            f"<b>{d['date']} ({'Gym Day' if d['day_type']=='gym' else 'Rest Day'})</b><br>"
            f"Consumed: {d['calories']:,} kcal<br>"
            f"Target: {d['cal_target']:,} kcal<br>"
            f"Protein: {d['protein']}g / {d['pro_target']}g"
        )
        for d in days
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Target",
            x=labels,
            y=targets,
            marker=dict(color="rgba(148, 163, 184, 0.18)", line=dict(color="#475569", width=1)),
            hovertemplate="%{x}<br>Target: %{y:,} kcal<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Consumed",
            x=labels,
            y=consumed,
            marker=dict(color=colors, line=dict(width=0)),
            text=[f"{c}" if c > 0 else "" for c in consumed],
            textposition="outside",
            textfont=dict(color="#CBD5E1", size=11),
            hovertemplate="%{customdata}<extra></extra>",
            customdata=hover_text,
        )
    )

    fig.update_layout(
        title=dict(
            text=f"7-Day Calories vs. Target  ({weekly['week_start']} to {weekly['week_end']})",
            font=dict(color="#E2E8F0", size=15),
            x=0.01,
        ),
        barmode="overlay",
        paper_bgcolor=PLOT_BG,
        plot_bgcolor=PLOT_BG,
        margin=dict(t=46, b=26, l=36, r=16),
        height=290,
        xaxis=dict(
            tickfont=dict(color="#CBD5E1", size=12),
            showgrid=False,
        ),
        yaxis=dict(
            tickfont=dict(color="#94A3B8", size=11),
            gridcolor="#1E293B",
            zeroline=False,
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            font=dict(color="#CBD5E1", size=11),
        ),
    )
    return fig


# ---------------------------------------------------------------------------
# UI Helpers
# ---------------------------------------------------------------------------
def render_metric_card(
    label: str,
    consumed: int,
    target: int,
    remaining: int,
    unit: str,
    color: str,
) -> None:
    safe_target = max(1, target)
    pct = (consumed / safe_target) * 100.0
    width = max(0.0, min(100.0, pct))
    bar_color = "#FF5252" if pct > 110 else color
    rem_html = (
        f"<strong style='color:{bar_color}'>{remaining:,} {unit}</strong> left"
        if remaining >= 0
        else f"<strong style='color:#FF5252'>+{abs(remaining):,} {unit}</strong> over"
    )
    st.markdown(
        f"""
        <div class="mc-metric-card">
            <div class="mc-metric-top">
                <span class="mc-metric-label">{label}</span>
                <span class="mc-metric-pct" style="color:{bar_color}">{pct:.0f}%</span>
            </div>
            <div class="mc-metric-value">
                {consumed:,} <span class="mc-metric-target">/ {target:,} {unit}</span>
            </div>
            <div class="mc-bar-track">
                <div class="mc-bar-fill" style="width:{width:.1f}%; background:{bar_color};"></div>
            </div>
            <div class="mc-metric-rem">{rem_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _apply_bf_estimate(target_key: str, value: float) -> None:
    st.session_state[target_key] = float(value)


def _apply_goal_recommendation(target_key: str, value: str) -> None:
    st.session_state[target_key] = value


def render_profile_editor(existing: dict[str, Any] | None = None, key_prefix: str = "new") -> None:
    is_edit = existing is not None
    default_name = existing["name"] if is_edit else ""
    default_weight = float(existing["weight_kg"]) if is_edit else 75.0
    default_height = float(existing["height_cm"]) if is_edit else 175.0
    default_age = int(existing["age"]) if is_edit else 25
    gender_opts = ["male", "female", "other"]
    default_gender_idx = gender_opts.index(existing["gender"]) if is_edit and existing.get("gender") in gender_opts else 0
    diet_opts = ["veg", "eggetarian", "non_veg"]
    default_diet = tracker.get_diet_preference(existing) if is_edit else "non_veg"
    default_diet_idx = diet_opts.index(default_diet) if default_diet in diet_opts else 2
    default_days = (
        [d.title() for d in existing.get("gym_days", [])]
        if is_edit
        else ["Monday", "Tuesday", "Thursday", "Friday"]
    )
    style_opts = ["hypertrophy", "strength", "cardio", "mixed", "crossfit"]
    default_style_idx = (
        style_opts.index(existing["workout_style"])
        if is_edit and existing.get("workout_style") in style_opts
        else 0
    )
    default_bf = float(existing["body_fat_pct"]) if is_edit and existing.get("body_fat_pct") else 0.0
    default_physique = existing.get("physique_goal") or "" if is_edit else ""
    default_current_diet = existing.get("current_diet") or "" if is_edit else ""

    name = st.text_input("Profile Name", value=default_name, placeholder="e.g. Alex", key=f"{key_prefix}_name")
    c1, c2 = st.columns(2)
    weight_kg = c1.number_input("Weight (kg)", 30.0, 250.0, default_weight, step=0.5, key=f"{key_prefix}_wt")
    height_cm = c2.number_input("Height (cm)", 120.0, 240.0, default_height, step=1.0, key=f"{key_prefix}_ht")
    c3, c4 = st.columns(2)
    age = c3.number_input("Age", 14, 90, default_age, step=1, key=f"{key_prefix}_age")
    gender = c4.selectbox("Gender", gender_opts, index=default_gender_idx, key=f"{key_prefix}_gender")

    diet_preference = st.selectbox(
        "Diet Preference *",
        options=diet_opts,
        index=default_diet_idx,
        format_func=tracker.get_diet_preference_label,
        help="All AI meal suggestions and diet audits will strictly respect this choice.",
        key=f"{key_prefix}_diet",
    )

    gym_days_ui = st.multiselect(
        "Gym Days",
        options=DAY_LABELS,
        default=[d for d in default_days if d in DAY_LABELS],
        key=f"{key_prefix}_days",
    )
    workout_style = st.selectbox("Workout Style", style_opts, index=default_style_idx, key=f"{key_prefix}_style")

    bf_key = f"{key_prefix}_bf"
    if bf_key not in st.session_state:
        st.session_state[bf_key] = default_bf
    bf_val = st.number_input(
        "Estimated Body Fat % (optional, 0 = skip)",
        min_value=0.0,
        max_value=60.0,
        step=0.5,
        key=bf_key,
    )
    with st.expander("Don't know your body fat %? How to estimate", expanded=False):
        st.markdown(
            """
            **Quick Visual Cues**
            - **Men:** Visible abs ~10–15% • Lean/flat stomach ~15–18% • Soft midsection ~18–25% • Higher fat storage ~25%+
            - **Women:** Defined abs ~18–22% • Fit/athletic ~22–26% • Soft midsection ~26–32% • Higher fat storage ~32%+

            **Tape Measure Method (US Navy Formula)**
            Measure relaxed in **cm**: neck (just below Adam's apple), waist (at navel for men, narrowest point for women), and hip (widest point, women only).
            """
        )
        m1, m2 = st.columns(2)
        neck_cm = m1.number_input("Neck (cm)", 0.0, 70.0, 0.0, step=0.5, key=f"{key_prefix}_bf_neck")
        waist_cm = m2.number_input("Waist (cm)", 0.0, 200.0, 0.0, step=0.5, key=f"{key_prefix}_bf_waist")
        hip_cm: float | None = None
        if gender == "female":
            hip_cm = st.number_input("Hip (cm)", 0.0, 200.0, 0.0, step=0.5, key=f"{key_prefix}_bf_hip")
        est_bf = tracker.calculate_body_fat_navy(
            gender=gender,
            height_cm=height_cm,
            neck_cm=neck_cm,
            waist_cm=waist_cm,
            hip_cm=hip_cm,
        )
        if est_bf is not None:
            st.success(f"Estimated Body Fat: **{est_bf:.1f}%**")
            st.button(
                f"Use {est_bf:.1f}%",
                key=f"{key_prefix}_use_bf_est",
                on_click=_apply_bf_estimate,
                args=(bf_key, est_bf),
                use_container_width=True,
            )
        elif neck_cm > 0 or waist_cm > 0:
            st.caption("Enter valid neck & waist (plus hip for women) to calculate.")

    physique_goal = st.text_input(
        "Main Physique Goal (optional)",
        value=default_physique,
        placeholder="e.g. visible abs, build arms",
        key=f"{key_prefix}_pg",
    )
    current_diet = st.text_area(
        "Average Current Daily Diet (optional)",
        value=default_current_diet,
        placeholder="e.g. Morning: 2 parathas + chai\nLunch: dal chawal\nDinner: 3 rotis + sabzi",
        height=90,
        key=f"{key_prefix}_current_diet",
    )

    advice_key = f"{key_prefix}_ai_advice"
    goal_key = f"{key_prefix}_goal"
    goal_opts = ["cut", "lean_bulk", "bulk", "maintain"]
    if goal_key not in st.session_state:
        st.session_state[goal_key] = (
            existing["goal"] if is_edit and existing.get("goal") in goal_opts else "maintain"
        )

    if st.button("Ask AI for Goal Recommendation", key=f"{key_prefix}_ai_btn", use_container_width=True):
        if not ai_coach.has_api_key():
            st.warning("Add `GEMINI_API_KEY` to `.env` to run AI physique analysis.")
        else:
            stats = {
                "weight_kg": weight_kg,
                "height_cm": height_cm,
                "age": int(age),
                "gender": gender,
                "diet_preference": tracker.get_diet_preference_label(diet_preference),
                "gym_days": [d.lower() for d in gym_days_ui],
                "gym_days_per_week": len(gym_days_ui),
                "workout_style": workout_style,
                "body_fat_pct": bf_val if bf_val > 0 else None,
                "physique_goal": physique_goal.strip() or None,
            }
            with st.spinner("Coach is analyzing your stats..."):
                try:
                    advice = ai_coach.analyze_profile_and_recommend_goal(stats)
                    st.session_state[advice_key] = advice
                except ai_coach.AICoachError as exc:
                    st.error(str(exc))

    advice = st.session_state.get(advice_key)
    if advice:
        rec_goal = advice["recommended_goal"]
        rec_label = tracker.format_goal_label(rec_goal)
        st.info(
            f"**AI Recommends: {rec_label.upper()}**\n\n"
            f"{advice['rationale']}\n\n"
            f"*Tip:* {advice.get('focus_tip', '')}"
        )
        if st.session_state.get(goal_key) != rec_goal and rec_goal in goal_opts:
            st.button(
                f"Accept Recommended Goal: {rec_label}",
                key=f"{key_prefix}_accept_goal",
                on_click=_apply_goal_recommendation,
                args=(goal_key, rec_goal),
                use_container_width=True,
            )

    goal = st.selectbox(
        "Active Goal",
        options=goal_opts,
        format_func=tracker.format_goal_label,
        key=goal_key,
    )

    preview = tracker.calculate_targets(
        weight_kg=weight_kg,
        height_cm=height_cm,
        age=int(age),
        gender=gender,
        gym_days_count=len(gym_days_ui),
        workout_style=workout_style,
        goal=goal,
    )
    st.caption(
        f"Gym Day: **{preview['gym_day']['calories']} kcal** "
        f"(P {preview['gym_day']['protein']}g • C {preview['gym_day']['carbs']}g • F {preview['gym_day']['fats']}g)\n\n"
        f"Rest Day: **{preview['rest_day']['calories']} kcal** "
        f"(P {preview['rest_day']['protein']}g • C {preview['rest_day']['carbs']}g • F {preview['rest_day']['fats']}g)"
    )

    btn_label = "Save Changes" if is_edit else "Create Profile"
    if st.button(btn_label, type="primary", key=f"{key_prefix}_save", use_container_width=True):
        if not name.strip():
            st.error("Please enter a profile name.")
            return
        if not gym_days_ui:
            st.error("Select at least one gym day.")
            return
        profile_data: dict[str, Any] = {
            "id": existing["id"] if is_edit else tracker.slugify_name(name),
            "name": name.strip(),
            "weight_kg": float(weight_kg),
            "height_cm": float(height_cm),
            "age": int(age),
            "gender": gender,
            "diet_preference": diet_preference,
            "gym_days": tracker.normalize_gym_days(gym_days_ui),
            "workout_style": workout_style,
            "body_fat_pct": float(bf_val) if bf_val > 0 else None,
            "physique_goal": physique_goal.strip() or None,
            "current_diet": current_diet.strip(),
            "goal": goal,
            "targets": preview,
        }
        saved = tracker.save_profile(profile_data)
        st.session_state["active_profile_id"] = saved["id"]
        st.session_state["show_create_profile"] = False
        st.session_state.pop(advice_key, None)
        st.session_state.pop("last_recs", None)
        st.session_state.pop("coach_feedback", None)
        st.session_state.pop(f"diet_audit_{saved['id']}", None)
        st.success(f"Saved profile '{saved['name']}'!")
        st.rerun()


# ---------------------------------------------------------------------------
# Sidebar: Profile Management & Day Controls
# ---------------------------------------------------------------------------
profiles = tracker.list_profiles()
profile_map = {p["id"]: p for p in profiles}

with st.sidebar:
    st.markdown("## 🏋️ <span style='color:#00E676'>MACRO COACH</span>", unsafe_allow_html=True)
    st.caption("AI Gym Nutrition Dashboard")

    if not ai_coach.has_api_key():
        st.warning("`GEMINI_API_KEY` missing in `.env`. AI features disabled until added.")

    st.divider()
    st.markdown("### Profiles")

    active_profile: dict[str, Any] | None = None
    if profiles:
        ids = [p["id"] for p in profiles]
        current_id = st.session_state.get("active_profile_id")
        if current_id not in ids:
            current_id = ids[0]
            st.session_state["active_profile_id"] = current_id

        selected_id = st.selectbox(
            "Active Profile",
            options=ids,
            index=ids.index(current_id),
            format_func=lambda pid: (
                f"{profile_map[pid]['name']} "
                f"({tracker.format_goal_label(profile_map[pid]['goal'])} • "
                f"{tracker.get_diet_preference_label(tracker.get_diet_preference(profile_map[pid]))})"
            ),
        )
        if selected_id != st.session_state.get("active_profile_id"):
            st.session_state["active_profile_id"] = selected_id
            st.session_state.pop("last_recs", None)
            st.session_state.pop("coach_feedback", None)
            st.rerun()

        active_profile = profile_map[selected_id]

        with st.expander("➕ Create New Profile", expanded=False):
            render_profile_editor(existing=None, key_prefix="sb_new")

        with st.expander("✏️ Edit Active Profile", expanded=False):
            render_profile_editor(existing=active_profile, key_prefix=f"edit_{active_profile['id']}")

        with st.expander("🗑️ Delete Active Profile", expanded=False):
            st.caption(f"Deletes **{active_profile['name']}** and all saved logs for this profile.")
            confirm_del = st.checkbox(
                f"Confirm delete {active_profile['name']}",
                key=f"confirm_del_{active_profile['id']}",
            )
            if st.button("Delete Profile", type="secondary", disabled=not confirm_del, use_container_width=True):
                tracker.delete_profile(active_profile["id"], delete_logs=True)
                st.session_state.pop("active_profile_id", None)
                st.session_state.pop("last_recs", None)
                st.session_state.pop("coach_feedback", None)
                st.rerun()

        st.divider()
        st.markdown("### Day Controls")
        selected_date = st.date_input("Tracking Date", value=date.today())

        log_data = tracker.load_log(active_profile, selected_date)
        current_day_type = log_data["day_type"]
        scheduled_type = tracker.scheduled_day_type(active_profile, selected_date)

        day_choice = st.radio(
            "Day Mode",
            options=["gym", "rest"],
            index=0 if current_day_type == "gym" else 1,
            format_func=lambda m: "🔥 Gym Day" if m == "gym" else "😴 Rest Day",
            horizontal=True,
            key=f"day_toggle_{active_profile['id']}_{selected_date.isoformat()}",
        )
        if day_choice != current_day_type:
            tracker.set_day_type(active_profile, mode=day_choice, target_date=selected_date)
            st.session_state.pop("last_recs", None)
            st.rerun()

        if log_data.get("day_type_overridden"):
            st.caption(f"Manual override (scheduled: **{scheduled_type.upper()}**)")
        else:
            st.caption(f"Auto-detected from schedule (**{scheduled_type.upper()}**)")

        gd = active_profile["targets"]["gym_day"]
        rd = active_profile["targets"]["rest_day"]
        st.divider()
        st.markdown("### Daily Targets")
        st.caption(f"**Gym Day:** {gd['calories']} kcal | P {gd['protein']}g • C {gd['carbs']}g • F {gd['fats']}g")
        st.caption(f"**Rest Day:** {rd['calories']} kcal | P {rd['protein']}g • C {rd['carbs']}g • F {rd['fats']}g")
    else:
        selected_date = date.today()
        st.info("Create your first profile in the main panel to get started.")


# ---------------------------------------------------------------------------
# Main Panel: Onboarding when no profiles exist
# ---------------------------------------------------------------------------
if active_profile is None:
    st.markdown(
        """
        <div class="mc-hero">
            <div>
                <p class="mc-title">WELCOME TO <span class="mc-accent">MACRO COACH</span></p>
                <p class="mc-sub">Set up your first profile to unlock AI physique assessment, dynamic Gym/Rest targets, and interactive Plotly tracking.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    col_left, _ = st.columns([1.2, 1])
    with col_left:
        render_profile_editor(existing=None, key_prefix="onboard")
    st.stop()


# ---------------------------------------------------------------------------
# Load Active Day & Weekly Data
# ---------------------------------------------------------------------------
log_data = tracker.load_log(active_profile, selected_date)
day_type = log_data["day_type"]
targets = tracker.get_active_targets(active_profile, day_type)
totals = tracker.calculate_totals(log_data)
remaining = tracker.calculate_remaining(totals, targets)
weekly = tracker.get_weekly_summary(active_profile, selected_date)

goal = active_profile["goal"].lower()
goal_label = tracker.format_goal_label(goal)
diet_pref = tracker.get_diet_preference(active_profile)
diet_label = tracker.get_diet_preference_label(diet_pref)
goal_badge_class = f"badge-{goal}" if goal in ("cut", "lean_bulk", "bulk", "maintain") else "badge-maintain"
day_badge_class = "badge-gym" if day_type == "gym" else "badge-rest"
day_badge_text = "Gym Day" if day_type == "gym" else "Rest Day"
manual_suffix = " • Manual" if log_data.get("day_type_overridden") else ""

st.markdown(
    f"""
    <div class="mc-hero">
        <div>
            <p class="mc-title"><span class="mc-accent">MACRO COACH</span> &nbsp;|&nbsp; {active_profile['name']}</p>
            <p class="mc-sub">{selected_date.strftime('%A, %d %B %Y')} &nbsp;•&nbsp; {len(log_data.get('meals', []))} meals logged today &nbsp;•&nbsp; {active_profile.get('workout_style','strength').title()} training</p>
        </div>
        <div class="mc-badge-row">
            <span class="mc-badge badge-diet">{diet_label}</span>
            <span class="mc-badge {day_badge_class}">{day_badge_text}{manual_suffix}</span>
            <span class="mc-badge {goal_badge_class}">Goal: {goal_label.upper()}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Gym Trainer Feedback Card
feedback_text = st.session_state.get("coach_feedback") or tracker.quick_trainer_feedback(
    totals=totals,
    targets=targets,
    remaining=remaining,
    goal=goal,
    day_type=day_type,
)
st.markdown(
    f"""
    <div class="mc-coach-card">
        <div class="mc-coach-label">Gym Trainer Feedback</div>
        <p class="mc-coach-text">{feedback_text}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Daily Macro Metric Cards & Meters
# ---------------------------------------------------------------------------
m1, m2, m3, m4 = st.columns(4)
with m1:
    render_metric_card("Calories", totals["calories"], targets["calories"], remaining["calories"], "kcal", "#00E676")
with m2:
    render_metric_card("Protein", totals["protein"], targets["protein"], remaining["protein"], "g", "#00E676")
with m3:
    render_metric_card("Carbs", totals["carbs"], targets["carbs"], remaining["carbs"], "g", "#00E5FF")
with m4:
    render_metric_card("Fats", totals["fats"], targets["fats"], remaining["fats"], "g", "#FFAB40")

# ---------------------------------------------------------------------------
# Interactive Plotly Charts Row 1: Donut + Weekly Target Meters
# ---------------------------------------------------------------------------
st.markdown("")
ch1, ch2 = st.columns([1, 1.35])
with ch1:
    st.plotly_chart(build_macro_donut(totals, day_type), use_container_width=True, config={"displayModeBar": False})
with ch2:
    st.markdown("<div class='mc-section-title'>Weekly Target Meter (Mon–Sun)</div>", unsafe_allow_html=True)
    g1, g2 = st.columns(2)
    with g1:
        st.plotly_chart(
            build_weekly_gauge(
                "Weekly Calories",
                weekly["calories_consumed"],
                weekly["calories_target"],
                "kcal",
                "#00E676",
            ),
            use_container_width=True,
            config={"displayModeBar": False},
        )
    with g2:
        st.plotly_chart(
            build_weekly_gauge(
                "Weekly Protein",
                weekly["protein_consumed"],
                weekly["protein_target"],
                "g",
                "#00E5FF",
            ),
            use_container_width=True,
            config={"displayModeBar": False},
        )

# 7-Day Bar Chart
st.plotly_chart(build_weekly_bar_chart(weekly), use_container_width=True, config={"displayModeBar": False})

# ---------------------------------------------------------------------------
# Meal Logger + Recommend Next Meal + Logged Meals Table
# ---------------------------------------------------------------------------
st.divider()
left_col, right_col = st.columns([1.25, 1])

with left_col:
    st.markdown("<div class='mc-section-title'>Log a Meal (Plain English)</div>", unsafe_allow_html=True)
    with st.form("log_meal_form", clear_on_submit=True):
        meal_input = st.text_input(
            "What did you eat?",
            placeholder="e.g. 3 boiled eggs, 2 rotis, and a bowl of dal",
            label_visibility="collapsed",
        )
        submitted = st.form_submit_button("Log Meal with AI", type="primary", use_container_width=True)

    if submitted:
        if not meal_input.strip():
            st.warning("Type what you ate first.")
        elif not ai_coach.has_api_key():
            st.error("GEMINI_API_KEY is not configured in `.env`.")
        else:
            with st.spinner("Parsing macros with Gemini..."):
                try:
                    parsed = ai_coach.parse_meal(
                        meal_input.strip(),
                        goal=goal,
                        day_type=day_type,
                        diet_preference=diet_pref,
                    )
                    tracker.append_meal(active_profile, meal_input.strip(), parsed, target_date=selected_date)
                    st.session_state["coach_feedback"] = parsed.get("coach_comment")
                    st.session_state["last_logged"] = parsed
                    st.rerun()
                except ai_coach.AICoachError as exc:
                    st.error(str(exc))

    st.markdown("<div class='mc-section-title' style='margin-top:16px'>Logged Meals</div>", unsafe_allow_html=True)
    meals = log_data.get("meals", [])
    if not meals:
        st.caption("No meals logged for this date yet. Add your first meal above!")
    else:
        for idx, meal in enumerate(meals):
            c_info, c_macros, c_del = st.columns([2.6, 1.8, 0.55])
            with c_info:
                st.markdown(
                    f"**{meal.get('summary') or meal.get('description', '')}**  "
                    f"<span style='color:#64748B;font-size:0.8rem'>({meal.get('timestamp','')})</span>",
                    unsafe_allow_html=True,
                )
            with c_macros:
                st.caption(
                    f"**{meal.get('calories',0)} kcal** • "
                    f"P {meal.get('protein',0)}g • C {meal.get('carbs',0)}g • F {meal.get('fats',0)}g"
                )
            with c_del:
                if st.button("🗑️", key=f"del_{selected_date.isoformat()}_{idx}", help="Delete meal"):
                    tracker.delete_meal(active_profile, idx, target_date=selected_date)
                    st.session_state.pop("coach_feedback", None)
                    st.rerun()

with right_col:
    st.markdown("<div class='mc-section-title'>Coach Recommendations</div>", unsafe_allow_html=True)
    if st.button("Recommend Next Meal", type="secondary", use_container_width=True):
        if not ai_coach.has_api_key():
            st.error("GEMINI_API_KEY is not configured in `.env`.")
        else:
            recent_meals = [m.get("summary") or m.get("description", "") for m in log_data.get("meals", [])]
            with st.spinner("Building meal ideas for your remaining macros..."):
                try:
                    recs = ai_coach.get_meal_recommendations(
                        profile=active_profile,
                        totals=totals,
                        targets=targets,
                        remaining=remaining,
                        day_type=day_type,
                        recent_meals=recent_meals,
                    )
                    st.session_state["last_recs"] = recs
                    if recs.get("trainer_feedback"):
                        st.session_state["coach_feedback"] = recs["trainer_feedback"]
                except ai_coach.AICoachError as exc:
                    st.error(str(exc))

    recs = st.session_state.get("last_recs")
    if recs and recs.get("suggestions"):
        for s in recs["suggestions"]:
            st.markdown(
                f"""
                <div class="mc-rec-card" style="margin-bottom:10px;">
                    <div class="mc-rec-title">{s.get('name', '')}</div>
                    <div class="mc-rec-macros">
                        {s.get('est_calories', 0)} kcal &nbsp;|&nbsp;
                        P: {s.get('est_protein', 0)}g &nbsp;•&nbsp;
                        C: {s.get('est_carbs', 0)}g &nbsp;•&nbsp;
                        F: {s.get('est_fats', 0)}g
                    </div>
                    <div class="mc-rec-why">{s.get('why', '')}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.caption(
            f"Click **Recommend Next Meal** to get 3 tailored "
            f"**{'Gym Day' if day_type == 'gym' else 'Rest Day'}** ({diet_label}) options for your remaining "
            f"**{remaining['calories']} kcal** and **{remaining['protein']}g protein**."
        )


# ---------------------------------------------------------------------------
# My Current Diet Audit
# ---------------------------------------------------------------------------
st.divider()
st.markdown("<div class='mc-section-title'>My Current Diet Audit</div>", unsafe_allow_html=True)
st.caption(
    f"Describe your typical day of eating to see estimated macros, gaps vs. your "
    f"**{day_badge_text}** target, and practical **{diet_label}** additions/swaps for **{goal_label}**."
)

diet_text_key = f"audit_text_{active_profile['id']}"
audit_text = st.text_area(
    "Your typical/average daily diet",
    value=active_profile.get("current_diet") or "",
    placeholder="e.g. Morning: 2 parathas + chai\nLunch: dal chawal\nEvening: biscuits + tea\nDinner: 3 rotis + sabzi",
    height=110,
    key=diet_text_key,
)

ab1, ab2, _ = st.columns([1.2, 1.8, 3])
save_diet_clicked = ab1.button("Save Diet", key=f"save_diet_{active_profile['id']}", use_container_width=True)
analyze_diet_clicked = ab2.button(
    "Analyze My Current Diet",
    type="primary",
    key=f"analyze_diet_{active_profile['id']}",
    use_container_width=True,
)

if save_diet_clicked:
    active_profile["current_diet"] = audit_text.strip()
    tracker.save_profile(active_profile)
    st.success("Saved your average daily diet to your profile.")

audit_state_key = f"diet_audit_{active_profile['id']}"
if analyze_diet_clicked:
    if not audit_text.strip():
        st.warning("Type your typical daily diet above before analyzing.")
    elif not ai_coach.has_api_key():
        st.error("GEMINI_API_KEY is not configured in `.env`.")
    else:
        if audit_text.strip() != (active_profile.get("current_diet") or ""):
            active_profile["current_diet"] = audit_text.strip()
            tracker.save_profile(active_profile)
        with st.spinner("Auditing your current diet with Gemini..."):
            try:
                audit_result = ai_coach.analyze_current_diet(
                    profile=active_profile,
                    current_diet_text=audit_text.strip(),
                    targets=targets,
                )
                st.session_state[audit_state_key] = audit_result
            except ai_coach.AICoachError as exc:
                st.error(str(exc))

audit = st.session_state.get(audit_state_key)
if audit:
    ac1, ac2, ac3, ac4 = st.columns(4)
    est_cal = int(audit.get("estimated_calories", 0))
    est_pro = int(audit.get("estimated_protein", 0))
    est_carb = int(audit.get("estimated_carbs", 0))
    est_fat = int(audit.get("estimated_fats", 0))
    ac1.metric("Est. Calories", f"{est_cal:,} kcal", f"{est_cal - targets['calories']:+,} vs target")
    ac2.metric("Est. Protein", f"{est_pro} g", f"{est_pro - targets['protein']:+d} g vs target")
    ac3.metric("Est. Carbs", f"{est_carb} g", f"{est_carb - targets['carbs']:+d} g vs target")
    ac4.metric("Est. Fats", f"{est_fat} g", f"{est_fat - targets['fats']:+d} g vs target")

    if audit.get("summary"):
        st.markdown(
            f"""
            <div class="mc-coach-card" style="margin-top:10px;">
                <div class="mc-coach-label">Current Diet Breakdown</div>
                <p class="mc-coach-text">{audit['summary']}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    gap_col, fix_col = st.columns([1, 1.35])
    with gap_col:
        st.markdown("**Nutrient Gaps vs. Target**")
        for gap in audit.get("nutrient_gaps", []):
            st.markdown(f"- {gap}")
        if audit.get("coach_verdict"):
            st.info(f"**Coach Verdict:** {audit['coach_verdict']}")

    with fix_col:
        st.markdown(f"**Recommended Additions & Swaps ({diet_label})**")
        for adj in audit.get("additions_and_swaps", []):
            action = str(adj.get("action", "Add"))
            badge_cls = "swap-add" if action.lower() == "add" else "swap-swap"
            st.markdown(
                f"""
                <div class="mc-rec-card" style="margin-bottom:10px;">
                    <div class="mc-rec-title">
                        <span class="mc-swap-badge {badge_cls}">{action}</span>
                        {adj.get('item', '')}
                    </div>
                    <div class="mc-rec-macros">{adj.get('macro_impact', '')}</div>
                    <div class="mc-rec-why">{adj.get('why', '')}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
