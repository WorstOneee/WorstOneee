#!/usr/bin/env python3
import datetime
import html
import json
import os
import urllib.request
from pathlib import Path

USER = "WorstOneee"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ASSETS = Path("assets")
ASSETS.mkdir(exist_ok=True)

def api(url, payload=None):
    headers = {"Accept":"application/vnd.github+json", "User-Agent":"profile-activity"}
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    data = json.dumps(payload).encode() if payload is not None else None
    if data:
        headers["Content-Type"] = "application/json"
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=25) as response:
        return json.load(response)

def svg_header(label, height):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="{height}" '
        f'viewBox="0 0 900 {height}" font-family="monospace" role="img">\n'
        f'<title>{html.escape(label)}</title>\n'
        f'<rect width="900" height="{height}" rx="8" fill="#0b1631"/>\n'
    )


def create_stats(profile, repos, year):
    stats = [
        ("Public repos", profile.get("public_repos", 0)),
        ("Stars", sum(int(r.get("stargazers_count", 0)) for r in repos)),
        ("Followers", profile.get("followers", 0)),
        ("Contributions", year if year is not None else "—"),
    ]
    result = svg_header("Public repositories, stars, followers and yearly contributions", 108)
    for i, (label, value) in enumerate(stats):
        x = 114 + i * 224
        color = "#ffbd76" if i == 3 else "#fff6df"
        result += (
            f'<text x="{x}" y="52" font-size="36" font-weight="bold" '
            f'text-anchor="middle" fill="{color}">{value}</text>\n'
            f'<text x="{x}" y="83" font-size="20" text-anchor="middle" '
            f'fill="#b4e5f8">{label}</text>\n'
        )
    (ASSETS / "github-stats.svg").write_text(result + "</svg>\n", encoding="utf-8")


def create_graph(weekly, title, subtitle):
    result = svg_header(title, 172)
    result += f'<text x="26" y="36" font-size="21" fill="#fff6df">{html.escape(subtitle)}</text>\n'
    peak = max([1] + weekly)
    gap = 848 / max(len(weekly), 1)
    width = min(22, int(gap * .68))
    for i, count in enumerate(weekly):
        x = round(26 + i * gap + (gap - width) / 2)
        height = max(2, round(88 * count / peak))
        color = "#ffbd76" if count == peak else "#8dd7f5" if count else "#304973"
        result += (
            f'<rect x="{x}" y="{144-height}" width="{width}" height="{height}" fill="{color}">'
            f'<title>Week {i + 1}: {count}</title></rect>\n'
        )
    (ASSETS / "github-activity.svg").write_text(result + "</svg>\n", encoding="utf-8")


def main():
    profile = api("https://api.github.com/users/"+USER)
    repos=[]
    for page in range(1,8):
        batch = api("https://api.github.com/users/%s/repos?type=owner&per_page=100&page=%d"%(USER,page))
        repos.extend(batch)
        if len(batch)<100: break
    yearly = None
    try:
        query = "query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}"
        result = api("https://api.github.com/graphql",{"query":query,"variables":{"login":USER}})
        if result.get("errors"):
            raise ValueError(result["errors"])
        cal=result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        weekly=[sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]
        yearly=cal["totalContributions"]
        graph_title="GitHub Contributions"
        graph_subtitle="Weekly contributions · past year"
    except Exception as e:
        print("Contributions API fallback:",str(e)[:250])
        today = datetime.datetime.now(datetime.timezone.utc).date()
        weekly = [0]*12
        try:
            for page in range(1,4):
                batch=api("https://api.github.com/users/%s/events/public?per_page=100&page=%d"%(USER,page))
                for event in batch:
                    date=datetime.date.fromisoformat(event["created_at"][:10])
                    idx=11-(today-date).days//7
                    if 0<=idx<12: weekly[idx]+=1
                if len(batch)<100: break
        except Exception as e2:
            print("Public event fallback:",str(e2)[:250])
        graph_title="Public GitHub Activity"
        graph_subtitle="Weekly public events · past 12 weeks"
    create_stats(profile,repos,yearly)
    create_graph(weekly,graph_title,graph_subtitle)

if __name__=="__main__":
    main()
