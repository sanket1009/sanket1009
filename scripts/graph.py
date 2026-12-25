"""Draw the last 26 weeks of GitHub contributions as an animated hexagon grid.

Runs in GitHub Actions with the built-in token. Standard library only.
"""
import datetime
import json
import math
import os
import sys
import urllib.request

WEEKS = 26
THEMES = {
    "dark": ["#161b22", "#0b4a6b", "#0a78a8", "#2ba6d9", "#64d2ff"],
    "light": ["#ebedf0", "#b5e0f5", "#6cc0e8", "#1f8fc4", "#0a5a86"],
}
TEXT = {"dark": "#9198a1", "light": "#59636e"}
FONT = "-apple-system,BlinkMacSystemFont,&quot;Segoe UI&quot;,Helvetica,Arial,sans-serif"
LEVELS = {
    "NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4,
}
QUERY = """query($login: String!) {
  user(login: $login) { contributionsCollection { contributionCalendar {
    weeks { firstDay contributionDays { weekday contributionLevel } }
  } } }
}"""


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"Bearer {token}", "User-Agent": "contribution-graph"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    if data.get("errors"):
        sys.exit(f"GitHub API error: {data['errors']}")
    calendar = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [
        (
            datetime.date.fromisoformat(w["firstDay"]),
            {d["weekday"]: LEVELS[d["contributionLevel"]] for d in w["contributionDays"]},
        )
        for w in calendar["weeks"]
    ]


def hexagon(x, y, r, fill, extra=""):
    pts = " ".join(
        f"{x + r * math.cos(math.pi / 3 * k + math.pi / 6):.1f},"
        f"{y + r * math.sin(math.pi / 3 * k + math.pi / 6):.1f}"
        for k in range(6)
    )
    return f'<polygon points="{pts}" fill="{fill}"{extra}/>'


def draw(weeks, colors, text):
    weeks = weeks[-WEEKS:]
    r = 17.2
    w = r * math.sqrt(3)
    left, top = 56, 46
    out = []

    # A month is labelled above the first week that starts in it.
    # A partial first month is skipped when the next label would touch it.
    months = [
        (i, day) for i, (day, _) in enumerate(weeks)
        if i == 0 or day.month != weeks[i - 1][0].month
    ]
    if len(months) > 1 and months[1][0] < 2:
        months.pop(0)
    for i, day in months:
        out.append(f'<text x="{left + i * w - w / 2:.1f}" y="17">{day:%b}</text>')
    for day, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="0" y="{top + day * r * 1.5 + 5:.1f}">{name}</text>')

    for i, (_, week) in enumerate(weeks):
        for day, level in sorted(week.items()):
            x = left + i * w + (w / 2 if day % 2 else 0)
            y = top + day * r * 1.5
            wave = ""
            if level:
                wave = f' class="w" style="animation-delay:{-4.5 + (i + day / 2) * 0.12:.2f}s"'
            out.append(hexagon(x, y, r - 1.8, colors[level], wave))

    out.append('<text x="676" y="245" text-anchor="end">Less</text>')
    for k, color in enumerate(colors):
        out.append(hexagon(694 + k * 21, 240, 9.5, color))
    out.append('<text x="796" y="245">More</text>')
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 256" role="img" '
        f'aria-label="GitHub contributions, {weeks[0][0]:%B %Y} to {weeks[-1][0]:%B %Y}" '
        f'font-family="{FONT}" font-size="15" fill="{text}">'
        "<style>.w{animation:w 4.5s ease-in-out infinite}"
        "@keyframes w{0%,60%,100%{opacity:1}30%{opacity:.3}}"
        "@media(prefers-reduced-motion:reduce){.w{animation:none}}</style>"
        + "".join(out) + "</svg>\n"
    )


def save(weeks):
    folder = os.path.join(os.path.dirname(__file__), "..", "assets")
    for name, colors in THEMES.items():
        with open(os.path.join(folder, f"graph-{name}.svg"), "w") as f:
            f.write(draw(weeks, colors, TEXT[name]))


if __name__ == "__main__":
    save(fetch(os.environ["GH_LOGIN"], os.environ["GITHUB_TOKEN"]))
