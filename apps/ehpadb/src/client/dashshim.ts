// PLAIN ENGLISH: the site's own script for the Main Dashboard page (/dashboard). The page is the same html file that is published
// as a claude.ai page, where it reads "its own database" through window.claude.use('db'). Here this script IS that database:
// it answers the one question the page asks -
//     window.claude.use('db')  ->  db.collection(name).orderBy('at','desc').limit(1).onSnapshot(next, error)  ->  unsubscribe
// - from ONE request to this site, GET /api/dash, which sits behind the site's sign-in like every /api route. scripts/
// bundle-dashboard.mjs bundles this file and puts it in the page BEFORE the page's first script.
// How it reads: every subscription made in the same moment shares one request; subscribing again (the page's Refresh) asks
// again; while the tab is in view it asks again every 5 minutes and when the tab comes back into view (not more often than
// every 30 seconds); a subscription is told only when its document changed, and never after it was cancelled. A request that
// fails reaches the page's own error line as { code, message } with the fixed sentences below - never a sentence the server sent.
// What the page is handed is a snapshot of the newest document, read the ways the page's own database lets it be read:
// snap.docs[0], snap.forEach(fn), snap.docChanges(), snap.size / empty / metadata, and per document id, exists, data() and
// get(field). When the page's own function throws on an answer, that subscription's error function is told once ("The page
// could not show this answer") instead of the page waiting for ever, and the error still shows in the browser's console.
// The session is the hub's (src/client/session.ts: the same token code, the same sign-out flag and channel, activity shared
// between the tabs, a kept copy of the page read anew). No session, an expired one, a sign-out that was never confirmed, a
// sign-out in another tab, an account that is not allowed and the idle limit all END the page: the page is told its collections
// are empty, everything it drew is taken out of the document, and a short notice with a link to "/?from=dashboard" (the hub,
// where an account signs in and out; after a sign-in there the hub sends the browser back here) takes its place. A file of
// the page that did not arrive ends it too ("The page did not load completely", with a link that opens /dashboard again and a
// second one, Applications, to the hub's home page "/#home" - src/client/dashnotice.ts says why) - and when THIS file is the
// one that did not arrive, src/client/dashguard.ts, the page's last script, shows that notice: it looks for the mark this
// script leaves on <html> (data-ehpa-shim="on").
// (12/10/2026) This page is the landing page of the site now: the hub ("/", src/client.ts) sends a signed-in person on to it
// from the bare address, and after a sign-in with the form on the hub. So the hub must be one click away from here: this
// script adds one link to the page's header, Applications, to "/#home" (see "the way to the practice's other applications").
// The guard against a loop between the two pages has three parts. This script never sends the browser to another address -
// each notice is a link a person follows. The link of every sign-in notice carries a "?..." part ("/?from=dashboard"), and with
// one the hub stays where it is when it starts, so a person who comes from a notice always reaches the hub itself. And the
// Applications link carries a "#..." part, with which the hub stays whenever it starts and after a sign-in with its form.
// (Until 12/10/2026 the notices linked to "/", and the hub never sent the browser here by itself.)
// Reads: /api/dash (with the session token in the Authorization header - never in an address, in storage or in a log), the
// two attributes on <html> through session.ts, and where the page's header and its controls row are. Writes: the mark on
// <html>, and the Applications link in the page's header; nothing else but the sign-out flag and the "out" and "seen" messages
// session.ts describes. Never touches: the practice database directly, any other /api route, the page's own stored choices
// (colour scheme, layout), and while the page runs nothing else of what the page drew (at its END everything the page drew is
// taken out of the document, as said above).
import { IDLE_MINUTES, PENDING, NoToken, token, askToken, dropToken, forgetToken, pending, tabs, endSession, tellActive } from "./session";
import { SHIM_MARK, UNLOADED, noticeBox } from "./dashnotice";

