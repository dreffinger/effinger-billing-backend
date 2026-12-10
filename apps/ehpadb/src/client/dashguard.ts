// PLAIN ENGLISH: the LAST script of the Main Dashboard page on this site (/dashboard/guard.js; scripts/bundle-dashboard.mjs puts
// its tag after the page's last script). It does one thing. When the site's own script for the page (src/client/dashshim.ts,
// /dashboard/shim.js) did not run - its file did not arrive, or it stopped before it had started - the page's own scripts have
// run without the site's database and without its session handling, and the page then says what it says outside this site
// ("Open this page inside claude.ai to read the database"). On this site that sentence is wrong. So this script puts everything
// the page drew out of sight and shows the site's notice in its place: the page did not load completely, with a link that opens
// /dashboard again and (12/10/2026, after the review) a second link, Applications, to the hub's home page ("/#home") - the bare
// address of the site leads a signed-in person to /dashboard, so the way to the practice's other applications and to Sign out
// must be on the notice itself (src/client/dashnotice.ts holds the words and both addresses, fixed texts).
// When dashshim.ts did run it leaves a mark on <html> (data-ehpa-shim="on") and this script does nothing at all: a file of the
// PAGE that did not arrive is then dashshim.ts's to notice (it hears the failed load), and it shows the same notice.
// What the page drew is kept in the document, unseen (not removed): no figure can be in it - without dashshim.ts the page was
// never given one - and the page's own once-a-minute redraw still finds its elements, so it stays quiet.
// Reads: that one attribute on <html>. Writes: nothing but the notice on the page. Never touches: storage, the network, the
// session, window.claude, the practice database.
import { SHIM_MARK, UNLOADED, noticeBox } from "./dashnotice";

if (document.documentElement.getAttribute(SHIM_MARK) !== "on") {
  let kept: HTMLElement | null = null, box: HTMLElement | null = null;
  const cover = () => {
    const body = document.body;
    if (!body) return;
    if (!kept || !box) {
      kept = document.createElement("div"); kept.hidden = true; kept.setAttribute("style", "display:none");
      box = noticeBox("unloaded", UNLOADED);
      body.append(kept, box);
    }
    // everything else in <body> goes into the unseen box, in its order (what arrives after this script too: see below)
    for (const node of Array.from(body.childNodes)) if (node !== kept && node !== box) kept.append(node);
  };
  cover();
  // html that follows this script in the file is read after it ran: covered once the whole document is there
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", cover, { once: true });
}
