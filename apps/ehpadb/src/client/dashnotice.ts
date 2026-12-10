// PLAIN ENGLISH: the one box the Main Dashboard page (/dashboard) shows INSTEAD of the page when the page cannot be shown - the
// sign-in notices of src/client/dashshim.ts, and the "did not load completely" notice, which src/client/dashguard.ts must be able
// to draw too when dashshim.ts itself never arrived. One builder and one set of words for that notice, so the two scripts cannot
// drift apart. Also the name of the mark dashshim.ts leaves on <html> and dashguard.ts looks for.
// (12/10/2026) Where the links go: a sign-in notice links to the hub as "/?from=dashboard" (dashshim.ts says why the "?..." part
// matters); the "did not load completely" notice below keeps its link to /dashboard, this same page.
// (12/10/2026, after the review) The "did not load completely" notice carries a SECOND link, Applications, to "/#home". The bare
// address of the site sends a signed-in person to /dashboard, so while the Main Dashboard cannot be shown that person would land
// on this notice again and again - with the practice's other applications and the Sign out button out of reach. The second link
// is the way to them, one click away. A sign-in notice needs none: its one link already leads to the hub.
// Reads: nothing. Writes: nothing - it returns an element and the caller puts it on the page. The element is built with
// textContent and setAttribute only (no html from text); the addresses are fixed texts. Never touches: storage, the network,
// the session, the practice database.
export type NoticeText = { head: string; text: string; link: string; href: string; foot: string; also?: { lead: string; link: string; href: string } };

// one of the page's files did not arrive: nothing is shown rather than half a page, the link opens this same page again, and
// the second link leads to the hub's home page (with a "#..." part in its address the hub stays where it is when it starts)
export const UNLOADED: NoticeText = {
  head: "The page did not load completely",
  text: "One of its files did not arrive, so nothing is shown here rather than half a page.",
  link: "Open the Main Dashboard again",
  href: "/dashboard",
  foot: "If it happens again, check the connection to the website first.",
  also: { lead: "For the practice's other applications, and to sign out:", link: "Applications", href: "/#home" },
};

// dashshim.ts writes this attribute on <html> ("on") once it has started; dashguard.ts, the page's last script, looks for it
export const SHIM_MARK = "data-ehpa-shim";

// The box: a heading, one sentence, a link a person follows (the scripts of this page never send the browser anywhere by
// themselves), a small last line, a second link behind a few words of its own where the notice has one (also), and a line for
// what is learned later (the sign-out was confirmed, or was not). The colours and the font are the page's own tokens where the
// page defines them, with plain fallbacks where it does not.
export function noticeBox(why: string, t: NoticeText, more = ""): HTMLElement {
  const el = (tag: string, text: string, style: string) => { const e = document.createElement(tag); e.textContent = text; e.setAttribute("style", style); return e; };
  const box = el("main", "", "max-width:34rem;margin:12vh auto 0;padding:24px 28px;font:500 15px/1.5 var(--font,system-ui,sans-serif);color:var(--ink,#082f35);background:var(--surface,#ffffff);border:1px solid var(--line,#d7d8da);border-radius:14px");
  box.id = "ehpa-ended"; box.setAttribute("role", "status"); box.setAttribute("data-why", why);
  const link = el("a", t.link, "display:inline-block;padding:8px 18px;border-radius:999px;background:var(--accent,#0054e9);color:var(--on-accent,#ffffff);font-weight:600;text-decoration:none");
  link.id = "ehpa-ended-link"; link.setAttribute("href", t.href);
  const go = el("p", "", "margin:0 0 14px"); go.append(link);
  const extra = el("p", more, "margin:14px 0 0;font-size:13px"); extra.id = "ehpa-ended-more"; extra.hidden = !more;
  box.append(el("h1", t.head, "margin:0 0 8px;font-size:20px;line-height:1.3"), el("p", t.text, "margin:0 0 16px"), go, el("p", t.foot, "margin:0;font-size:13px;color:var(--muted,#636469)"));
  if (t.also) {   // in the ink of the box and underlined, so it reads as a link in every colour scheme of the page
    const second = el("a", t.also.link, "color:inherit;font-weight:600;text-decoration:underline");
    second.id = "ehpa-ended-apps"; second.setAttribute("href", t.also.href);
    const line = el("p", t.also.lead + " ", "margin:10px 0 0;font-size:13px"); line.append(second);
    box.append(line);
  }
  box.append(extra);
  return box;
}
