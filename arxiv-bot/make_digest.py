#!/usr/bin/env python3
"""
=======================================================================
 make_digest.py  (the arXiv bot)
=======================================================================
 Runs every morning on GitHub (see .github/workflows/arxiv-daily.yml).
 You never need to edit this file: everything you might want to change
 is in settings.txt, next to it.

 What it does, step by step:
   1. Reads settings.txt (categories, keywords, authors, ...).
   2. Asks arXiv for every paper from the last week in those categories.
   3. Skips papers it already looked at on an earlier day (remembered
      in seen.json), so each paper is only "new" once.
   4. Picks new papers whose title or abstract contains a keyword, or
      that are written by someone on the authors list.
   5. If a Claude API key is set up, Claude reads every new abstract,
      rates its relevance to your research from 0 to 10, and writes a
      one-sentence note. Highly rated papers are shown even when they
      use none of your keywords.
   6. Writes arxiv.html, the page on your website with one list per day.

 It uses only Python's built-in modules, so nothing has to be installed.
=======================================================================
"""

import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent          # the arxiv-bot folder
SETTINGS_FILE = HERE / "settings.txt"
MEMORY_FILE = HERE / "seen.json"
PAGE_FILE = HERE.parent / "arxiv.html"          # lives next to index.html

ARXIV_API = "https://export.arxiv.org/api/query"
LOOK_BACK_DAYS = 7          # how far back to ask arXiv each run
PAGE_SIZE = 500             # papers per request to arXiv
CLAUDE_URL = "https://api.anthropic.com/v1/messages"
CLAUDE_MODEL = "claude-haiku-5-5"
CLAUDE_BATCH = 80           # abstracts per request to Claude
USER_AGENT = "personal-arxiv-digest/1.0 (GitHub Actions)"

ATOM = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


# ---------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------
def read_settings(path=SETTINGS_FILE):
    """Turn settings.txt into a dictionary of lists plus an options dict."""
    settings = {"categories": [], "keywords": [], "authors": [], "my research": [], "options": {}}
    section = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        header = re.fullmatch(r"\[(.+)\]", line)
        if header:
            section = header.group(1).strip().lower()
            if section != "options":
                settings.setdefault(section, [])
            continue
        if section == "options":
            if "=" in line:
                key, value = line.split("=", 1)
                settings["options"][key.strip().lower()] = value.strip()
        elif section:
            settings[section].append(line)
    return settings


def option(settings, name, default):
    value = settings["options"].get(name, default)
    try:
        return type(default)(value)
    except (TypeError, ValueError):
        return default


# ---------------------------------------------------------------------
# Text matching
# ---------------------------------------------------------------------
def normalise(text):
    """Lower-case, strip accents, treat hyphens as spaces, squeeze spaces."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower().replace("-", " ").replace("‐", " ")
    return re.sub(r"\s+", " ", text).strip()


def keyword_hits(paper, keywords):
    """Keywords found at the start of a word in the title or abstract."""
    haystack = normalise(paper["title"] + " " + paper["abstract"])
    found = []
    for word in keywords:
        pattern = r"(?<![a-z0-9])" + re.escape(normalise(word))
        if re.search(pattern, haystack):
            found.append(word)
    return found


def author_hits(paper, watch_list):
    """Names from the authors list that appear among the paper's authors."""
    names = [set(normalise(a).replace(".", " ").split()) for a in paper["authors"]]
    found = []
    for wanted in watch_list:
        parts = set(normalise(wanted).replace(".", " ").split())
        if parts and any(parts <= name for name in names):
            found.append(wanted)
    return found


# ---------------------------------------------------------------------
# arXiv
# ---------------------------------------------------------------------
def http_get(url, tries=4):
    """Download a URL, waiting and retrying if arXiv is busy."""
    wait = 10
    for attempt in range(1, tries + 1):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=90) as response:
                return response.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt == tries:
                raise
            print(f"  arXiv did not answer ({error}); trying again in {wait} s")
            time.sleep(wait)
            wait *= 2


