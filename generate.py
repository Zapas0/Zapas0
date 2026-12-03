"""Builds the neon profile cards in assets/ from public GitHub data.

The workflow in .github/workflows/profile.yml runs this every day.
Locally: python generate.py  (set GITHUB_TOKEN to also get the contribution count)
"""

import base64
import json
import os
import urllib.request
from datetime import datetime
from html import escape
from pathlib import Path

USER = "Zapas0"
ROLE = "Data engineer · Databricks · Spark · dbt"
MAX_PROJECTS = 6
OUT = Path(__file__).parent / "assets"

CYAN = "#00f0ff"
PINK = "#ff2bd6"
BG = "#0b0b16"
TEXT = "#e8e8f5"
DIM = "#8a8aa8"

LANG_COLORS = {
    "Python": "#3572A5",
    "Jupyter Notebook": "#DA5B0B",
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "HTML": "#e34c26",
    "Dockerfile": "#384d54",
}

# shared <defs>: border gradient, glow filter, animations
DEFS = f"""<defs>
  <linearGradient id="edge" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{CYAN}"/>
    <stop offset="1" stop-color="{PINK}"/>
  </linearGradient>
  <linearGradient id="scanline" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{CYAN}" stop-opacity="0"/>
    <stop offset="0.5" stop-color="{CYAN}" stop-opacity="0.12"/>
    <stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
  </linearGradient>
  <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
    <feGaussianBlur stdDeviation="3" result="blur"/>
    <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
</defs>
<style>
  text {{ font-family: 'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif; fill: {TEXT}; }}
  .mono {{ font-family: 'Cascadia Code', Consolas, 'Courier New', monospace; }}
  .dim {{ fill: {DIM}; }}
  .cyan {{ fill: {CYAN}; }}
  .pink {{ fill: {PINK}; }}
  .pulse {{ animation: pulse 3s ease-in-out infinite; }}
  .scan {{ animation: scan 5s linear infinite; }}
  @keyframes pulse {{ 0%, 100% {{ opacity: .55; }} 50% {{ opacity: 1; }} }}
  @keyframes scan {{ from {{ transform: translateY(-60px); }} to {{ transform: translateY(100%); }} }}
</style>"""


def fetch(url, token=None, body=None):
    headers = {"User-Agent": USER, "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def get_json(url, token=None, body=None):
    return json.loads(fetch(url, token, body))


def contributions(token):
    # needs a token: the GraphQL API doesn't take anonymous calls
    if not token:
        return None
    query = """query($login: String!) {
      user(login: $login) { contributionsCollection { contributionCalendar { totalContributions } } }
    }"""
    data = get_json("https://api.github.com/graphql", token, {"query": query, "variables": {"login": USER}})
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]


def avatar_data_uri(url):
    # GitHub shows README SVGs as images, and images can't load other files,
    # so the avatar has to be inside the SVG
    png = fetch(url + "&s=240")
    return "data:image/png;base64," + base64.b64encode(png).decode()


def frame(width, height, inner):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
{DEFS}
<clipPath id="card"><rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="18"/></clipPath>
<rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="18" fill="{BG}"/>
<g clip-path="url(#card)"><rect class="scan" x="0" y="0" width="{width}" height="60" fill="url(#scanline)"/></g>
<rect class="pulse" x="2" y="2" width="{width - 4}" height="{height - 4}" rx="18" fill="none" stroke="url(#edge)" stroke-width="2" filter="url(#glow)"/>
{inner}
</svg>
"""


def hero_svg(user, repos, stars, contribs, avatar):
    stats = [(len(repos), "repos"), (stars, "stars"), (user["followers"], "followers")]
    if contribs is not None:
        stats.append((contribs, "contributions this year"))

    cells = []
    x = 250
    for value, label in stats:
        cells.append(f'<text x="{x}" y="168" font-size="26" font-weight="700" class="cyan" filter="url(#glow)">{value}</text>')
        cells.append(f'<text x="{x}" y="190" font-size="12" class="dim">{escape(label)}</text>')
        x += 120

    name = escape(user.get("name") or user["login"])
    inner = f"""<clipPath id="avatar"><circle cx="130" cy="120" r="76"/></clipPath>
<image x="54" y="44" width="152" height="152" clip-path="url(#avatar)" xlink:href="{avatar}" href="{avatar}"/>
<circle class="pulse" cx="130" cy="120" r="80" fill="none" stroke="url(#edge)" stroke-width="3" filter="url(#glow)"/>
<text x="250" y="80" font-size="36" font-weight="700" filter="url(#glow)">{name}</text>
<text x="250" y="112" font-size="16" class="mono pink">&gt; {escape(ROLE)}</text>
{chr(10).join(cells)}"""
    return frame(800, 240, inner)


def projects_svg(repos):
    cards = []
    for i, repo in enumerate(repos[:MAX_PROJECTS]):
        x = 24 + (i % 2) * 388
        y = 24 + (i // 2) * 108
        lang = repo["language"] or "—"
        color = LANG_COLORS.get(lang, DIM)
        updated = datetime.strptime(repo["pushed_at"][:10], "%Y-%m-%d").strftime("%b %Y")
        desc = escape((repo["description"] or "")[:52])
        cards.append(f"""<g transform="translate({x},{y})">
  <rect width="364" height="88" rx="12" fill="#12122a" stroke="{CYAN}" stroke-opacity=".35"/>
  <text x="18" y="32" font-size="17" font-weight="600" class="mono cyan">{escape(repo["name"])}</text>
  <text x="18" y="54" font-size="12" class="dim">{desc}</text>
  <circle cx="24" cy="72" r="5" fill="{color}"/>
  <text x="36" y="76" font-size="12" class="dim">{escape(lang)}</text>
  <text x="346" y="76" font-size="12" class="dim" text-anchor="end">★ {repo["stargazers_count"]} · {updated}</text>
</g>""")

    rows = (min(len(repos), MAX_PROJECTS) + 1) // 2
    return frame(800, 24 + rows * 108 + 4, "\n".join(cards))


def social_svg(user):
    url = f"github.com/{user['login']}"
    inner = f"""<text x="400" y="42" font-size="14" class="dim" text-anchor="middle">find me on</text>
<text x="400" y="72" font-size="22" font-weight="600" class="mono cyan" text-anchor="middle" filter="url(#glow)">{escape(url)}</text>"""
    return frame(800, 100, inner)


def main():
    token = os.environ.get("GITHUB_TOKEN")
    user = get_json(f"https://api.github.com/users/{USER}", token)
    repos = get_json(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed", token)
    repos = [r for r in repos if not r["fork"] and r["name"].lower() != USER.lower()]
    stars = sum(r["stargazers_count"] for r in repos)

    OUT.mkdir(exist_ok=True)
    avatar = avatar_data_uri(user["avatar_url"])
    (OUT / "hero.svg").write_text(hero_svg(user, repos, stars, contributions(token), avatar), encoding="utf-8")
    (OUT / "projects.svg").write_text(projects_svg(repos), encoding="utf-8")
    (OUT / "social.svg").write_text(social_svg(user), encoding="utf-8")
    print(f"Wrote 3 cards for {USER}: {len(repos)} repos, {stars} stars")


if __name__ == "__main__":
    main()
