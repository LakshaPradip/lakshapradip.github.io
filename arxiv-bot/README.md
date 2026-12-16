# Your arXiv bot

Every morning this bot reads the new papers in your arXiv categories and publishes a ranked daily list at:

**https://lakshapradip.github.io/arxiv.html**

**With Claude switched on (step 4 below):** Claude reads every new abstract and rates how relevant it is to your own research, from 0 to 10. For each paper that makes the cut it writes a two-sentence summary and a note on why it matters for your work. Each day's list is ranked best first. Papers by people you follow always appear, and so do good papers that use none of your keywords.

**Without Claude:** the bot picks papers that contain one of your keywords or are written by people you follow.

## What's in here

| File | What it is | Do you edit it? |
|---|---|---|
| `arxiv-bot/settings.txt` | Your categories, keywords, authors and research description | **Yes**, this is the one to edit |
| `arxiv-bot/make_digest.py` | The bot itself | No |
| `arxiv-bot/seen.json` | The bot's memory of papers it has already looked at | No (the bot updates it) |
| `arxiv.html` | The page with your daily lists | No (the bot rewrites it every morning) |
| `.github/workflows/arxiv-daily.yml` | Tells GitHub when to run the bot | No |

---

## One-time setup

### 1. Add the files to your repository

On GitHub, open your `lakshapradip.github.io` repository and click **Add file → Upload files**. Drag in the `arxiv-bot` folder and `arxiv.html`, then click **Commit changes**.

The workflow file goes in a hidden folder (its name starts with a dot), so create it by hand:

1. Click **Add file → Create new file**.
2. In the name box, type exactly `.github/workflows/arxiv-daily.yml`. Each `/` you type turns the part before it into a folder.
3. Open `arxiv-daily.yml` from the download on your computer in a text editor, copy everything, and paste it into the big box on GitHub.
4. Click **Commit changes**.

### 2. Let the workflow publish your website

Pages that the bot changes only go live if GitHub Actions publishes your site, so switch this setting once:

**Settings → Pages → Build and deployment → Source → GitHub Actions**

Nothing changes in how you edit your site. Every time you change a file, the workflow republishes the whole site within a minute or two.

### 3. Test it

1. Click the **Actions** tab of your repository.
2. In the left column, click **Daily arXiv digest and website**.
3. Click **Run workflow** (on the right), then the green **Run workflow** button.
4. After a minute or two you should see a green tick. Open https://lakshapradip.github.io/arxiv.html.

The first run fills the page with the last week of papers. After that, each morning adds a new day's list.

### 4. Switch on Claude

This needs a Claude API key, which is separate from a Claude.ai subscription and paid per use.

1. Go to **platform.claude.com**, sign in, and open **Billing**. Add credits; the smallest amount you can buy is $5.
2. Open **API keys** and click **Create key**. Copy the key; it is only shown once.
3. In your GitHub repository, go to **Settings → Secrets and variables → Actions → New repository secret**.
4. For the name, type `ANTHROPIC_API_KEY`. Paste the key as the secret and click **Add secret**.

From the next run on, Claude rates the papers. On its first run with the key it also goes back over the past week, so the whole page gets ranked and summarised straight away.

The bot uses Claude Haiku 5.5, the cheapest model. A normal day costs well under one cent, and the first run (a whole week of papers) a few cents, so $5 should last a long time. If you'd like sharper judgment, set `claude model = claude-sonnet-5-5` in `settings.txt`; it costs about 20 times more, still only a few dollars a month. You can see your spending on the Billing page.

If Claude can't be reached one morning (or your credit runs out), that day's papers are picked by keywords and Claude rates them on the next run that works.

GitHub keeps the key secret: it never appears on your website or in your files.

---

## Changing what it looks for

Open `arxiv-bot/settings.txt` on GitHub, click the **pencil icon**, edit, and click **Commit changes**. The notes inside the file explain each section:

- **[my research]**: the most important part when Claude is on. Claude reads it before judging every paper, so describe your work, your methods and the kinds of papers you want, as specifically as you can. Adding a new paper of yours here helps too.
- **[categories]**: which arXiv listings to scan (for example `hep-ph`, `astro-ph.HE`).
- **[keywords]**: with Claude, hints about what you follow; without Claude, the words that decide what is picked.
- **[authors]**: people whose papers you always want to see (except big collaboration papers with more than 30 authors).
- **[options]**: Claude's minimum score (raise it for a shorter list), whether to keep low-scoring keyword matches, which Claude model to use, how many days to keep, your time zone, and a switch to pause the bot.

Changing the settings affects papers from the next run on. Papers the bot already looked at are not checked again.

## Good to know

- **When it runs:** every day at about 4:37 AM Iowa time. GitHub sometimes starts scheduled runs a bit late. arXiv announces new papers Sunday to Thursday evenings, so Saturday and Sunday mornings usually say "No new matches today".
- **Putting it in your site's menu:** the page isn't linked from your main page yet. To add it, open `index.html`, find the MENU BAR section, and add this line with the other menu links: `<a href="arxiv.html">arXiv digest</a>`
- **Google:** the page asks search engines not to list it, so searching for your name still shows your main page first.
- **Pausing it:** in `settings.txt`, set `collect papers = no`. Your website keeps publishing as normal. Don't disable the whole workflow on the Actions tab: it also publishes your website.
- **If GitHub pauses it:** GitHub can switch off scheduled runs in a repository that has had no activity for 60 days. If it emails you about this, open the **Actions** tab, click the workflow, and click **Enable workflow**.
- **If a run fails** (a red ✗ on the Actions tab): click it to see which step failed. If it's **Publish the website**, check that step 2 above is done. If arXiv or Claude is down, the bot keeps yesterday's list and tries again the next morning.
