# Your academic website: how to edit it and put it online

No web-design knowledge needed. If you can edit a LaTeX file, you can edit this.

## What's in this folder

| File | What it is | Do you edit it? |
|---|---|---|
| `index.html` | All the text on your website | **Yes**, this is the main one |
| `style.css` | Colours, fonts, spacing | Only the top part (PART 1) if you want new colours |
| `space.js` | The outer-space scene at the top (stars, Earth's edge, cosmic rays) | No |
| `images/profile.jpg` | Your photo (a grey placeholder for now) | Replace it with your own photo |
| `images/favicon.svg` | The little icon on the browser tab (a ν) | Optional |
| `files/CV.pdf` | Your CV | Replace it whenever you update your CV |

Keep all of these together in one folder, with the same names. The website finds its pieces by their file names.

---

## Step 1: Get a proper text editor (free)

Download **Visual Studio Code** from https://code.visualstudio.com. Then use *File → Open Folder* and pick this website folder.

Don't edit the files in Word or Pages: they add hidden formatting that breaks web pages. VS Code also colours the code, so it's easy to see what is a tag and what is your text.

## Step 2: Look at your website on your own computer

Double-click `index.html`. It opens in your web browser.

The editing loop is always the same:

1. Change something in `index.html` in VS Code.
2. Save (Ctrl+S on Windows/Linux, Cmd+S on Mac).
3. Refresh the browser (F5, or Cmd+R on Mac).

Tip: in VS Code, install the free extension **Live Server** (Extensions icon on the left, search "Live Server"). Then right-click `index.html` and choose *Open with Live Server*; the browser refreshes by itself every time you save.

---

## Step 3: Common edits

Open `index.html`. Every part of the page starts with a banner that says `SECTION:`, so search (Ctrl+F / Cmd+F) for `SECTION:` to hop between them. The grey text between `<!--` and `-->` is comments: notes for you that never appear on the website.

**Your details.** Your name, research, papers, talks, teaching and contact details are already filled in from your CV. Read through once and fix anything you'd phrase differently.

**Your photo.** Use a roughly square photo, about 600×600 pixels. Save it in the `images` folder as `profile.jpg`, replacing the placeholder. If your photo is a `.png`, either convert it or change `src="images/profile.jpg"` to `src="images/profile.png"` in `index.html`.

**Updating your CV.** Export your new CV as a PDF, name it `CV.pdf`, and put it in the `files` folder, replacing the old one.

**Add a paper, talk, news item, course or award.** Each list has one block marked like this:

```html
<!-- COPY FROM HERE (one paper) -->
<li>
  ...
</li>
<!-- TO HERE -->
```

Copy everything from `<li>` to `</li>`, paste it just above the first item, and change the words. Publications are numbered automatically, so you never have to renumber.

**Change a link.** A link looks like `<a href="ADDRESS">Words people click</a>`. Change the address inside the quotes; change the words between `>` and `</a>`. An email link starts with `mailto:`, for example `mailto:jane@uni.edu`.

**Add a profile link** (LinkedIn, INSPIRE-HEP, ResearchGate...). In the INTRODUCTION section, copy one line such as `<a href="https://orcid.org/">ORCID</a>`, paste it underneath, and change the address and the name.

**Remove a section you don't need** (say, Teaching). Delete everything from its `<section ...>` line down to and including its `</section>` line. Then delete its line in the MENU BAR at the top (`<a href="#teaching">Teaching</a>`).

**Add a new section** (say, Outreach). Copy a whole section, from `<section` to `</section>`, and paste it where you want it. Change `id="..."` to a new single word like `id="outreach"` and change the heading. Then add a menu line: `<a href="#outreach">Outreach</a>`.

**Write math.** Use LaTeX as usual: `$\nu = 2/3$` for inline, `$$ ... $$` for a centred equation. This needs an internet connection to display. For a real dollar sign, type `\$`.

**Change the colours.** Open `style.css` and edit PART 1 at the top. Changing `--accent` changes the links, dates, buttons and the glow of the space scene all at once. A few ready-made colours are listed right there. `--space` is the colour of the night sky at the top, and `--background` is the colour of the rest of the page (and of the planet in the space scene, so the two blend together).

**Turn off the space scene.** In `index.html`, delete the line `<canvas class="space" aria-hidden="true"></canvas>` and the line `<script src="space.js"></script>` near the bottom. The top area then becomes plain dark sky. To keep the stars but stop the cosmic rays, open `space.js` and change `cosmicRays: true` to `cosmicRays: false`.

**Something broke?** Usually a tag was deleted by accident, often a closing one like `</li>` or `</section>`. Press Ctrl+Z (Cmd+Z) until it works again, then redo the change more carefully. Keeping a backup copy of `index.html` before big edits helps.

---

## Step 4: Put it online for free with GitHub Pages

Your site will live at `https://USERNAME.github.io`, so choose your GitHub username with that in mind (for example your name).

1. Create a free account at https://github.com.
2. Click the **+** in the top-right corner, then **New repository**.
3. For the repository name, type exactly `USERNAME.github.io` (your username, in lowercase). Choose **Public**, then click **Create repository**.
4. In your new repository, click **Add file → Upload files**. Drag in everything from this folder: `index.html`, `style.css`, `space.js`, `README.md`, and the `images` and `files` folders (dragging a folder keeps it as a folder). Click **Commit changes**.
5. Click **Settings** (top of the repository), then **Pages** in the left sidebar.
6. Under **Build and deployment**, set **Source** to *Deploy from a branch*. Set **Branch** to `main` and the folder to `/ (root)`, then click **Save**.
7. Wait a minute or two, then open `https://USERNAME.github.io`. That's your website.

**Updating it later:** edit the files on your computer, check them in the browser, then upload the changed files again with *Add file → Upload files* (a file with the same name replaces the old one). For a tiny fix you can also click a file on GitHub and use the pencil icon to edit it right there.

Note: on a free account the repository is public, so anyone can see these files. That's normal for a website, but don't put anything private in this folder.

**Other option:** many physics departments give students personal web space (an address like `university.edu/~yourname`). Ask your department's IT staff; you upload exactly the same files there.

---

## Troubleshooting

- **The page shows plain text with no colours or layout.** `style.css` is missing, renamed, or not in the same folder as `index.html`.
- **My photo doesn't show up online, though it works on my computer.** GitHub cares about capital letters: `Profile.JPG` is not `profile.jpg`. Rename the file to match exactly.
- **Math shows as `$\nu$` instead of a symbol.** You are offline, or the `$` signs don't come in pairs.
- **I changed something but the website online didn't change.** Wait a couple of minutes, then force-refresh with Ctrl+Shift+R (Cmd+Shift+R on Mac).
