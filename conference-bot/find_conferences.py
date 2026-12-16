#!/usr/bin/env python3
"""
=======================================================================
 find_conferences.py  (the conference bot)
=======================================================================
 Runs as part of the daily workflow (.github/workflows/arxiv-daily.yml),
 but only searches once a week (see settings.txt). On other days it
 just rebuilds the page. You never need to edit this file.

 What it does when a search is due:
   1. Asks the INSPIRE-HEP conference database for upcoming meetings
      on your topics.
   2. Adds any websites you listed under [extra conferences].
   3. Lets Claude search the web for relevant meetings INSPIRE misses.
   4. Has Claude read each new meeting's website and note its scope,
      format, how talks and posters are chosen, fees, support, and every
      deadline it can find. Meetings whose deadlines may still change
      are read again every couple of weeks.
   5. Writes conferences.html, sorted by date, with a list of upcoming
      deadlines at the top.

 Without a Claude API key it still lists the INSPIRE meetings, but
 without summaries or deadlines.

 It uses only Python's built-in modules, so nothing has to be installed.
=======================================================================
"""

import html
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent              # the conference-bot folder
SITE = HERE.parent
SETTINGS_FILE = HERE / "settings.txt"
SHARED_SETTINGS = SITE / "arxiv-bot" / "settings.txt"   # [my research], name, time zone
MEMORY_FILE = HERE / "memory.json"
PAGE_FILE = SITE / "conferences.html"

INSPIRE_API = "https://inspirehep.net/api/conferences"
CLAUDE_URL = "https://api.anthropic.com/v1/messages"
DEFAULT_MODEL = "claude-haiku-5-5"
USER_AGENT = "personal-conference-bot/1.0 (GitHub Actions)"
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


# ---------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------
def read_settings(path):
    """Read a settings file: [sections] with one item per line, [options] as key = value."""
    settings = {"options": {}}
    section = None
    if not path.exists():
        return settings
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


def is_off(text):
    return str(text).strip().lower() in ("no", "off", "false", "0")


