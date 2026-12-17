#!/usr/bin/env python3
"""
=======================================================================
 make_digest.py  (the arXiv bot)
=======================================================================
 Runs every evening, soon after arXiv announces new papers, with a few
 backup runs overnight (see .github/workflows/arxiv-daily.yml).
 You never need to edit this file: everything you might want to change
 is in settings.txt, next to it.

 What it does, step by step:
   1. Reads settings.txt (categories, keywords, authors, ...).
   2. Asks arXiv for every paper from the last week in those categories.
   3. Skips papers it already looked at on an earlier day (remembered
      in seen.json), so each paper is only "new" once.
   4. WITH a Claude API key (Claude mode): Claude reads every new
      abstract, rates its relevance to your research from 0 to 10,
      writes a two-sentence summary and a note on why it matters to
      you. Papers at or above your minimum score are shown, ranked
      best first. Papers by people on your authors list always show.
      If Claude is unreachable one day, those papers are rated on the
      next run instead.
   5. WITHOUT a key (keyword mode): picks papers whose title or abstract
      contains one of your keywords, or written by someone you follow.
   6. Writes arxiv.html, the page on your website with one list per day.
      Papers announced in the evening are listed under the next day,
      the same date arXiv gives them.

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

# arXiv announces new papers at 8 PM New York time (7 PM in Iowa) and dates
# them the next day. Papers collected from this hour on go on tomorrow's list.
ARXIV_ZONE = ZoneInfo("America/New_York")
NEXT_DAY_FROM = 19          # 7 PM New York time, an hour before the announcement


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


BIG_COLLABORATION = 30     # author matches don't count on papers with more authors than this


def author_hits(paper, watch_list):
    """Names from the authors list that appear among the paper's authors.

    Large collaboration papers (IceCube, EUSO, ...) list hundreds of names,
    so a match there says little; those are left to the keywords or Claude.
    """
    if len(paper["authors"]) > BIG_COLLABORATION:
        return []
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
    """Ask Claude to rate, summarise and explain each paper.

    Returns {id: {"score": 0-10, "summary": "...", "why": "..."}}.
    Papers in a batch that fails are simply missing from the result,
    so the next run tries them again.
    """
    research = "\n".join(settings["my research"]) or "astroparticle physics"
    keywords = ", ".join(settings["keywords"])
    model = option(settings, "claude model", CLAUDE_MODEL)
    ratings = {}
    for start in range(0, len(papers), CLAUDE_BATCH):
        chunk = papers[start:start + CLAUDE_BATCH]
        listing = "\n\n".join(f"[{p['id']}] {p['title']}\n{p['abstract']}" for p in chunk)
        prompt = (
            "You are helping a physics PhD student choose which of today's new arXiv papers to read.\n\n"
            f"About the student and their research:\n{research}\n\n"
            f"Topics they follow: {keywords}\n\n"
            "For EACH paper below, rate how relevant it is to this student's OWN research, from 0 to 10:\n"
            "10 = exactly their topic, a must-read; 8-9 = closely related and directly useful;\n"
            "6-7 = related, worth a look; 3-5 = same broad field only; 0-2 = unrelated.\n"
            "Be strict: in a busy category most papers should score below 5.\n\n"
            "Reply with ONLY a JSON array, one object per paper, in the same order as the papers:\n"
            '[{"id": "2512.01234", "score": 7, "summary": "...", "why": "..."}]\n'
            "For papers scoring 5 or more:\n"
            '- "summary": two plain sentences, at most 50 words, on what the paper does and finds.\n'
            '- "why": one sentence, at most 25 words, written as the student\'s own note in the first '
            "person, on how it connects to their work (for example: \"New forward charm cross sections "
            "I could feed into my MCEq prompt-flux runs.\").\n"
            'For papers scoring below 5, use "" for both.\n\n'
            f"Papers:\n\n{listing}"
        )
        body = json.dumps({
            "model": model,
            "max_tokens": 12000,
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8")
        request = urllib.request.Request(CLAUDE_URL, data=body, headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        })
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                reply = json.load(response)
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", "replace")[:300]
            print(f"  Claude could not rate this batch (HTTP {error.code}): {detail}")
            if error.code in (401, 402, 403):          # bad key or no credit: no point going on
                break
            continue
        except Exception as error:
            print(f"  Claude could not rate this batch: {error}")
            continue
        text = "".join(block.get("text", "") for block in reply.get("content", []) if block.get("type") == "text")
        wanted = {p["id"] for p in chunk}
        for item in read_json_list(text):
            try:
                paper_id = str(item["id"]).strip()
                if paper_id not in wanted:
                    continue
                ratings[paper_id] = {
                    "score": max(0, min(10, int(round(float(item.get("score", 0)))))),
                    "summary": clean(str(item.get("summary", ""))),
                    "why": clean(str(item.get("why", ""))),
                }
            except (KeyError, TypeError, ValueError):
                continue
        print(f"  Claude has rated {len(ratings)} of {len(papers)} papers")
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
    memory.setdefault("checked", {})   # every paper already looked at: id -> day first seen
    memory.setdefault("rated", {})     # papers Claude has already rated: id -> date
    return memory


def save_memory(memory):
    MEMORY_FILE.write_text(json.dumps(memory, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def prune(memory, today, days_to_keep):
    oldest_shown = (today - timedelta(days=days_to_keep - 1)).isoformat()
    oldest_checked = (today - timedelta(days=max(30, days_to_keep + LOOK_BACK_DAYS))).isoformat()
    memory["papers"] = {k: v for k, v in memory["papers"].items() if v["first_seen"] >= oldest_shown}
    memory["checked"] = {k: v for k, v in memory["checked"].items() if v >= oldest_checked}
    memory["rated"] = {k: v for k, v in memory["rated"].items() if v >= oldest_checked}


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
    tags = ""
    if paper.get("score") is None:          # keyword mode: show which keywords matched
        tags = "".join(f'<span class="tag">{esc(k)}</span>' for k in paper.get("keyword_hits", []))
    if paper.get("author_hits"):
        tags += '<span class="tag">author I follow</span>'
    score = paper.get("score")
    rating = f'<span class="score">Relevance {score}/10</span>' if score is not None else ""
    summary = f'<p class="summary">{esc(paper["summary"])}</p>' if paper.get("summary") else ""
    why = f'<p class="why"><span>For my research:</span> {esc(paper["why"])}</p>' if paper.get("why") else ""
    why = summary + why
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


def render_page(memory, settings, now_local, list_day, claude_on, minimum=7):
    owner = option(settings, "site owner", "My")
    categories = ", ".join(settings["categories"])
    by_day = {}
    for paper in memory["papers"].values():
        by_day.setdefault(paper["first_seen"], []).append(paper)

    days_html = []
    today = list_day.isoformat()
    if not memory["checked"]:
        days_html.append("""
    <p class="empty">The bot hasn't run yet. Its first run fills this page with the last week of papers.</p>""")
    elif today not in by_day:
        days_html.append(f"""
    <h3>{list_day:%A, %-d %B %Y}</h3>
    <p class="empty">No new matches today. (arXiv announces no new papers on Friday and Saturday nights.)</p>""")
    for day in sorted(by_day, reverse=True):
        papers = sorted(by_day[day], key=sort_key)
        label = datetime.fromisoformat(day).strftime("%A, %-d %B %Y")
        count = f"{len(papers)} paper" + ("s" if len(papers) != 1 else "")
        items = "".join(paper_html(p) for p in papers)
        days_html.append(f"""
    <h3>{label} <span class="count">{count}</span></h3>
    <ol class="papers">{items}
    </ol>""")

    if claude_on:
        intro = (f"Every evening, when arXiv announces new papers, Claude reads all new abstracts in "
                 f"{esc(categories)}, ranks the papers by how relevant they are to my research, "
                 "and summarises the best ones.")
        criteria = (f"Claude shows papers it rates {minimum}/10 or higher, plus every paper by an author I follow. "
                    "The keywords below are hints for Claude.")
    else:
        intro = f"New papers in {esc(categories)} that match my topics, collected every evening by a small bot."
        criteria = "Papers are picked when they match a keyword or an author below."
    stamp = f"{now_local:%-d %B %Y, %-I:%M %p} {now_local:%Z}"
    keyword_list = ", ".join(esc(k) for k in settings["keywords"])
    author_list = ", ".join(esc(a) for a in settings["authors"]) or "none"

    return f"""<!DOCTYPE html>
<!--
  =====================================================================
   arxiv.html is WRITTEN BY THE ARXIV BOT every evening.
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
  <link rel="stylesheet" href="style.css">
  <style>
    .papers {{ margin: 0 0 8px; padding-left: 2em; }}
    .papers > li::marker {{ font-family: var(--font-ui); font-size: 15px; font-weight: 500; color: var(--accent); }}
    .paper {{ padding: 16px 0 18px 6px; border-bottom: 1px solid var(--line); }}
    .paper:last-child {{ border-bottom: 0; }}
    .paper-title {{ display: block; color: var(--text); font-weight: 600; line-height: 1.4; text-decoration: none; }}
    .paper-title:hover {{ color: var(--accent); text-decoration: underline; }}
    .paper-authors {{ display: block; color: var(--muted); font-size: 16px; margin-top: 2px; }}
    .paper-authors strong {{ color: var(--text); font-weight: 600; }}
    .paper-meta {{ display: flex; flex-wrap: wrap; align-items: center; gap: 6px 14px; margin-top: 8px;
                  font-family: var(--font-ui); font-size: 14px; color: var(--muted); }}
    .tag {{ border: 1px solid var(--line); border-radius: 999px; padding: 1px 10px; }}
    .score {{ color: var(--accent); font-weight: 500; }}
    .summary {{ margin: 10px 0 0; }}
    .why {{ margin: 6px 0 0; color: var(--muted); }}
    .why span {{ font-family: var(--font-ui); font-size: 14px; font-weight: 500; color: var(--accent); }}
    @media (max-width: 720px) {{ .papers {{ padding-left: 1.6em; }} }}
    details {{ margin-top: 8px; }}
    summary {{ cursor: pointer; font-family: var(--font-ui); font-size: 14px; color: var(--accent); }}
    details p {{ font-size: 16.5px; color: var(--muted); margin: 8px 0 0; }}
    .count {{ font-family: var(--font-ui); font-size: 14px; font-weight: 400; color: var(--muted); margin-left: 8px; }}
    .empty {{ color: var(--muted); }}
    .page h3:first-of-type {{ margin-top: 28px; }}
    .source-note {{ font-family: var(--font-ui); font-size: 13.5px; color: var(--muted); margin-top: 36px; }}
  </style>
  <script>window.MathJax = {{ tex: {{ inlineMath: [['$', '$'], ['\\\\(', '\\\\)']] }} }};</script>
  <script defer src="https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-chtml.js"></script>
</head>
<body>
<div class="layout">

  <!-- The top bar, sidebar and footer come from sidebar.js (same on every page). -->
  <header class="topbar" id="topbar"></header>
  <aside class="sidebar" id="sidebar"></aside>

  <main class="page">
    <h1 class="page-title">arXiv digest</h1>
    <p class="note">
      {intro}
      Updated {stamp}.
    </p>
{''.join(days_html)}
    <details class="watching">
      <summary>What the bot looks for</summary>
      <p>{criteria}<br>Keywords: {keyword_list}.<br>Authors: {author_list}.</p>
    </details>
    <p class="source-note">Paper titles, authors and abstracts come from arXiv.org.</p>
  </main>

  <footer class="footer" id="footer"></footer>
</div>

<!-- sidebar.js builds the sidebar, top bar and footer; space.js draws the night sky. -->
<script src="sidebar.js"></script>
<script src="space.js"></script>
</body>
</html>
"""