const POLL_MS = 5 * 60_000;          // ask again this often while the tab is in view
const BACK_MS = 30_000;              // coming back into view asks again unless the last answer is younger than this
const ASK_MS = 20_000;               // a request that takes longer counts as not answered
const RETRY_MS = [20_000, 60_000];   // a refresh that failed is tried again twice before the page is told
const LOADED_MS = 5_000;             // this long after the page has loaded it must have asked for its documents
const SOURCE = "/api/dash";

type Err = { code: string; message: string };
const ERR = {
  offline: { code: "unavailable", message: "The website could not be reached" },
  slow: { code: "deadline-exceeded", message: "The website did not answer in time" },
  server: { code: "unavailable", message: "The website answered with an error" },
  database: { code: "internal", message: "The practice database answered with an error" },
  garbled: { code: "data-loss", message: "The answer of the website could not be read" },
  signin: { code: "unavailable", message: "The sign-in service did not answer" },
  unknown: { code: "not-found", message: "The website does not carry this collection" },
  page: { code: "internal", message: "The page could not show this answer" },
} satisfies Record<string, Err>;

type Reason = "nosession" | "expired" | "idle" | "tab" | "pending" | "forbidden" | "unloaded";
type SignedOut = Exclude<Reason, "unloaded">;
const HEAD: Record<SignedOut, string> = {
  nosession: "Sign in to see the Main Dashboard",
  expired: "The session has ended",
  idle: "Signed out after " + IDLE_MINUTES + " minutes without activity",
  tab: "Signed out in another tab",
  pending: "This page stays signed out",
  forbidden: "This account is not allowed to see the practice data",
};
const TEXT: Record<SignedOut, string> = {
  nosession: "The figures of the practice are shown only to a signed-in account.",
  expired: "The figures were taken off this page because the sign-in is no longer valid.",
  idle: "The figures were taken off this page.",
  tab: "The figures were taken off this page.",
  pending: "A sign-out in this browser was never confirmed by the sign-in service, so no figures are shown here.",
  forbidden: "Only the practice's own accounts can open it: the address is not on the list, or its owner never confirmed it.",
};
const UNCONFIRMED = "This page is cleared, but the sign-in service did not confirm the sign-out, so this browser may still hold the session. It is closed as soon as the service can be reached. Close the browser if you are leaving this computer.";
const CONFIRMED = "The sign-out is confirmed now.";

type Doc = { id: string; json: string };
type Sub = { name: string; next: (snap: unknown) => void; fail: ((e: Err) => void) | null; born: number; given: boolean; last: string; shown: Doc | null; dead: boolean };
type Outcome = { kind: "ok"; collections: Record<string, Doc | null> } | { kind: "error"; error: Err } | { kind: "ended"; why: Reason };

const root = document.documentElement;
const subs = new Set<Sub>();
let store: Record<string, Doc | null> | null = null;   // the newest answer, kept in memory only and dropped when the page ends
let asked = 0;              // requests started so far: a subscription is served by a request that started after it was made
let running = false, wanted = false, due = false;
let fails = 0, doneAt = 0, everGiven = false, everSubscribed = false;
let ended: Reason | null = null;
let closed = false;         // the notice has taken the page's place: from here on no timer of the page starts
let moreText = "";
let pollTimer: number | undefined, retryTimer: number | undefined, idleTimer: number | undefined;
let abortNow: AbortController | null = null;