# ---------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------
def clean(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def strip_html(text):
    return clean(html.unescape(re.sub(r"<[^>]+>", " ", text or "")))


def iso(value):
    value = clean(value)[:10]
    return value if DATE.match(value) else ""


def url_key(url):
    """Host + path of a URL, lower-case, without 'www.' or a trailing slash."""
    parts = urllib.parse.urlsplit(clean(url).lower())
    host = parts.netloc[4:] if parts.netloc.startswith("www.") else parts.netloc
    return host + parts.path.rstrip("/")


def host_of(url):
    return url_key(url).split("/")[0]


def title_key(title):
    return " ".join(re.findall(r"[a-z0-9]+", clean(title).lower()))


def esc(text):
    return html.escape(str(text or ""), quote=True)


def http_get(url, tries=4):
    wait = 6
    for attempt in range(1, tries + 1):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(request, timeout=90) as response:
                return response.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt == tries:
                raise
            print(f"  no answer ({error}); trying again in {wait} s")
            time.sleep(wait)
            wait *= 2


def read_json(text, opener):
    """Pull the JSON object ("{") or array ("[") out of Claude's reply."""
    closer = "}" if opener == "{" else "]"
    first, last = text.find(opener), text.rfind(closer)
    if first == -1 or last <= first:
        return None
    try:
        return json.loads(text[first:last + 1])
    except json.JSONDecodeError:
        return None


# ---------------------------------------------------------------------
# INSPIRE-HEP
# ---------------------------------------------------------------------
def from_inspire(meta):
    titles = meta.get("titles") or [{}]
    address = (meta.get("addresses") or [{}])[0]
    cities = ", ".join(address.get("cities") or [])
    place = ", ".join(x for x in (cities, address.get("country", "")) if x)
    urls = [u.get("value") for u in meta.get("urls") or [] if u.get("value")]
    number = meta.get("control_number")
    return {
        "key": f"inspire-{number}",
        "source": "INSPIRE-HEP",
        "inspire": f"https://inspirehep.net/conferences/{number}",
        "title": clean(titles[0].get("title", "")),
        "acronym": clean((meta.get("acronyms") or [""])[0]),
        "start": iso(meta.get("opening_date", "")),
        "end": iso(meta.get("closing_date", "")),
        "location": place,
        "url": urls[0] if urls else "",
        "description": strip_html((meta.get("short_description") or {}).get("value", ""))[:800],
    }


def fetch_inspire(topics, until):
    query = " OR ".join(f'"{t}"' for t in topics)
    params = urllib.parse.urlencode({
        "q": query, "start_date": "upcoming", "sort": "dateasc", "size": 250,
        "fields": "titles,acronyms,opening_date,closing_date,addresses,urls,short_description,control_number",
    })
    data = json.loads(http_get(f"{INSPIRE_API}?{params}"))
    found = []
    for hit in data.get("hits", {}).get("hits", []):
        conference = from_inspire(hit.get("metadata", {}))
        if conference["title"] and (not conference["start"] or conference["start"] <= until):
            found.append(conference)
    return found


# ---------------------------------------------------------------------
# Claude
# ---------------------------------------------------------------------
def claude_turn(prompt, tools, model, api_key, max_tokens):
    """One question to Claude with server tools (web search / fetch).

    Long turns can pause ("pause_turn"); then the reply is sent back so
    Claude can carry on. Returns every reply received.
    """
    messages = [{"role": "user", "content": prompt}]
    replies = []
    for _ in range(6):
        body = json.dumps({"model": model, "max_tokens": max_tokens, "messages": messages, "tools": tools}).encode("utf-8")
        request = urllib.request.Request(CLAUDE_URL, data=body, headers={
            "x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json",
        })
        with urllib.request.urlopen(request, timeout=600) as response:
            reply = json.load(response)
        replies.append(reply)
        if reply.get("stop_reason") != "pause_turn":
            break
        messages = messages + [{"role": "assistant", "content": reply.get("content", [])}]
    return replies


def reply_text(replies):
    last = replies[-1] if replies else {}
    return "".join(b.get("text", "") for b in last.get("content", []) if b.get("type") == "text")


def urls_seen(replies):
    """Every URL that came back from web search or web fetch in these replies."""
    seen = set()
    for reply in replies:
        for block in reply.get("content", []):
            if block.get("type") == "web_search_tool_result" and isinstance(block.get("content"), list):
                seen.update(r.get("url", "") for r in block["content"] if r.get("url"))
            elif block.get("type") == "web_fetch_tool_result":
                content = block.get("content") or {}
                if content.get("url"):
                    seen.add(content["url"])
    return {u for u in seen if u}


def discover(topics, research, known, today, until, searches, model, api_key):
    """Ask Claude to search the web for meetings INSPIRE doesn't list."""
    prompt = (
        "You are helping a physics PhD student find academic meetings to attend.\n\n"
        f"About the student:\n{research}\n\n"
        f"Find upcoming conferences, workshops and schools between {today} and {until} on these topics: "
        f"{', '.join(topics)}.\n\n"
        "The student already knows about these, so do NOT list them again:\n"
        + "\n".join(f"- {k}" for k in known) + "\n\n"
        f"Use web search (at most {searches} searches) to look for other relevant meetings, for example the "
        "regular series in these fields and well-known schools.\n"
        "Reply with ONLY a JSON array, at most 15 items:\n"
        '[{"title": "...", "url": "https://...", "start": "YYYY-MM-DD"}]\n'
        "Only include meetings whose official website appeared in your search results, and use that exact URL. "
        'Use "" for a start date you did not see.'
    )
    tools = [{"type": "web_search_20250305", "name": "web_search", "max_uses": searches}]
    replies = claude_turn(prompt, tools, model, api_key, max_tokens=3000)
    seen_hosts = {host_of(u) for u in urls_seen(replies)}
    found = []
    for item in read_json(reply_text(replies), "[") or []:
        if not isinstance(item, dict):
            continue
        url = clean(item.get("url", ""))
        if not url.startswith("http") or host_of(url) not in seen_hosts:
            continue                                   # only websites that really came up in the search
        found.append({
            "key": "web-" + url_key(url), "source": "web search", "title": clean(item.get("title", "")),
            "acronym": "", "start": iso(item.get("start", "")), "end": "", "location": "", "url": url,
            "description": "",
        })
    return found


def read_website(conference, research, today, model, api_key):
    """Have Claude read a meeting's website and return its details."""
    facts = [f"Title: {conference['title'] or 'unknown'}"]
    if conference.get("acronym"):
        facts.append(f"Acronym: {conference['acronym']}")
    if conference.get("start"):
        facts.append(f"Dates: {conference['start']} to {conference.get('end') or '?'}")
    if conference.get("location"):
        facts.append(f"Place: {conference['location']}")
    if conference.get("description"):
        facts.append(f"Description: {conference['description']}")
    tools = [{"type": "web_fetch_20250910", "name": "web_fetch", "max_uses": 5, "max_content_tokens": 8000}]
    if conference.get("url"):
        facts.append(f"Official website: {conference['url']}")
        where = "Use web_fetch to read the official website above."
    else:
        tools.append({"type": "web_search_20250305", "name": "web_search", "max_uses": 2})
        where = "No website is listed: use web search to find the official page, then read it with web_fetch."
    prompt = (
        "You are collecting the details of an academic meeting for a physics PhD student.\n\n"
        f"About the student:\n{research}\n\n"
        "The meeting:\n" + "\n".join(facts) + "\n\n"
        f"Today is {today}. {where} Look for the scope and topics, the format (in person, hybrid or online), "
        "the call for abstracts or contributions (deadline, and whether contributed talks and posters are "
        "accepted), registration deadlines and fees, financial support for students, and an important-dates "
        "page. Indico sites usually link pages such as Call for Abstracts, Registration and Timetable from "
        "the overview page; follow links that look useful, reading at most 5 pages in total.\n\n"
        "Then reply with ONLY one JSON object:\n"
        "{\n"
        '  "title": "...", "acronym": "...", "url": "official website you used",\n'
        '  "start": "YYYY-MM-DD", "end": "YYYY-MM-DD", "location": "City, Country",\n'
        '  "format": "in person | hybrid | online | unknown",\n'
        '  "kind": "conference | workshop | school | other",\n'
        '  "summary": "two or three plain sentences on what the meeting covers and who it is for",\n'
        '  "relevance": 0-10, how relevant it is to THIS student\'s research,\n'
        '  "why": "one sentence in the first person, as the student\'s own note, on why it fits (or not)",\n'
        '  "talks": "how talks are chosen, e.g. Contributed talks selected from abstracts / Invited talks only",\n'
        '  "posters": "e.g. Poster session; abstracts accepted / No poster session mentioned",\n'
        '  "deadlines": [{"what": "Abstract submission (talks and posters)", "date": "YYYY-MM-DD", "note": ""}],\n'
        '  "fee": "registration fee if stated", "support": "financial support for students if mentioned",\n'
        '  "status": "details found | partly announced | website not reachable"\n'
        "}\n"
        "Rules: only report dates you actually read on the website, never guess or estimate a deadline. "
        "Deadlines include abstract or contribution submission, early and regular registration, grant or "
        'financial-support applications, and visa-letter requests. Use "" for anything not stated.'
    )
    replies = claude_turn(prompt, tools, model, api_key, max_tokens=4000)
    data = read_json(reply_text(replies), "{")
    if not isinstance(data, dict):
        raise ValueError("Claude's reply had no readable details")
    details = {k: clean(data.get(k, "")) for k in
               ("title", "acronym", "url", "location", "format", "kind", "summary", "why",
                "talks", "posters", "fee", "support", "status")}
    details["start"], details["end"] = iso(data.get("start")), iso(data.get("end"))
    try:
        details["relevance"] = max(0, min(10, int(round(float(data.get("relevance"))))))
    except (TypeError, ValueError):
        details["relevance"] = None
    deadlines = []
    for item in data.get("deadlines") or []:
        if isinstance(item, dict) and clean(item.get("what")) and iso(item.get("date")):
            deadlines.append({"what": clean(item["what"]), "date": iso(item["date"]), "note": clean(item.get("note", ""))})
    details["deadlines"] = sorted(deadlines, key=lambda d: d["date"])
    # keep Claude's website link only if it really read or found that site
    allowed = {host_of(u) for u in urls_seen(replies)} | ({host_of(conference["url"])} if conference.get("url") else set())
    if details["url"] and host_of(details["url"]) not in allowed:
        details["url"] = ""
    details["pages_read"] = sorted(urls_seen(replies))[:8]
    return details


# ---------------------------------------------------------------------
# Memory (memory.json)
# ---------------------------------------------------------------------
def load_memory():
    try:
        memory = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        memory = {}
    memory.setdefault("conferences", {})
    return memory


def save_memory(memory):
    MEMORY_FILE.write_text(json.dumps(memory, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def view(conference):
    """The best-known details of a meeting: what Claude read, else what INSPIRE says."""
    details = conference.get("details") or {}
    merged = dict(conference)
    for field in ("title", "acronym", "start", "end", "location"):
        if details.get(field) and (field in ("start", "end") or not conference.get(field)
                                   or conference.get(field, "").startswith("http")):
            merged[field] = details[field]
    merged["url"] = conference.get("url") or details.get("url", "")
    return merged


def needs_reading(conference, today, recheck_days):
    shown = view(conference)
    if (shown.get("end") or shown.get("start") or "9999") < today.isoformat():
        return False
    if not conference.get("details"):
        return True
    checked = conference.get("checked", "2000-01-01")
    if (today - date.fromisoformat(checked)).days < recheck_days:
        return False
    deadlines = conference["details"].get("deadlines", [])
    return not deadlines or any(d["date"] >= today.isoformat() for d in deadlines)


def already_known(candidate, conferences):
    keys = {title_key(view(c)["title"]) for c in conferences.values()}
    acronyms = {view(c).get("acronym", "").lower() for c in conferences.values()} - {""}
    urls = {url_key(c.get("url", "")) for c in conferences.values()} | \
           {url_key((c.get("details") or {}).get("url", "")) for c in conferences.values()}
    title = title_key(candidate["title"])
    return (url_key(candidate["url"]) in urls or title in keys
            or any(a and re.search(rf"\b{re.escape(a)}\b", candidate["title"].lower()) for a in acronyms))


# ---------------------------------------------------------------------
# The web page
# ---------------------------------------------------------------------
def nice_date(iso_date):
    return datetime.fromisoformat(iso_date).strftime("%-d %b %Y") if iso_date else ""


def nice_range(start, end):
    if not start:
        return "Dates not announced"
    a, b = date.fromisoformat(start), date.fromisoformat(end) if end else None
    if not b or b == a:
        return a.strftime("%-d %B %Y")
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.day}–{b.day} {b:%B %Y}"
    if a.year == b.year:
        return f"{a:%-d %B} – {b:%-d %B %Y}"
    return f"{a:%-d %B %Y} – {b:%-d %B %Y}"


def days_left(iso_date, today):
    n = (date.fromisoformat(iso_date) - today).days
    return "passed" if n < 0 else "today" if n == 0 else "tomorrow" if n == 1 else f"in {n} days"


def meeting_html(conference, today):
    c = view(conference)
    d = conference.get("details") or {}
    name = esc(c["title"] or c["url"])
    title = f'<a href="{esc(c["url"])}">{name}</a>' if c.get("url") else name
    acronym = f' <span class="acronym">{esc(c["acronym"])}</span>' if c.get("acronym") and c["acronym"].lower() not in c["title"].lower() else ""
    meta = [nice_range(c.get("start"), c.get("end")), c.get("location", "")]
    for field in ("format", "kind"):
        if d.get(field) and d[field] != "unknown":
            meta.append(d[field].capitalize())
    if d.get("relevance") is not None:
        meta.append(f'<span class="score">Relevance {d["relevance"]}/10</span>')
    meta_html = "".join(f"<span>{m if m.startswith('<span') else esc(m)}</span>" for m in meta if m)
    parts = [f'<h3>{title}{acronym}</h3>', f'<p class="conf-meta">{meta_html}</p>']
    if d.get("summary"):
        parts.append(f'<p class="summary">{esc(d["summary"])}</p>')
    elif c.get("description"):
        parts.append(f'<p class="summary">{esc(c["description"][:400])}</p>')
    if d.get("why"):
        parts.append(f'<p class="why"><span>For my research:</span> {esc(d["why"])}</p>')
    if d.get("deadlines"):
        rows = []
        for dl in d["deadlines"]:
            past = " past" if dl["date"] < today.isoformat() else ""
            note = f' <span class="note">({esc(dl["note"])})</span>' if dl.get("note") else ""
            rows.append(f'<li class="dl{past}" data-date="{dl["date"]}"><span class="when">{nice_date(dl["date"])}</span>'
                        f'<span>{esc(dl["what"])}{note}</span><span class="left">{days_left(dl["date"], today)}</span></li>')
        parts.append(f'<ul class="deadlines">{"".join(rows)}</ul>')
    elif d:
        parts.append('<p class="pending">Deadlines not announced on the website yet. The bot checks again every couple of weeks.</p>')
    else:
        parts.append('<p class="pending">Not read yet.</p>')
    extras = [(label, d.get(field)) for label, field in
              (("Talks", "talks"), ("Posters", "posters"), ("Fee", "fee"), ("Support", "support"))]
    extras = [f"<span><b>{label}:</b> {esc(value)}</span>" for label, value in extras if value]
    if extras:
        parts.append(f'<p class="extras">{"".join(extras)}</p>')
    if conference.get("inspire"):
        origin = f'Found via <a href="{esc(conference["inspire"])}">INSPIRE-HEP</a>'
    else:
        origin = {"web search": "Found by Claude's web search", "added by you": "Added by me"}.get(conference.get("source", ""), "")
    checked = f"Checked {nice_date(conference['checked'])}" if conference.get("checked") else ""
    src = "".join(f"<span>{x}</span>" for x in (checked, origin) if x)
    parts.append(f'<p class="src">{src}</p>')
    return f'\n      <article class="conf">{"".join(parts)}</article>'


def render_page(memory, settings, shared, now_local, next_search):
    today = now_local.date()
    owner = option(shared, "site owner", "My")
    minimum = option(settings, "minimum relevance", 4)
    topics = ", ".join(settings.get("topics", []))
    upcoming = [c for c in memory["conferences"].values()
                if (view(c).get("end") or view(c).get("start") or "9999") >= today.isoformat()]
    upcoming.sort(key=lambda c: (view(c).get("start") or "9999", view(c)["title"].lower()))
    relevant = [c for c in upcoming if (c.get("details") or {}).get("relevance") is None
                or c["details"]["relevance"] >= minimum]
    others = [c for c in upcoming if c not in relevant]

    deadline_rows = []
    for c in relevant:
        for dl in (c.get("details") or {}).get("deadlines", []):
            if today.isoformat() <= dl["date"] <= (today + timedelta(days=120)).isoformat():
                v = view(c)
                label = v.get("acronym") or v["title"]
                link = f'<a href="{esc(v["url"])}">{esc(label)}</a>' if v.get("url") else esc(label)
                deadline_rows.append((dl["date"], f'<li class="dl" data-date="{dl["date"]}"><span class="when">{nice_date(dl["date"])}</span>'
                                                  f'<span>{esc(dl["what"])}, {link}</span><span class="left">{days_left(dl["date"], today)}</span></li>'))
    deadline_rows.sort()
    deadlines_html = (f'<ul class="deadlines">{"".join(r for _, r in deadline_rows)}</ul>' if deadline_rows
                      else '<p class="pending">No deadlines in the next four months yet.</p>')
    if not memory.get("last_search"):
        deadlines_html = '<p class="pending">The bot hasn\'t searched yet. Its first search fills this page.</p>'

    meetings = "".join(meeting_html(c, today) for c in relevant) or '\n      <p class="pending">No meetings found yet.</p>'
    folded = ""
    if others:
        folded = (f'\n    <details class="others"><summary>{len(others)} less related meeting{"s" if len(others) != 1 else ""}</summary>'
                  + "".join(meeting_html(c, today) for c in others) + "\n    </details>")
    stamp = f"{now_local:%-d %B %Y}"
    next_text = f" Next search: {nice_date(next_search)}." if next_search else ""

    return f"""<!DOCTYPE html>
<!--
  =====================================================================
   conferences.html is WRITTEN BY THE CONFERENCE BOT.
   Don't edit it by hand: your changes would be overwritten.
   To change what the bot looks for, edit conference-bot/settings.txt.
  =====================================================================
-->
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Conferences | {esc(owner)}</title>
  <meta name="robots" content="noindex">
  <link rel="icon" href="images/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=STIX+Two+Text:ital,wght@0,400;0,600;1,400&display=swap">
  <link rel="stylesheet" href="style.css">
  <style>
    .block h3 {{ margin-top: 32px; }}
    .conf {{ padding: 20px 0 22px; border-bottom: 1px solid var(--line); }}
    .conf:last-of-type {{ border-bottom: 0; }}
    .conf h3 {{ margin: 0; font-size: 19px; line-height: 1.35; }}
    .conf h3 a {{ color: var(--text); text-decoration: none; }}
    .conf h3 a:hover {{ color: var(--accent); text-decoration: underline; }}
    .acronym {{ font-family: var(--font-ui); font-size: 14px; font-weight: 500; color: var(--muted); margin-left: 6px; }}
    .conf-meta, .src, .extras {{ display: flex; flex-wrap: wrap; gap: 4px 16px; margin: 8px 0 0;
                                 font-family: var(--font-ui); font-size: 14px; color: var(--muted); }}
    .extras {{ display: grid; gap: 4px; font-size: 14.5px; }}
    .extras b {{ font-weight: 500; color: var(--text); }}
    .src {{ font-size: 13px; }}
    .score {{ color: var(--accent); font-weight: 500; }}
    .summary {{ margin: 10px 0 0; }}
    .why {{ margin: 6px 0 0; color: var(--muted); }}
    .why span {{ font-family: var(--font-ui); font-size: 14px; font-weight: 500; color: var(--accent); }}
    .deadlines {{ list-style: none; margin: 12px 0 0; padding: 0; }}
    .dl {{ display: grid; grid-template-columns: 7.5rem minmax(0, 1fr) auto; gap: 4px 16px; padding: 7px 0;
           border-top: 1px solid var(--line); font-size: 16.5px; }}
    .dl .when {{ font-family: var(--font-ui); font-size: 14px; font-weight: 500; color: var(--accent); padding-top: 3px;
                font-variant-numeric: tabular-nums; }}
    .dl .left {{ font-family: var(--font-ui); font-size: 13px; color: var(--muted); padding-top: 3px; white-space: nowrap; }}
    .dl .note {{ color: var(--muted); }}
    .dl.past {{ opacity: 0.5; }}
    .dl.soon .left {{ color: var(--accent); font-weight: 600; }}
    .pending {{ color: var(--muted); font-size: 16px; margin: 10px 0 0; }}
    details.others, details.about {{ margin-top: 28px; }}
    summary {{ cursor: pointer; font-family: var(--font-ui); font-size: 15px; color: var(--accent); }}
    .topbar-links a[aria-current] {{ color: var(--text); }}
    @media (max-width: 720px) {{
      .dl {{ grid-template-columns: minmax(0, 1fr) auto; }}
      .dl > span:nth-child(2) {{ grid-column: 1 / -1; grid-row: 2; }}
    }}
  </style>
</head>
<body>

<header class="topbar">
  <a class="topbar-name" href="index.html">{esc(owner)}</a>
  <nav class="topbar-links" aria-label="Pages">
    <a href="index.html">Home</a>
    <a href="arxiv.html">arXiv digest</a>
    <a href="conferences.html" aria-current="page">Conferences</a>
  </nav>
</header>

<main>
<section class="block" id="conferences">
  <h2>Conferences</h2>
  <div class="block-body">
    <p class="note">
      Upcoming conferences, workshops and schools on my research topics. Once a week Claude collects them
      from INSPIRE-HEP and the web, reads each meeting's website, and notes the deadlines for talks and posters.
      Always confirm dates on the official website. Updated {stamp}.{next_text}
    </p>

    <h3>Deadlines in the next four months</h3>
    {deadlines_html}

    <h3>Meetings</h3>{meetings}{folded}

    <details class="about">
      <summary>Where this comes from</summary>
      <p class="pending">Topics searched: {esc(topics)}.<br>
      Meetings come from the INSPIRE-HEP conference database, from Claude's web searches,
      and from websites listed in conference-bot/settings.txt. Claude Haiku reads each website and only
      reports dates it found there, but it can still misread a page.</p>
    </details>
  </div>
</section>
</main>

<footer class="footer">
  <p>Conference data from INSPIRE-HEP and the meetings' own websites.</p>
</footer>

<script>
  // Updates "in N days" each time the page is opened.
  {{
    const today = new Date(); today.setHours(0, 0, 0, 0);
    for (const row of document.querySelectorAll('.dl[data-date]')) {{
      const [y, m, d] = row.dataset.date.split('-').map(Number);
      const n = Math.round((new Date(y, m - 1, d) - today) / 86400000);
      const left = row.querySelector('.left');
      if (!left) continue;
      left.textContent = n < 0 ? 'passed' : n === 0 ? 'today' : n === 1 ? 'tomorrow' : 'in ' + n + ' days';
      row.classList.toggle('past', n < 0);
      row.classList.toggle('soon', n >= 0 && n <= 14);
    }}
  }}
</script>

</body>
</html>
"""


# ---------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------
def run():
    settings = read_settings(SETTINGS_FILE)
    shared = read_settings(SHARED_SETTINGS)
    research = "\n".join(settings.get("my research") or shared.get("my research") or ["astroparticle physics"])
    zone = ZoneInfo(option(shared, "time zone", "America/Chicago"))
    now_local = datetime.now(zone)
    today = now_local.date()
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    model = option(settings, "claude model", DEFAULT_MODEL)
    every = max(1, option(settings, "days between searches", 7))
    memory = load_memory()
    conferences = memory["conferences"]

    last = memory.get("last_search")
    manual = os.environ.get("RUN_REASON", "") == "workflow_dispatch"
    due = manual or not last or (today - date.fromisoformat(last)).days >= every
    if is_off(option(settings, "look for conferences", "yes")):
        print("The conference bot is switched off in settings.txt; only rebuilding the page.")
        due = False
    elif not due:
        print(f"No conference search today (last one {last}); only rebuilding the page.")

    if due:
        topics = settings.get("topics", []) or ["neutrino", "dark matter", "astroparticle"]
        until = (today + timedelta(days=31 * option(settings, "months ahead", 12))).isoformat()

        print("Asking INSPIRE-HEP for upcoming conferences...")
        try:
            for found in fetch_inspire(topics, until):
                old = conferences.get(found["key"], {})
                conferences[found["key"]] = {**old, **found, "added": old.get("added", today.isoformat())}
            print(f"  {sum(1 for k in conferences if k.startswith('inspire-'))} INSPIRE meetings known")
        except Exception as error:
            print(f"  Could not reach INSPIRE-HEP today: {error}")

        listed = [u for u in settings.get("extra conferences", []) if u.startswith("http")]
        for url in listed:
            key = "extra-" + url_key(url)
            if key not in conferences:
                conferences[key] = {"key": key, "source": "added by you", "title": "", "acronym": "", "start": "",
                                    "end": "", "location": "", "url": url, "description": "", "added": today.isoformat()}
        for key in [k for k, c in conferences.items() if c.get("source") == "added by you"
                    and c.get("url") not in listed]:
            del conferences[key]                       # you took it off the list

        searches = option(settings, "web searches per run", 6)
        if api_key and searches > 0:
            print(f"Asking Claude to search the web (up to {searches} searches)...")
            known = sorted({view(c).get("acronym") or view(c)["title"] for c in conferences.values() if view(c)["title"]})
            try:
                added = 0
                for found in discover(topics, research, known, today.isoformat(), until, searches, model, api_key):
                    if not already_known(found, conferences):
                        conferences[found["key"]] = {**found, "added": today.isoformat()}
                        added += 1
                print(f"  {added} new meetings from the web search")
            except Exception as error:
                print(f"  Web search did not work today: {error}")

        if api_key:
            limit = option(settings, "websites per run", 25)
            recheck = option(settings, "check again after", 14)
            todo = [c for c in conferences.values() if needs_reading(c, today, recheck)]
            todo.sort(key=lambda c: view(c).get("start") or "9999")
            print(f"Claude will read {min(limit, len(todo))} of {len(todo)} websites that need reading...")
            for conference in todo[:limit]:
                label = view(conference)["title"] or conference["url"]
                try:
                    conference["details"] = read_website(conference, research, today.isoformat(), model, api_key)
                    conference["checked"] = today.isoformat()
                    found = len(conference["details"]["deadlines"])
                    print(f"  read: {label[:70]} ({found} deadlines)")
                except urllib.error.HTTPError as error:
                    detail = error.read().decode("utf-8", "replace")[:200]
                    print(f"  Claude could not read {label[:50]} (HTTP {error.code}): {detail}")
                    if error.code in (401, 402, 403):
                        break                          # bad key or no credit: stop for today
                except Exception as error:
                    print(f"  Claude could not read {label[:50]}: {error}")
        else:
            print("No Claude API key set up: listing INSPIRE meetings without details.")

        # The same meeting found twice (INSPIRE and web search): keep the INSPIRE one.
        by_site = {}
        for key in sorted(conferences, key=lambda k: (not k.startswith("inspire-"), k)):
            site = url_key((conferences[key].get("details") or {}).get("url") or conferences[key].get("url", ""))
            if site and site in by_site and not key.startswith("inspire-"):
                del conferences[key]
            elif site:
                by_site[site] = key
        memory["last_search"] = today.isoformat()

    # forget meetings that are over
    for key in [k for k, c in conferences.items()
                if (view(c).get("end") or view(c).get("start") or "9999") < (today - timedelta(days=1)).isoformat()]:
        del conferences[key]

    last = memory.get("last_search")
    next_search = (date.fromisoformat(last) + timedelta(days=every)).isoformat() if last else ""
    save_memory(memory)
    PAGE_FILE.write_text(render_page(memory, settings, shared, now_local, next_search), encoding="utf-8")
    print(f"Wrote {PAGE_FILE.name} with {len(conferences)} meetings")


if __name__ == "__main__":
    run()
