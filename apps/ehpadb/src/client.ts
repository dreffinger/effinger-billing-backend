// The browser side of the ehpa applications. One sign-in (Neon Auth, Managed Better Auth) opens a hub with the practice's
// applications: Universal Practice Optimization (the framework for any practice), Practice Optimization for this practice
// (the framework applied to it), the ehpa Practice Database (the dashboard this app started as, with the Practice Database
// page's views and the Insurance Refresh Board), the CCM notes (read-only) and Learn. Every page is drawn in the browser from JSON
// the Function returns after checking the session; nothing is embedded in the HTML the server sends - the header buttons to the
// practice's claude.ai pages included (/api/links). The color scheme switcher works before sign-in too (it holds no data).
// Routes are the part of the address after "#": home | upo/... | practice/... | db/<view> | ccm/... | learn/.... The
// dashboard's old links ("#overview", "#ar", "#insurance_refresh", ...) still work.
// (12/10/2026) The landing page of the site is the ehpa Main Dashboard (/dashboard): a signed-in person who opens the bare
// address "/" is sent on to it, and so is a person who has just signed in with the form on this page. This page - the hub, with
// the practice's other applications and the Sign out button - is one click away from there (the Applications link in the Main
// Dashboard's header, to "/#home"). The whole rule, and why the two pages cannot hand a person back and forth, is written at
// "the landing page" below. Until 12/10/2026 this page never sent the browser anywhere by itself.
import { $, esc, auth, api, say, cached, clearCache, forgetToken, nextPage, pageNow, IDLE_MINUTES, PRACTICE, usdK, range, plural, safeUrl } from "./client/core";
import { pending, tabs, endSession, tellActive } from "./client/session";
import { showDashboard, dashboardViews, forgetDashboard } from "./client/dashboard";
import { forgetBoard } from "./client/board";
import { showUpo, UPO_NAV } from "./client/upo";
import { showPractice, PRACTICE_NAV } from "./client/practice";
import { showLearn, learnNav } from "./client/learn";
import { dbNav, showDb, isRichView } from "./client/pdb";
import { showCcm, CCM_NAV } from "./client/ccm";
import { initPalette } from "./client/palette";

initPalette();

type Summary = { universal: { domains: number; categories: number; metrics: number; sources: number }; library: { items: number; claims: number }; learn: { modules: number };
  practice: { code: string; name: string; areas_red: number; areas_amber: number; areas_green: number; risks_high: number; work_open: number; projects_now: number; value_low: number | null; value_base: number | null; value_high: number | null } | null;
  database: { last_run_at: string | null; outstanding_total: number | null } };

const APPS: [string, string][] = [["home", "Home"], ["upo", "Universal Practice Optimization"], ["practice", "My practice"], ["db", "Practice Database"], ["ccm", "CCM notes"], ["learn", "Learn"]];
type CcmTotals = { totals?: { notes: number; ready: number; flagged: number; signed: number; patients: number } };

