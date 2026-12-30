"""Local persistence, multi-profile storage, and macro calculations for Macro Coach."""

from __future__ import annotations

import json
import re
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
PROFILES_DIR = BASE_DIR / "profiles"
LEGACY_PROFILE_PATH = BASE_DIR / "profile.json"
LOGS_DIR = BASE_DIR / "logs"

DAYS_OF_WEEK = [
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]

DAY_ABBR = {
    "mon": "monday",
    "monday": "monday",
    "tue": "tuesday",
    "tues": "tuesday",
    "tuesday": "tuesday",
    "wed": "wednesday",
    "wednesday": "wednesday",
    "thu": "thursday",
    "thur": "thursday",
    "thurs": "thursday",
    "thursday": "thursday",
    "fri": "friday",
    "friday": "friday",
    "sat": "saturday",
    "saturday": "saturday",
    "sun": "sunday",
    "sunday": "sunday",
}

WORKOUT_STYLES = {
    "strength": 1.0,
    "hypertrophy": 1.0,
    "bodybuilding": 1.0,
    "crossfit": 1.05,
    "cardio": 1.03,
    "mixed": 1.02,
}


DIET_PREFERENCES = {
    "veg": "Veg",
    "eggetarian": "Eggetarian",
    "non_veg": "Non-Veg",
}

GOAL_LABELS = {
    "cut": "Cut",
    "lean_bulk": "Lean Bulk",
    "bulk": "Bulk",
    "maintain": "Maintain",
}


def get_diet_preference(profile: dict[str, Any]) -> str:
    """Return canonical diet preference key, defaulting older profiles to non_veg."""
    raw = str(profile.get("diet_preference") or "non_veg").strip().lower().replace("-", "_").replace(" ", "_")
    return raw if raw in DIET_PREFERENCES else "non_veg"


def get_diet_preference_label(diet_preference: str) -> str:
    key = str(diet_preference or "non_veg").strip().lower().replace("-", "_").replace(" ", "_")
    return DIET_PREFERENCES.get(key, "Non-Veg")


def format_goal_label(goal: str) -> str:
    key = str(goal or "maintain").strip().lower().replace("-", "_").replace(" ", "_")
    return GOAL_LABELS.get(key, key.replace("_", " ").title())


def calculate_body_fat_navy(
    gender: str,
    height_cm: float,
    neck_cm: float,
    waist_cm: float,
    hip_cm: float | None = None,
) -> float | None:
    """Estimate body fat % using the US Navy tape-measure formula."""
    import math

    g = gender.strip().lower()
    if height_cm <= 0 or neck_cm <= 0 or waist_cm <= 0:
        return None
    try:
        if g in ("female", "f", "woman"):
            if hip_cm is None or hip_cm <= 0:
                return None
            diff = waist_cm + hip_cm - neck_cm
            if diff <= 0:
                return None
            bf = 495.0 / (1.29579 - 0.35004 * math.log10(diff) + 0.22100 * math.log10(height_cm)) - 450.0
        else:
            diff = waist_cm - neck_cm
            if diff <= 0:
                return None
            bf = 495.0 / (1.0324 - 0.19077 * math.log10(diff) + 0.15456 * math.log10(height_cm)) - 450.0
    except (ValueError, ZeroDivisionError):
        return None
    return round(max(3.0, min(60.0, bf)), 1)


