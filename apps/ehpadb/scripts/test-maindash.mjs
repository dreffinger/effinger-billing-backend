// PLAIN ENGLISH (offline test of the Main Dashboard add-on, 12/07/2026): /dashboard, its scripts and /api/dash - and, since
// 12/10/2026, of the landing page: the hub ("/") sending a signed-in person on to /dashboard, and the way back. Three parts, all on
// this computer, all with invented numbers (scripts/maindash-fixture.mjs):
//   1. THE BUNDLER (scripts/bundle-dashboard.mjs) on the real page - tools/db/main_dashboard_page.html, or the copy --page names:
//      the page is accepted; what comes out is the page itself (every script block word for word, the html unchanged but for the
//      script tags, the Google Fonts tags and the site's own additions: its script first, its guard last); what anyone can read
//      without a session holds no claude.ai address, no e-mail address and no dollar figure. Then every refusal is proven by a
//      spoiled copy - a small fixture page and the real page are each given the forbidden thing, and the bundler must name it in
//      one sentence - and what a page MAY do is proven accepted. The build order: scripts/bundle-function.mjs stops with one
//      sentence, before it builds anything, when the generated page bundle is missing, not whole, or was made from another
//      version of the page; a Function built with an empty page bundle all the same answers /dashboard with 503 and one
//      sentence - since the review of 12/10/2026 on a small page with ONE link, to the hub's home page ("/#home"). The
//      bundler's list of the site's names (SITE_KEYS) is held name for name. And this test's own switch (--need-browser,
//      below) is tried on this very file.
//   2. THE SITE'S SCRIPTS for the page (src/client/dashshim.ts and src/client/dashguard.ts, the shipped builds) against a
//      stand-in browser, a stand-in fetch and a clock the test moves by hand: what an answer offers the page (the list OFFER of
//      the bundler, each way of reading it) and a page that fails while it draws one; subscribe, Refresh, cancel, 401, 403, 500,
//      the network down, no answer, the timers (5 minutes, retries, the hidden tab); every way the page must END - no session, an
//      expired one, the idle limit, a sign-out in another tab, a sign-out that was never confirmed, an account that is not
//      allowed, a file of the page that did not arrive - with every subscription told "empty", the page's own timers stopped for
//      good, and nothing ever put in an address, in storage or in a log; activity shared between the tabs of the site ("seen" on
//      the session channel); and the guard: silent when the site's script ran, the notice when it did not. Since 12/10/2026 also
//      the one link the script adds to the page's header - Applications, to "/#home": when it gets in (the moment the controls
//      row has been read), where (the last item, after Refresh; a page without that row or without a header still gets it),
//      what is on it, that it needs no data, and that it goes away for good when the page ends - and where the link of every
//      notice goes ("/?from=dashboard"; only "The page did not load completely" keeps /dashboard) and what its last line says.
//      After the review: "The page did not load completely" has a SECOND link, Applications, to "/#home" - from the site's
//      script and from the guard alike - and no other notice has one.
//   3. A REAL BROWSER (Playwright's Chromium, when this computer has it; otherwise one clear SKIPPED line and parts 1 and 2 decide
//      - unless --need-browser was given: then it is a FAILURE) against the real Function, served on 127.0.0.1 with stand-ins for
//      Postgres, for the sign-in service (a second small server on 127.0.0.1 that the real Neon Auth client talks to) and for its
//      key set, and session tokens signed here:
//        - /dashboard opens under the site's whole policy (compared word for word) with no violation and a calm console; the nine
//          squares and the other blocks show the fixture's numbers IN VIEW and nothing lies over a square; no link but the https
//          addresses in the documents; Refresh asks /api/dash again and draws the newer report;
//        - a session that ends takes the figures off the page; a database with nothing loaded draws the page's own "Nothing has
//          been reported here yet"; a failing query draws its error line, and the next good answer brings the figures back; an
//          account that is not allowed is turned away; a sign-out that was never confirmed keeps the page signed out, and two
//          minutes later the console is still calm;
//        - with no session /api is never asked and the sign-in notice shows; its link ("/?from=dashboard") leads to the hub's
//          sign-in form; signed in there, the hub goes on to this page by itself; the page's Applications link opens the hub's
//          home page in the same tab, where the hub stays; the hub's Main Dashboard button opens this page again and the
//          browser's Back returns to the hub; the notice's link followed WITH a session reaches the hub and stays there (the two
//          pages do not hand a person back and forth), and a sign-out followed by a new sign-in there ends on this page; Sign
//          out in the hub's tab ends this page in another tab; the idle limit (the site's own 30 minutes, with the browser's clock
//          moved by hand): the page ALONE in the browser signs out by itself - not at 29 minutes, at 31, and with the clock held
//          at the moment of the end nothing it drew is on screen - and two tabs share their activity, so both are signed out
//          only when neither was used;
//        - one file of the page does not arrive (each in turn): "The page did not load completely" and a link that works;
//          (after the review) while the file stays away the bare address leads to that notice again, and the notice's second
//          link, Applications, is the way out - one click to the hub's home page and its Sign out button, where the hub stays;
//        - at 1440x900 and 1280x720, WITHOUT the page's web fonts (the site ships none, so they are hidden from the test browser
//          too; if they cannot be hidden that is said in a SKIPPED line), in EVERY layout and window the page offers: no block
//          lies over another, no text is cut or lies over other text, no chart label leaves its chart, the page does not scroll
//          sideways, and the only whole lines the page leaves out are the ones written down (LEAVES_OUT in the fixture). With
//          --fonts the page is drawn a second time in its own fonts, and a line that only the fallback fonts lose must be on the
//          second written list (FONT_LOSSES);
//        - the Applications link (12/10/2026): one <a class="btn" href="/#home"> with no target, the last item of the controls
//          row; it looks like the Refresh button beside it in every layout and colour scheme and is not underlined under the
//          pointer; it survives the page's Refresh, is there before the first answer, with no documents and when /api/dash
//          answers 500, and is gone once a notice stands; at 360 and 320 px wide, in every layout, nothing of the header runs off
//          the side because of it (the header is measured with the link and with the link hidden);
//        - the landing page (12/10/2026; the hub's rule, src/client.ts): the bare address with a session goes on to /dashboard
//          after ONE /api/me with the token - the history does not grow, Back does not return to the hub, the hub drew
//          nothing and the browser kept nothing for it (no cookie, nothing in the tab's own storage, no new name in the
//          browser's storage); "/#home", a deep link, "/?from=dashboard", a lone "?" and a lone "#" stay; so do 401, 403,
//          500, a dropped connection, a 200 without the account, and an answer slower than 8 seconds (the browser's clock
//          moved by hand), whose late 200 moves nothing; the sign-in form and the Create account form at an address without
//          a "#..." part go on, at a deep link they stay; the return from Google sign-in (its one-time word in the address)
//          goes on. After the review: the hub's status line says nothing before it leaves at start-up, and after the form
//          nothing but "Signing in…"; "Continue with Google" pressed at "/#home", a deep link, "/" and "/?from=dashboard" asks
//          for a return to the bare address and ends on /dashboard (the stand-in plays the sign-in service and Google); the
//          flag of a sign-out that was never confirmed, set before the HUB starts, comes first - refused, the hub stays signed
//          out and asks the gate nothing; confirmed, the flag goes and a sign-in works; and two tabs: the first signs out while
//          the second waits for the gate's answer - when that wait ends in staying, the second stays signed OUT ("Signed out
//          in another tab."), whether the sign-out was confirmed or not; when the answer is 200 it goes on to /dashboard, as
//          the rule says, and the Main Dashboard shows its own notice and no figure;
//        - in all of that every answer the browser got carried the site's policy and headers, no console line of any kind
//          held a token or a figure, and no address the browser asked for held a token; asked without a browser, /api/dash
//          answers 200, 401, 403 and 500 as it must, and every open path, asked again with no session after the documents were
//          served, holds none of them.
// Reads: the page file, src/, the fixture, and - only when --fonts names a folder - the page's font files there. Writes: nothing
// in the repository - the Function and both bundles are built in memory, so src/generated is left alone; a temporary folder of
// the system (removed at the end); and, only when --shots <folder> (or DASH_SHOTS) names one, screenshots there - the folder must
// be OUTSIDE the repository.
// Never touches: Neon, the real sign-in service, the practice database, the network beyond 127.0.0.1 (the two servers it starts
// itself, on ports the system picks; every other address the test browser asks for is refused and counted as a failure).
// Run: node scripts/test-maindash.mjs [--page <path>] [--shots <folder>] [--fonts <folder>] [--part bundler|shim|browser]
//      [--need-browser]      (from apps/ehpadb; exit 1 on any failure, 2 on a wrong option)
//   --need-browser   part 3 MUST run: a computer without Playwright's Chromium fails. A deploy uses it (scripts/deploy-api.sh, npm
//                    run test:deploy); npm test and tools/selftest/test_ehpadb_app.py run the test without it.
//   --fonts <folder> the page's own font files: fonts.css (the stylesheet Google Fonts answers for the page's font tag) and
//                    map.txt (one line per font file: its address, a space, its file name), with the files beside them.
//   DASH_PAGE, DASH_SHOTS, DASH_FONTS (environment) say the same as --page, --shots, --fonts; DASH_PLAYWRIGHT names the module
//                    to load as Playwright (the test's own check of --need-browser uses it; nobody else needs it).
import { build } from "esbuild";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, statSync, writeFileSync } from "node:fs";
import http from "node:http";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { basename, dirname, isAbsolute, join, relative, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { format } from "node:util";
import vm from "node:vm";
import { COLLECTIONS as SERVED, DEFAULT_PAGE, GUARD_PATH, OFFER, SHIM_PATH, SITE_KEYS, buildGuard, buildShim, builtProblem, bundleDashboard, inspectPage, moduleText, problemLines, scriptPath } from "./bundle-dashboard.mjs";
import { AFTER_REFRESH, COLLECTIONS, EXPECT, FIGURES, FONT_LOSSES, LEAVES_OUT, LINKS, LOUD, NOTICE, NOW, SOURCE, SQUARES, docs, newerStatusRow, newestPerCollection, rows } from "./maindash-fixture.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, "..");
const repo = resolve(root, "..", "..");
const FAILS = []; let RAN = 0;
const check = (name, cond, extra = "") => { RAN++; console.log((cond ? "ok   " : "FAIL ") + name + (cond ? "" : "  -> " + String(extra).slice(0, 700))); if (!cond) FAILS.push(name); return Boolean(cond); };
const section = (title) => console.log("\n---- " + title);
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const sha256 = (s) => createHash("sha256").update(s).digest("hex");

// ---- what was asked for -------------------------------------------------------------------------------------------------------------------
const usage = (why) => { console.error("test-maindash: " + why + "\n  use: node scripts/test-maindash.mjs [--page <path>] [--shots <folder outside the repository>] [--fonts <folder with the page's font files>] [--part bundler|shim|browser] [--need-browser]"); process.exit(2); };
let PAGE = process.env.DASH_PAGE ? resolve(process.env.DASH_PAGE) : DEFAULT_PAGE, SHOTS = process.env.DASH_SHOTS ? resolve(process.env.DASH_SHOTS) : "", FONTS = process.env.DASH_FONTS ? resolve(process.env.DASH_FONTS) : "";
// --need-browser: the real-browser part MUST run - a computer without Playwright's Chromium is then a failure, not a SKIPPED line.
// The deploy asks for it (scripts/deploy-api.sh, npm run test:deploy): nothing is uploaded that no browser has opened.
let NEED_BROWSER = false;
// which module is Playwright (a seam for this test's own check of the line above: a name no computer has)
const PLAYWRIGHT = process.env.DASH_PLAYWRIGHT || "playwright";
const PARTS = new Set();
{ const a = process.argv.slice(2);
  for (let i = 0; i < a.length; i++) {
    if (a[i] === "--page" && a[i + 1]) PAGE = resolve(a[++i]);
    else if (a[i] === "--shots" && a[i + 1]) SHOTS = resolve(a[++i]);
    else if (a[i] === "--fonts" && a[i + 1]) FONTS = resolve(a[++i]);
    else if (a[i] === "--part" && ["bundler", "shim", "browser"].includes(a[i + 1])) PARTS.add(a[++i]);
    else if (a[i] === "--need-browser") NEED_BROWSER = true;
    else usage("unknown option " + a[i]);
  } }
const wanted = (part) => PARTS.size === 0 || PARTS.has(part);
// a folder as the system really sees it, also when it does not exist yet (links followed in the part that exists)
const real = (p) => { let head = resolve(p); const tail = []; while (!existsSync(head) && dirname(head) !== head) { tail.unshift(basename(head)); head = dirname(head); } return join(realpathSync(head), ...tail); };
const within = (dir, p) => { const rel = relative(real(dir), real(p)); return rel === "" || (!rel.startsWith("..") && !isAbsolute(rel)); };
if (SHOTS && within(repo, SHOTS)) usage("the screenshots folder is inside the repository (" + SHOTS + ") - name one outside it");
if (!existsSync(PAGE)) usage("the page file is not there: " + PAGE);
if (FONTS && !(existsSync(join(FONTS, "fonts.css")) && existsSync(join(FONTS, "map.txt")))) usage("the fonts folder must hold fonts.css (the stylesheet Google Fonts answers) and map.txt (one line per font file: its address, a space, its file name): " + FONTS);
if (NEED_BROWSER && PARTS.size && !PARTS.has("browser")) usage("--need-browser asks for the real-browser part, which --part leaves out");
const PAGE_NAME = PAGE === DEFAULT_PAGE ? "tools/db/main_dashboard_page.html" : PAGE;
const HTML = readFileSync(PAGE, "utf8");

// no network in parts 1 and 2: any fetch of this program is refused (part 3 serves itself on 127.0.0.1 and uses no fetch of its own)
globalThis.fetch = async () => { throw new Error("the test must not use the network"); };
const TMP = mkdtempSync(join(tmpdir(), "ehpa-maindash-"));
const SKIPPED = [];
// the ONE policy of the site (src/index.ts), whole, with the sign-in service's origin of the moment - compared for EQUALITY, so a
// word added to it or taken out of it is noticed; and the three headers that go with it on every answer
const policyFor = (authOrigin) => "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' " + authOrigin + "; frame-ancestors 'none'; base-uri 'none'; form-action 'self'";
const guardedBy = (h, authOrigin) => h["content-security-policy"] === policyFor(authOrigin) && h["cache-control"] === "no-store" && h["x-content-type-options"] === "nosniff" && h["referrer-policy"] === "no-referrer";
const headersOf = (res) => { const h = {}; res.headers.forEach((v, k) => { h[k] = v; }); return h; };

// ---- the real Function, built in memory ---------------------------------------------------------------------------------------------------
// src/index.ts bundled the way the site is, with stand-ins for Postgres, for Neon's runtime and for the sign-in service's key set.
// The two generated bundles are handed in as text, so src/generated is neither read nor written. The stand-ins read
// globalThis.__MAINDASH__ at every call: { sql, pending, users, lookupFails, source, fail, jwks, answer(source, names) }.
const OWNER = "owner@invalid.test";
const JOSE_PATH = resolve(root, "node_modules/jose/dist/webapi/index.js");
let BUILT = 0;
async function buildFunction(dashText, hubJs, authBase, idleMinutes = "30") {
  Object.assign(process.env, { DATABASE_URL: "postgres://selftest:selftest@db.invalid/neondb", NEON_AUTH_BASE_URL: authBase, NEON_AUTH_JWKS_URL: authBase + "/.well-known/jwks.json",
    ALLOWED_EMAILS: OWNER, SESSION_IDLE_MINUTES: idleMinutes, NEON_BRANCH: "production", TEST_UNVERIFIED_EMAILS: "" });
  const PG = `export class Pool { constructor() {}
    async query(q, params = []) {
      const S = globalThis.__MAINDASH__; const text = typeof q === "string" ? q : q.text; S.sql.push({ text, params });
      if (/from neon_auth\\."user"/.test(text)) {
        if (S.lookupFails) { const e = new Error("the stand-in database refuses the account lookup"); e.code = "57014"; throw e; }   // the gate then answers 500
        const u = S.users[params[0]]; return { rows: u ? [{ email: u[0], verified: u[1] }] : [], fields: [] }; }
      if (/^\\s*insert into ops\\.app_access_log/i.test(text)) return { rows: [], fields: [], rowCount: 1 };
      if (/\\braw\\.documents\\b/.test(text) && params[0] === S.source) {
        if (S.fail) { const e = new Error("the stand-in database refuses"); e.code = "57014"; throw e; }
        return { rows: S.answer(params[0], params[1]), fields: [] };   // the one question of src/maindash.ts, answered over the fixture's table
      }
      return { rows: [], fields: [] };   // the hub's own questions: a calm, empty answer
    } }`;
  const FN = `export function attachDatabasePool() {} export function waitUntil(p) { globalThis.__MAINDASH__.pending.push(p); }`;
  // the key set is read at every request, so the test can end a session by changing it
  const JOSE = `export * from ${JSON.stringify(JOSE_PATH)}; import { createLocalJWKSet } from ${JSON.stringify(JOSE_PATH)};
    export function createRemoteJWKSet() { return (header, token) => createLocalJWKSet(globalThis.__MAINDASH__.jwks)(header, token); }`;
  const standIns = { name: "stand-ins", setup(bd) {
    bd.onResolve({ filter: /^(pg|@neon\/functions|jose)$/ }, (a) => ({ path: a.path, namespace: "stand-in" }));
    bd.onResolve({ filter: /\/generated\/(dashboard|client)-bundle$/ }, (a) => ({ path: a.path.includes("dashboard") ? "dashboard" : "client", namespace: "made-here" }));
    bd.onLoad({ filter: /.*/, namespace: "stand-in" }, (a) => ({ contents: a.path === "pg" ? PG : a.path === "jose" ? JOSE : FN, loader: "js", resolveDir: root }));
    bd.onLoad({ filter: /.*/, namespace: "made-here" }, (a) => ({ contents: a.path === "dashboard" ? dashText : "export const CLIENT_JS = " + JSON.stringify(hubJs) + ";", loader: "ts" }));
  } };
  const out = await build({ entryPoints: [resolve(root, "src/index.ts")], bundle: true, platform: "node", format: "esm", write: false, plugins: [standIns], logLevel: "silent" });
  // each call is a Function of its own (the environment above is read when the module starts): a line that differs makes it a new module
  return (await import("data:text/javascript;base64," + Buffer.from(out.outputFiles[0].text + "\n// built here, number " + ++BUILT + "\n").toString("base64"))).default;
}

// ============================================================================================================================================
// 1. THE BUNDLER
// ============================================================================================================================================
// a small page with everything the bundler relies on: one html document, Google Fonts tags, an inline <style>, a small script in
// <head>, the main script at the end of <body> reading the five collections the served way, a link taken as a full https address
const GOOD = `<!doctype html>
<html lang="en" data-ehpa="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>A fixture page</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Quicksand:wght@500&display=swap">
<style>body{margin:0;font:500 12px/1.35 "Quicksand",system-ui,sans-serif} .mark{fill:url(#shade)} p > b{color:#082f35}</style>
<script>
(function(){ try{ var p=localStorage.getItem('ehpa-feed-palette'); if(p) document.documentElement.setAttribute('data-ehpa',p); }catch(e){} })();
</script>
</head>
<body>
<h1 id="t">A fixture page</h1>
<p id="out" style="color:#082f35"></p>
<img alt="" src="data:image/gif;base64,R0lGODlhAQABAAAAACw=">
<a id="l" href="https://pages.invalid/a" target="_blank" rel="noopener noreferrer">A page</a>
<script>
(function(){
  var COLL=['status','series','lists','amd','cred'], subs=[], out=document.getElementById('out');
  function listen(db,name){
    var un=db.collection(name).orderBy('at','desc').limit(1).onSnapshot(function(snap){ out.textContent=name+': '+snap.size; },function(e){ out.textContent=String(e&&e.code); });
    subs.push(un);
  }
  var p; try{ p=(window.claude&&typeof window.claude.use==='function')?window.claude.use('db'):null; }catch(e){ p=null; }
  Promise.resolve(p).then(function(db){ if(db) COLL.forEach(function(n){ listen(db,n); }); });
})();
</script>
</body>
</html>
`;

// how a page is spoiled: html at the end of <body> or of <head>, code at the end of the page's last script block (with a value
// called db in reach, as the page has one), or one piece of the page's own text swapped for another
const END = "</scr" + "ipt>";
const inBody = (snippet) => (h) => { const i = h.lastIndexOf("</body>"); return h.slice(0, i) + snippet + "\n" + h.slice(i); };
const inHead = (snippet) => (h) => { const i = h.indexOf("</head>"); return h.slice(0, i) + snippet + "\n" + h.slice(i); };
const inScript = (code) => (h) => { const i = h.lastIndexOf(END); return h.slice(0, i) + "\n;(function(db){\n" + code + "\n})(null);\n" + h.slice(i); };
const swap = (from, to) => (h) => { if (!h.includes(from)) throw new Error("the page does not hold the text " + JSON.stringify(from)); return h.split(from).join(to); };
const served = (rest) => inScript("db.collection('status')" + rest);
// addresses the bundler must refuse, put together here so that this file itself names no page
const PAGE_ADDRESS = "https://claude" + ".ai/artifact/" + "Ab3".repeat(7) + "x", FOLDER_ADDRESS = "https://drive.google" + ".com/drive/folders/1AbCdEf", TASK_ID = "trig" + "_01AbCdEf2GhIjK";
const CASES = [
  // [what the page must not hold, how a good page is spoiled, what the bundler must say]
  ["an inline event handler (onclick)", inBody('<button type="button" onclick="go()">Go</button>'), /<button> carries the inline event handler onclick=/],
  ["an inline event handler on <body> (onload)", (h) => h.replace(/<body\b/, '<body onload="start()"'), /<body> carries the inline event handler onload=/],
  ["a javascript: address in a link", inBody('<a href="javascript:void(0)">x</a>'), /<a> carries a javascript: address in href/],
  ["a javascript: address hidden behind character codes and a tab", inBody('<a href="jav&#x61;scr&#9;ipt&#58;void(0)">x</a>'), /<a> carries a javascript: address in href/],
  ["a javascript: address held by the script", inScript("var u='javascript:void(0)';"), /holds a javascript: address/],
  ["<script src> from another site", inBody('<script src="https://cdn.invalid/lib.js">' + END), /loads a script from an address \(<script src="https:\/\/cdn\.invalid\/lib\.js">\)/],
  ["<script src> from a path of the site", inBody('<script src="/lib.js">' + END), /loads a script from an address/],
  ["a module script", inBody('<script type="module">var a=1;' + END), /a <script type="module"> block/],
  ["a script tag with another attribute (defer)", inBody("<script defer>var a=1;" + END), /a <script> tag with defer/],
  ["<iframe>", inBody('<iframe title="x"></iframe>'), /the page holds a frame \(<iframe>\)/],
  ["<object>", inBody('<object type="application/pdf"></object>'), /the page holds a plug-in object \(<object>\)/],
  ["<embed>", inBody('<embed type="application/pdf">'), /the page holds an embedded plug-in \(<embed>\)/],
  ["<base>", inHead('<base href="https://elsewhere.invalid/">'), /the page holds a <base> address/],
  ["<form>", inBody('<form><input name="q"></form>'), /the page holds a form/],
  ["an outside resource: a stylesheet from another site", inHead('<link rel="stylesheet" href="https://cdn.invalid/site.css">'), /loads an outside resource: <link rel="stylesheet" href="https:\/\/cdn\.invalid\/site\.css">/],
  ["an outside resource: a picture from another site", inBody('<img alt="" src="https://img.invalid/a.png">'), /<img> loads "https:\/\/img\.invalid\/a\.png" \(src\)/],
  ["an outside resource: a picture from a path of the site", inBody('<img alt="" src="/logo.png">'), /<img> loads "\/logo\.png" \(src\)/],
  ["an outside resource: a stylesheet pulled in with @import", inHead("<style>@import url(https://cdn.invalid/a.css);</style>"), /pulls in another stylesheet with @import/],
  ["an outside resource: a background picture in a style attribute", inBody('<p style="background:url(https://img.invalid/b.png)">x</p>'), /the style of <p> loads "https:\/\/img\.invalid\/b\.png" with url\(\.\.\.\)/],
  ["an outside resource: a web font in the stylesheet", inHead("<style>@font-face{font-family:X;src:url('https://fonts.invalid/x.woff2')}</style>"), /the page's stylesheet loads "https:\/\/fonts\.invalid\/x\.woff2" with url\(\.\.\.\)/],
  ["a refresh written into the page (meta http-equiv)", inHead('<meta http-equiv="refresh" content="0;url=https://elsewhere.invalid/">'), /the page sets <meta http-equiv="refresh">/],
  ["a link that is not a full https address", inBody('<a href="/elsewhere">x</a>'), /a link to "\/elsewhere"/],
  ["a page written as text (srcdoc)", inBody('<div srcdoc="x"></div>'), /carries a page written as text \(srcdoc\)/],
  ["eval(", inScript("var v=eval('1+1');"), /calls eval\(/],
  ["window.eval(", inScript("var v=window.eval('1+1');"), /calls eval\(/],
  ["new Function(", inScript("var f=new Function('return 1');"), /builds code from text with new Function\(/],
  ["Function( without new", inScript("var f=Function('return 1');"), /builds code from text with new Function\(/],
  ["a timer handed its code as text", inScript("setTimeout('tick()',10);"), /hands setTimeout its code as text/],
  ["HTML written from text: innerHTML", inScript("document.body.innerHTML='<p>x</p>';"), /writes HTML from text into \.innerHTML/],
  ["HTML written from text: insertAdjacentHTML", inScript("document.body.insertAdjacentHTML('beforeend','<p>x</p>');"), /writes HTML from text with insertAdjacentHTML\(/],
  ["HTML written from text: document.write", inScript("document.write('<p>x</p>');"), /writes HTML from text with document\.write\(/],
  ["a network call of its own: fetch", inScript("fetch('/api/dash');"), /makes a network call of its own \(fetch\)/],
  ["a network call of its own: XMLHttpRequest", inScript("var x=new XMLHttpRequest();"), /makes a network call of its own \(XMLHttpRequest\)/],
  ["a network call of its own: WebSocket", inScript("var w=new WebSocket('wss://elsewhere.invalid/');"), /makes a network call of its own \(WebSocket\)/],
  ["a <script> element made by the script", inScript("document.head.appendChild(document.createElement('script'));"), /creates a <script> element/],
  ["an event handler set as text by the script", inScript("document.body.setAttribute('onclick','go()');"), /sets the event handler "onclick" as text/],
  ["more code loaded with import(", inScript("import('/more.js');"), /loads more code with import\(/],
  ["window.claude used for something other than use('db'): another capability", inScript("window.claude.use('files');"), /asks window\.claude for use\('files'\)/],
  ["window.claude used for something other than use('db'): another member", inScript("window.claude.complete('x');"), /uses window\.claude\.complete/],
  ["window.claude used for something other than use('db'): reached through brackets", inScript("window['claude'].use('kv');"), /asks window\.claude for use\('kv'\)/],
  ["window.claude used for something other than use('db'): stored for later", inScript("var c=window.claude;"), /uses window\.claude for something other than use\('db'\)/],
  ["a different orderBy field", served(".orderBy('stamp','desc').limit(1).onSnapshot(function(){});"), /orders by \('stamp', 'desc'\) instead of \('at','desc'\)/],
  ["a different orderBy direction (in the page's own chain)", swap(".orderBy('at','desc')", ".orderBy('at','asc')"), /orders by \('at', 'asc'\) instead of \('at','desc'\)/],
  ["an orderBy without a direction", swap(".orderBy('at','desc')", ".orderBy('at')"), /orders by \('at'\) instead of \('at','desc'\)/],
  ["a limit other than 1 (in the page's own chain)", swap(".limit(1)", ".limit(5)"), /asks for limit\(5\) instead of limit\(1\)/],
  ["a limit that is not a plain number", swap(".limit(1)", ".limit(n)"), /asks for limit\(n\) instead of limit\(1\)/],
  ["where()", served(".where('today','==','x').orderBy('at','desc').limit(1).onSnapshot(function(){});"), /\.collection\(\.\.\.\) is followed by \.where\(\.\.\.\)/],
  ["get()", served(".orderBy('at','desc').limit(1).get();"), /ends in \.get\(\.\.\.\) instead of \.onSnapshot\(next, error\)/],
  ["add()", served(".add({at:'x'});"), /\.collection\(\.\.\.\) is followed by \.add\(\.\.\.\)/],
  ["doc()", inScript("var d=db.collection('status').doc('one');"), /\.collection\(\.\.\.\) is followed by \.doc\(\.\.\.\)/],
  ["set()", served(".doc('one').set({at:'x'});"), /\.collection\(\.\.\.\) is followed by \.doc\(\.\.\.\)/],
  ["update()", served(".doc('one').update({at:'x'});"), /\.collection\(\.\.\.\) is followed by \.doc\(\.\.\.\)/],
  ["delete()", served(".doc('one').delete();"), /\.collection\(\.\.\.\) is followed by \.doc\(\.\.\.\)/],
  ["set() straight on the collection", served(".set({at:'x'});"), /\.collection\(\.\.\.\) is followed by \.set\(\.\.\.\)/],
  ["a collection the site does not serve", inScript("db.collection('snapshots').orderBy('at','desc').limit(1).onSnapshot(function(){});"), /asks for the collection "snapshots" - the site serves status, series, lists, amd, cred/],
  ["a query kept in a variable and finished elsewhere", inScript("var q=db.collection('status'); q.orderBy('at','desc').limit(1).onSnapshot(function(){});"), /\.collection\(\.\.\.\) is not followed by \.orderBy\('at','desc'\)/],
  ["a query finished elsewhere: the loose orderBy", inScript("var q=db.collection('status'); q.orderBy('at','desc').limit(1).onSnapshot(function(){});"), /\.orderBy\(\.\.\.\) away from the served chain/],
  ["onSnapshot with an options object", served(".orderBy('at','desc').limit(1).onSnapshot({next:function(){}});"), /calls \.onSnapshot\(\.\.\.\) with something other than \(next\) or \(next, error\)/],
  ["something chained after onSnapshot", served(".orderBy('at','desc').limit(1).onSnapshot(function(){}).call(null);"), /\.onSnapshot\(\.\.\.\) is followed by \.call\(\.\.\.\)/],
  ["another member of the database", inScript("db.runTransaction(function(){});"), /a database call outside what the site serves: db\.runTransaction/],
  ["a claude.ai page address in the html", inBody('<a href="' + PAGE_ADDRESS + '">x</a>'), /the page source carries the address "https:\/\/claude\.ai\/artifact\//],
  ["a claude.ai page address in a comment of the script", inScript("// see " + PAGE_ADDRESS), /the page source carries the address "https:\/\/claude\.ai\/artifact\//],
  ["a Drive folder address", inBody('<a href="' + FOLDER_ADDRESS + '">x</a>'), /the page source carries the address "drive\.google\.com/],
  ["a scheduled-task id", inScript("var task='" + TASK_ID + "';"), /the page source carries the address "trig_0/],
  ["<!-- inside a script block", inScript("var s='<!-- x';"), /a script block holds <!-- /],
  ["a second <body>", (h) => h.replace("</body>", "</body><body>"), /one <body> tag \(found 2\)/],
  ["the bundler's own marker character", inBody("<p>\u0001</p>"), /holds a control character \(U\+0001\)/],
  ["<html> already carrying one of the site's own attributes (data-auth-url)", (h) => h.replace(/<html\b/, '<html data-auth-url="https://elsewhere.invalid/auth"'), /<html> already carries data-auth-url, data-idle-minutes or data-ehpa-shim/],
  ["<html> already carrying the mark of the site's script (data-ehpa-shim)", (h) => h.replace(/<html\b/, '<html data-ehpa-shim="on"'), /<html> already carries data-auth-url, data-idle-minutes or data-ehpa-shim/],
  ["a script block that is never closed", (h) => h + "<script>var a=1;", /the html cannot be read: <script> is never closed/],
  ["a script block that does not read as JavaScript", inBody("<script>var = ;" + END), /script block \d+ does not read as JavaScript/],
  ["no inline script at all", (h) => h.replace(/<script\b[^>]*>[\s\S]*?<\/script>/g, ""), /the page holds no inline <script> block/],
  ["a page that never asks for its database", swap("window.claude.use('db')", "null"), /the page never calls window\.claude\.use\('db'\)/],
  ["a page that reads its collections another way (.watch)", swap(".onSnapshot(", ".watch("), /ends in \.watch\(\.\.\.\) instead of \.onSnapshot\(next, error\)/],
  ["a page that never reads a collection at all", swap("db.collection(name)", "db.table(name)"), /the page never reads a collection through \.collection\(name\)\.orderBy\('at','desc'\)\.limit\(1\)\.onSnapshot\(next, error\)/],
  // the same rules in every other form the bundler knows, one by one - so that a word taken out of one of its lists is noticed here
  ...[["frame", "a frame"], ["frameset", "a frame set"], ["applet", "an applet"], ["portal", "a portal"]]
    .map(([t, what]) => ["<" + t + ">", inBody("<" + t + "></" + t + ">"), new RegExp("the page holds " + what + " \\(<" + t + ">\\)")]),
  ["an inline event handler written in capitals (ONCLICK)", inBody('<button type="button" ONCLICK="go()">Go</button>'), /<button> carries the inline event handler onclick=/],
  ["an outside resource: an icon from a path of the site", inHead('<link rel="icon" href="/favicon.ico">'), /loads an outside resource: <link rel="icon" href="\/favicon\.ico">/],
  ["an outside resource: a picture named in srcset", inBody('<img alt="" srcset="/a.png 2x">'), /<img> loads "\/a\.png 2x" \(srcset\)/],
  ["an outside resource: a picture inside a drawing (href)", inBody('<svg><image href="https://img.invalid/c.png"></image></svg>'), /<image> loads "https:\/\/img\.invalid\/c\.png" \(href\)/],
  ["a tag that never closes", (h) => h + '<p class="x', /the html cannot be read: a tag that is opened here never closes/],
  ["an interval handed its code as text", inScript("setInterval('tick()',10);"), /hands setInterval its code as text/],
  ["a timer handed its code as text put together in place", inScript("setTimeout(`tick(${1})`,10);"), /hands setTimeout its code as text/],
  ["an event handler set as text on a property", inScript("document.body.onclick='go()';"), /sets the event handler "onclick" as text/],
  ["HTML written from text: innerHTML added to (+=)", inScript("document.body.innerHTML+='<p>x</p>';"), /writes HTML from text into \.innerHTML/],
  ["HTML written from text: outerHTML", inScript("document.body.lastChild.outerHTML='<p>x</p>';"), /writes HTML from text into \.outerHTML/],
  ["HTML written from text: a frame's srcdoc", inScript("document.body.srcdoc='<p>x</p>';"), /writes HTML from text into \.srcdoc/],
  ["HTML written from text: document.writeln", inScript("document.writeln('<p>x</p>');"), /writes HTML from text with document\.writeln\(/],
  ["HTML written from text: setHTMLUnsafe", inScript("document.body.setHTMLUnsafe('<p>x</p>');"), /writes HTML from text with setHTMLUnsafe\(/],
  ["HTML written from text: createContextualFragment", inScript("document.createRange().createContextualFragment('<p>x</p>');"), /writes HTML from text with createContextualFragment\(/],
  ...[["EventSource", "var e=new EventSource('/events');"], ["Worker", "var w=new Worker('/w.js');"], ["SharedWorker", "var w=new SharedWorker('/w.js');"], ["sendBeacon", "navigator.sendBeacon('/x','y');"], ["importScripts", "importScripts('/x.js');"]]
    .map(([name, code]) => ["a network call of its own: " + name, inScript(code), new RegExp("makes a network call of its own \\(" + name + "\\)")]),
  ...["iframe", "frame", "object", "embed", "base", "form", "link", "meta"]
    .map((t) => ["a <" + t + "> element made by the script", inScript("document.body.appendChild(document.createElement('" + t + "'));"), new RegExp("creates a <" + t + "> element")]),
  ["a javascript: address put together by the script", inScript("var u=`javascript:${1}`;"), /holds a javascript: address/],
  ["window.claude replaced by the page's own", inScript("window.claude={use:function(){return null;}};"), /uses window\.claude for something other than use\('db'\)/],
  ["claude (without window.) stored for later", inScript("var c=claude;"), /uses window\.claude for something other than use\('db'\)/],
  ["collection() without a name", inScript("db.collection().orderBy('at','desc').limit(1).onSnapshot(function(){});"), /calls \.collection\(\.\.\.\) with 0 values/],
  ["a member read off the collection instead of a query", inScript("var n=db.collection('status').id;"), /\.collection\(\.\.\.\) is followed by \.id /],
  ["a query that stops after orderBy", served(".orderBy('at','desc');"), /\.orderBy\('at','desc'\) is not followed by \.limit\(1\)/],
  ["a query that stops after limit", served(".orderBy('at','desc').limit(1);"), /\.limit\(1\) is not followed by \.onSnapshot\(\.\.\.\)/],
  ["something else between orderBy and limit", served(".orderBy('at','desc').startAfter(1).limit(1).onSnapshot(function(){});"), /\.orderBy\('at','desc'\) is followed by \.startAfter\(\.\.\.\)/],
  ["onSnapshot without a function", served(".orderBy('at','desc').limit(1).onSnapshot();"), /calls \.onSnapshot\(\.\.\.\) with something other than \(next\) or \(next, error\)/],
  ...["where", "doc", "collectionGroup", "startAfter", "startAt", "endAt", "endBefore", "limitToLast", "withConverter", "runTransaction", "batch", "limit", "onSnapshot"]
    .map((m) => ["a query call away from the served chain: ." + m + "()", inScript("var q=window.q; q." + m + "(1);"), new RegExp("\\." + m + "\\(\\.\\.\\.\\) away from the served chain")]),
  // -- added 12/07/2026, after the reviews: where a browser and the bundler could read the page differently
  ["a <script> inside an inline <svg>", inBody('<svg width="0" height="0"><script>var a=1;' + END + "</svg>"), /a <script> inside <svg> or <math>/],
  ["a <script> inside <math>", inBody("<math><script>var a=1;" + END + "</math>"), /a <script> inside <svg> or <math>/],
  ["a <script> inside <template>", inBody('<template id="t"><script>var a=1;' + END + "</template>"), /a <script> inside <template>/],
  ['a script tag written as if it closed itself ("<script/>")', inBody("<script/>var a=1;" + END), /a script tag written "<script\/>" - html has no self-closing script/],
  ['the text "<script" inside a comment', inBody("<!-- old: <script>var a=1;" + END + " -->"), /the text "<script" stands where it is not a script tag/],
  ['the text "<script" inside an attribute', inBody('<p title="<script>">x</p>'), /the text "<script" stands where it is not a script tag/],
  ['the text "<script" inside a block of text (<textarea>)', inBody("<textarea hidden><script>var a=1;" + END + "</textarea>"), /the text "<script" stands where it is not a script tag/],
  ["a </script> written inside a text of the script (the block ends there for a browser too)", inScript("var s='" + END + "';"), /a <\/script> that closes nothing - most likely the block before it was ended early by a <\/script> written inside it.*write <\\\/script> inside the block/],
  ["a </style> written inside a comment of the stylesheet", inHead("<style>/* the closing </style> tag */ p{color:#082f35}</style>"), /a <\/style> that closes nothing/],
  ["<plaintext>", inBody("<plaintext>"), /the page holds a <plaintext> tag/],
  // -- the collections: a name that is not written as a text is followed back to the page's own list
  ["a sixth name in the page's own list of collections", swap("'cred']", "'cred','payers']"), /asks for the collection "payers" \(it reaches \.collection\(\.\.\.\) through name\) - the site serves status, series, lists, amd, cred/],
  ["a collection renamed in the page's own list", swap("'cred']", "'credentialing']"), /asks for the collection "credentialing" \(it reaches \.collection\(\.\.\.\) through name\)/],
  ["a collection name that comes from somewhere the build cannot see", inScript("var which=window.name; db.collection(which).orderBy('at','desc').limit(1).onSnapshot(function(){});"), /asks for a collection by a name the bundler cannot follow back to a text \(which\)/],
  ["a collection name that is changed on its way", inScript("function ask(d2,nm){ nm=nm+'s'; d2.collection(nm).orderBy('at','desc').limit(1).onSnapshot(function(){}); } ask(db,'statu');"), /cannot follow back to a text \(nm\)/],
  ["the page's list of collections added to later", swap("COLL.forEach(function(n){ listen(db,n", "COLL.push('payers'); COLL.forEach(function(n){ listen(db,n"), /cannot follow back to a text \(name\)/],
  ["the page's list of collections handed on (it could be changed elsewhere)", swap("COLL.forEach(function(n){ listen(db,n", "window.kept=COLL; COLL.forEach(function(n){ listen(db,n"), /cannot follow back to a text \(name\)/],
  // -- the answer: only what the site's answer offers
  ["an answer read in a way the site does not offer (snap.query)", swap("function(snap){", "function(snap){ var q0=snap.query;"), /reads \.query of the answer - the site's answer does not offer it/],
  ["a document read in a way the site does not offer (.ref)", swap("function(snap){", "function(snap){ var r0=snap.docs[0].ref;"), /reads \.ref of a document of the answer/],
  ["a document of snap.forEach read in a way the site does not offer (.updateTime)", swap("function(snap){", "function(snap){ snap.forEach(function(d0){ var t0=d0.updateTime; });"), /reads \.updateTime of a document of the answer/],
  ["a document kept in a variable and read in a way the site does not offer (.createTime)", swap("function(snap){", "function(snap){ var d1=snap&&snap.docs&&snap.docs[0]; var t1=d1&&d1.createTime;"), /reads \.createTime of a document of the answer/],
  ["a change read in a way the site does not offer (.oldDoc)", swap("function(snap){", "function(snap){ snap.docChanges().forEach(function(c0){ var o0=c0.oldDoc; });"), /reads \.oldDoc of a change of the answer/],
  ["the answer's metadata read in a way the site does not offer (.isEqual)", swap("function(snap){", "function(snap){ var m0=snap.metadata.isEqual;"), /reads \.isEqual of the answer's metadata/],
  // -- /dashboard is public: no address of a person, no sum, no link but https
  ["an e-mail address in the html", inBody("<p>Write to someone@example.org</p>"), /what reads as an e-mail address \("so…@example\.org"\)/],
  ["an e-mail address in the script", inScript("var who='someone@example.org';"), /what reads as an e-mail address \("so…@example\.org"\)/],
  ["a dollar figure written into the html", inBody("<p>About $12,345 re-sent</p>"), /the page's html carries a dollar figure \("\$12,345"\)/],
  ["a mail link", inBody('<a href="mailto:office">x</a>'), /a link to "mailto:office" - written into the page, a link must be a full https:\/\/ address/],
  ["a phone link", inBody('<a href="tel:0000000">x</a>'), /a link to "tel:0000000" - written into the page, a link must be a full https:\/\/ address/],
  // -- what belongs to the site
  ...SITE_KEYS.map((k) => ['a name that belongs to the site: "' + k + '"', inScript("var mine='" + k + "';"), new RegExp('names "' + k.replace(/[.]/g, "\\.") + '" - that name belongs to the site')]),
  ["the mark of the site's script reached through dataset", inScript("document.documentElement.dataset.ehpaShim='on';"), /reaches for the site's mark on <html> \(dataset\.ehpaShim\)/],
  // -- an outside address the old rules did not see
  ["an outside resource: a picture named in the stylesheet without url() (image-set)", inHead('<style>.bar{background-image:image-set("https://img.invalid/bg.png" 1x)}</style>'), /the page's stylesheet names the address "https:\/\/img\.invalid\/bg\.png" outside url\(\.\.\.\)/],
  ...["src", "srcset", "poster"].map((k) => ["an outside resource set by the script (." + k + ")", inScript("var el=new Image(); el." + k + "='https://img.invalid/p.png';"), new RegExp("sets \\." + k + ' to the outside address "https:\\/\\/img\\.invalid\\/p\\.png"')]),
  ["an outside resource set by the script (setAttribute, an address without its scheme)", inScript("document.images[0].setAttribute('src','//img.invalid/p.png');"), /sets "src" to the outside address "\/\/img\.invalid\/p\.png"/],
  ["window.claude.use kept instead of called", inScript("var u0=window.claude.use;"), /reads window\.claude\.use without calling it/],
];
// what the page MAY do, each proven the same way on both pages: the spoiled copy must be ACCEPTED. With (page, seen) a further
// condition on what the bundler made of it.
const ALLOWED = [
  ["window.claude.use tested for being there, written as !!(window.claude && window.claude.use)", inScript("var has=!!(window.claude && window.claude.use); if(window.claude&&window.claude.use){ has=true; }")],
  ['the text "<script>" inside a text of the script', inScript("var open='<script>';")],
  ["a comment with no script in it", inBody("<!-- a note -->")],
  ["collections taken from a plain list of the script, by forEach, by position and by a choice between two texts",
    inScript("var mine=['status','amd']; mine.forEach(function(n){ db.collection(n).orderBy('at','desc').limit(1).onSnapshot(function(){}); }); for(var i=0;i<mine.length;i++) db.collection(mine[i]).orderBy('at','desc').limit(1).onSnapshot(function(){}); db.collection(i?'lists':'cred').orderBy('at','desc').limit(1).onSnapshot(function(){});")],
  ["an answer read in every way the site offers (size, empty, docs, forEach, docChanges, metadata; id, exists, data(), get(field))",
    swap("function(snap){", "function(snap){ var c9=snap.size+snap.docs.length; snap.forEach(function(d9){ c9+=d9.id.length+(d9.get('at')?1:0)+(d9.exists?1:0)+(d9.data()?1:0)+(d9.metadata.fromCache?1:0); }); snap.docChanges().forEach(function(h9){ c9+=h9.type.length+h9.doc.id.length+h9.newIndex+h9.oldIndex; }); if(snap.empty||snap.metadata.hasPendingWrites) c9=0;")],
  ['"<!-->" (a whole comment for a browser) followed by a script: the script is moved out as a block of its own', inBody("<!--><script>var abrupt=1;" + END + "<!-- end -->"), (seen) => seen.scripts.at(-1) === "var abrupt=1;"],
  ['a comment closed with "--!>" followed by a script: the script is moved out as a block of its own', inBody("<!-- a --!><script>var bang=1;" + END + "<!-- b -->"), (seen) => seen.scripts.at(-1) === "var bang=1;"],
];

async function partBundler() {
  section("1. the bundler (scripts/bundle-dashboard.mjs) on " + PAGE_NAME);
  const seen = inspectPage(HTML), sha = sha256(HTML);
  check("the page is accepted: the bundler finds no problem in it", seen.problems.length === 0, problemLines(seen.problems).join(" | "));
  check("the fixture page is accepted too (so each refusal below has one cause)", inspectPage(GOOD).problems.length === 0, problemLines(inspectPage(GOOD).problems).join(" | "));
  const blocks = [...HTML.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/gi)].map((m) => m[1]).filter((b) => b.trim() !== "");
  check("every inline script block of the page is moved out word for word, in the page's order (" + blocks.length + " block(s))", blocks.length >= 1 && same(seen.scripts, blocks));
  check("the page's fingerprint is the sha256 of the file", seen.sha === sha, seen.sha);
  const shell = seen.parts.join("");
  const tags = [...shell.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)];
  const wantTags = [SHIM_PATH, ...blocks.map((_b, i) => scriptPath(i + 1)), GUARD_PATH].map((u) => ' src="' + u + '"');
  check("the html that is served holds no inline script: only the site's script, one file per block and the site's guard - the site's script first, the guard last", same(tags.map((m) => m[1]), wantTags) && tags.every((m) => m[2] === ""), tags.map((m) => m[1]).join(","));
  check("the page asks for collections the site serves, and the build knows which: " + seen.asked.join(", ") + " (followed back from the name the page hands to .collection(...))", seen.asked.length >= 1 && seen.asked.every((n) => SERVED.includes(n)), JSON.stringify(seen.asked));
  check("the fixture carries one document for each collection the site serves - the bundler's list (" + SERVED.join(", ") + ") is the only place they are named for the site", same(COLLECTIONS, SERVED) && same(Object.keys(docs()), SERVED), JSON.stringify(COLLECTIONS));
  const fontTags = HTML.match(/<link\b[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>/gi) || [];
  check("the Google Fonts tags are removed (" + fontTags.length + "), and no web-font address is left; the bundler says which families they named (" + (seen.fontFamilies.join(", ") || "none") + ")",
    seen.fontsRemoved === fontTags.length && !/fonts\.(googleapis|gstatic)\.com/.test(shell) && (fontTags.length === 0) === (seen.fontFamilies.length === 0) && seen.fontFamilies.every((f) => HTML.includes(f.replace(/ /g, "+")) || HTML.includes(f)), seen.fontsRemoved + " " + JSON.stringify(seen.fontFamilies));
  const fixtureSeen = inspectPage(GOOD);
  check("on the fixture page the family the removed tags named is Quicksand, and a page without such tags names none", same(fixtureSeen.fontFamilies, ["Quicksand"]) && fixtureSeen.fontsRemoved === 3
    && same(inspectPage(GOOD.replace(/<link\b[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>\n?/gi, "")).fontFamilies, []), JSON.stringify(fixtureSeen.fontFamilies));
  check("the two places the server fills in sit on <html>, and the robots and fingerprint tags follow <meta charset>",
    /<html\b[^>]* data-auth-url="$/.test(seen.parts[0]) && seen.parts[1] === '" data-idle-minutes="' && /^"[^>]*>/.test(seen.parts[2])
    && shell.includes('<meta name="robots" content="noindex,nofollow">\n<meta name="ehpa-page-sha" content="' + sha + '">') && shell.indexOf('<meta name="robots"') > shell.search(/<meta[^>]*charset/i));
  // everything else is the page, character for character: take the site's additions out of the shell, the moved and removed tags
  // out of the page, and the two must be the same text
  const mark = (h) => h.replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, "\u0002");
  const siteFirst = '<script src="' + SHIM_PATH + '">' + END + "\n", siteLast = "\n" + '<script src="' + GUARD_PATH + '">' + END;
  check("the site's two own tags stand once each: its script right before the page's first script, its guard right after the page's last", shell.split(siteFirst).length === 2 && shell.split(siteLast).length === 2
    && shell.indexOf(siteFirst) + siteFirst.length === shell.indexOf('<script src="' + scriptPath(1) + '">') && shell.indexOf(siteLast) === shell.indexOf('<script src="' + scriptPath(blocks.length) + '">') + ('<script src="' + scriptPath(blocks.length) + '">' + END).length, shell.indexOf(siteFirst) + " " + shell.indexOf(siteLast));
  const shellRest = mark(shell.replace(siteFirst, "").replace(siteLast, "").replace(' data-auth-url="" data-idle-minutes=""', "").replace('\n<meta name="robots" content="noindex,nofollow">\n<meta name="ehpa-page-sha" content="' + sha + '">', ""));
  const pageRest = mark(HTML.replace(/<link\b[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>\n?/gi, "").replace(/<meta\b[^>]*name="robots"[^>]*>\n?/gi, ""));
  let at = 0; while (at < shellRest.length && shellRest[at] === pageRest[at]) at++;
  check("everything else in the served html is the page, character for character (same page source, no second copy)", shellRest === pageRest, "first difference at character " + at + ": " + JSON.stringify(shellRest.slice(at, at + 60)) + " / " + JSON.stringify(pageRest.slice(at, at + 60)));
  // /dashboard and the page's scripts are PUBLIC - anyone can read them. Looked for here in what is really served (the refusals
  // of 1b prove the bundler's rules; this reads its output, by a way of its own): no address of a claude.ai page, nothing that
  // reads as an e-mail address, and - in the html and its stylesheets, where "$1" cannot be code - no dollar figure.
  const open = [["the html", shell], ...seen.scripts.map((js, i) => [scriptPath(i + 1), js])];
  const tells = [];
  for (const [where, text] of open) {
    if (/claude\.ai\/|drive\.google\.com|\btrig_0/i.test(text)) tells.push(where + ": the address of a claude.ai page, a Drive folder or a scheduled task");
    for (let i = text.indexOf("@"); i !== -1; i = text.indexOf("@", i + 1))
      if (/[A-Za-z0-9._%+-]$/.test(text.slice(Math.max(0, i - 1), i)) && /^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}/.test(text.slice(i + 1, i + 80))) tells.push(where + ": an e-mail address at character " + i);
  }
  if (/\$\s?\d/.test(shell)) tells.push("the html: a dollar figure (" + JSON.stringify(shell.match(/\$\s?\d[\d,.]*/)[0]) + ")");
  check("what anyone can read without a session - the html of /dashboard and the page's " + seen.scripts.length + " script file(s) - holds no claude.ai address, no e-mail address and no dollar figure", tells.length === 0, tells.slice(0, 4).join(" | "));

  // the command itself: on the real page, and on spoiled pages
  const cli = (...a) => spawnSync(process.execPath, [resolve(here, "bundle-dashboard.mjs"), ...a], { cwd: root, encoding: "utf8" });
  const out = join(TMP, "bundle.ts");
  const good = cli("--page", PAGE, "--out", out);
  const text = existsSync(out) ? readFileSync(out, "utf8") : "";
  check("the command writes the bundle where --out says: the fingerprint, the html in three pieces, the script blocks, the site's script, its guard and the list of collections the site serves", good.status === 0 && /^dashboard bundle: /.test(good.stdout)
    && good.stdout.includes("collections asked: " + seen.asked.join(", ") + " -> ")
    && text.includes("export const DASH_PAGE_SHA: string = " + JSON.stringify(sha) + ";") && text.includes("export const DASH_HTML: readonly [string, string, string] = " + JSON.stringify(seen.parts) + ";")
    && text.includes("export const DASH_SCRIPTS: readonly string[] = " + JSON.stringify(seen.scripts) + ";") && /\nexport const DASH_SHIM_JS: string = "[^\n]{1000,}";\nexport const DASH_GUARD_JS: string = "[^\n]{200,}";\n/.test(text)
    && text.endsWith("export const DASH_COLLECTIONS: readonly string[] = " + JSON.stringify(SERVED) + ";\n"), good.stderr || good.stdout);
  const checked = cli("--page", PAGE, "--out", join(TMP, "not-written.ts"), "--check");
  check("--check reads and checks the page and writes nothing", checked.status === 0 && /checked only, nothing written/.test(checked.stdout) && !existsSync(join(TMP, "not-written.ts")), checked.stderr || checked.stdout);
  const badPage = join(TMP, "spoiled.html"), badOut = join(TMP, "spoiled.ts");
  writeFileSync(badPage, inScript("var v=eval('1+1');")(inBody('<iframe title="x"></iframe><button type="button" onclick="go()">Go</button>')(GOOD)));
  const bad = cli("--page", badPage, "--out", badOut), lines = bad.stderr.trim().split("\n");
  check("a spoiled page: the command ends with exit 1, writes nothing, and says one clear sentence per problem with its line",
    bad.status === 1 && !existsSync(badOut) && lines[0] === "bundle-dashboard: REFUSED - 3 problem(s) with the page; nothing was written:" && lines.length === 4
    && lines.slice(1).every((l) => /^ {2}line \d+: \S.{20,}$/.test(l)) && /calls eval\(/.test(lines[1]) && /a frame \(<iframe>\)/.test(lines[2]) && /inline event handler onclick/.test(lines[3]), (bad.stderr || bad.stdout).replace(/\n/g, " | "));
  const gone = cli("--page", join(TMP, "no-such-page.html"), "--out", badOut);
  check("a page file that is not there: exit 1 with one sentence, nothing written", gone.status === 1 && !existsSync(badOut) && /REFUSED - 1 problem\(s\)/.test(gone.stderr) && /the page file could not be read/.test(gone.stderr), gone.stderr);
  check("an option the command does not know: exit 2", cli("--deploy").status === 2);
  let thrown = null; try { await bundleDashboard({ page: badPage }); } catch (e) { thrown = e; }
  check("used as a module, the bundler throws the same list instead of returning a bundle", thrown !== null && Array.isArray(thrown.problems) && thrown.problems.length === 3);

  section("1b. every refusal, proven on the fixture page and on " + PAGE_NAME);
  for (const [what, spoil, want] of CASES) {
    const tell = (name, html) => { let p; try { p = inspectPage(spoil(html)).problems; } catch (e) { return name + ": " + e.message; }
      const lines = problemLines(p); return lines.some((l) => want.test(l)) && lines.every((l) => l.length > 20 && !l.includes("\n")) ? "" : name + " said: " + (lines.join(" | ") || "nothing"); };
    const wrong = [tell("the fixture page", GOOD), tell("the real page", HTML)].filter(Boolean);
    check("refused: " + what, wrong.length === 0, wrong.join(" ;; "));
  }
  // (12/10/2026, after the review) The "name that belongs to the site" cases above are made from the bundler's OWN list, so a
  // name taken off that list would simply not be tried - and nothing would fail. The names are therefore written here as well.
  { const NAMES = ["ehpa-palette", "ehpa-win", "ehpa-feed-win", "ehpa-recon-filter", "ehpa-db-coll", "ehpa-signout-pending", "ehpa-session", "better-auth.message", "data-ehpa-shim", "ehpa-apps"];
    check("the bundler's list of the site's names (SITE_KEYS) is the list written in this test, name for name (" + NAMES.length + ": the storage keys, the session's channel, the sign-in client's note, the mark on <html> and \"ehpa-apps\", the id of the Applications link) - a name taken off the bundler's list fails here",
      same([...SITE_KEYS].sort(), [...NAMES].sort()), "not on the bundler's list: " + (NAMES.filter((k) => !SITE_KEYS.includes(k)).join() || "none") + "; not in this test: " + (SITE_KEYS.filter((k) => !NAMES.includes(k)).join() || "none")); }
  // a block that does not read says so, and only that: no sentence about what the unread block "never" does
  { const cut = [GOOD, HTML].map((h) => problemLines(inspectPage(inScript("var s='" + END + "';")(h)).problems));
    check("a </script> inside a text of the script: two sentences - the block does not read as JavaScript, and why (with what to write instead) - and no sentence about a page that \"never\" asks or reads",
      cut.every((l) => l.length === 2 && /does not read as JavaScript/.test(l[0]) && /a <\/script> that closes nothing/.test(l[1]) && !l.some((x) => /never (calls|reads)/.test(x))), cut.map((l) => l.join(" | ")).join(" ;; ")); }
  section("1b'. what the page may do: each of these is accepted, on the fixture page and on " + PAGE_NAME);
  for (const [what, change, also] of ALLOWED) {
    const tell = (name, html) => { let r; try { r = inspectPage(change(html)); } catch (e) { return name + ": " + e.message; }
      return r.problems.length ? name + " said: " + problemLines(r.problems).join(" | ") : also && !also(r) ? name + ": accepted, but the bundler made something else of it (" + r.scripts.length + " blocks, the last: " + JSON.stringify(String(r.scripts.at(-1)).slice(0, 60)) + ")" : ""; };
    const wrong = [tell("the fixture page", GOOD), tell("the real page", HTML)].filter(Boolean);
    check("accepted: " + what, wrong.length === 0, wrong.join(" ;; "));
  }
  // the bundler's check of its own work: a page it accepts never leaves a "<script" in the html that is not one of the site's tags
  { const made = [GOOD, HTML, ...ALLOWED.map(([, change]) => change(GOOD))].map((h) => inspectPage(h)).filter((r) => !r.problems.length);
    const tagsOf = (r) => [...r.parts.join("").matchAll(/<script[^>]*>/gi)].map((m) => m[0]);
    check("in everything the bundler accepted above (" + made.length + " pages) the html it made holds the site's script tags and not one \"<script\" more", made.length >= 8
      && made.every((r) => same(tagsOf(r), [SHIM_PATH, ...r.scripts.map((_x, i) => scriptPath(i + 1)), GUARD_PATH].map((u) => '<script src="' + u + '">'))), made.map((r) => tagsOf(r).length).join(",")); }

  // The Function carries the page as a generated file. scripts/bundle-function.mjs asks builtProblem() before it builds anything:
  // "" lets it go on, a sentence stops it. `out` is the bundle the command wrote above, from the page under test.
  section("1c. the Function is never bundled without the page, or with another version of it (scripts/bundle-function.mjs)");
  const sentence = (t) => t.length > 60 && !t.includes("\n") && /npm run build/.test(t);
  const fresh = builtProblem({ out, page: PAGE });
  check("a generated file made from the page as it is now: nothing to say, the Function may be bundled", fresh === "", fresh);
  const never = builtProblem({ out: join(TMP, "never-built.ts"), page: PAGE });
  check("no generated file: one sentence - the page has not been built, and what to run", sentence(never) && /has not been built: .*never-built\.ts is missing/.test(never), never);
  const spoiledFile = (name, change) => { const f = join(TMP, name); writeFileSync(f, change(text)); return builtProblem({ out: f, page: PAGE }); };
  const line = (constant) => new RegExp("^(export const " + constant + "\\b[^=\\n]*= )[^\\n]*;$", "m");
  const halves = [
    ["an empty generated file", spoiledFile("blank.ts", () => "")],
    ["a generated file without the site's script", spoiledFile("no-shim.ts", (t) => t.replace(line("DASH_SHIM_JS"), '$1"";'))],
    ["a generated file without the site's guard", spoiledFile("no-guard.ts", (t) => t.replace(line("DASH_GUARD_JS"), '$1"";'))],
    ["a generated file of a bundler that did not yet write the guard", spoiledFile("old-guard.ts", (t) => t.replace(line("DASH_GUARD_JS"), ""))],
    ["a generated file with another list of collections than the bundler serves", spoiledFile("other-list.ts", (t) => t.replace(line("DASH_COLLECTIONS"), '$1["status","payers"];'))],
    ["a generated file without the list of collections", spoiledFile("no-list.ts", (t) => t.replace(line("DASH_COLLECTIONS"), ""))],
    ["a generated file without the page's script blocks", spoiledFile("no-scripts.ts", (t) => t.replace(line("DASH_SCRIPTS"), "$1[];"))],
    ["a generated file without the page's html", spoiledFile("no-html.ts", (t) => t.replace(line("DASH_HTML"), '$1["","",""];'))],
    ["a generated file cut off in the middle", spoiledFile("cut.ts", (t) => t.slice(0, Math.floor(t.length / 2)))],
  ];
  for (const [what, said] of halves) check(what + ": one sentence - it does not hold the whole page, and what to run", sentence(said) && /does not hold the whole Main Dashboard page/.test(said), said || "nothing was said");
  const otherPage = join(TMP, "other-version.html");
  writeFileSync(otherPage, HTML.replace(/<\/body>/i, "<!-- a later version of the page -->\n</body>"));
  const otherSha = sha256(readFileSync(otherPage, "utf8")), older = builtProblem({ out, page: otherPage });
  check("a generated file made from another version of the page: one sentence with both fingerprints, and what to run",
    otherSha !== sha && sentence(older) && /was made from another version of the page/.test(older) && older.includes(sha.slice(0, 12)) && older.includes(otherSha.slice(0, 12)), older);
  const lost = builtProblem({ out, page: join(TMP, "no-such-page.html") });
  check("the page file is not there: one sentence - the built copy cannot be checked against it", lost.length > 60 && !lost.includes("\n") && /page file cannot be read/.test(lost) && /cannot be checked/.test(lost), lost);
  // the command itself. DASH_PAGE names a version of the page this checkout's generated file cannot have been made from (and on a
  // fresh checkout there is no generated file at all), so the command must stop before it builds or writes anything.
  const dist = resolve(root, "dist/index.mjs"), stamp = () => (existsSync(dist) ? statSync(dist).mtimeMs : null), before = stamp();
  const fn = spawnSync(process.execPath, [resolve(here, "bundle-function.mjs")], { cwd: root, encoding: "utf8", env: { ...process.env, DASH_PAGE: otherPage } });
  const fnSaid = (fn.stderr || "").trim();
  check("scripts/bundle-function.mjs itself stops there: exit 1, one sentence that says what to run, nothing built and nothing written to dist/",
    fn.status === 1 && /^bundle-function: /.test(fnSaid) && fnSaid.split("\n").length === 1 && /(is missing|another version of the page)/.test(fnSaid) && /npm run build/.test(fnSaid) && (fn.stdout || "") === "" && stamp() === before,
    "exit " + fn.status + " | " + fnSaid + " | " + fn.stdout);
  // Should an empty page bundle reach a Function all the same (a file made by hand, a deploy that went around the build), the site
  // says so instead of serving an empty page: the real Function, built here in memory with an empty bundle.
  const wrote = [], keep = { error: console.error, warn: console.warn };
  console.error = (...a) => { wrote.push(format(...a)); }; console.warn = () => {};
  let answers;
  try {
    const bare = await buildFunction(moduleText({ sha: "", parts: ["", "", ""], scripts: [], shim: "", guard: "" }), "/* the hub's script is not needed here */", "https://auth.invalid/neondb/auth");
    globalThis.__MAINDASH__ = { sql: [], pending: [], users: {}, source: SOURCE, fail: false, jwks: { keys: [] }, answer: () => [] };
    const get = async (path) => { const r = await bare.fetch(new Request("http://site.invalid" + path)), whole = await r.text(); return { status: r.status, text: whole.slice(0, 200), guarded: guardedBy(headersOf(r), "https://auth.invalid"), type: r.headers.get("content-type") || "", whole: whole.length <= 2000 ? whole : "" }; };
    answers = { page: await get("/dashboard"), shim: await get(SHIM_PATH), guard: await get(GUARD_PATH), block: await get(scriptPath(1)), health: await get("/health"), figures: await get("/api/dash"), asked: globalThis.__MAINDASH__.sql.length };
  } finally { console.error = keep.error; console.warn = keep.warn; }
  const sorry = "The Main Dashboard page is missing from this build of the site.";
  check("a Function built with an empty page bundle says so: /dashboard, its script and its guard answer 503 with that one sentence - never an empty page; the rest of the site is served and /api/dash stays behind the gate",
    answers.page.status === 503 && answers.page.whole.includes("<p>" + sorry + "</p>") && answers.shim.status === 503 && answers.shim.text === sorry && answers.guard.status === 503 && answers.guard.text === sorry
    && answers.block.status === 404 && answers.health.status === 200 && answers.figures.status === 401 && answers.asked === 0, JSON.stringify(answers));
  // (12/10/2026, after the review) /dashboard is where the bare address sends a signed-in person: its 503 must leave a way on
  { const page = answers.page.whole, links = [...page.matchAll(/<a\b[^>]*>/g)].map((x) => x[0]), seen = page.replace(/<title>[^<]*<\/title>/, "").replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();
    check("... and the 503 of /dashboard is a small PAGE, not bare text: it carries ONE link, to the fixed address \"/#home\" (Applications - the practice's other applications and the Sign out button), so a signed-in person the bare address sent there has a way on; no script, no event handler, no form, nothing but the sentence and that line",
      /^text\/html\b/.test(answers.page.type) && /^<!doctype html>/i.test(page) && same(links, ['<a href="/#home">']) && />Applications<\/a>/.test(page) && !/<script|<form|<iframe|<img|\bon[a-z]+\s*=|javascript:/i.test(page)
      && seen === "The Main Dashboard cannot be shown " + sorry + " For the practice's other applications, and to sign out: Applications", answers.page.type + " | " + links.join(" ") + " | " + seen); }
  check("each of those answers - the 503s, the 404, the 200 and the 401 - carries the site's whole policy and its three other headers (no-store, nosniff, no-referrer)", Object.values(answers).every((a) => typeof a !== "object" || a.guarded === true), JSON.stringify(answers));
  check("and the Function's log says what is missing and what to run", wrote.some((l) => /the generated page bundle is empty/.test(l) && /npm run build/.test(l)), wrote.join(" | ") || "nothing was logged");

  section("1d. this test's own switch: a run that needs the browser");
  // Without a browser on the computer part 3 is one SKIPPED line and the run passes. A deploy must not pass that way: it runs this
  // test with --need-browser. Tried here on this very file, with a name for Playwright that no computer has (DASH_PLAYWRIGHT).
  const self = (args) => spawnSync(process.execPath, [fileURLToPath(import.meta.url), "--page", PAGE, ...args], { cwd: root, encoding: "utf8", env: { ...process.env, DASH_PLAYWRIGHT: "@ehpa/a-playwright-no-computer-has" } });
  const lenient = self(["--part", "browser"]), strict = self(["--part", "browser", "--need-browser"]), misuse = self(["--part", "shim", "--need-browser"]);
  check("with no browser on the computer the real-browser part is one SKIPPED line and the run passes (exit 0) - parts 1 and 2 decide",
    lenient.status === 0 && /\nSKIPPED the real-browser part: Playwright could not be loaded/.test(lenient.stdout) && /: 0 checks, 0 failed \(only: browser; SKIPPED the real-browser part\)/.test(lenient.stdout), "exit " + lenient.status + " | " + lenient.stdout.slice(-400));
  check("the same run told that it needs the browser (--need-browser, as the deploy tells it) FAILS: exit 1, and the reason in a FAIL line - not a SKIPPED one",
    strict.status === 1 && /\nFAIL the page was opened in a real browser \(--need-browser[^\n]*Playwright could not be loaded/.test(strict.stdout) && /: 1 checks, 1 failed \(only: browser\)/.test(strict.stdout) && !/SKIPPED/.test(strict.stdout), "exit " + strict.status + " | " + strict.stdout.slice(-400));
  check("--need-browser together with a --part that leaves the browser out is refused before anything runs (exit 2)", misuse.status === 2 && /--need-browser asks for the real-browser part/.test(misuse.stderr) && misuse.stdout === "", "exit " + misuse.status + " | " + misuse.stderr.slice(0, 300));
  return seen;
}

// ============================================================================================================================================
// 2. THE SITE'S SCRIPT FOR THE PAGE (src/client/dashshim.ts) IN A STAND-IN BROWSER
// ============================================================================================================================================
const PENDING = "ehpa-signout-pending", AUTH_TOKEN_URL = "https://auth.invalid/neondb/auth/token";
const UNCONFIRMED = "This page is cleared, but the sign-in service did not confirm the sign-out, so this browser may still hold the session. It is closed as soon as the service can be reached. Close the browser if you are leaving this computer.";
const CONFIRMED = "The sign-out is confirmed now.";
const AUTH_STANDIN = { name: "auth stand-in", setup(bd) {
  bd.onResolve({ filter: /^@neon\/auth$/ }, (a) => ({ path: a.path, namespace: "auth-stub" }));
  bd.onLoad({ filter: /.*/, namespace: "auth-stub" }, () => ({ contents: "export function createAuthClient() { return globalThis.__AUTH__; }", loader: "js" }));
} };
// everything any stand-in tab put in an address, in storage, in the console, on the session channel or on the page
const SEEN = { urls: [], stored: [], said: [], posted: [], shown: [], navs: [], notices: [] };
const plain = (snap) => ({ size: snap.size, empty: snap.empty, n: snap.docs.length, id: snap.docs[0] ? snap.docs[0].id : null, data: snap.docs[0] ? JSON.parse(JSON.stringify(snap.docs[0].data())) : null });

// One tab: a stand-in window, document, storage, session channel, sign-in client and fetch around the shipped script, and a clock
// that only moves when the test says so. o: { session, via, polite, broken, authDown, serviceStatus, signOutOk, signOutHangs, stored, loading, firstId,
// noShim (the site's script never arrived: nothing is run until the test runs something with T.run),
// header ("row": the page's header #bar with its controls row and the Refresh button, as the page file has it - the default;
// "bar": the header without a controls row; "plain": a <header> that is not #bar; "none": no header at all),
// noWatcher (a browser that cannot tell a script when the page changes) }
function openTab(SHIM, o = {}) {
  let now = Date.parse(NOW), nextId = o.firstId || 1, tokens = 0;
  const timers = new Map(), winListeners = [], docListeners = [], channels = [];
  const T = { calls: [], dash: [], docs: docs(), stored: [], posted: [], said: [], navs: [], reloads: 0, uncaught: [], cleared: 0,
    auth: { session: o.session !== false, via: o.via || "client", polite: Boolean(o.polite), broken: Boolean(o.broken), down: Boolean(o.authDown), serviceStatus: o.serviceStatus || 0, signOutOk: o.signOutOk !== false, signOutHangs: Boolean(o.signOutHangs), tokenCalls: 0, signOutCalls: 0 } };
  const mint = () => "SECRET-TOKEN-" + ++tokens;
  // The sign-in client's stand-in behaves as the real Neon Auth client does (its code, and part 3 with the real one):
  //   via "client"   - nothing cached, as on /dashboard: with a session the token comes back as { data: { token } };
  //   via "fallback" - a session it has cached, as in the hub: the cached session comes back, with no token in it;
  //   the service refuses (no session: 401) or fails (serviceStatus, 503): the client THROWS an error that carries the status -
  //   unless "polite", a client that answers { data: null, error } instead, as such clients usually do. Both must end the same way.
  //   "broken": the client throws although the service has a session.
  const status = () => T.auth.serviceStatus || (T.auth.session ? 0 : 401);
  const auth = {
    token: async () => { T.auth.tokenCalls++;
      if (T.auth.down) throw new TypeError("Failed to fetch");
      if (T.auth.broken) throw new Error("the client failed by itself");
      if (T.auth.via === "fallback") return { data: { session: { id: "kept" }, user: { id: "u-owner" } }, error: null };
      if (!status()) return { data: { token: mint() }, error: null };
      if (T.auth.polite) return { data: null, error: { status: status() } };
      throw Object.assign(new Error("HTTP " + status()), { status: status(), statusText: "", error: { status: status() } }); },
    signOut: async () => { T.auth.signOutCalls++; if (T.auth.signOutHangs) return new Promise(() => {}); if (!T.auth.signOutOk) return { data: null, error: { message: "not now" } }; T.auth.session = false; return { data: { success: true }, error: null }; },
    getSession: async () => ({ data: T.auth.session ? { user: { email: "owner@invalid.test" } } : null }),
  };
  // the website and the sign-in service's token address; every other address is a failure of the test
  const answer = (a, init) => {
    if (a === "down") return Promise.reject(new TypeError("Failed to fetch"));
    if (a === "hang") return new Promise((_res, rej) => { init.signal?.addEventListener("abort", () => rej(new DOMException("The request was stopped", "AbortError"))); });
    if (a.gate) return a.gate.then(() => answer(a.then, init));
    if (a.status && a.status !== 200) return Promise.resolve(new Response(a.text ?? "{}", { status: a.status }));
    if (a.text !== undefined) return Promise.resolve(new Response(a.text, { status: 200 }));
    return Promise.resolve(new Response(JSON.stringify({ read_at: new Date(now).toISOString(), page_sha: "of-the-test", collections: a.docs }), { status: 200, headers: { "content-type": "application/json" } }));
  };
  const fetchStub = (url, init = {}) => {
    const u = String(url); SEEN.urls.push(u);
    T.calls.push({ url: u, authorization: (init.headers && init.headers.authorization) || "", cache: init.cache || "", credentials: init.credentials || "", signal: init.signal || null });
    if (u === AUTH_TOKEN_URL) {
      if (T.auth.down) return Promise.reject(new TypeError("Failed to fetch"));
      if (T.auth.serviceStatus) return Promise.resolve(new Response("", { status: T.auth.serviceStatus }));
      return Promise.resolve(T.auth.session ? new Response(JSON.stringify({ token: mint() }), { status: 200 }) : new Response("{}", { status: 401 }));
    }
    if (u !== "/api/dash") return Promise.resolve(new Response("not found", { status: 404 }));
    return answer(T.dash.length ? T.dash.shift() : { docs: T.docs }, init);
  };
  // timers on the test's clock (whole numbers as ids, as in a browser - from 1, or from o.firstId). A script that stops timers by
  // counting through their numbers is stopped here, so that it shows as a failure and not as a test that never ends.
  const setT = (f, ms, every) => { const id = nextId++; timers.set(id, { f, at: now + Math.max(0, Number(ms) || 0), every: every ? Math.max(1, Number(ms) || 0) : 0 }); return id; };
  const clearT = (id) => { if (++T.cleared > 100_000) throw new Error("the script stops timers by counting through their numbers"); timers.delete(id); };
  T.flush = async () => { for (let i = 0; i < 30; i++) await new Promise((r) => setImmediate(r)); };
  T.advance = async (ms) => { const end = now + ms; await T.flush();
    for (;;) { const due = [...timers.entries()].filter(([, t]) => t.at <= end).sort((a, b) => a[1].at - b[1].at || a[0] - b[0])[0]; if (!due) break;
      const [id, t] = due; now = Math.max(now, t.at); if (t.every) t.at = now + t.every; else timers.delete(id);
      try { t.f(); } catch (e) { T.uncaught.push(e); }
      await T.flush(); }
    now = end; await T.flush(); };
  T.jump = (ms) => { now += ms; };   // the clock moves and no timer runs: a computer that slept
  // the document: just enough of one for the script - <html> with its two attributes and a style, a body it can replace, elements it can build
  // an element that is appended somewhere leaves the place it was in, as in a browser
  const adopt = (parent, k) => { for (const x of k) { if (x.parent) x.parent.kids = x.parent.kids.filter((y) => y !== x); x.parent = parent; parent.kids.push(x); } };
  const toFront = (parent, k) => { adopt(parent, k); parent.kids = [...k, ...parent.kids.filter((x) => !k.includes(x))]; };
  class El {
    constructor(tag) { this.tag = tag; this.kids = []; this.attrs = {}; this.own = ""; this.id = ""; this.className = ""; this.hidden = false; }
    set textContent(v) { this.own = String(v); this.kids = []; }
    get textContent() { return this.own + this.kids.map((k) => k.textContent).join(""); }
    get childNodes() { return this.kids; }
    get firstElementChild() { return this.kids[0] || null; }
    get lastElementChild() { return this.kids[this.kids.length - 1] || null; }
    setAttribute(k, v) { this.attrs[k] = String(v); }
    getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
    append(...k) { adopt(this, k); }
    prepend(...k) { toFront(this, k); }
  }
  const find = (list, id) => { for (const e of list) { if (e.id === id) return e; const f = find(e.kids || [], id); if (f) return f; } return null; };
  const everything = function* (list) { for (const e of list) { yield e; yield* everything(e.kids || []); } };
  // The page as the page file has it, as far as the site's script looks at it: #cock with the header #bar in it, the controls
  // row (class "ctl") in the header and the Refresh button in the row. T.el(tag, { id, cls, text }) builds one more element.
  T.el = (tag, a = {}) => { const e = new El(tag); if (a.id) e.id = a.id; if (a.cls) e.className = a.cls; if (a.text) e.textContent = a.text; return e; };
  const makeBody = (kind = o.header || "row") => { const body = { kids: [], get childNodes() { return this.kids; }, get firstElementChild() { return this.kids[0] || null; }, get lastElementChild() { return this.kids[this.kids.length - 1] || null; },
      append(...k) { adopt(this, k); }, prepend(...k) { toFront(this, k); },
      replaceChildren(...k) { this.kids = []; adopt(this, k); SEEN.shown.push(k.map((e) => e.textContent).join(" "));
        // every notice any tab of this part puts on a page is written down: why, where its link goes, its small last line
        // (after the review: and its second link, where it has one)
        for (const e of k) if (e.id === "ehpa-ended") SEEN.notices.push({ why: e.getAttribute("data-why"), href: find([e], "ehpa-ended-link").getAttribute("href"), foot: e.kids[3].textContent, apps: find([e], "ehpa-ended-apps") ? find([e], "ehpa-ended-apps").getAttribute("href") : null,
          links: [...everything([e])].filter((x) => x.tag === "a").length }); } };
    const cock = { id: "cock", kids: [], textContent: "the page with its figures" }; adopt(body, [cock]);
    if (kind !== "none") { const bar = T.el("header", kind === "plain" ? {} : { id: "bar" }); adopt(cock, [bar]);
      if (kind === "row") { const row = T.el("div", { cls: "ctl" }); row.append(T.el("button", { id: "refresh", text: "Refresh" })); bar.append(row); } }
    return body; };
  const attrs = { "data-auth-url": "https://auth.invalid/neondb/auth", "data-idle-minutes": o.idleMinutes || "30" };
  const style = { props: {}, setProperty(k, v) { this.props[k] = String(v); }, removeProperty(k) { delete this.props[k]; } };
  const listen = (list) => (type, f, opts) => { list.push({ type, f, capture: opts === true || Boolean(opts && opts.capture) }); };
  const document = { documentElement: { getAttribute: (k) => attrs[k] ?? null, setAttribute: (k, v) => { attrs[k] = String(v); }, style }, readyState: o.loading ? "loading" : "complete", hidden: false,
    body: o.loading ? null : makeBody(), fonts: { ready: Promise.resolve() }, addEventListener: listen(docListeners), createElement: (tag) => new El(tag),
    getElementById: (id) => (document.body ? find(document.body.kids, id) : null),
    // the two questions the site's script asks of the page, and no other: where the controls row is, and whether there is a header
    querySelector: (sel) => { const all = document.body ? [...everything(document.body.kids)] : [];
      if (sel === "#bar .ctl") { const bar = all.find((e) => e.id === "bar"); return (bar && [...everything(bar.kids || [])].find((e) => String(e.className || "").split(/\s+/).includes("ctl"))) || null; }
      if (sel === "header") return all.find((e) => e.tag === "header") || null;
      throw new Error("the stand-in document was asked something the site's script is not known to ask: querySelector(" + JSON.stringify(sel) + ")"); } };
  T.document = document; T.makeBody = makeBody;
  // what a browser tells a script that watches the page for changes (MutationObserver). T.changed() says "something on the page
  // changed" to every watcher that is still watching; T.watchers lists them all
  T.watchers = [];
  class Watcher { constructor(f) { this.f = f; this.on = false; this.what = null; T.watchers.push(this); } observe(target, opts) { this.on = true; this.what = { target, opts }; } disconnect() { this.on = false; } takeRecords() { return []; } }
  T.changed = () => { for (const w of T.watchers) if (w.on) w.f([], w); };
  // the link the site's script adds to the page's header, as it stands in the document now (null: it is not in the document)
  T.apps = () => { const a = document.body ? find(document.body.kids, "ehpa-apps") : null; if (!a) return null; const up = a.parent, i = up.kids.indexOf(a);
    return { tag: a.tag, cls: a.className, text: a.textContent, href: a.getAttribute("href"), target: a.getAttribute("target"), title: a.getAttribute("title"), style: a.getAttribute("style"), attrs: Object.keys(a.attrs).sort().join(),
      inside: up === document.body ? "body" : up.id ? "#" + up.id : up.className ? "." + up.className : up.tag, first: i === 0, last: i === up.kids.length - 1, after: i > 0 ? up.kids[i - 1].id || up.kids[i - 1].tag : "", count: [...everything(document.body.kids)].filter((e) => e.id === "ehpa-apps").length }; };
  // an event as the browser hands it out: the window's capturing listeners first, then - unless one of them stopped it - everyone else
  T.fire = (type, props = {}) => { const ev = { type, stopped: false, stopImmediatePropagation() { this.stopped = true; }, stopPropagation() {}, preventDefault() {}, ...props };
    for (const l of winListeners.filter((x) => x.type === type && x.capture)) { if (ev.stopped) break; l.f(ev); }
    for (const l of [...docListeners, ...winListeners.filter((x) => !x.capture)].filter((x) => x.type === type)) { if (ev.stopped) break; l.f(ev); }
    return ev; };
  const store = new Map(Object.entries(o.stored || {}));
  const localStorage = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => { store.set(k, String(v)); T.stored.push([k, String(v)]); SEEN.stored.push([k, String(v)]); },
    removeItem: (k) => { store.delete(k); T.stored.push([k, null]); SEEN.stored.push([k, null]); } };
  T.flag = () => (store.has(PENDING) ? store.get(PENDING) : null);
  // the tab's other storage: the script must never use it, so every touch is written down like a write
  const noted = (what) => (k, v) => { T.stored.push(["sessionStorage." + what, String(k), v === undefined ? null : String(v)]); SEEN.stored.push(["sessionStorage." + what, String(k)]); return null; };
  const sessionStorage = { getItem: noted("getItem"), setItem: noted("setItem"), removeItem: noted("removeItem"), clear: noted("clear") };
  T.mark = () => attrs["data-ehpa-shim"] ?? null;   // the mark the site's script leaves on <html>
  class Channel { constructor(name) { this.name = name; this.heard = []; channels.push(this); } postMessage(m) { T.posted.push(m); SEEN.posted.push(m); } addEventListener(type, f) { if (type === "message") this.heard.push(f); } close() {} }
  T.hear = (data) => { for (const c of channels) for (const f of c.heard) f({ data }); };   // a message from another tab
  const location = { origin: "http://app.invalid", pathname: "/dashboard", reload() { T.reloads++; }, assign(u) { T.navs.push(String(u)); SEEN.navs.push(String(u)); }, replace(u) { T.navs.push(String(u)); SEEN.navs.push(String(u)); } };
  Object.defineProperty(location, "href", { get: () => "http://app.invalid/dashboard", set: (u) => { T.navs.push(String(u)); SEEN.navs.push(String(u)); } });
  const say = (...a) => { const line = format(...a); T.said.push(line); SEEN.said.push(line); };
  const ctx = { document, location, localStorage, sessionStorage, BroadcastChannel: Channel, fetch: fetchStub, Response, AbortController, DOMException, queueMicrotask, console: { log: say, info: say, warn: say, error: say, debug: say },
    setTimeout: (f, ms) => setT(f, ms, false), clearTimeout: clearT, setInterval: (f, ms) => setT(f, ms, true), clearInterval: clearT,
    addEventListener: listen(winListeners), removeEventListener() {}, __AUTH__: auth, __now: () => now };
  if (!o.noWatcher) ctx.MutationObserver = Watcher;
  ctx.window = ctx;
  vm.createContext(ctx);
  vm.runInContext("(function(){ var R = Date; globalThis.Date = class extends R { constructor(...a) { if (a.length) super(...a); else super(__now()); } static now() { return __now(); } }; })();", ctx);
  T.run = (code) => vm.runInContext(code, ctx);
  T.timers = () => timers.size;
  if (!o.noShim) T.run(SHIM);
  T.ctx = ctx; T.channels = channels;
  T.dashCalls = () => T.calls.filter((c) => c.url === "/api/dash");
  T.hidden = () => style.props.visibility === "hidden";
  // the notice, when it has taken the place of everything else in <body>
  T.notice = () => { const k = document.body ? document.body.kids : []; if (k.length !== 1 || k[0].id !== "ehpa-ended") return null; const box = k[0], link = find([box], "ehpa-ended-link"), more = find([box], "ehpa-ended-more"), second = find([box], "ehpa-ended-apps");
    return { why: box.getAttribute("data-why"), role: box.getAttribute("role"), head: box.kids[0].textContent, text: box.kids[1].textContent, href: link.getAttribute("href"), link: link.textContent, more: more.hidden ? "" : more.textContent, all: box.textContent,
      // the second link, where the notice has one: where it goes, what it says, the words before it in its line, and how many links the notice has in all
      apps: second ? second.getAttribute("href") : null, appsText: second ? second.textContent : "", appsLine: second ? second.parent.textContent : "", appsAttrs: second ? Object.keys(second.attrs).sort().join() : "", links: [...everything([box])].filter((x) => x.tag === "a").length }; };
  T.ended = () => T.hidden() || T.notice() !== null;
  // what the page does: use('db'), then one subscription per collection in the same moment
  T.subscribe = async (names = COLLECTIONS) => { const db = await ctx.claude.use("db"); const S = { db, got: {}, errs: {}, un: {} };
    for (const n of names) { S.got[n] = []; S.errs[n] = []; S.un[n] = db.collection(n).orderBy("at", "desc").limit(1).onSnapshot((snap) => { S.got[n].push(snap); }, (e) => { S.errs[n].push(e); }); }
    return S; };
  return T;
}

async function partShim() {
  section("2. the site's script for the page (src/client/dashshim.ts) in a stand-in browser");
  const SHIM = await buildShim([AUTH_STANDIN]), GUARD = await buildGuard();
  check("the script builds (the shipped, minified build; a stand-in takes the place of the Neon Auth client)", SHIM.length > 2000 && SHIM.length < 60_000, SHIM.length);
  check("the guard builds too: a small script that asks nothing of the network, of storage or of window.claude", GUARD.length > 300 && GUARD.length < 6000 && !/fetch|XMLHttpRequest|localStorage|sessionStorage|cookie|claude|BroadcastChannel|setTimeout|setInterval/.test(GUARD), GUARD.length);
  const open = (o) => openTab(SHIM, o);
  const DOCS = docs(), MIN = 60_000;
  const all = (f) => COLLECTIONS.every(f);
  const told = (s) => COLLECTIONS.map((n) => s.got[n].length + "/" + s.errs[n].length).join(" ");

  // -- subscribe, Refresh
  { const t = open(); t.docs.cred = null; const s = await t.subscribe(); await t.flush();
    const calls = t.dashCalls();
    check("five subscriptions made in the same moment are served by ONE request to /api/dash", calls.length === 1 && t.calls.length === 1, t.calls.map((c) => c.url).join(", "));
    check("the request carries the session token in the Authorization header and nowhere else, asks for no stored copy, and its address is /api/dash and nothing more", calls[0]?.authorization === "Bearer SECRET-TOKEN-1" && calls[0].cache === "no-store" && calls[0].url === "/api/dash" && calls[0].credentials === "", JSON.stringify(calls[0]));
    check("each subscription is told once: the newest document of its collection with its id, not from a cache", all((n) => s.got[n].length === 1 && s.errs[n].length === 0)
      && ["status", "series", "lists", "amd"].every((n) => { const p = plain(s.got[n][0]); return p.size === 1 && p.n === 1 && !p.empty && p.id === DOCS[n].id && same(p.data, DOCS[n].data) && s.got[n][0].metadata.fromCache === false && s.got[n][0].docs[0].exists === true; }), told(s));
    check("a collection with nothing stored is told an empty snapshot (the page then says \"not captured yet\")", same(plain(s.got.cred[0]), { size: 0, empty: true, n: 0, id: null, data: null }), JSON.stringify(plain(s.got.cred[0])));
    const handed = s.got.status[0].docs[0].data(); handed.by = "changed by the page";
    check("a document is handed out as a fresh copy every time, and the snapshot itself cannot be changed", s.got.status[0].docs[0].data().by === "billing run" && Object.isFrozen(s.got.status[0]) && Object.isFrozen(s.got.status[0].docs) && Object.isFrozen(s.got.status[0].docs[0]));
    Object.values(s.un).forEach((u) => u()); const s2 = await t.subscribe(); await t.flush();
    check("subscribing again (the page's Refresh) asks /api/dash again and tells the new subscriptions, also when nothing changed", t.dashCalls().length === 2 && all((n) => s2.got[n].length === 1 && s.got[n].length === 1), told(s2));
    check("the token is asked for once and reused (it is kept in memory for nine minutes)", t.auth.tokenCalls === 1 && t.dashCalls()[1].authorization === "Bearer SECRET-TOKEN-1", t.auth.tokenCalls); }

  // -- the answer can be read every way the page's own database lets it be read (a page that reads it another way than
  //    snap.docs[0].data() must not wait for ever): forEach, docChanges, get(field) - and the bundler's list of what an answer
  //    offers (OFFER, what it lets a page read) is exactly what the script hands out
  { const t = open(); t.docs.cred = null; const s = await t.subscribe(); await t.flush();
    const snap = s.got.status[0], doc = snap.docs[0], none = s.got.cred[0], keys = (x) => Object.keys(x).sort(), sorted = (a) => [...a].sort();
    check("an answer offers exactly what the bundler lets a page read: " + OFFER.answer.join(", ") + "; a document " + OFFER.document.join(", ") + "; metadata " + OFFER.metadata.join(", ") + "; a change " + OFFER.change.join(", "),
      same(keys(snap), sorted(OFFER.answer)) && same(keys(doc), sorted(OFFER.document)) && same(keys(snap.metadata), sorted(OFFER.metadata)) && same(keys(doc.metadata), sorted(OFFER.metadata)) && same(keys(snap.docChanges()[0]), sorted(OFFER.change)),
      JSON.stringify([keys(snap), keys(doc), keys(snap.metadata), keys(snap.docChanges()[0] || {})]));
    const seenBy = []; const self = { mine: true }; let selfSeen = null; snap.forEach(function (d) { seenBy.push(d); selfSeen = this; }, self); let onNone = 0; none.forEach(() => { onNone++; });
    check("snap.forEach hands the function the one document (and the object it was told to run on); on an empty answer it is not called", seenBy.length === 1 && seenBy[0] === doc && selfSeen === self && onNone === 0, seenBy.length + " " + onNone);
    const trend = doc.get("columns.trend.at"); if (Array.isArray(trend)) trend.push("changed by the page");
    check("doc.get(field) reads one field by its name or by a dotted path - a fresh copy each time - and answers undefined where the document has none",
      doc.get("by") === "billing run" && doc.get("at") === DOCS.status.data.at && doc.get("columns.charge_review") === 17 && same(doc.get("columns.trend.at"), DOCS.status.data.columns.trend.at)
      && doc.get("nothing") === undefined && doc.get("columns.nothing.deeper") === undefined && doc.get("by.length") === undefined && doc.get("__proto__") === undefined && doc.get("constructor") === undefined, JSON.stringify([doc.get("by"), doc.get("columns.charge_review"), doc.get("by.length")]));
    const first = snap.docChanges(), firstNone = none.docChanges();
    check("snap.docChanges() of a first answer: the document was \"added\"; of an empty first answer: nothing", first.length === 1 && first[0].type === "added" && first[0].doc === doc && first[0].newIndex === 0 && first[0].oldIndex === -1 && Object.isFrozen(first[0]) && firstNone.length === 0, JSON.stringify(first.map((c) => c.type)));
    t.docs.status = { id: "20261207T1826Z", data: { ...DOCS.status.data, at: "2026-12-07T18:26:00Z" } }; t.docs.lists = { id: DOCS.lists.id, data: { ...DOCS.lists.data, as_of: "2026-12-07T18:00:00Z" } }; t.docs.amd = null;
    await t.advance(5 * MIN);
    const newer = s.got.status[1].docChanges(), edited = s.got.lists[1].docChanges(), gone = s.got.amd[1].docChanges();
    check("... of a later answer: a newer document is the old one \"removed\" and the new one \"added\"; the same document with other contents is \"modified\"; a document that is gone is \"removed\"",
      same(newer.map((c) => c.type + " " + c.doc.id), ["removed " + DOCS.status.id, "added 20261207T1826Z"]) && same(edited.map((c) => c.type + " " + c.doc.id), ["modified " + DOCS.lists.id]) && edited[0].doc.get("as_of") === "2026-12-07T18:00:00Z"
      && same(gone.map((c) => c.type + " " + c.doc.id), ["removed " + DOCS.amd.id]) && s.got.series.length === 1, JSON.stringify([newer, edited, gone].map((l) => l.map((c) => c.type))));
    // the three ways the reviews found a page could read its answer - each froze the page before ("Reading the database..." for ever)
    const db = await t.ctx.claude.use("db"), read = { each: null, field: null, changes: null };
    db.collection("series").orderBy("at", "desc").limit(1).onSnapshot((x) => { let d0 = null; x.forEach((d) => { if (!d0) d0 = d; }); read.each = d0 && d0.exists !== false ? d0.data().schema : null; });
    db.collection("series").orderBy("at", "desc").limit(1).onSnapshot((x) => { const d0 = x && x.docs && x.docs[0]; read.field = d0 ? d0.get("at") : null; });
    db.collection("series").orderBy("at", "desc").limit(1).onSnapshot((x) => { read.changes = x.docChanges().length; });
    await t.flush(); await t.advance(1);
    check("a page that reads its answer with snap.forEach, with doc.get('at') or with snap.docChanges() is served like one that reads snap.docs[0].data() - nothing throws", same(read, { each: DOCS.series.data.schema, field: DOCS.series.data.at, changes: 1 }) && t.uncaught.length === 0, JSON.stringify(read) + " " + t.uncaught.map((e) => e && e.message).join(" | ")); }

  // -- cancel; only what changed is told; the five-minute timer
  { const t = open(); const s = await t.subscribe(); s.un.series(); await t.flush();
    check("a subscription cancelled before the answer came is never called", s.got.series.length === 0 && s.errs.series.length === 0 && s.got.status.length === 1, told(s));
    await t.advance(5 * MIN - 1);
    const early = t.dashCalls().length;
    t.docs.status = { id: "20261207T1826Z", data: { ...DOCS.status.data, at: "2026-12-07T18:26:00Z", by: "a later run" } };
    await t.advance(1);
    check("with the tab in view /api/dash is asked again after five minutes, not before", early === 1 && t.dashCalls().length === 2, early + " then " + t.dashCalls().length);
    check("only the subscription whose document changed is told again; the cancelled one stays silent", s.got.status.length === 2 && plain(s.got.status[1]).data.by === "a later run" && plain(s.got.status[1]).id === "20261207T1826Z" && ["lists", "amd", "cred"].every((n) => s.got[n].length === 1) && s.got.series.length === 0, told(s));
    s.un.status(); t.docs.status = { id: "20261207T1926Z", data: { ...DOCS.status.data, at: "2026-12-07T19:26:00Z" } };
    await t.advance(5 * MIN);
    check("a subscription cancelled later is not told about the next change, while the others are still served", t.dashCalls().length === 3 && s.got.status.length === 2, told(s));
    ["lists", "amd", "cred"].forEach((n) => s.un[n]()); await t.advance(15 * MIN);
    check("with every subscription cancelled nothing more is asked", t.dashCalls().length === 3 && !t.ended(), t.dashCalls().length); }

  // -- a subscription made while a request is on its way
  { const t = open(); let release; const gate = new Promise((r) => { release = r; }); t.dash.push({ gate, then: { docs: t.docs } });
    const db = await t.ctx.claude.use("db"), got = { a: [], b: [] };
    db.collection("status").orderBy("at", "desc").limit(1).onSnapshot((x) => { got.a.push(x); }); await t.flush();
    db.collection("series").orderBy("at", "desc").limit(1).onSnapshot((x) => { got.b.push(x); }); await t.flush();
    const before = t.dashCalls().length + "/" + got.a.length + "/" + got.b.length;
    release(); await t.flush();
    check("a subscription made while a request is on its way is served by a request of its own time, never by an older answer", before === "1/0/0" && t.dashCalls().length === 2 && got.a.length === 1 && got.b.length === 1, before + " then " + t.dashCalls().length + "/" + got.a.length + "/" + got.b.length); }

  // -- a page function that throws
  { const t = open(); const db = await t.ctx.claude.use("db"), got = [], errs = []; let calls = 0;
    db.collection("status").orderBy("at", "desc").limit(1).onSnapshot(() => { calls++; throw new Error("a mistake in the page"); }, (e) => { errs.push(e); });
    db.collection("series").orderBy("at", "desc").limit(1).onSnapshot((x) => { got.push(x); });
    db.collection("lists").orderBy("at", "desc").limit(1).onSnapshot(() => { throw new Error("a mistake with no error function beside it"); });
    db.collection("amd").orderBy("at", "desc").limit(1).onSnapshot(() => { throw new Error("a mistake in the page"); }, () => { throw new Error("and a mistake in its error function"); });
    await t.flush(); await t.advance(1);
    check("a page function that throws does not stop the others, and the browser still reports each error as an uncaught one", got.length === 1 && t.uncaught.length === 4 && t.uncaught.filter((e) => /a mistake in the page/.test(String(e && e.message))).length === 2, got.length + " " + t.uncaught.map((e) => e && e.message).join(" | "));
    check("... and that subscription's error function is told once, in the site's fixed words ({ internal, \"The page could not show this answer\" }): the page's own error line shows instead of \"Reading the database\" for ever", same(errs, [{ code: "internal", message: "The page could not show this answer" }]), JSON.stringify(errs));
    t.docs.status = { id: "20261207T1826Z", data: { ...DOCS.status.data, at: "2026-12-07T18:26:00Z" } }; t.docs.series = { id: "20261207T1826Z", data: { ...DOCS.series.data, at: "2026-12-07T18:26:00Z" } };
    await t.advance(5 * MIN);
    check("after that the subscription is closed like any that failed (it hears nothing more until the page subscribes again), and the others are still served", calls === 1 && errs.length === 1 && got.length === 2 && !t.ended(), calls + " " + errs.length + " " + got.length); }

  // -- 401
  { const t = open(); t.dash.push({ status: 401 }); const s = await t.subscribe(); await t.flush();
    const c = t.dashCalls();
    check("401 from /api/dash: the token is dropped and the request is made once more with a fresh one", c.length === 2 && c[0].authorization === "Bearer SECRET-TOKEN-1" && c[1].authorization === "Bearer SECRET-TOKEN-2" && t.auth.tokenCalls === 2 && all((n) => s.got[n].length === 1) && !t.ended(), c.map((x) => x.authorization).join(", ")); }
  { const t = open(); t.dash.push({ status: 401 }, { status: 401 }); const s = await t.subscribe(); await t.flush();
    check("401 twice in a row (no session the website accepts): the page ENDS - what it drew is hidden at once, every subscription is told its collection is EMPTY (the page forgets whatever it holds), and no error line is drawn",
      t.hidden() && all((n) => s.got[n].length === 1 && same(plain(s.got[n][0]), { size: 0, empty: true, n: 0, id: null, data: null }) && s.errs[n].length === 0) && t.dashCalls().length === 2, told(s));
    await t.advance(1);
    const n = t.notice();
    check("... and the sign-in notice takes the place of the whole page: what happened, and a link to the hub - \"/?from=dashboard\", the address at which the hub stays where it is", n !== null && n.why === "nosession" && n.role === "status" && n.head === "Sign in to see the Main Dashboard" && n.href === "/?from=dashboard" && n.link === "Go to the sign-in page" && n.more === "" && !t.hidden(), JSON.stringify(n));
    check("the script sends the browser nowhere (the notice is a link a person follows - the two pages cannot bounce)", t.navs.length === 0 && t.reloads === 0);
    let heard = false; t.ctx.claude.use("db").then(() => { heard = true; }, () => { heard = true; });
    const before = t.calls.length, un = s.db.collection("status").orderBy("at", "desc").limit(1).onSnapshot(() => { heard = true; }, () => { heard = true; });
    await t.advance(40 * MIN);
    check("after the end use('db') never answers, a database object the page kept tells nothing, and the website is asked nothing more", heard === false && typeof un === "function" && t.calls.length === before, t.calls.length - before); }
  { const t = open(); const s = await t.subscribe(); await t.flush();
    Object.values(s.un).forEach((u) => u()); t.dash.push({ status: 401 }, { status: 401 }); const s2 = await t.subscribe(); await t.flush();   // the page's Refresh: it cancels, subscribes again - and still holds the figures of before
    check("a Refresh that ends in \"no session\": the new subscriptions - which never had an answer of their own - are told EMPTY too, so the page forgets the figures it still held from before",
      t.ended() && all((n) => s2.got[n].length === 1 && plain(s2.got[n][0]).empty && s2.errs[n].length === 0 && s.got[n].length === 1 && !plain(s.got[n][0]).empty), told(s2));
    await t.advance(1);
    check("... and the notice says the session has ended (figures had been shown)", t.notice() !== null && t.notice().why === "expired", JSON.stringify(t.notice())); }

  // -- 403
  { const t = open(); t.dash.push({ status: 403, text: JSON.stringify({ error: "this account is not allowed to see the practice data" }) }); const s = await t.subscribe(); await t.flush(); await t.advance(1);
    const n = t.notice();
    check("403 (an account that is not allowed, or never confirmed): the page ENDS with its own notice and a link home (\"/?from=dashboard\": the hub itself, where that account can sign out)", n !== null && n.why === "forbidden" && n.head === "This account is not allowed to see the practice data" && n.href === "/?from=dashboard" && n.link === "Go to the home page" && t.dashCalls().length === 1 && all((k) => s.got[k].length === 1 && plain(s.got[k][0]).empty && s.errs[k].length === 0) && t.navs.length === 0, JSON.stringify(n)); }

  // -- 500 and the other failures: the page's own error line, in the site's fixed words
  { const t = open(); const sentence = "the database answered with an error for the main dashboard"; t.dash.push({ status: 500, text: JSON.stringify({ error: sentence }) }); const s = await t.subscribe(); await t.flush();
    check("500: each subscription's error function is called once with { code, message } - \"internal\" and the site's own sentence, never the server's", all((n) => s.errs[n].length === 1 && s.got[n].length === 0 && same(Object.keys(s.errs[n][0]).sort(), ["code", "message"]) && s.errs[n][0].code === "internal" && s.errs[n][0].message === "The practice database answered with an error") && !t.ended(), JSON.stringify(s.errs.status));
    await t.advance(12 * MIN);
    check("after an error a subscription hears nothing more, and nothing is asked until the page subscribes again", t.dashCalls().length === 1 && all((n) => s.errs[n].length === 1 && s.got[n].length === 0), t.dashCalls().length);
    const s2 = await t.subscribe(); await t.flush();
    check("subscribing again after an error (Refresh) asks again and is served", t.dashCalls().length === 2 && all((n) => s2.got[n].length === 1 && s2.errs[n].length === 0), told(s2)); }
  for (const [what, reply, code, message] of [
    ["another failure of the website (502)", { status: 502, text: "Bad Gateway, said a proxy in its own words" }, "unavailable", "The website answered with an error"],
    ["an address the website does not have (404)", { status: 404, text: "not found" }, "unavailable", "The website answered with an error"],
    ["the network is down", "down", "unavailable", "The website could not be reached"],
    ["an answer that is not JSON", { text: "<html>a wall put in front of the site</html>" }, "data-loss", "The answer of the website could not be read"],
    ["an answer without collections", { text: JSON.stringify({ ok: true }) }, "data-loss", "The answer of the website could not be read"],
    ["collections that is a list", { text: JSON.stringify({ collections: [1, 2] }) }, "data-loss", "The answer of the website could not be read"],
  ]) { const t = open(); t.dash.push(reply); const s = await t.subscribe(); await t.flush();
    check(what + ": { " + code + ", \"" + message + "\" } to every subscription, the page stays", all((n) => s.errs[n].length === 1 && s.got[n].length === 0 && same(s.errs[n][0], { code, message })) && !t.ended() && t.dashCalls().length === 1, JSON.stringify(s.errs.status)); }
  { const t = open(); t.dash.push("hang"); const s = await t.subscribe(); await t.advance(19_999);
    const before = told(s);
    await t.advance(1);
    check("no answer within 20 seconds: { deadline-exceeded, \"The website did not answer in time\" }, and the request is stopped", before === "0/0 0/0 0/0 0/0 0/0" && all((n) => same(s.errs[n], [{ code: "deadline-exceeded", message: "The website did not answer in time" }])) && t.dashCalls()[0].signal.aborted === true && !t.ended(), before + " then " + JSON.stringify(s.errs.status)); }
  { const t = open(); const s = await t.subscribe([...COLLECTIONS, "elsewhere"]); await t.flush();
    check("a collection the website does not carry: { not-found, ... } for that subscription only", same(s.errs.elsewhere, [{ code: "not-found", message: "The website does not carry this collection" }]) && s.got.elsewhere.length === 0 && all((n) => s.got[n].length === 1 && s.errs[n].length === 0), JSON.stringify(s.errs.elsewhere)); }

  // -- the sign-in service
  { const t = open({ via: "fallback" }); const s = await t.subscribe(); await t.flush();
    const tokenAsk = t.calls.find((c) => c.url === AUTH_TOKEN_URL);
    check("when the sign-in client hands out no token, the token is asked for at the service's own token address (with the browser's session cookie), as the hub does", Boolean(tokenAsk) && tokenAsk.credentials === "include" && tokenAsk.authorization === "" && t.dashCalls()[0]?.authorization === "Bearer SECRET-TOKEN-1" && all((n) => s.got[n].length === 1), t.calls.map((c) => c.url).join(", ")); }
  for (const [what, o] of [["the sign-in client throws, as the real one does", { session: false }], ["a client that answers the refusal instead", { session: false, polite: true }], ["a client that still holds a session the service no longer knows", { session: false, via: "fallback" }]]) {
    const t = open(o); const s = await t.subscribe(); await t.flush(); await t.advance(1);
    const n = t.notice(), asks = t.calls.filter((c) => c.url === AUTH_TOKEN_URL);
    check("no session at the sign-in service (it answers 401; " + what + "): the page ENDS before /api/dash is ever asked", n !== null && n.why === "nosession" && t.dashCalls().length === 0 && asks.length === 1 && asks[0].credentials === "include" && all((k) => s.got[k].length === 1 && plain(s.got[k][0]).empty && s.errs[k].length === 0) && t.navs.length === 0, JSON.stringify(n) + " " + t.calls.map((c) => c.url).join(", ")); }
  for (const [what, o] of [["cannot be reached", { authDown: true }], ["answers 503 (the client throws)", { serviceStatus: 503 }], ["answers 503 (a client that answers the refusal)", { serviceStatus: 503, polite: true }], ["answers 503 (a client with a kept session)", { via: "fallback", serviceStatus: 503 }]]) {
    const t = open(o); const s = await t.subscribe(); await t.flush();
    check("the sign-in service " + what + ": that is an error line (\"The sign-in service did not answer\"), not the end of the page", all((n) => same(s.errs[n], [{ code: "unavailable", message: "The sign-in service did not answer" }]) && s.got[n].length === 0) && !t.ended() && t.dashCalls().length === 0, JSON.stringify(s.errs.status)); }
  { const t = open({ broken: true }); const s = await t.subscribe(); await t.flush();
    check("a sign-in client that fails by itself while the service has a session: the token of the plain request is used, and the figures are read", t.dashCalls().length === 1 && t.dashCalls()[0].authorization === "Bearer SECRET-TOKEN-1" && all((n) => s.got[n].length === 1 && s.errs[n].length === 0) && !t.ended(), t.calls.map((c) => c.url + " " + c.authorization).join(", ")); }

  // -- a refresh that fails while figures are shown: tried again twice before the page is told
  { const t = open(); const s = await t.subscribe(); await t.flush();
    t.dash.push("down", "down", "down");
    await t.advance(5 * MIN);
    const a = t.dashCalls().length + " " + told(s);
    await t.advance(19_999); const b = t.dashCalls().length; await t.advance(1);
    const c = t.dashCalls().length + " " + told(s);
    await t.advance(59_999); const d = t.dashCalls().length; await t.advance(1);
    check("a refresh that fails while figures are on screen is not told at once: it is tried again after 20 and after 60 more seconds", a === "2 1/0 1/0 1/0 1/0 1/0" && b === 2 && c === "3 1/0 1/0 1/0 1/0 1/0" && d === 3 && t.dashCalls().length === 4, [a, b, c, d, t.dashCalls().length].join(" | "));
    check("the third failure in a row reaches the page's error line (the figures it shows may be out of date)", all((n) => same(s.errs[n], [{ code: "unavailable", message: "The website could not be reached" }]) && s.got[n].length === 1) && !t.ended(), told(s)); }
  { const t = open(); const s = await t.subscribe(); await t.flush();
    t.dash.push("down"); await t.advance(5 * MIN);
    t.docs.amd = { id: "20261207T1305Z", data: { ...DOCS.amd.data, at: "2026-12-07T13:05:00Z" } }; await t.advance(20_000);
    const a = t.dashCalls().length + " " + told(s);
    t.dash.push("down", "down"); await t.advance(5 * MIN + 20_000);
    check("a retry that succeeds is simply the next answer (the changed document is delivered, no error was told), and the count of failures starts over", a === "3 1/0 1/0 1/0 2/0 1/0" && t.dashCalls().length === 5 && all((n) => s.errs[n].length === 0), a + " | " + t.dashCalls().length + " " + told(s)); }

  // -- the hidden tab, coming back into view, the connection coming back
  { const t = open(); await t.subscribe(); await t.flush();
    t.document.hidden = true; t.fire("visibilitychange"); await t.advance(6 * MIN);
    const a = t.dashCalls().length;
    t.document.hidden = false; t.fire("visibilitychange"); await t.flush();
    const b = t.dashCalls().length;
    t.document.hidden = true; t.fire("visibilitychange"); await t.advance(10_000); t.document.hidden = false; t.fire("visibilitychange"); await t.flush();
    const c = t.dashCalls().length;
    t.document.hidden = true; t.fire("visibilitychange"); await t.advance(25_000); t.document.hidden = false; t.fire("visibilitychange"); await t.flush();
    const d = t.dashCalls().length;
    await t.advance(31_000); t.fire("online"); await t.flush();
    check("a hidden tab asks nothing when its five minutes are up, and asks at once when it comes back into view", a === 1 && b === 2, a + " " + b);
    check("coming back into view asks again only when the last answer is older than 30 seconds; the connection coming back counts the same", c === 2 && d === 3 && t.dashCalls().length === 4, [c, d, t.dashCalls().length].join(" ")); }

  // -- the session ends while figures are shown
  { const t = open(); const s = await t.subscribe(); await t.flush();
    t.dash.push({ status: 401 }, { status: 401 }); await t.advance(5 * MIN);
    check("the session ends while figures are on screen: every subscription is told its collection is EMPTY, so the page itself forgets its figures", all((n) => s.got[n].length === 2 && same(plain(s.got[n][1]), { size: 0, empty: true, n: 0, id: null, data: null }) && s.errs[n].length === 0) && t.ended(), told(s));
    await t.advance(1);
    const n = t.notice();
    check("... and the page is replaced by the notice \"The session has ended\" with the link to the hub (\"/?from=dashboard\")", n !== null && n.why === "expired" && n.head === "The session has ended" && n.href === "/?from=dashboard" && t.navs.length === 0 && !/figures$/.test(n.all), JSON.stringify(n)); }

  // -- the idle limit
  { const t = open(); const s = await t.subscribe(); await t.flush();
    await t.advance(30 * MIN - 1);
    const a = !t.ended() && t.dashCalls().length === 6 && t.auth.signOutCalls === 0;
    await t.advance(1);
    check("30 minutes without activity (the limit on <html>), not a second sooner: the page ends, the sign-out is noted in the flag, the other tabs are told \"out\" and the sign-in service is asked to end the session",
      a && t.ended() && same(t.posted, ["out"]) && t.auth.signOutCalls === 1 && same(t.stored[0], [PENDING, "1"]) && all((n) => plain(s.got[n].at(-1)).empty), a + " " + JSON.stringify(t.stored) + " " + t.auth.signOutCalls);
    await t.advance(1);
    const n = t.notice();
    check("... the notice says why, and with the sign-out confirmed the flag is cleared", n !== null && n.why === "idle" && n.head === "Signed out after 30 minutes without activity" && n.more === "" && t.flag() === null && same(t.stored.at(-1), [PENDING, null]), JSON.stringify(n) + " " + JSON.stringify(t.stored)); }
  { const t = open({ signOutOk: false }); await t.subscribe(); await t.flush(); await t.advance(30 * MIN + 1);
    const n = t.notice();
    const a = n !== null && n.why === "idle" && n.more === UNCONFIRMED && t.flag() === "1";
    t.auth.signOutOk = true; t.fire("online"); await t.flush();
    const m = t.notice();
    check("a sign-out the service did not confirm: the page is cleared all the same, says so in the hub's own words, keeps the flag - and finishes the sign-out when the connection is back", a && m.more === CONFIRMED && t.flag() === null && t.auth.signOutCalls === 2, JSON.stringify(n) + " / " + JSON.stringify(m) + " " + t.flag()); }
  { const t = open({ signOutHangs: true }); await t.subscribe(); await t.flush(); await t.advance(30 * MIN);
    const a = t.notice() === null || t.notice().more === "";
    await t.advance(10_000);
    check("a sign-out request that hangs counts as not confirmed after ten seconds", a && t.notice().more === UNCONFIRMED && t.flag() === "1", JSON.stringify(t.notice())); }
  { const t = open(); await t.subscribe(); await t.flush();
    await t.advance(20 * MIN); t.fire("click"); await t.advance(29 * MIN);
    const a = !t.ended();
    await t.advance(MIN + 1);
    check("activity starts the 30 minutes anew: the page ends 30 minutes after the last click - and the click was told to the other tabs of the site (\"seen\")", a && t.ended() && same(t.posted, ["seen", "out"]), a + " " + t.ended() + " " + t.posted.join()); }
  // -- activity is shared between the tabs of the site: a tab left alone must not sign out the tab someone is working in
  { const t = open(); await t.subscribe(); await t.flush();
    await t.advance(20 * MIN); t.hear("seen"); await t.advance(29 * MIN);
    const a = !t.ended() && t.auth.signOutCalls === 0;
    await t.advance(MIN + 1);
    check("\"seen\" on the session channel (someone is using another tab of the site) counts as activity here: this tab, left alone, does not sign anyone out at its own 30 minutes - it ends 30 minutes after the last \"seen\"", a && t.ended() && t.notice() === null ? true : a && t.ended(), a + " " + t.ended());
    check("... and when nobody used any tab for 30 minutes it signs out as before: the flag, \"out\" to the other tabs, the sign-in service", same(t.posted, ["out"]) && t.auth.signOutCalls === 1, t.posted.join() + " " + t.auth.signOutCalls); }
  { const t = open(); await t.subscribe(); await t.flush();
    for (const type of ["click", "keydown", "mousemove", "scroll", "touchstart"]) { t.fire(type); await t.advance(2000); }
    const a = t.posted.join();
    await t.advance(5001); t.fire("mousemove"); await t.advance(14_999); t.fire("mousemove");
    const b = t.posted.join();
    await t.advance(1); t.fire("keydown");
    check("a tab in use says \"seen\" at most once in 15 seconds, however much the mouse moves", a === "seen" && b === "seen,seen" && t.posted.join() === "seen,seen,seen" && !t.ended(), [a, b, t.posted.join()].join(" | ")); }
  { const t = open(); await t.subscribe(); await t.flush();
    t.hear("out"); await t.flush(); await t.advance(1);
    const calls = t.calls.length; t.hear("seen"); await t.advance(40 * MIN);
    check("after the page has ended a \"seen\" starts nothing: no timer, no request, no sign-out of its own", t.notice() !== null && t.notice().why === "tab" && t.calls.length === calls && t.auth.signOutCalls === 0 && t.posted.length === 0, t.calls.length - calls + " " + t.auth.signOutCalls); }
  for (const [what, act] of [["the first key press", (t) => t.fire("keydown")], ["the tab coming back into view", (t) => t.fire("visibilitychange")]]) {
    const t = open(); await t.subscribe(); await t.flush();
    t.jump(31 * MIN); act(t); await t.flush();
    check("a computer that slept past the limit (no timer ran): " + what + " signs out instead of starting a new count", t.ended() && t.auth.signOutCalls === 1 && same(t.posted, ["out"]), t.ended() + " " + t.auth.signOutCalls); }

  // -- a sign-out that was never confirmed keeps the page signed out
  { const t = open({ stored: { [PENDING]: "1" } }); await t.flush();
    const a = t.hidden() && t.auth.signOutCalls === 1 && t.calls.length === 0;
    let answered = false; t.ctx.claude.use("db").then(() => { answered = true; }, () => { answered = true; }); await t.advance(1);
    const n = t.notice();
    check("the flag of an unconfirmed sign-out is set when the page opens: nothing is asked of the website, the sign-out is finished first, and the page stays signed out",
      a && n !== null && n.why === "pending" && n.head === "This page stays signed out" && n.more === CONFIRMED && t.flag() === null && answered === false && t.dashCalls().length === 0, a + " " + JSON.stringify(n)); }
  { const t = open({ stored: { [PENDING]: "1" }, signOutOk: false }); await t.flush(); await t.advance(1);
    const n = t.notice();
    check("... and when the service still does not confirm, the flag stays and the notice says so", n !== null && n.why === "pending" && n.more === UNCONFIRMED && t.flag() === "1" && t.calls.length === 0, JSON.stringify(n)); }
  { const t = open({ stored: { [PENDING]: "1" }, loading: true }); await t.flush(); await t.advance(5);
    const a = t.hidden() && t.document.body === null;
    t.document.body = t.makeBody(); t.document.readyState = "interactive"; t.fire("DOMContentLoaded"); await t.flush(); await t.advance(1);
    check("ended while the page is still loading: everything stays hidden until the document is there, then the notice takes its place", a && t.notice() !== null && t.notice().why === "pending" && !t.hidden(), a + " " + JSON.stringify(t.notice())); }

  // -- a page that was ended as it loaded starts its own timers AFTER the end (the site's script is the page's first): none may ever tick
  { const t = open({ stored: { [PENDING]: "1" }, loading: true }); let ticks = 0, once = 0;
    const early = t.ctx.setInterval(() => { ticks++; }, MIN);   // the page's own script, right after the site's: its once-a-minute redraw ...
    t.ctx.setTimeout(() => { once++; }, 10_000);                 // ... and its ten-second "the database did not answer" timer
    await t.flush(); await t.advance(5);
    t.document.body = t.makeBody(); t.document.readyState = "interactive"; t.fire("DOMContentLoaded"); await t.flush(); await t.advance(1);
    const a = t.notice() !== null && t.notice().why === "pending";
    const late = t.ctx.setInterval(() => { ticks++; }, MIN), lateOnce = t.ctx.setTimeout(() => { once++; }, 1000);   // what a page asks for once the notice stands
    await t.advance(10 * MIN);
    check("a page ended as it loaded (the sign-out flag was set before /dashboard opened): the timers its own scripts start after the end - the once-a-minute redraw - never tick, ten minutes on; and a timer asked for once the notice stands is not started at all (it gets the number 0)",
      a && ticks === 0 && once === 0 && early > 0 && late === 0 && lateOnce === 0 && t.timers() === 0 && t.uncaught.length === 0, [a, "ticks " + ticks, "once " + once, early, late, lateOnce, "timers left " + t.timers()].join(" ")); }

  // -- a file of the page that did not arrive
  let unloadedWords = "";
  { const t = open();
    check("the site's script leaves its mark on <html> once it has started (data-ehpa-shim=\"on\"): the guard at the end of the page looks for it", t.mark() === "on", String(t.mark()));
    t.fire("error", { target: null }); t.fire("error", { message: "a mistake inside a script", target: t.ctx }); t.fire("error", { target: { tagName: "IMG", src: "http://app.invalid/picture.png" } });
    t.fire("error", { target: { tagName: "SCRIPT", src: "http://app.invalid/dashboard/guard.js" } }); t.fire("error", { target: { tagName: "SCRIPT", src: "http://app.invalid/dashboard/guard.js?again" } });
    await t.flush(); await t.advance(1);
    const a = !t.ended();
    const s = await t.subscribe(); await t.flush();
    t.fire("error", { target: { tagName: "SCRIPT", src: "http://app.invalid/dashboard/page-2.js" } }); await t.flush(); await t.advance(1);
    const n = t.notice(); unloadedWords = n ? n.all : "";
    check("one of the page's own files does not arrive (the browser reports the failed <script>): the page ENDS with \"The page did not load completely\" and a link that opens /dashboard again - half a page is never shown, and nobody is signed out. An error inside a script, a picture that failed and the guard's own file failing end nothing",
      a && n !== null && n.why === "unloaded" && n.role === "status" && n.head === "The page did not load completely" && n.href === "/dashboard" && n.link === "Open the Main Dashboard again" && n.more === "" && all((k) => plain(s.got[k].at(-1)).empty && s.errs[k].length === 0)
      && t.auth.signOutCalls === 0 && t.flag() === null && t.posted.length === 0 && t.navs.length === 0 && t.reloads === 0, a + " " + JSON.stringify(n));
    // (12/10/2026, after the review) the bare address of the site leads a signed-in person to /dashboard - so while the page cannot
    // be shown, the way to the practice's other applications and to Sign out must be on this notice
    check("... and that notice carries a SECOND link, the way to the hub while the Main Dashboard cannot be shown: \"Applications\", to the fixed address \"/#home\", after the words \"For the practice's other applications, and to sign out:\" - a plain link a person follows (an address, an id and a style on it, nothing else), and the notice has these two links and no third",
      n !== null && n.apps === "/#home" && n.appsText === "Applications" && n.appsLine === "For the practice's other applications, and to sign out: Applications" && n.appsAttrs === "href,style" && n.links === 2 && t.navs.length === 0, JSON.stringify(n));
    const calls = t.calls.length; let answered = false; t.ctx.claude.use("db").then(() => { answered = true; }); await t.advance(10 * MIN);
    check("... and after that end, too, nothing more is asked of the website and use('db') never answers", t.calls.length === calls && answered === false, t.calls.length - calls + " " + answered); }
  { const t = open(); t.fire("load"); await t.advance(4999);
    const a = !t.ended();
    await t.advance(2);
    const n = t.notice();
    check("a page that has loaded and, five seconds on, has not asked for one document (the script of the page that asks never ran) is ended the same way - not a moment sooner", a && n !== null && n.why === "unloaded" && n.href === "/dashboard" && n.apps === "/#home" && t.calls.length === 0 && t.auth.signOutCalls === 0, a + " " + JSON.stringify(n)); }
  { const t = open(); const s = await t.subscribe(); await t.flush(); t.fire("load"); await t.advance(6000);
    Object.values(s.un).forEach((u) => u()); await t.advance(10 * MIN);
    check("a page that did ask is left alone - also when it has cancelled every subscription since", !t.ended() && t.notice() === null, String(t.ended())); }

  // -- the guard: the page's LAST script, for the case that the site's own script is the file that never arrived
  { const t = open({ noShim: true });
    t.run(GUARD);
    const k = t.document.body.kids, kept = k[0], box = k[1] || { kids: [], getAttribute: () => null }, link = box.kids[2] && box.kids[2].kids[0];
    check("the site's script never ran (no mark on <html>): the guard puts everything the page drew out of sight - kept in the document, so the page's own redraw still finds its elements - and shows \"The page did not load completely\" with the link that opens /dashboard again",
      t.mark() === null && k.length === 2 && kept.hidden === true && kept.getAttribute("style") === "display:none" && kept.kids.map((x) => x.id).join() === "cock" && box.id === "ehpa-ended" && box.getAttribute("data-why") === "unloaded" && box.getAttribute("role") === "status"
      && box.kids[0].textContent === "The page did not load completely" && link && link.getAttribute("href") === "/dashboard" && link.textContent === "Open the Main Dashboard again", k.map((x) => x.id || x.tag).join());
    { const links = box.kids.length ? [...(function* walk(list) { for (const e of list) { yield e; yield* walk(e.kids || []); } })([box])].filter((x) => x.tag === "a").map((x) => [x.id, x.getAttribute("href"), x.textContent]) : [];
      check("... and the guard's notice carries the same second link (12/10/2026, after the review): Applications, to \"/#home\" - with the site's script missing there is no Applications link in any header, so this one is the way to the hub; the notice has these two links and no third",
        same(links, [["ehpa-ended-link", "/dashboard", "Open the Main Dashboard again"], ["ehpa-ended-apps", "/#home", "Applications"]]), JSON.stringify(links)); }
    check("... in the very words the site's script uses for it, and it asks nothing of anyone: no request, no storage, no message to other tabs, no timer, no address to go to", box.textContent === unloadedWords && unloadedWords.length > 80
      && t.calls.length === 0 && t.stored.length === 0 && t.posted.length === 0 && t.navs.length === 0 && t.reloads === 0 && t.timers() === 0 && t.said.length === 0, box.textContent + " | " + unloadedWords);
    t.run(GUARD);
    check("run a second time (a page that carried the tag twice) it covers the first notice with its own - still one visible notice", t.document.body.kids.length === 2 && t.document.body.kids[1].id === "ehpa-ended" && t.document.body.kids[0].kids.some((x) => x.id === "ehpa-ended"), t.document.body.kids.map((x) => x.id || x.tag).join()); }
  { const t = open({ noShim: true, loading: true }); t.document.body = t.makeBody();
    t.run(GUARD);
    t.document.body.append({ id: "late", kids: [], textContent: "html that follows the guard in the file" });
    const a = t.document.body.kids.map((x) => x.id || "kept").join();
    t.document.readyState = "interactive"; t.fire("DOMContentLoaded");
    const k = t.document.body.kids;
    check("html that follows the guard in the file is put out of sight too once the whole document is there, and the notice is not built a second time", a === "kept,ehpa-ended,late" && k.map((x) => x.id || "kept").join() === "kept,ehpa-ended" && k[0].kids.map((x) => x.id).join() === "cock,late", a + " -> " + k.map((x) => x.id || "kept").join()); }
  { const t = open(); const s = await t.subscribe(); await t.flush();
    t.run(GUARD); await t.flush(); await t.advance(1);
    check("with the site's script running (its mark is on <html>) the guard does nothing at all", t.document.body.kids.length === 1 && t.document.body.kids[0].id === "cock" && !t.ended() && all((n) => s.got[n].length === 1), t.document.body.kids.map((x) => x.id || x.tag).join()); }

  // -- a sign-out in another tab
  { const t = open(); const s = await t.subscribe(); await t.flush();
    t.hear("something else"); await t.flush();
    const a = !t.ended();
    t.hear("out"); await t.flush(); await t.advance(1);
    const n = t.notice();
    check("\"out\" on the session channel (a sign-out in another tab) ends the page: empty collections, the notice - and this tab asks the sign-in service nothing itself", a && n !== null && n.why === "tab" && n.head === "Signed out in another tab" && all((k) => plain(s.got[k].at(-1)).empty) && t.auth.signOutCalls === 0 && t.stored.length === 0 && t.posted.length === 0, a + " " + JSON.stringify(n)); }
  { const t = open(); await t.subscribe(); await t.flush();
    t.fire("storage", { key: "ehpa-palette", newValue: "plum" }); t.fire("storage", { key: PENDING, newValue: null }); await t.flush();
    const a = !t.ended();
    t.fire("storage", { key: PENDING, newValue: "1" }); await t.flush(); await t.advance(1);
    check("the sign-out flag appearing in storage (a browser without the channel) ends the page too; other stored things do not", a && t.notice() !== null && t.notice().why === "tab", a + " " + JSON.stringify(t.notice())); }

  // -- once the page has ended, nothing of it runs again
  { const t = open(); const heard = []; let ticks = 0;
    t.ctx.document.addEventListener("visibilitychange", () => { heard.push("visibilitychange"); }); t.ctx.document.addEventListener("pointerdown", () => { heard.push("pointerdown"); });
    t.ctx.setInterval(() => { ticks++; }, MIN);
    await t.subscribe(); await t.flush();
    t.fire("visibilitychange"); t.fire("pointerdown"); await t.advance(MIN);
    const a = heard.join() === "visibilitychange,pointerdown" && ticks === 1;
    t.hear("out"); await t.flush(); await t.advance(1);
    t.fire("visibilitychange"); t.fire("pointerdown"); t.fire("click"); await t.advance(10 * MIN);
    check("while the page runs its own listeners and timers work as always; once it has ended none of them hears an event or ticks again (it cannot redraw what was taken away)", a && heard.length === 2 && ticks === 1, a + " " + heard.join() + " " + ticks); }
  { const t = open({ firstId: 1e12 }); let ticks = 0, early = 0, late = 0;
    t.ctx.setInterval(() => { ticks++; }, MIN); t.ctx.setTimeout(() => { early++; }, 1000); t.ctx.setTimeout(() => { late++; }, 2 * MIN);
    t.ctx.clearTimeout(t.ctx.setTimeout(() => { late++; }, 3 * MIN));
    await t.subscribe(); await t.flush(); await t.advance(MIN);
    const a = ticks === 1 && early === 1 && late === 0, before = t.cleared;
    t.hear("out"); await t.flush();
    const used = t.cleared - before;
    await t.advance(10 * MIN);
    check("the end of the page stops exactly the timers that are still running - also where they are numbered from a trillion, as a test clock numbers them: it never counts through the numbers", a && ticks === 1 && late === 0 && used > 0 && used < 50 && t.notice() !== null && t.notice().why === "tab", a + " ticks " + ticks + " late " + late + " clear calls " + used); }

  // -- a copy of the page the browser kept
  { const t = open(); await t.subscribe(); await t.flush();
    t.fire("pageshow", { persisted: false });
    const a = t.reloads === 0 && !t.hidden();
    t.fire("pageshow", { persisted: true });
    check("a copy of the page the browser put back from its Back/Forward memory is hidden and read anew - the one reload the script makes, and no other navigation", a && t.reloads === 1 && t.hidden() && t.navs.length === 0, a + " " + t.reloads); }

  // -- the database object: the one chain and nothing else
  { const t = open(); const db = await t.ctx.claude.use("db"), claude = t.ctx.claude;
    const refused = (f) => { try { f(); return "allowed"; } catch (e) { return String(e && e.code) + ": " + String(e && e.message); } };
    const tries = [() => db.collection(42), () => db.collection("Not A Name"), () => db.collection("status").orderBy("at", "asc"), () => db.collection("status").orderBy("stamp", "desc"), () => db.collection("status").orderBy("at"),
      () => db.collection("status").orderBy("at", "desc").limit(2), () => db.collection("status").orderBy("at", "desc").limit("1"), () => db.collection("status").orderBy("at", "desc").limit(1).onSnapshot("not a function")].map(refused);
    check("the database object serves collection(name).orderBy('at','desc').limit(1).onSnapshot(next, error) and refuses any other value with invalid-argument", tries.every((m) => m.startsWith("invalid-argument: ")), tries.join(" | "));
    const q = db.collection("status"), o = q.orderBy("at", "desc"), l = o.limit(1);
    check("there is nothing else on it: no where(), get(), add(), set(), update(), delete(), doc() anywhere along the chain", same([db, q, o, l].map((x) => Object.keys(x).join()), ["collection", "orderBy", "limit", "onSnapshot"]) && [db, q, o, l].every((x) => Object.isFrozen(x)));
    const other = await claude.use("files");
    vm.runInContext("try { window.claude = { use: function () { return 'replaced'; } }; } catch (e) {} try { window.claude.use = function () { return 'replaced'; }; } catch (e) {}", t.ctx);
    check("window.claude offers use('db') and nothing else (any other capability answers with nothing), and a later script cannot replace it", other === null && Object.keys(claude).join() === "use" && t.ctx.claude === claude && t.ctx.claude.use("db") !== "replaced" && t.calls.length === 0); }

  // -- the way to the practice's other applications (12/10/2026). The bare address of the site leads to this page now, so the
  //    hub must be one click away from it whatever the documents hold: the site's script adds ONE link to the page's header, as
  //    the last item of its controls row - Applications, to "/#home" (an address at which the hub stays where it is).
  const APPS_LOOK = { tag: "a", cls: "btn", text: "Applications", href: "/#home", target: null, style: "text-decoration:none", attrs: "href,style,title" };
  const looks = (a) => a !== null && Object.entries(APPS_LOOK).every(([k, v]) => a[k] === v) && /other applications/.test(a.title) && /sign out/.test(a.title) && a.count === 1;
  { const t = open({ loading: true }); await t.flush();
    const w = t.watchers[0], a = t.apps() === null && t.watchers.length === 1 && w.on && w.what.opts.childList === true && w.what.opts.subtree === true;
    // the file arrives piece by piece: first the header without its controls row ...
    t.document.body = t.makeBody("bar"); t.changed();
    const b = t.apps() === null;
    // ... then the controls row, still empty ...
    const bar = t.document.getElementById("bar"), row = t.el("div", { cls: "ctl" }); bar.append(row); t.changed();
    const c = t.apps();
    // ... then the Refresh button, which the browser puts after whatever the row holds by then
    row.append(t.el("button", { id: "refresh", text: "Refresh" })); t.changed();
    const d = t.apps();
    check("the Applications link is put into the page's header the moment its controls row has been read from the file - while the file is still being read, before the page's own script has run and before anything is asked of the website. Until the row is there nothing is added (not even to the header: the row may be the next thing to arrive); what arrives in the row after the link ends up before it - the link is the LAST item, after Refresh",
      a && b && c !== null && c.inside === ".ctl" && d !== null && d.inside === ".ctl" && d.last && d.after === "refresh" && d.count === 1 && t.calls.length === 0 && t.auth.tokenCalls === 0 && t.navs.length === 0, JSON.stringify([a, b, c, d]));
    check("the link: <a class=\"btn\" id=\"ehpa-apps\" href=\"/#home\">Applications</a> - the page's own button look with the underline switched off, no target (the same tab), nothing else on it but a title in plain words: it opens the practice's other applications, and that is where to sign out",
      looks(d), JSON.stringify(d));
    t.document.readyState = "interactive"; t.fire("DOMContentLoaded");
    const e = t.apps();
    // the page draws its header again: a new controls row takes the place of the old one, and the link is gone with the old row
    const again = t.el("div", { cls: "ctl" }); again.append(t.el("button", { id: "refresh", text: "Refresh" })); bar.kids = []; bar.append(again);
    const gone = t.apps() === null;
    t.changed();
    const f = t.apps();
    check("the whole file read: still one link, still the last item. A page that draws its header again gets the link back as the last item of the new controls row at the next change of the page - it is never silently missing",
      looks(e) && e.inside === ".ctl" && e.last && gone && looks(f) && f.inside === ".ctl" && f.last && f.after === "refresh" && t.navs.length === 0, JSON.stringify([e, gone, f])); }
  { const seen = {};
    for (const kind of ["bar", "plain", "none"]) { const t = open({ loading: true, header: kind }); await t.flush();
      t.document.body = t.makeBody(); t.changed();
      const early = t.apps();
      t.document.readyState = "interactive"; t.fire("DOMContentLoaded");
      seen[kind] = { early, a: t.apps() }; }
    check("a page WITHOUT a controls row still gets the link, once its whole file has been read (not before: the row could still arrive): at the end of the header #bar; without that, at the end of its first <header>; and a page with no header at all gets it as the first thing on the page",
      ["bar", "plain", "none"].every((k) => seen[k].early === null && looks(seen[k].a)) && seen.bar.a.inside === "#bar" && seen.bar.a.last && seen.plain.a.inside === "header" && seen.plain.a.last && seen.none.a.inside === "body" && seen.none.a.first, JSON.stringify(seen)); }
  { const t = open({ loading: true, noWatcher: true }); await t.flush();
    t.document.body = t.makeBody();
    const a = t.apps() === null && t.watchers.length === 0;
    t.document.readyState = "interactive"; t.fire("DOMContentLoaded");
    const b = t.apps(), t2 = open(), c = t2.apps();
    check("a browser that cannot tell a script when the page changes gets the link when the whole file has been read; and a page that was already read when the site's script started has it at once - in both, the last item of the controls row",
      a && looks(b) && b.inside === ".ctl" && b.last && b.after === "refresh" && looks(c) && c.inside === ".ctl" && c.last && c.after === "refresh", JSON.stringify([a, b, c])); }
  { const t = open(); t.dash.push({ status: 500, text: JSON.stringify({ error: "the database answered with an error for the main dashboard" }) }); const s = await t.subscribe(); await t.flush();
    const a = looks(t.apps()) && !t.ended() && all((n) => s.errs[n].length === 1);
    const t2 = open(); for (const n of COLLECTIONS) t2.docs[n] = null; const s2 = await t2.subscribe(); await t2.flush();
    const b = looks(t2.apps()) && !t2.ended() && all((n) => plain(s2.got[n][0]).empty);
    check("the link does not depend on any data: it is there when /api/dash answers 500 (the page shows its error line) and when the database holds no document at all", a && b, a + " " + b); }
  { const t = open(); await t.subscribe(); await t.flush();
    const a = looks(t.apps());
    t.hear("out"); await t.flush();
    const off = t.watchers.every((w) => !w.on);
    await t.advance(1);
    const n = t.notice(), b = t.apps();
    // whatever still reaches the script after the end: a late word of the watcher, the document saying once more that it is whole
    for (const w of t.watchers) w.f([], w); t.fire("DOMContentLoaded"); await t.advance(MIN);
    check("when the page ends, the link goes away with everything else: the notice stands alone, the script has stopped watching the page, and nothing that happens later puts the link back",
      a && off && n !== null && n.why === "tab" && b === null && t.apps() === null && t.document.body.kids.length === 1 && t.navs.length === 0, JSON.stringify([a, off, n && n.why, b, t.apps()])); }
  { const t = open({ stored: { [PENDING]: "1" }, loading: true }); await t.flush(); await t.advance(5);
    t.document.body = t.makeBody(); for (const w of t.watchers) w.f([], w);
    const a = t.apps() === null && t.watchers.every((w) => !w.on);
    t.document.readyState = "interactive"; t.fire("DOMContentLoaded"); await t.flush(); await t.advance(1);
    check("a page that was ended as it loaded (a sign-out that was never confirmed) never gets the link: not when its controls row arrives, not when the file is whole - the notice is all there is",
      a && t.notice() !== null && t.notice().why === "pending" && t.apps() === null, a + " " + JSON.stringify(t.notice()) + " " + JSON.stringify(t.apps())); }

  // -- where the links of the notices go (12/10/2026): every notice any tab above put on a page was written down
  { const SIGN_IN = ["nosession", "expired", "idle", "tab", "pending"], kinds = [...new Set(SEEN.notices.map((n) => n.why))].sort();
    const hrefOf = (why) => [...new Set(SEEN.notices.filter((n) => n.why === why).map((n) => n.href))].join(" "), footOf = (why) => [...new Set(SEEN.notices.filter((n) => n.why === why).map((n) => n.foot))];
    check("of the " + SEEN.notices.length + " notices the script put on a page above - all seven kinds - the link of every sign-in notice and of \"not allowed\" is \"/?from=dashboard\" (the hub itself: with a \"?...\" part the hub stays where it is when it starts, so the two pages cannot hand a person back and forth); only \"The page did not load completely\" links to /dashboard; no notice links anywhere else",
      same(kinds, [...SIGN_IN, "forbidden", "unloaded"].sort()) && [...SIGN_IN, "forbidden"].every((w) => hrefOf(w) === "/?from=dashboard") && hrefOf("unloaded") === "/dashboard" && SEEN.notices.length > 20, kinds.map((k) => k + " -> " + hrefOf(k)).join(", "));
    // (after the review) the second link: only where the first one does not lead to the hub
    const secondOf = (why) => [...new Set(SEEN.notices.filter((n) => n.why === why).map((n) => n.apps + " (" + n.links + " links)"))].join(" ");
    check("... and a second link is on ONE kind of notice only: \"The page did not load completely\" carries Applications, to \"/#home\" (two links in all); every sign-in notice and \"not allowed\" has its one link and no other - that link already leads to the hub",
      secondOf("unloaded") === "/#home (2 links)" && [...SIGN_IN, "forbidden"].every((w) => secondOf(w) === "null (1 links)"), kinds.map((k) => k + " -> " + secondOf(k)).join(", "));
    const AFTER = "After signing in there, the Main Dashboard opens again by itself. If it does not, the Main Dashboard button at the top of the home page opens it.";
    check("the small last line of every sign-in notice says what is true now - after signing in there, the Main Dashboard opens again by itself (and names the Main Dashboard button for the case that it does not); \"not allowed\" says that the home page is where an account signs out and another signs in",
      SIGN_IN.every((w) => same(footOf(w), [AFTER])) && same(footOf("forbidden"), ["The home page is where an account signs out and another signs in."]) && SEEN.notices.every((n) => !/opens this page again/.test(n.foot)), JSON.stringify(Object.fromEntries(kinds.map((k) => [k, footOf(k)]))).slice(0, 600)); }

  // -- nothing leaks
  const tokenLike = /SECRET-TOKEN|Bearer/;
  check("in everything above (" + SEEN.urls.length + " requests) the only addresses asked are /api/dash and the sign-in service's token address - and no token is in any of them", SEEN.urls.length > 60 && SEEN.urls.every((u) => u === "/api/dash" || u === AUTH_TOKEN_URL), [...new Set(SEEN.urls)].join(", "));
  check("storage was written " + SEEN.stored.length + " times: the sign-out flag set to \"1\" or removed, and nothing else - never a token, never a figure; the tab's other storage (sessionStorage) was not touched once", SEEN.stored.length > 5 && SEEN.stored.every(([k, v]) => k === PENDING && (v === "1" || v === null)), JSON.stringify(SEEN.stored.filter(([k, v]) => !(k === PENDING && (v === "1" || v === null))).slice(0, 5)));
  check("the console got no line from the script, the session channel only the words \"out\" and \"seen\" (" + SEEN.posted.length + " messages), and no notice shows a token", SEEN.said.length === 0 && SEEN.posted.every((m) => m === "out" || m === "seen") && SEEN.posted.includes("out") && SEEN.posted.includes("seen") && SEEN.posted.length > 3 && SEEN.shown.length > 8 && SEEN.shown.every((x) => !tokenLike.test(x)),
    SEEN.said.slice(0, 3).join(" | ") + " " + [...new Set(SEEN.posted)].join());
  check("the script never set an address for the browser to go to: every notice and the Applications link are links a person follows, and the script itself goes nowhere", SEEN.navs.length === 0, SEEN.navs.join(", "));
}

// ============================================================================================================================================
// 3. A REAL BROWSER AGAINST THE REAL FUNCTION
// ============================================================================================================================================
const tidy = (s) => String(s ?? "").replace(/\s+/g, " ").trim();
const listenLocal = (server) => new Promise((done, fail) => { server.once("error", fail); server.listen(0, "127.0.0.1", () => done(server.address().port)); });
const closeServer = (server) => new Promise((done) => { if (!server) return done(); server.closeAllConnections?.(); server.close(() => done()); });

// The sign-in service's stand-in: a small server on 127.0.0.1 that answers what the real Neon Auth client asks it - who is signed
// in (get-session), a session token (token), a sign-in (sign-in/email), a sign-up (sign-up/email) and the sign-out (sign-out).
// Whether there is a session is one switch of the test: no cookie and no real password is involved. Its tokens are signed with a
// key made for this run.
// (12/10/2026, after the review) One switch more: A.signOutRefused - the sign-out answers 500 and the session stays. And the
// Google sign-in, cut short: the real service sends the browser to Google, and Google back to the address the hub named
// (callbackURL), with a one-time word on it and a session behind it. The stand-in sends the browser straight back to that
// address - only when it is an address of the site (A.trusted; the real service, too, returns to trusted addresses only) - and
// writes down what the hub asked for (A.social).
const WORD = "an-invented-one-time-word";   // what the sign-in service puts on the address when it returns from Google
async function startSignIn(jose, privateKey) {
  const A = { session: true, as: "owner", asked: [], issued: [], origin: "", server: null, signOutRefused: false, social: [], trusted: "" };
  const owner = { id: "u-owner", email: OWNER, emailVerified: true, createdAt: "2026-01-05T15:00:00.000Z", updatedAt: "2026-01-05T15:00:00.000Z" };
  // a second account: signed in at the sign-in service like anyone can be, but not on the site's list (A.as = "stranger")
  // a third (A.as = "shaky"): the owner's address under an account id the Function has not looked up before. The Function keeps a
  // good answer about an account for a minute, so only a lookup it has never made can be made to fail (S.lookupFails)
  const who = { owner, stranger: { ...owner, id: "u-stranger", email: "stranger@invalid.test" }, shaky: { ...owner, id: "u-shaky" } };
  A.sign = async (as = A.as) => { const token = await new jose.SignJWT({ email: who[as].email }).setProtectedHeader({ alg: "ES256", kid: "k1" }).setIssuer(A.origin).setSubject(who[as].id).setIssuedAt().setExpirationTime("15m").sign(privateKey); A.issued.push(token); return token; };
  const session = { id: "s-1", userId: owner.id, token: "an-opaque-session-word", expiresAt: "2026-12-14T12:00:00.000Z", createdAt: "2026-12-07T12:00:00.000Z", updatedAt: "2026-12-07T12:00:00.000Z" };
  A.server = http.createServer(async (rq, rs) => {
    const pieces = []; for await (const piece of rq) pieces.push(piece);   // a body is read and - but for the Google sign-in's return address - dropped: the stand-in checks no password
    const origin = rq.headers.origin, path = String(rq.url || "").split("?")[0].replace(/^\/neondb\/auth/, "");
    // the site is another origin for this server, so the browser asks permission first (CORS) - granted to the origin that asks
    const cors = origin ? { "access-control-allow-origin": origin, "access-control-allow-credentials": "true", "access-control-allow-headers": rq.headers["access-control-request-headers"] || "content-type", "access-control-allow-methods": "GET, POST, OPTIONS", vary: "Origin" } : {};
    const send = (status, body) => { rs.writeHead(status, { ...cors, "content-type": "application/json", "cache-control": "no-store" }); rs.end(JSON.stringify(body)); };
    if (rq.method === "OPTIONS") { rs.writeHead(204, cors); rs.end(); return; }
    A.asked.push(rq.method + " " + rq.url);
    if (rq.method === "GET" && path === "/get-session") return send(200, A.session ? { session, user: who[A.as] } : null);
    if (rq.method === "GET" && path === "/token") {
      if (!A.session) return send(401, { message: "there is no session" });
      return send(200, { token: await A.sign() });
    }
    if (rq.method === "POST" && path === "/sign-in/email") { A.session = true; return send(200, { redirect: false, token: session.token, user: who[A.as] }); }
    if (rq.method === "POST" && path === "/sign-up/email") { A.session = true; return send(200, { token: session.token, user: who[A.as] }); }
    if (rq.method === "POST" && path === "/sign-out") { if (A.signOutRefused) return send(500, { message: "the stand-in refuses the sign-out" }); A.session = false; return send(200, { success: true }); }
    if (rq.method === "POST" && path === "/sign-in/social") {
      let asked = {}; try { asked = JSON.parse(Buffer.concat(pieces).toString("utf8")) || {}; } catch { /* not what the client sends */ }
      const back = { provider: asked.provider, callbackURL: asked.callbackURL, names: Object.keys(asked).sort().join() }; A.social.push(back);
      if (typeof back.callbackURL !== "string" || !A.trusted || !(back.callbackURL === A.trusted || back.callbackURL.startsWith(A.trusted + "/"))) return send(403, { message: "the stand-in returns to the site's own addresses only" });
      A.session = true;
      const to = new URL(back.callbackURL); to.searchParams.set("neon_auth_session_verifier", WORD);
      return send(200, { url: to.href, redirect: true });
    }
    return send(404, { message: "the stand-in does not know this address" });
  });
  A.origin = "http://127.0.0.1:" + (await listenLocal(A.server));
  return A;
}

// The real Function (src/index.ts, bundled as it is deployed) on 127.0.0.1, with stand-ins for Postgres, for Neon's function hooks
// and for the sign-in service's key set, and with both browser bundles made in memory: the Main Dashboard page as the bundler makes
// it from the page file (with the REAL Neon Auth client in the site's script) and the hub's script (the options of
// scripts/bundle-client.mjs). src/generated is neither read nor written.
async function startSite(A, publicJwk) {
  const S = globalThis.__MAINDASH__ = { sql: [], pending: [], users: { "u-owner": [OWNER, true] }, source: SOURCE, table: rows(), fail: false, jwks: { keys: [publicJwk] } };
  S.answer = (source, names) => newestPerCollection(S.table, source, names);
  const dash = await bundleDashboard({ page: PAGE });
  const hub = (await build({ entryPoints: [resolve(root, "src/client.ts")], bundle: true, minify: true, format: "iife", platform: "browser", target: ["es2022"], write: false, legalComments: "none",
    define: { "process.env.NODE_ENV": '"production"' }, logLevel: "silent" })).outputFiles[0].text;
  const app = await buildFunction(dash.text, hub, A.origin + "/neondb/auth");
  const SITE = { asked: [], broken: [], origin: "", server: null, state: S, scripts: dash.scripts.length };
  SITE.server = http.createServer(async (rq, rs) => {
    try {
      const pieces = []; for await (const piece of rq) pieces.push(piece);
      const headers = new Headers(); for (const [k, v] of Object.entries(rq.headers)) if (typeof v === "string") headers.set(k, v);
      SITE.asked.push({ method: rq.method, path: String(rq.url), bearer: /^bearer \S/i.test(rq.headers.authorization || "") });
      const res = await app.fetch(new Request("http://" + rq.headers.host + rq.url, { method: rq.method, headers, body: pieces.length ? Buffer.concat(pieces) : undefined }));
      await Promise.all(S.pending.splice(0));
      const h = {}; res.headers.forEach((v, k) => { h[k] = v; });
      rs.writeHead(res.status, h); rs.end(Buffer.from(await res.arrayBuffer()));
    } catch (e) { SITE.broken.push(String(e && e.message)); rs.writeHead(500); rs.end("the test's own server failed"); }
  });
  SITE.origin = "http://127.0.0.1:" + (await listenLocal(SITE.server));
  A.trusted = SITE.origin;   // the one origin the stand-in's Google sign-in returns to
  return SITE;
}

// Runs in the page: what each block says - "text" is what is really in view (a piece of text that a box around it clips away
// whole, or that is hidden, is left out), "all" is what the document holds - where the squares are, the links, the notice that
// takes the page's place when it has ended ("visible" is every word of the page a person can see), the Applications link the
// site's script adds to the header ("apps": how many there are, what the first is and where it sits), and everything the browser
// keeps for the site.
function readPage(o) {
  const tidy = (s) => String(s ?? "").replace(/\s+/g, " ").trim();
  const shown = (e) => Boolean(e) && e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && e.getClientRects().length > 0;
  const de = document.documentElement, vw = de.clientWidth, blocks = {};
  const clips = (e) => { const a = []; for (let p = e; p && p !== document.body && p !== de; p = p.parentElement) { const cs = getComputedStyle(p); if (cs.overflowX !== "visible" || cs.overflowY !== "visible") a.push(p.getBoundingClientRect()); } return a; };
  const inView = (node) => { const e = node.parentElement; if (!e || !shown(e)) return false;
    const range = document.createRange(); range.selectNodeContents(node);
    let rects = [...range.getClientRects()]; if (!rects.length) rects = [e.getBoundingClientRect()];
    const around = clips(e);
    return rects.some((q) => q.width > 0.5 && q.height > 0.5 && around.every((c) => !(q.bottom <= c.top + 1.5 || q.top >= c.bottom - 1.5 || q.right <= c.left + 0.5 || q.left >= c.right - 0.5))); };
  const seen = (e) => { let text = ""; const walk = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); for (let n = walk.nextNode(); n; n = walk.nextNode()) if (!n.textContent.trim() || inView(n)) text += n.textContent; return tidy(text); };
  for (const sel of o.blocks) { const e = document.querySelector(sel); blocks[sel] = e ? { shown: shown(e), text: shown(e) ? seen(e) : "", all: tidy(e.textContent) } : null; }
  // "top": the middle of the square is the square itself (or something in it) - nothing see-through lies over it
  const squares = o.squares.map((id) => { const e = document.getElementById(id); if (!e) return null; const r = e.getBoundingClientRect(), at = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return { id, shown: shown(e), w: Math.round(r.width), h: Math.round(r.height), inside: r.left >= -0.5 && r.right <= vw + 0.5, top: Boolean(at) && e.contains(at) }; });
  const ended = document.getElementById("ehpa-ended"), link = document.getElementById("ehpa-ended-link"), second = document.getElementById("ehpa-ended-apps");
  const every = [...document.querySelectorAll("#ehpa-apps")], ap = every[0] || null, row = document.querySelector("#bar .ctl"), fresh = document.getElementById("refresh");
  const apps = { n: every.length, tag: ap ? ap.tagName.toLowerCase() : "", cls: ap ? ap.className : "", text: ap ? tidy(ap.textContent) : "", href: ap ? ap.getAttribute("href") : null, target: ap ? ap.getAttribute("target") : null,
    title: ap ? ap.getAttribute("title") || "" : "", attrs: ap ? [...ap.attributes].map((x) => x.name).sort().join() : "", last: Boolean(ap && row) && row.lastElementChild === ap, after: Boolean(ap && fresh) && ap.previousElementSibling === fresh, shown: shown(ap) };
  return { apps, blocks, squares, order: [...document.querySelectorAll("[id]")].map((e) => e.id).filter((id) => o.squares.includes(id)),
    links: [...document.querySelectorAll("a")].map((a) => ({ href: a.getAttribute("href"), text: tidy(a.textContent) })),
    body: tidy(document.body ? document.body.textContent : ""), visible: tidy(document.body ? document.body.innerText : ""), cock: Boolean(document.getElementById("cock")),
    // (after the review) "apps": where the notice's second link goes (null: it has none), whether that link is in view, and how many links the notice has in all
    notice: ended ? { why: ended.getAttribute("data-why"), text: tidy(ended.innerText), alone: document.body.children.length === 1, shown: shown(ended), link: link ? link.getAttribute("href") : null,
      apps: second ? second.getAttribute("href") : null, appsShown: shown(second), links: ended.querySelectorAll("a").length } : null,
    policy: window.__policy || [], unseen: getComputedStyle(document.documentElement).visibility === "hidden",
    kept: JSON.stringify([Object.entries(localStorage), Object.entries(sessionStorage), document.cookie, location.href]) };
}

// Runs in the page: what a person would see as broken, measured. A block off the screen or lying over another block; text cut by
// the edge of a box or of the screen (a cut the page marks with "..." or lets one scroll to is not one; a whole line the page
// chose not to show is not one either); something poking out of its block; text lying over other text; a chart label outside
// its chart or touching another label. Depends on the page's ids only (#cock and the blocks named), not on its class names.
// "left" lists the whole lines the page leaves out where they do not fit, each with its block - not a fault of the drawing, but the
// test holds them against a written list (LEAVES_OUT in the fixture), so that a line that goes missing is noticed.
function auditLayout(ids) {
  const de = document.documentElement, vw = de.clientWidth, vh = de.clientHeight;
  const out = { sideways: Math.max(de.scrollWidth, document.body.scrollWidth) - vw, taller: de.scrollHeight - vh, missing: [], offScreen: [], overBlock: [], cut: [], poke: [], overText: [], chart: [], left: [], blocks: 0, texts: 0, labels: 0 };
  const cock = document.getElementById("cock");
  if (!cock) { out.missing.push("#cock"); return out; }
  const shown = (e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && e.getClientRects().length > 0;
  const say = (e) => { const own = e.id ? "#" + e.id : e.tagName.toLowerCase() + (typeof e.className === "string" && e.className.trim() ? "." + e.className.trim().split(/\s+/).join(".") : ""); const up = !e.id && e.parentElement ? e.parentElement.closest("[id]") : null; return own + (up ? " in #" + up.id : ""); };
  const words = (e) => JSON.stringify(e.textContent.replace(/\s+/g, " ").trim().slice(0, 24));
  const box = (r) => ({ left: r.left, right: r.right, top: r.top, bottom: r.bottom });
  const meet = (r, c) => ({ left: Math.max(r.left, c.left), right: Math.min(r.right, c.right), top: Math.max(r.top, c.top), bottom: Math.min(r.bottom, c.bottom) });
  const clips = (e) => { const a = []; for (let p = e.parentElement; p && p !== document.body && p !== de; p = p.parentElement) { const cs = getComputedStyle(p); if (cs.overflowX !== "visible" || cs.overflowY !== "visible") a.push({ p, cs, r: p.getBoundingClientRect() }); } return a; };
  const marked = (cs) => cs.textOverflow === "ellipsis" || Boolean(cs.webkitLineClamp && cs.webkitLineClamp !== "none");
  const scrolls = (v) => v === "auto" || v === "scroll";
  // the blocks: on the screen, none over another. A block that one of the page's layouts dissolves into its parts (display:
  // contents - the quick links, where they become two rails) has no box of its own: it is measured by its parts.
  const blocks = [];
  for (const id of ids) { const e = document.getElementById(id);
    const parts = !e ? [] : getComputedStyle(e).display === "contents" ? [...e.children].filter(shown) : shown(e) ? [e] : [];
    if (!parts.length) { out.missing.push("#" + id); continue; }
    out.blocks++;
    for (const part of parts) { const r = part.getBoundingClientRect(), name = "#" + id + (part === e ? "" : " (" + say(part) + ")"); blocks.push({ e: part, r, id, name });
      if (r.left < -0.5 || r.right > vw + 0.5) out.offScreen.push(name + " " + r.left.toFixed(1) + ".." + r.right.toFixed(1)); } }
  blocks.forEach((a, i) => { for (let j = i + 1; j < blocks.length; j++) { const b = blocks[j]; if (a.e.contains(b.e) || b.e.contains(a.e)) continue;
    if (a.r.left < b.r.right - 1 && b.r.left < a.r.right - 1 && a.r.top < b.r.bottom - 1 && b.r.top < a.r.bottom - 1) out.overBlock.push(a.name + " x " + b.name); } });
  // every piece of html text: what is left of it once the boxes around it have clipped it
  const pieces = [], leftOut = new Set();
  for (const e of cock.querySelectorAll("*")) {
    if (e instanceof SVGElement || !shown(e)) continue;
    const nodes = [...e.childNodes].filter((n) => n.nodeType === 3 && n.textContent.trim());
    if (!nodes.length) continue;
    const ecs = getComputedStyle(e), around = clips(e);
    if (ecs.display !== "inline" && (ecs.overflowX !== "visible" || ecs.overflowY !== "visible")) around.unshift({ p: e, cs: ecs, r: e.getBoundingClientRect() });
    for (const n of nodes) { const range = document.createRange(); range.selectNodeContents(n);
      for (const q of range.getClientRects()) {
        if (!(q.width > 0.5 && q.height > 0.5)) continue;
        let r = box(q), gone = false;
        for (const c of around) {
          if (r.bottom <= c.r.top + 1.5 || r.top >= c.r.bottom - 1.5 || r.right <= c.r.left + 0.5 || r.left >= c.r.right - 0.5) { gone = true; break; }   // not shown at all: a line or a piece that did not fit
          if (c.cs.overflowX !== "visible" && (r.right > c.r.right + 1.25 || r.left < c.r.left - 1.25) && !marked(c.cs) && !scrolls(c.cs.overflowX)) out.cut.push(say(e) + " " + words(e) + " is cut sideways by " + say(c.p));
          if (c.cs.overflowY !== "visible" && (r.bottom > c.r.bottom + 1.25 || r.top < c.r.top - 1.25) && !marked(c.cs) && !scrolls(c.cs.overflowY)) out.cut.push(say(e) + " " + words(e) + " is cut through by " + say(c.p));
          r = meet(r, c.r);
        }
        if (gone) { leftOut.add(e); continue; }
        if (r.right > vw + 0.5 || r.left < -0.5) out.cut.push(say(e) + " " + words(e) + " runs off the screen");
        pieces.push({ e, r });
      } }
  }
  out.texts = pieces.length;
  out.left = [...leftOut].filter((e) => ![...leftOut].some((o) => o !== e && o.contains(e))).map((e) => { const card = blocks.find((b) => b.e.contains(e)); return { block: card ? "#" + card.id : say(e), text: e.textContent.replace(/\s+/g, " ").trim().slice(0, 160) }; });
  pieces.forEach((a, i) => { for (let j = i + 1; j < pieces.length; j++) { const b = pieces[j]; if (a.e === b.e) continue;
    if (a.r.left < b.r.right - 1 && b.r.left < a.r.right - 1 && a.r.top < b.r.bottom - 3 && b.r.top < a.r.bottom - 3) out.overText.push(say(a.e) + " " + words(a.e) + " x " + say(b.e) + " " + words(b.e)); } });
  // nothing pokes out of a block that does not clip
  for (const { e: card, r: cr, name } of blocks) { const ccs = getComputedStyle(card); if (ccs.overflowX !== "visible" || ccs.overflowY !== "visible") continue;
    for (const e of card.querySelectorAll("*")) { if ((e instanceof SVGElement && e.tagName !== "svg") || !shown(e)) continue;
      let r = box(e.getBoundingClientRect()), gone = false;
      for (const c of clips(e)) { if (c.p === card || !card.contains(c.p)) continue; r = meet(r, c.r); if (r.right - r.left <= 0.5 || r.bottom - r.top <= 0.5) { gone = true; break; } }
      if (!gone && (r.left < cr.left - 0.75 || r.right > cr.right + 0.75 || r.top < cr.top - 0.75 || r.bottom > cr.bottom + 0.75)) out.poke.push(say(e) + " out of " + name); } }
  // chart labels: inside their chart, clear of each other
  for (const svg of cock.querySelectorAll("svg")) { if (!shown(svg)) continue;
    const labels = [...svg.querySelectorAll("text")].filter((t) => t.textContent.trim() && shown(t)).map((t) => ({ t: t.textContent.trim(), r: t.getBoundingClientRect() }));
    if (!labels.length) continue;
    const sr = svg.getBoundingClientRect(), up = svg.closest("[id]"), where = up ? "#" + up.id : "a chart"; out.labels += labels.length;
    labels.forEach((a, i) => { if (a.r.left < sr.left - 0.75 || a.r.right > sr.right + 0.75 || a.r.top < sr.top - 0.75 || a.r.bottom > sr.bottom + 0.75) out.chart.push(where + ": the label " + JSON.stringify(a.t) + " is outside its chart");
      for (let j = i + 1; j < labels.length; j++) { const b = labels[j]; if (a.r.left < b.r.right - 0.5 && b.r.left < a.r.right - 0.5 && a.r.top < b.r.bottom - 1 && b.r.top < a.r.bottom - 1) out.chart.push(where + ": the labels " + JSON.stringify(a.t) + " and " + JSON.stringify(b.t) + " touch"); } }); }
  for (const k of ["offScreen", "overBlock", "cut", "poke", "overText", "chart"]) out[k] = [...new Set(out[k])].slice(0, 12);
  return out;
}

// Runs in the page: the Applications link the site's script adds to the header, measured beside the page's own Refresh button.
// "look" and "like" are what the browser really paints for the link and for Refresh (ink, ground, border, corner, type, height,
// padding, pointer, underline); where the link lies - inside the controls row and the header, on the screen, touching no other
// control, nothing over its middle; whether the header or its row spill sideways; how tall the header is; and how much of the
// freshness line the header cuts (sideways where it is one line, at the bottom where the page clamps it to two).
function measureApps() {
  const a = document.getElementById("ehpa-apps"), b = document.getElementById("refresh"), bar = document.getElementById("bar"), row = document.querySelector("#bar .ctl"), de = document.documentElement;
  if (!a || !b || !bar || !row) return null;
  const shown = (e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && e.getClientRects().length > 0;
  const look = (e) => { const cs = getComputedStyle(e); return [cs.color, cs.backgroundColor, cs.borderTopColor, cs.borderTopWidth, cs.borderTopStyle, cs.borderTopLeftRadius, cs.fontFamily, cs.fontSize, cs.fontWeight, cs.height, cs.paddingLeft, cs.paddingRight, cs.display, cs.alignItems, cs.boxSizing, cs.cursor, cs.opacity, cs.textDecorationLine].join(" / "); };
  const r = a.getBoundingClientRect(), q = b.getBoundingClientRect(), br = bar.getBoundingClientRect(), rr = row.getBoundingClientRect(), vw = de.clientWidth;
  const inside = (x, o) => x.left >= o.left - 0.5 && x.right <= o.right + 0.5 && x.top >= o.top - 0.5 && x.bottom <= o.bottom + 0.5;
  const touch = [...row.children].filter((e) => e !== a && shown(e)).filter((e) => { const x = e.getBoundingClientRect(); return r.left < x.right - 0.5 && x.left < r.right - 0.5 && r.top < x.bottom - 0.5 && x.top < r.bottom - 0.5; }).map((e) => e.id || e.className);
  const at = shown(a) ? document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2) : null, f = document.getElementById("fresh");
  return { layout: de.getAttribute("data-layout"), palette: de.getAttribute("data-ehpa"), look: look(a), like: look(b), line: getComputedStyle(a).textDecorationLine, shown: shown(a), w: Math.round(r.width), h: Math.round(r.height), refreshH: Math.round(q.height),
    inRow: inside(r, rr), inBar: inside(r, br), onScreen: r.left >= -0.5 && r.right <= vw + 0.5, top: Boolean(at) && a.contains(at), touch,
    sideways: Math.max(de.scrollWidth, document.body.scrollWidth) - vw, barSpill: bar.scrollWidth - bar.clientWidth, rowSpill: row.scrollWidth - row.clientWidth, barH: Math.round(br.height),
    fresh: f && shown(f) ? { w: f.clientWidth, cutW: f.scrollWidth - f.clientWidth, cutH: f.scrollHeight - f.clientHeight } : null };
}

async function partBrowser() {
  section("3. a real browser against the real Function on 127.0.0.1 (" + PAGE_NAME + ")");
  const unopened = " - the page was NOT opened in a real browser" + (wanted("bundler") && wanted("shim") ? "; parts 1 and 2 ran" : "");
  // No browser on this computer: one SKIPPED line, and parts 1 and 2 decide - unless this run was told that it needs one
  // (--need-browser, as the deploy tells it). Then it is a FAILURE: nothing goes out that no browser has opened.
  const noBrowser = (why) => { if (NEED_BROWSER) check("the page was opened in a real browser (--need-browser: this run may not pass without one)", false, why + unopened); else SKIPPED.push("the real-browser part: " + why + unopened); };
  let chromium;
  try { ({ chromium } = createRequire(import.meta.url)(PLAYWRIGHT)); } catch { noBrowser("Playwright could not be loaded on this computer (node finds it through NODE_PATH)"); return; }
  // The page asks Google Fonts for its families; the site serves it without them (its policy lets no other site in), so the test
  // browser must not find them on this computer either: a fontconfig file hides them, and the browser is asked to prove it. The
  // families are the ones the bundler read from the page's own tags; a page that asks for none is measured as it is.
  const families = inspectPage(HTML).fontFamilies;
  const conf = join(TMP, "fonts.conf");
  writeFileSync(conf, '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">\n<fontconfig>\n<include ignore_missing="yes">/etc/fonts/fonts.conf</include>\n<selectfont><rejectfont>\n'
    + families.map((f) => '<pattern><patelt name="family"><string>' + f.replace(/[<>&]/g, "") + "</string></patelt></pattern>\n").join("") + "</rejectfont></selectfont>\n</fontconfig>\n");
  let browser;
  try { browser = await chromium.launch({ env: { ...process.env, FONTCONFIG_FILE: conf } }); } catch (e) { noBrowser("Playwright's Chromium did not start on this computer (" + tidy(String(e && e.message).split("\n")[0]).slice(0, 160) + ")"); return; }
  // --fonts <folder>: the page's own font files, to draw the page a second time WITH them (3e). fonts.css is the stylesheet
  // Google Fonts answers for the page's families; map.txt names, for each address in it, the file in the folder. The files are
  // handed to the test browser under the site's own address (/__fonts/...), as the site would have to serve them.
  let fontCss = "";
  if (FONTS) { fontCss = readFileSync(join(FONTS, "fonts.css"), "utf8");
    for (const line of readFileSync(join(FONTS, "map.txt"), "utf8").split("\n")) { const [address, name] = line.trim().split(/\s+/); if (address && name) fontCss = fontCss.split(address).join("/__fonts/" + basename(name)); } }

  const jose = await import(pathToFileURL(JOSE_PATH).href);
  const { publicKey, privateKey } = await jose.generateKeyPair("ES256"), { publicKey: otherKey } = await jose.generateKeyPair("ES256");
  const jwk = async (key) => ({ ...(await jose.exportJWK(key)), kid: "k1", alg: "ES256" });
  // what the Function writes to its log while it serves the browser (refused tokens, a failed query) is kept and read at the end
  const logged = [], quiet = { error: console.error, warn: console.warn };
  console.error = (...a) => { logged.push(format(...a)); }; console.warn = (...a) => { logged.push(format(...a)); };
  let A = null, SITE = null, shots = 0;
  try {
    A = await startSignIn(jose, privateKey);
    SITE = await startSite(A, await jwk(publicKey));
    const S = SITE.state, ports = new Set([new URL(A.origin).port, new URL(SITE.origin).port]), goodKeys = S.jwks, otherKeys = { keys: [await jwk(otherKey)] };
    // of every tab: console errors and warnings, requests that failed, requests to another host - and, for the checks at the end,
    // every console line of any kind and every answer the site gave a browser (its status and headers)
    // ... and "drew": every time the hub ("/") SHOWS one of its own parts - its sign-in form (gate), its application frame (app,
    // appbar, session, links, nav) or something in its page area (main). The page itself tells, the moment it happens, so a part
    // that was on screen for an instant before the browser left is on the list too.
    // (after the review) ... and "status": every text the hub writes into its status line (#status) - "Signing in…", an error, a
    // sentence it might say before it leaves. At start-up the hub must leave without a word there.
    const W = { said: [], failed: [], outside: [], lines: [], answers: [], drew: [], status: [] };
    // o.clock "moved": a clock the test moves by hand (to let half an hour pass in a moment); otherwise the moment the fixture was
    // written for, fixed, with timers running as always. o.fonts: the page is given its own font files (--fonts).
    const openContext = async (width, height, o = {}) => {
      const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1, timezoneId: "America/New_York", locale: "en-US", reducedMotion: "reduce" });
      ctx.setDefaultTimeout(15000);   // a click or a page load that cannot happen (a dead page) gives up after 15 seconds, not 30
      if (o.clock === "moved") await ctx.clock.install({ time: new Date(NOW) }); else await ctx.clock.setFixedTime(new Date(NOW));
      await ctx.addInitScript(() => { window.__policy = []; document.addEventListener("securitypolicyviolation", (e) => { window.__policy.push(e.violatedDirective + " <- " + e.blockedURI + " at " + e.sourceFile + ":" + e.lineNumber + ":" + e.columnNumber); }); });
      await ctx.exposeBinding("__hubDrew", (_from, what) => { W.drew.push(String(what)); });
      await ctx.exposeBinding("__hubSaid", (_from, what) => { W.status.push(String(what)); });
      await ctx.addInitScript(() => {
        if (location.pathname !== "/") return;   // the hub only
        const was = {}, parts = ["gate", "app", "appbar", "session", "links", "nav"];
        const look = () => {
          for (const id of parts) { const e = document.getElementById(id), on = Boolean(e) && !e.hidden; if (on && !was[id]) window.__hubDrew(id); was[id] = on; }
          const main = document.getElementById("main"), full = Boolean(main) && main.childNodes.length > 0; if (full && !was.main) window.__hubDrew("main"); was.main = full;
          const line = document.getElementById("status"), words = line ? line.textContent : ""; if (words && words !== was.status) window.__hubSaid(words); was.status = words;
        };
        new MutationObserver(look).observe(document, { subtree: true, childList: true, attributes: true, attributeFilter: ["hidden"] });
      });
      await ctx.route("**/*", (route) => { const u = new URL(route.request().url()); if (u.hostname === "127.0.0.1" && ports.has(u.port)) return route.continue(); W.outside.push(u.origin + u.pathname); return route.abort(); });
      if (o.fonts) {
        await ctx.route(SITE.origin + "/__fonts/*", (route) => { try { return route.fulfill({ status: 200, contentType: "font/woff2", body: readFileSync(join(FONTS, basename(new URL(route.request().url()).pathname))) }); } catch { return route.abort(); } });
        // the families are declared in the document before any of its scripts runs. (The page itself must still come from the
        // real server: a document the test hands over is not "from this computer" for the browser, which then refuses its
        // requests to the sign-in stand-in on 127.0.0.1.)
        await ctx.addInitScript((css) => { const add = () => { const s = document.createElement("style"); s.textContent = css; (document.head || document.documentElement).appendChild(s); };
          if (document.documentElement) add(); else document.addEventListener("readystatechange", add, { once: true }); }, fontCss);
      }
      ctx.on("page", (page) => {
        page.on("console", (m) => { const line = m.type() + ": " + m.text(); W.lines.push(line); if (m.type() === "error" || m.type() === "warning") W.said.push(line + " @ " + ((m.location() || {}).url || "")); });
        page.on("pageerror", (e) => { W.lines.push("uncaught: " + String(e && e.message)); W.said.push("uncaught: " + String(e && e.message)); });
        page.on("requestfailed", (r) => W.failed.push(r.method() + " " + r.url() + " " + ((r.failure() || {}).errorText || "")));
        if (!o.fonts) page.on("response", (r) => { const u = new URL(r.url()); if (u.origin === SITE.origin) W.answers.push({ path: u.pathname, status: r.status(), headers: r.headers() }); });
      });
      return ctx;
    };
    const mark = () => [W.said.length, W.failed.length, W.outside.length, SITE.asked.length, A.asked.length, W.status.length];
    const since = ([a, b, c, d, e, f]) => ({ said: W.said.slice(a), failed: W.failed.slice(b), outside: W.outside.slice(c), site: SITE.asked.slice(d), auth: A.asked.slice(e), status: W.status.slice(f) });
    const calm = (d) => d.said.length === 0 && d.failed.length === 0 && d.outside.length === 0;
    const tell = (d) => JSON.stringify({ console: d.said, failed: d.failed, outside: d.outside, site: d.site.map((r) => r.method + " " + r.path + (r.bearer ? " [token]" : "")), signin: d.auth, status: d.status });
    // the only console lines a refused or failed request may leave: the browser's own note of the answer's status
    const onlyStatus = (d, status, n) => d.failed.length === 0 && d.outside.length === 0 && d.said.length === n && d.said.every((x) => x.includes("Failed to load resource: the server responded with a status of " + status));
    // a refused request the page itself cancels when it ends shows as one "failed" request: that one is the page's doing
    const butCancelled = (d) => ({ ...d, failed: d.failed.filter((x) => x !== "GET " + SITE.origin + "/api/dash net::ERR_ABORTED") });
    const DASH = SITE.origin + "/dashboard", HUB = SITE.origin + "/", FROM = HUB + "?from=dashboard", HOME = HUB + "#home";
    const meAsked = (x) => x.site.filter((r) => r.path === "/api/me");   // the hub's one question before it sends a person on
    const BLOCKS = [...Object.keys(EXPECT), "#notice", "#refresh"], CARDS = [...SQUARES, "bar", "fin", "cred", "runs", "links"];
    const pageFiles = Array.from({ length: SITE.scripts }, (_v, i) => scriptPath(i + 1));
    const read = (page) => page.evaluate(readPage, { blocks: BLOCKS, squares: SQUARES });
    // ONE patience for every wait: the first wait that runs out (a page that is dead) cuts the following ones to two seconds, so
    // a dead page fails in seconds and not in minutes
    let patience = 15000;
    const waited = async (wait) => { try { await wait(patience); return true; } catch { patience = 2000; return false; } };
    const settled = (page) => page.evaluate(() => document.fonts.ready.then(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(() => done(true))))));
    // waits until a block shows all of the texts, then until the fonts and two more frames are done
    const drawn = async (page, sel, texts) => {
      if (!(await waited((timeout) => page.waitForFunction(([s, t]) => { const e = document.querySelector(s); if (!e || !e.getClientRects().length) return false; const x = e.innerText.replace(/\s+/g, " ").toLowerCase(); return t.every((w) => x.includes(w.toLowerCase())); }, [sel, texts], { timeout, polling: 50 })))) return false;
      await settled(page);
      await page.waitForTimeout(150);
      return true;
    };
    const ended = async (page, why) => { if (!(await waited((timeout) => page.waitForSelector('#ehpa-ended[data-why="' + why + '"]', { timeout })))) return false; await page.waitForTimeout(150); return true; };
    const visible = (page, sel) => waited((timeout) => page.waitForSelector(sel, { state: "visible", timeout }));
    const shot = async (page, name) => { if (!SHOTS) return; mkdirSync(SHOTS, { recursive: true }); await page.screenshot({ path: join(SHOTS, name + ".png") }); shots++; };
    const lacking = (b, texts) => { const low = b ? b.text.toLowerCase() : ""; return texts.filter((t) => !low.includes(t.toLowerCase())); };
    // A text that is not in view is excused in ONE case: the page itself left its whole line out because it did not fit (the
    // measurement L names those lines; 3e holds every one of them against the written list) and the words are still in the document.
    const excused = (b, sel, t, L) => Boolean(b) && b.all.toLowerCase().includes(t.toLowerCase()) && L.left.some((x) => x.block === sel && x.text.toLowerCase().includes(t.toLowerCase()));
    const noFigure = (p) => FIGURES.every((f) => !p.body.includes(f));
    // a page that has ENDED: the notice alone, its link to the hub as "/?from=dashboard" (12/10/2026; it was "/"), and the
    // Applications link gone with everything else
    // (after the review: that link is the notice's only one - it leads to the hub already)
    const over = (p, why, head) => Boolean(p.notice) && p.notice.why === why && p.notice.alone && p.notice.shown && p.notice.text.includes(head) && p.notice.link === "/?from=dashboard" && p.notice.apps === null && p.notice.links === 1 && p.apps.n === 0 && !p.cock && !p.unseen && noFigure(p);
    // "The page did not load completely": the notice is the ONLY thing in view. The site's script puts it in the page's place; the
    // guard (when the site's script is the file that is missing) keeps what the page drew in the document, out of sight.
    // (after the review) It has TWO links: the one that opens /dashboard again, and Applications, to "/#home" - in view, the way
    // to the hub while the Main Dashboard cannot be shown.
    const unloaded = (p, byGuard) => Boolean(p.notice) && p.notice.why === "unloaded" && p.notice.shown && p.notice.text.includes("The page did not load completely") && p.notice.link === "/dashboard"
      && p.notice.apps === "/#home" && p.notice.appsShown && p.notice.links === 2 && p.notice.text.includes("For the practice's other applications, and to sign out: Applications")
      && p.apps.n === 0 && p.visible === p.notice.text && !p.unseen && noFigure(p) && (byGuard ? p.cock : p.notice.alone && !p.cock);
    // the Applications link as the design has it: ONE link, an <a class="btn">, the last item of the header's controls row, right
    // after Refresh, in view; to "/#home", in the same tab; nothing on it but its id, class, address, title and the one style
    const linked = (p) => p.apps.n === 1 && p.apps.tag === "a" && p.apps.cls === "btn" && p.apps.text === "Applications" && p.apps.href === "/#home" && p.apps.target === null && p.apps.attrs === "class,href,id,style,title"
      && /other applications/.test(p.apps.title) && /sign out/.test(p.apps.title) && p.apps.last && p.apps.after && p.apps.shown;
    // the link beside Refresh, measured (measureApps): it looks the same, lies inside the row and the header, touches nothing, and
    // nothing spills sideways because of it
    const fits = (M) => Boolean(M) && M.shown && M.look === M.like && M.line === "none" && M.h === M.refreshH && M.inRow && M.inBar && M.onScreen && M.top && M.touch.length === 0 && M.sideways <= 0 && M.barSpill <= 0 && M.rowSpill <= 0;
    const faults = (L) => ({ missing: L.missing, sideways: L.sideways, offScreen: L.offScreen, overBlock: L.overBlock, cut: L.cut, poke: L.poke, overText: L.overText, chart: L.chart });
    const sound = (L) => L.missing.length === 0 && L.blocks === CARDS.length && L.sideways <= 0 && L.offScreen.length === 0 && L.overBlock.length === 0 && L.cut.length === 0 && L.poke.length === 0 && L.overText.length === 0 && L.chart.length === 0;
    const lineOf = (x) => x.block + " " + JSON.stringify(x.text);
    const layout = (L, where) => {
      check(where + ": every block is on the screen (" + CARDS.length + " blocks) and the page does not scroll sideways", L.missing.length === 0 && L.blocks === CARDS.length && L.sideways <= 0 && L.offScreen.length === 0, JSON.stringify({ missing: L.missing, sideways: L.sideways, offScreen: L.offScreen }));
      check(where + ": no block lies over another", L.overBlock.length === 0, L.overBlock.join(" | "));
      check(where + ": no text is cut by the edge of a box or of the screen, and nothing pokes out of its block", L.texts > 100 && L.cut.length === 0 && L.poke.length === 0, JSON.stringify({ texts: L.texts, cut: L.cut, poke: L.poke }));
      check(where + ": no text lies over other text, and every chart label is inside its chart and clear of the others", L.labels > 20 && L.overText.length === 0 && L.chart.length === 0, JSON.stringify({ labels: L.labels, overText: L.overText, chart: L.chart }));
      console.log("     measured " + where + ": " + L.texts + " pieces of text, " + L.labels + " chart labels; the page is " + (L.taller > 0 ? L.taller + " px taller than the screen (it scrolls down)" : "as tall as the screen (no scrolling)")
        + "; whole lines the page leaves out because they do not fit: " + (L.left.length ? L.left.map(lineOf).join(", ") : "none"));
    };

    // ---- 3a. signed in: the page opens and draws the fixture's numbers --------------------------------------------------------------
    const ctxA = await openContext(1440, 900), page = await ctxA.newPage();
    let m = mark();
    const answer = await page.goto(DASH), isDrawn = await drawn(page, "#fresh", EXPECT["#fresh"]);
    const P = await read(page);
    let d = since(m);
    check("/dashboard opens in the real browser: 200, under the site's whole policy (compared word for word: scripts from the site only, requests to the site and the sign-in service only), no-store, nosniff, no-referrer",
      answer.status() === 200 && guardedBy(answer.headers(), A.origin), answer.status() + " " + JSON.stringify(answer.headers()));
    check("the page draws with no policy violation, no error or warning in the console, no failed request and nothing asked of another host", isDrawn && P.policy.length === 0 && calm(d), JSON.stringify(P.policy) + " " + tell(d) + " #fresh says: " + (P.blocks["#fresh"] || {}).text);
    const wantSite = ["GET /dashboard", "GET " + SHIM_PATH, ...pageFiles.map((f) => "GET " + f), "GET " + GUARD_PATH, "GET /api/dash"];
    check("it asked the site for the page, the site's script, the page's " + SITE.scripts + " script file(s), the guard and - once, for all five collections, with the session token - /api/dash; and the sign-in service for one token",
      same(d.site.map((r) => r.method + " " + r.path).sort(), [...wantSite].sort()) && d.site.filter((r) => r.bearer).map((r) => r.path).join() === "/api/dash" && same(d.auth, ["GET /neondb/auth/token"]), tell(d));
    check("the nine squares are on the screen, in the page's order, and nothing lies over any of them (the middle of each square is the square)", same(P.order, SQUARES) && P.squares.every((q) => q && q.shown && q.inside && q.top && q.w > 100 && q.h > 60), JSON.stringify(P.squares) + " " + P.order.join());
    // Every text looked for must be IN VIEW - but for the words of a whole line the page itself left out (see "excused" above).
    const PL = await page.evaluate(auditLayout, CARDS), leftAtFull = [];
    for (const [sel, texts] of Object.entries(EXPECT)) {
      const b = P.blocks[sel], not = lacking(b, texts), bad = not.filter((t) => !excused(b, sel, t, PL));
      leftAtFull.push(...not.filter((t) => !bad.includes(t)).map((t) => sel + " \"" + t + "\""));
      check(sel + " shows the fixture's numbers, in view (" + texts.length + " texts, the first: \"" + texts[0] + "\")", Boolean(b) && b.shown && bad.length === 0 && not.length < texts.length,
        b ? "not in view: " + bad.map((t) => JSON.stringify(t) + (b.all.toLowerCase().includes(t.toLowerCase()) ? " (in the document, but not in view)" : "")).join(", ") + " -- in view: " + b.text.slice(0, 400) : "the page has no " + sel);
    }
    console.log("     of the " + Object.values(EXPECT).flat().length + " texts looked for, " + leftAtFull.length + " are not in view at 1440x900 because the page left their whole line out: " + (leftAtFull.join(", ") || "none"));
    check("no number of an older report, of another source or of a collection the page does not read is on the page (" + LOUD.join(", ") + "), and the page's own notice line stays hidden",
      LOUD.every((n) => !P.body.includes(n)) && Boolean(P.blocks["#notice"]) && !P.blocks["#notice"].shown, LOUD.filter((n) => P.body.includes(n)).join() + " notice: " + JSON.stringify(P.blocks["#notice"]));
    // (12/10/2026) the site's own link in the page's header: the way to the practice's other applications (the hub's home page)
    const PM = await page.evaluate(measureApps);
    check("the header of the page carries the site's Applications link: ONE link, the last item of the controls row, right after Refresh - an <a class=\"btn\"> to \"/#home\" with no target (the same tab) and a title in plain words - and it looks like the Refresh button beside it (the same ink, ground, border, corner, type and height; not underlined)",
      linked(P) && fits(PM), JSON.stringify(P.apps) + " " + JSON.stringify(PM));
    const hrefs = P.links.filter((l) => l.href !== null), fromDocs = hrefs.filter((l) => l.href !== "/#home");
    check("every other link on the page is one of the https addresses in the documents (" + fromDocs.length + " links); the http address and the path among them did not become links",
      hrefs.length === fromDocs.length + 1 && fromDocs.length >= EXPECT["#links"].length && fromDocs.every((l) => LINKS.includes(l.href)) && EXPECT["#links"].every((t) => fromDocs.some((l) => l.text.includes(t))), JSON.stringify(hrefs.filter((l) => !LINKS.includes(l.href))));
    // the fonts: with the page's families hidden, a text asked for in one of them is as wide as in the fallback it names
    let fonts = "as it is (the page asks for no web font)";
    if (!families.length) console.log("     the page uses no web font - measured as it is");
    else {
      const present = await page.evaluate((fams) => { const wide = (font) => { const s = document.createElement("span"); s.style.cssText = "position:absolute;visibility:hidden;white-space:nowrap;font:500 40px " + font; s.textContent = "Mm0123456789 The quick brown fox"; document.body.append(s); const w = s.getBoundingClientRect().width; s.remove(); return w; };
        return fams.filter((f) => !(wide('"' + f + '", monospace') === wide("monospace") && wide('"' + f + '", serif') === wide("serif"))); }, families);
      fonts = present.length ? "with " + present.join(" and ") + " of this computer" : "without the page's web fonts";
      if (present.length) SKIPPED.push("the fallback-font layout check: " + present.join(" and ") + " is installed on this computer and could not be hidden from the test browser, so the layout was measured with it, not with fallback fonts");
      else check("the test browser has none of the page's web fonts (" + families.join(", ") + "): what is measured below is the page in fallback fonts, as the site serves it", present.length === 0);
    }
    layout(PL, "at 1440x900 " + fonts);
    await shot(page, "dashboard-1440x900");

    // ---- 3b. Refresh asks again --------------------------------------------------------------------------------------------------------
    S.table.push(newerStatusRow()); m = mark();
    await page.click("#refresh");
    const again = await drawn(page, "#fresh", AFTER_REFRESH["#fresh"]), R = await read(page);
    d = since(m);
    check("Refresh asks /api/dash again - one request, with the token the page already holds - and the page draws the newer report (Charge Review 18, \"" + AFTER_REFRESH["#fresh"][0] + "\")",
      again && d.site.length === 1 && d.site[0].path === "/api/dash" && d.site[0].bearer && d.auth.length === 0 && calm(d) && Object.entries(AFTER_REFRESH).every(([sel, texts]) => lacking(R.blocks[sel], texts).length === 0), tell(d) + " " + JSON.stringify([R.blocks["#fresh"], R.blocks["#sq-columns"]]));
    check("... and the Applications link is still there after the Refresh: one link, the last item of the controls row", linked(R), JSON.stringify(R.apps));
    const keeps = R.kept + JSON.stringify(await ctxA.cookies()) + JSON.stringify(SITE.asked.map((r) => r.path)) + JSON.stringify(A.asked);
    check("the session token is in no address, no cookie and no storage of the browser: it lives in the page's memory only", A.issued.length >= 1 && A.issued.every((t) => !keeps.includes(t)) && !/eyJ[A-Za-z0-9_-]{16,}\.eyJ/.test(keeps), R.kept.slice(0, 400));
    console.log("     what the browser keeps for the site after that: " + R.kept.slice(0, 300));

    // ---- 3c. the session ends while the figures are on screen ----------------------------------------------------------------------------
    S.jwks = otherKeys; A.session = false; m = mark();   // its token no longer verifies, and the sign-in service knows no session
    await page.click("#refresh");
    const isOver = await ended(page, "expired"), E = await read(page);
    d = since(m);
    check("a session that ends while the figures are shown: Refresh is refused (401), the sign-in service has no new token, and the figures are taken off the page - \"The session has ended\" stands in their place, alone: its link goes to the hub as /?from=dashboard, and the Applications link is gone with everything else",
      isOver && over(E, "expired", "The session has ended") && same(d.site.map((r) => r.path), ["/api/dash"]) && d.auth.length >= 1 && d.auth.every((x) => x === "GET /neondb/auth/token")
      // the console holds the browser's notes of the 401s and nothing else; the one request that "failed" is the refused one, which the page itself cancels when it ends
      && onlyStatus(butCancelled(d), 401, 1 + d.auth.length) && d.failed.length <= 1, tell(d) + " " + JSON.stringify(E.notice) + " " + E.body.slice(0, 200));
    await shot(page, "dashboard-session-ended");
    m = mark(); await page.waitForTimeout(600); d = since(m);
    check("after that the page asks nothing more, and it went nowhere by itself: the address is still /dashboard", d.site.length === 0 && d.auth.length === 0 && page.url() === DASH, tell(d) + " " + page.url());
    S.jwks = goodKeys; A.session = true;
    await ctxA.close();

    // ---- 3d. a smaller screen ------------------------------------------------------------------------------------------------------------
    // Every text looked for must be IN VIEW here too - except where the page itself left a whole line out because it did not fit:
    // those lines are named by the measurement (and held against the written list in 3e), and their words are still in the document.
    const ctxB = await openContext(1280, 720), small = await ctxB.newPage();
    S.table = rows(); m = mark();
    await small.goto(DASH);
    const smallDrawn = await drawn(small, "#fresh", EXPECT["#fresh"]), Q = await read(small), QL = await small.evaluate(auditLayout, CARDS);
    d = since(m);
    const outOfView = Object.entries(EXPECT).flatMap(([sel, texts]) => lacking(Q.blocks[sel], texts).map((t) => ({ sel, t })));
    const unexplained = outOfView.filter(({ sel, t }) => !excused(Q.blocks[sel], sel, t, QL));
    check("at 1280x720 the page draws with a calm console, the nine squares in their order, and every text looked for is IN VIEW (" + Object.values(EXPECT).flat().length + " texts) - but for the whole lines the page itself leaves out on a small screen, whose words are still in the document",
      smallDrawn && calm(d) && Q.policy.length === 0 && unexplained.length === 0 && same(Q.order, SQUARES) && Q.squares.every((q) => q && q.shown && q.inside && q.top),
      tell(d) + " not in view, and not part of a line the page left out whole: " + unexplained.map(({ sel, t }) => sel + " " + JSON.stringify(t)).join(", "));
    console.log("     of the " + Object.values(EXPECT).flat().length + " texts looked for, " + outOfView.length + " are not in view at 1280x720: " + (outOfView.map(({ sel, t }) => sel + " \"" + t + "\"").join(", ") || "none"));
    layout(QL, "at 1280x720 " + fonts);
    await shot(small, "dashboard-1280x720");
    await ctxB.close();

    // ---- 3e. every layout and every window the page offers, at both sizes ---------------------------------------------------------------
    // The page is measured in each combination of its own Layout and Days buttons. Whole lines the page leaves out where they do
    // not fit must be on the written list (LEAVES_OUT in the fixture): the site serves the page in fallback fonts, a little wider
    // than its own, and that is exactly where a footer goes missing unnoticed. With --fonts the page is drawn a second time in its
    // own fonts, and a line that ONLY the fallback fonts lose must be on the second list (FONT_LOSSES, handed to the page's owner).
    // (12/10/2026) The site's Applications link is in the header in all of these: the measurements above hold WITH it (the written
    // list did not change), and the link itself is measured in each combination (st.M), then in every colour scheme, then on a
    // narrow screen.
    const sweep = async (width, height, o = {}) => {
      const ctx = await openContext(width, height, o), pg = await ctx.newPage(), out = { ok: false, states: [], fonts: [] };
      try {
        await pg.goto(DASH);
        out.ok = await drawn(pg, "#fresh", EXPECT["#fresh"]);
        if (!out.ok) return out;
        if (o.fonts) out.fonts = await pg.evaluate((fams) => fams.filter((f) => [...document.fonts].some((x) => x.family.replace(/["']/g, "") === f && x.status === "loaded")), families);
        const offered = await pg.evaluate(() => ({ lay: [...document.querySelectorAll("#lay button[data-lay]")].map((b) => b.getAttribute("data-lay")), win: [...document.querySelectorAll("#win button[data-win]")].map((b) => b.getAttribute("data-win")) }));
        for (const lay of offered.lay.length ? offered.lay : [null]) for (const win of offered.win.length ? offered.win : [null]) {
          const st = { lay, win, L: null, M: null, error: "" };
          try {
            if (lay !== null) await pg.click('#lay button[data-lay="' + lay + '"]', { timeout: patience });
            if (win !== null) await pg.click('#win button[data-win="' + win + '"]', { timeout: patience });
            await settled(pg); await pg.waitForTimeout(60);
            st.L = await pg.evaluate(auditLayout, CARDS);
            st.M = await pg.evaluate(measureApps);
          } catch (e) { patience = 2000; st.error = tidy(String(e && e.message).split("\n")[0]).slice(0, 160); }
          out.states.push(st);
        }
      } finally { await ctx.close(); }
      return out;
    };
    const named = (st) => (st.lay === null ? "the page's one layout" : "layout " + String(st.lay).toUpperCase()) + (st.win === null ? "" : ", " + st.win);
    const grouped = (lines) => { const by = new Map(); for (const x of lines) by.set(lineOf(x), [...(by.get(lineOf(x)) || []), (x.lay === null ? "" : String(x.lay).toUpperCase()) + (x.win === null ? "" : "/" + x.win)]); return by.size ? [...by].map(([k, v]) => k + " (" + v.join(" ") + ")").join("; ") : "none"; };
    S.table = rows();
    for (const [w, h] of [[1440, 900], [1280, 720]]) {
      const at = "at " + w + "x" + h + " " + fonts, Sw = await sweep(w, h);
      const broken = Sw.states.filter((st) => st.error || !sound(st.L));
      check(at + ", in every layout and every window the page offers (" + Sw.states.length + " combinations): every block is on the screen, none lies over another, no text is cut or lies over other text, every chart label stays in its chart, and the page does not scroll sideways",
        Sw.ok && Sw.states.length >= 1 && broken.length === 0, broken.slice(0, 4).map((st) => named(st) + ": " + (st.error || JSON.stringify(faults(st.L)))).join(" || "));
      const left = Sw.states.flatMap((st) => (st.L ? st.L.left : []).map((x) => ({ ...x, lay: st.lay, win: st.win })));
      const unlisted = left.filter((x) => !LEAVES_OUT.some((k) => k.block === x.block && x.text.includes(k.has)));
      check(at + ": the only whole lines the page leaves out, in any layout and window, are the ones written down (LEAVES_OUT in scripts/maindash-fixture.mjs) - a line that goes missing anywhere else is a failure",
        unlisted.length === 0, "left out and not on the list: " + grouped(unlisted));
      console.log("     whole lines left out " + at + " (layout/window): " + grouped(left));
      const misfit = Sw.states.filter((st) => !fits(st.M) || !st.M.fresh || st.M.fresh.cutW > 1 || st.M.fresh.cutH > 1);
      check(at + ", in the same " + Sw.states.length + " combinations, the Applications link looks like the Refresh button beside it, lies inside the controls row and the header, touches no other control, nothing spills sideways - and the header still shows its freshness line whole",
        Sw.states.length >= 1 && misfit.length === 0, misfit.slice(0, 3).map((st) => named(st) + ": " + JSON.stringify(st.M)).join(" || "));
      if (FONTS) {
        const Fw = await sweep(w, h, { fonts: true }), paired = (x) => Fw.states.find((y) => y.lay === x.lay && y.win === x.win);
        check("--fonts: the page is drawn a second time at " + w + "x" + h + " in its own fonts (" + families.join(", ") + ", from the folder given), in the same " + Sw.states.length + " combinations",
          Fw.ok && Fw.fonts.length === families.length && families.length > 0 && Fw.states.length === Sw.states.length && Fw.states.every((st) => st.L), "in use: " + Fw.fonts.join(", ") + "; " + Fw.states.filter((st) => st.error).map((st) => named(st) + ": " + st.error).join(" || "));
        const onlyFallback = left.filter((x) => { const st = paired(x); return Boolean(st && st.L) && !st.L.left.some((y) => y.block === x.block && y.text === x.text); });
        const notHanded = onlyFallback.filter((x) => !FONT_LOSSES.some((k) => k.block === x.block && x.text.includes(k.has)));
        check("at " + w + "x" + h + ": the lines that ONLY the fallback fonts lose (they fit in the page's own fonts) are the ones written down as handed to the page's owner (FONT_LOSSES) - no other",
          notHanded.length === 0, "lost with fallback fonts only, and not on the list: " + grouped(notHanded));
        const bothLose = left.filter((x) => !onlyFallback.includes(x)), fontBroken = Fw.states.filter((st) => st.L && !sound(st.L));
        console.log("     at " + w + "x" + h + " only the fallback fonts lose: " + grouped(onlyFallback) + " -- left out in the page's own fonts too: " + grouped(bothLose)
          + (fontBroken.length ? " -- in its own fonts the page itself shows faults (not judged here): " + fontBroken.slice(0, 3).map((st) => named(st) + " " + JSON.stringify(faults(st.L))).join(" || ") : ""));
      }
    }
    if (!FONTS) console.log("     not compared with the page in its own fonts (the site ships none, and the repository holds none): --fonts <folder> draws both and names the lines that only the fallback fonts lose");

    // the link in every colour scheme of the page, in every layout (the page's own Color scheme and Layout buttons are pressed)
    const ctxP = await openContext(1440, 900), tint = await ctxP.newPage();
    await tint.goto(DASH);
    const tinted = await drawn(tint, "#fresh", EXPECT["#fresh"]);
    const choice = await tint.evaluate(() => ({ pal: [...document.querySelectorAll("#pal button[data-pal]")].map((b) => b.getAttribute("data-pal")), lay: [...document.querySelectorAll("#lay button[data-lay]")].map((b) => b.getAttribute("data-lay")) }));
    const offLook = [], looksSeen = new Set(); let tints = 0;
    for (const pal of choice.pal.length ? choice.pal : [null]) for (const lay of choice.lay.length ? choice.lay : [null]) {
      let M = null, error = "";
      try {
        if (pal !== null) await tint.click('#pal button[data-pal="' + pal + '"]', { timeout: patience });
        if (lay !== null) await tint.click('#lay button[data-lay="' + lay + '"]', { timeout: patience });
        await settled(tint);
        M = await tint.evaluate(measureApps);
      } catch (e) { patience = 2000; error = tidy(String(e && e.message).split("\n")[0]).slice(0, 160); }
      tints++;
      if (M) looksSeen.add(M.look);
      if (error || !fits(M) || (pal !== null && M.palette !== pal) || (lay !== null && M.layout !== lay)) offLook.push((pal || "the page's one colour scheme") + (lay === null ? "" : "/" + String(lay).toUpperCase()) + ": " + (error || JSON.stringify(M)));
    }
    check("the Applications link in every colour scheme and every layout the page offers (" + choice.pal.length + " colour schemes x " + choice.lay.length + " layouts = " + tints + " combinations at 1440x900): each time it is painted exactly like the Refresh button beside it (" + looksSeen.size + " different looks - the link follows the scheme), not underlined, inside the controls row and the header, touching no other control",
      tinted && tints >= 1 && offLook.length === 0 && (choice.pal.length < 2 || looksSeen.size > 1), offLook.slice(0, 3).join(" || "));
    // under the pointer: the page underlines its links there, and gives a button the accent border. The link must behave as the button does.
    let hovA = null, hovB = null;
    try { if (choice.pal.length) await tint.click('#pal button[data-pal="' + choice.pal[0] + '"]', { timeout: patience }); if (choice.lay.length) await tint.click('#lay button[data-lay="' + choice.lay[0] + '"]', { timeout: patience });
      await settled(tint); await tint.hover("#ehpa-apps", { timeout: patience }); hovA = await tint.evaluate(measureApps); await tint.hover("#refresh", { timeout: patience }); hovB = await tint.evaluate(measureApps); } catch { patience = 2000; }
    check("under the pointer the link is not underlined (the page underlines its links there; a button is not), and it is painted as Refresh is painted under the pointer",
      Boolean(hovA && hovB) && hovA.line === "none" && hovA.look === hovB.like && hovA.look !== hovB.look, JSON.stringify([hovA && [hovA.line, hovA.look], hovB && hovB.like]));
    await shot(tint, "dashboard-applications-link");
    await ctxP.close();

    // a narrow screen (a phone, 360 px, and a smaller one): the header must hold the link without spilling sideways, in every
    // layout the page offers - the link takes a place in the controls row, which wraps as it always has. What it costs is said
    // in the line below each check: the header with the link and, with the link taken out by the test, without it.
    for (const [w, h] of [[360, 800], [320, 700]]) {
      const ctxN = await openContext(w, h), slim = await ctxN.newPage();
      await slim.goto(DASH);
      const slimDrawn = await drawn(slim, "#fresh", EXPECT["#fresh"]), tight = [], said = [];
      const lays = slimDrawn ? await slim.evaluate(() => [...document.querySelectorAll("#lay button[data-lay]")].map((b) => b.getAttribute("data-lay"))) : [];
      for (const lay of lays.length ? lays : [null]) {
        let M = null, L = null, M0 = null, error = "";
        try {
          if (lay !== null) await slim.click('#lay button[data-lay="' + lay + '"]', { timeout: patience });
          await settled(slim);
          M = await slim.evaluate(measureApps); L = await slim.evaluate(auditLayout, CARDS);
          // the same header without the link: the test takes it out of the layout, lets the page lay itself out again, and puts it back
          await slim.evaluate(() => { document.getElementById("ehpa-apps").style.setProperty("display", "none"); window.dispatchEvent(new Event("resize")); }); await settled(slim);
          M0 = await slim.evaluate(measureApps);
          await slim.evaluate(() => { document.getElementById("ehpa-apps").style.removeProperty("display"); window.dispatchEvent(new Event("resize")); }); await settled(slim);
        } catch (e) { patience = 2000; error = tidy(String(e && e.message).split("\n")[0]).slice(0, 160); }
        const name = lay === null ? "the page's one layout" : "layout " + String(lay).toUpperCase();
        // at most one more row of controls: the link's own height and the gap of the row
        if (error || !fits(M) || !L || !sound(L) || !M0 || M.barH - M0.barH > M.h + 8 || M.barH < M0.barH) tight.push(name + ": " + (error || JSON.stringify({ M, without: M0 && M0.barH, faults: L && !sound(L) ? faults(L) : undefined })));
        else said.push((lay === null ? "" : String(lay).toUpperCase() + " ") + M.barH + " px (" + M0.barH + " px without the link)");
      }
      check("at " + w + "x" + h + " (a narrow screen), in every layout the page offers: the header holds the Applications link without spilling - the page does not scroll sideways, neither the header nor its controls row is wider than its box, the link lies inside the row, on the screen, touching no other control and as tall as Refresh, the page's blocks are sound - and the header grows by at most one row of controls because of it",
        slimDrawn && tight.length === 0 && said.length >= 1, tight.slice(0, 3).join(" || "));
      console.log("     the header at " + w + "x" + h + ": " + (said.join(", ") || "not measured"));
      if (w === 360) await shot(slim, "dashboard-360x800");
      await ctxN.close();
    }

    // ---- 3f. nothing loaded yet, and a database that refuses -----------------------------------------------------------------------------
    const ctxC = await openContext(1440, 900), bare = await ctxC.newPage();
    S.table = []; m = mark();
    await bare.goto(DASH);
    const isEmpty = await drawn(bare, "#notice", [NOTICE.nothingYet]), Z = await read(bare);
    d = since(m);
    check("nothing loaded yet (the database as it is today): the page shows its own \"Nothing has been reported here yet\" line - no error, no figure, a calm console",
      isEmpty && Z.blocks["#notice"].shown && calm(d) && Z.policy.length === 0 && noFigure(Z) && d.site.filter((r) => r.path === "/api/dash").length === 1, tell(d) + " notice: " + JSON.stringify(Z.blocks["#notice"]));
    await shot(bare, "dashboard-nothing-loaded");
    S.table = rows(); S.fail = true; m = mark();
    await bare.click("#refresh");
    // (12/07/2026) The page words its error line itself now, in plain words (NOTICE.readFailed in the fixture), and puts what failed
    // and its code into the line's title. What the site hands the page for a failed query is unchanged and is still held to the
    // same thing: its own fixed sentence and its code (internal) - looked for where the page now shows them, in the title - and
    // not one figure, in the line, in its title or anywhere on the page.
    const isRefused = await drawn(bare, "#notice", [NOTICE.readFailed]), F = await read(bare);
    const failedTitle = await bare.evaluate(() => { const n = document.querySelector("#notice"); return n ? n.getAttribute("title") || "" : ""; });
    d = since(m);
    check("a query that fails: the page shows its own error line in plain words and no figure; the line's title carries the site's fixed sentence and code (internal) and no figure either - and the console holds only the browser's note of the 500",
      isRefused && F.blocks["#notice"].shown && /\binternal\b/.test(failedTitle) && failedTitle.includes("The practice database answered with an error") && FIGURES.every((f) => !failedTitle.includes(f)) && noFigure(F)
      && onlyStatus(d, 500, 1) && same(d.site.map((r) => r.path), ["/api/dash"]), tell(d) + " notice: " + JSON.stringify(F.blocks["#notice"]) + " title: " + JSON.stringify(failedTitle));
    await shot(bare, "dashboard-database-error");
    S.fail = false; m = mark();
    await bare.click("#refresh");
    const isBack = await drawn(bare, "#fresh", EXPECT["#fresh"]), G = await read(bare);
    d = since(m);
    check("when the database answers again, Refresh brings the figures back and the error line goes", isBack && !G.blocks["#notice"].shown && calm(d) && lacking(G.blocks["#sq-sub"], EXPECT["#sq-sub"]).length === 0, tell(d) + " " + JSON.stringify(G.blocks["#notice"]));
    check("the Applications link does not depend on what the database says: it is in the header with no document at all, with a database that answers with an error, and when the figures are back - each time one link, the last item of the controls row, in view",
      linked(Z) && linked(F) && linked(G), JSON.stringify([Z.apps, F.apps, G.apps]));
    // ... and it is there before the first answer: the test holds the page's request to /api/dash back (the site is not even asked
    // yet), the page says it is reading, and the link is already in view
    const waiting = await ctxC.newPage();
    let letAnswer = () => {}, wasAsked = () => {}; const answerHeld = new Promise((done) => { letAnswer = done; }), dashAsked = new Promise((done) => { wasAsked = done; });
    await waiting.route(SITE.origin + "/api/dash", async (route) => { wasAsked(); await answerHeld; await route.continue(); });
    m = mark(); const answersAt = W.answers.length;
    await waiting.goto(DASH);
    const reached = await Promise.race([dashAsked.then(() => true), new Promise((done) => setTimeout(() => done(false), patience))]);
    await waiting.waitForTimeout(200);
    const H0 = await read(waiting), noAnswerYet = !W.answers.slice(answersAt).some((a) => a.path === "/api/dash");
    d = since(m);
    letAnswer();
    const afterWait = await drawn(waiting, "#fresh", EXPECT["#fresh"]), H1 = await read(waiting);
    check("... and before the first answer: while /api/dash has not answered yet (the page says it is reading the database, no figure is drawn) the link is already in the header, in view - and it is the same one link once the figures are drawn",
      reached && noAnswerYet && linked(H0) && noFigure(H0) && !H0.unseen && d.site.every((r) => r.path !== "/api/dash") && afterWait && linked(H1), JSON.stringify([H0.apps, H0.unseen, H1.apps]) + " " + tell(d));
    await ctxC.close();

    // ---- 3g. no session; the way in through the hub and back; the Applications link; a sign-out in the hub's tab ------------------------
    // (12/10/2026) The Main Dashboard is the landing page now. The story a person lives through, in one browser: no session - the
    // notice - its link to the hub's sign-in form - a sign-in there, which brings the person BACK to the Main Dashboard - the
    // Applications link to the hub's home page - the hub's Main Dashboard button - Back - a sign-out in the hub's tab - and a
    // new sign-in. At every step the test also holds what must NOT happen: the two pages handing the person back and forth.
    const signInWith = async (pg, address = OWNER) => { await pg.fill("#si-email", address); await pg.fill("#si-password", "not-a-real-password"); await pg.click('#form-signin button[type="submit"]'); };
    const button = '#links a[data-link="dash"]', homeDrawn = "#main .cards.hub";
    const ctxD = await openContext(1440, 900), tab = await ctxD.newPage();
    A.session = false; m = mark();
    await tab.goto(DASH);
    const isOut = await ended(tab, "nosession"), N = await read(tab);
    d = since(m);
    check("with no session: no figure is on the page and the sign-in notice shows (\"Sign in to see the Main Dashboard\", a link to /?from=dashboard, no Applications link) - /api/dash is never asked, and the address stays /dashboard",
      isOut && over(N, "nosession", "Sign in to see the Main Dashboard") && !d.site.some((r) => r.path.startsWith("/api/")) && d.auth.length >= 1 && d.auth.every((x) => x === "GET /neondb/auth/token") && onlyStatus(d, 401, d.auth.length) && tab.url() === DASH, tell(d) + " " + JSON.stringify(N.notice) + " " + tab.url());
    check("... and the notice's small last line says what will happen, truthfully: \"After signing in there, the Main Dashboard opens again by itself.\"",
      Boolean(N.notice) && N.notice.text.includes("After signing in there, the Main Dashboard opens again by itself. If it does not, the Main Dashboard button at the top of the home page opens it."), JSON.stringify(N.notice));
    await shot(tab, "dashboard-no-session");
    m = mark(); let k = W.drew.length;
    await tab.click("#ehpa-ended-link");
    const atGate = await visible(tab, "#form-signin");
    d = since(m);
    check("the notice's link leads to the hub as /?from=dashboard, which shows its sign-in form (nobody is signed in: /api is asked nothing)", atGate && tab.url() === FROM && !d.site.some((r) => r.path.startsWith("/api/")) && same(W.drew.slice(k), ["gate"]), tab.url() + " drew: " + W.drew.slice(k).join() + " " + tell(d));
    const lenGate = await tab.evaluate(() => history.length);
    m = mark(); k = W.drew.length;
    await signInWith(tab);
    const cameBack = await waited((timeout) => tab.waitForURL(DASH, { timeout })) && await drawn(tab, "#fresh", EXPECT["#fresh"]);
    d = since(m);
    const lenBack = cameBack ? await tab.evaluate(() => history.length) : -1;
    check("signing in with the form there brings the person BACK to the Main Dashboard (the address had a \"?...\" part and no \"#...\" part): the hub asks GET /api/me once, with the new session's token, gets 200 and replaces itself with /dashboard - the figures are there, and the browser's history is no longer than before (replace, not a new entry)",
      cameBack && tab.url() === DASH && meAsked(d).length === 1 && meAsked(d)[0].bearer && d.auth.includes("POST /neondb/auth/sign-in/email") && lenBack === lenGate && d.site.filter((r) => r.path === "/api/dash" && r.bearer).length === 1 && calm(d), tell(d) + " history " + lenGate + " -> " + lenBack + " " + tab.url());
    check("... and on the way the hub drew nothing of its own: its application frame and its home page were never shown, it asked for none of their data, and its status line said \"Signing in…\" and nothing after it",
      W.drew.slice(k).length === 0 && !d.site.some((r) => /^\/api\/(links|upo|ccm|views|view)\b/.test(r.path)) && same(d.status, ["Signing in…"]), "drew: " + W.drew.slice(k).join() + " " + tell(d));
    // the way to the practice's other applications: ONE click on the link in the header
    const tabs = ctxD.pages().length; m = mark(); k = W.drew.length;
    if (cameBack) await tab.click("#ehpa-apps");
    const atHome = cameBack && await visible(tab, homeDrawn) && await visible(tab, button);
    await tab.waitForTimeout(300);
    d = since(m);
    const B = atHome ? await tab.evaluate((sel) => { const a = document.querySelector(sel), out = document.getElementById("signout"); return { text: a.textContent.trim(), href: a.getAttribute("href"), target: a.getAttribute("target"), policy: window.__policy || [], signOut: Boolean(out) && out.getClientRects().length > 0, cards: document.querySelectorAll("#main .cards.hub a.card").length }; }, button) : null;
    check("the Applications link opens the hub's home page in the same tab, one click away (/#home): the practice's applications and the Sign out button are there - and the hub STAYS: with a \"#...\" part in the address it asks /api/me nothing and sends the browser nowhere",
      atHome && tab.url() === HOME && ctxD.pages().length === tabs && B.signOut && B.cards >= 3 && meAsked(d).length === 0 && W.drew.slice(k).includes("app") && calm(d), tab.url() + " " + JSON.stringify(B) + " drew: " + W.drew.slice(k).join() + " " + tell(d));
    check("the hub's header offers the Main Dashboard button: a plain link to /dashboard that opens in the same tab (and the hub, too, runs with no policy violation)", atHome && B.text === "Main Dashboard" && B.href === "/dashboard" && B.target === null && B.policy.length === 0, JSON.stringify(B));
    await shot(tab, "hub-with-the-main-dashboard-button");
    // not this add-on's doing, and not judged here: what the hub's sign-in client keeps in the browser once someone has signed in
    console.log("     what the browser keeps for the site with the hub signed in: " + (await tab.evaluate(() => JSON.stringify([Object.keys(localStorage), Object.keys(sessionStorage), document.cookie ? "a cookie" : "no cookie"]))));
    m = mark();
    if (atHome) await tab.click(button);
    const viaHub = atHome && await drawn(tab, "#fresh", EXPECT["#fresh"]);
    d = since(m);
    check("the button opens /dashboard in the same tab, and the figures are there", viaHub && tab.url() === DASH && ctxD.pages().length === tabs && d.site.filter((r) => r.path === "/api/dash" && r.bearer).length === 1, tell(d) + " " + tab.url());
    m = mark();
    await tab.goBack();
    const home = await visible(tab, button);
    await tab.waitForTimeout(300);
    d = since(m);
    check("the browser's Back button leads back to the hub's home page (/#home), still signed in - and the hub stays there (it does not send the browser on again)", home && tab.url() === HOME && meAsked(d).length === 0, tab.url() + " " + tell(d));
    // (Back did not put a KEPT copy of the hub back here: Playwright's Chromium runs with the Back/Forward memory switched off, and
    // the site's pages are served no-store. So no real-browser check can tell the guard against such a copy - session.ts hides it
    // and reads the page anew - from a guard that is missing: part 2 above proves it for this page and scripts/selftest.mjs for the
    // hub, each by handing the script the browser's "pageshow, persisted" event.)
    const second = await ctxD.newPage();
    await second.goto(DASH);
    const both = await drawn(second, "#fresh", EXPECT["#fresh"]);
    m = mark();
    await tab.click("#signout");
    const heard = await ended(second, "tab"), O = await read(second);
    const gate = await visible(tab, "#form-signin");
    d = since(m);
    check("Sign out on the hub's tab ends the Main Dashboard in the other tab: \"Signed out in another tab\", no figure left; the hub is back at its sign-in form",
      both && heard && over(O, "tab", "Signed out in another tab") && gate && d.auth.includes("POST /neondb/auth/sign-out") && second.url() === DASH, tell(d) + " " + JSON.stringify(O.notice));
    await shot(second, "dashboard-signed-out-in-another-tab");
    m = mark();
    await second.reload();
    const stays = await ended(second, "nosession"), V = await read(second);
    d = since(m);
    check("reloading that tab shows the sign-in notice, not the figures: the session is over at the sign-in service too", stays && over(V, "nosession", "Sign in to see the Main Dashboard") && !d.site.some((r) => r.path.startsWith("/api/")), tell(d) + " " + JSON.stringify(V.notice));
    // what the browser still keeps for the site once everyone is signed out: only names this site knows, and nothing a page showed
    const OWN_KEYS = new Set([...SITE_KEYS, "ehpa-dash-layout", "ehpa-dash-win", "ehpa-dash-palette", "ehpa-feed-palette"]);
    const keptAfter = (kept) => { const [local, session, cookie] = JSON.parse(kept), text = JSON.stringify(local);
      return { ok: local.every(([k, v]) => OWN_KEYS.has(k) && String(v).length < 300) && session.length === 0 && cookie === "" && !/eyJ[A-Za-z0-9_-]{16,}/.test(text) && A.issued.every((t) => !text.includes(t)) && FIGURES.every((f) => !text.includes(f)), said: JSON.stringify([local, session, cookie]).slice(0, 400) }; };
    const afterOut = keptAfter(V.kept);
    check("after the sign-out the browser keeps for the site only what this site names (the sign-out flag, the sign-in client's own note \"better-auth.message\", the remembered layout and colours): no token, no figure, no cookie, nothing in the tab's own storage - and nothing for the landing rule", afterOut.ok, afterOut.said);
    console.log("     what the browser keeps for the site after the sign-out: " + afterOut.said);
    // a new sign-in on the hub's tab, whose address is still /#home: it works, and with a "#..." part the hub stays
    m = mark(); k = W.drew.length;
    await signInWith(tab);
    const inAgain = await visible(tab, homeDrawn);
    await tab.waitForTimeout(300);
    d = since(m);
    check("a new sign-in with the form on the hub's tab (its address is still /#home) works, and the hub stays: its home page is drawn and /api/me is not asked",
      inAgain && tab.url() === HOME && meAsked(d).length === 0 && d.auth.includes("POST /neondb/auth/sign-in/email") && W.drew.slice(k).includes("app") && calm(d), tab.url() + " drew: " + W.drew.slice(k).join() + " " + tell(d));
    // The other tab still shows the notice, and the browser holds a session again. Its link must reach the HUB - not bounce back
    // to the Main Dashboard: with a "?..." part the hub does not move when it starts. That is the way out of every state.
    m = mark(); k = W.drew.length;
    await second.click("#ehpa-ended-link");
    const noBounce = await visible(second, homeDrawn) && await visible(second, "#signout");
    await second.waitForTimeout(400);
    d = since(m);
    check("the notice's link followed while the browser holds a session: the hub opens as /?from=dashboard and STAYS - its home page with the Sign out button, /api/me not asked, the browser sent nowhere. A person who comes from a notice always reaches the hub itself, so the two pages cannot hand a person back and forth",
      noBounce && second.url() === FROM && meAsked(d).length === 0 && !d.site.some((r) => r.path === "/dashboard") && W.drew.slice(k).includes("app") && calm(d), second.url() + " drew: " + W.drew.slice(k).join() + " " + tell(d));
    // ... and from there: Sign out, then a new sign-in with the form - which, at this address, ends on the Main Dashboard again
    m = mark();
    await second.click("#signout");
    const outThere = await visible(second, "#form-signin"), hubHeard = await visible(tab, "#form-signin");
    const outSaid = since(m);
    m = mark(); k = W.drew.length;
    await signInWith(second);
    const onAgain = await waited((timeout) => second.waitForURL(DASH, { timeout })) && await drawn(second, "#fresh", EXPECT["#fresh"]);
    d = since(m);
    check("Sign out there (the other hub tab clears itself too), then a new sign-in with the form: it works and the hub sends the person on to the Main Dashboard once more - /api/me asked once, 200, the figures drawn, nothing of the hub drawn on the way. A sign-out followed by a new sign-in ends on the landing page",
      outThere && hubHeard && outSaid.auth.includes("POST /neondb/auth/sign-out") && onAgain && second.url() === DASH && meAsked(d).length === 1 && W.drew.slice(k).length === 0 && calm(d), second.url() + " drew: " + W.drew.slice(k).join() + " " + tell(outSaid) + " " + tell(d));
    await ctxD.close();

    // ---- 3h. one file of the page does not arrive -------------------------------------------------------------------------------------
    // Each of the page's files in turn is kept from the browser. Half a page must never be shown: not the page's own "Open this
    // page inside claude.ai" line (the site's script missing), not a page that waits for ever (a script block missing).
    A.session = true; S.table = rows();
    const ctxG = await openContext(1440, 900), part = await ctxG.newPage();
    for (const lost of [SHIM_PATH, ...pageFiles, GUARD_PATH]) {
      const byGuard = lost === SHIM_PATH, address = SITE.origin + lost;
      await part.route(address, (route) => route.abort());
      m = mark();
      await part.goto(DASH);
      const lostOnly = (x) => x.failed.filter((f) => !f.includes("/api/dash")).length === 1 && x.failed.some((f) => f.includes(lost)) && x.outside.length === 0;
      if (lost === GUARD_PATH) {
        const works = await drawn(part, "#fresh", EXPECT["#fresh"]), U = await read(part);
        d = since(m);
        check("the guard's own file (" + lost + ") does not arrive: nothing is lost - the page draws its figures as always", works && !U.notice && lacking(U.blocks["#sq-sub"], EXPECT["#sq-sub"]).length === 0 && lostOnly(d), tell(d));
      } else {
        const gone = await ended(part, "unloaded"), U = await read(part);
        d = since(m);
        check((byGuard ? "the site's own script (" + lost + ") does not arrive: the guard at the end of the page" : "a file of the page (" + lost + ") does not arrive: the site's script")
          + " shows \"The page did not load completely\" with a link that opens /dashboard again - nothing else is in view, no figure is in the document, and nobody is signed out",
          gone && unloaded(U, byGuard) && U.policy.length === 0 && lostOnly(d) && !d.auth.some((x) => x.startsWith("POST")) && part.url() === DASH, tell(d) + " " + JSON.stringify(U.notice) + " in view: " + U.visible.slice(0, 200));
        if (byGuard) await shot(part, "dashboard-did-not-load");
        // (12/10/2026, after the review) The way OUT while the file still does not arrive. The bare address is no way out: it
        // sends a signed-in person on to the Main Dashboard, which ends on this notice again - and the notice's first link opens
        // /dashboard once more. Its SECOND link, Applications, is: one click, and the hub's home page with the practice's other
        // applications and the Sign out button is there. Before this link a person in this state could reach neither.
        m = mark();
        await part.goto(HUB, { waitUntil: "commit" });
        const again = await waited((timeout) => part.waitForURL(DASH, { timeout })) && await ended(part, "unloaded"), U2 = await read(part);
        d = since(m);
        check("... while that file still does not arrive, the bare address \"/\" leads to the same notice again (the hub asks /api/me once, gets 200 and sends the signed-in person on to the Main Dashboard, which cannot be shown)",
          again && unloaded(U2, byGuard) && part.url() === DASH && meAsked(d).length === 1 && lostOnly(d), part.url() + " " + tell(d) + " " + JSON.stringify(U2.notice));
        m = mark(); k = W.drew.length;
        const second = again && Boolean(U2.notice) && U2.notice.apps !== null;   // (no second link: nothing to click, and the check fails by its words)
        if (second) await part.click("#ehpa-ended-apps");
        const wayOut = second && await visible(part, homeDrawn) && await visible(part, "#signout");
        await part.waitForTimeout(300);
        d = since(m);
        check("... and the notice's second link, Applications, is the way out: one click opens the hub's home page (/#home) in the same tab, with the practice's applications and the Sign out button - and the hub STAYS there (it asks /api/me nothing and does not open /dashboard again)",
          wayOut && part.url() === HOME && meAsked(d).length === 0 && !d.site.some((r) => r.path === "/dashboard") && W.drew.slice(k).includes("app") && calm(butCancelled(d)), part.url() + " drew: " + W.drew.slice(k).join() + " " + tell(d));
        if (byGuard) {
          await part.goto(DASH);   // the notice again, the file still missing - for its first link, tried now that the file arrives
          await ended(part, "unloaded");
          await part.unroute(address);
          m = mark();
          await part.click("#ehpa-ended-link");
          const back = await drawn(part, "#fresh", EXPECT["#fresh"]);
          d = since(m);
          check("... and the notice's link opens /dashboard again: with every file arriving, the figures are there", back && part.url() === DASH && calm(d), tell(d) + " " + part.url());
        }
      }
      await part.unroute(address);
    }
    await ctxG.close();

    // ---- 3i. a sign-out that was never confirmed: the flag is set before the page opens ---------------------------------------------
    const ctxH = await openContext(1440, 900, { clock: "moved" }), late = await ctxH.newPage();
    await late.goto(SITE.origin + "/health");
    await late.evaluate((k) => localStorage.setItem(k, "1"), PENDING);
    m = mark();
    await late.goto(DASH);
    const keptOut = await ended(late, "pending");
    const confirmed = keptOut && await waited((timeout) => late.waitForFunction((text) => { const e = document.getElementById("ehpa-ended-more"); return Boolean(e) && !e.hidden && e.textContent === text; }, CONFIRMED, { timeout, polling: 50 }));
    await ctxH.clock.runFor(2 * 60_000 + 500);   // two minutes pass: the page's own once-a-minute redraw would have run twice
    await late.waitForTimeout(150);
    const Y = await read(late), numbers = await late.evaluate(() => [window.setInterval(() => {}, 1000), window.setTimeout(() => {}, 1000)]);
    d = since(m);
    check("the flag of a sign-out that was never confirmed is set when /dashboard opens: the page stays signed out (\"This page stays signed out\") - no figure, /api never asked - and the sign-out is finished at the sign-in service first, which clears the flag",
      keptOut && confirmed && over(Y, "pending", "This page stays signed out") && !d.site.some((r) => r.path.startsWith("/api/")) && d.auth.includes("POST /neondb/auth/sign-out") && !JSON.parse(Y.kept)[0].some(([k]) => k === PENDING) && late.url() === DASH, tell(d) + " " + JSON.stringify(Y.notice) + " " + Y.kept.slice(0, 200));
    check("... and two minutes later the console is still calm: the page's own once-a-minute redraw, which it starts AFTER it was ended, never ran on the emptied page (a timer asked for now is not started - it gets the number 0)",
      calm(d) && Y.policy.length === 0 && same(numbers, [0, 0]), tell(d) + " timers: " + JSON.stringify(numbers));
    A.session = true;
    await ctxH.close();
    // (12/10/2026, after the review) The same flag in front of the HUB's start-up. The landing rule put a second thing after the
    // hub's first line - reading the session, then asking the gate and leaving for the Main Dashboard - so the order is held
    // here: a sign-out that was never confirmed is finished FIRST, and while it cannot be, the session the browser still holds
    // is not restored - no account is shown, the gate is asked nothing and the browser is sent nowhere.
    const ctxF = await openContext(1440, 900), flagged = await ctxF.newPage();
    // (a page that has LEFT the hub has neither element: "status" and "frameHidden" are null then, and the check fails by its words)
    const hubSays = (pg) => pg.evaluate((key) => { const line = document.getElementById("status"), frame = document.getElementById("app"); return { status: line ? line.textContent : null, flag: localStorage.getItem(key), frameHidden: frame ? frame.hidden : null, url: location.href }; }, PENDING);
    const STAYS_OUT = "The last sign-out could not be confirmed with the sign-in service, so this page stays signed out. Check the connection and reload.";
    A.session = true; A.as = "owner"; A.signOutRefused = true;
    await flagged.goto(SITE.origin + "/health");
    await flagged.evaluate((key) => localStorage.setItem(key, "1"), PENDING);
    m = mark(); k = W.drew.length;
    await flagged.goto(HUB);
    const heldOut = await visible(flagged, "#form-signin") && await waited((timeout) => flagged.waitForFunction(() => document.getElementById("status").textContent !== "", null, { timeout, polling: 50 }));
    await flagged.waitForTimeout(300);
    d = since(m);
    const F1 = await hubSays(flagged);
    check("the flag of a sign-out that was never confirmed is set when the HUB starts at the bare address, the browser still holds the session, and the sign-in service still does not confirm: the hub tries that sign-out first and, refused, stays signed out - its sign-in form with \"" + STAYS_OUT + "\" - the flag is still there, no token and no /api/me were asked for, and /dashboard was not opened",
      heldOut && F1.status === STAYS_OUT && F1.flag === "1" && F1.frameHidden === true && flagged.url() === HUB && A.session === true && d.auth.includes("POST /neondb/auth/sign-out") && !d.auth.includes("GET /neondb/auth/token")
      && !d.site.some((r) => r.path.startsWith("/api/") || r.path === "/dashboard") && same(W.drew.slice(k), ["gate"]) && d.failed.length === 0 && d.outside.length === 0 && d.said.length >= 1 && d.said.every((x) => x.includes("Failed to load resource: the server responded with a status of 500")),
      flagged.url() + " " + JSON.stringify(F1) + " drew: " + W.drew.slice(k).join() + " " + tell(d));
    A.signOutRefused = false; m = mark(); k = W.drew.length;
    await flagged.reload();
    const freed = await visible(flagged, "#form-signin");
    await flagged.waitForTimeout(300);
    d = since(m);
    const F2 = await hubSays(flagged);
    check("... and once the sign-in service answers again, the next load finishes that sign-out before anything else: the session is ended there, the flag is taken away, and the hub shows its plain sign-in form - /api/me not asked, /dashboard not opened",
      freed && F2.flag === null && F2.status === "" && F2.frameHidden === true && flagged.url() === HUB && A.session === false && d.auth.includes("POST /neondb/auth/sign-out") && !d.site.some((r) => r.path.startsWith("/api/") || r.path === "/dashboard") && same(W.drew.slice(k), ["gate"]) && calm(d),
      flagged.url() + " " + JSON.stringify(F2) + " drew: " + W.drew.slice(k).join() + " " + tell(d));
    m = mark(); k = W.drew.length;
    if (freed) await signInWith(flagged);   // (no sign-in form: nothing to fill in, and the check fails by its words)
    const afterFlag = freed && await waited((timeout) => flagged.waitForURL(DASH, { timeout })) && await drawn(flagged, "#fresh", EXPECT["#fresh"]);
    d = since(m);
    check("... after which a sign-in with the form works as always: the gate lets the account in and the hub sends it on to the Main Dashboard",
      afterFlag && flagged.url() === DASH && meAsked(d).length === 1 && W.drew.slice(k).length === 0 && calm(d), flagged.url() + " drew: " + W.drew.slice(k).join() + " " + tell(d));
    A.session = true;
    await ctxF.close();

    // ---- 3j. an account that is signed in but is not on the site's list ---------------------------------------------------------------
    const ctxJ = await openContext(1440, 900), other = await ctxJ.newPage();
    A.as = "stranger"; m = mark();
    await other.goto(DASH);
    const turnedAway = await ended(other, "forbidden"), X = await read(other);
    d = since(m);
    check("an account that is signed in at the sign-in service but is not on the site's list: /api/dash answers 403 and the page ENDS with \"This account is not allowed to see the practice data\" and a link home - no figure, one refused request and no second try",
      turnedAway && over(X, "forbidden", "This account is not allowed to see the practice data") && same(d.site.filter((r) => r.path.startsWith("/api/")).map((r) => r.path), ["/api/dash"]) && onlyStatus(butCancelled(d), 403, 1) && d.failed.length <= 1 && other.url() === DASH, tell(d) + " " + JSON.stringify(X.notice));
    await shot(other, "dashboard-account-not-allowed");
    A.as = "owner";
    await ctxJ.close();

    // ---- 3k. the idle limit: the clock is moved by hand ---------------------------------------------------------------------------------
    // The limit is the site's own 30 minutes. The test browser's clock jumps minutes at a time ("the lid was closed"): every timer
    // that came due runs once.
    // First the Main Dashboard ALONE in the browser - no hub tab that could sign out in its place: the limit must be the page's own.
    const ctxK = await openContext(1440, 900, { clock: "moved" }), alone = await ctxK.newPage();
    A.session = true; S.table = rows();
    await alone.goto(DASH);
    const aloneIn = await drawn(alone, "#fresh", EXPECT["#fresh"]);
    m = mark();
    await ctxK.clock.fastForward(29 * 60_000);
    await alone.waitForTimeout(400);
    const N1 = await read(alone);
    d = since(m);
    check("the Main Dashboard alone in the browser, touched by nobody: after 29 minutes it still shows its figures, nobody was signed out, and the console is calm",
      aloneIn && !N1.notice && N1.cock && !N1.unseen && lacking(N1.blocks["#sq-sub"], EXPECT["#sq-sub"]).length === 0 && !d.auth.some((x) => x.startsWith("POST")) && A.session === true && calm(d), tell(d) + " " + JSON.stringify(N1.notice));
    m = mark();
    // The clock jumps to minute 31 and STANDS STILL there: the timers that came due have run once, nothing later runs. The page
    // was ended in that jump; its notice is built a moment later, by a timer of the site's script that now waits for the clock.
    await ctxK.clock.pauseAt(new Date(Date.parse(NOW) + 31 * 60_000));
    await alone.waitForTimeout(250);
    const N15 = await read(alone);
    check("minute 31, the clock held still at the very moment of the end: the notice is not built yet, and ALREADY nothing the page drew is on screen (the whole document is out of sight - no text of it is in view)",
      aloneIn && N15.unseen && N15.visible === "" && !N15.notice, JSON.stringify({ unseen: N15.unseen, notice: N15.notice, inView: N15.visible.slice(0, 160) }));
    await ctxK.clock.resume();
    const aloneOut = await ended(alone, "idle");
    // the sign-in service's answer clears the flag: wait for that, not for a fixed time
    const flagGone = aloneOut && await waited((timeout) => alone.waitForFunction((k) => localStorage.getItem(k) === null, PENDING, { timeout, polling: 50 }));
    const N2 = await read(alone);
    d = since(m);
    const aloneSignOuts = d.auth.filter((x) => x === "POST /neondb/auth/sign-out").length, aloneKept = keptAfter(N2.kept);
    check("... the clock runs again: 31 minutes without activity, the limit is 30 - the page has signed the browser out ITSELF: \"Signed out after 30 minutes without activity\" and a link home, no figure in the document, the session ended at the sign-in service (one sign-out request), the sign-out flag cleared once that is confirmed, the address still /dashboard",
      aloneOut && flagGone && over(N2, "idle", "Signed out after 30 minutes without activity") && aloneSignOuts === 1 && A.session === false && !JSON.parse(N2.kept)[0].some(([k]) => k === PENDING) && alone.url() === DASH && d.outside.length === 0 && d.said.length === 0,
      tell(d) + " " + JSON.stringify(N2.notice) + " " + N2.kept.slice(0, 200));
    check("... and what the browser keeps for the site after that sign-out is only what this site names: no token, no figure", aloneKept.ok, aloneKept.said);
    A.session = true;
    await ctxK.close();

    // Then two tabs. Activity is shared between the tabs of the site, so a tab left alone must not sign out the tab in use; the
    // clock jumps ten minutes at a time.
    const ctxI = await openContext(1440, 900, { clock: "moved" }), hubTab = await ctxI.newPage(), dashTab = await ctxI.newPage();
    A.session = true; S.table = rows();
    await hubTab.goto(HOME);   // (12/10/2026) "/#home": with a session the bare address would be sent on to the Main Dashboard
    const hubIn = await visible(hubTab, button);
    await dashTab.goto(DASH);
    const dashIn = await drawn(dashTab, "#fresh", EXPECT["#fresh"]);
    // the test listens on the site's session channel from the Main Dashboard tab, to count what the hub's tab says there
    await dashTab.evaluate(() => { window.__seen = 0; new BroadcastChannel("ehpa-session").addEventListener("message", (e) => { if (e.data === "seen") window.__seen++; }); });
    m = mark();
    let told = 0;
    for (let i = 0; i < 4; i++) {   // forty minutes: the hub is used every ten, the Main Dashboard tab is not touched once
      await ctxI.clock.fastForward(10 * 60_000);
      await hubTab.waitForTimeout(120);
      await hubTab.mouse.move(300 + 20 * i, 200); await hubTab.keyboard.press("Shift");
      if (await waited((timeout) => dashTab.waitForFunction((n) => window.__seen >= n, i + 1, { timeout, polling: 50 }))) told++;
      await hubTab.waitForTimeout(60);
    }
    const D1 = await read(dashTab), hubStill = await hubTab.isVisible(button);
    d = since(m);
    check("two tabs of the site, forty minutes: someone works in the hub (the mouse, a key - every ten minutes; each time the hub's tab says \"seen\" to the other tabs) while the Main Dashboard tab is left alone. NOBODY is signed out: the hub is still signed in, the Main Dashboard still shows its figures, and the sign-in service was never asked to end the session",
      hubIn && dashIn && told === 4 && hubStill && !D1.notice && D1.cock && !D1.unseen && lacking(D1.blocks["#sq-sub"], EXPECT["#sq-sub"]).length === 0 && !d.auth.some((x) => x.startsWith("POST")) && d.outside.length === 0, "the hub's tab said \"seen\" " + told + " of 4 times; " + tell(d) + " " + JSON.stringify(D1.notice));
    // the other way round, forty more minutes: the Main Dashboard is used every ten, the hub's tab is not touched once
    await hubTab.evaluate(() => { window.__seen = 0; new BroadcastChannel("ehpa-session").addEventListener("message", (e) => { if (e.data === "seen") window.__seen++; }); });
    m = mark();
    let backTold = 0;
    for (let i = 0; i < 4; i++) {
      await ctxI.clock.fastForward(10 * 60_000);
      await dashTab.waitForTimeout(120);
      await dashTab.mouse.move(300 + 20 * i, 200); await dashTab.keyboard.press("Shift");
      if (await waited((timeout) => hubTab.waitForFunction((n) => window.__seen >= n, i + 1, { timeout, polling: 50 }))) backTold++;
      await dashTab.waitForTimeout(60);
    }
    const D3 = await read(dashTab), hubKept = await hubTab.isVisible(button);
    d = since(m);
    check("the other way round, forty more minutes: someone works on the Main Dashboard (each time its tab says \"seen\") while the hub's tab is left alone. Again NOBODY is signed out: the hub - idle for 40 minutes by itself - is still signed in, the Main Dashboard still shows its figures, and the sign-in service was never asked to end the session",
      backTold === 4 && hubKept && !D3.notice && D3.cock && !D3.unseen && lacking(D3.blocks["#sq-sub"], EXPECT["#sq-sub"]).length === 0 && !d.auth.some((x) => x.startsWith("POST")) && d.outside.length === 0, "the Main Dashboard's tab said \"seen\" " + backTold + " of 4 times; " + tell(d) + " " + JSON.stringify(D3.notice));
    m = mark();
    await ctxI.clock.fastForward(31 * 60_000);   // and now nobody touches either tab
    const dashOut = await waited((timeout) => dashTab.waitForSelector("#ehpa-ended", { timeout })), hubOut = await visible(hubTab, "#form-signin");
    await dashTab.waitForTimeout(300);
    const D2 = await read(dashTab);
    d = since(m);
    const signOuts = d.auth.filter((x) => x === "POST /neondb/auth/sign-out").length, idleKept = keptAfter(D2.kept);
    check("then nobody uses either tab for 31 minutes: the idle limit signs the browser out - the Main Dashboard's figures are gone (\"Signed out after 30 minutes without activity\", or \"Signed out in another tab\" when the hub was first), the hub is back at its sign-in form, and the session was ended at the sign-in service",
      dashOut && hubOut && Boolean(D2.notice) && ["idle", "tab"].includes(D2.notice.why) && D2.notice.alone && D2.notice.link === "/?from=dashboard" && D2.apps.n === 0 && !D2.cock && noFigure(D2) && signOuts >= 1 && A.session === false && dashTab.url() === DASH && d.outside.length === 0, tell(d) + " " + JSON.stringify(D2.notice));
    check("... and what the browser keeps for the site after that sign-out is, again, only what this site names: no token, no figure", idleKept.ok, idleKept.said);
    console.log("     the Main Dashboard tab then says: " + (D2.notice ? JSON.stringify(D2.notice.text.slice(0, 90)) : "nothing") + "; sign-out requests to the sign-in service: " + signOuts);
    await shot(dashTab, "dashboard-signed-out-idle");
    A.session = true;
    await ctxI.close();

    // ---- 3l. the landing page (12/10/2026): the hub sends a signed-in person on to the Main Dashboard -------------------------------------
    // The rule is the hub's (src/client.ts, "the landing page"); it is held here in a real browser, against the real Function and
    // the real sign-in client. Situation 1: the hub STARTS at the bare address "/" with a session. Situation 2: a person has just
    // signed in or signed up with the form on the hub, at an address with no "#..." part. In both, only after GET /api/me
    // answered 200. Everything else must stay on the hub.
    const ctxL = await openContext(1440, 900), land = await ctxL.newPage();
    A.session = true; A.as = "owner"; S.jwks = goodKeys; S.table = rows();
    await land.goto(SITE.origin + "/health");
    const len0 = await land.evaluate(() => history.length);
    m = mark(); k = W.drew.length;
    await land.goto(HUB, { waitUntil: "commit" });
    const sentOn = await waited((timeout) => land.waitForURL(DASH, { timeout })) && await drawn(land, "#fresh", EXPECT["#fresh"]);
    d = since(m);
    const len1 = sentOn ? await land.evaluate(() => history.length) : -1, LP = sentOn ? await read(land) : null;
    const upTo = d.site.findIndex((r) => r.path === "/dashboard"), byHub = d.site.slice(0, upTo < 0 ? d.site.length : upTo);
    check("the bare address \"/\" with a session: the hub asks the sign-in service who is signed in, then GET /api/me ONCE with the session token, gets 200, and sends the browser on to /dashboard - where the figures are drawn, with a calm console and no policy violation. Before it left, the hub asked the site for itself, its two scripts and /api/me, and nothing else",
      sentOn && land.url() === DASH && same(byHub.map((r) => r.method + " " + r.path).sort(), ["GET /", "GET /api/me", "GET /app.js", "GET /theme.js"]) && byHub.filter((r) => r.bearer).map((r) => r.path).join() === "/api/me"
      && d.auth[0] === "GET /neondb/auth/get-session" && d.auth.every((x) => x === "GET /neondb/auth/get-session" || x === "GET /neondb/auth/token") && calm(d) && LP.policy.length === 0 && linked(LP), land.url() + " " + tell(d));
    check("... the hub drew nothing of its own before it left: neither its sign-in form nor its home page was on screen for a moment, and its status line said nothing", sentOn && W.drew.slice(k).length === 0 && d.status.length === 0, "drew: " + W.drew.slice(k).join() + " said: " + JSON.stringify(d.status));
    const landKept = sentOn ? keptAfter(LP.kept) : { ok: false, said: "the browser was not sent on" };
    check("... and nothing was kept for the rule: on /dashboard the browser holds for the site only names the site already had - nothing in the tab's own storage, no cookie, no token. The hub decides anew each time it starts", landKept.ok, landKept.said);
    await land.goBack();
    await land.waitForTimeout(300);
    check("... and it left with location.replace: the browser's history grew by ONE entry, not two (the hub's own entry became the Main Dashboard's), so Back leads to the page before - not to the hub, which would send the browser on again",
      sentOn && len1 === len0 + 1 && land.url() === SITE.origin + "/health", "history " + len0 + " -> " + len1 + ", Back led to " + land.url());

    // every other address stays on the hub, session or not: the hub draws what it has always drawn there and asks /api/me nothing
    const opened = async (pg, address, shows) => {   // a fresh load of the address (through /health, so that it IS a load)
      await pg.goto(SITE.origin + "/health");
      const m0 = mark(), k0 = W.drew.length;
      await pg.goto(address);
      const up = await visible(pg, shows);
      await pg.waitForTimeout(300);
      const x = since(m0);
      return { up, url: pg.url(), me: meAsked(x).length, drew: W.drew.slice(k0), d: x };
    };
    for (const [address, shows, what] of [
      [HOME, homeDrawn, "where the Applications link arrives"],
      [HUB + "#db/overview", '#appbar a[data-app="db"][aria-current]', "a deep link into an application"],
      [FROM, homeDrawn, "where the Main Dashboard's notices lead"],
      [FROM + "#home", homeDrawn, "both parts"],
      [HUB + "?", homeDrawn, "a lone \"?\" at the end counts as a part"],
      [HUB + "#", homeDrawn, "a lone \"#\" at the end counts as a part"]]) {
      const r = await opened(land, address, shows);
      check("with a session, \"" + address.slice(SITE.origin.length) + "\" (" + what + ") STAYS on the hub: its page is drawn there, /api/me is not asked, /dashboard is not opened",
        r.up && r.url === address && r.me === 0 && !r.d.site.some((x) => x.path === "/dashboard") && r.drew.includes("app") && calm(r.d), r.url + " drew: " + r.drew.join() + " " + tell(r.d));
    }

    // the gate does not let the account in: whatever /api/me answers but 200, the hub stays and shows what it has always shown
    const refusals = [
      ["401 (the session token no longer verifies)", 401, () => { S.jwks = otherKeys; }, () => { S.jwks = goodKeys; }],
      ["403 (an account that is not on the site's list)", 403, () => { A.as = "stranger"; }, () => { A.as = "owner"; }],
      ["500 (the database fails the sign-in check)", 500, () => { A.as = "shaky"; S.lookupFails = true; }, () => { A.as = "owner"; S.lookupFails = false; }]];
    for (const [what, status, set, unset] of refusals) {
      set();
      const r = await opened(land, HUB, "#signout");
      unset();
      const notes = r.d.said.filter((x) => x.includes("Failed to load resource: the server responded with a status of " + status));
      check("the bare address with a session, and /api/me answers " + what + ": the hub STAYS - it asked /api/me once, did not open /dashboard, and shows its own frame with the Sign out button, as it always has for such an account (the console holds only the browser's notes of the " + status + "s)",
        r.up && r.url === HUB && r.me === 1 && !r.d.site.some((x) => x.path === "/dashboard") && r.drew.includes("app") && notes.length >= 1 && notes.length === r.d.said.length && r.d.failed.length === 0 && r.d.outside.length === 0, r.url + " drew: " + r.drew.join() + " " + tell(r.d));
    }
    // ... no answer at all: the connection is dropped under the request
    await land.route(SITE.origin + "/api/me", (route) => route.abort("connectionreset"));
    const dropped = await opened(land, HUB, homeDrawn);
    await land.unroute(SITE.origin + "/api/me");
    check("the bare address with a session, and the connection is dropped under GET /api/me (no answer at all): the hub STAYS and draws its home page",
      dropped.up && dropped.url === HUB && !dropped.d.site.some((x) => x.path === "/dashboard") && dropped.drew.includes("app") && dropped.d.failed.length === 1 && dropped.d.failed[0].startsWith("GET " + SITE.origin + "/api/me ") && dropped.d.outside.length === 0, dropped.url + " drew: " + dropped.drew.join() + " " + tell(dropped.d));
    // ... an answer that is a 200 but names no account (emptied on the way, say): not "let in". The site's real answer is fetched
    // and handed to the page with its own status and headers and an empty object in the account's place
    await land.route(SITE.origin + "/api/me", async (route) => { const response = await route.fetch(); await route.fulfill({ response, body: "{}" }); });
    const hollow = await opened(land, HUB, homeDrawn);
    await land.unroute(SITE.origin + "/api/me");
    check("the bare address with a session, and GET /api/me is answered 200 without an account in it: the hub STAYS - only a 200 that names the account sends the browser on",
      hollow.up && hollow.url === HUB && !hollow.d.site.some((x) => x.path === "/dashboard") && hollow.drew.includes("app"), hollow.url + " drew: " + hollow.drew.join() + " " + tell(hollow.d));
    // no session at the bare address: the sign-in form, and /api is asked nothing
    A.session = false;
    const signedOut = await opened(land, HUB, "#form-signin");
    check("the bare address with NO session: the hub shows its sign-in form and stays - /api/me is not asked", signedOut.up && signedOut.url === HUB && signedOut.me === 0 && !signedOut.d.site.some((x) => x.path.startsWith("/api/")) && same(signedOut.drew, ["gate"]), signedOut.url + " drew: " + signedOut.drew.join() + " " + tell(signedOut.d));

    // situation 2, at the bare address: a sign-in with the form
    const lenForm = await land.evaluate(() => history.length);
    m = mark(); k = W.drew.length;
    await signInWith(land);
    const formOn = await waited((timeout) => land.waitForURL(DASH, { timeout })) && await drawn(land, "#fresh", EXPECT["#fresh"]);
    d = since(m);
    check("a sign-in with the form at the bare address \"/\": the hub asks /api/me once with the new session's token, gets 200 and replaces itself with /dashboard - the figures are drawn, the hub drew nothing of its own on the way (its status line said \"Signing in…\" and nothing after it), and the browser's history is no longer than before",
      formOn && land.url() === DASH && meAsked(d).length === 1 && meAsked(d)[0].bearer && W.drew.slice(k).length === 0 && same(d.status, ["Signing in…"]) && (await land.evaluate(() => history.length)) === lenForm && calm(d), land.url() + " drew: " + W.drew.slice(k).join() + " " + tell(d));
    const formKept = formOn ? keptAfter((await read(land)).kept) : { ok: false, said: "the browser was not sent on" };
    check("... and nothing was kept for that either: after the form's landing the browser holds for the site only names the site already had (the sign-in client's own note at most) - nothing in the tab's own storage, no cookie, no token", formKept.ok, formKept.said);
    // ... at a deep link: the hub stays and draws the page of that address
    A.session = false;
    const deepGate = await opened(land, HUB + "#db/overview", "#form-signin");
    m = mark(); k = W.drew.length;
    await signInWith(land);
    const deepIn = await visible(land, '#appbar a[data-app="db"][aria-current]');
    await land.waitForTimeout(300);
    d = since(m);
    check("a sign-in with the form at \"/#db/overview\" (a deep link) STAYS on the hub: the page of that address is drawn, /api/me is not asked, /dashboard is not opened",
      deepGate.up && deepIn && land.url() === HUB + "#db/overview" && meAsked(d).length === 0 && !d.site.some((x) => x.path === "/dashboard") && W.drew.slice(k).includes("app") && calm(d), land.url() + " drew: " + W.drew.slice(k).join() + " " + tell(d));
    // ... an account the gate refuses: signed in at the sign-in service, and not sent on
    A.session = false; A.as = "stranger";
    const strangerGate = await opened(land, HUB, "#form-signin");
    m = mark(); k = W.drew.length;
    await signInWith(land, "stranger@invalid.test");
    const strangerIn = await visible(land, "#signout");
    await land.waitForTimeout(300);
    d = since(m);
    A.as = "owner";
    check("a sign-in with the form at \"/\" by an account that is not on the site's list: /api/me answers 403 and the hub STAYS - its frame with the Sign out button is shown, as always for such an account, and /dashboard is not opened",
      strangerGate.up && strangerIn && land.url() === HUB && meAsked(d).length === 1 && !d.site.some((x) => x.path === "/dashboard") && W.drew.slice(k).includes("app") && d.said.length >= 1 && d.said.every((x) => x.includes("Failed to load resource: the server responded with a status of 403")), land.url() + " drew: " + W.drew.slice(k).join() + " " + tell(d));
    // ... the other form of that page: creating an account
    A.session = false;
    const signUpGate = await opened(land, HUB, "#form-signin");
    m = mark(); k = W.drew.length;
    await land.click("#toggle-signup"); await land.fill("#su-name", "An Invented Name"); await land.fill("#su-email", OWNER); await land.fill("#su-password", "not-a-real-password"); await land.click('#form-signup button[type="submit"]');
    const signUpOn = await waited((timeout) => land.waitForURL(DASH, { timeout })) && await drawn(land, "#fresh", EXPECT["#fresh"]);
    d = since(m);
    check("the page's other form, Create account, at \"/\": once the gate lets the new account in (GET /api/me, 200) the hub sends it on to /dashboard as well, having drawn nothing of its own",
      signUpGate.up && signUpOn && land.url() === DASH && d.auth.includes("POST /neondb/auth/sign-up/email") && meAsked(d).length === 1 && W.drew.slice(k).length === 0 && same(d.status, ["Creating the account…"]) && calm(d), land.url() + " drew: " + W.drew.slice(k).join() + " " + tell(d));

    // The return from Google sign-in. The hub asks Google to come back to the bare address (callbackURL: origin + "/"); the sign-in
    // service returns there with a one-time word on the address ("?neon_auth_session_verifier=..."), the sign-in client reads the
    // session WITH that word and takes it off the address. So the address is bare by the time the hub looks at it - which it does
    // after the session was read - and situation 1 sends the account on.
    A.session = true; A.as = "owner";
    await land.goto(SITE.origin + "/health");
    m = mark(); k = W.drew.length;
    await land.goto(HUB + "?neon_auth_session_verifier=" + WORD, { waitUntil: "commit" });
    const fromGoogle = await waited((timeout) => land.waitForURL(DASH, { timeout })) && await drawn(land, "#fresh", EXPECT["#fresh"]);
    d = since(m);
    check("the return from Google sign-in (the bare address with the sign-in service's one-time word on it, and a session): the sign-in client reads the session with the word and takes it off the address, and the hub sends the account on to /dashboard - /api/me asked once, nothing of the hub drawn",
      fromGoogle && land.url() === DASH && d.auth.some((x) => x.startsWith("GET /neondb/auth/get-session?") && x.includes("neon_auth_session_verifier=" + WORD)) && meAsked(d).length === 1 && W.drew.slice(k).length === 0 && calm(d), land.url() + " drew: " + W.drew.slice(k).join() + " " + tell(d));
    A.session = false;
    const noGoogle = await opened(land, HUB + "?neon_auth_session_verifier=" + WORD, "#form-signin");
    check("... and the same address when the sign-in did not produce a session: the hub shows its sign-in form and stays (/api/me is not asked)", noGoogle.up && new URL(noGoogle.url).pathname === "/" && noGoogle.me === 0 && same(noGoogle.drew, ["gate"]), noGoogle.url + " drew: " + noGoogle.drew.join() + " " + tell(noGoogle.d));
    // (12/10/2026, after the review) ... and the whole trip, from the BUTTON. Nothing held where the hub tells Google to come back
    // to, and the words about it were wrong: a Google sign-in started at an address with a "#..." part does NOT stay there. The
    // hub names the bare address from wherever the button is pressed (it always has), so the return is situation 1 and the
    // account ends on the Main Dashboard. The stand-in plays the service and Google in one answer (startSignIn).
    for (const [address, what] of [[HOME, "the home page's own address, with a \"#...\" part"], [HUB + "#db/overview", "a deep link"], [HUB, "the bare address"], [FROM, "where the Main Dashboard's notices lead"]]) {
      A.session = false;
      const gateG = await opened(land, address, "#form-signin"), n0 = A.social.length;
      m = mark(); k = W.drew.length;
      if (gateG.up) await land.click("#google");   // (no sign-in form: no button to press, and the check fails by its words)
      const tripDone = gateG.up && await waited((timeout) => land.waitForURL(DASH, { timeout })) && await drawn(land, "#fresh", EXPECT["#fresh"]);
      d = since(m);
      const G = A.social.slice(n0);
      check("\"Continue with Google\" pressed at \"" + address.slice(SITE.origin.length) + "\" (" + what + "): the hub asks the sign-in service ONCE for a Google sign-in that comes back to the bare address of the site (its origin and \"/\", nothing after it) - and the return ends on the Main Dashboard, address /dashboard with nothing after it: /api/me asked once, nothing of the hub drawn on the way back, and its status line said only \"Opening Google sign-in…\"",
        gateG.up && G.length === 1 && G[0].provider === "google" && G[0].callbackURL === HUB && tripDone && land.url() === DASH && d.site.some((r) => r.path === "/?neon_auth_session_verifier=" + WORD) && meAsked(d).length === 1
        && W.drew.slice(k).length === 0 && same(d.status, ["Opening Google sign-in…"]) && calm(d), land.url() + " asked for: " + JSON.stringify(G) + " drew: " + W.drew.slice(k).join() + " " + tell(d));
    }
    A.session = true;
    await ctxL.close();

    // (12/10/2026, after the review) A sign-out in ANOTHER tab while this one waits for the gate's answer. The hub has drawn
    // nothing then, and the word on the tabs' channel used to be dropped: when the wait ended in "stay" the tab came up signed
    // in, and took away the flag of a sign-out that had not been confirmed. Two tabs of one browser: the first shows the hub's
    // home page; the second is opened at the bare address and its GET /api/me is held by the test; the first signs out - the
    // sign-in service confirms it, or does not; then the held request ends - dropped (the wait ends in "stay"), or let through
    // and answered 200 (the wait ends in "go": the rule holds, and the Main Dashboard is the one that finds the session gone).
    for (const [refused, answered] of [[true, false], [false, false], [false, true], [true, true]]) {
      const ctxT = await openContext(1440, 900), one = await ctxT.newPage(), two = await ctxT.newPage();
      A.session = true; A.as = "owner"; A.signOutRefused = refused;
      await one.goto(HOME);
      const oneUp = await visible(one, homeDrawn) && await visible(one, "#signout");
      let letGo = () => {}, came = () => {}; const held = new Promise((done) => { letGo = done; }), reached = new Promise((done) => { came = done; });
      await two.route(SITE.origin + "/api/me", async (route) => { came(); await held; try { if (answered) await route.continue(); else await route.abort("connectionreset"); } catch { /* the tab is gone */ } });
      m = mark(); k = W.drew.length;
      await two.goto(HUB, { waitUntil: "commit" });
      const waiting = await Promise.race([reached.then(() => true), new Promise((done) => setTimeout(() => done(false), patience))]);
      const before = waiting ? await two.evaluate(() => { const gate = document.getElementById("gate"), frame = document.getElementById("app"); return { gate: gate ? gate.hidden : null, app: frame ? frame.hidden : null }; }) : null;
      const outAt = A.asked.length;
      if (oneUp) await one.click("#signout");
      const oneOut = oneUp && await visible(one, "#form-signin");
      // the first tab has the service's answer: refused, it says so; confirmed, it has taken its flag away again. (The word on
      // the channel was sent before the service was even asked, so the second tab has long heard it.)
      const oneKnows = oneOut && await waited((timeout) => one.waitForFunction(([key, no]) => (no ? /did not confirm the sign-out/.test(document.getElementById("status").textContent) : localStorage.getItem(key) === null), [PENDING, refused], { timeout, polling: 50 }));
      await one.waitForTimeout(300);
      const flagThen = await one.evaluate((key) => localStorage.getItem(key), PENDING), outAsked = A.asked.slice(outAt).filter((x) => x === "POST /neondb/auth/sign-out").length;
      const setUp = oneUp && waiting && before.gate === true && before.app === true && oneOut && oneKnows && outAsked >= 1 && flagThen === (refused ? "1" : null);
      const story = "two tabs: the second starts at the bare address and waits for the gate's answer (nothing drawn yet); the first signs out and the sign-in service " + (refused ? "does NOT confirm it - the flag is set" : "confirms it") + "; then the second tab's request " + (answered ? "is answered 200" : "is dropped");
      letGo();
      if (!answered) {
        const twoOut = waiting && await visible(two, "#form-signin");
        await two.waitForTimeout(500);
        d = since(m);
        const T = await hubSays(two);
        check(story + " - the second tab stays, and it stays signed OUT: its sign-in form with \"Signed out in another tab.\", at the bare address. It shows no account, asks for none of the hub's data, does not open /dashboard, and the flag is " + (refused ? "still there for the one who finishes that sign-out" : "not set"),
          setUp && twoOut && T.status === "Signed out in another tab." && T.frameHidden === true && T.url === HUB && T.flag === flagThen && A.session === refused
          && !d.site.some((r) => r.path === "/dashboard" || r.path.startsWith("/api/")) && W.drew.slice(k).every((x) => x === "gate") && d.outside.length === 0 && d.failed.length === 1 && d.failed[0].startsWith("GET " + SITE.origin + "/api/me "),
          JSON.stringify({ oneUp, waiting, before, oneOut, oneKnows, outAsked, twoOut, T, flagThen, session: A.session }) + " drew: " + W.drew.slice(k).join() + " " + tell(d));
      } else {
        const why = refused ? "pending" : "nosession", head = refused ? "This page stays signed out" : "Sign in to see the Main Dashboard";
        const onDash = waiting && await waited((timeout) => two.waitForURL(DASH, { timeout })) && await ended(two, why);
        await two.waitForTimeout(300);
        d = since(m);
        const P = await read(two), flagNow = await two.evaluate((key) => localStorage.getItem(key), PENDING);
        check(story + " - the rule holds: the second tab goes on to /dashboard, and the hub has drawn nothing and shown no account. There the Main Dashboard's own script " + (refused ? "finds the flag and stays signed out (\"This page stays signed out\"; the flag is still there)" : "finds the session gone (\"Sign in to see the Main Dashboard\")")
          + ": no figure, /api/dash never asked, and the notice's link leads to the hub at /?from=dashboard",
          setUp && onDash && two.url() === DASH && over(P, why, head) && meAsked(d).length === 1 && !d.site.some((r) => r.path.startsWith("/api/") && r.path !== "/api/me") && W.drew.slice(k).every((x) => x === "gate")
          && flagNow === flagThen && A.session === refused && d.failed.length === 0 && d.outside.length === 0,
          two.url() + " " + JSON.stringify({ oneUp, waiting, before, oneOut, oneKnows, outAsked, onDash, flagThen, flagNow, session: A.session, notice: P.notice }) + " drew: " + W.drew.slice(k).join() + " " + tell(d));
      }
      A.signOutRefused = false; A.session = true;
      await ctxT.close();
    }

    // /api/me does not answer in time. The hub waits 8 seconds and no longer: then it is drawn as always, and an answer that
    // comes later moves nothing. The test browser's clock stands still and is moved by hand; the request is held by the test.
    const ctxS = await openContext(1440, 900, { clock: "moved" }), slow = await ctxS.newPage();
    A.session = true; A.as = "owner";
    let letMe = () => {}, meCame = () => {}; const meHeld = new Promise((done) => { letMe = done; }), meReached = new Promise((done) => { meCame = done; });
    await slow.route(SITE.origin + "/api/me", async (route) => { meCame(); await meHeld; try { await route.continue(); } catch { /* the tab is gone */ } });
    await ctxS.clock.pauseAt(new Date(Date.parse(NOW) + 60_000));   // from here time passes only when the test says so
    m = mark(); k = W.drew.length; const answered = W.answers.length;
    await slow.goto(HUB, { waitUntil: "commit" });
    let onItsWay = false;
    for (let i = 0; i < 100 && !onItsWay; i++) { onItsWay = await Promise.race([meReached.then(() => true), new Promise((done) => setTimeout(() => done(false), 100))]); if (!onItsWay) await ctxS.clock.runFor(10); }   // (a timer of the sign-in client, if it needs one, gets its turn)
    const hubNow = () => slow.evaluate(() => ({ app: document.getElementById("app").hidden, gate: document.getElementById("gate").hidden, main: document.getElementById("main").childNodes.length, url: location.href }));
    await ctxS.clock.runFor(6_800);
    await slow.waitForTimeout(200);
    const at7 = onItsWay ? await hubNow() : null;
    check("GET /api/me does not answer: almost 7 seconds later the hub still waits - it has drawn nothing (no sign-in form, no home page) and gone nowhere",
      onItsWay && at7.app && at7.gate && at7.main === 0 && at7.url === HUB && W.drew.slice(k).length === 0, JSON.stringify(at7) + " drew: " + W.drew.slice(k).join());
    await ctxS.clock.runFor(1_300);   // 8 seconds have passed since the hub asked
    await ctxS.clock.resume();
    const drawnLate = await visible(slow, homeDrawn);
    const at8 = await hubNow();
    check("... after 8 seconds without an answer the hub is drawn as always: its home page, at the bare address, signed in", onItsWay && drawnLate && !at8.app && at8.url === HUB && W.drew.slice(k).includes("app"), JSON.stringify(at8) + " drew: " + W.drew.slice(k).join());
    letMe();   // now the answer comes: 200, late
    let lateCame = false;
    for (let i = 0; i < 100 && !lateCame; i++) { lateCame = W.answers.slice(answered).some((a) => a.path === "/api/me" && a.status === 200); if (!lateCame) await slow.waitForTimeout(50); }
    await slow.waitForTimeout(500);
    d = since(m);
    check("... and the late answer (200, after the 8 seconds) moves nothing: the hub is still at the bare address with its home page, /dashboard was not opened",
      lateCame && slow.url() === HUB && await slow.isVisible(homeDrawn) && meAsked(d).length === 1 && !d.site.some((x) => x.path === "/dashboard") && calm(d), slow.url() + " " + tell(d));
    await ctxS.close();

    // ---- 3m. in all of the above --------------------------------------------------------------------------------------------------------
    const known = new Set(["/", "/app.js", "/theme.js", "/health", "/dashboard", SHIM_PATH, ...pageFiles, GUARD_PATH]);
    // (12/10/2026) a page's address may carry a "?..." part now. The only ones the browser ever sent: the fixed one of the notices'
    // link, a lone "?" (a test above), and the sign-in service's one-time word (the Google return above)
    const partsOf = (path) => { const i = path.indexOf("?"); return i < 0 ? [path, ""] : [path.slice(0, i), path.slice(i)]; };
    const fixedParts = new Set(["", "?", "?from=dashboard", "?neon_auth_session_verifier=" + WORD]);
    const strange = SITE.asked.filter((r) => !r.path.startsWith("/api/") && !(known.has(partsOf(r.path)[0]) && (partsOf(r.path)[1] === "" || (partsOf(r.path)[0] === "/" && fixedParts.has(partsOf(r.path)[1]))))).map((r) => r.path);
    check("in all of the above (" + SITE.asked.length + " requests to the site, " + A.asked.length + " to the sign-in stand-in) the browser asked no other host for anything, and the site only for its pages, their scripts and /api - the hub's address with nothing after it but \"?from=dashboard\" (the notices' link), a lone \"?\" or the sign-in service's one-time word, every other page with nothing after it",
      W.outside.length === 0 && strange.length === 0 && SITE.broken.length === 0 && SITE.asked.some((r) => r.path === "/?from=dashboard"), JSON.stringify({ outside: W.outside, strange, broken: SITE.broken }));
    const everyAddress = JSON.stringify(SITE.asked.map((r) => r.path)) + JSON.stringify(A.asked);
    check("... and no address the browser asked for, of the site or of the sign-in stand-in, held a session token (" + A.issued.length + " tokens were issued in this run): the token travels in the Authorization header only",
      A.issued.length > 20 && A.issued.every((t) => !everyAddress.includes(t)) && !/eyJ[A-Za-z0-9_-]{16,}\.eyJ/.test(everyAddress), everyAddress.slice(0, 300));
    const unguarded = W.answers.filter((a) => !guardedBy(a.headers, A.origin)), byStatus = {};
    for (const a of W.answers) byStatus[a.status] = (byStatus[a.status] || 0) + 1;
    check("every answer the site gave a browser (" + W.answers.length + ": " + Object.entries(byStatus).map(([k, v]) => v + " with " + k).join(", ") + ") carried the site's whole policy - compared word for word, with the sign-in service's address of this run - and no-store, nosniff, no-referrer",
      W.answers.length > 40 && unguarded.length === 0 && [200, 401, 403, 500].every((k) => byStatus[k] > 0), JSON.stringify(unguarded.slice(0, 3)));
    const consoleText = W.lines.join("\n"), kinds = [...new Set(W.lines.map((l) => l.split(":")[0]))];
    check("no line the browsers' consoles got, of any kind (" + W.lines.length + " lines: " + (kinds.join(", ") || "none") + "), holds a token or a figure", A.issued.every((t) => !consoleText.includes(t)) && !/eyJ[A-Za-z0-9_-]{16,}/.test(consoleText) && !/Bearer\s+\S{12,}/.test(consoleText) && FIGURES.every((f) => !consoleText.includes(f)), W.lines.filter((l) => /eyJ|Bearer/.test(l)).slice(0, 3).join(" | "));

    // ---- 3n. asked directly, with no browser in between ----------------------------------------------------------------------------------
    const direct = (path, headers = {}) => new Promise((done, fail) => { http.get(SITE.origin + path, { headers }, (rs) => { const parts = []; rs.on("data", (x) => parts.push(x)); rs.on("end", () => done({ status: rs.statusCode, headers: rs.headers, body: Buffer.concat(parts).toString("utf8") })); }).on("error", fail); });
    const bearer = (t) => ({ authorization: "Bearer " + t });
    A.session = true; A.as = "owner"; S.jwks = goodKeys; S.fail = false; S.table = rows();
    const good = await A.sign("owner"), notListed = await A.sign("stranger");
    const r200 = await direct("/api/dash", bearer(good)), r401 = await direct("/api/dash"), r401b = await direct("/api/dash", bearer(good.slice(0, -6) + "AAAAAA")), r403 = await direct("/api/dash", bearer(notListed));
    S.fail = true; const r500 = await direct("/api/dash", bearer(good)); S.fail = false;
    const r404 = await direct("/nothing-here"), r404b = await direct(scriptPath(SITE.scripts + 1)), r404c = await direct("/api/nothing-here", bearer(good));
    const gated = [r200, r401, r401b, r403, r500, r404, r404b, r404c];
    check("asked directly: /api/dash answers 200 to the owner's token (with the documents), 401 with no token and with a spoiled one, 403 to the token of an account that is not on the list, 500 when the database refuses; an address the site does not have answers 404 - and EVERY one of these answers carries the whole policy, no-store, nosniff and no-referrer",
      same(gated.map((r) => r.status), [200, 401, 401, 403, 500, 404, 404, 404]) && gated.every((r) => guardedBy(r.headers, A.origin)) && r200.body.includes('"dollars":48250') && [r401, r401b, r403, r500, r404, r404b, r404c].every((r) => FIGURES.every((f) => !r.body.includes(f)) && !r.body.includes("48250")),
      JSON.stringify(gated.map((r) => [r.status, guardedBy(r.headers, A.origin)])));
    // the addresses the site answers WITHOUT a session, asked once more now that the documents have been served many times: no open
    // answer may hold anything of them (a copy of the last answer kept in a public script, say)
    const openPaths = ["/", "/app.js", "/theme.js", "/health", "/dashboard", SHIM_PATH, ...pageFiles, GUARD_PATH];
    const telltales = [...FIGURES, ...Object.values(docs()).map((x) => x.id), "Invented figures for the offline test", "the feed file of Dec 6", "stranger@invalid.test", OWNER];
    const openAgain = []; for (const path of openPaths) openAgain.push({ path, r: await direct(path) });
    const leaky = openAgain.filter(({ r }) => !(r.status === 200 && guardedBy(r.headers, A.origin) && telltales.every((t) => !r.body.includes(t)) && A.issued.every((t) => !r.body.includes(t)) && !/eyJ[A-Za-z0-9_-]{16,}\.eyJ/.test(r.body)));
    check("after the documents were served " + SITE.asked.filter((r) => r.path === "/api/dash" && r.bearer).length + " times, every address the site answers WITHOUT a session (" + openPaths.join(", ") + ") is asked once more, with no session: each answers 200 under the same headers, and none holds a figure of the documents, a document id, an account's address or a token",
      leaky.length === 0, leaky.map(({ path, r }) => path + " " + r.status + " " + telltales.filter((t) => r.body.includes(t)).join("/")).join(" | "));
    const all = logged.join("\n");
    check("what the Function wrote to its log meanwhile (" + logged.length + " lines: refused tokens, the failed query by route and code) holds no token and no figure",
      logged.length >= 2 && logged.some((l) => l.includes("database error GET /api/dash 57014")) && A.issued.every((t) => !all.includes(t)) && FIGURES.every((f) => !all.includes(f)) && !/eyJ[A-Za-z0-9_-]{16,}/.test(all), logged.slice(0, 6).join(" | "));
    if (SHOTS) console.log("     " + shots + " screenshots written to " + SHOTS);
  } finally {
    console.error = quiet.error; console.warn = quiet.warn;
    try { await browser.close(); } catch { /* it is gone already */ }
    await closeServer(A && A.server); await closeServer(SITE && SITE.server);
  }
}

try {
  if (wanted("bundler")) await partBundler();
  if (wanted("shim")) await partShim();
  if (wanted("browser")) await partBrowser();
} catch (e) {
  check("the test ran to its end", false, e && e.stack ? e.stack : String(e));
} finally {
  rmSync(TMP, { recursive: true, force: true });
}
// The page file is read once, at the start; the bundler's command and the build-order checks read it again. A page that somebody
// saved while this test ran makes those checks fail for no fault of the page - said here in so many words (counted only then).
{ let now = null; try { now = readFileSync(PAGE, "utf8"); } catch { /* the file is gone: said below */ }
  if (now !== HTML) check("the page file was left alone while this test ran", false, PAGE_NAME + " was " + (now === null ? "removed" : "saved again (now sha256 " + sha256(now).slice(0, 12) + ")") + " meanwhile, so some checks above compared two versions of the page - run the test again, or test a copy of the page (--page)"); }
for (const s of SKIPPED) console.log("\nSKIPPED " + s);
const notes = [...(PARTS.size ? ["only: " + [...PARTS].join(", ")] : []), ...SKIPPED.map((s) => "SKIPPED " + s.split(":")[0])];
console.log(`\nehpadb maindash test: ${RAN} checks, ${FAILS.length} failed` + (notes.length ? " (" + notes.join("; ") + ")" : "") + " - page " + PAGE_NAME + " sha256 " + sha256(HTML).slice(0, 12));
process.exit(FAILS.length ? 1 : 0);