// ---- the header buttons: the practice's pages on claude.ai, asked for after sign-in so the public page names none of them ------
// A button whose address is a page of this site opens it in place, in the same tab: a "#..." address is a page of the hub, a
// "/..." address a page with its own shell (the Main Dashboard, /dashboard). A claude.ai page opens in a new tab - every other
// button /api/links serves today, the Insurance Refresh Board's included (the board itself; its read-only page here is in the Practice
// Database rail). An answer that comes back after a sign-out is not drawn (the sign-in page shows no buttons).
// (12/10/2026, after the review) The buttons are asked for again by Refresh (further down). A request that fails then leaves
// the buttons that are already there; only where there are none does the row stay hidden.
const SITE_PAGE = /^(#[a-z0-9_]+(\/[a-z0-9_-]+)*|\/[a-z0-9_-]+)$/;
async function showLinks() {
  const box = $("#links");
  try {
    const links = await cached<{ key: string; label: string; url: string; note: string }[]>("/api/links");
    if ($("#app").hidden) return;
    box.innerHTML = links.map((l) => {
      if (SITE_PAGE.test(l.url)) return `<a class="btn" href="${esc(l.url)}" title="${esc(l.note)}" data-link="${esc(l.key)}">${esc(l.label)}</a>`;
      const u = safeUrl(l.url); return u ? `<a class="btn" href="${esc(u)}" target="_blank" rel="noopener noreferrer" title="${esc(l.note)}" data-link="${esc(l.key)}">${esc(l.label)} <span class="ext" aria-hidden="true">↗</span></a>` : "";
    }).join("");
    box.hidden = !box.innerHTML;
  } catch { if (!box.innerHTML) box.hidden = true; }
}

// ---- idle sign-out (HIPAA asks for a session timeout) ------------------------------------------------------------------------
// The limit is counted on the wall clock as well as by a timer: a sleeping laptop or a background tab can hold a timer back for
// hours, so the first activity after the limit has passed (or the tab coming back into view) signs out instead of starting a new count.
// (12/07/2026) Activity is shared between the open tabs of the site (./client/session): this page says "seen" when it is used and
// counts the "seen" of another tab - the Main Dashboard page, or a second hub tab - as activity of its own. So the limit means "no
// activity in any tab of the site in this browser", and a tab left open in the background does not sign out the one in use.
let idleTimer: number | undefined;
let lastActive = Date.now();
const IDLE_MS = IDLE_MINUTES * 60_000;
const idleOut = () => { void signOut("Signed out after " + IDLE_MINUTES + " minutes without activity."); };
function armIdle() {
  lastActive = Date.now();
  if (idleTimer) window.clearTimeout(idleTimer);
  idleTimer = window.setTimeout(idleOut, IDLE_MS);
}
const idleFor = () => Date.now() - lastActive;
["click", "keydown", "mousemove", "scroll", "touchstart"].forEach((ev) => addEventListener(ev, () => { if ($("#app").hidden) return; if (idleFor() > IDLE_MS) idleOut(); else { armIdle(); tellActive(); } }, { passive: true }));
document.addEventListener("visibilitychange", () => { if (!document.hidden && !$("#app").hidden && idleFor() > IDLE_MS) idleOut(); });

// ---- signing out -------------------------------------------------------------------------------------------------------------------
// The page is emptied FIRST and the sign-in service is told second: what a page showed must not stay on screen while a request
// hangs (a dropped VPN, Wi-Fi coming back after sleep). When the service does not confirm, the browser may still hold the session,
// so that is said out loud and remembered in a flag (the word "1" - nothing a page showed): the next load, the next sign-in or
// the connection coming back finishes the sign-out before anything else happens. Other open tabs of the app clear themselves too.
// The flag (pending), the channel to the other tabs (tabs) and the call that ends the session at the sign-in service (endSession)
// are in ./client/session, shared with the Main Dashboard page (/dashboard), which ends its page on the same signals.

function clearPage(msg?: string) {
  nextPage();   // an answer still on its way belongs to the session that just ended
  if (idleTimer) { window.clearTimeout(idleTimer); idleTimer = undefined; }
  forgetToken(); clearCache(); forgetDashboard(); forgetBoard(true);
  showSignIn(msg);   // which also puts the page's own title back (a CCM page's heading is a patient's name)
}
async function signOut(reason?: string) {
  clearPage(reason);
  pending.set(true);
  try { tabs?.postMessage("out"); } catch { /* no other tab to tell */ }
  if (!(await endSession()) && $("#app").hidden) say("This page is cleared, but the sign-in service did not confirm the sign-out, so this browser may still hold the session. It is closed as soon as the service can be reached. Close the browser if you are leaving this computer.", "err");
}
// (12/10/2026, after the review) A sign-out in another tab can come while THIS page has drawn nothing yet: it is starting (the
// session is being read), or the landing rule further down is waiting for the gate's answer. The application frame is hidden
// then, and until now the word was dropped: when the wait ended in "stay" the page came up signed in, and took away the flag
// of a sign-out the sign-in service had not confirmed. Now the word is remembered (outHeard), and before the page shows an
// account it looks at it and at the flag: signedOutMeanwhile, at "the landing page".
let outHeard = false;
tabs?.addEventListener("message", (ev) => {
  if ($("#app").hidden) { if (ev.data === "out") outHeard = true; return; }   // nothing drawn: nothing to clear, nothing to count
  if (ev.data === "out") clearPage("Signed out in another tab.");
  else if (ev.data === "seen") armIdle();   // someone is using another tab of the site: that counts here too
});
addEventListener("online", () => { if ($("#app").hidden && pending.get()) void endSession().then((ok) => { if (ok && $("#app").hidden) say("Signed out.", ""); }); });
// a sign-out the service never confirmed is finished before a new sign-in starts (otherwise the return from Google would be signed out again)
async function settled(): Promise<boolean> {
  if (!pending.get() || (await endSession())) return true;
  say("The sign-in service cannot be reached right now. Check the connection and try again.", "err");
  return false;
}

// ---- screens ------------------------------------------------------------------------------------------------------------------
// The tab title is also what browser history keeps, and the tab stays open after a sign-out (the idle one included). A CCM page's
// heading is a patient's name, so route() never uses it as the title, and sign-out puts the page's own title back.
const SIGNED_OUT_TITLE = document.title;   // the page's <title> (page.ts), read before any page changed it
function showSignIn(msg?: string) {
  $("#app").hidden = true; $("#gate").hidden = false; $("#who").textContent = ""; $("#appbar").hidden = true; $("#session").hidden = true; $("#main").innerHTML = "";
  $("#links").hidden = true; $("#links").innerHTML = "";
  document.title = SIGNED_OUT_TITLE;
  if (msg) say(msg, "");
}
// (12/10/2026, after the review) The flag of a sign-out that was never confirmed is no longer taken away here: a completed
// sign-in with the form takes it away (signedIn, below); a session that is only restored never does.
async function showApp(user: { email?: string; name?: string }) {
  forgetToken();                       // the first token of what is shown from here on is asked for fresh
  $("#main").innerHTML = "";           // the app is shown before the server has said the account is allowed, so it starts empty
  $("#gate").hidden = true; $("#app").hidden = false; $("#appbar").hidden = false; $("#session").hidden = false;
  $("#who").textContent = user.name || user.email || "";
  $("#appbar").innerHTML = APPS.map(([k, label]) => `<a href="#${k}" data-app="${k}">${esc(label)}</a>`).join("");
  armIdle();
  showLinks();
  await route();
}

function rail(items: [string, string][], current: string) {
  const nav = $("#nav");
  nav.hidden = !items.length;
  nav.innerHTML = items.map(([href, label]) => `<a href="#${esc(href)}"${href === current ? ' aria-current="page"' : ""}>${esc(label)}</a>`).join("");
}

async function showHome() {
  rail([], "");
  const main = $("#main");
  let s: Summary | null = null, ccm: CcmTotals | null = null;
  [s, ccm] = await Promise.all([
    cached<Summary>("/api/upo/summary?practice=" + encodeURIComponent(PRACTICE)).catch(() => null),   // the hub still opens without the counts
    cached<CcmTotals>("/api/ccm/summary").catch(() => null),
  ]);
  const p = s?.practice, ct = ccm?.totals;
  const cards: [string, string, string, string, string][] = [
    ["upo", "Universal Practice Optimization", "The framework for running any medical practice as a business: what to manage, what good looks like, what to measure and what to do about it.",
      s ? `${plural(s.universal.domains, "domain", "domains")} · ${plural(s.universal.categories, "area", "areas")} · ${plural(s.universal.metrics, "metric", "metrics")}` : "", "Open the framework"],
    ["practice", p ? `Practice Optimization: ${p.name}` : "Practice Optimization: my practice", "The framework applied to this practice: scorecard, risk review, valuation, recommendations, projects and the work list.",
      p ? `${p.areas_red} ${p.areas_red === 1 ? "area needs" : "areas need"} action · ${plural(p.work_open, "open work-list item", "open work-list items")}${p.value_base ? " · indicative value " + usdK(p.value_base) + " (" + range(p.value_low, p.value_high) + ")" : ""}` : "", "Open my practice"],
    ["db", "ehpa Practice Database", "The billing dashboard and the Practice Database page's views: census inputs and the Claimocity feed, every billing run, ERA posting, approvals, receivables, denials, the nightly insurance cascade and every routine run.",
      s?.database?.outstanding_total ? `Open receivables ${usdK(s.database.outstanding_total)}${s.database.last_run_at ? " · last run " + new Date(s.database.last_run_at).toLocaleString("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) : ""}` : "", "Open the dashboard"],
    ["ccm", "CCM notes", "One late-entry note for every patient and month of chronic care management, read from the practice database. Read them here; sign them on the CCM Documentation Hub.",
      ct ? `${plural(ct.ready, "note", "notes")} ready to sign · ${plural(ct.flagged, "flagged", "flagged")} · ${plural(ct.signed, "signed", "signed")}` : "", "Open the CCM notes"],
  ];
  main.innerHTML = `<h1>Practice applications</h1><p class="lead">One sign-in for the practice's tools. Start with the framework, see how it applies to this practice, or go straight to the billing dashboard.</p>
    <div class="cards hub">${cards.map(([href, title, text, sub, cta], i) => `<a class="card big" href="#${href}"><div class="card-k">${i + 1}</div><h2>${esc(title)}</h2><p>${esc(text)}</p>${sub ? `<div class="card-f">${esc(sub)}</div>` : ""}<span class="cta">${esc(cta)} →</span></a>`).join("")}</div>
    <section class="block"><header><h2>Learn</h2><span class="note">${s ? plural(s.learn.modules, "module", "modules") : ""}</span></header><p>Short courses written for the owner: revenue cycle management as your own CFO, maximizing what the practice sells for, growing the practice, and the code and mechanics behind these pages.</p><p><a class="btn" href="#learn">Open the learning modules</a></p></section>`;
}

async function route() {
  if ($("#app").hidden) return;   // signed out: a change of address has nothing to load
  const mine = nextPage();        // an answer that comes back after the page moved on (another page, Refresh, a sign-out) is dropped
  const raw = (location.hash || "").replace(/^#\/?/, "");
  const parts = raw.split("/").filter(Boolean).map((x) => decodeURIComponent(x));
  let app = parts[0] || "home";
  const main = $("#main");
  try {
    // the dashboard's old links were "#<view>"
    if (!["home", "upo", "practice", "learn", "db", "ccm"].includes(app)) {
      const views = dbNav(await dashboardViews()).map(([k]) => k);
      if (views.includes(app)) { parts.unshift("db"); app = "db"; } else { app = "home"; }
    }
    document.querySelectorAll("#appbar a").forEach((a) => { a.toggleAttribute("aria-current", (a as HTMLElement).dataset.app === app); });
    if (app !== "home") main.innerHTML = `<p class="note">Loading…</p>`;
    if (app === "home") await showHome();
    else if (app === "upo") { rail(UPO_NAV, parts[1] === "metrics" || parts[1] === "sources" || parts[1] === "library" ? "upo/" + parts[1] : "upo"); await showUpo(parts); }
    else if (app === "practice") { rail(PRACTICE_NAV, parts[1] ? "practice/" + parts[1] : "practice"); await showPractice(parts); }
    else if (app === "learn") { rail(await learnNav(), parts[1] ? "learn/" + parts[1] : "learn"); await showLearn(parts); }
    else if (app === "ccm") { rail(CCM_NAV, parts[1] === "patients" || parts[1] === "p" ? "ccm/patients" : parts[1] === "signed" ? "ccm/signed" : "ccm"); await showCcm(parts); }
    else {
      // the Practice Database: the page's views (pdb.ts) first, then the generic views the server defines (views.ts)
      const nav = dbNav(await dashboardViews()); const keys = nav.map(([k]) => k);
      const view = keys.includes(parts[1]) ? parts[1] : "overview";
      rail(nav.map(([k, l]) => ["db/" + k, l] as [string, string]), "db/" + view);
      if (isRichView(view)) await showDb(view); else await showDashboard(view);
    }
    if (mine !== pageNow()) return;
    say("");
    document.title = (app === "ccm" ? "CCM notes" : main.querySelector("h1")?.textContent || "Practice applications") + " · ehpa";   // a CCM heading is a patient's name
    window.scrollTo(0, 0);
  } catch (e: any) { if (mine !== pageNow()) return; main.innerHTML = ""; say(e.message || String(e), "err"); }
}
addEventListener("hashchange", route);

// ---- the landing page: a signed-in person is sent on to the Main Dashboard (12/10/2026) -------------------------------------------
// The owner opens the Main Dashboard first thing every day, so the bare address of the site leads there. This page sends the
// browser on to /dashboard by itself in exactly two situations, and in no other:
//   1. at start-up, when the browser still holds a session AND the address is exactly "/" - no "?..." part and no "#..." part
//      (a lone "?" or "#" at the end counts as a part);
//   2. right after a person signed in or signed up with the form on this page AND the address has no "#..." part (a "?..."
//      part is allowed here).
// In both, only once the gate has let the account in: ONE request, GET /api/me, asked the way every /api request is asked (with
// the session token in the Authorization header), answered 200 with the account in it, within 8 seconds. Until it has answered
// this page draws nothing of its own - no home page that flashes by - and it leaves with location.replace, so the browser's Back
// button does not come back here and get sent on again.
// Everything else stays on this page:
//   - any "#..." address: a deep link stays a deep link, and "/#home" is where the Main Dashboard's Applications link arrives;
//   - any "?..." address at start-up: the notices of the Main Dashboard link to "/?from=dashboard", so a person who comes from
//     a notice always reaches THIS page, where signing out and signing in are possible. That, and the Main Dashboard's script
//     never sending the browser anywhere by itself, is why the two pages cannot hand a person back and forth without a way out;
//   - any other answer of /api/me (401, 403, 500, 503, none at all, one that cannot be read): this page then shows what it has
//     always shown for that account;
//   - an answer that takes longer than 8 seconds: this page is drawn, and an answer that comes later moves nothing.
// (After the review) One thing about staying. When another tab signed out while this page was starting or waiting for that
// answer, and the page then stays for one of the reasons above, it stays signed OUT and says "Signed out in another tab.", as
// a tab does that was already drawn: it does not show the account, and the flag of a sign-out that was not confirmed is left
// for the one who finishes it. (When the answer is 200 all the same, the page leaves as situations 1 and 2 say; the Main
// Dashboard's own script then finds the session gone, or that flag, and shows its notice and no figure.)
// Signing in with Google is the one thing that leaves an address with a "#..." part. Google comes back to the BARE address
// (callbackURL below - the address it has always come back to; until 12/10/2026 that meant the home page), from whatever
// address the button was pressed, so situation 1 sends the account on to the Main Dashboard: a deep link does not survive a
// Google sign-in (it never did). The sign-in client takes the sign-in service's one-time word off the returned address as soon
// as it has read the session - which is why the address is looked at AFTER the session was read, not before.
// What the rule cannot know, because it keeps nothing: a home page that WAS drawn at the bare address (the answer was slow, or
// was not a 200) starts again when the browser's Back button returns to it from another page, and situation 1 then sends the
// browser on - that one Back seems to do nothing. The home page as "/#home" stays.
// Nothing is stored for this rule (no cookie, nothing in the browser's storage), the target is a fixed text - no address taken
// from outside is followed - and no token is ever part of an address.
const LANDING = "/dashboard";
const LANDING_MS = 8_000;
const bareAddress = () => location.href === location.origin + "/";
const noHashPart = () => !location.href.includes("#");
// Has the gate just let this account in, with the address still as the situation asks (a person may click the home link in the
// header while the answer is on its way)? True only for a 200 that names the account and came in time. It never throws.
async function letIn(address: () => boolean): Promise<boolean> {
  if (!address()) return false;
  const mine = pageNow();
  let timer: number | undefined;
  const asked = api<{ email?: unknown }>("/api/me").then((me) => !!me && typeof me.email === "string" && me.email !== "", () => false);
  const ok = await Promise.race([asked, new Promise<boolean>((done) => { timer = window.setTimeout(() => done(false), LANDING_MS); })]);
  window.clearTimeout(timer);
  // not when this page drew something in the meantime (a second sign-in that was on its way), and not when the address changed
  return ok && mine === pageNow() && address();
}
// Was the session signed out in another tab while this page was starting or waiting? Asked when the page is about to stay and
// show an account. Two signs, and either is enough: the word "out" heard on the channel (outHeard, at "signing out" above), and
// the flag every sign-out sets before it does anything else. (A sign-out the service confirmed has taken its flag away again,
// so the word is the sign that always comes.)
const signedOutMeanwhile = () => outHeard || pending.get();
// situation 2: a person has just signed in or signed up with the form on this page
async function signedIn(user: { email?: string; name?: string }) {
  // a completed sign-in replaces whatever session the browser held: an "out" heard before it belonged to that older session,
  // the flag of an older sign-out is taken away, and the new session's first token is asked for fresh
  outHeard = false; pending.set(false); forgetToken();
  if (await letIn(noHashPart)) { location.replace(LANDING); return; }
  // (after the review) the page stays. Signed out in another tab while it waited for the gate's answer? Then it stays signed OUT
  if (signedOutMeanwhile()) { clearPage("Signed out in another tab."); return; }
  await showApp(user);
}

// ---- sign-in / sign-up forms ----------------------------------------------------------------------------------------------------
$("#form-signin").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const f = ev.target as HTMLFormElement;
  const email = (f.elements.namedItem("email") as HTMLInputElement).value.trim();
  const password = (f.elements.namedItem("password") as HTMLInputElement).value;
  say("Signing in…");
  try {
    if (!(await settled())) return;
    const { data, error } = await auth.signIn.email({ email, password });
    if (error) throw new Error(error.message || "Sign-in failed");
    await signedIn(data?.user || { email });
  } catch (e: any) { say(e.message || String(e), "err"); }
});
$("#form-signup").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const f = ev.target as HTMLFormElement;
  const name = (f.elements.namedItem("name") as HTMLInputElement).value.trim();
  const email = (f.elements.namedItem("email") as HTMLInputElement).value.trim();
  const password = (f.elements.namedItem("password") as HTMLInputElement).value;
  say("Creating the account…");
  try {
    if (!(await settled())) return;
    const { data, error } = await auth.signUp.email({ email, password, name });
    if (error) throw new Error(error.message || "Sign-up failed");
    await signedIn(data?.user || { email, name });
  } catch (e: any) { say(e.message || String(e), "err"); }
});
$("#google").addEventListener("click", async () => {
  say("Opening Google sign-in…");
  try {
    if (!(await settled())) return;
    const { error } = await auth.signIn.social({ provider: "google", callbackURL: location.origin + "/" });
    if (error) throw new Error(error.message || "Google sign-in failed");
  } catch (e: any) { say(e.message || String(e), "err"); }
});
$("#toggle-signup").addEventListener("click", () => { $("#form-signup").hidden = !$("#form-signup").hidden; $("#form-signin").hidden = !$("#form-signin").hidden; });
$("#signout").addEventListener("click", () => signOut("Signed out."));
// (12/10/2026, after the review) Refresh asks for the header buttons again too. They were asked for once, when the application
// frame was shown: when that one request failed, the buttons - the Main Dashboard button among them, which the Main Dashboard's
// notices name as the way back - stayed away until the page was loaded anew. (When THIS request fails, showLinks leaves the
// buttons that are there.)
$("#refresh").addEventListener("click", () => { clearCache(); forgetDashboard(); showLinks(); route(); });

// ---- boot: restore the session if the browser still has one ------------------------------------------------------------------
(async () => {
  try {
    // a sign-out that was never confirmed is finished first; while it cannot be, the session is not restored
    if (pending.get() && !(await endSession())) { showSignIn(); say("The last sign-out could not be confirmed with the sign-in service, so this page stays signed out. Check the connection and reload.", "err"); return; }
    const { data } = await auth.getSession();
    if (!data?.user) { showSignIn(); return; }
    // the landing page, situation 1 (above): the bare address with a session goes on to the Main Dashboard once the gate has
    // let the account in. Nothing was drawn before this line, and nothing is drawn when the browser leaves.
    if (await letIn(bareAddress)) { location.replace(LANDING); return; }
    // (after the review) the page stays. Signed out in another tab while it was starting? Then it stays signed OUT, as a drawn tab would
    if (signedOutMeanwhile()) { clearPage("Signed out in another tab."); return; }
    await showApp(data.user);
  } catch { showSignIn(); }
})();
