"""Terminal UI rendering for Macro Coach using Rich."""

from __future__ import annotations

from typing import Any

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

console = Console()


def _progress_bar(pct: float, width: int = 24, color: str = "green") -> Text:
    filled = max(0, min(width, int(round((pct / 100.0) * width))))
    empty = width - filled
    bar = Text()
    bar.append("█" * filled, style=color)
    bar.append("░" * empty, style="grey37")
    return bar


def _meter_color(label: str, pct: float, goal: str) -> str:
    if pct > 110:
        return "bold red"
    if label == "Protein":
        if pct >= 85:
            return "bold green"
        if pct >= 55:
            return "cyan"
        return "yellow"
    if label == "Calories":
        if goal == "cut" and pct > 103:
            return "bold red"
        if 85 <= pct <= 105:
            return "bold green"
        if pct < 85:
            return "bright_blue"
        return "yellow"
    if 80 <= pct <= 108:
        return "green"
    if pct < 80:
        return "magenta" if label == "Fats" else "bright_cyan"
    return "yellow"


def print_banner() -> None:
    title = Text()
    title.append("MACRO COACH", style="bold bright_green")
    title.append("  |  No-Nonsense Gym Nutrition CLI", style="bold white")
    console.print(Panel(title, border_style="bright_green", padding=(0, 2)))


def print_help() -> None:
    table = Table(box=box.SIMPLE, show_header=True, header_style="bold cyan")
    table.add_column("Command", style="bold green", no_wrap=True)
    table.add_column("Action")
    table.add_row("log [meal]", "Log a meal in plain English (e.g. log 3 eggs and 2 rotis)")
    table.add_row("status (s)", "Show today's macro progress meters and logged meals")
    table.add_row("recommend (rec)", "Get gym-trainer meal suggestions for remaining macros")
    table.add_row("daytype [gym|rest]", "Toggle today between Gym Day and Rest Day")
    table.add_row("undo", "Remove the last logged meal from today")
    table.add_row("profile", "View your profile or re-run the AI assessment")
    table.add_row("help", "Show this command menu")
    table.add_row("quit (q)", "Exit Macro Coach")
    console.print(Panel(table, title="[bold]Commands[/bold]", border_style="cyan"))


def display_goal_advice(advice: dict[str, Any]) -> None:
    goal = advice.get("recommended_goal", "maintain").upper()
    color_map = {"CUT": "bold red", "BULK": "bold green", "MAINTAIN": "bold cyan"}
    body = Text()
    body.append("Recommended Goal: ", style="bold white")
    body.append(goal, style=color_map.get(goal, "bold yellow"))
    body.append("\n\n")
    body.append(advice.get("rationale", ""), style="white")
    if advice.get("focus_tip"):
        body.append("\n\nCoach Tip: ", style="bold yellow")
        body.append(advice["focus_tip"], style="italic white")
    console.print(Panel(body, title="[bold]AI Physique Assessment[/bold]", border_style="yellow"))


def display_profile_summary(profile: dict[str, Any]) -> None:
    gym_days = ", ".join(d.title() for d in profile.get("gym_days", [])) or "None"
    goal = profile.get("goal", "maintain").upper()

    info = Table(box=box.SIMPLE, show_header=False, padding=(0, 1))
    info.add_column("Field", style="bold cyan")
    info.add_column("Value", style="white")
    info.add_row("Weight / Height", f"{profile['weight_kg']} kg  /  {profile['height_cm']} cm")
    info.add_row("Age / Gender", f"{profile['age']}  /  {profile['gender'].title()}")
    info.add_row("Body Fat %", f"{profile['body_fat_pct']}%" if profile.get("body_fat_pct") else "Not specified")
    info.add_row("Active Goal", f"[bold]{goal}[/bold]")
    info.add_row("Workout Style", profile.get("workout_style", "strength").title())
    info.add_row("Gym Days", gym_days)
    if profile.get("physique_goal"):
        info.add_row("Physique Target", profile["physique_goal"])

    targets_table = Table(box=box.ROUNDED, show_header=True, header_style="bold white")
    targets_table.add_column("Day Mode", style="bold")
    targets_table.add_column("Calories", justify="right")
    targets_table.add_column("Protein", justify="right")
    targets_table.add_column("Carbs", justify="right")
    targets_table.add_column("Fats", justify="right")

    gd = profile["targets"]["gym_day"]
    rd = profile["targets"]["rest_day"]
    targets_table.add_row(
        "[bright_green]GYM DAY[/bright_green]",
        f"{gd['calories']} kcal",
        f"{gd['protein']} g",
        f"{gd['carbs']} g",
        f"{gd['fats']} g",
    )
    targets_table.add_row(
        "[bright_blue]REST DAY[/bright_blue]",
        f"{rd['calories']} kcal",
        f"{rd['protein']} g",
        f"{rd['carbs']} g",
        f"{rd['fats']} g",
    )

    console.print(Panel(info, title="[bold]Your Profile[/bold]", border_style="bright_green"))
    console.print(targets_table)


