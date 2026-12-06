#!/usr/bin/env python3
"""Sync GitHub repos tagged with the `portfolio` topic into index.html.

Renders static cards between the PORTFOLIO-REPOS markers (no runtime JS).
Stdlib only. Set GITHUB_TOKEN to avoid API rate limits.
"""
import html, json, os, re, sys, urllib.request

USER = os.environ.get("PORTFOLIO_USER", "rambuddh")
TOPIC = os.environ.get("PORTFOLIO_TOPIC", "portfolio")
INDEX = os.path.join(os.path.dirname(__file__), "..", "index.html")
START, END = "<!-- PORTFOLIO-REPOS:START -->", "<!-- PORTFOLIO-REPOS:END -->"
# Topics that are labels, not technologies
HIDE = {TOPIC, "featured"}


def api(path):
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "portfolio-sync"},
    )
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def pretty(topic):
    return " ".join(w.upper() if len(w) <= 3 else w.capitalize() for w in topic.split("-"))


def card(i, r):
    e = html.escape
    topics = [t for t in r.get("topics", []) if t not in HIDE]
    tags = ([r["language"]] if r.get("language") else []) + [pretty(t) for t in topics]
    tags = list(dict.fromkeys(tags))
    title = e(pretty(r["name"]) if r["name"].islower() else r["name"])
    desc = e(r.get("description") or "No description yet.")
    pushed = r["pushed_at"][:10]
    star = f' · ★ {r["stargazers_count"]}' if r["stargazers_count"] else ""
    tagh = "\n".join(f'                        <span class="tech-tag">{e(t)}</span>' for t in tags)
    return f"""                <div class="project-card fade-in">
                    <div class="project-number">[REPO {i:02d}]</div>
                    <h3 class="project-title">{title}</h3>
                    <p class="project-subtitle">Updated {pushed}{star}</p>
                    <p class="project-description">{desc}</p>
                    <div class="tech-stack">
{tagh}
                    </div>
                    <p class="project-description"><a href="{e(r["html_url"])}" class="contact-btn" target="_blank" rel="noopener">💻 View on GitHub</a></p>
                </div>"""


def main():
    repos = api(f"/users/{USER}/repos?per_page=100&type=owner&sort=pushed")
    picked = [r for r in repos if TOPIC in r.get("topics", []) and not r["fork"] and not r["archived"]]
    # `featured` topic floats to the top, then most recently pushed
    picked.sort(key=lambda r: ("featured" not in r["topics"], -int(r["pushed_at"].replace("-", "").replace(":", "").replace("T", "").replace("Z", ""))))
    body = "\n\n".join(card(i, r) for i, r in enumerate(picked, 1)) or \
        '                <p class="project-description">Repos tagged <code>portfolio</code> on GitHub appear here.</p>'
    src = open(INDEX, encoding="utf-8").read()
    pat = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pat.search(src):
        sys.exit("markers not found in index.html")
    new = pat.sub(lambda _: f"{START}\n{body}\n                {END}", src)
    if new != src:
        open(INDEX, "w", encoding="utf-8", newline="").write(new)
    print(f"{len(picked)} repo(s): {[r['name'] for r in picked]}; changed={new != src}")


if __name__ == "__main__":
    main()
