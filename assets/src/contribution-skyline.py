#!/usr/bin/env python3
"""Generate a static isometric contribution heatmap for the profile README."""

from datetime import date
from html import escape
import re
from urllib.request import Request, urlopen
from pathlib import Path


USERNAME = "Pragylucky"
OUTPUT = Path(__file__).resolve().parents[1] / "contribution-skyline.svg"
COLORS = {
    0: ("#21262d", "#171b22", "#2d333b"),
    1: ("#0e4429", "#0a3520", "#17633b"),
    2: ("#006d32", "#005528", "#078441"),
    3: ("#26a641", "#1d8735", "#37bf52"),
    4: ("#39d353", "#2aa940", "#56e66a"),
}


def fetch_calendar():
    request = Request(
        f"https://github.com/users/{USERNAME}/contributions",
        headers={"User-Agent": "contribution-skyline-generator"},
    )
    with urlopen(request, timeout=30) as response:
        page = response.read().decode("utf-8")

    cells = re.findall(
        r'<td\b[^>]*data-date="(\d{4}-\d{2}-\d{2})"'
        r'[^>]*data-level="([0-4])"',
        page,
    )
    total_match = re.search(
        r">\s*(\d+)\s*contributions\s+in the last year",
        page,
        re.IGNORECASE,
    )
    if not cells or not total_match:
        raise RuntimeError("Could not parse GitHub's contribution calendar.")

    start = min(date.fromisoformat(day) for day, _ in cells)
    calendar = {}
    for day, level in cells:
        current = date.fromisoformat(day)
        week = (current - start).days // 7
        weekday = (current.weekday() + 1) % 7
        calendar[(week, weekday)] = int(level)
    return calendar, int(total_match.group(1)), start, max(week for week, _ in calendar)


def polygon(points, color):
    coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polygon points="{coords}" fill="{color}"/>'


def render():
    calendar, total, start, last_week = fetch_calendar()
    width, height = 1000, 380
    cell_width, depth_x, depth_y = 11.5, 6.0, 6.5
    week_x, week_y = 16.0, 0.18
    origin_x, baseline_y = 70.0, 276.0
    active_days = sum(level > 0 for level in calendar.values())
    month_labels = []
    seen_months = set()
    for (week, weekday), _ in sorted(calendar.items()):
        if weekday != 0:
            continue
        day = date.fromordinal(start.toordinal() + week * 7)
        month = day.strftime("%b")
        if month not in seen_months:
            seen_months.add(month)
            month_labels.append(
                f'<text x="{origin_x + week * week_x:.1f}" y="128" '
                f'class="month">{escape(month)}</text>'
            )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{total} GitHub contributions in the last year, '
        f'shown as a static 3D heatmap">',
        "<defs>",
        '<linearGradient id="background" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#0d1117"/><stop offset="1" stop-color="#111b2b"/>'
        "</linearGradient>",
        '<linearGradient id="glow" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#39d353" stop-opacity=".16"/>'
        '<stop offset="1" stop-color="#39d353" stop-opacity="0"/>'
        "</linearGradient>",
        '<style>text{font-family:ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif}'
        '.title{font-size:20px;font-weight:700;fill:#e6edf3;letter-spacing:.04em}'
        '.sub{font-size:13px;fill:#9da7b3}.month{font-size:11px;fill:#7d8590}'
        '.foot{font-size:11px;fill:#7d8590}.legend{font-size:10px;fill:#9da7b3}</style>',
        "</defs>",
        f'<rect width="{width}" height="{height}" rx="16" fill="url(#background)"/>',
        '<rect x="0" y="0" width="1000" height="150" rx="16" fill="url(#glow)"/>',
        '<text x="34" y="43" class="title">GITHUB CONTRIBUTION SKYLINE</text>',
        f'<text x="34" y="68" class="sub">{total} contributions · '
        f'{active_days} active days · last year</text>',
        *month_labels,
    ]

    for week in range(last_week + 1):
        for weekday in range(7):
            level = calendar.get((week, weekday))
            if level is None:
                continue
            x = origin_x + week * week_x + weekday * depth_x
            y = baseline_y + week * week_y + weekday * depth_y
            block_height = 4 + level * 6
            top = y - block_height
            top_color, side_color, front_color = COLORS[level]
            a = (x, top)
            b = (x + cell_width, top)
            c = (x + cell_width + depth_x, top + depth_y)
            d = (x + depth_x, top + depth_y)
            parts.extend(
                [
                    polygon(
                        [b, c, (c[0], c[1] + block_height), (b[0], b[1] + block_height)],
                        side_color,
                    ),
                    polygon(
                        [a, d, (d[0], d[1] + block_height), (a[0], a[1] + block_height)],
                        front_color,
                    ),
                    polygon([a, b, c, d], top_color),
                ]
            )

    parts.extend(
        [
            '<text x="34" y="350" class="foot">Static snapshot · '
            f'{start.isoformat()}—{date.today().isoformat()}</text>',
            '<g transform="translate(760 342)">',
            '<text x="0" y="8" class="legend">Less</text>',
        ]
    )
    for level in range(5):
        parts.append(
            f'<rect x="{38 + level * 19}" y="-3" width="13" height="13" '
            f'rx="2" fill="{COLORS[level][0]}"/>'
        )
    parts.extend(
        [
            '<text x="142" y="8" class="legend">More</text>',
            "</g>",
            "</svg>",
        ]
    )
    OUTPUT.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT} ({total} contributions, {active_days} active days).")


if __name__ == "__main__":
    render()
