"""Collect the public GitHub numbers used by render.py. Standard library only."""
import json, os, re, sys, urllib.request
from datetime import date

USER = os.environ.get("STATS_USER", "rasoulbsd")


def query(q, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": q, "variables": variables}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit("GitHub API: " + json.dumps(body["errors"])[:500])
    return body["data"]["user"]


CAL = "contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}"
base = query(
    "query($u:String!){user(login:$u){followers{totalCount} contributionsCollection{contributionYears}}}", u=USER
)
years = sorted(base["contributionsCollection"]["contributionYears"])
fields = " ".join(
    f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z"){{{CAL}}}' for y in years
)


def api_days():
    cals = query("query($u:String!){user(login:$u){" + fields + "}}", u=USER)
    return {
        d["date"]: d["contributionCount"]
        for y in years
        for w in cals[f"y{y}"]["contributionCalendar"]["weeks"]
        for d in w["contributionDays"]
        if d["date"].startswith(str(y))
    }


def page_days():
    """Daily counts from the calendar visitors see on the profile page."""
    days = {}
    for y in years:
        url = f"https://github.com/users/{USER}/contributions?from={y}-01-01&to={y}-12-31"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "profile-stats"}), timeout=30) as r:
            page = r.read().decode()
        cells = re.findall(r'data-date="([\d-]+)"[^>]*?id="([^"]+)"', page)
        tips = dict(re.findall(r'<tool-tip[^>]*?for="([^"]+)"[^>]*>\s*(No|[\d,]+) contribution', page))
        for day, cell in cells:
            if day.startswith(str(y)):
                days[day] = 0 if tips[cell] == "No" else int(tips[cell].replace(",", ""))
    return days


# The API splits days sometimes by UTC and sometimes by the user's time zone, so streaks would
# change from one run to the next. The profile page is steady and is what visitors can compare
# with. The API confirms the total, and takes over if the page cannot be read.
days = api_days()
try:
    seen = page_days()
    if len(seen) >= 365 * (len(years) - 1) and abs(sum(seen.values()) - sum(days.values())) <= max(5, sum(days.values()) // 50):
        days = seen
        print("daily counts: profile page", file=sys.stderr)
    else:
        print(f"daily counts: API, the page gave {len(seen)} days and {sum(seen.values())} contributions", file=sys.stderr)
except (OSError, KeyError, ValueError) as e:
    print(f"daily counts: API, page not readable ({e!r})", file=sys.stderr)

stars = repos = 0
cursor = None
while True:
    page = query(
        "query($u:String!,$c:String){user(login:$u){repositories(first:100,after:$c,ownerAffiliations:OWNER,"
        "privacy:PUBLIC,isFork:false){totalCount pageInfo{hasNextPage endCursor} nodes{stargazerCount}}}}",
        u=USER, c=cursor,
    )["repositories"]
    repos = page["totalCount"]
    stars += sum(n["stargazerCount"] for n in page["nodes"])
    cursor = page["pageInfo"]["endCursor"]
    if not page["pageInfo"]["hasNextPage"]:
        break

json.dump(
    {
        "today": date.today().isoformat(),
        "followers": base["followers"]["totalCount"],
        "totals": {y: sum(n for d, n in days.items() if d.startswith(str(y))) for y in years},
        "stars": stars,
        "repos": repos,
        "days": days,
    },
    sys.stdout,
)
