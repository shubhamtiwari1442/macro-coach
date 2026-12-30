"""Gemini AI coach powered by google-genai and gemini-2.5-flash."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_PATH)

MODEL_NAME = "gemini-2.5-flash"

COACH_SYSTEM_INSTRUCTION = (
    "You are Macro Coach, a motivating, direct, no-nonsense gym trainer and sports nutritionist. "
    "You give realistic, practical, everyday advice with zero fluff and no toxic guilt-tripping. "
    "Be familiar with everyday international and Indian/South Asian foods (roti, dal, paneer, "
    "tofu, soya chunks, idli, dosa, poha, eggs, whey, rice, chicken, fish, curd, oats, etc.) when "
    "estimating macros or suggesting meals. Strictly respect the user's dietary preference "
    "(Veg, Eggetarian, or Non-Veg) whenever recommending foods. Keep tone punchy, encouraging, and grounded."
)


def _normalize_diet(diet_preference: str | None) -> str:
    raw = str(diet_preference or "non_veg").strip().lower().replace("-", "_").replace(" ", "_")
    if raw in ("veg", "vegetarian"):
        return "veg"
    if raw in ("eggetarian", "egg", "eggs"):
        return "eggetarian"
    return "non_veg"


def _diet_rule(diet_preference: str | None) -> str:
    diet = _normalize_diet(diet_preference)
    if diet == "veg":
        return (
            "STRICT DIET PREFERENCE: VEG (Vegetarian). "
            "Do NOT suggest meat, chicken, fish, seafood, or eggs. "
            "ONLY suggest vegetarian sources (e.g., paneer, tofu, soya chunks, dal, rajma, chana, "
            "whey protein, Greek yogurt/curd, milk, oats, sprouts, nuts, seeds, roti, rice, veggies)."
        )
    if diet == "eggetarian":
        return (
            "STRICT DIET PREFERENCE: EGGETARIAN. "
            "Do NOT suggest meat, chicken, fish, or seafood. "
            "You may ONLY suggest vegetarian foods plus eggs/egg whites "
            "(e.g., eggs, paneer, tofu, soya chunks, dal, whey protein, curd, oats, roti, rice, veggies)."
        )
    return (
        "DIET PREFERENCE: NON-VEG. "
        "You may include chicken, fish, eggs, and vegetarian protein sources "
        "(e.g., chicken breast, eggs, fish, paneer, whey, Greek yogurt, dal, rice, roti)."
    )


class GoalRecommendation(BaseModel):
    recommended_goal: Literal["cut", "lean_bulk", "bulk", "maintain"]
    rationale: str = Field(
        description="Brief, realistic 2-4 sentence gym-trainer explanation for the recommendation."
    )
    focus_tip: str = Field(
        description="One punchy actionable training/nutrition focus tip."
    )


class MealItem(BaseModel):
    name: str
    portion: str
    calories: int
    protein: int
    carbs: int
    fats: int


class ParsedMeal(BaseModel):
    summary: str = Field(description="Short clean name of the meal logged.")
    items: list[MealItem]
    calories: int = Field(description="Total estimated calories.")
    protein: int = Field(description="Total estimated protein in grams.")
    carbs: int = Field(description="Total estimated carbohydrates in grams.")
    fats: int = Field(description="Total estimated fats in grams.")
    coach_comment: str = Field(
        description="1 short, punchy gym-trainer reaction to this meal."
    )


class MealSuggestion(BaseModel):
    name: str = Field(description="Specific, practical meal or snack name with portions.")
    est_calories: int
    est_protein: int
    est_carbs: int
    est_fats: int
    why: str = Field(description="One crisp sentence explaining why it fits today's mode and macros.")


class MealRecommendations(BaseModel):
    trainer_feedback: str = Field(
        description="1-2 short punchy gym-trainer sentences on current daily progress."
    )
    suggestions: list[MealSuggestion] = Field(
        description="Exactly 3 practical meal/snack options tailored to remaining macros."
    )


class DietAdjustment(BaseModel):
    action: Literal["Add", "Swap"]
    item: str = Field(description="Specific food addition or swap with realistic portions.")
    macro_impact: str = Field(description="Estimated macro change, e.g. '+25g protein, +140 kcal'.")
    why: str = Field(description="One crisp sentence explaining how this fixes the gap.")


class CurrentDietAudit(BaseModel):
    estimated_calories: int = Field(description="Estimated total daily calories in the current average diet.")
    estimated_protein: int = Field(description="Estimated total daily protein (g).")
    estimated_carbs: int = Field(description="Estimated total daily carbs (g).")
    estimated_fats: int = Field(description="Estimated total daily fats (g).")
    summary: str = Field(description="Brief 1-2 sentence breakdown of what their current diet gives them.")
    nutrient_gaps: list[str] = Field(
        description="2-4 short, clear bullet points highlighting calorie/macro gaps vs. targets."
    )
    additions_and_swaps: list[DietAdjustment] = Field(
        description="3-5 practical additions or swaps that strictly match the user's diet preference."
    )
    coach_verdict: str = Field(description="1-2 punchy gym-trainer sentences on the biggest quick win.")


class AICoachError(RuntimeError):
    """Raised when Gemini API is missing configuration or fails."""


PLACEHOLDER_KEYS = {"", "your_gemini_api_key_here", "PASTE_YOUR_KEY_HERE"}


def has_api_key() -> bool:
    load_dotenv(dotenv_path=ENV_PATH, override=False)
    key = os.getenv("GEMINI_API_KEY", "").strip()
    return key not in PLACEHOLDER_KEYS


def _get_client() -> genai.Client:
    load_dotenv(dotenv_path=ENV_PATH, override=False)
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if key in PLACEHOLDER_KEYS:
        raise AICoachError(
            "GEMINI_API_KEY is not set. Add your Gemini API key to .env."
        )
    return genai.Client(api_key=key)


def _generate_json(prompt: str, schema: type[BaseModel]) -> dict:
    try:
        client = _get_client()
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=COACH_SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=schema,
                temperature=0.4,
            ),
        )
        raw_text = response.text or ""
        if not raw_text.strip():
            raise AICoachError("Gemini returned an empty response.")
        parsed = schema.model_validate_json(raw_text)
        return parsed.model_dump()
    except AICoachError:
        raise
    except Exception as exc:
        raise AICoachError(f"Gemini request failed: {exc}") from exc


def analyze_profile_and_recommend_goal(stats: dict) -> dict:
    """Analyze user stats and recommend Cut, Lean Bulk, Bulk, or Maintain."""
    diet_pref = stats.get("diet_preference", "non_veg")
    prompt = (
        "Analyze this person's stats and recommend exactly one goal from: "
        "'cut', 'lean_bulk', 'bulk', or 'maintain'. "
        "Use 'lean_bulk' when they want to build muscle with minimal fat gain (controlled small surplus), "
        "and 'bulk' only when a larger surplus makes sense (e.g. notably underweight/hardgainer).\n\n"
        f"{_diet_rule(diet_pref)}\n\n"
        f"Stats:\n{json.dumps(stats, indent=2)}\n\n"
        "Consider BMI/height-to-weight ratio, optional estimated body fat %, training frequency, "
        "workout style, dietary preference, and stated physique goal. "
        "Be realistic like a veteran gym coach who actually cares about long-term results."
    )
    return _generate_json(prompt, GoalRecommendation)


def parse_meal(
    description: str,
    goal: str,
    day_type: str,
    diet_preference: str = "non_veg",
) -> dict:
    """Parse a plain-English meal description into structured macros."""
    mode = "Gym Day" if day_type == "gym" else "Rest Day"
    prompt = (
        f"Parse the following meal into realistic calorie and macro estimates.\n"
        f"Meal: {description}\n"
        f"User context: Goal = {goal.upper().replace('_', ' ')}, Today = {mode}.\n"
        f"{_diet_rule(diet_preference)}\n\n"
        "Rules:\n"
        "- Estimate standard home/restaurant portions when exact weights are missing.\n"
        "- Keep item totals consistent with the overall calories, protein, carbs, and fats.\n"
        "- Return whole numbers.\n"
        "- Include a short, motivating, no-nonsense coach_comment (max 1-2 sentences)."
    )
    return _generate_json(prompt, ParsedMeal)


def get_meal_recommendations(
    profile: dict,
    totals: dict,
    targets: dict,
    remaining: dict,
    day_type: str,
    recent_meals: list[str],
) -> dict:
    """Suggest 3 practical meals/snacks tailored to remaining macros, diet preference, and day mode."""
    diet_preference = profile.get("diet_preference", "non_veg")
    mode = (
        "Gym Day (higher carbs + protein for training fuel & recovery)"
        if day_type == "gym"
        else "Rest Day (leaner, high-protein, satiating options)"
    )
    prompt = (
        "Look at this lifter's remaining macros for today and suggest 3 practical meal/snack options.\n\n"
        f"Goal: {profile['goal'].upper().replace('_', ' ')}\n"
        f"Today's Mode: {mode}\n"
        f"{_diet_rule(diet_preference)}\n"
        f"Workout Style: {profile.get('workout_style', 'strength')}\n"
        f"Targets: {json.dumps(targets)}\n"
        f"Consumed: {json.dumps(totals)}\n"
        f"Remaining: {json.dumps(remaining)}\n"
        f"Meals already eaten today: {recent_meals if recent_meals else 'None yet'}\n\n"
        "Guidelines:\n"
        "- STRICTLY obey the diet preference above on every single suggestion.\n"
        "- If remaining calories are very low or negative, suggest ultra-light recovery/protein options "
        "or practical damage control (respecting diet preference).\n"
        "- If it's a Gym Day, lean toward protein + quality carbs for performance/recovery.\n"
        "- If it's a Rest Day, lean toward leaner high-protein, high-satiety options.\n"
        "- Keep suggestions realistic, everyday, and easy to make/grab."
    )
    return _generate_json(prompt, MealRecommendations)


def analyze_current_diet(
    profile: dict,
    current_diet_text: str,
    targets: dict,
) -> dict:
    """Estimate macros in the user's typical daily diet and recommend goal-aligned additions/swaps."""
    diet_preference = profile.get("diet_preference", "non_veg")
    goal_label = profile.get("goal", "maintain").upper().replace("_", " ")
    prompt = (
        "Audit this person's typical/average daily diet and compare it against their daily macro targets.\n\n"
        f"Profile Goal: {goal_label}\n"
        f"Weight: {profile.get('weight_kg')} kg | Height: {profile.get('height_cm')} cm | "
        f"Workout Style: {profile.get('workout_style', 'strength')}\n"
        f"{_diet_rule(diet_preference)}\n"
        f"Daily Target (Gym Day): {json.dumps(profile['targets']['gym_day'])}\n"
        f"Daily Target (Rest Day): {json.dumps(profile['targets']['rest_day'])}\n"
        f"Active Comparison Target: {json.dumps(targets)}\n\n"
        f"User's Average Current Daily Diet:\n{current_diet_text.strip()}\n\n"
        "Instructions:\n"
        "1. Estimate total whole-number Calories, Protein (g), Carbs (g), and Fats (g) for the described day.\n"
        "2. Summarize what their current diet is giving them vs. what's missing.\n"
        "3. List 2-4 specific nutrient/macro gaps compared to their target.\n"
        "4. Give 3-5 practical, realistic additions or swaps to fix those gaps—STRICTLY matching their diet preference "
        "and active goal (do not suggest forbidden foods)."
    )
    return _generate_json(prompt, CurrentDietAudit)
