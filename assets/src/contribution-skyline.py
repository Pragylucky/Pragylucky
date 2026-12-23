#!/usr/bin/env python3
"""Generate an animated 2D-to-3D contribution heatmap SVG."""

from datetime import date
from html import escape
from pathlib import Path
import re
from urllib.request import Request, urlopen


USERNAME = "Pragylucky"
OUTPUT = Path(__file__).resolve().parents[1] / "contribution-skyline.svg"
COLORS = ("#21262d", "#0e4429", "#006d32", "#26a641", "#39d353")
KEY_TIMES = "0;0.15;0.48;0.68;0.97;1"
KEY_SPLINES = ";".join(("0.42 0 0.58 1",) * 5)
ANIMATION = (
    f'dur="12s" repeatCount="indefinite" calcMode="spline" '
    f'keyTimes="{KEY_TIMES}" keySplines="{KEY_SPLINES}"'
)


def fetch_calendar():
    request = Request(
        f"https://github.com/users/{USERNAME}/contributions",
        headers={"User-Agent": "contribution-skyline-generator"},
    )
    with urlopen(request, timeout=30) as response:
        page = response.read().decode("utf-8")

    pattern = re.compile(
        r'<td\b[^>]*data-date="(\d{4}-\d{2}-\d{2})"'
        r'[^>]*data-level="([0-4])"[^>]*>.*?</td>\s*'
        r'<tool-tip\b[^>]*>(.*?)</tool-tip>',
        re.DOTALL,
    )
    cells = pattern.findall(page)
    total_match = re.search(
        r">\s*([\d,]+)\s*contributions\s+in the last year",
        page,
        re.IGNORECASE,
    )
    if not cells or not total_match:
        raise RuntimeError("Could not parse GitHub's contribution calendar.")

    start = date.fromisoformat(cells[0][0])
    calendar = {}
    for day_text, level_text, tooltip in cells:
        day = date.fromisoformat(day_text)
        week = (day - start).days // 7
        weekday = (day.weekday() + 1) % 7
        count_match = re.match(r"([\d,]+) contributions? on ", tooltip)
        count = int(count_match.group(1).replace(",", "")) if count_match else 0
        calendar[(week, weekday)] = (int(level_text), count, day)

    return (
        calendar,
        int(total_match.group(1).replace(",", "")),
        start,
        max(week for week, _ in calendar),
    )


def points(values):
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in values)


def morph_points(start, end):
    return (
        f'<animate attributeName="points" values="{points(start)};{points(start)};'
        f'{points(end)};{points(end)};{points(start)};{points(start)}" {ANIMATION}/>'
    )


def label_transform(x_2d, y_2d, x_3d, y_3d):
    return (
        f'transform="translate({x_3d:.2f} {y_3d:.2f})">'
        f'<animateTransform attributeName="transform" type="translate" '
        f'values="{x_2d:.2f} {y_2d:.2f};{x_2d:.2f} {y_2d:.2f};'
        f'{x_3d:.2f} {y_3d:.2f};{x_3d:.2f} {y_3d:.2f};'
        f'{x_2d:.2f} {y_2d:.2f};{x_2d:.2f} {y_2d:.2f}" {ANIMATION}/>'
    )