// ---- every timer of this page, remembered so that the end of the page can stop them all -------------------------------------------
// This script is the page's first, so no timer of the page (or of this script) starts without passing here. The end of the page
// stops exactly these - not "every number up to the newest one", which would lean on how a browser happens to number its timers
// (a test clock numbers them from a trillion, and counting that far would freeze the page). Once the notice stands in the
// page's place (closed), a timer the page still asks for is not started at all: a page that was ended while it was loading (a
// sign-out that was never confirmed, for one) starts its once-a-minute redraw AFTER the end, and that redraw has nothing left
// to draw on. The ten seconds a sign-out is given do not pass here: session.ts keeps the browser's own timer for them.
const timeouts = new Set<number>(), intervals = new Set<number>();
{
  const w = window as unknown as Record<"setTimeout" | "setInterval" | "clearTimeout" | "clearInterval", (...a: any[]) => any>;
  const setT = w.setTimeout.bind(window), setI = w.setInterval.bind(window), clearT = w.clearTimeout.bind(window), clearI = w.clearInterval.bind(window);
  w.setTimeout = (fn: unknown, ...rest: unknown[]) => {
    if (closed) return 0;
    // a timeout that has run is forgotten; everything else about it is the browser's own
    const id: number = setT(typeof fn === "function" ? function (this: unknown, ...a: unknown[]) { timeouts.delete(id); return fn.apply(this, a); } : fn, ...rest);
    timeouts.add(id);
    return id;
  };
  w.setInterval = (fn: unknown, ...rest: unknown[]) => { if (closed) return 0; const id: number = setI(fn, ...rest); intervals.add(id); return id; };
  // a browser lets either "clear" stop either kind
  w.clearTimeout = (id?: number) => { timeouts.delete(id as number); intervals.delete(id as number); clearT(id); };
  w.clearInterval = (id?: number) => { timeouts.delete(id as number); intervals.delete(id as number); clearI(id); };
}
function stopTimers() { for (const id of [...timeouts]) window.clearTimeout(id); for (const id of [...intervals]) window.clearInterval(id); }

// ---- what the page is handed: a snapshot of the newest document of one collection --------------------------------------------------
// Everything the page's own database offers for reading one answer, so that a page which reads it another way than
// snap.docs[0].data() still works here: forEach, docChanges (against what this subscription was shown before), get(field).
const META = Object.freeze({ fromCache: false, hasPendingWrites: false });
function docOf(d: Doc) {
  const data = () => JSON.parse(d.json);   // a fresh copy every time it is read
  return Object.freeze({
    id: d.id, exists: true, metadata: META, data,
    // one field, by its name or by a dotted path ("columns.at"); undefined where the document has none
    get(field: unknown) {
      let v = data();
      for (const k of String(field).split(".")) { if (v === null || typeof v !== "object" || !Object.prototype.hasOwnProperty.call(v, k)) return undefined; v = v[k]; }
      return v;
    },
  });
}
function snapshot(d: Doc | null, before: Doc | null = null) {
  const docs = Object.freeze(d ? [docOf(d)] : []);
  return Object.freeze({
    docs, size: docs.length, empty: !docs.length, metadata: META,
    forEach(fn: (doc: unknown) => void, self?: unknown) { docs.forEach((x) => { fn.call(self, x); }); },
    // what changed since the answer before: a newer document replaces the older one (removed, then added); the same document
    // with other contents is "modified"
    docChanges() {
      const out: unknown[] = [], other = !before || !d || before.id !== d.id;
      if (before && other) out.push(Object.freeze({ type: "removed", doc: docOf(before), oldIndex: 0, newIndex: -1 }));
      if (d && other) out.push(Object.freeze({ type: "added", doc: docs[0], oldIndex: -1, newIndex: 0 }));
      else if (d && before && before.json !== d.json) out.push(Object.freeze({ type: "modified", doc: docs[0], oldIndex: 0, newIndex: 0 }));
      return out;
    },
  });
}
// a page function that throws must not stop the others; the error is still shown the way the browser shows any uncaught one.
// Answers false when it threw.
function call<T>(fn: (v: T) => void, v: T): boolean { try { fn(v); return true; } catch (e) { window.setTimeout(() => { throw e; }, 0); return false; } }
function give(s: Sub) {
  if (s.dead || !store) return;
  if (!Object.prototype.hasOwnProperty.call(store, s.name)) { drop(s, ERR.unknown); return; }
  const d = store[s.name], key = d ? d.id + "\n" + d.json : "";
  if (s.given && s.last === key) return;   // nothing new for this subscription
  const before = s.shown;
  s.given = true; s.last = key; s.shown = d; everGiven = true;
  // the page's own function could not take the answer: its error line says so, rather than the page waiting for ever
  if (!call(s.next, snapshot(d, before))) drop(s, ERR.page);
}
function drop(s: Sub, e: Err) {   // after an error a subscription hears nothing more: the page subscribes again (Refresh)
  if (s.dead) return;
  s.dead = true; subs.delete(s);
  if (s.fail) call(s.fail, { code: e.code, message: e.message });
}

