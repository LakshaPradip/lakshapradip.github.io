/* =====================================================================
   sidebar.js  (the parts that are the same on every page)
   =====================================================================
   This ONE file fills in, on every page of your website:
     * the sidebar on the left: your photo, name, position, icon links,
       the page menu and your contact details (the night landscape
       behind it is drawn by space.js)
     * the slim bar along the top
     * the footer at the bottom
   Change something here once, and every page changes with it,
   including the arXiv digest and the conferences page.

   HOW TO EDIT
   * Change only the text between the "quotes".
   * Keep the commas at the ends of the lines.
   * Lines starting with // are notes for you; the browser ignores them.
   * After saving, refresh any page of your website to see the change.
   ===================================================================== */


// ---- 1. ABOUT YOU ---------------------------------------------------
const ME = {
  name: "Laksha Pradip Das",
  // Each line of your position shows on its own row.
  position: ["PhD Student", "Department of Physics and Astronomy", "University of Iowa"],
  // Your photo, in the images folder.
  photo: "images/Das.jpg",
  // Describes the photo for blind visitors and Google.
  photoDescription: "Portrait of Laksha Pradip Das",
};


// ---- 2. YOUR ICON LINKS -------------------------------------------------
// One line per link, shown as a row of round icons.
// icon can be: email, cv, linkedin, inspire, orcid, github, facebook, instagram
// label is shown when the mouse rests on the icon (and read out to blind visitors).
// To remove a link, delete its whole line. To change one, edit its url.
const LINKS = [
  { icon: "email",     label: "Email",       url: "mailto:lakshapradip-das@uiowa.edu" },
  { icon: "cv",        label: "CV (PDF)",    url: "files/CV.pdf" },
  { icon: "linkedin",  label: "LinkedIn",    url: "https://www.linkedin.com/in/laksha-pradip-das-b6a442208/" },
  { icon: "inspire",   label: "INSPIRE-HEP", url: "https://inspirehep.net/authors/2757492" },
  { icon: "orcid",     label: "ORCID",       url: "https://orcid.org/0009-0003-0905-4195" },
  { icon: "github",    label: "GitHub",      url: "https://github.com/LakshaPradip" },
  { icon: "facebook",  label: "Facebook",    url: "https://www.facebook.com/lakshap2/" },
  { icon: "instagram", label: "Instagram",   url: "https://www.instagram.com/lakshapradip3/" },
];


// ---- 3. THE PAGE MENU (in the sidebar) ---------------------------------
// label is what the menu shows; page is the file it opens.
// Made a new page? Copy a line and change both.
const MENU = [
  { label: "Home",         page: "index.html" },
  { label: "News",         page: "news.html" },
  { label: "Research",     page: "research.html" },
  { label: "Publications", page: "publications.html" },
  { label: "Talks",        page: "talks.html" },
  { label: "Teaching",     page: "teaching.html" },
  { label: "Outreach",     page: "outreach.html" },
  { label: "CV",           page: "cv.html" },
];


// ---- 4. LINKS IN THE TOP BAR ---------------------------------------------
const TOP_LINKS = [
  { label: "arXiv digest", page: "arxiv.html" },
  { label: "Conferences",  page: "conferences.html" },
];


// ---- 5. CONTACT DETAILS (bottom of the sidebar) ---------------------------
const CONTACT = {
  email: "lakshapradip-das@uiowa.edu",
  // Each line shows on its own row.
  address: ["303 Van Allen Hall", "Department of Physics and Astronomy", "University of Iowa", "Iowa City, IA 52242, USA"],
};


// ---- 6. FOOTER ----------------------------------------------------------------
// Remember to update the date now and then.
const FOOTER = "© 2026 Laksha Pradip Das. Last updated December 2026. Built with help from Claude.";


// ---- 7. VISITOR STATISTICS (GoatCounter) -----------------------------------
// Counts visits on every page. Put "" between the quotes to switch it off.
const GOATCOUNTER = "https://lakshapradip.goatcounter.com/count";



