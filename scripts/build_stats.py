"""Regenerate assets/stats.svg and assets/graph.svg from the public contribution calendar.

Uses only the workflow's built-in token; no personal access token."""
import html, json, os, sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
os.makedirs(OUT, exist_ok=True)

GREEN = "#3ddc84"
BG = "#0d1117"
CARD = "#161b22"
EDGE = "#30363d"
TEXT = "#e6edf3"
MUTED = "#8b949e"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Courier New',monospace"
SANS = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"


def esc(s):
    return html.escape(s, quote=True)


def write(name, body, w, h):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           f'role="img">{body}</svg>')
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(svg)


def px(x, y, w, h, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>'


# ---------------------------------------------------------------- stats
def stats(data):
    W, H = 880, 120
    tiles = data
    gap = 14
    tw = (W - gap * (len(tiles) - 1)) / len(tiles)
    b = []
    for i, (num, label, sub) in enumerate(tiles):
        x = i * (tw + gap)
        b.append(f'<rect x="{x:.1f}" y="0" width="{tw:.1f}" height="{H}" rx="10" fill="{CARD}" stroke="{EDGE}"/>')
        b.append(f'<text x="{x + tw / 2:.1f}" y="58" text-anchor="middle" font-family="{SANS}" font-weight="800" '
                 f'font-size="42" fill="{TEXT}">{esc(num)}</text>')
        b.append(f'<text x="{x + tw / 2:.1f}" y="82" text-anchor="middle" font-family="{MONO}" font-weight="700" '
                 f'font-size="12" letter-spacing="1.5" fill="{GREEN}">{esc(label)}</text>')
        b.append(f'<text x="{x + tw / 2:.1f}" y="101" text-anchor="middle" font-family="{SANS}" '
                 f'font-size="11" fill="{MUTED}">{esc(sub)}</text>')
    write("stats.svg", "".join(b), W, H)




def graph(weeks):
    """GitHub-style contribution heatmap from daily counts only (no repo names)."""
    import datetime
    cell, gap = 12, 3
    left, top = 18, 66
    W = 880
    cols = len(weeks)
    H = top + 7 * (cell + gap) + 36
    counts = [d["contributionCount"] for w in weeks for d in w["contributionDays"] if d["contributionCount"] > 0]
    counts.sort()
    q = [counts[int(len(counts) * f)] for f in (0.25, 0.5, 0.75)] if counts else [1, 2, 3]
    ramp = ["#1c2430", "#0e4429", "#006d32", "#26a641", "#3ddc84"]
    def level(n):
        if n == 0: return 0
        return 1 if n <= q[0] else 2 if n <= q[1] else 3 if n <= q[2] else 4
    total = sum(d["contributionCount"] for w in weeks for d in w["contributionDays"])
    b = [f'<rect width="{W}" height="{H}" rx="10" fill="{CARD}" stroke="{EDGE}"/>']
    b.append(f'<text x="{left}" y="28" font-family="{MONO}" font-weight="700" font-size="12" letter-spacing="1.5" fill="{GREEN}">CONTRIBUTIONS</text>')
    b.append(f'<text x="{W - left}" y="28" text-anchor="end" font-family="{SANS}" font-size="12" fill="{MUTED}">{total:,} in the last year, private work included</text>')
    gx = left + (W - 2 * left - cols * (cell + gap) + gap) / 2
    last_m = None
    last_i = -9
    for i, w in enumerate(weeks):
        x = gx + i * (cell + gap)
        m = datetime.date.fromisoformat(w["contributionDays"][0]["date"]).strftime("%b")
        if m != last_m and i - last_i >= 4 and i < cols - 2:
            b.append(f'<text x="{x:.1f}" y="{top - 8}" font-family="{SANS}" font-size="10" fill="{MUTED}">{m}</text>')
            last_m = m
            last_i = i
        for j, d in enumerate(w["contributionDays"]):
            b.append(f'<rect x="{x:.1f}" y="{top + j * (cell + gap)}" width="{cell}" height="{cell}" rx="2" fill="{ramp[level(d["contributionCount"])]}"/>')
    ly = H - 16
    b.append(f'<text x="{W - left - 5 * 16 - 34}" y="{ly + 9}" text-anchor="end" font-family="{SANS}" font-size="10" fill="{MUTED}">Less</text>')
    for k, c in enumerate(ramp):
        b.append(f'<rect x="{W - left - 5 * 16 - 26 + k * 16}" y="{ly}" width="12" height="12" rx="2" fill="{c}"/>')
    b.append(f'<text x="{W - left - 20}" y="{ly + 9}" font-family="{SANS}" font-size="10" fill="{MUTED}">More</text>')
    write("graph.svg", "".join(b), W, H)




QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(login, token):
    import urllib.request
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-readme-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def short(n):
    return f"{n / 1000:.1f}K" if n >= 1000 else str(n)


def main():
    token = os.environ["GITHUB_TOKEN"]
    login = os.environ.get("PROFILE_LOGIN", "Obaid009")
    cal = fetch(login, token)
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    counts = [d["contributionCount"] for d in days]
    total = cal["totalContributions"]
    if len(days) < 300 or total <= 0:
        raise SystemExit(f"Refusing to overwrite images: got {len(days)} days, {total} contributions")
    best = cur = 0
    for c in counts:
        cur = cur + 1 if c > 0 else 0
        best = max(best, cur)
    stats([
        (short(total), "CONTRIBUTIONS", "past 12 months, incl. private"),
        (str(sum(1 for c in counts if c > 0)), "ACTIVE DAYS", "days with a contribution"),
        (str(best), "DAY STREAK", "best run this year"),
        (str(max(counts)), "BUSIEST DAY", "contributions in one day"),
    ])
    graph(cal["weeks"])
    print(f"ok: {total} contributions, {len(days)} days, best streak {best}")


if __name__ == "__main__":
    main()
