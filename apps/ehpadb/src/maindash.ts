// PLAIN ENGLISH: the ehpa Main Dashboard as a page of this site - an add-on. The page itself is NOT kept here: it is
// tools/db/main_dashboard_page.html, the same file that is published as a claude.ai page; scripts/bundle-dashboard.mjs turns it
// into src/generated/dashboard-bundle.ts, and this file serves that.
// (12/10/2026) It is the landing page of the site: the hub's script sends a signed-in person here from the bare address
// (src/client.ts), and the site's script for the page adds the way back, an Applications link, to the page's header
// (src/client/dashshim.ts). No route here redirects, and the page file is as it was. One thing in this file did change for it
// (after the review): a build WITHOUT the page answers /dashboard with a small page that links to the hub ("/#home"), not with
// bare text - see registerMainDash.
//   GET /dashboard                 the public shell: the page's own html and nothing else - no figures, no claude.ai address
//                                  (the bundler refuses a page that carries one). The server fills in two attributes on <html>:
//                                  where the sign-in service is, and the idle limit - the same two the hub's shell carries.
//   GET /dashboard/shim.js         the site's script for the page (src/client/dashshim.ts): the database the page asks for
//   GET /dashboard/page-<n>.js     the page's own script blocks, moved out of the html unchanged (the site's policy refuses inline
//                                  scripts), one file per block
//   GET /dashboard/guard.js        the last script of the page (src/client/dashguard.ts): it says so on the page when the site's
//                                  script above did not arrive, instead of leaving the page's own "open this inside claude.ai"
//   GET /api/dash                  the page's five documents. It sits behind the gate in index.ts like every /api route (a verified
//                                  Neon Auth session, an allowed and confirmed email; each request written to ops.app_access_log)
//                                  and answers { read_at, page_sha, collections: { status | series | lists | amd | cred:
//                                  { id, data } | null } } - the newest document of each collection, null where none is stored yet.
//                                  WHICH collections is written in one place only, scripts/bundle-dashboard.mjs (COLLECTIONS): the
//                                  bundler refuses a page that asks for any other, and hands the list on as DASH_COLLECTIONS.
// Reads: raw.documents where source = 'main_dashboard' (the scheduled billing runs copy the dashboard documents there with
// tools/db/neon_db.py load-docs --source main_dashboard), with ONE parameterised SELECT. The documents hold counts, dollars,
// dates, fixed labels and code-composed sentences - no patient names - and are still practice data: only ever behind the gate.
// Writes: nothing. Read-only: the one statement here is a SELECT. Never touches: any other table, the page file, the hub's
// routes. A failed query answers the fixed sentence of dbFail (the route and the SQLSTATE in the log, never the message).
import type { Hono } from "hono";
import type { Pool } from "pg";
import { dbFail } from "./sql";
import { DASH_HTML, DASH_SCRIPTS, DASH_SHIM_JS, DASH_GUARD_JS, DASH_COLLECTIONS, DASH_PAGE_SHA } from "./generated/dashboard-bundle";

type AppVars = { Variables: { user: { id: string; email: string } } };

export const DASH_SOURCE = "main_dashboard";
// the newest document of each collection: by its own time (body.at, an ISO text in UTC, compared as the page's own database
// compares it), a document without one last, the newer run stamp first among equals. (12/07/2026) A time that is not a text - a
// number, true, a list, an object - counts as no time: until then its text form was compared, and such a document came first.
export const DASH_SQL = `select distinct on (collection) collection, doc_id, body
  from raw.documents
 where source = $1 and collection = any($2::text[])
 order by collection, (case when jsonb_typeof(body->'at') = 'string' then body->>'at' end) desc nulls last, doc_id desc`;

const attr = (s: string) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c] as string);
const JS = { "content-type": "text/javascript; charset=utf-8" };

export function registerMainDash(app: Hono<AppVars>, pool: Pool, opts: { authUrl: string; idleMinutes: string }) {
  // A build without the page must say so, not serve an empty page (the bundler writes all its pieces or nothing).
  const whole = DASH_HTML.length === 3 && DASH_HTML[0] !== "" && DASH_HTML[2] !== "" && DASH_SCRIPTS.length > 0 && DASH_SHIM_JS !== "" && DASH_GUARD_JS !== "" && DASH_COLLECTIONS.length > 0;
  if (!whole) console.error("main dashboard: the generated page bundle is empty - run 'npm run build' in apps/ehpadb before the Function is bundled");
  const html = whole ? DASH_HTML[0] + attr(opts.authUrl) + DASH_HTML[1] + attr(opts.idleMinutes) + DASH_HTML[2] : "";
  const missing = "The Main Dashboard page is missing from this build of the site.";
  // (12/10/2026, after the review) /dashboard is where the bare address sends a signed-in person, so its 503 is a small page of
  // its own and not bare text: the sentence, and ONE link - the fixed "/#home" - to the practice's other applications and the
  // Sign out button. Without it such a build left a signed-in person with no way on from the site's address. No script, no
  // figure, nothing taken from the request. (Written in plain quotes on purpose: the ONE text between backticks in this file is
  // the question to the database, DASH_SQL, and the repository's self-test counts on that.)
  const missingPage = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>ehpa Main Dashboard</title></head>'
    + '<body style="max-width:34rem;margin:12vh auto 0;padding:0 20px;font:16px/1.5 system-ui,sans-serif"><h1 style="font-size:20px">The Main Dashboard cannot be shown</h1><p>' + missing + "</p>"
    + "<p>For the practice's other applications, and to sign out: " + '<a href="/#home">Applications</a></p></body></html>';

  app.get("/dashboard", (c) => (whole ? c.html(html) : c.html(missingPage, 503)));
  app.get("/dashboard/shim.js", (c) => (whole ? c.body(DASH_SHIM_JS, 200, JS) : c.text(missing, 503)));
  DASH_SCRIPTS.forEach((js, i) => app.get("/dashboard/page-" + (i + 1) + ".js", (c) => c.body(js, 200, JS)));
  app.get("/dashboard/guard.js", (c) => (whole ? c.body(DASH_GUARD_JS, 200, JS) : c.text(missing, 503)));

  app.get("/api/dash", async (c) => {
    try {
      const r = await pool.query(DASH_SQL, [DASH_SOURCE, [...DASH_COLLECTIONS]]);
      const collections: Record<string, { id: string; data: unknown } | null> = {};
      for (const name of DASH_COLLECTIONS) collections[name] = null;
      for (const row of r.rows as { collection?: unknown; doc_id?: unknown; body?: unknown }[]) {
        const name = row?.collection;
        if (typeof name !== "string" || !Object.prototype.hasOwnProperty.call(collections, name) || collections[name] !== null) continue;   // one of the five, the first (newest) row only
        collections[name] = { id: String(row.doc_id ?? ""), data: row.body ?? null };
      }
      return c.json({ read_at: new Date().toISOString(), page_sha: DASH_PAGE_SHA, collections });
    } catch (e) {
      return dbFail(c, "the main dashboard", e);
    }
  });
}
