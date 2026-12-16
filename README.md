# Your academic website: how to edit it and put it online

No web-design knowledge needed. If you can edit a LaTeX file, you can edit this.

## What's in this folder

Every part of the site is its own page. All pages share the same sidebar on the left (your photo, name, icon links, menu and contact details), which comes from one file, `sidebar.js`. Change something there once and it changes on every page.

| File | What it is | Do you edit it? |
|---|---|---|
| `index.html` | Home page: your bio, your research "in plain words", the note for students | **Yes** |
| `news.html` | News items | **Yes** |
| `research.html` | Research overview and projects | **Yes** |
| `publications.html` | Your papers | **Yes** |
| `talks.html` | Talks and posters | **Yes** |
| `teaching.html` | Courses you have taught | **Yes** |
| `outreach.html` | Outreach and public talks | **Yes** |
| `cv.html` | Short CV and the "Download full CV" button | **Yes** |
| `sidebar.js` | The sidebar, top bar and footer on every page: name, position, photo, icon links, menu, contact details | **Yes**, only the settings at the top |
| `style.css` | Colours, fonts, spacing | Only PART 1 at the top, for new colours |
| `space.js` | The night landscape behind the sidebar (stars, Milky Way, hills, campfire) | Only to switch parts off |
| `arxiv.html`, `conferences.html` | Pages written by the two bots | **No**, the bots rewrite them |
| `images/Das.jpg` | Your photo | Replace it when you like |
| `images/favicon.svg` | The little icon on the browser tab (a ν) | Optional |
| `files/CV.pdf` | Your CV | Replace it whenever you update your CV |

Keep all of these together in one folder, with the same names. The website finds its pieces by their file names.

---

## Step 1: Get a proper text editor (free)

Download **Visual Studio Code** from https://code.visualstudio.com. Then use *File → Open Folder* and pick this website folder.

Don't edit the files in Word or Pages: they add hidden formatting that breaks web pages. VS Code also colours the code, so it's easy to see what is a tag and what is your text.

## Step 2: Look at your website on your own computer

Double-click `index.html`. It opens in your web browser, and the menu on the left takes you to the other pages.

The editing loop is always the same:

1. Change something in VS Code.
2. Save (Ctrl+S on Windows/Linux, Cmd+S on Mac).
3. Refresh the browser (F5, or Cmd+R on Mac).

Tip: in VS Code, install the free extension **Live Server** (Extensions icon on the left, search "Live Server"). Then right-click `index.html` and choose *Open with Live Server*; the browser refreshes by itself every time you save.

---

## Step 3: Common edits

The grey text between `<!--` and `-->` (in the `.html` files) or after `//` (in `sidebar.js`) is comments: notes for you that never appear on the website. Each page starts with a comment saying what it holds, and `index.html` starts with a one-minute HTML guide.

### Things on one page

**Add a paper, talk, news item, course or outreach event.** Open the page (`publications.html`, `talks.html`, `news.html`...). Each list has one block marked like this:

```html
<!-- COPY FROM HERE (one paper) -->
<li>
  ...
</li>
<!-- TO HERE -->
```

Copy everything from `<li>` to `</li>`, paste it just above the first item, and change the words. Publications are numbered automatically, so you never have to renumber.

**Change a link inside a page.** A link looks like `<a href="ADDRESS">Words people click</a>`. Change the address inside the quotes; change the words between `>` and `</a>`.

**Write math** (on the Research and Publications pages). Use LaTeX as usual: `$\nu = 2/3$` for inline, `$$ ... $$` for a centred equation. For a real dollar sign, type `\$`. To use math on another page, copy the three MathJax lines from the `<head>` of `research.html` into that page's `<head>`.

### Things on every page: edit `sidebar.js`

Open `sidebar.js`. Everything you'd want to change is in the numbered settings at the top (1. ABOUT YOU, 2. YOUR ICON LINKS, and so on). Change only the words inside the quotes "like this", and keep the commas at the ends of the lines. Leave the code below the settings alone.

**Your name, position or photo:** the `ME` settings. Use a roughly square photo, about 600×600 pixels, saved in the `images` folder. If its name isn't `Das.jpg`, change `photo: "images/Das.jpg"` to match (capital letters count).

