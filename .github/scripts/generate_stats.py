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

metrics = [
    ("Contributions", calendar["totalContributions"]),
    ("Commits", collection["totalCommitContributions"]),
    ("Pull requests", collection["totalPullRequestContributions"]),
    ("Public repos", repo_count),
    ("Stars", stars),
]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="225" viewBox="0 0 900 225">',
       '<rect width="900" height="225" rx="14" fill="#0d1117"/>',
       '<rect x="1" y="1" width="898" height="223" rx="13" fill="none" stroke="#30363d"/>',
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
svg += ['<path d="M382 207H518" stroke="#30363d" stroke-dasharray="3 4"/>',
        '<g transform="translate(400 140) scale(3.1)">',
        '<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -1;0 0" dur=".65s" repeatCount="indefinite"/>',
        '<g><animateTransform attributeName="transform" type="rotate" values="-20 6 12;18 6 12;-20 6 12" dur=".55s" repeatCount="indefinite"/>',
        '<path d="M6 11H3V9H1V12H3V14H7Z" fill="#d99548"/></g>',
        '<path d="M6 10H19V9H22V13H24V17H20V19H8V17H5V13H6Z" fill="#d99548"/>',
        '<path d="M7 15H21V17H19V19H9V17H7Z" fill="#ffe0ad"/>',
        '<path d="M19 6H21V3H23V6H25V4H27V8H29V10H32V13H29V15H21V13H19Z" fill="#e5a455"/>',
        '<path d="M21 4H23V8H21Z M25 5H27V8H25Z" fill="#a76132"/>',
        '<path d="M25 11H31V14H27V15H23V13H25Z" fill="#ffe0ad"/>',
        '<rect x="25" y="8" width="1.5" height="1.5" fill="#25202a"/>',
        '<rect x="30" y="10" width="2" height="2" fill="#25202a"/>',
        '<path d="M19 14H22V16H19Z" fill="#4ca9c5"/>',
        '<g><animateTransform attributeName="transform" type="translate" values="0 0;1 -1;0 0" dur=".45s" repeatCount="indefinite"/>',
        '<path d="M8 17H12V21H7V20H8Z M19 17H22V21H18V20H19Z" fill="#e5a455"/></g>',
        '</g></g>']
svg.append('</g></svg>')
out = Path("dist")
out.mkdir(exist_ok=True)
(out/"github-stats-animated.svg").write_text("".join(svg), encoding="utf-8")