// ---- one request for all of them --------------------------------------------------------------------------------------------------------
// The session token, or the reason there is none. When the sign-in service refuses (a 401 where there is no session, for one), the
// Neon Auth client does not answer - it throws an error of its own. What the service really said is then read from the plain
// request: a token after all, or the status that tells "no session" (401, 403) from "the service is having a bad minute".
async function sessionToken(): Promise<string> {
  try { return await token(); } catch (e) {
    if (e instanceof NoToken) throw e;
    const a = await askToken();
    if (a.ok && a.token) return a.token;
    throw new NoToken(a.ok ? 0 : a.status);
  }
}
async function askOnce(signal: AbortSignal): Promise<Outcome> {
  for (let attempt = 0; ; attempt++) {
    let t: string;
    try { t = await sessionToken(); } catch (e) {
      // 401 or 403 from the sign-in service: there is no session. Anything else: the service is having a bad minute.
      return e instanceof NoToken && (e.status === 401 || e.status === 403) ? { kind: "ended", why: "nosession" } : { kind: "error", error: ERR.signin };
    }
    let r: Response;
    try { r = await fetch(SOURCE, { headers: { authorization: "Bearer " + t }, cache: "no-store", signal }); } catch { return { kind: "error", error: signal.aborted ? ERR.slow : ERR.offline }; }
    if (r.status === 401) { dropToken(); if (attempt === 0) continue; return { kind: "ended", why: "nosession" }; }   // one more try with a fresh token
    if (r.status === 403) return { kind: "ended", why: "forbidden" };
    if (!r.ok) return { kind: "error", error: r.status === 500 ? ERR.database : ERR.server };
    try {
      const c = (await r.json())?.collections;
      if (!c || typeof c !== "object" || Array.isArray(c)) return { kind: "error", error: ERR.garbled };
      const collections: Record<string, Doc | null> = {};
      for (const k of Object.keys(c)) { const v = c[k]; collections[k] = v && typeof v === "object" ? { id: String(v.id ?? ""), json: JSON.stringify(v.data ?? null) } : null; }
      return { kind: "ok", collections };
    } catch { return { kind: "error", error: signal.aborted ? ERR.slow : ERR.garbled }; }
  }
}
function ask(): Promise<Outcome> {
  const ctl = new AbortController(); abortNow = ctl;
  return new Promise((done) => {
    const timer = window.setTimeout(() => { ctl.abort(); done({ kind: "error", error: ERR.slow }); }, ASK_MS);
    askOnce(ctl.signal).then((o) => { window.clearTimeout(timer); done(o); }, () => { window.clearTimeout(timer); done({ kind: "error", error: ERR.offline }); });
  });
}
function settle(seq: number, out: Outcome) {
  if (out.kind === "ended") { end(out.why === "nosession" && everGiven ? "expired" : out.why); return; }
  const live = [...subs].filter((s) => !s.dead);
  const first = live.filter((s) => !s.given && s.born < seq), have = live.filter((s) => s.given);
  if (out.kind === "error") {
    // a subscription still waiting for its first answer is told at once; one that already shows figures is told after the third
    // failure in a row (a connection that drops for a minute must not put an error on a page that is simply left open)
    fails++;
    const tell = fails > RETRY_MS.length ? first.concat(have) : first;
    tell.forEach((s) => drop(s, out.error));
    if (fails <= RETRY_MS.length && have.length) retryTimer = window.setTimeout(tick, RETRY_MS[fails - 1]);
    return;
  }
  fails = 0; store = out.collections;
  first.concat(have).forEach(give);
}
async function pump() {
  try {
    while (wanted && !ended) {
      wanted = false;
      if (!subs.size) break;
      const seq = ++asked;
      const out = await ask();
      doneAt = Date.now();
      if (ended) return;
      settle(seq, out);
    }
  } finally { running = false; }
  if (ended) return;
  if (pollTimer) window.clearTimeout(pollTimer);
  if (subs.size) pollTimer = window.setTimeout(tick, POLL_MS);
}
function want() {
  if (ended) return;
  wanted = true;
  if (!running) { running = true; if (retryTimer) { window.clearTimeout(retryTimer); retryTimer = undefined; } queueMicrotask(() => { void pump(); }); }
}
// a timer came due: ask again, but only while the tab is in view (a hidden tab asks when it comes back)
function tick() { if (ended || running || !subs.size) return; if (document.hidden) { due = true; return; } want(); }
function backInView() { if (ended || document.hidden || running || !subs.size) return; if (due || Date.now() - doneAt >= BACK_MS) { due = false; want(); } }

