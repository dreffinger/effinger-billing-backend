// PLAIN ENGLISH (offline self-test of the ehpa applications Function, 11/12/2026). Builds src/index.ts exactly as it is deployed,
// with three stand-ins - Postgres (pg), Neon's function hooks (@neon/functions) and the Auth server's key set (jose's remote JWKS) -
// and asks it every question a browser can ask. It proves:
//   1. every /api route the app registers (the old ones and the new pdb / ccm / links routes, GET and POST) answers 401 with no
//      session, 401 for a token signed by another key, 403 for a signed-in account whose email is not allowed and 403 for an
//      allowed address whose owner never confirmed it - and in all four cases no data query runs and nothing is logged;
//   2. for the allowed, confirmed account every route runs, and every request is written to ops.app_access_log with its route;
//   3. every statement a GET route sends is a SELECT (the access-log INSERT aside) - the CCM and Practice Database routes write nothing;
//   4. the public answers ("/", /theme.js, /app.js, /health) carry no patient data and no claude.ai page address. (12/07/2026) The
//      addresses the app answers WITHOUT a session are exactly the known ones, GET only - a route added outside /api fails here -
//      and EVERY answer of the app (public, 401, 403, 404, 500, and the answers behind the gate) carries the site's whole
//      Content-Security-Policy, compared word for word, with no-store, nosniff and no-referrer;
//   5. the color schemes: "/" is Light before any script runs, offers the five ehpa schemes with the Practice Database page's exact
//      tokens (tools/db/practice_db_page.html), and /theme.js applies a remembered pick, ignores an unknown one and survives a browser
//      that refuses localStorage;
//   6. (review of 11/12/2026) a failed query on a Practice Database or CCM route answers 500 with a fixed sentence and is logged by its
//      route pattern and SQLSTATE only - never the error's message, where Postgres repeats the stored value it choked on. (11/13/2026)
//      The same for every other route that reads the database - every generic view (insurance_refresh, the Insurance Refresh Board's
//      patient list, among them), one board card by POST, the Universal Practice Optimization routes - and for the gate's own two
//      queries, the account lookup and the access-trail insert;
//   7. (review of 11/12/2026) the browser tab title - also what browser history keeps - never carries a patient's name: the real
//      browser code opens a CCM note and a patient with a stand-in document, and after the idle sign-out (and the Sign out button) the
//      title is the page's own again. (11/13/2026, with the Insurance Refresh Board page and the session handling of PR #28's 4ddfa291)
//      the header buttons as /api/links serves them - each opens its claude.ai page in a new tab, the Insurance Refresh Board's the
//      board itself - and a CCM note whose answer arrives after Sign out, or after the page was left, is not drawn. (12/07/2026) The
//      hub shares its activity with the other tabs of the site ("seen" on the session channel, src/client/session.ts) and reads
//      a copy of itself anew that the browser put back from its Back/Forward memory;
//   8. (12/07/2026) the Main Dashboard add-on (src/maindash.ts). GET /api/dash is one more /api route, so parts 1-3 and 6 hold for it
//      as for every other: 401/403 before any query, the access trail, SELECT only, a failed query by route and SQLSTATE. Its public
//      shell and scripts (/dashboard, /dashboard/shim.js, /dashboard/page-<n>.js, /dashboard/guard.js) are held to part 4. The shell
//      carries no inline script and IS the page file (tools/db/main_dashboard_page.html, by its sha256; its script blocks are served
//      word for word, between the site's script and the site's guard); /api/dash answers the newest document of each of its five
//      collections, null where none is stored, from one parameterised SELECT; the hub's header shows the way in - the Main
//      Dashboard button opens /dashboard in the same tab; and once documents have been served to the owner, every public address
//      is asked again with no session: none of them holds anything of those documents;
//   9. (12/10/2026) the landing page. The hub's real browser code against the stand-in document: at the bare address "/" with a
//      session it asks GET /api/me once (the token in the Authorization header) and, on a 200 that names the account, replaces
//      itself with /dashboard - having drawn nothing, armed nothing and stored nothing; with a "#..." or a "?..." part in the
//      address it stays and does not ask; on 401, 403, 500, 503, no answer, an answer that cannot be read or one that names no
//      account it stays and shows what it always showed; after 8 seconds without an answer it is drawn, and the late answer moves
//      nothing; after a sign-in or a sign-up with the page's form it goes on unless the address has a "#..." part; a sign-out
//      followed by a new sign-in works; and the sources hold exactly these two moves, to one fixed address, and no other.
//      After the review of 12/10/2026: the 8 seconds count after the form too; the page's status line says nothing before the
//      hub leaves; a sign-out that was never confirmed (its flag in the browser's storage) is finished before the session is
//      read; a hub that stays, after a sign-out in another tab while it was starting or waiting, stays signed out - by the word
//      on the tabs' channel or by the flag, and the flag is left alone (with a 200 it leaves, as the rule says); "Continue with
//      Google" names the bare address as the place to come
//      back to, from whatever address it is pressed; Refresh asks for the header buttons again; the sign-in page's list names
//      the Main Dashboard; and the README's section is held sentence by sentence.
// Never touches: Neon, the Auth server, the network (fetch is replaced by a refusal; the database address is made up). No patient
// data: the one "patient" below is invented here, and the dashboard figures are invented numbers. Writes only the two bundles it
// checks: src/generated/client-bundle.ts and src/generated/dashboard-bundle.ts (git-ignored).
// Run: node scripts/selftest.mjs   (from apps/ehpadb; exit 1 on any failure) - tools/selftest/test_ehpadb_app.py runs it too.
import { build } from "esbuild";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { format } from "node:util";
import vm from "node:vm";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const repo = resolve(root, "..", "..");
const FAILS = []; let RAN = 0;
const check = (name, cond, extra = "") => { RAN++; console.log((cond ? "ok   " : "FAIL ") + name + (cond ? "" : "  -> " + String(extra).slice(0, 500))); if (!cond) FAILS.push(name); };

// ---- no network: any fetch is refused (the remote key set is replaced below; pg is a stand-in) ------------------------------------
globalThis.fetch = async () => { throw new Error("the self-test must not use the network"); };
// the Function's own refusal notes ("jwt rejected", "forbidden email" ...) are expected here by the dozen; count them instead
let refusalNotes = 0; console.warn = () => { refusalNotes++; };

// ---- the browser bundle, built the way npm run build:client builds it ---------------------------------------------------------------
const b = spawnSync(process.execPath, [resolve(root, "scripts/bundle-client.mjs")], { cwd: root, encoding: "utf8" });
check("the browser bundle builds (scripts/bundle-client.mjs)", b.status === 0, b.stderr || b.stdout);
// ---- the Main Dashboard page bundle, built the way npm run build:dashboard builds it (the page file, or the one DASH_PAGE names) -----
const DASH_PAGE = process.env.DASH_PAGE ? resolve(process.env.DASH_PAGE) : resolve(repo, "tools/db/main_dashboard_page.html");
const d = spawnSync(process.execPath, [resolve(root, "scripts/bundle-dashboard.mjs"), "--page", DASH_PAGE], { cwd: root, encoding: "utf8" });
check("the Main Dashboard page bundle builds (scripts/bundle-dashboard.mjs)", d.status === 0, d.stderr || d.stdout);

// ---- the stand-ins ---------------------------------------------------------------------------------------------------------------------
const INVENTED = "Zyxwv Testpatient";   // an invented name: it must never leave a route that is not behind the gate
const USERS = { "u-owner": ["owner@invalid.test", true], "u-stranger": ["stranger@invalid.test", true], "u-unconfirmed": ["late@invalid.test", false], "u-not-looked-up-yet": ["owner@invalid.test", true] };
globalThis.__SELFTEST__ = { sql: [], users: USERS, invented: INVENTED, pending: [] };
const PG_STUB = `export class Pool { constructor() {}
  async query(q, params = []) {
    const S = globalThis.__SELFTEST__; const text = typeof q === "string" ? q : q.text; S.sql.push({ text, params });
    // part 6: the database refuses the way Postgres does - the stored value it choked on is repeated in the message and the detail
    // (failing: every data query; failLookup: the gate's account lookup; failTrail: the access-trail insert)
    const refuse = () => { const e = new Error('invalid input syntax for type date: "' + S.invented + '"'); e.code = "22007"; e.detail = S.invented; throw e; };
    if (/from neon_auth\\."user"/.test(text)) { if (S.failLookup) refuse(); const u = S.users[params[0]]; return { rows: u ? [{ email: u[0], verified: u[1] }] : [], fields: [] }; }
    if (/^\\s*insert into ops\\.app_access_log/i.test(text)) { if (S.failTrail) refuse(); return { rows: [], fields: [], rowCount: 1 }; }
    if (S.failing) refuse();
    if (S.dash && params[0] === "main_dashboard") return { rows: S.dash, fields: [] };   // part 8: the Main Dashboard's documents
    if (/^\\s*update /i.test(text)) return { rows: [{ id: params[1], status: params[2] }], fields: [], rowCount: 1 };
    if (typeof q === "object" && q.rowMode === "array") return { rows: [], fields: [] };
    // every other question gets one answer document holding the invented patient, so a leak would show
    return { rows: [{ doc: { note: { note_id: "pat1_2026-10", patient_name: S.invented }, patients: [{ name: S.invented }], months: [], totals: {}, rows: [], runs: [] } }], fields: [] };
  } }`;
const FN_STUB = `export function attachDatabasePool() {} export function waitUntil(p) { globalThis.__SELFTEST__.pending.push(p); }`;
const josePath = resolve(root, "node_modules/jose/dist/webapi/index.js");
const JOSE_SHIM = `export * from ${JSON.stringify(josePath)}; import { createLocalJWKSet } from ${JSON.stringify(josePath)};
  export function createRemoteJWKSet() { return createLocalJWKSet(globalThis.__SELFTEST__.jwks); }`;
const stubs = { name: "stand-ins", setup(bd) {
  bd.onResolve({ filter: /^(pg|@neon\/functions|jose)$/ }, (a) => ({ path: a.path, namespace: "stub" }));
  bd.onLoad({ filter: /.*/, namespace: "stub" }, (a) => ({ contents: a.path === "pg" ? PG_STUB : a.path === "jose" ? JOSE_SHIM : FN_STUB, loader: "js", resolveDir: root }));
} };

// ---- the environment the Function reads at start ------------------------------------------------------------------------------
Object.assign(process.env, { DATABASE_URL: "postgres://selftest:selftest@db.invalid/neondb", NEON_AUTH_BASE_URL: "https://auth.invalid/neondb/auth",
  // the allowed list in mixed case: the Function compares it case-blind. late@ is allowed but never confirmed its address.
  NEON_AUTH_JWKS_URL: "https://auth.invalid/neondb/auth/.well-known/jwks.json", ALLOWED_EMAILS: "Owner@invalid.test, late@invalid.test", SESSION_IDLE_MINUTES: "30",
  NEON_BRANCH: "production", TEST_UNVERIFIED_EMAILS: "late@invalid.test" });   // ignored on the production branch, as it must be