def render():
    calendar, total, start, last_week = fetch_calendar()
    width, height = 1000, 600
    two_d_x, two_d_y = 60.0, 184.0
    two_d_week, two_d_day, square = 17.2, 20.0, 14.5
    three_d_x, three_d_y = 102.0, 270.0
    three_d_week_x, three_d_week_y = 14.2, 5.2
    three_d_day_x, three_d_day_y = 7.1, -5.2
    active_days = sum(count > 0 for _, count, _ in calendar.values())
    max_count = max(count for _, count, _ in calendar.values()) or 1

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'role="img" aria-labelledby="title description">',
        "<title id=\"title\">GitHub contributions transform from a 2D calendar into a 3D skyline</title>",
        f'<desc id="description">{total} contributions across {active_days} active days. '
        "The calendar repeatedly transforms into an isometric skyline.</desc>",
        "<defs>",
        '<linearGradient id="background" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#0d1117"/><stop offset="1" stop-color="#101820"/>'
        "</linearGradient>",
        '<style>text{font-family:ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif}'
        '.title{font-size:15px;font-weight:650;letter-spacing:2px;fill:#8b949e}'
        '.total{font-size:25px;font-weight:650;fill:#f0f6fc}'
        '.sub{font-size:13px;fill:#8b949e}.month{font-size:12px;fill:#8b949e}'
        '.legend{font-size:12px;fill:#8b949e}'
        '@media(prefers-reduced-motion:reduce){animate,animateTransform{display:none}}</style>',
        "</defs>",
        '<rect width="1000" height="600" rx="18" fill="url(#background)"/>',
        '<rect x="1" y="1" width="998" height="598" rx="17" fill="none" stroke="#30363d"/>',
        '<text x="38" y="42" class="title">CONTRIBUTION SKYLINE</text>',
        f'<text x="38" y="80" class="total">{total:,} contributions</text>',
        f'<text x="38" y="104" class="sub">{active_days} active days · '
        "last year · 2D → 3D</text>",
    ]

    months_seen = set()
    month_labels = []
    for (week, weekday), (_, _, day) in sorted(calendar.items()):
        if weekday != 0:
            continue
        month = day.strftime("%b")
        if month in months_seen:
            continue
        months_seen.add(month)
        x_2d = two_d_x + week * two_d_week
        x_3d = three_d_x + week * three_d_week_x
        y_3d = three_d_y + week * three_d_week_y - 19
        month_labels.append(
            f'<text x="0" y="0" class="month" '
            f'{label_transform(x_2d, 131, x_3d, y_3d)}'
            f'{escape(month)}</text>'
        )

    for (week, weekday), (level, count, day) in sorted(calendar.items()):
        x_2d = two_d_x + week * two_d_week
        y_2d = two_d_y + weekday * two_d_day
        x_3d = three_d_x + week * three_d_week_x + weekday * three_d_day_x
        y_3d = (
            three_d_y
            + week * three_d_week_y
            + weekday * three_d_day_y
        )
        bar_height = 0 if count == 0 else 8 + 68 * (count / max_count) ** 0.5

        flat = ((0, 0), (square, 0), (square, square), (0, square))
        top = (
            (0, -bar_height),
            (14.2, -bar_height + 5.2),
            (21.3, -bar_height),
            (7.1, -bar_height - 5.2),
        )
        flat_side = ((0, 0),) * 4
        front = (
            (0, 0),
            (14.2, 5.2),
            (14.2, 5.2 - bar_height),
            (0, -bar_height),
        )
        side = (
            (14.2, 5.2),
            (21.3, 0),
            (21.3, -bar_height),
            (14.2, 5.2 - bar_height),
        )
        title = f"{count} contribution{'s' if count != 1 else ''} · {day:%b %-d, %Y}"
        color = COLORS[level]
        group_transform = f'transform="translate({x_3d:.2f} {y_3d:.2f})"'
        group_animation = (
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="{x_2d:.2f} {y_2d:.2f};{x_2d:.2f} {y_2d:.2f};'
            f'{x_3d:.2f} {y_3d:.2f};{x_3d:.2f} {y_3d:.2f};'
            f'{x_2d:.2f} {y_2d:.2f};{x_2d:.2f} {y_2d:.2f}" {ANIMATION}/>'
        )
        parts.extend(
            [
                f'<g {group_transform} data-date="{day.isoformat()}" '
                f'data-count="{count}">',
                group_animation,
                f"<title>{escape(title)}</title>",
                f'<polygon points="{points(top)}" fill="{color}">'
                f"{morph_points(flat, top)}</polygon>",
                f'<polygon points="{points(front)}" fill="{COLORS[max(0, level - 1)]}">'
                f"{morph_points(flat_side, front)}</polygon>",
                f'<polygon points="{points(side)}" fill="{COLORS[max(0, level - 2)]}">'
                f"{morph_points(flat_side, side)}</polygon>",
                "</g>",
            ]
        )

    parts.extend(month_labels)
    parts.extend(
        [
            '<text x="38" y="566" class="legend">LESS</text>',
        ]
    )
    for level, color in enumerate(COLORS):
        parts.append(
            f'<rect x="{82 + level * 22}" y="548" width="15" height="15" '
            f'rx="3" fill="{color}"/>'
        )
    parts.extend(
        [
            '<text x="198" y="566" class="legend">MORE</text>',
            '<text x="962" y="566" class="legend" text-anchor="end">'
            f'{start:%b %Y} — {date.today():%b %Y}</text>',
            "</svg>",
        ]
    )
    OUTPUT.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(
        f"Wrote {OUTPUT} ({total:,} contributions, "
        f"{active_days} active days, animated 2D ↔ 3D)."
    )


if __name__ == "__main__":
    render()