// ---- window.claude.use('db'): exactly the calls the page makes, and nothing else ---------------------------------------------------------
const refuse = (what: string) => Object.assign(new Error(what + " - this website serves only collection(name).orderBy('at','desc').limit(1).onSnapshot(next, error)"), { code: "invalid-argument" });
const db = Object.freeze({
  collection(name: unknown) {
    if (typeof name !== "string" || !/^[a-z][a-z0-9_]{0,39}$/.test(name)) throw refuse("collection(): not a collection name");
    return Object.freeze({
      orderBy(field: unknown, direction: unknown) {
        if (field !== "at" || direction !== "desc") throw refuse("orderBy(): only ('at','desc')");
        return Object.freeze({
          limit(n: unknown) {
            if (n !== 1) throw refuse("limit(): only 1");
            return Object.freeze({
              onSnapshot(next: unknown, fail?: unknown) {
                if (typeof next !== "function") throw refuse("onSnapshot(): the first value must be a function");
                if (ended) return () => {};   // the page is over: nothing is ever told
                const s: Sub = { name, next: next as Sub["next"], fail: typeof fail === "function" ? (fail as Sub["fail"]) : null, born: asked, given: false, last: "", shown: null, dead: false };
                subs.add(s); everSubscribed = true; want();
                return () => { s.dead = true; subs.delete(s); };
              },
            });
          },
        });
      },
    });
  },
});
const claude = Object.freeze({ use(what: unknown): Promise<unknown> { return what !== "db" ? Promise.resolve(null) : ended ? new Promise(() => {}) : Promise.resolve(db); } });
try { Object.defineProperty(window, "claude", { value: claude, enumerable: true, configurable: false, writable: false }); } catch { (window as unknown as { claude: unknown }).claude = claude; }