def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def parse_feed(xml_text):
    """Read arXiv's Atom feed into a list of simple dictionaries."""
    root = ET.fromstring(xml_text)
    papers = []
    for entry in root.findall("a:entry", ATOM):
        link = clean(entry.findtext("a:id", "", ATOM))
        found = re.search(r"/abs/(.+?)(v\d+)?$", link)
        if not found:                      # arXiv reports errors as fake entries
            print("  arXiv said:", clean(entry.findtext("a:summary", "", ATOM)))
            continue
        primary = entry.find("arxiv:primary_category", ATOM)
        papers.append({
            "id": found.group(1),
            "title": clean(entry.findtext("a:title", "", ATOM)),
            "abstract": clean(entry.findtext("a:summary", "", ATOM)),
            "authors": [clean(a.findtext("a:name", "", ATOM)) for a in entry.findall("a:author", ATOM)],
            "published": clean(entry.findtext("a:published", "", ATOM))[:10],
            "primary": primary.get("term", "") if primary is not None else "",
        })
    return papers


def fetch_recent(categories, days=LOOK_BACK_DAYS):
    """All papers in the categories first submitted in the last few days."""
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days)
    in_categories = " OR ".join(f"cat:{c}" for c in categories)
    query = f"({in_categories}) AND submittedDate:[{start:%Y%m%d%H%M} TO {now:%Y%m%d%H%M}]"
    papers, offset = {}, 0
    while True:
        params = urllib.parse.urlencode({
            "search_query": query, "start": offset, "max_results": PAGE_SIZE,
            "sortBy": "submittedDate", "sortOrder": "descending",
        })
        batch = parse_feed(http_get(f"{ARXIV_API}?{params}"))
        for paper in batch:
            papers[paper["id"]] = paper
        print(f"  got {len(batch)} papers (from position {offset})")
        if len(batch) < PAGE_SIZE or offset >= 5000:
            break
        offset += PAGE_SIZE
        time.sleep(4)                      # arXiv asks for a pause between requests
    return list(papers.values())