def display_parsed_meal(parsed: dict[str, Any]) -> None:
    items_table = Table(
        title=f"[bold green]Logged:[/bold green] {parsed.get('summary', 'Meal')}",
        box=box.SIMPLE_HEAVY,
        header_style="bold cyan",
    )
    items_table.add_column("Item", style="white")
    items_table.add_column("Portion", style="dim")
    items_table.add_column("Kcal", justify="right", style="bright_blue")
    items_table.add_column("P (g)", justify="right", style="green")
    items_table.add_column("C (g)", justify="right", style="cyan")
    items_table.add_column("F (g)", justify="right", style="magenta")

    for item in parsed.get("items", []):
        items_table.add_row(
            str(item.get("name", "")),
            str(item.get("portion", "")),
            str(item.get("calories", 0)),
            str(item.get("protein", 0)),
            str(item.get("carbs", 0)),
            str(item.get("fats", 0)),
        )

    items_table.add_section()
    items_table.add_row(
        "[bold]TOTAL[/bold]",
        "",
        f"[bold]{parsed.get('calories', 0)}[/bold]",
        f"[bold]{parsed.get('protein', 0)}[/bold]",
        f"[bold]{parsed.get('carbs', 0)}[/bold]",
        f"[bold]{parsed.get('fats', 0)}[/bold]",
    )
    console.print(items_table)


def display_dashboard(
    profile: dict[str, Any],
    log_data: dict[str, Any],
    targets: dict[str, int],
    totals: dict[str, int],
    remaining: dict[str, int],
    day_type: str,
    trainer_feedback: str | None = None,
) -> None:
    goal = profile.get("goal", "maintain").lower()
    mode_label = "GYM DAY" if day_type == "gym" else "REST DAY"
    mode_style = "bold black on bright_green" if day_type == "gym" else "bold white on blue"

    header = Text()
    header.append(f"Date: {log_data['date']}   ", style="bold white")
    header.append(f" {mode_label} ", style=mode_style)
    header.append(f"   Goal: {goal.upper()}   ", style="bold yellow")
    header.append(f"Meals: {len(log_data.get('meals', []))}", style="cyan")
    if log_data.get("day_type_overridden"):
        header.append("  (manual)", style="dim yellow")

    meters = Table(box=box.SIMPLE, show_header=True, header_style="bold white", expand=True, padding=(0, 1))
    meters.add_column("Macro", style="bold", width=9, no_wrap=True)
    meters.add_column("Progress", width=18, no_wrap=True)
    meters.add_column("Done / Target", justify="right", width=17, no_wrap=True)
    meters.add_column("Left", justify="right", width=11, no_wrap=True)
    meters.add_column("%", justify="right", width=5, no_wrap=True)

    rows = [
        ("Calories", "calories", "kcal"),
        ("Protein", "protein", "g"),
        ("Carbs", "carbs", "g"),
        ("Fats", "fats", "g"),
    ]
    for label, key, unit in rows:
        consumed = totals[key]
        target = max(1, targets[key])
        rem = remaining[key]
        pct = (consumed / target) * 100.0
        color = _meter_color(label, pct, goal)

        if rem >= 0:
            rem_text = f"[{color}]{rem} {unit}[/{color}]"
        else:
            rem_text = f"[bold red]+{abs(rem)} {unit}[/bold red]"

        meters.add_row(
            label,
            _progress_bar(pct, width=16, color=color),
            f"{consumed} / {target} {unit}",
            rem_text,
            f"[{color}]{pct:.0f}%[/{color}]",
        )

    console.print(Panel(meters, title=header, border_style="bright_green" if day_type == "gym" else "blue"))

    meals = log_data.get("meals", [])
    if meals:
        meal_table = Table(
            box=box.MINIMAL_DOUBLE_HEAD,
            show_header=True,
            header_style="bold dim",
            expand=True,
        )
        meal_table.add_column("Time", width=6, style="dim")
        meal_table.add_column("Meal", style="white")
        meal_table.add_column("Kcal", justify="right", width=7, style="bright_blue")
        meal_table.add_column("P", justify="right", width=5, style="green")
        meal_table.add_column("C", justify="right", width=5, style="cyan")
        meal_table.add_column("F", justify="right", width=5, style="magenta")
        for m in meals:
            meal_table.add_row(
                str(m.get("timestamp", "")),
                str(m.get("summary") or m.get("description", "")),
                str(m.get("calories", 0)),
                f"{m.get('protein', 0)}g",
                f"{m.get('carbs', 0)}g",
                f"{m.get('fats', 0)}g",
            )
        console.print(meal_table)

    if trainer_feedback:
        console.print(
            Panel(
                Text(trainer_feedback, style="white"),
                title="[bold yellow]Coach Says[/bold yellow]",
                border_style="yellow",
                padding=(0, 2),
            )
        )


def display_recommendations(recs: dict[str, Any], day_type: str, goal: str) -> None:
    mode = "GYM DAY" if day_type == "gym" else "REST DAY"
    table = Table(
        title=f"[bold bright_green]Next Meal Ideas[/bold bright_green] [dim]({mode} | {goal.upper()})[/dim]",
        box=box.ROUNDED,
        header_style="bold cyan",
        expand=True,
    )
    table.add_column("#", width=3, justify="center", style="bold yellow")
    table.add_column("Option", style="bold white")
    table.add_column("Est. Macros", width=26, style="green")
    table.add_column("Why It Fits", style="white")

    for idx, s in enumerate(recs.get("suggestions", []), start=1):
        macros = (
            f"{s.get('est_calories', 0)} kcal | "
            f"P:{s.get('est_protein', 0)}g "
            f"C:{s.get('est_carbs', 0)}g "
            f"F:{s.get('est_fats', 0)}g"
        )
        table.add_row(str(idx), str(s.get("name", "")), macros, str(s.get("why", "")))

    console.print(table)
