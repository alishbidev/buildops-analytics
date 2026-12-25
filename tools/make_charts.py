"""Draws the charts on the front page from the finished tables. Run it after "python -m buildops run"."""
from html import escape
from pathlib import Path

import duckdb

from buildops.config import DATABASE

IMAGES = Path(__file__).parents[1] / "docs" / "images"
COUNTED, OTHER, INK, MUTED = "#2a78d6", "#b9b8b0", "#1f1f1d", "#5f5e58"
WIDTH, LEFT, LONGEST, ROW = 820, 200, 480, 38

GROWTH = """
    select case when last_budget < first_budget * 0.9 then 1 when last_budget <= first_budget * 1.1 then 2
                when last_budget <= first_budget * 1.5 then 3 when last_budget <= first_budget * 2 then 4
                else 5 end as step, count(*)
    from marts.fct_budget_growth where is_comparable group by step order by step"""
DELAY = """
    select case when days_moved < -30 then 1 when days_moved <= 30 then 2 when days_moved <= 365 then 3
                when days_moved <= 730 then 4 else 5 end as step, count(*)
    from marts.fct_schedule_delays where is_comparable group by step order by step"""


def draw(title: str, subtitle: str, bars: list[tuple[str, int, bool]]) -> str:
    """A bar chart as SVG. Counted bars, the ones the title is about, are blue."""
    total, highest = sum(bar[1] for bar in bars), max(bar[1] for bar in bars)
    height = 104 + ROW * len(bars)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" role="img" '
        f'aria-label="{escape(title)}" font-family="Segoe UI, Helvetica, Arial, sans-serif">',
        f'<rect width="{WIDTH}" height="{height}" rx="8" fill="#ffffff"/>',
        f'<text x="24" y="38" font-size="20" font-weight="600" fill="{INK}">{escape(title)}</text>',
        f'<text x="24" y="62" font-size="14" fill="{MUTED}">{escape(subtitle)}</text>',
    ]
    for place, (label, count, counted) in enumerate(bars):
        top, length = 84 + place * ROW, max(4, count / highest * LONGEST)
        parts += [
            f'<text x="{LEFT - 12}" y="{top + 18}" font-size="14" text-anchor="end" '
            f'fill="{INK}">{escape(label)}</text>',
            f'<rect x="{LEFT}" y="{top}" width="{length:.1f}" height="26" rx="4" '
            f'fill="{COUNTED if counted else OTHER}"/>',
            f'<text x="{LEFT + length + 10:.1f}" y="{top + 18}" font-size="14" fill="{INK}">{count:,} '
            f'<tspan fill="{MUTED}">({count / total:.0%})</tspan></text>',
        ]
    return "\n".join([*parts, "</svg>", ""])


def main() -> None:
    with duckdb.connect(str(DATABASE), read_only=True) as tables:
        growth, delay = dict(tables.execute(GROWTH).fetchall()), dict(tables.execute(DELAY).fetchall())
    IMAGES.mkdir(parents=True, exist_ok=True)
    for name, steps, labels, what, title in (
        ("cost-growth", growth,
         ["Fell more than 10%", "Within 10%", "Grew 10% to 50%", "Grew 50% to 100%", "More than doubled"],
         "projects, first against last budget in the reports", "of projects grew by more than 10%"),
        ("delays", delay,
         ["Over 30 days earlier", "Within 30 days", "31 days to 1 year later", "1 to 2 years later",
          "Over 2 years later"],
         "schedules, first against last completion date in the reports", "of schedules moved more than 30 days later"),
    ):
        bars = [(label, steps.get(step, 0), step > 2) for step, label in enumerate(labels, 1)]
        total, counted = sum(bar[1] for bar in bars), sum(bar[1] for bar in bars if bar[2])
        picture = draw(f"{counted / total:.0%} {title}", f"{total:,} {what}", bars)
        (IMAGES / f"{name}.svg").write_text(picture, encoding="utf-8", newline="\n")
        print(f"{name}: {counted:,} of {total:,}")


if __name__ == "__main__":
    main()
