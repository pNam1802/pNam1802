"""Draw assets/heatmap.svg from the real contribution calendar and refresh the follower counts in assets/hero.svg."""
import json, os, re, sys, urllib.request
from datetime import date, timedelta

COL = ["#26110a", "#5e1a08", "#b3360f", "#ff6a1f", "#ffc27a"]
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def update_hero(user, token):
    # REST matches the numbers on the profile page; GraphQL leaves some accounts out
    req = urllib.request.Request(f"https://api.github.com/users/{user}", headers={"Authorization": f"Bearer {token}"})
    info = json.load(urllib.request.urlopen(req, timeout=30))
    with open("assets/hero.svg", encoding="utf-8") as f:
        svg = f.read()
    for key in ("followers", "following"):
        svg = re.sub(rf'(id="{key}">)[^<]*', rf"\g<1>{info[key]:,}", svg)
    with open("assets/hero.svg", "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)


def fetch(user, token):
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{date weekday contributionLevel}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": q, "variables": {"u": user}}).encode(),
        {"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get("errors"):
        sys.exit(data["errors"])
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [[(d["date"], d["weekday"], LEVEL[d["contributionLevel"]]) for d in w["contributionDays"]] for w in cal["weeks"]]
    return days, f'{cal["totalContributions"]:,} contributions in the last year'


def blank():
    start = date.today() - timedelta(days=date.today().isoweekday() % 7 + 52 * 7)
    weeks = [[((start + timedelta(days=7 * w + d)).isoformat(), d, 0) for d in range(7)] for w in range(53)]
    return weeks, "waiting for first sync"


def draw(weeks, note, user):
    P, X, Y = 15, 46, 66
    out, last = [], None
    for i, w in enumerate(weeks):
        x = X + i * P
        month = date.fromisoformat(w[0][0]).strftime("%b")
        if month != last and i < len(weeks) - 2:
            if last is not None or date.fromisoformat(w[0][0]).day < 15:
                out.append(f'<text x="{x}" y="58" class="m">{month}</text>')
            last = month
        cells = "".join(f'<rect x="{x}" y="{Y + d * P}" width="12" height="12" rx="2.5" fill="{COL[l]}"/>' for _, d, l in w)
        out.append(f'<g class="w" style="animation-delay:{i * .03:.2f}s,{2 + i * .05:.2f}s">{cells}</g>')
    for d, n in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="14" y="{Y + d * P + 10}" class="m">{n}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 210" width="860" height="210" role="img" aria-label="GitHub activity: {note}">
<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"DejaVu Sans Mono",monospace;font-size:12px;fill:#ff6a1f}}
.m{{font-size:11px;fill:#b98469}}
.w{{animation:in .4s ease-out both,wave 6s ease-in-out infinite}}
@keyframes in{{from{{opacity:0;transform:translateY(-14px)}}to{{opacity:1;transform:none}}}}
@keyframes wave{{0%,16%,100%{{fill-opacity:1}}8%{{fill-opacity:.45}}}}
@media (prefers-reduced-motion:reduce){{.w{{animation:none}}}}
</style>
<rect x="1" y="1" width="858" height="208" rx="10" fill="#140705" stroke="#b3360f" stroke-width="1.5"/>
<text x="14" y="26">{user}@github:~$ activity --year</text><path d="M1 38H859" stroke="#5e1a08"/>
{"".join(out)}
<text x="14" y="195">&gt; github activity heatmap // {note}</text>
</svg>'''


if __name__ == "__main__":
    user, token = os.environ.get("GH_USER", "pNam1802"), os.environ.get("GITHUB_TOKEN")
    weeks, note = fetch(user, token) if token else blank()
    if token:
        update_hero(user, token)
    os.makedirs("assets", exist_ok=True)
    with open("assets/heatmap.svg", "w", encoding="utf-8") as f:
        f.write(draw(weeks, note, user))
