import json
import os
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

USER = "yassine-ait-ali-oumghar"
TOKEN = os.environ["GITHUB_TOKEN"]
QUERY = """
query Stats($login: String!, $cursor: String) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount } }
      }
    }
    repositories(first: 100, after: $cursor, privacy: PUBLIC, ownerAffiliations: OWNER) {
      totalCount
      nodes { stargazerCount }
      pageInfo { hasNextPage endCursor }
    }
  }
}
"""

def fetch(cursor=None):
    body = json.dumps({"query": QUERY, "variables": {"login": USER, "cursor": cursor}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": "Bearer " + TOKEN,
        "Content-Type": "application/json",
        "User-Agent": "profile-statistics"
    })
    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise RuntimeError(str(data["errors"]))
    return data["data"]["user"]

user = fetch()
collection = user["contributionsCollection"]
calendar = collection["contributionCalendar"]
repos = user["repositories"]
repo_count = repos["totalCount"]
stars = sum(r["stargazerCount"] for r in repos["nodes"])
while repos["pageInfo"]["hasNextPage"]:
    repos = fetch(repos["pageInfo"]["endCursor"])["repositories"]
    stars += sum(r["stargazerCount"] for r in repos["nodes"])

weeks = [sum(d["contributionCount"] for d in w["contributionDays"])
         for w in calendar["weeks"]][-16:]
metrics = [
    ("Contributions", calendar["totalContributions"]),
    ("Commits", collection["totalCommitContributions"]),
    ("Pull requests", collection["totalPullRequestContributions"]),
    ("Public repos", repo_count),
    ("Stars", stars),
]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="330" viewBox="0 0 900 330">',
       '<rect width="900" height="330" rx="14" fill="#0d1117"/>',
       '<rect x="1" y="1" width="898" height="328" rx="13" fill="none" stroke="#30363d"/>',
       '<g font-family="Segoe UI,Arial,sans-serif">',
       '<text x="24" y="36" fill="#79c0ff" font-size="20" font-weight="600">GitHub Statistics</text>',
       '<circle cx="222" cy="29" r="4" fill="#56d8c3"><animate attributeName="opacity" values="1;.35;1" dur="2s" repeatCount="indefinite"/></circle>',
       '<text x="876" y="35" text-anchor="end" fill="#8b949e" font-size="12">Last year / Public profile</text>']
colors = ["#56d8c3", "#79c0ff", "#a99ce8", "#e3b76b", "#f081a7"]
for i, (label, value) in enumerate(metrics):
    x = 24 + i*172
    svg += [f'<rect x="{x}" y="54" width="160" height="72" rx="8" fill="#161b22" stroke="#30363d"/>',
            f'<text x="{x+12}" y="75" fill="#8b949e" font-size="12">{escape(label)}</text>',
            f'<text x="{x+12}" y="108" fill="{colors[i]}" font-size="27" font-weight="600">{value:,}</text>']
svg += ['<text x="24" y="156" fill="#c9d1d9" font-size="15">Weekly contributions</text>',
        '<path d="M24 298H876" stroke="#30363d"/>']
maximum = max(weeks or [0]) or 1
step = 852/max(1,len(weeks))
for i, value in enumerate(weeks):
    x = 24+i*step+5
    h = max(2, 120*value/maximum)
    y = 298-h
    svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{step-10:.1f}" height="{h:.1f}" rx="3" fill="#3fb9ac">'
               f'<animate attributeName="height" values="2;{h:.1f};{h:.1f}" dur="1.2s" fill="freeze"/>'
               f'<animate attributeName="y" values="296;{y:.1f};{y:.1f}" dur="1.2s" fill="freeze"/>'
               f'<animate attributeName="opacity" values="1;.65;1" dur="3s" begin="{i*.08:.2f}s" repeatCount="indefinite"/>'
               f'<title>{value} contributions</title></rect>')
svg.append('</g></svg>')
out = Path("dist")
out.mkdir(exist_ok=True)
(out/"github-stats-animated.svg").write_text("".join(svg), encoding="utf-8")