const jose = await import(pathToFileURL(josePath).href);
const { publicKey, privateKey } = await jose.generateKeyPair("ES256");
const { privateKey: otherKey } = await jose.generateKeyPair("ES256");
globalThis.__SELFTEST__.jwks = { keys: [{ ...(await jose.exportJWK(publicKey)), kid: "k1", alg: "ES256" }] };
const token = (sub, email, key = privateKey) => new jose.SignJWT({ email }).setProtectedHeader({ alg: "ES256", kid: "k1" }).setIssuer("https://auth.invalid").setSubject(sub).setIssuedAt().setExpirationTime("15m").sign(key);

const out = await build({ entryPoints: [resolve(root, "src/index.ts")], bundle: true, platform: "node", format: "esm", write: false, plugins: [stubs], logLevel: "silent" });
const app = (await import("data:text/javascript;base64," + Buffer.from(out.outputFiles[0].text).toString("base64"))).default;

// The ONE policy of the site (src/index.ts), whole, with the sign-in service's origin this test gives the Function - compared for
// EQUALITY, so a word added to it or taken out of it is noticed - and the three headers that go with it on every answer.
const POLICY = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' https://auth.invalid; frame-ancestors 'none'; base-uri 'none'; form-action 'self'";
const guarded = (r) => r.headers.get("content-security-policy") === POLICY && r.headers.get("cache-control") === "no-store" && r.headers.get("x-content-type-options") === "nosniff" && r.headers.get("referrer-policy") === "no-referrer";
const UNGUARDED = [];   // every answer asked for below is held to it; the ones that fail are named here
const ask = async (method, path, auth, body) => {
  const S = globalThis.__SELFTEST__; const before = S.sql.length;
  const headers = auth ? { authorization: "Bearer " + auth } : {};
  if (body) headers["content-type"] = "application/json";
  const res = await app.fetch(new Request("http://app.invalid" + path, { method, headers, body: body ? JSON.stringify(body) : undefined }));
  await Promise.all(S.pending.splice(0));
  const text = await res.text();
  if (!guarded(res)) UNGUARDED.push(method + " " + path + " -> " + res.status);
  ASKED[res.status] = (ASKED[res.status] || 0) + 1;
  return { status: res.status, text, headers: res.headers, sql: S.sql.slice(before) };
};
const ASKED = {};   // how many answers of each status were looked at

// ---- 1-3. every /api route, under every kind of caller ---------------------------------------------------------------------------
const SAMPLE = { stamp: "20261112T0119Z", id: "pat1_2026-10", collection: "billing_runs", month: "2026-10", chart: "pat1", code: "ehpa", name: "overview" };
const routes = [...new Map(app.routes.filter((r) => r.path.startsWith("/api/") && r.method !== "ALL").map((r) => [r.method + " " + r.path, r])).values()];
const paths = routes.map((r) => r.path);
for (const want of ["/api/links", "/api/pdb/overview", "/api/pdb/feed", "/api/pdb/runs", "/api/pdb/run/:stamp", "/api/pdb/era", "/api/pdb/era/:stamp", "/api/pdb/approvals", "/api/pdb/mirror",
  "/api/pdb/data", "/api/pdb/data/:collection", "/api/pdb/doc/:collection/:id", "/api/ccm/summary", "/api/ccm/month/:month", "/api/ccm/note/:id", "/api/ccm/patients", "/api/ccm/patient/:chart", "/api/ccm/signed", "/api/dash"])
  check("route registered: " + want, paths.includes(want));
const owner = await token("u-owner", "owner@invalid.test"), stranger = await token("u-stranger", "stranger@invalid.test");
const unconfirmed = await token("u-unconfirmed", "late@invalid.test"), forged = await token("u-owner", "owner@invalid.test", otherKey);
let leaks = 0, writes = [];
for (const r of routes) {
  const path = r.path.replace(/:([a-z]+)/g, (_m, k) => SAMPLE[k] || "x");
  const body = r.method === "POST" ? { status: "done" } : undefined;
  const label = r.method + " " + r.path;
  const none = await ask(r.method, path, null, body);
  check(label + " - no session: 401, no query", none.status === 401 && none.sql.length === 0, none.status + " " + none.sql.length);
  const bad = await ask(r.method, path, forged, body);
  check(label + " - token from another key: 401, no query", bad.status === 401 && bad.sql.length === 0, bad.status + " " + bad.sql.length);
  const out1 = await ask(r.method, path, stranger, body);
  check(label + " - email not allowed: 403, only the account lookup ran", out1.status === 403 && out1.sql.every((s) => /neon_auth\."user"/.test(s.text)), out1.status + " " + out1.sql.map((s) => s.text.slice(0, 40)).join(" | "));
  const out2 = await ask(r.method, path, unconfirmed, body);
  check(label + " - allowed address never confirmed: 403, only the account lookup ran", out2.status === 403 && out2.sql.every((s) => /neon_auth\."user"/.test(s.text)), out2.status + " " + out2.sql.length);
  for (const x of [none, bad, out1, out2]) if (x.text.includes(INVENTED)) leaks++;
  const ok = await ask(r.method, path, owner, body);
  const log = ok.sql.find((s) => /^\s*insert into ops\.app_access_log/i.test(s.text));
  check(label + " - allowed and confirmed: runs and is logged with its route", ![401, 403].includes(ok.status) && log && log.params[0] === "owner@invalid.test" && log.params[2] === path, ok.status + " " + JSON.stringify(log?.params || null));
  for (const s of ok.sql) if (!/^\s*(select|with)\b/i.test(s.text) && !/^\s*insert into ops\.app_access_log/i.test(s.text)) writes.push(label + ": " + s.text.trim().slice(0, 60));
}
check("no answer to a caller without a good session or an allowed, confirmed email carried patient data", leaks === 0, leaks);
check("every statement a GET route sends is a SELECT (the one write is the owner's work-list POST)", writes.every((w) => w.startsWith("POST /api/upo/practice/:code/worklist/:id")), writes.join(" || "));
check("an unknown /api path is behind the gate too (401 without a session)", (await ask("GET", "/api/ccm/anything", null)).status === 401);
check("the Function noted every refusal in its log (" + refusalNotes + " notes)", refusalNotes >= routes.length * 3, refusalNotes);

// ---- 4. the public answers ---------------------------------------------------------------------------------------------------------
const PAGE_RE = /claude\.ai\/artifact|drive\.google\.com|trig_0/;
// (12/07/2026) the Main Dashboard's shell and scripts are public answers too: /dashboard, /dashboard/shim.js and one /dashboard/page-<n>.js
// for every script block of the page - whatever the app registered under /dashboard is held to the same three checks
const dashPublic = [...new Set(app.routes.filter((r) => r.method === "GET" && /^\/dashboard(\/|$)/.test(r.path)).map((r) => r.path))];
check("the Main Dashboard's public answers are registered: /dashboard, /dashboard/shim.js, /dashboard/guard.js and at least one /dashboard/page-<n>.js",
  dashPublic.includes("/dashboard") && dashPublic.includes("/dashboard/shim.js") && dashPublic.includes("/dashboard/guard.js") && dashPublic.includes("/dashboard/page-1.js") && dashPublic.every((p) => /^\/dashboard(\/shim\.js|\/guard\.js|\/page-[0-9]+\.js)?$/.test(p)), dashPublic.join(", "));
// What the app answers WITHOUT a session is exactly this list, by GET only. Everything else it registers sits under /api/ (behind
// the gate, part 1) - but for the two things that run on every request: the security headers ("/*") and the gate itself ("/api/*").
// A route added outside /api - a copy of a gated answer under an open address, say - fails here.
const pageNumbers = dashPublic.filter((p) => /page-[0-9]+\.js$/.test(p)).map((p) => Number(p.match(/[0-9]+/)[0])).sort((a, b) => a - b);
const PUBLIC = ["/", "/theme.js", "/app.js", "/health", "/dashboard", "/dashboard/shim.js", ...pageNumbers.map((n) => "/dashboard/page-" + n + ".js"), "/dashboard/guard.js"];
const outsideApi = app.routes.filter((r) => !r.path.startsWith("/api/")).map((r) => r.method + " " + r.path);
check("the addresses the app answers WITHOUT a session are exactly these " + PUBLIC.length + ", by GET only (" + PUBLIC.join(", ") + "); nothing else is registered outside /api but the security headers on every answer",
  JSON.stringify(outsideApi.filter((x) => x !== "ALL /*").sort()) === JSON.stringify(PUBLIC.map((p) => "GET " + p).sort()) && outsideApi.filter((x) => x === "ALL /*").length === 1
  && app.routes.filter((r) => r.method === "ALL" && r.path === "/api/*").length === 1 && JSON.stringify(pageNumbers) === JSON.stringify(pageNumbers.map((_n, i) => i + 1)), outsideApi.join(", "));
for (const p of PUBLIC) {
  const r = await ask("GET", p, null);
  check(p + " answers 200 with no query", r.status === 200 && r.sql.length === 0, r.status);
  check(p + " carries no patient data and no page address", !r.text.includes(INVENTED) && !PAGE_RE.test(r.text), (r.text.match(PAGE_RE) || [""])[0]);
  check(p + " carries the site's whole Content-Security-Policy (word for word), no-store, nosniff and no-referrer", guarded(r), JSON.stringify([r.headers.get("content-security-policy"), r.headers.get("cache-control"), r.headers.get("x-content-type-options"), r.headers.get("referrer-policy")]));
}
const nowhere = await ask("GET", "/nothing-here", null), nowhere2 = await ask("POST", "/dashboard", null), nowhere3 = await ask("GET", "/dashboard/page-" + (pageNumbers.length + 1) + ".js", null);
check("an address the app does not have answers 404 with no query - under the same policy and headers (also POST to a page, and a script block past the last)", [nowhere, nowhere2, nowhere3].every((r) => r.status === 404 && r.sql.length === 0 && guarded(r)), [nowhere, nowhere2, nowhere3].map((r) => r.status).join(" "));

