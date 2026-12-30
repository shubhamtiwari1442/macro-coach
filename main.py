"""Macro Coach - Interactive CLI diet & macro coach powered by Gemini."""

from __future__ import annotations

import sys
from typing import Any

from rich.prompt import Confirm, Prompt

import ai_coach
import tracker
import ui


def _prompt_float(label: str, min_val: float, max_val: float, default: float | None = None) -> float:
    while True:
        default_str = str(default) if default is not None else None
        raw = Prompt.ask(label, default=default_str) if default_str else Prompt.ask(label)
        try:
            val = float(raw)
            if min_val <= val <= max_val:
                return val
            ui.console.print(f"[red]Please enter a value between {min_val} and {max_val}.[/red]")
        except ValueError:
            ui.console.print("[red]Please enter a valid number.[/red]")


def _prompt_int(label: str, min_val: int, max_val: int, default: int | None = None) -> int:
    while True:
        default_str = str(default) if default is not None else None
        raw = Prompt.ask(label, default=default_str) if default_str else Prompt.ask(label)
        try:
            val = int(raw)
            if min_val <= val <= max_val:
                return val
            ui.console.print(f"[red]Please enter a whole number between {min_val} and {max_val}.[/red]")
        except ValueError:
            ui.console.print("[red]Please enter a valid whole number.[/red]")


def run_onboarding(existing: dict[str, Any] | None = None) -> dict[str, Any]:
    ui.console.print("\n[bold bright_green]Let's set up your Macro Coach profile.[/bold bright_green]\n")

    weight_kg = _prompt_float(
        "Current weight (kg)", 30.0, 250.0, existing["weight_kg"] if existing else None
    )
    height_cm = _prompt_float(
        "Height (cm)", 120.0, 240.0, existing["height_cm"] if existing else None
    )
    age = _prompt_int("Age", 14, 90, existing["age"] if existing else None)
    gender = Prompt.ask(
        "Gender",
        choices=["male", "female", "other"],
        default=existing["gender"] if existing else "male",
    )

    default_days = ", ".join(d[:3].title() for d in existing.get("gym_days", [])) if existing else "Mon, Tue, Thu, Fri"
    while True:
        raw_days = Prompt.ask(
            "Gym days each week (e.g. Mon, Tue, Thu, Fri)",
            default=default_days,
        )
        gym_days = tracker.normalize_gym_days(raw_days)
        if gym_days:
            break
        ui.console.print("[red]Enter at least one valid day (e.g. Mon, Wed, Fri).[/red]")

    workout_style = Prompt.ask(
        "Main workout style",
        choices=["strength", "hypertrophy", "cardio", "mixed", "crossfit"],
        default=existing["workout_style"] if existing else "hypertrophy",
    )

    bf_default = str(existing["body_fat_pct"]) if existing and existing.get("body_fat_pct") else ""
    bf_raw = Prompt.ask("Estimated body fat % (optional, press Enter to skip)", default=bf_default).strip()
    body_fat_pct: float | None = None
    if bf_raw:
        try:
            body_fat_pct = max(3.0, min(60.0, float(bf_raw)))
        except ValueError:
            ui.console.print("[yellow]Skipping invalid body fat % input.[/yellow]")

    physique_goal = Prompt.ask(
        "Main physique goal (optional, e.g. visible abs, build arms, athletic)",
        default=existing.get("physique_goal", "") if existing else "",
    ).strip()

    stats = {
        "weight_kg": weight_kg,
        "height_cm": height_cm,
        "age": age,
        "gender": gender,
        "gym_days": gym_days,
        "gym_days_per_week": len(gym_days),
        "workout_style": workout_style,
        "body_fat_pct": body_fat_pct,
        "physique_goal": physique_goal or None,
    }

    recommended_goal = "maintain"
    if ai_coach.has_api_key():
        with ui.console.status("[bold yellow]Coach is analyzing your stats...[/bold yellow]"):
            try:
                advice = ai_coach.analyze_profile_and_recommend_goal(stats)
                ui.display_goal_advice(advice)
                recommended_goal = advice["recommended_goal"]
            except ai_coach.AICoachError as exc:
                ui.console.print(f"[yellow]Could not fetch AI recommendation: {exc}[/yellow]")
    else:
        ui.console.print(
            "[yellow]No GEMINI_API_KEY detected yet—skipping AI assessment. "
            "Add your key to .env to enable AI goal advice, meal parsing, and suggestions.[/yellow]"
        )

    goal = Prompt.ask(
        "Confirm or override your active goal",
        choices=["cut", "bulk", "maintain"],
        default=recommended_goal,
    )

    targets = tracker.calculate_targets(
        weight_kg=weight_kg,
        height_cm=height_cm,
        age=age,
        gender=gender,
        gym_days_count=len(gym_days),
        workout_style=workout_style,
        goal=goal,
    )

    profile: dict[str, Any] = {
        "weight_kg": weight_kg,
        "height_cm": height_cm,
        "age": age,
        "gender": gender,
        "gym_days": gym_days,
        "workout_style": workout_style,
        "body_fat_pct": body_fat_pct,
        "physique_goal": physique_goal or None,
        "goal": goal,
        "targets": targets,
    }
    tracker.save_profile(profile)
    ui.console.print("\n[bold green]Profile saved![/bold green]")
    ui.display_profile_summary(profile)
    return profile