def slugify_name(name: str) -> str:
    """Convert a profile display name into a filesystem-safe slug."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", name.strip().lower()).strip("_")
    return cleaned or "default"


def normalize_gym_days(raw: str | list[str]) -> list[str]:
    """Parse a comma/space separated string or list of weekday names into canonical names."""
    if isinstance(raw, list):
        tokens = [t.strip().lower() for t in raw if t.strip()]
    else:
        tokens = [t.strip().lower() for t in raw.replace(",", " ").split() if t.strip()]
    days: list[str] = []
    for token in tokens:
        canonical = DAY_ABBR.get(token)
        if canonical and canonical not in days:
            days.append(canonical)
    return sorted(days, key=lambda d: DAYS_OF_WEEK.index(d))


def calculate_targets(
    weight_kg: float,
    height_cm: float,
    age: int,
    gender: str,
    gym_days_count: int,
    workout_style: str,
    goal: str,
) -> dict[str, dict[str, int]]:
    """Calculate Gym Day and Rest Day macro targets using Mifflin-St Jeor."""
    g = gender.strip().lower()
    if g in ("male", "m", "man"):
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
    elif g in ("female", "f", "woman"):
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161
    else:
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age - 78

    if gym_days_count <= 1:
        activity = 1.25
    elif gym_days_count == 2:
        activity = 1.35
    elif gym_days_count == 3:
        activity = 1.45
    elif gym_days_count == 4:
        activity = 1.52
    elif gym_days_count == 5:
        activity = 1.60
    else:
        activity = 1.68

    style_factor = WORKOUT_STYLES.get(workout_style.strip().lower(), 1.0)
    tdee = bmr * activity * style_factor

    goal_clean = goal.strip().lower().replace("-", "_").replace(" ", "_")
    if goal_clean == "cut":
        avg_calories = max(bmr * 1.1, tdee - min(500, max(350, tdee * 0.18)))
        protein_per_kg = 2.1
        fat_per_kg = 0.75
        delta = 250
    elif goal_clean == "lean_bulk":
        avg_calories = tdee + min(220, max(150, tdee * 0.08))
        protein_per_kg = 2.0
        fat_per_kg = 0.80
        delta = 250
    elif goal_clean == "bulk":
        avg_calories = tdee + min(350, max(250, tdee * 0.12))
        protein_per_kg = 1.8
        fat_per_kg = 0.85
        delta = 300
    else:
        goal_clean = "maintain"
        avg_calories = tdee
        protein_per_kg = 1.9
        fat_per_kg = 0.85
        delta = 300

    rest_days_count = max(0, 7 - gym_days_count)
    if gym_days_count == 0:
        gym_cals = avg_calories
        rest_cals = avg_calories
    elif rest_days_count == 0:
        gym_cals = avg_calories
        rest_cals = max(1200, avg_calories - 250)
    else:
        rest_cals = avg_calories - (delta * gym_days_count / 7.0)
        gym_cals = rest_cals + delta

    def _macros_for_day(calories: float, is_gym_day: bool) -> dict[str, int]:
        cals = int(round(calories / 10.0) * 10)
        protein = int(round(weight_kg * protein_per_kg))
        fats_factor = fat_per_kg * (0.95 if is_gym_day else 1.05)
        fats = max(int(round(weight_kg * 0.6)), int(round(weight_kg * fats_factor)))

        remaining_for_carbs = cals - (protein * 4) - (fats * 9)
        if remaining_for_carbs < 200:
            fats = max(35, int((cals - (protein * 4) - 200) / 9))
            remaining_for_carbs = max(160, cals - (protein * 4) - (fats * 9))

        carbs = int(round(remaining_for_carbs / 4))
        recalculated_cals = protein * 4 + carbs * 4 + fats * 9
        return {
            "calories": int(round(recalculated_cals / 5.0) * 5),
            "protein": protein,
            "carbs": carbs,
            "fats": fats,
        }

    return {
        "gym_day": _macros_for_day(gym_cals, is_gym_day=True),
        "rest_day": _macros_for_day(rest_cals, is_gym_day=False),
    }


def _migrate_legacy_data() -> None:
    """One-time migration from single profile.json + logs/*.json to profiles/ structure."""
    if not LEGACY_PROFILE_PATH.exists():
        return
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    if any(PROFILES_DIR.glob("*.json")):
        return

    try:
        with LEGACY_PROFILE_PATH.open("r", encoding="utf-8") as f:
            legacy = json.load(f)
    except Exception:
        return

    profile_name = legacy.get("name") or "Default"
    profile_id = slugify_name(profile_name)
    legacy["id"] = profile_id
    legacy["name"] = profile_name

    dest_profile = PROFILES_DIR / f"{profile_id}.json"
    with dest_profile.open("w", encoding="utf-8") as f:
        json.dump(legacy, f, indent=2)

    if LOGS_DIR.exists():
        dest_logs = LOGS_DIR / profile_id
        for log_file in LOGS_DIR.glob("*.json"):
            dest_logs.mkdir(parents=True, exist_ok=True)
            shutil.move(str(log_file), str(dest_logs / log_file.name))

    LEGACY_PROFILE_PATH.unlink(missing_ok=True)


def ensure_data_dirs() -> None:
    """Ensure local profiles/ and logs/ directories exist."""
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


def list_profiles() -> list[dict[str, Any]]:
    """Return all saved profiles sorted by display name."""
    ensure_data_dirs()
    _migrate_legacy_data()
    if not PROFILES_DIR.exists():
        return []
    profiles: list[dict[str, Any]] = []
    for path in sorted(PROFILES_DIR.glob("*.json")):
        try:
            with path.open("r", encoding="utf-8") as f:
                data = json.load(f)
            data.setdefault("id", path.stem)
            data.setdefault("name", path.stem.replace("_", " ").title())
            profiles.append(data)
        except Exception:
            continue
    return sorted(profiles, key=lambda p: p["name"].lower())


def profile_exists(profile_id: str | None = None) -> bool:
    profiles = list_profiles()
    if profile_id is None:
        return len(profiles) > 0
    return any(p["id"] == profile_id for p in profiles)


def load_profile(profile_id: str | None = None) -> dict[str, Any] | None:
    profiles = list_profiles()
    if not profiles:
        return None
    if profile_id is None:
        return profiles[0]
    for p in profiles:
        if p["id"] == profile_id:
            return p
    return profiles[0]


def save_profile(profile: dict[str, Any]) -> dict[str, Any]:
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    name = (profile.get("name") or "Default").strip()
    profile_id = profile.get("id") or slugify_name(name)
    profile["id"] = profile_id
    profile["name"] = name
    path = PROFILES_DIR / f"{profile_id}.json"
    with path.open("w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2)
    return profile


def delete_profile(profile_id: str, delete_logs: bool = True) -> bool:
    path = PROFILES_DIR / f"{profile_id}.json"
    removed = False
    if path.exists():
        path.unlink()
        removed = True
    if delete_logs:
        logs_dir = LOGS_DIR / profile_id
        if logs_dir.exists():
            shutil.rmtree(logs_dir, ignore_errors=True)
    return removed


def _profile_logs_dir(profile: dict[str, Any]) -> Path:
    profile_id = profile.get("id") or slugify_name(profile.get("name", "default"))
    return LOGS_DIR / profile_id


def get_log_path(target_date: date | None = None, profile: dict[str, Any] | None = None) -> Path:
    d = target_date or date.today()
    if profile is None:
        return LOGS_DIR / f"{d.isoformat()}.json"
    return _profile_logs_dir(profile) / f"{d.isoformat()}.json"


def scheduled_day_type(profile: dict[str, Any], target_date: date | None = None) -> str:
    d = target_date or date.today()
    weekday = DAYS_OF_WEEK[d.weekday()]
    gym_days = {day.lower() for day in profile.get("gym_days", [])}
    return "gym" if weekday in gym_days else "rest"


def load_log(profile: dict[str, Any], target_date: date | None = None) -> dict[str, Any]:
    d = target_date or date.today()
    path = get_log_path(d, profile=profile)
    if path.exists():
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not data.get("day_type_overridden"):
            data["day_type"] = scheduled_day_type(profile, d)
        return data

    return {
        "date": d.isoformat(),
        "day_type": scheduled_day_type(profile, d),
        "day_type_overridden": False,
        "meals": [],
    }


def save_log(
    log_data: dict[str, Any],
    target_date: date | None = None,
    profile: dict[str, Any] | None = None,
) -> None:
    path = get_log_path(target_date, profile=profile)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(log_data, f, indent=2)


def get_active_targets(profile: dict[str, Any], day_type: str) -> dict[str, int]:
    key = "gym_day" if day_type == "gym" else "rest_day"
    return profile["targets"][key]


def set_day_type(
    profile: dict[str, Any],
    mode: str | None = None,
    target_date: date | None = None,
) -> dict[str, Any]:
    """Toggle day type or set it explicitly to 'gym' or 'rest'."""
    log_data = load_log(profile, target_date)
    current = log_data["day_type"]
    if mode in ("gym", "rest"):
        new_mode = mode
    else:
        new_mode = "rest" if current == "gym" else "gym"

    log_data["day_type"] = new_mode
    log_data["day_type_overridden"] = new_mode != scheduled_day_type(profile, target_date)
    save_log(log_data, target_date, profile=profile)
    return log_data


def append_meal(
    profile: dict[str, Any],
    description: str,
    parsed: dict[str, Any],
    target_date: date | None = None,
) -> dict[str, Any]:
    log_data = load_log(profile, target_date)
    entry = {
        "timestamp": datetime.now().strftime("%H:%M"),
        "description": description.strip(),
        "summary": parsed.get("summary", description.strip()),
        "items": parsed.get("items", []),
        "calories": int(round(parsed.get("calories", 0))),
        "protein": int(round(parsed.get("protein", 0))),
        "carbs": int(round(parsed.get("carbs", 0))),
        "fats": int(round(parsed.get("fats", 0))),
    }
    log_data.setdefault("meals", []).append(entry)
    save_log(log_data, target_date, profile=profile)
    return log_data


def delete_meal(
    profile: dict[str, Any],
    index: int,
    target_date: date | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    log_data = load_log(profile, target_date)
    meals = log_data.get("meals", [])
    if 0 <= index < len(meals):
        removed = meals.pop(index)
        save_log(log_data, target_date, profile=profile)
        return log_data, removed
    return log_data, None


def remove_last_meal(
    profile: dict[str, Any],
    target_date: date | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    log_data = load_log(profile, target_date)
    meals = log_data.get("meals", [])
    if not meals:
        return log_data, None
    removed = meals.pop()
    save_log(log_data, target_date, profile=profile)
    return log_data, removed


def calculate_totals(log_data: dict[str, Any]) -> dict[str, int]:
    totals = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
    for meal in log_data.get("meals", []):
        totals["calories"] += int(round(meal.get("calories", 0)))
        totals["protein"] += int(round(meal.get("protein", 0)))
        totals["carbs"] += int(round(meal.get("carbs", 0)))
        totals["fats"] += int(round(meal.get("fats", 0)))
    return totals


def calculate_remaining(totals: dict[str, int], targets: dict[str, int]) -> dict[str, int]:
    return {
        "calories": targets["calories"] - totals["calories"],
        "protein": targets["protein"] - totals["protein"],
        "carbs": targets["carbs"] - totals["carbs"],
        "fats": targets["fats"] - totals["fats"],
    }


def get_weekly_summary(
    profile: dict[str, Any],
    reference_date: date | None = None,
) -> dict[str, Any]:
    """Compute the Mon-Sun weekly macro summary and per-day breakdown."""
    ref = reference_date or date.today()
    monday = ref - timedelta(days=ref.weekday())
    days: list[dict[str, Any]] = []

    cal_consumed = 0
    cal_target = 0
    pro_consumed = 0
    pro_target = 0
    carbs_consumed = 0
    fats_consumed = 0
    days_logged = 0

    for offset in range(7):
        d = monday + timedelta(days=offset)
        log_data = load_log(profile, d)
        day_type = log_data["day_type"]
        targets = get_active_targets(profile, day_type)
        totals = calculate_totals(log_data)

        if log_data.get("meals"):
            days_logged += 1

        cal_consumed += totals["calories"]
        cal_target += targets["calories"]
        pro_consumed += totals["protein"]
        pro_target += targets["protein"]
        carbs_consumed += totals["carbs"]
        fats_consumed += totals["fats"]

        days.append(
            {
                "date": d.isoformat(),
                "day_label": d.strftime("%a"),
                "day_type": day_type,
                "is_today": d == ref,
                "calories": totals["calories"],
                "cal_target": targets["calories"],
                "protein": totals["protein"],
                "pro_target": targets["protein"],
                "carbs": totals["carbs"],
                "fats": totals["fats"],
                "meal_count": len(log_data.get("meals", [])),
            }
        )

    return {
        "week_start": monday.isoformat(),
        "week_end": (monday + timedelta(days=6)).isoformat(),
        "days": days,
        "days_logged": days_logged,
        "calories_consumed": cal_consumed,
        "calories_target": cal_target,
        "protein_consumed": pro_consumed,
        "protein_target": pro_target,
        "carbs_consumed": carbs_consumed,
        "fats_consumed": fats_consumed,
    }


def quick_trainer_feedback(
    totals: dict[str, int],
    targets: dict[str, int],
    remaining: dict[str, int],
    goal: str,
    day_type: str,
) -> str:
    """Instant, no-nonsense gym-trainer feedback for status views."""
    cal_pct = (totals["calories"] / targets["calories"] * 100) if targets["calories"] else 0
    pro_pct = (totals["protein"] / targets["protein"] * 100) if targets["protein"] else 0
    mode_label = "gym day" if day_type == "gym" else "rest day"

    if totals["calories"] == 0:
        return (
            f"Clean slate on a {mode_label}. Get your first protein-packed meal in "
            f"and start stacking wins."
        )

    if cal_pct > 110:
        if goal == "cut":
            return (
                f"You're {abs(remaining['calories'])} kcal over target on a cut. "
                f"Lock it down now, hydrate, and come back sharp tomorrow."
            )
        return (
            f"You're {abs(remaining['calories'])} kcal past target. No panic—keep "
            f"the rest of the night light and stay consistent."
        )

    if 90 <= cal_pct <= 108 and pro_pct >= 90:
        return (
            f"Locked in. Solid {mode_label} execution—protein is right where it "
            f"needs to be and calories are dialed."
        )

    if pro_pct < 60 and cal_pct >= 65:
        return (
            f"Watch the ratio: calories are moving faster than protein. Your next "
            f"meal needs lean protein—{remaining['protein']}g left to hit target."
        )

    if remaining["calories"] > 0:
        if day_type == "gym":
            return (
                f"Good fuel so far. You still have {remaining['calories']} kcal and "
                f"{remaining['protein']}g protein left—prioritize protein + carbs around training."
            )
        return (
            f"Steady {mode_label} pace. {remaining['calories']} kcal and "
            f"{remaining['protein']}g protein left—keep the next meal lean and filling."
        )

    return "Targets hit for the day. Rest up, hydrate, and show up strong tomorrow."