/* =====================================================================
   You don't need to edit anything below this line.
   ===================================================================== */
{
  const ICONS = {
    // Icon shapes: Font Awesome Free (fontawesome.com, CC BY 4.0) and
    // Academicons for INSPIRE (jpswalsh.github.io/academicons, SIL OFL 1.1).
    email: { viewBox: "0 0 512 512", d: "M48 64c-26.5 0-48 21.5-48 48 0 15.1 7.1 29.3 19.2 38.4l208 156c17.1 12.8 40.5 12.8 57.6 0l208-156c12.1-9.1 19.2-23.3 19.2-38.4 0-26.5-21.5-48-48-48L48 64zM0 196L0 384c0 35.3 28.7 64 64 64l384 0c35.3 0 64-28.7 64-64l0-188-198.4 148.8c-34.1 25.6-81.1 25.6-115.2 0L0 196z" },
    cv: { viewBox: "0 0 576 512", d: "M96 0C60.7 0 32 28.7 32 64l0 384c0 35.3 28.7 64 64 64l80 0 0-112c0-35.3 28.7-64 64-64l176 0 0-165.5c0-17-6.7-33.3-18.7-45.3L290.7 18.7C278.7 6.7 262.5 0 245.5 0L96 0zM357.5 176L264 176c-13.3 0-24-10.7-24-24L240 58.5 357.5 176zM240 380c-11 0-20 9-20 20l0 128c0 11 9 20 20 20s20-9 20-20l0-28 12 0c33.1 0 60-26.9 60-60s-26.9-60-60-60l-32 0zm32 80l-12 0 0-40 12 0c11 0 20 9 20 20s-9 20-20 20zm96-80c-11 0-20 9-20 20l0 128c0 11 9 20 20 20l32 0c28.7 0 52-23.3 52-52l0-64c0-28.7-23.3-52-52-52l-32 0zm20 128l0-88 12 0c6.6 0 12 5.4 12 12l0 64c0 6.6-5.4 12-12 12l-12 0zm88-108l0 128c0 11 9 20 20 20s20-9 20-20l0-44 28 0c11 0 20-9 20-20s-9-20-20-20l-28 0 0-24 28 0c11 0 20-9 20-20s-9-20-20-20l-48 0c-11 0-20 9-20 20z" },
    linkedin: { viewBox: "0 0 448 512", d: "M100.3 448l-92.9 0 0-299.1 92.9 0 0 299.1zM53.8 108.1C24.1 108.1 0 83.5 0 53.8 0 39.5 5.7 25.9 15.8 15.8s23.8-15.8 38-15.8 27.9 5.7 38 15.8 15.8 23.8 15.8 38c0 29.7-24.1 54.3-53.8 54.3zM447.9 448l-92.7 0 0-145.6c0-34.7-.7-79.2-48.3-79.2-48.3 0-55.7 37.7-55.7 76.7l0 148.1-92.8 0 0-299.1 89.1 0 0 40.8 1.3 0c12.4-23.5 42.7-48.3 87.9-48.3 94 0 111.3 61.9 111.3 142.3l0 164.3-.1 0z" },
    inspire: { viewBox: "0 0 512 512", d: "M 32,32 V 480 H 480 V 32 Z m 77.67338,79.67785 a 34.076063,34.076063 0 0 1 34.07606,34.07606 34.076063,34.076063 0 0 1 -34.07606,34.07607 34.076063,34.076063 0 0 1 -34.07606,-34.07607 34.076063,34.076063 0 0 1 34.07606,-34.07606 z m 76.17002,9.02014 64.17254,0.16051 116.23015,187.25783 V 120.69799 h 59.13199 V 401.32438 H 360.23266 L 247.9821,215.91051 V 401.32438 H 185.8434 Z M 78.60403,203.88367 h 62.1387 v 197.44071 h -62.1387 z" },
    orcid: { viewBox: "0 0 512 512", d: "M294.7 188.2l-45.9 0 0 153.8 47.5 0c67.6 0 83.1-51.3 83.1-76.9 0-41.6-26.5-76.9-84.7-76.9zM256 8a248 248 0 1 0 0 496 248 248 0 1 0 0-496zM175.2 368.8l-29.8 0 0-207.5 29.8 0 0 207.5zM160.3 98.5a19.6 19.6 0 1 1 0 39.2 19.6 19.6 0 1 1 0-39.2zM300 369l-81 0 0-207.7 80.6 0c76.7 0 110.4 54.8 110.4 103.9 0 53.3-41.7 103.9-110 103.9z" },
    github: { viewBox: "0 0 512 512", d: "M216.5 362.5c-66-8-112.5-55.5-112.5-117 0-25 9-52 24-70-6.5-16.5-5.5-51.5 2-66 20-2.5 47 8 63 22.5 19-6 39-9 63.5-9s44.5 3 62.5 8.5c15.5-14 43-24.5 63-22 7 13.5 8 48.5 1.5 65.5 16 19 24.5 44.5 24.5 70.5 0 61.5-46.5 108-113.5 116.5 17 11 28.5 35 28.5 62.5l0 52C323 491.5 335.5 500 350.5 494 441 459.5 512 369 512 257 512 115.5 397 0 255.5 0S0 115.5 0 257c0 111 70.5 203 165.5 237.5 13.5 5 26.5-4 26.5-17.5l0-40c-7 3-16 5-24 5-33 0-52.5-18-66.5-51.5-5.5-13.5-11.5-21.5-23-23-6-.5-8-3-8-6 0-6 10-10.5 20-10.5 14.5 0 27 9 40 27.5 10 14.5 20.5 21 33 21s20.5-4.5 32-16c8.5-8.5 15-16 21-21z" },
    facebook: { viewBox: "0 0 320 512", d: "M80 299.3l0 212.7 116 0 0-212.7 86.5 0 18-97.8-104.5 0 0-34.6c0-51.7 20.3-71.5 72.7-71.5 16.3 0 29.4 .4 37 1.2l0-88.7C291.4 4 256.4 0 236.2 0 129.3 0 80 50.5 80 159.4l0 42.1-66 0 0 97.8 66 0z" },
    instagram: { viewBox: "0 0 448 512", d: "M224.3 141a115 115 0 1 0 -.6 230 115 115 0 1 0 .6-230zm-.6 40.4a74.6 74.6 0 1 1 .6 149.2 74.6 74.6 0 1 1 -.6-149.2zm93.4-45.1a26.8 26.8 0 1 1 53.6 0 26.8 26.8 0 1 1 -53.6 0zm129.7 27.2c-1.7-35.9-9.9-67.7-36.2-93.9-26.2-26.2-58-34.4-93.9-36.2-37-2.1-147.9-2.1-184.9 0-35.8 1.7-67.6 9.9-93.9 36.1s-34.4 58-36.2 93.9c-2.1 37-2.1 147.9 0 184.9 1.7 35.9 9.9 67.7 36.2 93.9s58 34.4 93.9 36.2c37 2.1 147.9 2.1 184.9 0 35.9-1.7 67.7-9.9 93.9-36.2 26.2-26.2 34.4-58 36.2-93.9 2.1-37 2.1-147.8 0-184.8zM399 388c-7.8 19.6-22.9 34.7-42.6 42.6-29.5 11.7-99.5 9-132.1 9s-102.7 2.6-132.1-9c-19.6-7.8-34.7-22.9-42.6-42.6-11.7-29.5-9-99.5-9-132.1s-2.6-102.7 9-132.1c7.8-19.6 22.9-34.7 42.6-42.6 29.5-11.7 99.5-9 132.1-9s102.7-2.6 132.1 9c19.6 7.8 34.7 22.9 42.6 42.6 11.7 29.5 9 99.5 9 132.1s2.7 102.7-9 132.1z" },
  };

  const esc = (text) => String(text).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const icon = (name) => {
    const shape = ICONS[name];
    return shape ? `<svg viewBox="${shape.viewBox}" aria-hidden="true" focusable="false"><path fill="currentColor" d="${shape.d}"/></svg>` : "";
  };
  const here = decodeURIComponent(location.pathname.split("/").pop()) || "index.html";
  const current = (page) => (page === here ? ' aria-current="page"' : "");

  // Old links such as  yoursite/#publications  now open the right page.
  const moved = { news: "news.html", research: "research.html", publications: "publications.html",
                  talks: "talks.html", teaching: "teaching.html", outreach: "outreach.html", cv: "cv.html" };
  function followOldLink() {
    if (here === "index.html" && moved[location.hash.slice(1)]) {
      location.replace(moved[location.hash.slice(1)]);
    }
  }
  followOldLink();
  window.addEventListener("hashchange", followOldLink);

  const top = document.getElementById("topbar");
  if (top) {
    top.innerHTML = `
      <a class="topbar-name" href="index.html">${esc(ME.name)}</a>
      <nav class="topbar-links" aria-label="Tools">
        ${TOP_LINKS.map((l) => `<a href="${esc(l.page)}"${current(l.page)}>${esc(l.label)}</a>`).join("")}
      </nav>`;
  }

  const side = document.getElementById("sidebar");
  if (side) {
    side.innerHTML = `
      <canvas class="space" aria-hidden="true"></canvas>
      <div class="side-inner">
        <a class="side-photo" href="index.html"><img class="photo" src="${esc(ME.photo)}" alt="${esc(ME.photoDescription)}"></a>
        <div class="side-who">
          <p class="side-name"><a href="index.html">${esc(ME.name)}</a></p>
          <p class="side-position">${ME.position.map(esc).join("<br>")}</p>
        </div>
        <ul class="icon-links">
          ${LINKS.map((l) => `<li><a href="${esc(l.url)}" title="${esc(l.label)}" aria-label="${esc(l.label)}">${icon(l.icon)}</a></li>`).join("")}
        </ul>
        <nav class="side-menu" aria-label="Pages">
          <ul>${MENU.map((m) => `<li><a href="${esc(m.page)}"${current(m.page)}>${esc(m.label)}</a></li>`).join("")}</ul>
        </nav>
        <address class="side-contact">
          <a href="mailto:${esc(CONTACT.email)}">${esc(CONTACT.email)}</a><br>
          ${CONTACT.address.map(esc).join("<br>")}
        </address>
      </div>`;
  }

  const foot = document.getElementById("footer");
  if (foot) foot.innerHTML = `<p>${esc(FOOTER)}</p>`;

  if (GOATCOUNTER && location.protocol.startsWith("http")) {
    const counter = document.createElement("script");
    counter.async = true;
    counter.src = "https://gc.zgo.at/count.js";
    counter.dataset.goatcounter = GOATCOUNTER;
    document.body.appendChild(counter);
  }
}
