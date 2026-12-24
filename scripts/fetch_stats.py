#!/usr/bin/env python3
"""Refresh data/stats.json from GitHub, so the cards never go stale.

  repos, stars, followers, languages   REST /users, /repos, /repos/*/languages
  commits authored, per year           shallow bare clone of each public repo,
                                       counting commits whose author email is his
  contributions, streaks, calendar     GraphQL contributionsCollection
                                       (needs a token; skipped without one)

Every number on the page comes from here. If a source is unavailable the
existing value is kept and the script says so, so the page never shows a guess.

Run:  GITHUB_TOKEN=... python3 scripts/fetch_stats.py
"""
import json, os, subprocess, sys, tempfile, datetime, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "stats.json")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
LOGIN = os.environ.get("GH_LOGIN", "marwan-shamel1")
API = "https://api.github.com"

old = json.load(open(DATA))
new = dict(old)
warnings = []


def api(path, raw=False):
    req = urllib.request.Request(API + path, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "marwan-profile-stats",
        **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def graphql(query, variables):
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json",
        "User-Agent": "marwan-profile-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if out.get("errors"):
        raise RuntimeError(out["errors"][0].get("message", "graphql error"))
    return out["data"]


# ---------- REST: account, repos, languages ----------
try:
    user = api(f"/users/{LOGIN}")
except Exception as e:
    warnings.append(f"account: {str(e)[:60]}; kept previous figures")
    user = None
if user is None:
    print("wrote nothing: GitHub was unreachable or rate-limited")
    print("  !", warnings[-1])
    raise SystemExit(1)
new["login"] = user["login"]
new["repos_public"] = user["public_repos"]
new["followers"] = user["followers"]
new["stars"] = 0
languages, repo_names, page, lang_fail = {}, [], 1, 0
while True:
    chunk = api(f"/users/{LOGIN}/repos?per_page=100&page={page}&type=owner&sort=full_name")
    if not chunk:
        break
    for r in chunk:
        if r.get("fork"):
            continue
        repo_names.append(r["name"])
        new["stars"] += r.get("stargazers_count", 0)
    page += 1
for name in repo_names:
    try:
        for k, v in api(f"/repos/{LOGIN}/{name}/languages").items():
            languages[k] = languages.get(k, 0) + v
    except urllib.error.HTTPError as e:
        lang_fail += 1
        warnings.append(f"languages {name}: HTTP {e.code}")

if lang_fail:
    warnings.append(f"{lang_fail} repositories could not be read; keeping the previous language figures")
elif languages:
    ordered = sorted(languages.items(), key=lambda kv: -kv[1])
    top, rest = ordered[:6], sum(v for _, v in ordered[6:])
    new["languages_bytes"] = dict(top)
    if rest:
        new["languages_bytes"]["Other"] = rest
    new["languages_all"] = len(ordered)

# ---------- commits: shallow bare clone, counted by author email ----------
emails = set(e.lower() for e in new.get("author_emails", []))
if repo_names:
    by_year, total, first = {}, 0, None
    authors, cloned = {}, 0
    with tempfile.TemporaryDirectory() as tmp:
        for name in repo_names:
            dst = os.path.join(tmp, name)
            try:
                subprocess.run(["git", "clone", "--bare", "--quiet", "--filter=blob:none",
                                f"https://github.com/{LOGIN}/{name}.git", dst],
                               check=True, capture_output=True, timeout=180)
                log = subprocess.run(["git", "-C", dst, "log", "--all",
                                      "--pretty=%ad|%ae", "--date=short"],
                                     capture_output=True, text=True, timeout=120).stdout
            except Exception as e:
                warnings.append(f"clone {name}: {str(e)[:60]}")
                continue
            cloned += 1
            for line in log.splitlines():
                date, _, email = line.partition("|")
                if emails and email.lower() not in emails:
                    continue
                authors[email.lower()] = authors.get(email.lower(), 0) + 1
                year = date[:4]
                by_year[year] = by_year.get(year, 0) + 1
                total += 1
                if first is None or date < first:
                    first = date
    new["author_emails"] = sorted(authors)
    print("  authors:", ", ".join(f"{k} ({v})" for k, v in sorted(authors.items(), key=lambda kv: -kv[1])[:6]))
    if total and cloned == len(repo_names):
        new["commits_authored"] = total
        new["commits_by_year"] = dict(sorted(by_year.items()))
        new["first_commit"] = first
    else:
        warnings.append("no commits counted, kept previous figures")

# ---------- GraphQL: contributions calendar ----------
if TOKEN:
    try:
        q = """
        query($login:String!, $from:DateTime!, $to:DateTime!) {
          user(login:$login) {
            contributionsCollection(from:$from, to:$to) {
              contributionCalendar {
                totalContributions
                weeks { contributionDays { date contributionCount } }
              }
            }
          }
        }"""
        today = datetime.date.today()
        start = today - datetime.timedelta(days=364)
        d = graphql(q, {"login": LOGIN, "from": f"{start}T00:00:00Z", "to": f"{today}T23:59:59Z"})
        cal = d["user"]["contributionsCollection"]["contributionCalendar"]
        days = {}
        for wk in cal["weeks"]:
            for day in wk["contributionDays"]:
                days[day["date"]] = day["contributionCount"]
        active = sum(1 for v in days.values() if v > 0)
        longest = run = 0
        for date in sorted(days):
            run = run + 1 if days[date] > 0 else 0
            longest = max(longest, run)
        new["contributions"] = {"total": cal["totalContributions"], "active_days": active,
                                "longest_streak": longest,
                                "window": {"start": start.isoformat(), "end": today.isoformat()},
                                "days": days}
    except Exception as e:
        warnings.append(f"contributions: {str(e)[:80]}, kept previous calendar")
else:
    warnings.append("no token: contributions calendar kept as-is")

new["generated_at"] = datetime.date.today().isoformat()
json.dump(new, open(DATA, "w"), indent=1, ensure_ascii=False)
print(f"wrote {DATA}")
print(f"  repos {new['repos_public']}  stars {new['stars']}  commits {new['commits_authored']}  "
      f"languages {new.get('languages_all')}  contributions {new['contributions']['total']}")
for w in warnings:
    print("  !", w)