def show_status(profile: dict[str, Any], trainer_feedback: str | None = None) -> None:
    log_data = tracker.load_log(profile)
    day_type = log_data["day_type"]
    targets = tracker.get_active_targets(profile, day_type)
    totals = tracker.calculate_totals(log_data)
    remaining = tracker.calculate_remaining(totals, targets)
    feedback = trainer_feedback or tracker.quick_trainer_feedback(
        totals=totals,
        targets=targets,
        remaining=remaining,
        goal=profile["goal"],
        day_type=day_type,
    )
    ui.display_dashboard(profile, log_data, targets, totals, remaining, day_type, feedback)


def handle_recommend(profile: dict[str, Any], show_meters_first: bool = True) -> None:
    log_data = tracker.load_log(profile)
    day_type = log_data["day_type"]
    targets = tracker.get_active_targets(profile, day_type)
    totals = tracker.calculate_totals(log_data)
    remaining = tracker.calculate_remaining(totals, targets)
    recent_meals = [m.get("summary") or m.get("description", "") for m in log_data.get("meals", [])]

    with ui.console.status("[bold yellow]Coach is building your next meal options...[/bold yellow]"):
        try:
            recs = ai_coach.get_meal_recommendations(
                profile=profile,
                totals=totals,
                targets=targets,
                remaining=remaining,
                day_type=day_type,
                recent_meals=recent_meals,
            )
        except ai_coach.AICoachError as exc:
            ui.console.print(f"[bold red]{exc}[/bold red]")
            return

    if show_meters_first:
        ui.display_dashboard(
            profile,
            log_data,
            targets,
            totals,
            remaining,
            day_type,
            recs.get("trainer_feedback"),
        )
    ui.display_recommendations(recs, day_type=day_type, goal=profile["goal"])


def handle_log(profile: dict[str, Any], meal_text: str) -> None:
    description = meal_text.strip()
    if not description:
        description = Prompt.ask("[bold green]What did you eat?[/bold green]").strip()
    if not description:
        ui.console.print("[yellow]Nothing entered—skipped logging.[/yellow]")
        return

    log_data = tracker.load_log(profile)
    day_type = log_data["day_type"]

    with ui.console.status("[bold yellow]Parsing macros with Gemini...[/bold yellow]"):
        try:
            parsed = ai_coach.parse_meal(description, goal=profile["goal"], day_type=day_type)
        except ai_coach.AICoachError as exc:
            ui.console.print(f"[bold red]{exc}[/bold red]")
            return

    ui.display_parsed_meal(parsed)
    log_data = tracker.append_meal(profile, description, parsed)

    targets = tracker.get_active_targets(profile, day_type)
    totals = tracker.calculate_totals(log_data)
    remaining = tracker.calculate_remaining(totals, targets)

    ui.display_dashboard(
        profile,
        log_data,
        targets,
        totals,
        remaining,
        day_type,
        parsed.get("coach_comment")
        or tracker.quick_trainer_feedback(totals, targets, remaining, profile["goal"], day_type),
    )

    # Automatic workout-aware next-meal suggestion after logging (if meaningful calories remain)
    if remaining["calories"] >= 150:
        recent_meals = [m.get("summary") or m.get("description", "") for m in log_data.get("meals", [])]
        with ui.console.status("[bold dim]Checking smart next-meal ideas...[/bold dim]"):
            try:
                recs = ai_coach.get_meal_recommendations(
                    profile=profile,
                    totals=totals,
                    targets=targets,
                    remaining=remaining,
                    day_type=day_type,
                    recent_meals=recent_meals,
                )
                ui.display_recommendations(recs, day_type=day_type, goal=profile["goal"])
            except ai_coach.AICoachError:
                pass