// ---- the end of the page ---------------------------------------------------------------------------------------------------------------------
function more(text: string) { moreText = text; const m = document.getElementById("ehpa-ended-more"); if (m) { m.textContent = text; m.hidden = !text; } }
// Where the link of a sign-in notice goes: the hub, with a "?..." part. With one the hub stays where it is when it starts (it
// sends a signed-in person on to this page from the BARE address only), so a person who follows the link always reaches the
// hub itself - the sign-in page, or with a session the home page and its Sign out button. A fixed text; (12/10/2026) it was "/".
const HUB = "/?from=dashboard";
function notice(why: Reason): HTMLElement {
  if (why === "unloaded") return noticeBox(why, UNLOADED, moreText);   // a link that opens this same page again, and a second one to the hub's home page
  const home = why === "forbidden";
  // a link a person follows: this script never goes there by itself
  return noticeBox(why, { head: HEAD[why], text: TEXT[why], link: home ? "Go to the home page" : "Go to the sign-in page", href: HUB,
    foot: home ? "The home page is where an account signs out and another signs in." : "After signing in there, the Main Dashboard opens again by itself. If it does not, the Main Dashboard button at the top of the home page opens it." }, moreText);
}
async function putNotice(why: Reason) {
  if (document.readyState === "loading") await new Promise<void>((r) => document.addEventListener("DOMContentLoaded", () => r(), { once: true }));
  // the page's own start-up may have one thing still waiting (its fonts): it is let through, unseen, before the page is taken away
  try { await Promise.race([document.fonts?.ready, new Promise((r) => window.setTimeout(r, 1500))]); } catch { /* no fonts to wait for */ }
  await new Promise((r) => window.setTimeout(r, 0));
  if (document.body) document.body.replaceChildren(notice(why));
  // whatever the page started while it was being taken away (its redraw every minute, when it was ended as it loaded) stops
  // here, and nothing of it starts again
  closed = true; stopTimers();
  root.style.removeProperty("visibility");
}
function end(why: Reason) {
  if (ended) return;
  ended = why;
  forgetToken();
  try { abortNow?.abort(); } catch { /* nothing was on its way */ }
  // the page forgets what it holds: every subscription still open is told its collection is empty - also one that was waiting
  // for its first answer (a Refresh that ended in "no session": the page still held the figures of before) - then all are closed
  for (const s of [...subs]) { subs.delete(s); const told = !s.dead; s.dead = true; if (told) { try { s.next(snapshot(null, s.shown)); } catch { /* the page is being closed anyway */ } } }
  store = null;
  watcher?.disconnect();                            // the Applications link is not put anywhere any more
  root.style.setProperty("visibility", "hidden");   // from this moment nothing the page drew is on screen
  // every timer of the page and of this script stops (the page redraws itself every minute); the ones below start afterwards
  stopTimers();
  void putNotice(why);
}
// the idle limit signs out for real, as the hub does: the flag, the other tabs, then the sign-in service
function signOut(why: Reason) {
  end(why);
  pending.set(true);
  try { tabs?.postMessage("out"); } catch { /* no other tab to tell */ }
  void endSession().then((ok) => { if (!ok) more(UNCONFIRMED); });
}
const finish = () => { void endSession().then((ok) => { more(ok ? CONFIRMED : UNCONFIRMED); }); };   // a sign-out that was never confirmed is finished here too

// ---- the idle limit, the other tabs, and every event of the page once it is over ------------------------------------------------------
// The limit is counted on the wall clock as well as by a timer, exactly as in the hub (src/client.ts): a sleeping laptop or a
// background tab can hold a timer back for hours, so the first activity after the limit has passed signs out. Activity is
// shared between the tabs of the site (session.ts): this page says "seen" when it is used and counts the "seen" of another tab
// as its own, so a tab left in the background does not sign out the tab someone is working in.
const IDLE_MS = IDLE_MINUTES * 60_000;
let lastActive = Date.now();
const idleOut = () => { if (!ended) signOut("idle"); };
function armIdle() { lastActive = Date.now(); if (idleTimer) window.clearTimeout(idleTimer); idleTimer = window.setTimeout(idleOut, IDLE_MS); }
const ACTIVITY = ["click", "keydown", "mousemove", "scroll", "touchstart"];
const WATCHED = ACTIVITY.concat(["visibilitychange", "online", "storage", "pointerdown", "pointerup", "pointermove", "keyup", "wheel", "resize", "focus", "blur", "hashchange", "popstate"]);
function heard(ev: Event) {
  if (ended) {   // the page is over: none of its own listeners hears another event
    ev.stopImmediatePropagation();
    if (ev.type === "online" && pending.get()) finish();
    return;
  }
  if (ACTIVITY.includes(ev.type)) { if (Date.now() - lastActive > IDLE_MS) idleOut(); else { armIdle(); tellActive(); } return; }
  if (ev.type === "visibilitychange") { if (!document.hidden) { if (Date.now() - lastActive > IDLE_MS) idleOut(); else backInView(); } return; }
  if (ev.type === "online") { backInView(); return; }
  if (ev.type === "storage") { const s = ev as StorageEvent; if (s.key === PENDING && s.newValue === "1") end("tab"); }   // a sign-out began in another tab
}
WATCHED.forEach((t) => window.addEventListener(t, heard, { capture: true, passive: true }));
tabs?.addEventListener("message", (ev) => { if (ev.data === "out") end("tab"); else if (ev.data === "seen" && !ended) armIdle(); });

