# Your conference bot

Once a week this bot looks for upcoming conferences, workshops and schools in your fields (neutrino physics and phenomenology, dark matter, astroparticle and cosmic-ray physics). It publishes them at:

**https://lakshapradip.github.io/conferences.html**

How it works:

1. It asks the **INSPIRE-HEP** conference database for upcoming meetings on your topics.
2. **Claude searches the web** for relevant meetings that INSPIRE doesn't list yet.
3. **Claude reads each meeting's website** and notes:
   - what it covers, and a relevance score for your research
   - the dates, place and format (in person, hybrid or online)
   - whether contributed talks and posters are accepted
   - **every deadline it finds**: abstracts, registration, financial support, visa letters
   - fees and support for students
4. The page opens with **all deadlines in the next four months**, each with a countdown, followed by the meetings in date order.

Meetings whose deadlines aren't announced yet are read again every two weeks, so new deadlines appear as organisers publish them. Meetings that are over drop off automatically.

## What's in here

| File | What it is | Do you edit it? |
|---|---|---|
| `conference-bot/settings.txt` | Topics, extra websites, how often to search, limits | **Yes** |
| `conference-bot/find_conferences.py` | The bot itself | No |
| `conference-bot/memory.json` | What the bot has found and read so far | No (the bot updates it) |
| `conferences.html` | The page | No (the bot rewrites it) |

Claude judges relevance using the **[my research]** description in `arxiv-bot/settings.txt`, so both bots share one description of your work.

## When it runs

It runs as part of the same daily workflow as the arXiv bot, but only searches every 7 days. On the other days it just rebuilds the page. To search straight away (for example after changing the settings), open the **Actions** tab, click **Daily arXiv digest and website**, then **Run workflow**.

## Changing what it looks for

Edit `conference-bot/settings.txt` on GitHub (click the file, then the **pencil icon**):

- **[topics]**: the subjects searched in INSPIRE and on the web.
- **[extra conferences]**: paste the website of any meeting the bot misses, one per line. The bot adds it and reads its details. Delete the line to remove it again.
- **[options]**:
  - how often to search
  - how far ahead to look
  - how many web searches and websites Claude may use per run
  - the relevance below which meetings are folded away
  - a switch to pause the bot

## Cost

It uses your Claude API key, the same one as the arXiv bot. Reading a website costs about 1 cent, and each web search 1 cent. The first run reads every meeting at once, roughly 20–30 cents. After that, a weekly run typically costs around 10–15 cents, so about 50 cents a month. Lower `web searches per run` or `websites per run` in the settings to spend less.

## Good to know

- **Always confirm on the official website.** Claude only reports dates it read on a meeting's website and never guesses a deadline, but it can misread a page. Some websites only work with JavaScript, and Claude can't read those; they show "Deadlines not announced on the website yet".
- **Putting it in your site's menu:** in `index.html`, find the MENU BAR section and add `<a href="conferences.html">Conferences</a>` with the other links. The arXiv and conference pages already link to each other.
- **Google:** like the arXiv page, this page asks search engines not to list it.