def handle_daytype(profile: dict[str, Any], arg: str) -> None:
    mode = arg.strip().lower() if arg.strip() else None
    if mode and mode not in ("gym", "rest"):
        ui.console.print("[red]Usage: daytype [gym|rest] (or just 'daytype' to toggle)[/red]")
        return
    updated = tracker.set_day_type(profile, mode=mode)
    label = "GYM DAY" if updated["day_type"] == "gym" else "REST DAY"
    ui.console.print(f"[bold bright_green]Today switched to {label}.[/bold bright_green]")
    show_status(profile)


def handle_undo(profile: dict[str, Any]) -> None:
    _, removed = tracker.remove_last_meal(profile)
    if not removed:
        ui.console.print("[yellow]No meals logged today to remove.[/yellow]")
        return
    ui.console.print(
        f"[yellow]Removed:[/yellow] {removed.get('summary') or removed.get('description')} "
        f"({removed.get('calories', 0)} kcal)"
    )
    show_status(profile)


def handle_profile(profile: dict[str, Any]) -> dict[str, Any]:
    ui.display_profile_summary(profile)
    if Confirm.ask("Update your profile and re-run the AI assessment?", default=False):
        return run_onboarding(existing=profile)
    return profile


def main() -> None:
    tracker.ensure_data_dirs()
    ui.print_banner()

    if not ai_coach.has_api_key():
        ui.console.print(
            "[yellow]Heads up:[/yellow] GEMINI_API_KEY is not configured in [bold].env[/bold]. "
            "Copy [bold].env.example[/bold] to [bold].env[/bold] and add your key for full AI features.\n"
        )

    profile = tracker.load_profile()
    if profile is None:
        profile = run_onboarding()
    else:
        show_status(profile)

    ui.print_help()

    while True:
        try:
            raw = Prompt.ask("\n[bold bright_green]coach>[/bold bright_green]").strip()
        except (KeyboardInterrupt, EOFError):
            ui.console.print("\n[bold cyan]Good work today. Stay consistent![/bold cyan]")
            break

        if not raw:
            continue

        parts = raw.split(maxsplit=1)
        cmd = parts[0].lower()
        arg = parts[1] if len(parts) > 1 else ""

        if cmd in ("quit", "exit", "q"):
            ui.console.print("[bold cyan]Good work today. Stay consistent![/bold cyan]")
            break
        elif cmd == "log":
            handle_log(profile, arg)
        elif cmd in ("status", "s"):
            show_status(profile)
        elif cmd in ("recommend", "rec"):
            handle_recommend(profile)
        elif cmd == "daytype":
            handle_daytype(profile, arg)
        elif cmd == "undo":
            handle_undo(profile)
        elif cmd == "profile":
            profile = handle_profile(profile)
        elif cmd in ("help", "h", "?"):
            ui.print_help()
        else:
            ui.console.print(
                f"[yellow]Unknown command '{cmd}'.[/yellow] Type [bold]help[/bold] to see commands, "
                f"or [bold]log {raw}[/bold] to log a meal."
            )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        ui.console.print(f"[bold red]Unexpected error:[/bold red] {exc}")
        sys.exit(1)