// ---- the way to the practice's other applications (12/10/2026) --------------------------------------------------------------------------
// The bare address of the site leads to this page now, so the hub - the practice's other applications, and the place where an
// account signs out - must be one click away from here, whatever the documents hold. This script adds ONE link to the page's
// header, as the last item of its controls row (the element with class "ctl" inside the header #bar, after the Refresh button):
// Applications, to "/#home", in the same tab. With a "#..." part in its address the hub stays where it is when it starts, so
// the link arrives at the hub's home page - at its sign-in page when the session has ended meanwhile; the form there leads on
// to the home page, and a sign-in with Google comes back to the bare address and so to this page (src/client.ts, "the landing
// page"), from where the link is followed once more. The link wears the page's own "btn" look, in every layout and colour
// scheme of the page.
// It is put in as soon as the controls row has been read from the file - before the page's own script has run and before the
// first document is asked for - so it is also there when the page has nothing to show or its database answers with an error.
// It is put back as the last item if the page ever draws its header again, and it goes away with everything else when a notice
// takes the page's place. A page without a controls row (a later design, say) gets the link at the end of its header #bar,
// without that in its first <header>, and without any header at the top of the page: the link is never silently missing.
// Built with textContent and setAttribute only (no html from text); the address is a fixed text, never one taken from outside.
const APPS = document.createElement("a");
APPS.id = "ehpa-apps"; APPS.className = "btn"; APPS.textContent = "Applications";
APPS.setAttribute("href", "/#home");
APPS.setAttribute("title", "Open the practice's other applications. That page is also where you sign out.");
APPS.setAttribute("style", "text-decoration:none");   // the page underlines its links under the pointer; a button is not underlined
function placeApps() {
  if (ended) return;   // a notice shows nothing else
  const row = document.querySelector("#bar .ctl");
  // while the file is still being read only the controls row will do (it may be the next thing to arrive); once the whole file
  // is there, the header takes the link, and a page without one takes it at its top
  const home = row || (document.readyState === "loading" ? null : document.getElementById("bar") || document.querySelector("header") || document.body);
  if (!home) return;
  if (home === document.body) { if (home.firstElementChild !== APPS) home.prepend(APPS); }
  else if (home.lastElementChild !== APPS) home.append(APPS);
}
// every change to the page passes here (one look at where the link is): how the link gets in the moment the controls row
// arrives, and how it gets back should the page draw its header again
const watcher = typeof MutationObserver === "function" ? new MutationObserver(placeApps) : null;
watcher?.observe(root, { childList: true, subtree: true });
document.addEventListener("DOMContentLoaded", placeApps);   // the whole file has been read: now the header will do too
placeApps();   // and once now, for a page that was already read when this script started

// ---- a file of the page that did not arrive ---------------------------------------------------------------------------------------------
// The page is this script, the page's own script blocks (one file each) and the guard at the end. When one of the page's files
// fails to load the browser says so on its <script> tag; this script hears it and ends the page with "The page did not load
// completely" - half a page (no figures drawn, or its own "Open this page inside claude.ai" line) is never shown. As a second
// net: a page that has loaded and, five seconds on, has still not asked for a single document is ended the same way. (The guard
// itself failing to load needs nothing: it only matters when this script is the one that is missing.)
window.addEventListener("error", (ev) => {
  const t = ev.target as { tagName?: unknown; src?: unknown } | null;
  if (!t || t.tagName !== "SCRIPT") return;   // an error inside a script, not a file that did not arrive
  if (!/\/dashboard\/guard\.js(?:[?#]|$)/.test(String(t.src || ""))) end("unloaded");
}, true);
window.addEventListener("load", () => { window.setTimeout(() => { if (!ended && !everSubscribed) end("unloaded"); }, LOADED_MS); });

// ---- start: a sign-out that was never confirmed keeps this page signed out, and is finished first ---------------------------------------
if (pending.get()) { end("pending"); finish(); } else armIdle();
root.setAttribute(SHIM_MARK, "on");   // this script has started: the guard at the end of the page (dashguard.ts) leaves the page alone