**Your icon links** (email, CV, LinkedIn, INSPIRE, ORCID, GitHub, Facebook, Instagram): the `LINKS` list. Each line has the icon's name, the words shown when the mouse rests on it, and the address. To change an address, edit the `url`. To remove an icon, delete its whole line. To reorder, move the lines.

**Your GitHub link:** it points to `https://github.com/LakshaPradip`, the account that hosts this website. If you make a different GitHub account for your code, change that `url`.

**Your contact details** (the email and office address under the menu): the `CONTACT` settings.

**The menu:** the `MENU` list. Each line is the words shown and the page it opens. The arXiv digest and Conferences links in the top bar are in `TOP_LINKS`.

**The footer** (© line at the bottom of each page): `FOOTER`.

### Adding or removing a page

**Remove a page you don't need** (say, Teaching). Delete its line from `MENU` in `sidebar.js`. You can leave `teaching.html` in the folder or delete it.

**Add a new page** (say, Software):

1. Make a copy of a page with a similar layout, for example `talks.html`, and name it `software.html` (lowercase, no spaces).
2. In the new file, change the `<title>` line and the `<h1 class="page-title">` heading, and replace the items with your own.
3. In `sidebar.js`, add a line to `MENU`, where you want it to appear: `{ label: "Software", page: "software.html" },`

### Colours and the night landscape

**Change the colours.** Open `style.css` and edit PART 1 at the top. Changing `--accent` changes the links, dates, buttons, the icons and the campfire glow all at once. A few ready-made colours are listed right there. `--space` is the night sky behind the sidebar, `--starlight` the colour of the stars, and `--background` the rest of the page.

**Change the night landscape.** Open `space.js` and set `campfire`, `trees`, `milkyWay` or `shootingStars` to `false` at the top of the file. To remove the scene altogether, delete the line `<script src="space.js"></script>` near the bottom of every page; the sidebar then becomes plain dark sky.

**Something broke?** Usually a tag was deleted by accident, often a closing one like `</li>`, or in `sidebar.js` a quote or comma. Press Ctrl+Z (Cmd+Z) until it works again, then redo the change more carefully. If the whole sidebar disappears, the problem is in `sidebar.js`.

---

## Step 4: Put changes online

Your website lives at https://lakshapradip.github.io, from the GitHub repository `LakshaPradip/lakshapradip.github.io`.

1. Edit the files on your computer and check them in the browser.
2. On GitHub, open the repository and click **Add file → Upload files**.
3. Drag in the files you changed (a file with the same name replaces the old one; dragging a folder keeps it as a folder). Click **Commit changes**.
4. Wait a minute or two, then refresh your website.

For a tiny fix you can also click a file on GitHub and use the pencil icon to edit it right there.

GitHub Actions publishes the site (Settings → Pages → Source → GitHub Actions), because the bots need it. Each upload and each bot run puts the site online again by itself.

On a free account the repository is public, so anyone can see these files. That's normal for a website, but don't put anything private in this folder.

---

## The arXiv bot

The `arxiv-bot` folder holds a small bot that collects new arXiv papers on your topics every morning and has Claude rank them against your research on `arxiv.html`. Its guide is `arxiv-bot/README.md`; to change what it looks for, edit `arxiv-bot/settings.txt`.

## The conference bot

The `conference-bot` folder holds a second bot. Once a week it finds upcoming conferences, workshops and schools in your fields, has Claude read their websites, and lists them with their deadlines on `conferences.html`. Its guide is `conference-bot/README.md`.

Both bot pages use the same sidebar as the rest of the site, so changes in `sidebar.js` show up there too.

---

## Troubleshooting

- **The page shows plain text with no colours or layout.** `style.css` is missing, renamed, or not in the same folder as the page.
- **The sidebar is empty.** `sidebar.js` is missing, or a quote or comma in its settings was deleted. Undo your last change to it.
- **My photo doesn't show up online, though it works on my computer.** GitHub cares about capital letters: `Das.JPG` is not `Das.jpg`. Make the file name and the `photo` setting in `sidebar.js` match exactly.
- **Math shows as `$\nu$` instead of a symbol.** You are offline, the page doesn't have the MathJax lines in its `<head>`, or the `$` signs don't come in pairs.
- **I changed something but the website online didn't change.** Wait a couple of minutes, then force-refresh with Ctrl+Shift+R (Cmd+Shift+R on Mac).
- **Old links such as `lakshapradip.github.io/#publications`** (from before the site had separate pages) still work: they jump to the new page.