// ---- 5. the color schemes ---------------------------------------------------------------------------------------------------------
const home = (await ask("GET", "/", null)).text;
check('"/" starts Light (data-ehpa="light" on <html>, Light tokens on :root)', /<html[^>]* data-ehpa="light"/.test(home) && /:root\{--bg:#ffffff;/.test(home));
check('"/" loads /theme.js in <head>, before the styles and the body', home.indexOf('<script src="/theme.js"></script>') > 0 && home.indexOf('<script src="/theme.js"></script>') < home.indexOf("<style>"));
const offered = [...home.matchAll(/data-pal="([a-z]+)"/g)].map((m) => m[1]);
check("the switcher offers the five ehpa schemes in the page's order", offered.join(",") === "lapis,midnight,navy,plum,light", offered.join(","));
const switcher = (home.match(/<div class="pal"[^>]*>([\s\S]*?)<\/div>/) || [])[1] || "";
check("Light is the pressed button before any script runs", /data-pal="light" aria-pressed="true"/.test(switcher) && (switcher.match(/aria-pressed="true"/g) || []).length === 1, switcher.slice(0, 200));
const norm = (s) => s.replace(/\s+/g, " ").trim();
const pdbPage = readFileSync(resolve(repo, "tools/db/practice_db_page.html"), "utf8");
for (const k of ["lapis", "midnight", "navy", "plum", "light"]) {
  const want = (pdbPage.match(new RegExp(`:root\\[data-ehpa="${k}"\\]\\{([^}]*)\\}`)) || [])[1];
  const got = (home.match(new RegExp(`:root\\[data-ehpa="${k}"\\]\\{([^}]*)\\}`)) || [])[1];
  check(`the ${k} tokens are the Practice Database page's`, want && got && norm(got).startsWith(norm(want)), norm(got || "").slice(0, 120));
}
const themeJs = (await ask("GET", "/theme.js", null)).text;
const runTheme = (stored, throws = false) => { const attrs = {}; const ctx = { document: { documentElement: { setAttribute: (k, v) => { attrs[k] = v; } } },
  localStorage: { getItem: (k) => { if (throws) throw new Error("blocked"); return k === "ehpa-palette" ? stored : null; } } }; vm.runInNewContext(themeJs, ctx); return attrs["data-ehpa"]; };
check("/theme.js: nothing remembered -> Light", runTheme(null) === "light");
check("/theme.js: a remembered pick is applied before the first paint", runTheme("plum") === "plum" && runTheme("lapis") === "lapis");
check("/theme.js: an unknown value -> Light", runTheme("<b>x</b>") === "light");
check("/theme.js: a browser that refuses localStorage -> Light", runTheme("navy", true) === "light");

// ---- 6. a failed query is logged by its route and SQLSTATE only -------------------------------------------------------------------------
// Postgres repeats the value it choked on in an error's message ("invalid input syntax for type date: ..."); on the CCM routes that value
// can be a birth date or a name, and PHI must never reach the Function's logs. Every query now fails with the invented name in its message
// and detail. Each Practice Database and CCM route must answer 500 with its fixed sentence and log only its route pattern and the
// SQLSTATE - not the name, and not the chart, note or run asked for. The log is captured the way Node prints it (util.format).
// (11/13/2026) Every other route that reads the database is asked the same way: every generic view /api/views lists - insurance_refresh is
// the Insurance Refresh Board's patient list (names, dates of birth, insurance ids) - one board card by POST with an invented id in the
// body (an id can spell a name, so it must not reach the log either), and the Universal Practice Optimization routes. Then the gate's own
// two queries fail in turn.
const logged = [], realError = console.error;
console.error = (...a) => { logged.push(format(...a)); };
const viewNames = JSON.parse((await ask("GET", "/api/views", owner)).text);
check("/api/views lists the eleven views of src/views.ts, the board's insurance_refresh and overview among them", viewNames.length === 11 && viewNames.includes("insurance_refresh") && viewNames.includes("overview"), viewNames.join(","));
const CARD = "zyxwv-invented-card";
const fill = (p) => p.replace(/:([a-z]+)/g, (_m, k) => SAMPLE[k] || "x");
// label: the check's name; names: what the log line must name (the route pattern; the board card's line says "board item")
const asks = [
  ...routes.filter((r) => r.method === "GET" && /^\/api\/(pdb|ccm)\//.test(r.path)).map((r) => ({ label: "GET " + r.path, method: "GET", pattern: r.path, path: fill(r.path), names: r.path })),
  ...viewNames.map((v) => ({ label: "GET /api/view/" + v, method: "GET", pattern: "/api/view/:name", path: "/api/view/" + v, names: "/api/view/:name" })),
  { label: "POST /api/board/item", method: "POST", pattern: "/api/board/item", path: "/api/board/item", body: { id: CARD }, names: "board item" },
  ...routes.filter((r) => /^\/api\/upo\//.test(r.path)).map((r) => ({ label: r.method + " " + r.path, method: r.method, pattern: r.path, path: fill(r.path), body: r.method === "POST" ? { status: "done" } : undefined, names: r.path })),
  ...routes.filter((r) => r.path === "/api/dash").map((r) => ({ label: r.method + " " + r.path, method: r.method, pattern: r.path, path: r.path, names: r.path })),   // (12/07/2026) the Main Dashboard's documents
];
const count = (f) => asks.filter(f).length;
check("every route that reads the database is asked with a failing database: 17 Practice Database and CCM, 11 views, the board's card, 6 Universal Practice Optimization, the Main Dashboard's documents (36)",
  asks.length === 36 && count((a) => /^\/api\/(pdb|ccm)\//.test(a.pattern)) === 17 && count((a) => a.pattern === "/api/view/:name") === 11 && count((a) => /^\/api\/upo\//.test(a.pattern)) === 6 && count((a) => a.pattern === "/api/dash") === 1,
  asks.map((a) => a.label).join(", "));
globalThis.__SELFTEST__.failing = true;
for (const a of asks) {
  const before = logged.length;
  const res = await ask(a.method, a.path, owner, a.body);
  const lines = logged.slice(before);
  const asked = a.body?.id || (a.path === a.pattern ? "" : a.path);   // the card, chart, note, run or view asked for
  check(`${a.label} - a failed query: 500 with the fixed sentence, no data in it`, res.status === 500 && res.text.includes("the database answered with an error for ") && !res.text.includes(INVENTED) && !(a.body?.id && res.text.includes(a.body.id)), res.status + " " + res.text.slice(0, 120));
  check(`${a.label} - logged with ${a.names === a.pattern ? "its route pattern" : '"' + a.names + '"'} and SQLSTATE 22007 only`, lines.length > 0 && lines.every((l) => !l.includes(INVENTED) && l.includes(a.names) && l.includes("22007") && !(asked && l.includes(asked))), lines.join(" | ").slice(0, 300) || "nothing logged");
}
globalThis.__SELFTEST__.failing = false;
// the gate's own two queries. An account lookup that fails ends the request as a failed query does (500 with the fixed sentence, no data;
// (12/07/2026) not 403 "not confirmed", which made a failing database look like an unconfirmed address) and logs the SQLSTATE only -
// asked with a session the account cache (one minute) has not seen, so the lookup really runs; the same session asked again once the
// lookup works is let in (nothing was kept). An access-trail insert that fails leaves the answer as it was and logs the SQLSTATE only.
const unseen = await token("u-not-looked-up-yet", "owner@invalid.test");
globalThis.__SELFTEST__.failLookup = true;
let from = logged.length;
const lookup = await ask("GET", "/api/links", unseen);
let gateLines = logged.slice(from);
check("a failed account lookup: nobody is let in - 500 with the fixed sentence, never \"not confirmed\" or \"not allowed\" -, logged with SQLSTATE 22007 only",
  lookup.status === 500 && lookup.text.includes("the database answered with an error for the sign-in check") && !/confirmed|not allowed/.test(lookup.text) && !lookup.text.includes(INVENTED)
  && gateLines.length > 0 && gateLines.every((l) => !l.includes(INVENTED) && l.includes("22007")), lookup.status + " " + lookup.text.slice(0, 120) + " " + (gateLines.join(" | ").slice(0, 300) || "nothing logged"));
globalThis.__SELFTEST__.failLookup = false;
const again = await ask("GET", "/api/links", unseen);
check("the same session once the lookup works again: let in (200) - the failure was not kept as an answer", again.status === 200, again.status + " " + again.text.slice(0, 120));
globalThis.__SELFTEST__.failTrail = true;
from = logged.length;
const trail = await ask("GET", "/api/links", owner);
gateLines = logged.slice(from);
check("a failed access-trail insert: the answer stands (200), the failure is logged with SQLSTATE 22007 only", trail.status === 200 && gateLines.length > 0 && gateLines.every((l) => !l.includes(INVENTED) && l.includes("22007")), trail.status + " " + (gateLines.join(" | ").slice(0, 300) || "nothing logged"));
globalThis.__SELFTEST__.failTrail = false; console.error = realError;

// ---- 7. the browser tab title never carries a patient's name, and sign-out resets it --------------------------------------------------
// The tab title is also what browser history keeps, and the tab stays open after a sign-out (the idle sign-out included). The real browser
// code (src/client.ts and every page it imports, bundled as for /app.js) runs here against a small stand-in document, a stand-in for the
// Neon Auth client (signed in as the owner) and answers that hold the invented patient. No network: fetch answers from the table below.
const AUTH_STUB = "export function createAuthClient() { return globalThis.__AUTH__; }";
const cb = await build({ entryPoints: [resolve(root, "src/client.ts")], bundle: true, format: "iife", platform: "browser", target: ["es2022"], write: false, logLevel: "silent",
  plugins: [{ name: "auth stand-in", setup(bd) {
    bd.onResolve({ filter: /^@neon\/auth$/ }, (a) => ({ path: a.path, namespace: "auth-stub" }));
    bd.onLoad({ filter: /.*/, namespace: "auth-stub" }, () => ({ contents: AUTH_STUB, loader: "js" }));
  } }] });
const CLIENT = cb.outputFiles[0].text;
const PAGE_TITLE = (home.match(/<title>([^<]*)<\/title>/) || [])[1] || "";
const unhtml = (s) => s.replace(/<[^>]*>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&");
const NOTE = { note: { note_id: "pat1_2026-10", chart_id: "pat1", month: "2026-10", patient_name: INVENTED, birth_date: null, codes: ["99490"], minutes: 20, flag: "", insurance: "",
  status: "ready to sign", written_on: null, signed_by: null, signed_at: null, sha: null }, draft: null, signed: null, hub: "" };
const ANSWERS = { "/api/links": [], "/api/ccm/note/pat1_2026-10": NOTE, "/api/ccm/patient/pat1": { patient: { chart_id: "pat1", name: INVENTED, birth_date: null, sex: "" }, notes: [], chart: "pat1", hub: "" },
  "/api/ccm/summary": { totals: { notes: 1, ready: 1, flagged: 0, noname: 0, signed: 0, patients: 1, months: 1 }, months: [], hub: "" } };
// (12/10/2026) What the stand-in document hides at the start is what the page the server sends hides (SHELL_HIDDEN, held against
// that page in part 9), the address has all its parts (location.href, a "?..." part through o.search), every request is written
// down (asked) and so is every try to send the browser somewhere (navs) or to store something (stored). o.session false: nobody
// is signed in until the page's form is used. o.me: what GET /api/me answers, one entry for each request and the last one for
// all later ones - a status, "down" (no answer), "garbled" (200, but not JSON), an object (200, that body), or ["held", one of
// those] (it answers when release() is called).
// (12/10/2026, after the review) The stand-in is closer to a browser in four ways. Its storage HOLDS what is put into it, and
// what it holds at the start is the test's to say (o.stored - the flag of a sign-out that was never confirmed, for one); what is
// taken out of it is written down too (removed). Its address reports a lone "?" or "#" at the end the way a browser does: the
// whole address (href) has it, the parts (search, hash) are empty. The sign-in client's stand-in knows the Google button
// (signIn.social; what it is handed is written down in social) and a sign-out the service refuses (o.signOut "refused"). And
// one address can be made to fail its first requests (o.fail: { address: how many } - each answers 500).
const SHELL_HIDDEN = ["#gate", "#app", "#links", "#appbar", "#session", "#nav", "#form-signup"];
const OWNER_ME = { id: "u-owner", email: "owner@invalid.test" };
function openBrowser(hash, hold = "", o = {}) {   // hold: one address whose answer waits until release() is called
  const els = new Map(), timers = [], on = {}, posted = [], channels = [], style = {}, reloads = [], navs = [], asked = [], stored = [], removed = [], social = [];
  // the channel between the open tabs of the site: what this tab says is written down, and hear(word) is another tab speaking
  class Channel { constructor(name) { this.name = name; this.heard = []; channels.push(this); } postMessage(m) { posted.push(m); } addEventListener(t, f) { if (t === "message") this.heard.push(f); } close() {} }
  let release = () => {};
  const held = new Promise((r) => { release = r; });
  class El {
    constructor(hidden = false) { this.html = ""; this.textContent = ""; this.hidden = hidden; this.className = ""; this.dataset = {}; this.value = ""; this.on = {}; this.classList = { toggle() {}, add() {}, remove() {} }; }
    get innerHTML() { return this.html; }
    set innerHTML(v) { this.html = String(v); }
    addEventListener(t, f) { (this.on[t] ||= []).push(f); }
    querySelector(sel) { if (sel !== "h1") return el(sel); const m = /<h1\b[^>]*>([\s\S]*?)<\/h1>/i.exec(this.html); return m ? { textContent: unhtml(m[1]) } : null; }
    querySelectorAll() { return []; }
    setAttribute() {} getAttribute() { return null; } toggleAttribute() {} focus() {} setSelectionRange() {} closest() { return null; }
  }
  const el = (sel) => { if (!els.has(sel)) els.set(sel, new El(SHELL_HIDDEN.includes(sel))); return els.get(sel); };
  const attrs = { "data-auth-url": "https://auth.invalid/neondb/auth", "data-idle-minutes": "30", "data-practice": "ehpa", "data-ehpa": "light" };
  const document = { title: PAGE_TITLE, querySelector: el, querySelectorAll: () => [], addEventListener() {}, get cookie() { return ""; }, set cookie(v) { stored.push("cookie " + String(v).split("=")[0]); },
    documentElement: { getAttribute: (k) => attrs[k] ?? null, setAttribute: (k, v) => { attrs[k] = String(v); }, style: { setProperty: (k, v) => { style[k] = String(v); }, removeProperty: (k) => { delete style[k]; } } } };
  let session = o.session !== false;
  const user = { email: "owner@invalid.test", name: "Owner" };
  const auth = { getSession: async () => ({ data: session ? { user } : null }), signOut: async () => { if (o.signOut === "refused") return { data: null, error: { message: "not now" } }; session = false; return {}; }, token: async () => ({ data: { token: "stand-in" } }),
    signIn: { email: async () => { session = true; return { data: { user }, error: null }; }, social: async (a) => { social.push(a); return { data: {}, error: null }; } }, signUp: { email: async () => { session = true; return { data: { user }, error: null }; } } };
  const json = (status, body) => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
  const me = [].concat(o.me === undefined ? [OWNER_ME] : o.me); let meAsked = 0;
  const failing = { ...(o.fail || {}) };
  const fetch = async (url, init = {}) => {
    asked.push({ url: String(url), authorization: String((init.headers || {}).authorization || ""), cache: String(init.cache || "") });
    if (failing[String(url)] > 0) { failing[String(url)]--; return json(500, { error: "the stand-in fails this request" }); }
    if (String(url) === "/api/me") {
      let a = me[Math.min(meAsked++, me.length - 1)];
      if (Array.isArray(a) && a[0] === "held") { await held; a = a[1]; }
      if (a === "down") throw new TypeError("Failed to fetch");
      if (a === "garbled") return new Response("<html>not what was asked for", { status: 200, headers: { "content-type": "text/html" } });
      return typeof a === "number" ? json(a, { error: "the stand-in answers " + a }) : json(200, a);
    }
    if (hold && String(url) === hold) await held;
    const body = ANSWERS[String(url)]; return json(body === undefined ? 404 : 200, body ?? { error: "not in the stand-in's table" });
  };
  // the browser's storage: it holds what is put into it; every write is written down (stored), and every removal of something that was there (removed)
  const kept = { localStorage: new Map(Object.entries(o.stored || {})), sessionStorage: new Map() };
  const storage = (name) => ({ getItem: (k) => (kept[name].has(k) ? kept[name].get(k) : null), setItem(k, v) { kept[name].set(k, String(v)); stored.push(name + " " + k); }, removeItem(k) { if (kept[name].delete(k)) removed.push(name + " " + k); } });
  // the address as a browser has it: href is the whole text; search and hash are its parts, and a lone "?" or "#" at the end is
  // an EMPTY part there (so a rule that looked at the parts instead of the whole address is seen to fail). And the three ways a
  // script could send the browser somewhere, each written down
  const at = { search: o.search || "", hash };
  const location = { origin: "http://app.invalid", pathname: "/", get search() { return at.search === "?" ? "" : at.search; }, get hash() { return at.hash === "#" ? "" : at.hash; }, set hash(v) { at.hash = String(v); },
    get href() { return this.origin + this.pathname + at.search + at.hash; }, set href(v) { navs.push("href = " + v); },
    reload() { reloads.push(1); }, replace(u) { navs.push("replace " + u); }, assign(u) { navs.push("assign " + u); } };
  const ctx = { document, location, fetch, Response, __AUTH__: auth, console: { log() {}, warn() {}, error() {} }, open(u) { navs.push("open " + u); },
    setTimeout: (f, ms) => timers.push({ f, ms }), clearTimeout: (id) => { if (timers[id - 1]) timers[id - 1].cleared = true; }, scrollTo() {}, addEventListener: (t, f) => { (on[t] ||= []).push(f); },
    localStorage: storage("localStorage"), sessionStorage: storage("sessionStorage"), BroadcastChannel: Channel };
  ctx.window = ctx;
  vm.createContext(ctx);
  vm.runInContext(CLIENT, ctx);
  const typed = { email: "owner@invalid.test", password: "not-a-real-password", name: "Owner" };
  return { document, el, timers, on, ctx, posted, channels, style, reloads, navs, asked, stored, removed, social, hear: (word) => { for (const c of channels) for (const f of c.heard) f({ data: word }); }, armed: () => timers.filter((t) => t.ms === 30 * 60_000).length,
    // the flag of a sign-out that was never confirmed, as the browser's storage holds it now; otherTab(on): ANOTHER tab of the site sets it or takes it away (nothing of that is this tab's doing, so it is not written down)
    flag: () => (kept.localStorage.has("ehpa-signout-pending") ? kept.localStorage.get("ehpa-signout-pending") : null), otherTab: (on) => { if (on) kept.localStorage.set("ehpa-signout-pending", "1"); else kept.localStorage.delete("ehpa-signout-pending"); },
    press: async (sel) => { for (const f of el(sel).on.click || []) await f({}); },
    failNext: (address, n = 1) => { failing[address] = n; },   // the next n requests for the address answer 500
    // the page's form, filled in and sent ("#form-signin" or "#form-signup"): resolves when the page's own handler is done
    submit: async (form = "#form-signin") => { for (const f of el(form).on.submit || []) await f({ preventDefault() {}, target: { elements: { namedItem: (n) => ({ value: typed[n] || "" }) } } }); },
    release: () => release(), heading: () => unhtml((/<h1\b[^>]*>([\s\S]*?)<\/h1>/i.exec(el("#main").innerHTML) || [])[1] || "") };
}
const settle = async () => { for (let i = 0; i < 200; i++) await new Promise((r) => setImmediate(r)); };
check("the page's own <title> is known (" + PAGE_TITLE + ")", PAGE_TITLE !== "");
const tab = openBrowser("#ccm/note/pat1_2026-10"); await settle();
check("a CCM note is drawn with the invented patient's name as its heading (so the next check means something)", tab.heading().includes(INVENTED), tab.heading() || tab.el("#status").textContent);
check("a CCM note: the tab title holds no patient name (CCM notes · ehpa)", tab.document.title === "CCM notes · ehpa", tab.document.title);
tab.ctx.location.hash = "#ccm/p/pat1"; for (const f of tab.on.hashchange || []) f(); await settle();
check("a CCM patient: drawn with the name as its heading, and the tab title holds no name", tab.heading().includes(INVENTED) && tab.document.title === "CCM notes · ehpa", tab.document.title);
const idle = tab.timers.filter((t) => t.ms === 30 * 60_000).pop();
check("the idle sign-out is armed (30 minutes)", Boolean(idle), tab.timers.map((t) => t.ms).join(","));
// (12/07/2026) activity is shared between the open tabs of the site: this tab says "seen" when it is used (not more often than
// every 15 seconds), and the "seen" of another tab - the Main Dashboard page, say - starts this tab's 30 minutes anew
check("the hub opened the site's session channel (ehpa-session) and has said nothing on it yet", tab.channels.length === 1 && tab.channels[0].name === "ehpa-session" && tab.posted.length === 0, tab.channels.map((c) => c.name).join() + " " + tab.posted.join());
const armedBefore = tab.armed();
for (const f of tab.on.click || []) f({}); for (const f of tab.on.mousemove || []) f({}); for (const f of tab.on.keydown || []) f({});
check("someone uses the hub (a click, the mouse, a key in the same second): its 30 minutes start anew each time, and the other tabs are told \"seen\" once", tab.armed() === armedBefore + 3 && JSON.stringify(tab.posted) === JSON.stringify(["seen"]), tab.armed() - armedBefore + " " + tab.posted.join());
const armedThen = tab.armed();
tab.hear("seen"); tab.hear("something else");
check("\"seen\" from another tab of the site (the Main Dashboard in use) starts the hub's 30 minutes anew - any other word does nothing, and the hub does not answer it", tab.armed() === armedThen + 1 && tab.posted.length === 1, tab.armed() - armedThen + " " + tab.posted.join());
if (idle) { await idle.f(); await settle(); }
check("after the idle sign-out the tab title is the page's own again, and the page holds no name", tab.document.title === PAGE_TITLE && !tab.el("#main").innerHTML.includes(INVENTED), tab.document.title);
check("the idle sign-out told the other tabs \"out\"", JSON.stringify(tab.posted) === JSON.stringify(["seen", "out"]), tab.posted.join());
const armedOut = tab.armed();
tab.hear("seen"); for (const f of tab.on.click || []) f({});
check("signed out, the hub counts nothing: a \"seen\" from another tab and a click arm no timer and say nothing", tab.armed() === armedOut && tab.posted.length === 2, tab.armed() - armedOut + " " + tab.posted.join());
const tab2 = openBrowser("#ccm/note/pat1_2026-10"); await settle();
for (const f of tab2.el("#signout").on.click || []) await f();
await settle();
check("after Sign out (the button) on a CCM note the tab title is the page's own again", tab2.heading() === "" && tab2.document.title === PAGE_TITLE, tab2.document.title);
const tab3 = openBrowser("#home"); await settle();
check("a page with no patient data keeps its heading as the tab title (Practice applications · ehpa)", tab3.document.title === "Practice applications · ehpa", tab3.document.title);
// (12/07/2026) a copy of the hub the browser kept in its Back/Forward memory may show what belonged to a session that has ended
// since: put back, it is hidden at once and read anew (src/client/session.ts - the Main Dashboard page does the same)
for (const f of tab3.on.pageshow || []) f({ persisted: false });
const fresh = tab3.reloads.length === 0 && tab3.style.visibility === undefined;
for (const f of tab3.on.pageshow || []) f({ persisted: true });
check("the hub put back from the browser's Back/Forward memory is hidden and read anew (one reload); a page that was loaded the usual way is left alone", (tab3.on.pageshow || []).length === 1 && fresh && tab3.reloads.length === 1 && tab3.style.visibility === "hidden", fresh + " " + tab3.reloads.length + " " + JSON.stringify(tab3.style));

// the header buttons, exactly as /api/links serves them to the owner: each claude.ai page opens in a new tab - the Insurance Refresh
// Board's opens the board itself, where notes are posted and patients handed to Claude (the board's read-only page on this site stays in
// the Practice Database rail, #db/insurance_refresh). (12/07/2026) The first button is a page of this site, the Main Dashboard: it opens
// /dashboard in the same tab (no target: one tab, and the browser's Back returns to the hub. Opened in a second tab all the same,
// the two pages are ONE session: a sign-out in either ends both, and the idle limit counts the activity of both).
ANSWERS["/api/links"] = JSON.parse((await ask("GET", "/api/links", owner)).text);
const tab4 = openBrowser("#home"); await settle();
const linksHtml = tab4.el("#links").innerHTML;
const irb = (linksHtml.match(/<a [^>]*data-link="irb"[^>]*>/) || [""])[0];
check("the header's Insurance Refresh Board button opens the board on claude.ai (artifact NXKjnsha2dTyGHsiB4k6zg) in a new tab", /href="https:\/\/claude\.ai\/artifact\/NXKjnsha2dTyGHsiB4k6zg"/.test(irb) && /target="_blank"/.test(irb) && /rel="noopener noreferrer"/.test(irb) && !tab4.el("#links").hidden, irb || linksHtml.slice(0, 300));
const outside = linksHtml.match(/<a [^>]*target="_blank"[^>]*>/g) || [];
check("the four claude.ai header buttons each open their page in a new tab", ANSWERS["/api/links"].length === 5 && outside.length === 4 && outside.every((a) => /href="https:\/\/claude\.ai\/artifact\/[A-Za-z0-9]+"/.test(a) && /rel="noopener noreferrer"/.test(a)), linksHtml.slice(0, 300));
const dashBtn = (linksHtml.match(/<a [^>]*data-link="dash"[^>]*>[^<]*<\/a>/) || [""])[0];
check("the header's first button, Main Dashboard, opens /dashboard on this site in the same tab", linksHtml.startsWith(dashBtn) && /^<a class="btn" href="\/dashboard" title="[^"]+" data-link="dash">Main Dashboard<\/a>$/.test(dashBtn) && !/target=/.test(dashBtn), dashBtn || linksHtml.slice(0, 300));
// only a plain page of this site is drawn as a same-tab button: an address that could leave the site, or that is not a full https one, is not
ANSWERS["/api/links"] = ["//elsewhere.invalid/x", "/\\elsewhere.invalid", "/dashboard/../x", "/dashboard?next=//elsewhere.invalid", "javascript:void(0)", "/a b", "dashboard"].map((url, i) => ({ key: "k" + i, label: "L" + i, url, note: "" }));
const tab5 = openBrowser("#home"); await settle();
check("a header button whose address is neither a plain page of this site nor a full https address is not drawn at all", tab5.el("#links").innerHTML === "" && tab5.el("#links").hidden === true, tab5.el("#links").innerHTML.slice(0, 300));
// a CCM note whose answer arrives after Sign out is dropped: the name never comes back onto the signed-out page
const late = openBrowser("#ccm/note/pat1_2026-10", "/api/ccm/note/pat1_2026-10"); await settle();
for (const f of late.el("#signout").on.click || []) await f();
await settle(); late.release(); await settle();
check("a CCM note that answers after Sign out is not drawn (no name on the page, the page's own title)", !late.el("#main").innerHTML.includes(INVENTED) && late.document.title === PAGE_TITLE, late.el("#main").innerHTML.slice(0, 160) + " / " + late.document.title);
// ... and one that answers after the page was left is not drawn over the next page
const left = openBrowser("#ccm/note/pat1_2026-10", "/api/ccm/note/pat1_2026-10"); await settle();
left.ctx.location.hash = "#home"; for (const f of left.on.hashchange || []) f(); await settle();
left.release(); await settle();
check("a CCM note that answers after the page was left is not drawn over the next page", !left.el("#main").innerHTML.includes(INVENTED) && left.heading() === "Practice applications", left.heading());

// ---- 8. the Main Dashboard add-on (src/maindash.ts) ------------------------------------------------------------------------------------
// The shell is public and must hold nothing but the page file itself; the figures come only from /api/dash, behind the gate (parts 1-3
// and 6 above already asked it as every kind of caller and with a failing database). The numbers below are invented.
const dashPage = readFileSync(DASH_PAGE, "utf8"), dashSha = createHash("sha256").update(dashPage).digest("hex");
const shell = (await ask("GET", "/dashboard", null)).text;
const scriptTags = [...shell.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)];
const srcs = scriptTags.map((m) => (/^ src="([^"]*)"$/.exec(m[1]) || [])[1] || "(inline)");
const pageFiles = dashPublic.filter((p) => /page-[0-9]+\.js$/.test(p)).sort((a, b) => Number(a.match(/[0-9]+/)[0]) - Number(b.match(/[0-9]+/)[0]));
check("/dashboard carries no inline script: every <script> names a file of this site and holds nothing", scriptTags.length >= 3 && scriptTags.every((m) => m[2] === "") && srcs.every((u) => /^\/dashboard\/(shim|guard|page-[0-9]+)\.js$/.test(u)), srcs.join(", "));
check("/dashboard loads the site's script first, then the page's own script blocks in the page's order, then the site's guard - last", srcs.join(",") === ["/dashboard/shim.js", ...pageFiles, "/dashboard/guard.js"].join(","), srcs.join(", "));
check("/dashboard carries no inline event handler, frame, form, <base> or web-font address (what the site's policy would refuse or the site does not ship)",
  !/<[a-z][^>]*\son[a-z]+\s*=/i.test(shell) && !/<(iframe|frame|object|embed|base|form)\b/i.test(shell) && !/fonts\.(googleapis|gstatic)\.com/.test(shell) && !/javascript:/i.test(shell));
check('/dashboard: the server wrote the sign-in address and the idle limit on <html>, the two "/" carries', /<html[^>]* data-auth-url="https:\/\/auth\.invalid\/neondb\/auth" data-idle-minutes="30"[^>]*>/.test(shell) && /<html[^>]* data-auth-url="https:\/\/auth\.invalid\/neondb\/auth"[^>]* data-idle-minutes="30"/.test(home), (shell.match(/<html[^>]*>/) || [""])[0]);
check("/dashboard asks search engines to stay away (robots: noindex,nofollow)", (shell.match(/<meta name="robots"[^>]*>/g) || []).join("") === '<meta name="robots" content="noindex,nofollow">');
check("/dashboard is the page file itself (" + (process.env.DASH_PAGE ? "the one DASH_PAGE names" : "tools/db/main_dashboard_page.html") + "): its sha256 is written in the shell", shell.includes('<meta name="ehpa-page-sha" content="' + dashSha + '">'), dashSha.slice(0, 12));
let wordForWord = pageFiles.length > 0;
for (const p of pageFiles) { const js = (await ask("GET", p, null)).text; if (js.trim() === "" || !dashPage.includes(js)) wordForWord = false; }
check("every /dashboard/page-<n>.js is a script block of the page file, word for word (" + pageFiles.length + " block(s))", wordForWord);
const shimJs = await ask("GET", "/dashboard/shim.js", null);
check("/dashboard/shim.js is served as a script and asks only /api/dash for the figures", /^text\/javascript/.test(shimJs.headers.get("content-type") || "") && shimJs.text.includes('"/api/dash"') && !/\/api\/(pdb|ccm|upo|view|board|links)\b/.test(shimJs.text));
const guardJs = await ask("GET", "/dashboard/guard.js", null);
check("/dashboard/guard.js is served as a script: a small one that looks for the mark the site's script leaves on <html> and asks nothing of the network, of storage or of the session",
  /^text\/javascript/.test(guardJs.headers.get("content-type") || "") && guardJs.text.length > 300 && guardJs.text.length < 6000 && guardJs.text.includes("data-ehpa-shim") && shimJs.text.includes("data-ehpa-shim")
  && !/fetch\(|XMLHttpRequest|localStorage|sessionStorage|document\.cookie|\/api\/|BroadcastChannel/.test(guardJs.text), guardJs.text.length);
// /api/dash as the owner. Nothing stored yet (the state of the database today): the five collections, each null.
globalThis.__SELFTEST__.dash = [];
const none = await ask("GET", "/api/dash", owner), noneDoc = JSON.parse(none.text);
check("/api/dash with nothing stored yet: 200, the five collections each null, the page's sha256 and the time of reading", none.status === 200 && Object.keys(noneDoc.collections).join(",") === "status,series,lists,amd,cred" && Object.values(noneDoc.collections).every((v) => v === null) && noneDoc.page_sha === dashSha && !Number.isNaN(Date.parse(noneDoc.read_at)), none.text.slice(0, 200));
const asked = none.sql.filter((q) => !/^\s*insert into ops\.app_access_log/i.test(q.text));
check("/api/dash asks the database ONE question: a SELECT on raw.documents with the source and the five collections as parameters, nothing spliced into the text",
  asked.length === 1 && /^\s*select distinct on \(collection\) collection, doc_id, body\s+from raw\.documents\s+where source = \$1 and collection = any\(\$2::text\[\]\)\s+order by collection, \(case when jsonb_typeof\(body->'at'\) = 'string' then body->>'at' end\) desc nulls last, doc_id desc\s*$/.test(asked[0].text)
  && JSON.stringify(asked[0].params) === JSON.stringify(["main_dashboard", ["status", "series", "lists", "amd", "cred"]]) && !/main_dashboard/.test(asked[0].text), JSON.stringify(asked[0] || null).slice(0, 300));
// Documents stored: the first row of a collection is the one served (the query orders them newest first), a collection that is not one
// of the five is never served, and a collection with no row stays null.
globalThis.__SELFTEST__.dash = [
  { collection: "cred", doc_id: "20261207T1200Z", body: { at: "2026-12-07T12:00:00Z", open: 3, say: "an invented credentialing line" } },
  { collection: "status", doc_id: "20261207T1200Z", body: { at: "2026-12-07T12:00:00Z", squares: { pulled: { n: 41 } } } },
  { collection: "status", doc_id: "20261206T1200Z", body: { at: "2026-12-06T12:00:00Z", squares: { pulled: { n: 7 } } } },
  { collection: "elsewhere", doc_id: "20261207T1200Z", body: { at: "2026-12-07T12:00:00Z", open: 99 } },
  { doc_id: "20261207T1200Z", body: { open: 98 } },
];
const some = JSON.parse((await ask("GET", "/api/dash", owner)).text).collections;
check("/api/dash with documents stored: each collection's first (newest) row as { id, data }, null where there is none, nothing else",
  JSON.stringify(some) === JSON.stringify({ status: { id: "20261207T1200Z", data: { at: "2026-12-07T12:00:00Z", squares: { pulled: { n: 41 } } } }, series: null, lists: null, amd: null, cred: { id: "20261207T1200Z", data: { at: "2026-12-07T12:00:00Z", open: 3, say: "an invented credentialing line" } } }), JSON.stringify(some).slice(0, 300));
for (const [who, t] of [["no session", null], ["an email that is not allowed", stranger]]) {
  const r = await ask("GET", "/api/dash", t);
  check("/api/dash for " + who + ": refused, and not one stored figure in the answer", [401, 403].includes(r.status) && !/squares|"open"|20261207T1200Z/.test(r.text) && r.sql.every((q) => /neon_auth\."user"/.test(q.text)), r.status + " " + r.text.slice(0, 120));
}
// The documents have now been served to the owner. Every address the app answers WITHOUT a session is asked once more, with no
// session: none of them may hold anything of those documents (a copy of the last answer kept in a public script, say), and none
// may ask the database anything.
const TELLTALES = ["20261207T1200Z", "20261206T1200Z", "an invented credentialing line", INVENTED, "owner@invalid.test"];
const afterwards = [];
for (const p of PUBLIC) { const r = await ask("GET", p, null); if (r.status !== 200 || r.sql.length !== 0 || TELLTALES.some((t) => r.text.includes(t)) || /eyJ[A-Za-z0-9_-]{16,}\.eyJ/.test(r.text)) afterwards.push(p + " " + r.status + " " + TELLTALES.filter((t) => r.text.includes(t)).join("/")); }
check("after the documents were served to the owner, every public address (" + PUBLIC.length + ") asked again with no session answers 200 with no query, and none holds a document id, a word of the documents, an account's address or a token", afterwards.length === 0, afterwards.join(" | "));
globalThis.__SELFTEST__.dash = null;

// ---- 9. the landing page (12/10/2026): the hub sends a signed-in person on to the Main Dashboard ------------------------------------------
// The rule is the hub's own (src/client.ts, "the landing page"). The real browser code runs here against the stand-in document of
// part 7: who is signed in, what GET /api/me answers and when, and the address the tab was opened at are the test's to set, and
// every request, every try to send the browser somewhere and every try to store something is written down. (The same rule is held
// in a real browser, against the real Function and the real sign-in client, by scripts/test-maindash.mjs, part 3.)
ANSWERS["/api/links"] = [];
const meOf = (t) => t.asked.filter((r) => r.url === "/api/me"), went = (t) => JSON.stringify(t.navs), GONE = JSON.stringify(["replace /dashboard"]);
// the stand-in document as the server sent it: nothing of the hub drawn - no sign-in form, no application frame, no page, no header
// buttons, and (after the review) not a word in the page's status line
const drewNothing = (t) => SHELL_HIDDEN.every((sel) => t.el(sel).hidden === true) && t.el("#main").innerHTML === "" && t.el("#appbar").innerHTML === "" && t.el("#links").innerHTML === "" && t.el("#who").textContent === "" && t.el("#status").textContent === "" && t.document.title === PAGE_TITLE;
const drewApp = (t) => t.el("#app").hidden === false && t.el("#gate").hidden === true && t.el("#appbar").innerHTML !== "";
const drewGate = (t) => t.el("#gate").hidden === false && t.el("#app").hidden === true && t.el("#main").innerHTML === "";
const told = (t) => went(t) + " asked: " + t.asked.map((r) => r.url).join(",") + " app hidden: " + t.el("#app").hidden + " gate hidden: " + t.el("#gate").hidden + " status: " + t.el("#status").textContent;
check("the stand-in document starts as the page the server sends: the parts \"/\" hides at the start (" + SHELL_HIDDEN.join(", ") + ") are hidden there, each by the word hidden on its tag",
  SHELL_HIDDEN.every((sel) => new RegExp('<[a-z]+ [^>]*\\bid="' + sel.slice(1) + '"[^>]*\\shidden[\\s>]').test(home) || new RegExp('<[a-z]+ [^>]*\\shidden\\s[^>]*\\bid="' + sel.slice(1) + '"').test(home)), SHELL_HIDDEN.filter((sel) => !new RegExp('\\bid="' + sel.slice(1) + '"[^>]*\\shidden[\\s>]').test(home)).join());

// situation 1: the hub starts at the bare address with a session, and the gate lets the account in
const a1 = openBrowser(""); await settle();
check("the bare address \"/\" with a session, GET /api/me answers 200 with the account: the hub replaces itself with \"/dashboard\" - location.replace, once, and no other move",
  went(a1) === GONE && a1.reloads.length === 0, told(a1));
check("... it asked the site ONE thing before that: GET /api/me, the way every /api request is asked - the session token in the Authorization header, not in the address, and no-store",
  a1.asked.length === 1 && a1.asked[0].url === "/api/me" && a1.asked[0].authorization === "Bearer stand-in" && a1.asked[0].cache === "no-store", JSON.stringify(a1.asked));
check("... and it drew nothing of its own (the page is as the server sent it: no sign-in form, no application frame, no home page, not a word in its status line, the page's own title), armed no idle timer, said nothing to the other tabs, and stored nothing - no cookie, nothing in the browser's storage",
  drewNothing(a1) && a1.armed() === 0 && a1.posted.length === 0 && a1.stored.length === 0, told(a1) + " timers: " + a1.timers.map((t) => t.ms).join() + " stored: " + a1.stored.join());
const wait8 = a1.timers.filter((t) => t.ms === 8000);
for (const t of wait8) t.f(); await settle();
check("... the 8 seconds it would have waited were put away when the answer came (one timer of 8000 ms, cleared) - and if that timer ran all the same, nothing more would happen", wait8.length === 1 && wait8[0].cleared === true && went(a1) === GONE && drewNothing(a1), wait8.length + " " + told(a1));

// any part after the bare address: the hub stays, draws what it always drew there, and does not ask /api/me
for (const [hash, search, what] of [["#home", "", "where the Main Dashboard's Applications link arrives"], ["#db/overview", "", "a deep link into an application"], ["#ccm/note/pat1_2026-10", "", "a deep link to one page"],
  ["", "?from=dashboard", "where the Main Dashboard's notices lead"], ["#home", "?from=dashboard", "both parts"], ["", "?", "a lone \"?\" counts as a part"], ["#", "", "a lone \"#\" counts as a part"], ["", "?anything=else", "any \"?...\" part"]]) {
  const t = openBrowser(hash, "", { search }); await settle();
  check("with a session, \"/" + search + hash + "\" (" + what + ") stays on the hub: the hub is drawn there, GET /api/me is not asked, the browser is sent nowhere",
    went(t) === "[]" && meOf(t).length === 0 && drewApp(t) && t.armed() >= 1, told(t));
}

// the gate does not let the account in, or says nothing that can be read: the hub stays and shows what it has always shown
for (const [answer, what] of [[401, "answers 401 (no valid session at the site)"], [403, "answers 403 (an account that is not allowed, or not confirmed)"], [500, "answers 500 (the sign-in check failed)"], [503, "answers 503 (sign-in is not set up on this branch)"], [404, "answers 404"], ["down", "gets no answer at all (the request fails)"],
  ["garbled", "answers 200 with something that is not the account (not JSON)"], [{}, "answers 200 with no account in it"], [{ id: "u-owner", email: "" }, "answers 200 with an empty address"], [{ id: "u-owner", email: 7 }, "answers 200 with an address that is not text"], [null, "answers 200 with nothing"]]) {
  const t = openBrowser("", "", { me: [answer] }); await settle();
  check("the bare address with a session, and GET /api/me " + what + ": the hub stays - one request to /api/me, the browser sent nowhere, the application frame drawn as always", went(t) === "[]" && meOf(t).length === 1 && drewApp(t), told(t));
}

// an answer slower than 8 seconds: the hub is drawn as always, and the late answer moves nothing
const slow = openBrowser("", "", { me: [["held", OWNER_ME]] }); await settle();
const slowWait = slow.timers.filter((t) => t.ms === 8000);
check("GET /api/me has not answered yet: the hub waits - it has drawn nothing, gone nowhere, and holds ONE timer of 8 seconds", went(slow) === "[]" && drewNothing(slow) && meOf(slow).length === 1 && slowWait.length === 1 && !slowWait[0].cleared, told(slow) + " timers: " + slow.timers.map((t) => t.ms).join());
for (const t of slowWait) t.f(); await settle();
check("... the 8 seconds pass without an answer: the hub is drawn as always (signed in, its home page), at the bare address", went(slow) === "[]" && drewApp(slow) && slow.heading() === "Practice applications", told(slow) + " heading: " + slow.heading());
slow.release(); await settle();
check("... and the answer that comes after that (200, with the account) moves nothing: the hub stays as it is, /api/me was asked once", went(slow) === "[]" && drewApp(slow) && meOf(slow).length === 1, told(slow));

// nobody is signed in: the sign-in page, as always
const out1 = openBrowser("", "", { session: false }); await settle();
check("the bare address with NO session: the hub shows its sign-in page and asks the site nothing (GET /api/me is for a signed-in browser only)", went(out1) === "[]" && drewGate(out1) && out1.asked.length === 0, told(out1));

// situation 2: a person has just signed in or signed up with the form on the page
await out1.submit(); await settle();
check("... a sign-in with the page's form at \"/\": the gate lets the account in (GET /api/me once, with the token, 200) and the hub replaces itself with \"/dashboard\" - without having drawn its application frame or its home page, with nothing in its status line after \"Signing in…\", and having stored nothing (no cookie, nothing in the browser's storage)",
  went(out1) === GONE && meOf(out1).length === 1 && meOf(out1)[0].authorization === "Bearer stand-in" && out1.asked.length === 1 && out1.el("#app").hidden === true && out1.el("#main").innerHTML === "" && out1.el("#appbar").innerHTML === "" && out1.el("#status").textContent === "Signing in…" && out1.armed() === 0 && out1.stored.length === 0, told(out1) + " stored: " + out1.stored.join());
const out2 = openBrowser("", "", { session: false, search: "?from=dashboard" }); await settle();
await out2.submit(); await settle();
check("a sign-in with the form at \"/?from=dashboard\" (a person who came from a notice of the Main Dashboard): a \"?...\" part is allowed here - the hub goes on to \"/dashboard\", and stores nothing", went(out2) === GONE && meOf(out2).length === 1 && out2.el("#app").hidden === true && out2.stored.length === 0, told(out2) + " stored: " + out2.stored.join());
const out3 = openBrowser("#db/overview", "", { session: false }); await settle();
await out3.submit(); await settle();
check("a sign-in with the form at \"/#db/overview\" (a deep link): the hub stays and draws that page - GET /api/me is not asked, the browser is sent nowhere", went(out3) === "[]" && meOf(out3).length === 0 && drewApp(out3), told(out3));
const out4 = openBrowser("", "", { session: false, me: [403] }); await settle();
await out4.submit(); await settle();
check("a sign-in with the form at \"/\" by an account the gate refuses (403): the hub stays and shows what it always showed such an account - one request to /api/me, the browser sent nowhere", went(out4) === "[]" && meOf(out4).length === 1 && drewApp(out4), told(out4));
const out5 = openBrowser("", "", { session: false }); await settle();
await out5.submit("#form-signup"); await settle();
check("the page's other form (Create account) at \"/\": the same rule - once GET /api/me answers 200 the hub goes on to \"/dashboard\"", went(out5) === GONE && meOf(out5).length === 1 && out5.el("#app").hidden === true, told(out5));

// (after the review) the 8 seconds count after the form as well
const slowForm = openBrowser("", "", { session: false, me: [["held", OWNER_ME]] }); await settle();
const sendingSlow = slowForm.submit(); await settle();
const formWait = slowForm.timers.filter((t) => t.ms === 8000);
const formWaits = went(slowForm) === "[]" && slowForm.el("#app").hidden === true && slowForm.el("#main").innerHTML === "" && meOf(slowForm).length === 1 && formWait.length === 1 && !formWait[0].cleared;
// (The form's handler is not waited for by name: were the 8 seconds not counted here, it would never end, and this test with
// it. "formDone" says whether it ended, and the check says the rest in words.)
let formDone = false; sendingSlow.then(() => { formDone = true; }, () => {});
for (const t of formWait) t.f(); await settle(); await settle();
check("a sign-in with the form at \"/\", and GET /api/me does not answer: the hub waits with ONE timer of 8 seconds, having drawn nothing - and when the 8 seconds have passed it is drawn as always (signed in, its home page) and the browser is sent nowhere",
  formWaits && formDone && went(slowForm) === "[]" && drewApp(slowForm) && slowForm.heading() === "Practice applications", formWaits + " " + formDone + " " + told(slowForm) + " timers: " + slowForm.timers.map((t) => t.ms).join());
slowForm.release(); await settle();
check("... and the answer that comes after that (200, with the account) moves nothing here either: the hub stays as it is, /api/me was asked once", went(slowForm) === "[]" && drewApp(slowForm) && meOf(slowForm).length === 1, told(slowForm));

// a sign-out, then a new sign-in
const reSigned = openBrowser("", "", { search: "?from=dashboard" }); await settle();
const hadApp = drewApp(reSigned) && went(reSigned) === "[]";
for (const f of reSigned.el("#signout").on.click || []) await f();
await settle();
const wasOut = drewGate(reSigned) && went(reSigned) === "[]";
await reSigned.submit(); await settle();
check("a sign-out followed by a new sign-in: the hub (opened as \"/?from=dashboard\", so it stayed) is signed out with its own button, shows its sign-in page, and the new sign-in with the form goes on to \"/dashboard\"",
  hadApp && wasOut && went(reSigned) === GONE && meOf(reSigned).length === 1 && JSON.stringify(reSigned.posted) === JSON.stringify(["out"]), hadApp + " " + wasOut + " " + told(reSigned) + " said: " + reSigned.posted.join());

// the address changes while the answer is on its way: a person presses the page's own home link ("#home")
const moved = openBrowser("", "", { me: [["held", OWNER_ME]] }); await settle();
moved.ctx.location.hash = "#home"; for (const f of moved.on.hashchange || []) f(); await settle();
moved.release(); await settle();
check("the address gets a \"#...\" part while GET /api/me is on its way (the person pressed the page's home link): the answer, 200, moves nothing - the hub stays and draws the page of the new address",
  went(moved) === "[]" && drewApp(moved) && moved.heading() === "Practice applications", told(moved) + " heading: " + moved.heading());
const moved2 = openBrowser("", "", { session: false, me: [["held", OWNER_ME]] }); await settle();
const sending = moved2.submit(); await settle();
moved2.ctx.location.hash = "#learn"; for (const f of moved2.on.hashchange || []) f(); await settle();
moved2.release(); await settle(); await sending; await settle();
check("... the same after the form: the address got a \"#...\" part before the answer came, so the hub stays", went(moved2) === "[]" && drewApp(moved2), told(moved2));
// two sign-ins on their way at once (the form sent twice): the first is refused and the hub is drawn; the second one's answer, 200, must not take a drawn page away
const twice = openBrowser("", "", { session: false, me: [403, ["held", OWNER_ME]] }); await settle();
const first = twice.submit(), second = twice.submit(); await settle();
const drawnFirst = drewApp(twice) && went(twice) === "[]";
twice.release(); await settle(); await first; await second; await settle();
check("the form sent twice: the first answer of /api/me is a refusal and the hub is drawn; the second answer, 200, comes later - the hub does NOT leave a page it has already drawn (the browser is sent nowhere)",
  drawnFirst && went(twice) === "[]" && meOf(twice).length === 2 && drewApp(twice), drawnFirst + " " + told(twice));

// (after the review) a sign-out that was never confirmed comes FIRST: the flag is looked at, and the sign-out finished, before the
// session is read and before the landing rule asks the site anything
const FLAG = "ehpa-signout-pending", NOT_CONFIRMED = "The last sign-out could not be confirmed with the sign-in service, so this page stays signed out. Check the connection and reload.";
const flagged = openBrowser("", "", { stored: { [FLAG]: "1" }, signOut: "refused" }); await settle();
check("the flag of a sign-out that was never confirmed is in the browser's storage when the hub starts at the bare address, the browser still holds the session, and the sign-in service still refuses the sign-out: the hub stays signed out - its sign-in page, with \"The last sign-out could not be confirmed ...\" - asks the site nothing (no GET /api/me), sends the browser nowhere, and leaves the flag for the next try",
  went(flagged) === "[]" && drewGate(flagged) && flagged.asked.length === 0 && flagged.el("#status").textContent === NOT_CONFIRMED && flagged.flag() === "1" && flagged.removed.length === 0, told(flagged) + " flag: " + flagged.flag());
await flagged.submit(); await settle();
check("... and while it cannot be confirmed, a sign-in with the form does not start either: the page says the sign-in service cannot be reached, asks the site nothing and goes nowhere",
  went(flagged) === "[]" && drewGate(flagged) && flagged.asked.length === 0 && /sign-in service cannot be reached/.test(flagged.el("#status").textContent) && flagged.flag() === "1", told(flagged) + " flag: " + flagged.flag());
const flagged2 = openBrowser("", "", { stored: { [FLAG]: "1" } }); await settle();
check("the same start when the service confirms the sign-out now: it is finished first (the flag is taken away), the session is over, and the hub shows its sign-in page - GET /api/me is not asked and the browser is sent nowhere, although the address is bare and the browser HELD a session",
  went(flagged2) === "[]" && drewGate(flagged2) && flagged2.asked.length === 0 && flagged2.flag() === null && JSON.stringify(flagged2.removed) === JSON.stringify(["localStorage " + FLAG]), told(flagged2) + " flag: " + flagged2.flag() + " removed: " + flagged2.removed.join());
await flagged2.submit(); await settle();
check("... and a sign-in with the form after that goes on to \"/dashboard\" as always", went(flagged2) === GONE && meOf(flagged2).length === 1, told(flagged2));

// (after the review) a sign-out in ANOTHER tab while this one is still starting. It has drawn nothing yet, so its application frame
// is hidden - and until now the word "out" was dropped then: when the wait ended in "stay" the hub came up signed in. The hub looks
// at the two signs (the word, the flag) when it STAYS. When the gate's answer is 200 it leaves as the rule says, and the Main
// Dashboard's own script finds the session gone, or the flag (scripts/test-maindash.mjs sees that in a real browser).
const ELSEWHERE = "Signed out in another tab.";
const signedOutPage = (t) => went(t) === "[]" && drewGate(t) && t.el("#status").textContent === ELSEWHERE && t.el("#who").textContent === "" && t.el("#links").hidden === true && t.armed() === 0;
{ const t = openBrowser("", "", { me: [["held", 500]] }); await settle();
  t.hear("out"); await settle();
  const stillWaits = drewNothing(t) && went(t) === "[]";
  t.release(); await settle();
  check("another tab signs out while the hub waits for GET /api/me at the bare address, and then the answer is an error (500) - which leaves the hub staying: it stays signed OUT. It does not show the account; it shows its sign-in page and says \"Signed out in another tab.\", as a tab does that was already drawn",
    stillWaits && signedOutPage(t) && meOf(t).length === 1, stillWaits + " " + told(t)); }
{ const t = openBrowser("", "", { me: [["held", OWNER_ME]] }); await settle();
  t.hear("out"); for (const x of t.timers.filter((x) => x.ms === 8000)) x.f(); await settle();
  const atEight = signedOutPage(t);
  t.release(); await settle();
  check("... and when no answer comes within the 8 seconds: signed out, not the home page - and the late answer changes nothing", atEight && signedOutPage(t), atEight + " " + told(t)); }
{ const t = openBrowser("", "", { me: [["held", OWNER_ME]] }); await settle();
  t.hear("out"); t.release(); await settle();
  check("... but when the answer is 200 the rule holds: the hub goes on to \"/dashboard\", having drawn nothing and shown no account (the Main Dashboard's own script then finds the session gone and shows its notice)",
    went(t) === GONE && drewNothing(t) && meOf(t).length === 1, told(t)); }
{ const t = openBrowser("#home"); t.hear("out"); await settle();   // the word comes while the session is still being read
  check("another tab signs out while the hub is still reading the session (at \"/#home\", where nothing is asked of the gate): signed out as well - the account is not shown", signedOutPage(t) && t.asked.length === 0, told(t)); }
{ const t = openBrowser("", "", { me: [["held", 500], OWNER_ME] }); await settle();
  t.otherTab(true); t.release(); await settle();   // the other tab's sign-out is not confirmed yet: its flag is in the browser's storage (the word "out" is left out here)
  const stays = signedOutPage(t) && t.flag() === "1" && t.removed.length === 0 && t.stored.length === 0;
  check("the flag of a sign-out that began in another tab is in the browser's storage when the wait ends in staying (the answer is 500): the hub stays signed out by that sign alone - and it does NOT take the flag away (that sign-out is the other tab's to finish, or the next load's, or the next sign-in's)",
    stays, told(t) + " flag: " + t.flag() + " removed: " + t.removed.join() + " stored: " + t.stored.join());
  await t.submit(); await settle();
  check("... from there a sign-in with the form works: the sign-out is finished first (the flag goes), then the hub goes on to \"/dashboard\"", stays && went(t) === GONE && t.flag() === null && meOf(t).length === 2, told(t) + " flag: " + t.flag()); }
{ const t = openBrowser("", "", { me: [["held", OWNER_ME]] }); await settle();
  t.otherTab(true); t.release(); await settle();
  check("... and with that flag in the storage when the answer is 200: the hub goes on to \"/dashboard\" and leaves the flag alone - the Main Dashboard looks at it first of all",
    went(t) === GONE && drewNothing(t) && t.flag() === "1" && t.removed.length === 0 && t.stored.length === 0, told(t) + " flag: " + t.flag() + " removed: " + t.removed.join() + " stored: " + t.stored.join()); }
{ const t = openBrowser("", "", { session: false, me: [["held", 500]] }); await settle();
  const sending = t.submit(); await settle();
  t.hear("out"); t.release(); await settle(); await sending; await settle();
  check("after the form, too: another tab signs out while the hub waits for GET /api/me, and the answer (500) leaves the hub staying - it stays signed OUT: no account, \"Signed out in another tab.\"", signedOutPage(t) && meOf(t).length === 1, told(t)); }
{ const t = openBrowser("", "", { session: false, me: [["held", OWNER_ME]] }); await settle();
  const sending = t.submit(); await settle();
  t.hear("out"); t.release(); await settle(); await sending; await settle();
  check("... and when that answer is 200 the rule holds after the form as well: the hub goes on to \"/dashboard\", without its application frame", went(t) === GONE && t.el("#app").hidden === true && t.el("#main").innerHTML === "" && meOf(t).length === 1, told(t)); }
{ const t = openBrowser("#db/overview", "", { session: false }); await settle();
  t.hear("out"); await settle();   // the hub shows its sign-in page: the word has nothing to clear
  await t.submit(); await settle();
  check("an \"out\" that came BEFORE a person signed in with the form (the hub was showing its sign-in page) does not stand in the way of that sign-in: at \"/#db/overview\", where the hub stays, the account's page is drawn",
    went(t) === "[]" && drewApp(t) && t.el("#status").textContent !== ELSEWHERE, told(t)); }
{ const t = openBrowser("#db/overview"); await settle();
  const before = drewApp(t);
  t.hear("out"); await settle();
  check("a hub that IS drawn hears \"out\" as it always did: the page is cleared and says \"Signed out in another tab.\"", before && drewGate(t) && t.el("#status").textContent === ELSEWHERE && went(t) === "[]", before + " " + told(t)); }

// (after the review) where Google sign-in is told to come back: the BARE address, whatever address the button was pressed at
for (const [hash, search] of [["", ""], ["", "?from=dashboard"], ["#db/overview", ""], ["#home", "?from=dashboard"]]) {
  const t = openBrowser(hash, "", { session: false, search }); await settle();
  await t.press("#google"); await settle();
  check("\"Continue with Google\" pressed at \"/" + search + hash + "\": the sign-in service is asked for Google and told to come back to the bare address of the site, \"http://app.invalid/\" - nothing of the address the button was pressed at is carried along; the hub itself sends the browser nowhere and asks the site nothing",
    t.social.length === 1 && t.social[0].provider === "google" && t.social[0].callbackURL === "http://app.invalid/" && Object.keys(t.social[0]).sort().join() === "callbackURL,provider" && went(t) === "[]" && t.asked.length === 0, JSON.stringify(t.social) + " " + told(t));
}

// (after the review) the header buttons after a bad moment of the site: the notices of the Main Dashboard name the Main Dashboard
// button "at the top of the home page" as the way back when the home page stayed
ANSWERS["/api/links"] = [{ key: "dash", label: "Main Dashboard", url: "/dashboard", note: "an invented note" }];
const shaky = openBrowser("", "", { session: false, search: "?from=dashboard", me: [500], fail: { "/api/links": 1 } }); await settle();
await shaky.submit(); await settle();
const noButtons = drewApp(shaky) && went(shaky) === "[]" && shaky.el("#links").hidden === true && shaky.el("#links").innerHTML === "" && shaky.asked.filter((r) => r.url === "/api/links").length === 1;
await shaky.press("#refresh"); await settle();
check("a sign-in with the form while the site has a bad moment (GET /api/me answers 500, and so does the one request for the header buttons): the hub stays, without its header buttons - and its Refresh asks for them again, so the Main Dashboard button is there: a link to /dashboard in the same tab",
  noButtons && shaky.el("#links").hidden === false && /^<a class="btn" href="\/dashboard" title="an invented note" data-link="dash">Main Dashboard<\/a>$/.test(shaky.el("#links").innerHTML) && shaky.asked.filter((r) => r.url === "/api/links").length === 2 && went(shaky) === "[]",
  noButtons + " " + shaky.el("#links").innerHTML + " " + told(shaky));
const buttonsThen = shaky.el("#links").innerHTML;
shaky.failNext("/api/links"); await shaky.press("#refresh"); await settle();
check("... and a Refresh whose request for the header buttons fails takes nothing away: the buttons that are there stay (the request was made - the third - and answered 500)",
  buttonsThen !== "" && shaky.el("#links").innerHTML === buttonsThen && shaky.el("#links").hidden === false && shaky.asked.filter((r) => r.url === "/api/links").length === 3, shaky.el("#links").innerHTML + " hidden: " + shaky.el("#links").hidden + " " + told(shaky));
ANSWERS["/api/links"] = [];

// the sources: exactly these two moves, to one fixed address - and no other way to send the browser anywhere
const codeOf = (rel) => readFileSync(resolve(root, rel), "utf8").split("\n").map((l) => l.replace(/^\s*\/\/.*$/, "").replace(/\s\/\/ .*$/, "")).join("\n");   // the comments taken out
const hubCode = codeOf("src/client.ts"), browserFiles = ["src/client.ts", ...readdirSync(resolve(root, "src/client")).filter((f) => f.endsWith(".ts")).sort().map((f) => "src/client/" + f)];
const moves = browserFiles.flatMap((f) => [...codeOf(f).matchAll(/\blocation\s*\.\s*(replace|assign|reload)\s*\(([^)]*)\)|\blocation(?:\s*\.\s*href)?\s*=(?!=)[^;\n]*|\bwindow\s*\.\s*open\s*\(|\bhistory\s*\.\s*(?:pushState|replaceState|back|forward|go)\s*\(/g)].map((m) => f + ": " + m[0].trim()));
check("the site's own browser scripts (" + browserFiles.length + " files) send the browser somewhere in exactly three places: the hub's two moves to the landing page - location.replace(LANDING), at start-up and after the form - and the one reload of a page the browser kept (session.ts). No location.assign, no \"location.href = ...\", no window.open, no history call",
  JSON.stringify(moves) === JSON.stringify(["src/client.ts: location.replace(LANDING)", "src/client.ts: location.replace(LANDING)", "src/client/session.ts: location.reload()"]), moves.join(" | "));
check("the landing address is ONE fixed text, \"/dashboard\", and the wait is 8 seconds: nothing read from the address, from storage or from an answer decides where the browser goes",
  /\bconst LANDING = "\/dashboard";/.test(hubCode) && (hubCode.match(/\bLANDING\b/g) || []).length === 3 && /\bconst LANDING_MS = 8_000;/.test(hubCode) && !/location\.(search|hash|href)[^;\n]*LANDING|LANDING[^;\n]*location\./.test(hubCode), (hubCode.match(/.*\bLANDING\b.*/g) || []).join(" | ").slice(0, 400));
const shimCode = codeOf("src/client/dashshim.ts"), noticeCode = codeOf("src/client/dashnotice.ts");
check("the Main Dashboard's script names its two ways to the hub as fixed texts: \"/?from=dashboard\" for the link of its notices (a \"?...\" part, so the hub stays) and \"/#home\" for the Applications link (a \"#...\" part, so the hub stays); the did-not-load notice keeps \"/dashboard\" and names its second link, Applications, as the fixed text \"/#home\" too - the only three addresses in the notices' file",
  /\bconst HUB = "\/\?from=dashboard";/.test(shimCode) && /href: HUB,/.test(shimCode) && /APPS\.setAttribute\("href", "\/#home"\);/.test(shimCode) && !/href: "\/"/.test(shimCode) && /href: "\/dashboard",/.test(noticeCode)
  && /also: \{ lead: "[^"]+", link: "Applications", href: "\/#home" \},/.test(noticeCode) && JSON.stringify((noticeCode.match(/href: "[^"]*"/g) || []).sort()) === JSON.stringify(['href: "/#home"', 'href: "/dashboard"']), (noticeCode.match(/href: [^,}]*/g) || []).join(" | "));
// the README says the same in plain words. (After the review) Not only that the section is there and names the addresses: each
// sentence that carries the rule is held by its own words, so a README that says otherwise - the notices' link "goes to `/`",
// say - fails here.
const readme = readFileSync(resolve(root, "README.md"), "utf8"), landingAt = readme.indexOf("\n## The landing page\n"), landingText = landingAt < 0 ? "" : readme.slice(landingAt, readme.indexOf("\n## ", landingAt + 5) < 0 ? undefined : readme.indexOf("\n## ", landingAt + 5));
const landingFlat = landingText.replace(/\s+/g, " ");
const README_SAYS = [
  ["situation one: the bare address only", /the address is exactly `https:\/\/app\.ehpa\.dev\/` - no `\?\.\.\.` part and no `#\.\.\.` part/],
  ["situation two: after the form, at an address with no \"#...\" part", /signed in or created an account with the form on the page, and the address has no `#\.\.\.` part \(a `\?\.\.\.` part is allowed here\)/],
  ["only a 200 with the account", /`GET \/api\/me`.{0,200}goes on only when the answer is 200 with the account in it/],
  ["it leaves with location.replace", /It goes with `location\.replace`/],
  ["Google sign-in ends on the Main Dashboard from any address", /Signing in with Google always ends on the Main Dashboard\*\* - from whatever address the button was pressed, also from one with a `#\.\.\.` part/],
  ["an address with a \"#...\" part stays", /An address with a `#\.\.\.` part opens what it names/],
  ["an address with a \"?...\" part stays at start-up", /At start-up an address with a `\?\.\.\.` part stays too/],
  ["the 8 seconds", /has not answered within 8 seconds .{0,90}the home page is drawn, and an answer that comes later moves nothing/],
  ["a sign-out in another tab while the page waits", /a home page that stays, after another tab signed out while it was still starting or waiting for that answer, stays signed OUT and says "Signed out in another tab\."/],
  ["the Applications button", /\*\*Applications\*\*, after Refresh\. It opens `\/#home` in the same tab/],
  ["the did-not-load notice and its two links", /keeps its link to `\/dashboard` \("Open the Main Dashboard again"\) and carries a second link, \*\*Applications\*\*, to `\/#home`/],
  ["the notices' link", /That link goes to `\/\?from=dashboard`, and with a `\?\.\.\.` part the home page does not move when it starts/],
  ["why the two pages cannot hand a person back and forth", /Why the two pages cannot hand a person back and forth\.\*\* Three things together\. The Main Dashboard's script never sends the browser anywhere by itself/],
  ["nothing is kept", /The rule stores nothing - no cookie, nothing in the browser's storage - and no token is ever part of an address/],
  ["the three fixed addresses", /The three addresses it uses \(`\/dashboard`, `\/#home`, `\/\?from=dashboard`\) are fixed texts/],
];
const unsaid = README_SAYS.filter(([, words]) => !words.test(landingFlat)).map(([what]) => what);
check("README.md, section \"The landing page\", says the rule in so many words - " + README_SAYS.length + " sentences, each held by its own wording (" + README_SAYS.map(([what]) => what).join("; ") + "), so a README that states the rule otherwise fails here",
  landingAt >= 0 && unsaid.length === 0, landingAt < 0 ? "no such section" : "not said, or said otherwise: " + unsaid.join(" | "));
// (after the review) the sign-in page says what one sign-in opens - and the page a signed-in person is sent on to was not on its list
const gateList = ((home.match(/<section id="gate"[^>]*>[\s\S]*?<ul>([\s\S]*?)<\/ul>/) || ["", ""])[1].match(/<li>[\s\S]*?<\/li>/g) || []).map((x) => x.replace(/<[^>]+>/g, "").trim());
check("the sign-in page's list of what one sign-in opens names the ehpa Main Dashboard - first, as it is the page a signed-in person is sent on to - and the hub's five applications after it",
  gateList.length === 6 && gateList[0] === "ehpa Main Dashboard" && gateList[1] === "Universal Practice Optimization" && gateList[5] === "Learn", gateList.join(" | "));

// ---- every answer looked at above, under every kind of caller --------------------------------------------------------------------------
check("every answer of the app looked at in this test (" + Object.entries(ASKED).map(([k, v]) => v + " with " + k).join(", ") + ") carried the site's whole Content-Security-Policy - compared word for word - and no-store, nosniff, no-referrer",
  UNGUARDED.length === 0 && [200, 401, 403, 404, 500].every((k) => ASKED[k] > 0), UNGUARDED.slice(0, 6).join(" | "));

console.log(`\nehpadb selftest: ${RAN} checks, ${FAILS.length} failed`);
process.exit(FAILS.length ? 1 : 0);