# ---------------------------------------------------------------------
# Claude (optional)
# ---------------------------------------------------------------------
def ask_claude(papers, settings, api_key):
    """Ask Claude to rate each paper's relevance. Returns {id: {score, why}}."""
    research = " ".join(settings["my research"]) or "astroparticle physics"
    keywords = ", ".join(settings["keywords"])
    ratings = {}
    for start in range(0, len(papers), CLAUDE_BATCH):
        chunk = papers[start:start + CLAUDE_BATCH]
        listing = "\n\n".join(f"[{p['id']}] {p['title']}\n{p['abstract']}" for p in chunk)
        prompt = (
            "You help a physics PhD student decide which new arXiv papers to read.\n\n"
            f"Their research:\n{research}\n\n"
            f"Topics they track: {keywords}\n\n"
            "Rate each paper below for relevance to THIS student, from 0 to 10:\n"
            "10 = directly on their research topic; 7 = closely related, they would want to read it;\n"
            "4 = same broad field; 0 = unrelated.\n\n"
            "Reply with ONLY a JSON array, one object per paper, in the same order:\n"
            '[{"id": "2512.01234", "score": 7, "why": "..."}]\n'
            '"why" is one plain sentence of at most 25 words saying what the paper does and why '
            'it matters to this student. Use "" for papers scored below 5.\n\n'
            f"Papers:\n\n{listing}"
        )
        body = json.dumps({
            "model": CLAUDE_MODEL,
            "max_tokens": 8000,
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8")
        request = urllib.request.Request(CLAUDE_URL, data=body, headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        })
        with urllib.request.urlopen(request, timeout=300) as response:
            reply = json.load(response)
        text = "".join(block.get("text", "") for block in reply.get("content", []) if block.get("type") == "text")
        for item in read_json_list(text):
            try:
                ratings[str(item["id"]).strip()] = {
                    "score": max(0, min(10, int(round(float(item.get("score", 0)))))),
                    "why": clean(str(item.get("why", ""))),
                }
            except (KeyError, TypeError, ValueError):
                continue
        print(f"  Claude rated {min(start + CLAUDE_BATCH, len(papers))} of {len(papers)} papers")
    return ratings


def read_json_list(text):
    """Pull the JSON array out of Claude's reply, even if wrapped in other text."""
    first, last = text.find("["), text.rfind("]")
    if first == -1 or last <= first:
        return []
    try:
        data = json.loads(text[first:last + 1])
    except json.JSONDecodeError:
        return []
    return [item for item in data if isinstance(item, dict)]


# ---------------------------------------------------------------------
# Memory (seen.json)
# ---------------------------------------------------------------------
def load_memory():
    try:
        memory = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        memory = {}
    memory.setdefault("papers", {})    # papers shown on the page
    memory.setdefault("checked", {})   # every paper already looked at: id -> date
    return memory


def save_memory(memory):
    MEMORY_FILE.write_text(json.dumps(memory, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def prune(memory, today, days_to_keep):
    oldest_shown = (today - timedelta(days=days_to_keep - 1)).isoformat()
    oldest_checked = (today - timedelta(days=max(30, days_to_keep + LOOK_BACK_DAYS))).isoformat()
    memory["papers"] = {k: v for k, v in memory["papers"].items() if v["first_seen"] >= oldest_shown}
    memory["checked"] = {k: v for k, v in memory["checked"].items() if v >= oldest_checked}


# ---------------------------------------------------------------------
# The web page
# ---------------------------------------------------------------------
def esc(text):
    return html.escape(text, quote=True)


def author_line(paper):
    watched = set(paper.get("author_hits", []))
    shown = []
    for name in paper["authors"][:6]:
        is_watched = any(set(normalise(w).replace(".", " ").split()) <= set(normalise(name).replace(".", " ").split()) for w in watched)
        shown.append(f"<strong>{esc(name)}</strong>" if is_watched else esc(name))
    extra = len(paper["authors"]) - 6
    text = ", ".join(shown)
    if extra > 0:
        text += f" and {extra} more"
    return text


def paper_html(paper):
    tags = "".join(f'<span class="tag">{esc(k)}</span>' for k in paper.get("keyword_hits", []))
    if paper.get("author_hits"):
        tags += '<span class="tag">author you follow</span>'
    score = paper.get("score")
    rating = f'<span class="score">Relevance {score}/10</span>' if score is not None else ""
    why = f'<p class="why"><span>Claude:</span> {esc(paper["why"])}</p>' if paper.get("why") else ""
    abs_url = f"https://arxiv.org/abs/{paper['id']}"
    pdf_url = f"https://arxiv.org/pdf/{paper['id']}"
    return f"""
      <li class="paper">
        <a class="paper-title" href="{abs_url}">{esc(paper['title'])}</a>
        <span class="paper-authors">{author_line(paper)}</span>
        <span class="paper-meta">
          <a href="{abs_url}">arXiv:{esc(paper['id'])}</a>
          <a href="{pdf_url}">PDF</a>
          <span>{esc(paper.get('primary', ''))}</span>
          {rating}
          {tags}
        </span>
        {why}
        <details><summary>Abstract</summary><p>{esc(paper['abstract'])}</p></details>
      </li>"""


def sort_key(paper):
    score = paper.get("score")
    return (-(score if score is not None else -1),
            -(len(paper.get("author_hits", [])) * 3 + len(paper.get("keyword_hits", []))),
            paper["title"].lower())


def render_page(memory, settings, now_local, claude_on):
    owner = option(settings, "site owner", "My")
    categories = ", ".join(settings["categories"])
    by_day = {}
    for paper in memory["papers"].values():
        by_day.setdefault(paper["first_seen"], []).append(paper)

    days_html = []
    today = now_local.date().isoformat()
    if not memory["checked"]:
        days_html.append("""
    <p class="empty">The bot hasn't run yet. Its first run fills this page with the last week of papers.</p>""")
    elif today not in by_day:
        days_html.append(f"""
    <h3>{now_local:%A, %-d %B %Y}</h3>
    <p class="empty">No new matches today. (arXiv announces no new papers on Friday and Saturday nights.)</p>""")
    for day in sorted(by_day, reverse=True):
        papers = sorted(by_day[day], key=sort_key)
        label = datetime.fromisoformat(day).strftime("%A, %-d %B %Y")
        count = f"{len(papers)} paper" + ("s" if len(papers) != 1 else "")
        items = "".join(paper_html(p) for p in papers)
        days_html.append(f"""
    <h3>{label} <span class="count">{count}</span></h3>
    <ul class="papers">{items}
    </ul>""")

    how = ("Claude reads every new abstract, rates it for my research, and keeps the best matches. "
           if claude_on else "")
    stamp = f"{now_local:%-d %B %Y, %-I:%M %p} {now_local:%Z}"
    keyword_list = ", ".join(esc(k) for k in settings["keywords"])
    author_list = ", ".join(esc(a) for a in settings["authors"]) or "none"

    return f"""<!DOCTYPE html>
<!--
  =====================================================================
   arxiv.html is WRITTEN BY THE ARXIV BOT every morning.
   Don't edit it by hand: your changes would be overwritten.
   To change what the bot looks for, edit arxiv-bot/settings.txt.
  =====================================================================
-->
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>arXiv digest | {esc(owner)}</title>
  <!-- keeps this reading list out of Google, so searches for your name show your main page -->
  <meta name="robots" content="noindex">
  <link rel="icon" href="images/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=STIX+Two+Text:ital,wght@0,400;0,600;1,400&display=swap">
  <link rel="stylesheet" href="style.css">
  <style>
    .papers {{ list-style: none; margin: 0 0 8px; padding: 0; }}
    .paper {{ padding: 16px 0 18px; border-bottom: 1px solid var(--line); }}
    .paper:last-child {{ border-bottom: 0; }}
    .paper-title {{ display: block; color: var(--text); font-weight: 600; line-height: 1.4; text-decoration: none; }}
    .paper-title:hover {{ color: var(--accent); text-decoration: underline; }}
    .paper-authors {{ display: block; color: var(--muted); font-size: 16px; margin-top: 2px; }}
    .paper-authors strong {{ color: var(--text); font-weight: 600; }}
    .paper-meta {{ display: flex; flex-wrap: wrap; align-items: center; gap: 6px 14px; margin-top: 8px;
                  font-family: var(--font-ui); font-size: 14px; color: var(--muted); }}
    .tag {{ border: 1px solid var(--line); border-radius: 999px; padding: 1px 10px; }}
    .score {{ color: var(--accent); font-weight: 500; }}
    .why {{ margin: 10px 0 0; }}
    .why span {{ font-family: var(--font-ui); font-size: 14px; font-weight: 500; color: var(--accent); }}
    details {{ margin-top: 8px; }}
    summary {{ cursor: pointer; font-family: var(--font-ui); font-size: 14px; color: var(--accent); }}
    details p {{ font-size: 16.5px; color: var(--muted); margin: 8px 0 0; }}
    .count {{ font-family: var(--font-ui); font-size: 14px; font-weight: 400; color: var(--muted); margin-left: 8px; }}
    .empty {{ color: var(--muted); }}
    .block h3:first-of-type {{ margin-top: 28px; }}
    .topbar-links a[aria-current] {{ color: var(--text); }}
  </style>
  <script>window.MathJax = {{ tex: {{ inlineMath: [['$', '$'], ['\\\\(', '\\\\)']] }} }};</script>
  <script defer src="https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-chtml.js"></script>
</head>
<body>

<header class="topbar">
  <a class="topbar-name" href="index.html">{esc(owner)}</a>
  <nav class="topbar-links" aria-label="Pages">
    <a href="index.html">Home</a>
    <a href="index.html#publications">Publications</a>
    <a href="arxiv.html" aria-current="page">arXiv digest</a>
  </nav>
</header>

<main>
<section class="block" id="arxiv">
  <h2>arXiv digest</h2>
  <div class="block-body">
    <p class="note">
      New papers in {esc(categories)} that match my topics, collected every morning by a small bot.
      {how}Updated {stamp}.
    </p>
{''.join(days_html)}
    <details class="watching">
      <summary>What the bot looks for</summary>
      <p>Keywords: {keyword_list}.<br>Authors: {author_list}.</p>
    </details>
  </div>
</section>
</main>

<footer class="footer">
  <p>Paper titles, authors and abstracts come from arXiv.org.</p>
</footer>

</body>
</html>
"""


# ---------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------
def run(offline=False):
    settings = read_settings()
    zone = ZoneInfo(option(settings, "time zone", "America/Chicago"))
    now_local = datetime.now(zone)
    today = now_local.date()
    days_to_keep = max(1, option(settings, "days to keep", 14))
    minimum = option(settings, "claude minimum score", 7)
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    memory = load_memory()
    first_run = not memory["checked"]
    claude_on = False
    if option(settings, "collect papers", "yes").lower() in ("no", "off", "false"):
        print("Collecting is switched off in settings.txt; only rebuilding the page.")
        offline = True

    if not offline:
        print(f"Asking arXiv for new papers in: {', '.join(settings['categories'])}")
        try:
            recent = fetch_recent(settings["categories"])
        except Exception as error:                       # keep the old page if arXiv is down
            print(f"Could not reach arXiv today: {error}")
            recent = []
        new = [p for p in recent if p["id"] not in memory["checked"]]
        print(f"{len(recent)} papers from the last {LOOK_BACK_DAYS} days, {len(new)} not seen before")

        for paper in new:
            paper["keyword_hits"] = keyword_hits(paper, settings["keywords"])
            paper["author_hits"] = author_hits(paper, settings["authors"])

        ratings = {}
        if api_key and new:
            print("Asking Claude to rate the new papers...")
            try:
                ratings = ask_claude(new, settings, api_key)
                claude_on = bool(ratings)
            except urllib.error.HTTPError as error:
                detail = error.read().decode("utf-8", "replace")[:300]
                print(f"Claude is not available today (HTTP {error.code}): {detail}")
            except Exception as error:
                print(f"Claude is not available today: {error}")
        elif not api_key:
            print("No Claude API key set up: picking papers by keywords and authors only.")
        claude_on = claude_on or (bool(api_key) and any("score" in p for p in memory["papers"].values()))

        picked = 0
        for paper in new:
            rating = ratings.get(paper["id"])
            if rating:
                paper["score"], paper["why"] = rating["score"], rating["why"]
            matched = paper["keyword_hits"] or paper["author_hits"]
            liked = rating is not None and rating["score"] >= minimum
            if matched or liked:
                seen_day = min(paper["published"], today.isoformat()) if first_run else today.isoformat()
                paper["first_seen"] = seen_day
                memory["papers"][paper["id"]] = paper
                picked += 1
            memory["checked"][paper["id"]] = today.isoformat()
        print(f"Picked {picked} new papers for the page")

    prune(memory, today, days_to_keep)
    save_memory(memory)
    PAGE_FILE.write_text(render_page(memory, settings, now_local, claude_on), encoding="utf-8")
    print(f"Wrote {PAGE_FILE.name} with {len(memory['papers'])} papers")


if __name__ == "__main__":
    run(offline="--offline" in sys.argv)