# ---------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------
def should_show(paper, minimum, keep_keyword_matches):
    """Decide whether a paper goes on the page."""
    if paper.get("author_hits"):                 # people you follow: always
        return True
    if "score" in paper:                         # Claude has rated it: its score decides
        if paper["score"] >= minimum:
            return True
        return keep_keyword_matches and bool(paper.get("keyword_hits"))
    return bool(paper.get("keyword_hits"))       # not rated (no key, or Claude was down): keywords decide


def list_date(now):
    """The date this run's papers are listed under: arXiv's date for them.

    From 7 PM New York time on, that is tomorrow, so papers collected on
    Wednesday evening appear under Thursday, ready for Thursday morning.
    """
    new_york = now.astimezone(ARXIV_ZONE)
    if new_york.hour >= NEXT_DAY_FROM:
        return new_york.date() + timedelta(days=1)
    return new_york.date()


def listing_day(paper, memory):
    """The day a paper belongs to on the page: the day the bot first saw it.

    On the very first run the bot sees a whole week at once, so those
    papers are filed under the day they were submitted instead.
    """
    seen = memory["checked"][paper["id"]]
    if seen == memory.get("started"):
        return min(paper["published"] or seen, seen)
    return seen


def run(offline=False):
    settings = read_settings()
    zone = ZoneInfo(option(settings, "time zone", "America/Chicago"))
    now_local = datetime.now(zone)
    today = list_date(now_local)               # in the evening: tomorrow's list
    today_s = today.isoformat()
    days_to_keep = max(1, option(settings, "days to keep", 14))
    minimum = option(settings, "claude minimum score", 6)
    keep_keyword_matches = option(settings, "always show keyword matches", "no").lower() in ("yes", "on", "true")
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    memory = load_memory()
    if not memory["checked"]:
        memory["started"] = today_s
    elif "started" not in memory:
        memory["started"] = min(memory["checked"].values())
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

        for paper in recent:
            paper["keyword_hits"] = keyword_hits(paper, settings["keywords"])
            paper["author_hits"] = author_hits(paper, settings["authors"])
        for paper in new:
            memory["checked"][paper["id"]] = today_s

        # Claude rates every paper from the last week that it hasn't rated yet.
        # That includes papers from days when Claude couldn't be reached.
        ratings = {}
        if api_key:
            to_rate = [p for p in recent if p["id"] not in memory["rated"]]
            if to_rate:
                print(f"Asking Claude to rate {len(to_rate)} papers...")
                try:
                    ratings = ask_claude(to_rate, settings, api_key)
                except Exception as error:
                    print(f"Claude is not available today: {error}")
                for paper_id in ratings:
                    memory["rated"][paper_id] = today_s
                left = len(to_rate) - len(ratings)
                if left:
                    print(f"{left} papers could not be rated; the next run will try them again.")
        else:
            print("No Claude API key set up: picking papers by keywords and authors only.")

        touched = {p["id"] for p in new} | set(ratings)
        before = set(memory["papers"])
        for paper in recent:
            paper_id = paper["id"]
            if paper_id not in touched:
                continue
            old = memory["papers"].get(paper_id, {})
            if paper_id in ratings:
                paper.update(ratings[paper_id])
            else:
                for field in ("score", "summary", "why"):
                    if field in old:
                        paper[field] = old[field]
            paper["first_seen"] = old.get("first_seen") or listing_day(paper, memory)
            if should_show(paper, minimum, keep_keyword_matches):
                memory["papers"][paper_id] = paper
            else:
                memory["papers"].pop(paper_id, None)
        after = set(memory["papers"])
        print(f"Added {len(after - before)} papers to the page, took off {len(before - after)}")

    claude_on = bool(api_key) and any("score" in p for p in memory["papers"].values())
    prune(memory, today, days_to_keep)
    save_memory(memory)
    page = render_page(memory, settings, now_local, today, claude_on, minimum)
    old_page = PAGE_FILE.read_text(encoding="utf-8") if PAGE_FILE.exists() else ""
    if without_time(page) == without_time(old_page):
        # Only the "Updated" time would change: keep the old page, so the
        # backup runs overnight don't change the website for nothing.
        print(f"No changes for {PAGE_FILE.name}")
        return
    PAGE_FILE.write_text(page, encoding="utf-8")
    print(f"Wrote {PAGE_FILE.name} with {len(memory['papers'])} papers")


def without_time(page):
    return re.sub(r"\n\s*Updated [^\n]*", "", page)


if __name__ == "__main__":
    run(offline="--offline" in sys.argv)
