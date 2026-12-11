"""Generates dark_mode.svg and light_mode.svg: a neofetch-style profile card.

Fetches live numbers from the GitHub GraphQL API (needs a token in GH_TOKEN),
then draws the ASCII portrait (ascii_dark.txt / ascii_light.txt) next to the info lines.
Uses only the Python standard library, so the workflow needs no installs.
"""
import json
import os
import urllib.request
from datetime import date, datetime, timedelta, timezone
from html import escape

USER = "nun-es"
WIDTH = 60  # characters in each info line, so the dots line up on the right

# ---------- GitHub data ----------

def graphql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {os.environ['GH_TOKEN']}"},
    )
    with urllib.request.urlopen(req) as resp:
        body = json.load(resp)
    if "errors" in body:
        raise RuntimeError(body["errors"])
    return body["data"]


def fetch_stats():
    data = graphql(
        """query($login: String!) {
          user(login: $login) {
            createdAt
            followers { totalCount }
            repositoriesContributedTo(includeUserRepositories: false) { totalCount }
            repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC) {
              totalCount
              nodes { stargazerCount }
            }
          }
        }""",
        {"login": USER},
    )["user"]

    # contributionsCollection covers at most one year, so sum year by year
    created = datetime.fromisoformat(data["createdAt"].replace("Z", "+00:00"))
    now = datetime.now(timezone.utc)
    commits = 0
    for year in range(created.year, now.year + 1):
        start = max(created, datetime(year, 1, 1, tzinfo=timezone.utc))
        end = min(now, datetime(year, 12, 31, 23, 59, 59, tzinfo=timezone.utc))
        commits += graphql(
            """query($login: String!, $from: DateTime!, $to: DateTime!) {
              user(login: $login) {
                contributionsCollection(from: $from, to: $to) { totalCommitContributions }
              }
            }""",
            {"login": USER, "from": start.isoformat(), "to": end.isoformat()},
        )["user"]["contributionsCollection"]["totalCommitContributions"]

    return {
        "created": created.date(),
        "repos": data["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in data["repositories"]["nodes"]),
        "contributed": data["repositoriesContributedTo"]["totalCount"],
        "followers": data["followers"]["totalCount"],
        "commits": commits,
    }


def uptime(since):
    """Time since the GitHub account was created, as 'X years, Y months, Z days'."""
    today = date.today()
    years = today.year - since.year
    months = today.month - since.month
    days = today.day - since.day
    if days < 0:
        months -= 1
        # borrow the number of days in the previous month
        days += (today.replace(day=1) - timedelta(days=1)).day
    if months < 0:
        years -= 1
        months += 12
    plural = lambda n, word: f"{n} {word}{'s' if n != 1 else ''}"
    return f"{plural(years, 'year')}, {plural(months, 'month')}, {plural(days, 'day')}"

# ---------- Card lines ----------
# Each line is a list of (css_class, text) pieces.

def entry(key, value):
    """'. Key: ........ value' padded with dots up to WIDTH."""
    dots = WIDTH - len(key) - len(value) - 6
    return [("cc", ". "), ("key", key), ("cc", ":"),
            ("cc", " " + "." * dots + " "), ("value", value)]


def header(title):
    return [("cc", title + " " + "-" * (WIDTH - len(title) - 1))]


def stats_line(left_key, left_value, right_key, right_value, half=34):
    """Two entries on one line: '. Repos: .... 11 | Stars: ..... 0'."""
    left = entry(left_key, left_value)
    left[3] = ("cc", " " + "." * (half - len(left_key) - len(left_value) - 6) + " ")
    right_dots = WIDTH - half - len(right_key) - len(right_value) - 6
    return left + [("cc", " | "), ("key", right_key), ("cc", ":"),
                   ("cc", " " + "." * right_dots + " "), ("value", right_value)]


def build_lines(s):
    blank = [("cc", ". ")]
    return [
        header("igor@nunes"),
        entry("OS", "Windows, Linux (WSL), Android"),
        entry("Uptime", uptime(s["created"])),
        entry("Host", "Crato, Ceara, Brasil"),
        entry("Kernel", "Back-end Developer"),
        entry("IDE", "IntelliJ IDEA, VS Code"),
        blank,
        entry("Languages.Programming", "Java, Kotlin, Dart, PHP"),
        entry("Languages.Computer", "SQL, HTML, CSS, YAML"),
        entry("Languages.Real", "Portuguese, English (loading)"),
        blank,
        entry("Hobbies.Board", "Chess (losing to Stockfish)"),
        entry("Hobbies.Games", "Valorant (one more match)"),
        blank,
        header("- Contact"),
        entry("Email", "igornunesle@gmail.com"),
        entry("LinkedIn", "igorn-unes"),
        entry("Portfolio", "portfolio-cm5v.vercel.app"),
        blank,
        header("- GitHub Stats"),
        stats_line("Repos", f"{s['repos']} {{Contributed: {s['contributed']}}}",
                   "Stars", str(s["stars"])),
        stats_line("Commits", f"{s['commits']:,}", "Followers", str(s["followers"])),
    ]

# ---------- SVG ----------

THEMES = {
    "dark": {"bg": "#161b22", "text": "#c9d1d9", "key": "#ffa657",
             "value": "#a5d6ff", "cc": "#616e7f"},
    "light": {"bg": "#f6f8fa", "text": "#24292f", "key": "#953800",
              "value": "#0a3069", "cc": "#c2cfde"},
}


def render(theme, ascii_art, lines):
    c = THEMES[theme]
    line_h = 20
    rows = max(len(ascii_art), len(lines))
    height = rows * line_h + 40
    art = "\n".join(
        f'<tspan x="15" y="{30 + i * line_h}">{escape(row)}</tspan>'
        for i, row in enumerate(ascii_art)
    )
    info = "\n".join(
        f'<tspan x="490" y="{30 + i * line_h}">'
        + "".join(f'<tspan class="{cls}">{escape(text)}</tspan>' for cls, text in pieces)
        + "</tspan>"
        for i, pieces in enumerate(lines)
    )
    return f"""<?xml version='1.0' encoding='UTF-8'?>
<svg xmlns="http://www.w3.org/2000/svg" font-family="ConsolasFallback,Consolas,'Courier New',monospace" width="1120px" height="{height}px" font-size="16px">
<style>
@font-face {{ src: local('Consolas'), local('Consolas Bold'); font-family: 'ConsolasFallback'; font-display: swap; -webkit-size-adjust: 109%; size-adjust: 109%; }}
.key {{fill: {c['key']};}}
.value {{fill: {c['value']};}}
.cc {{fill: {c['cc']};}}
text, tspan {{white-space: pre;}}
</style>
<rect width="1120px" height="{height}px" fill="{c['bg']}" rx="15"/>
<text x="15" y="30" fill="{c['text']}" class="ascii">
{art}
</text>
<text x="490" y="30" fill="{c['text']}">
{info}
</text>
</svg>
"""


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    lines = build_lines(fetch_stats())
    for theme in THEMES:
        # light text on dark needs a different portrait than dark text on light
        with open(os.path.join(here, f"ascii_{theme}.txt"), encoding="utf-8") as f:
            ascii_art = f.read().rstrip("\n").split("\n")
        with open(os.path.join(here, f"{theme}_mode.svg"), "w", encoding="utf-8") as f:
            f.write(render(theme, ascii_art, lines))


if __name__ == "__main__":
    main()
