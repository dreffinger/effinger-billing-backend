// PLAIN ENGLISH: the sign-in session as the browser holds it, in one place for the two pages of this site that need it - the hub
// ("/", src/client.ts through src/client/core.ts) and the Main Dashboard page (/dashboard, src/client/dashshim.ts; since
// 12/10/2026 the landing page a signed-in person is sent on to from the bare address - that rule is in src/client.ts). It holds the
// Neon Auth client, the short-lived token every /api request carries, and the pieces of a session both pages must agree on:
// the "sign-out not confirmed yet" flag, the channel between the open tabs of the site, the call that ends the session at the
// sign-in service, and what happens when the browser puts an old copy of a page back. The code was moved here from core.ts and
// client.ts, so the two pages cannot drift apart. Three things were added on the way (12/07/2026):
//   - when no token can be had, the error also carries what the sign-in service answered (NoToken.status, askToken) - the Main
//     Dashboard page needs it to tell "signed out" from "no answer"; the hub shows the sentence it has always shown;
//   - activity is shared between the tabs: a tab in use says "seen" on the channel (at most every 15 seconds), and every other
//     tab of the site counts that as activity. So the idle limit means "no activity in ANY tab of the site in this browser" -
//     a tab left open in the background no longer signs out the tab someone is working in. Before, each tab counted alone;
//   - a copy of a page the browser kept in its Back/Forward memory is hidden and read anew when it is put back (it may show
//     what belonged to a session that is over). The Main Dashboard page had this; now the hub has it too.
// Reads: the two attributes the server writes on <html> (data-auth-url, data-idle-minutes); the sign-in service, for a token.
// Writes: one flag in localStorage ("ehpa-signout-pending" = "1" - the word, nothing a page showed) and the messages "out" and
// "seen" on the BroadcastChannel "ehpa-session". The token lives in memory only: never in an address, in storage or in a log.
// The Neon Auth client keeps one note of its own in localStorage, "better-auth.message": the word for what happened to the
// session (a sign-out, for one) and the time - how its copies in other tabs hear of it. No token and nothing a page showed.
// Never touches: the page (no element is read or drawn here; a kept copy is hidden as a whole), the practice database, anything
// a patient owns.
import "./nojit";   // first: a setting the Neon Auth client's schema library must find when it loads
import { createAuthClient } from "@neon/auth";

const root = document.documentElement;
export const AUTH_URL = root.getAttribute("data-auth-url") || "";
export const IDLE_MINUTES = Number(root.getAttribute("data-idle-minutes") || "30");
export const auth: any = createAuthClient(AUTH_URL);
// the browser's own timer, taken before any page script can change it: the Main Dashboard page's script stops the page's timers
// when the page ends, and the ten seconds a sign-out is given (below) must still run then
const later = window.setTimeout.bind(window);

// ---- the session token ----------------------------------------------------------------------------------------------------------
let tokenCache: { token: string; at: number } | null = null;
let tokenEra = 0;   // goes up at every sign-out and sign-in: a token asked for under an older number serves its one request and is never kept
export function forgetToken() { tokenCache = null; tokenEra++; }
export function dropToken() { tokenCache = null; }   // the server refused the token (401): the next request asks for a fresh one
// No token could be had. status is what the sign-in service answered (401: there is no session; 0: it answered without a token),
// so a page can tell "signed out" from "the service is having a bad minute". The sentence is the one the hub has always shown.
export class NoToken extends Error {
  status: number;
  constructor(status: number) { super("Could not get a session token; sign in again."); this.status = status; }
}
// The plain request for a token (the browser sends the session cookie with it): what the sign-in service itself answers.
export async function askToken(): Promise<{ ok: boolean; status: number; token?: string }> {
  const r = await fetch(AUTH_URL.replace(/\/$/, "") + "/token", { credentials: "include" });
  return r.ok ? { ok: true, status: r.status, token: (await r.json())?.token } : { ok: false, status: r.status };
}
export async function token(): Promise<string> {
  if (tokenCache && Date.now() - tokenCache.at < 9 * 60_000) return tokenCache.token;
  const era = tokenEra;
  let t: string | undefined;
  let status = 0;
  if (typeof auth.token === "function") {
    const r = await auth.token();
    t = r?.data?.token;
  }
  if (!t) {
    const a = await askToken();
    if (a.ok) t = a.token; else status = a.status;
  }
  if (!t) throw new NoToken(status);
  if (era === tokenEra) tokenCache = { token: t, at: Date.now() };
  return t;
}

// ---- signing out -------------------------------------------------------------------------------------------------------------------
// When the sign-in service does not confirm a sign-out, the browser may still hold the session, so that is remembered in a flag
// (the word "1" - nothing a page showed): the next load, the next sign-in or the connection coming back finishes the sign-out
// before anything else happens. Other open tabs of the site clear themselves when they hear "out" on the channel.
export const PENDING = "ehpa-signout-pending";
export const pending = {
  get: () => { try { return localStorage.getItem(PENDING) === "1"; } catch { return false; } },
  set: (on: boolean) => { try { if (on) localStorage.setItem(PENDING, "1"); else localStorage.removeItem(PENDING); } catch { /* storage is off: the page is cleared all the same */ } },
};
export const tabs: BroadcastChannel | null = typeof BroadcastChannel === "function" ? new BroadcastChannel("ehpa-session") : null;

export async function endSession(): Promise<boolean> {
  let ended = false;
  try {
    // the service gets ten seconds: a request that hangs counts as not confirmed, so it is said out loud and remembered like a refusal
    const r: any = await Promise.race([auth.signOut(), new Promise((res) => later(() => res({ error: "no answer" }), 10_000))]);
    ended = !r?.error;
  } catch { /* offline, or the sign-in service refused */ }
  forgetToken();   // a token that was on its way while the page was being cleared is not kept
  pending.set(!ended);
  return ended;
}

// ---- activity, shared between the tabs --------------------------------------------------------------------------------------------
// A page calls tellActive() when someone uses it (a click, a key, the mouse, a scroll, a touch) and counts the "seen" it hears
// from another tab as activity of its own. The word is sent at most every 15 seconds (or a quarter of the idle limit, if that is
// shorter), so a moving mouse does not flood the channel; a tab that runs an older script ignores the word.
const SEEN_MS = Math.min(15_000, (IDLE_MINUTES * 60_000) / 4);
let toldAt = -Infinity;
export function tellActive() {
  const now = Date.now();
  if (now - toldAt < SEEN_MS) return;
  toldAt = now;
  try { tabs?.postMessage("seen"); } catch { /* no other tab to tell */ }
}

// ---- a copy of the page the browser kept ---------------------------------------------------------------------------------------------
// Back / Forward can put a page back exactly as it was left, without loading it: what it shows may belong to a session that has
// ended since. Such a copy is hidden at once and read anew - the one time a script of this site reloads its own address.
// (12/10/2026: the one other time a script of this site moves the browser by itself is the hub sending a signed-in person on
// to the Main Dashboard - src/client.ts, "the landing page". Nothing here does that.)
window.addEventListener("pageshow", (ev) => {
  if (!(ev as PageTransitionEvent).persisted) return;
  root.style.setProperty("visibility", "hidden");
  location.reload();
}, true);
