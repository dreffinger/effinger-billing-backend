// PLAIN ENGLISH: the Insurance Refresh Board is shown in two places - the board page (boards/templates/tracker.html) and this
// site's read-only view of the same cards (src/boardview.ts draws it, src/board.ts reads the cards). William, 11/25/2026: "they
// should be synced together and showing the same thing". This test is what keeps them so: it runs the BOARD PAGE'S OWN CODE, cut
// out of tracker.html, next to the site's code over made-up cards, and fails on any difference. So a rule that changes on the
// board and is not carried into the site shows up here as a failing test instead of two pages that quietly disagree.
//   Run next to each other: headline, kindOf, facEntries, facInfo (with the badge of the facility a card's charge came from, and
//   the test for whether that badge still belongs to the card), insIdOf, normCheck, the reading of an amount, and - since
//   12/07/2026 - the three lists: which list a card belongs to (the page's catOf against the site's, over a wide sweep), the row
//   of lists with its counts and dollars, the four tiles, which cards show under every list and filter and in what order, and
//   what an empty list says. For the last four the top of the page's own render() is run with stand-ins for the page's elements.
//   The map of the lists is one file, boards/templates/irb_categories.json: the test fails when the copy the site is built with is
//   not the copy the board page carries.
//   Cannot be run next to each other: whose turn a card is and whether it is new - on the site the database answers those (the
//   view ehpa.insurance_refresh_cards in tools/db/neon_schema.sql). The text of those two rules, with the top of render(), is
//   pinned by a short code: when the text changes, this test fails and says where to carry the change.
//   It also checks what only the site has: the search, the count line, the as-of line, what leaves the server with a card, and
//   that nothing from a card reaches the page as markup.
//   (12/07/2026, after review) Added: the WHOLE of the page's render() is now run, so a card's body is compared card for card
//   (its mark, name, id line, lead words, first sentence, the lines under it - "Also on this chart" among them - its amount, its
//   pills and its counts); the page's drawn() is run for the line under the row and the "Back to the lists" button; the list rule
//   and the row of lists are compared once more under made-up maps put into BOTH sides; and what cannot be run next to each
//   other - what a press does on the board page - is pinned by a second short code.
//   THE REAL-BROWSER PART (Playwright's Chromium, when this computer has it; otherwise one clear SKIPPED line - unless
//   --need-browser was given: then it is a FAILURE, and a deploy gives it). The site's own browser code (src/client/board.ts, with
//   a stand-in for its one call to the server) is put into the site's own page with the site's own styles and PRESSED: every list
//   with every filter, a list that an empty list offers, a search and the ways out of it, signing out, a button with a name that
//   is no list, a card's notes, "Back to the lists", and the row of lists at phone and desk widths. After every press what the
//   browser shows is held against what the board page's own code shows for the same cards, list and filter.
// READS tracker.html, irb_categories.json and the site's source files. WRITES only a throw-away folder in the system's temporary
// place, removed at the end. NEVER touches a database or the network (the browser part is handed its page as text and every
// request it would make is refused). Made-up cards only - no patient ever appears in this file.
// Run: npm test          (from apps/ehpadb; exit 1 on any failure, 2 on a wrong option)
//   --need-browser       the real-browser part MUST run: a computer without Playwright's Chromium fails (a deploy uses it)
//   --part rules|browser run one part only (--part browser is what this test's own check of --need-browser uses)
//   BOARD_PLAYWRIGHT     the name to load as Playwright (that same check uses it; nobody else needs it)
import { build } from "esbuild";
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import { spawnSync } from "node:child_process";
import assert from "node:assert/strict";

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, "..");
// ---- how the test was asked to run ---------------------------------------------------------------------------------------------
const usage = (why) => { console.error("test-boardview: " + why + "\n  use: node scripts/test-boardview.mjs [--need-browser] [--part rules|browser]"); process.exit(2); };
let NEED_BROWSER = false, PART = "";
{ const args = process.argv.slice(2);
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--need-browser") NEED_BROWSER = true;
    else if (args[i] === "--part" && (args[i + 1] === "rules" || args[i + 1] === "browser")) PART = args[++i];
    else usage("unknown option " + JSON.stringify(args[i]) + (args[i] === "--part" ? " (a part is rules or browser)" : ""));
  }
  if (NEED_BROWSER && PART === "rules") usage("--need-browser asks for the real-browser part, which --part rules leaves out"); }
const RULES = PART !== "browser", BROWSER = PART !== "rules";
const PLAYWRIGHT = process.env.BOARD_PLAYWRIGHT || "playwright";
const SKIPPED = [];
const tmp = mkdtempSync(join(tmpdir(), "ehpadb-test-"));
let failed = 0, passed = 0;
const fail = (name, e) => { failed++; console.error("FAIL  " + name + "\n      " + String(e && e.message ? e.message : e).split("\n").slice(0, 6).join("\n      ")); };
// test(): a check of the rules (left out under --part browser). press(): a check of the real-browser part.
const test = (name, fn) => { if (!RULES) return; try { fn(); passed++; } catch (e) { fail(name, e); } };
const press = async (name, fn) => { try { await fn(); passed++; } catch (e) { fail(name, e); } };

try {
  // ---- the site's side: bundle the two modules for node (the map of the lists is bundled with them, as in the real builds) ------
  await build({ entryPoints: [resolve(root, "src/boardview.ts"), resolve(root, "src/board.ts")], outdir: tmp, bundle: true, format: "esm", platform: "node", target: ["node22"], outExtension: { ".js": ".mjs" }, logLevel: "silent" });
  const view = await import(pathToFileURL(join(tmp, "boardview.mjs")).href);
  const server = await import(pathToFileURL(join(tmp, "board.mjs")).href);

  // ---- the board's side: the block of tracker.html that holds its rules, the top of its render(), and its words for the lists ----
  const tracker = readFileSync(resolve(root, "../../boards/templates/tracker.html"), "utf8");
  const MAP_FILE = JSON.parse(readFileSync(resolve(root, "../../boards/templates/irb_categories.json"), "utf8"));
  // where each piece of the page's code starts: in the page as it is, and in a copy of it with another map put in (pageOf, below)
  const RENDER = "function render(){";
  const marksOf = (text) => { const a = text.indexOf("let items=[]; let filter="), b = text.indexOf(RENDER, a), c = text.indexOf("const list=$('#list');", b), d1 = text.indexOf("function drawn(n){", c),
    d2 = text.indexOf("document.querySelectorAll('.chip').forEach", d1), k1 = text.indexOf("const KEEPS=", d2), k2 = text.indexOf("const tabsEl=", k1), t1 = text.indexOf("document.addEventListener('toggle'", k2);
    return { a, b, c, d1, d2, k1, k2, t1 }; };
  const { a, b, c, d1, d2, k1, k2, t1 } = marksOf(tracker);
  assert.ok(a > 0 && b > a, "could not find the board's rules in boards/templates/tracker.html (this test reads the block from `let items=[]; let filter=` up to `function render(){`); update the markers here and carry any rule change into src/boardview.ts");
  assert.ok(c > b, "could not find the top of the board's render() (from `function render(){` up to its `const list=` line); update the markers here");
  assert.ok(d1 > c && d2 > d1, "could not find the board's drawn() (from `function drawn(n){` up to the filter buttons' `document.querySelectorAll('.chip').forEach`); update the markers here");
  assert.ok(k1 > d2 && k2 > k1, "could not find the board's words for the lists (from `const KEEPS=` up to `const tabsEl=`); update the markers here");
  assert.ok(t1 > k2, "could not find the end of what a press does on the board page (its `document.addEventListener('toggle'` line); update the markers here");
  // Stand-ins for the page's elements: render() writes the four tiles, the numbers on the row of lists and the cards into them,
  // and drawn() shows or hides the line under the row and the "Back to the lists" button.
  const mkEl = () => { const cls = new Set(), kids = new Map(); return { textContent: "", innerHTML: "", hidden: false, tabIndex: 0, attrs: {}, cls, setAttribute(k, v) { this.attrs[k] = String(v); },
    classList: { toggle: (n, on) => { if (on) cls.add(n); else cls.delete(n); } }, querySelector: (s) => { if (!kids.has(s)) kids.set(s, { textContent: "0" }); return kids.get(s); }, querySelectorAll: () => [] }; };
  // pageOf(text) = the page's own functions, cut out of the page's text, with the stand-in elements they write into (el).
  //   draw()  sets what the page keeps (its cards, the filter, the list in use) and runs the TOP of the page's render() word for
  //           word: it hands back the cards the page would list, in the page's order, and what an empty list says.
  //   paint() sets the same and runs the page's WHOLE render() - and with it drawn(): it hands back the cards as the page draws
  //           them (the page has no store here, so it draws no compose box - the site has none either).
  //   sibs()  the page's "Also on this chart" line for every card of a board (its chartSibs and sibsLine).
  const pageOf = (text) => {
    const m = marksOf(text), els = new Map(), el = (key) => { if (!els.has(key)) els.set(key, mkEl()); return els.get(key); };
    const orig = new Function("document", "$", "location", text.slice(m.a, m.b) + "\nfunction renderTop(){" + text.slice(m.b + RENDER.length, m.c) + "\nreturn show;\n}\n" + text.slice(m.b, m.d2) + "\n" + text.slice(m.k1, m.k2)
      + "\nreturn { headline, normCheck, insIdOf, kindOf, facEntries, facInfo, facBadge, cfOnCard, turnOf, newness, KIND_LABEL, amt, money, catOf, passes, chartSibs, sibsLine, IRB_CATEGORIES, CAT, TAB_NAMES, catTitle, KEEPS, tabTip, tab0: tabNow,"
      + " draw(o) { items = o.items; filter = o.filter; tabNow = o.tab; const show = renderTop(); return { show, empty: emptyHtml() }; },"
      + " paint(o) { items = o.items; filter = o.filter; tabNow = o.tab; render(); return $('#list').innerHTML; },"
      + " sibs(list) { items = list; return list.map((it) => sibsLine(chartSibs(it.amdid, it.id))); } };")({ getElementById: (id) => el("#" + id), activeElement: null }, (sel) => el(sel), { hash: "" });
    // the line under the row: the page writes its words once, when it opens (outside the pieces cut out here); drawn() shows or hides it
    el("#list-note").textContent = orig.CAT.names.includes(orig.CAT.fallback) ? orig.catTitle(orig.CAT.fallback) + " also keeps " + orig.KEEPS + "." : "";
    return { orig, el };
  };
  const { orig, el } = pageOf(tracker);
  // every name either kindOf knows, read from its own text: a name added or dropped on one side then shows up as a difference
  const words = (fn) => String(fn).match(/[A-Z][A-Z ]*[A-Z]/g) || [];
  const KNOWN = [...new Set([...words(orig.kindOf), ...words(view.kindOf)])];
  // the two pages word a sentence a little differently (a dash there, a full stop here; "row" there, "card" here): the words must agree
  const norm = (s) => String(s).toLowerCase().replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, "&").replace(/\brows?\b/g, (w) => (w === "row" ? "card" : "cards")).replace(/[^a-z0-9]+/g, " ").trim();
  const unesc = (s) => String(s).replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");

  // ---- a stored card, as each side receives it -------------------------------------------------------------------------------
  // A made-up card is the document the board stores: its id and its fields. The board page reads it as {id, ...fields}. The site
  // reads it through the database: viewRow() stands in for the list query of src/board.ts - the columns of the view
  // ehpa.insurance_refresh_cards plus the stored fields the query adds - written here the way the SQL words them. Whose turn and
  // whether it is new are the database's answers on the site; here they are the page's own turnOf and newness, whose text the
  // short code further down pins. siteCard() is the card as the browser gets it: through the server's cardOf() and through JSON.
  const pageItem = (s) => Object.assign({ id: s.docId }, s.body);
  const jtxt = (v) => (v === undefined || v === null ? null : typeof v === "string" ? v : JSON.stringify(v));   // body->>'x'
  const jval = (v) => (v === undefined ? null : v);                                                               // body->'x' inside jsonb_build_object
  const viewRow = (s) => {
    const body = s.body, item = pageItem(s), notes = Array.isArray(body.notes) ? body.notes : [], last = notes.length ? notes[notes.length - 1] : null, lastText = last ? jtxt(last.text) : null;
    return { id: s.docId, patient: jtxt(body.patient), chart: jtxt(body.amdid) || jtxt(body.pid) || null, dob: jtxt(body.dob), turn: orig.turnOf(item), need: jtxt(body.need), why: jtxt(body.why),
      insid: jtxt(body.insid), inscarrier: jtxt(body.inscarrier), mbi: jtxt(body.mbi), insplans: jtxt(body.insplans), facnow: body.facnow && typeof body.facnow === "object" && !Array.isArray(body.facnow) ? body.facnow : null,
      facilities: jtxt(body.facilities), lastfac: jtxt(body.lastfac), lastdos: jtxt(body.lastdos), facility: jtxt(body.facility), updated: jtxt(body.updated),
      notes_n: notes.length, checks_n: Array.isArray(body.checks) ? body.checks.length : 0, api_n: Array.isArray(body.api) ? body.api.length : 0, is_new: orig.newness(item),
      last_note_who: last ? jtxt(last.who) : null, last_note_at: last ? jtxt(last.at) : null, last_note_text: lastText === null ? null : lastText.slice(0, 280), last_note_more: lastText !== null && lastText.length > 280,
      card_raw: { id: body.id === undefined ? s.docId : body.id, need_text: body.need === undefined ? null : typeof body.need === "string", ask: jval(body.ask), cat: jval(body.cat), amount: jval(body.amount),
        chargefac: jval(body.chargefac), amdid: jval(body.amdid), pid: jval(body.pid), chart: jval(body.chart) } };
  };
  const siteCard = (s) => JSON.parse(JSON.stringify(server.cardOf(viewRow(s))));
  // a whole board as the browser gets it: every stored card through the list query's row, the server's cardsOf() and JSON. The rows
  // are handed over in a mixed-up order - a database promises none - and cardsOf() puts them in the order of their ids.
  const mixed = (arr) => arr.map((x, i) => [x, (i * 7919 + 13) % 1009, i]).sort((p, q) => p[1] - q[1] || q[2] - p[2]).map((p) => p[0]);
  const siteCards = (stored) => JSON.parse(JSON.stringify(server.cardsOf(mixed(stored.map(viewRow)))));
  const CARD_KEYS =["id", "patient", "chart", "dob", "turn", "need", "why", "amount", "insid", "inscarrier", "mbi", "insplans", "facnow", "facilities", "lastfac", "lastdos", "facility", "updated", "notes_n", "checks_n", "api_n", "is_new",
    "last_note_who", "last_note_at", "last_note_text", "last_note_more", "list"];
  const st = (o = {}) => ({ filter: "william", list: "all", query: "", open: new Set(), details: new Map(), ...o });

  // ---- made-up inputs --------------------------------------------------------------------------------------------------------
  const long = "This sentence has no full stop and keeps going so that the headline has to be cut at a word boundary somewhere before the two hundred and thirtieth character which is the longest a headline may be on a card and then some more words follow to make sure of it";
  const NEEDS = [null, undefined, "", "   ", "Short.", "Need the MBI.", "Need the current insurance plan and its member id.", "WILLIAM: Need a new facesheet from the facility. Then the claim can go.",
    "WILLIAM FLAG: Which plan since 3/2026? The chart shows two.", "CLAUDE: Checking eligibility with the payer tonight. Will post the result.", "DONE 9/14: Rebilled to the Medicare plan. Paid.",
    "RESOLVED by the 10/3 run: plan re-pointed. Nothing more needed.", "CLOSED (duplicate): see the other card. This one is done.", "Rebilled 10/3: sent to the secondary. Waiting on the remit.",
    "No terminator here at all but long enough to be a headline by itself", long, long + ". And a second sentence.", "First line\nsecond line continues. Third sentence here.", "Ends with a question mark here? Then more.",
    "Ends with bang right here now! Then more text.", "DONE: ok.", "claude : lower case prefix works too. Second.", "A sentence with an abbreviation e.g. this one keeps going. Next."];
  // every length around the numbers in headline (15, 80, 215, 230): a first sentence of n characters, with and without spaces to cut at
  for (let n = 1; n <= 260; n++) NEEDS.push("ab ".repeat(90).slice(0, n) + ". Next one.", "x".repeat(n) + ". Next one.", "y".repeat(n) + " " + "x".repeat(250));
  const PLACES = ["", null, "Brookdale Hermitage ALF", "Azalea Gardens Assisted Living", "Aviata (admit 9/25 from TMH)", "Centre Pointe Health & Rehab", "Center Pointe", "Eden Springs Nursing", "Seven Hills", "St. Jasper", "St Jasper",
    "HCA Rehab", "Inpatient Rehab Unit", "IRF", "TMH", "HCA", "Capital Regional Medical Center", "Memorial ER", "Emergency Department", "Independent Living at The Pines", "IL", "Developmental Center", "ICF",
    "Telehealth", "Individual Patient Homes", "Home", "North Florida Senior Care", "Office", "SNF", "NF", "LTC", "Skilled Unit", "Rehab", "Westminster Oaks Health Center", "SNF / ALF", "SNF (99306 8/27/2026)",
    "ALF", "Some Unknown Place", "Harbor Chase", "HarborChase of Somewhere", "Memory Care Cottage", "Grove at Canopy", "Tapestry", "Parry House", "Bertrand", "Lake Park", "Aspire", "Oakes", "Brynwood", "Southwood", "Example Rehabilitation Center", "a & b"];
  const blank = { facnow: null, facilities: null, lastfac: null, lastdos: null, facility: null };
  const FACS = [blank,
    { ...blank, facnow: { name: "Aviata", kind: "SNF", dos: "10/26/2026" } }, { ...blank, facnow: { name: "TMH", dos: "11/01/2026", res: { name: "Brookdale Hermitage ALF" } } },
    { ...blank, facnow: { name: "Somewhere", kind: "hosp", dos: "", res: { name: "Eden Springs", kind: "snf" } } }, { ...blank, facnow: { kind: "SNF" }, lastfac: "Lake Park", lastdos: "09/30/2026" },
    { ...blank, facnow: [], facility: "SNF" }, { ...blank, facnow: "text", facility: "ALF" },
    { ...blank, facilities: "TMH 10/26 · Brookdale Hermitage ALF 8/26–10/26 · Eden Springs 7/26 (Pam)" }, { ...blank, facilities: "Brookdale Hermitage ALF 9/26-10/26" }, { ...blank, facilities: "No Date Place · Other 1/26" },
    { ...blank, facilities: "HCA Rehab 10/26 · Somewhere Unknown 9/26" }, { ...blank, facilities: "   ·  " }, { ...blank, lastfac: "Seven Hills", lastdos: "10/02/2026" }, { ...blank, lastfac: "Mystery", lastdos: null },
    { ...blank, facility: "SNF / ALF" }, { ...blank, facility: "SNF (99306 8/27/2026)" }, { ...blank, facility: "ALF" }, { ...blank, facility: "NF" }, { ...blank, facility: "TMH/HCA" }, { ...blank, facility: "  Westminster Oaks  " }, { ...blank, facility: "Somewhere else" }];
  for (const k of KNOWN) FACS.push({ ...blank, facnow: { name: k } }, { ...blank, facilities: k + " 9/26–10/26 · Example Place 8/26" }, { ...blank, lastfac: k, lastdos: "10/02/2026" }, { ...blank, facility: k });
  // The badge of the facility a card's charge came from (the board's rule of 11/12/2026). cf() is a made-up badge as the board
  // stores it; `chart` is the chart number(s) it was worked out on. Each card below also carries an older facility, so a badge
  // that no longer belongs to the card shows what the card falls back to.
  const cf = (o = {}) => ({ name: "Aviata", kind: "SNF", dos: "11/02/2026", cpt: "99308", visit: "88001", how: "visit", also: [], res: null, chart: "1001", ...o });
  const older = { ...blank, facnow: { name: "TMH", dos: "10/01/2026" }, lastfac: "Lake Park" };
  const HOWS = ["visit", "dos", "facility id", "open balance", "dos in notes", "newest charge", "something else", "", undefined];
  const CHARGE = [
    { ...older, amdid: "1001", chargefac: cf() },                                              // the badge was worked out on the card's own chart
    { ...older, amdid: "1002", chargefac: cf() },                                              // the card has another chart now: the badge is not shown
    { ...older, amdid: "1001", pid: "1002", chargefac: cf({ chart: "1001, 1002" }) },          // two charts, the card has both
    { ...older, amdid: "1001", chargefac: cf({ chart: "1001,1002" }) },                        // two charts, the card has one
    { ...older, chargefac: cf() },                                                             // a card with no chart number of its own
    { ...older, amdid: "1001", chargefac: cf({ chart: "" }) }, { ...older, amdid: "1001", chargefac: cf({ chart: undefined }) }, { ...older, amdid: "1002", chargefac: cf({ chart: 1001 }) },
    { ...older, chart: "pat 1001 / 1003", chargefac: cf({ chart: "1003" }) }, { ...older, chart: "pat 1001 / 1003", chargefac: cf({ chart: "1004" }) },
    { ...older, amdid: 1001, chargefac: cf() }, { ...older, amdid: 1002, chargefac: cf() }, { ...older, pid: "1001", chargefac: cf() }, { ...older, pid: "1002", amdid: "", chargefac: cf() },
    { ...older, amdid: "123", chargefac: cf({ chart: "123" }) }, { ...older, amdid: "123", chargefac: cf({ chart: "1001" }) }, { ...older, amdid: "1234567890", chargefac: cf() },
    { ...older, amdid: "1001", chargefac: cf({ name: "TMH", kind: "hosp", res: { name: "Brookdale Hermitage ALF" } }) },
    { ...older, amdid: "1001", chargefac: cf({ name: "Capital Regional Medical Center", kind: "", res: { name: "Eden Springs", kind: "snf" } }) },
    { ...older, amdid: "1001", chargefac: cf({ res: { name: "Elsewhere", kind: "ALF" } }) },   // where a hospital patient lives never shows under a home's own badge
    { ...older, amdid: "1001", chargefac: cf({ name: "TMH", kind: "HOSP", res: { name: "TMH" } }) }, { ...older, amdid: "1001", chargefac: cf({ name: "TMH", kind: "HOSP", res: "text" }) },
    { ...older, amdid: "1001", chargefac: cf({ also: ["Aviata", "Lake Park", "", "Seven Hills"] }) }, { ...older, amdid: "1001", chargefac: cf({ also: "text" }) }, { ...older, amdid: "1001", chargefac: cf({ also: ["Lake Park", 7, true] }) },
    { ...older, amdid: "1001", chargefac: cf({ kind: undefined, cpt: undefined, visit: undefined, dos: undefined, how: undefined }) }, { ...older, amdid: "1001", chargefac: cf({ dos: "", cpt: "99308" }) },
    { ...older, amdid: "1001", chargefac: cf({ visit: 88001, cpt: 99308, dos: 20261102 }) },
    { ...older, amdid: "1001", chargefac: cf({ chart_from: "card id" }) }, { ...older, amdid: "1001", chargefac: cf({ chart_from: "card text" }) }, { ...older, amdid: "1001", chargefac: cf({ chart_from: "elsewhere" }) },
    { ...older, amdid: "1001", chargefac: cf({ name: "" }) }, { ...older, amdid: "1001", chargefac: cf({ name: undefined }) }, { ...older, amdid: "1001", chargefac: "text" }, { ...older, amdid: "1001", chargefac: [] },
    { ...older, amdid: "1001", chargefac: 7 }, { ...older, amdid: "1001", chargefac: null }, { ...blank, amdid: "1001", chargefac: cf({ name: "" }) }, { ...blank, amdid: "1001" }, { ...blank }];
  for (const h of HOWS) CHARGE.push({ ...older, amdid: "1001", chargefac: cf({ how: h }) });
  for (const k of KNOWN) CHARGE.push({ ...older, amdid: "1001", chargefac: cf({ name: k, kind: undefined }) }, { ...older, amdid: "1001", chargefac: cf({ name: "TMH", kind: "HOSP", res: { name: k } }) });
  const INS = [{ insid: "ABC123", inscarrier: "MEDICARE", mbi: "1AA0AA0AA00" }, { insid: "", inscarrier: "X", mbi: "1AA0AA0AA00" }, { insid: null, inscarrier: null, mbi: null }, { insid: "Z9", inscarrier: null, mbi: null }, { insid: "", inscarrier: "", mbi: "" }];
  const CHECKS = [null, undefined, "text", 7, [], {}, { ok: "ok", src: "Stedi 271", result: "active 1/1/2026", when: "9/14" }, { ok: "no", src: "AMD eligibility", result: "inactive", when: "9/15" }, { ok: "na", src: "Discovery", result: "" },
    { ok: "human", src: "William", result: "call the facility", when: "9/16" }, { ok: "yes", src: "Old shape", result: "found" }, { ok: true, src: "bool", result: "x" },
    { result: "ok", step: "eligibility", text: "active", at: "2026-10-01T05:00:00Z" }, { result: "no", step: "mbi lookup", text: "not found", at: "2026-10-01T05:00:00Z" }, { result: "found", step: "discovery", text: "a plan" },
    { result: "human", text: "no step at all" }, { result: "na" }, { result: "unknown word", step: 0 }, { src: "", result: "ok", text: "empty src means the run's shape" }, { src: "S", step: "T", result: "R", text: "X", when: "W", at: "2026-10-02T05:00:00Z" }];
  // amounts as a card can carry them: numbers, and texts that start with a number or do not
  const AMOUNTS = [0, 1, 50, 100.5, -20, 1e21, NaN, Infinity, -Infinity, "0", "12", "12.50", "$315.00", "1,250.50", "$1,250.50", " $ 45 ", "$0 open (visit 77 settled)", "45 open", "open 45", "-5", "- 5", "--5", ".5", "5.", "5.5.5",
    "1e3", "1 234", "1,2,3", "$", "", "   ", "n/a", "abc", "12abc", "１２", "+7", "0x10", null, undefined, true, false, [], [5], ["6", "7"], {}, { valueOf: () => 9 }];

  // ---- the port answers as the board does -----------------------------------------------------------------------------------
  test("headline: same first sentence and rest as the board, at every length", () => { for (const n of NEEDS) assert.deepEqual(view.headline(n), orig.headline(n), "need " + String(JSON.stringify(n)).slice(0, 60)); });
  test("kindOf: same kind of place as the board, for every name either side knows and every pair of them", () => {
    for (const p of [...PLACES, ...KNOWN, ...KNOWN.flatMap((x) => KNOWN.map((y) => x + " " + y))]) assert.equal(view.kindOf(p), orig.kindOf(p), "place " + JSON.stringify(p));
  });
  test("KIND_LABEL: same labels as the board", () => assert.deepEqual(view.KIND_LABEL, orig.KIND_LABEL));
  test("facEntries: same reading of the facilities line", () => { for (const f of FACS) assert.deepEqual(view.facEntries(f), orig.facEntries(f), JSON.stringify(f.facilities)); });
  test("facInfo: same facility, kind, date and residence as the board - the facility of the card's charge first", () => {
    for (const f of [...FACS, ...CHARGE]) assert.deepEqual(view.facInfo(f), orig.facInfo(f), JSON.stringify(f));
    assert.ok(CHARGE.some((f) => (orig.facInfo(f) || {}).src === "charge") && CHARGE.some((f) => f.chargefac && f.chargefac.name && (orig.facInfo(f) || {}).src !== "charge"), "the made-up cards must hold a charge badge that shows and one that does not");
  });
  test("a charge badge belongs to the card only while the card has every chart it was worked out on (cfOnCard): same answer as the board", () => {
    const CHARTS = [undefined, null, "", "1001", "1001,1002", " 1001 , 1002 ", "1002", "123", "1234567890", 1001, ["1001"], "1001;1002"];
    const ROWS = [undefined, null, {}, { amdid: "1001" }, { amdid: 1001 }, { pid: "1001" }, { chart: "1001" }, { amdid: "1001", pid: "1002" }, { amdid: "1002" }, { chart: "pat 1001 / 1002" }, { amdid: "123" }, { amdid: "1234567890" }, { amdid: "" , pid: "" }, { amdid: "10011002" }];
    for (const ch of CHARTS) for (const row of ROWS) for (const badge of [{ chart: ch }, null, "text", 7]) assert.equal(view.cfOnCard(badge, row), orig.cfOnCard(badge, row), JSON.stringify([badge, row]));
  });
  test("insIdOf: same insurance id and carrier as the board", () => { for (const i of INS) assert.deepEqual(view.insIdOf(i), orig.insIdOf(i), JSON.stringify(i)); });
  test("normCheck: same result, source and text for both shapes of a check", () => {
    for (const c of CHECKS) {
      const mine = server.normCheck(c), theirs = orig.normCheck(c);
      assert.deepEqual({ k: mine.k, src: mine.src, res: mine.res }, { k: theirs.k, src: theirs.src, res: theirs.res }, JSON.stringify(c));
      assert.equal(!!(mine.when || mine.at), !!theirs.when, "a time shows on one side only: " + JSON.stringify(c));
    }
    // the one place the port does NOT follow the board: a result spelled like a built-in property name (the board's lookup table is a
    // plain object, so 'toString' passes for a known result there and prints a function as the icon); here it is simply unknown
    for (const word of ["toString", "constructor", "__proto__", "hasOwnProperty"]) { assert.equal(server.normCheck({ result: word, step: "s" }).k, "na"); assert.equal(server.normCheck({ ok: word, src: "s" }).k, "na"); }
  });
  test("an amount reads as on the board (amt): a number, or the number a text starts with; anything else counts as 0", () => {
    for (const v of AMOUNTS) assert.ok(Object.is(view.amt(v), orig.amt(v)), "amount " + String(JSON.stringify(v)) + ": the board reads " + orig.amt(v) + ", the site " + view.amt(v));
    assert.equal(view.amt("$315.00"), 315); assert.equal(view.amt("1,250.50"), 1250.5); assert.equal(view.amt("$0 open (visit 77 settled)"), 0); assert.equal(view.amt("open 45"), 0);
  });

  // ---- which cannot be run side by side: pinned ------------------------------------------------------------------------------
  // The short code below is taken over the text of the board's turnOf and newness and of the top of its render(). When any of
  // that text changes on the board, this fails: read what changed, carry it, and only then put the new code here.
  //   12/07/2026 - a3354bcc1e7bc550. The site had been ported from the repository's copy of the board page as it stood on
  //     11/10/2026 (commit 6dcb74d7, code 0bc43d5a4afc2ee8). Every difference between that text and today's was read and carried:
  //     turnOf and newness: no change, word for word - so the view ehpa.insurance_refresh_cards (turn, is_new) stays as it is;
  //     11/25: amounts are read with amt() - in the sort, in the "$ waiting" tile and on the card (src/boardview.ts amt, and the
  //            server reads each card's stored amount with it: src/board.ts cardOf);
  //     11/25: the Your turn tile carries the dollars of the cards on William's turn (counts().mineUsd, the tile's second line);
  //     12/07: the list picks the cards and the filter works inside it (visibleCards with the list; passes() is the board's own
  //            function now), the row of lists with its counts and dollars (listSums, listTabsHtml), and what an empty list
  //            says (emptyInfo).
  //   12/07/2026 - cf1bd501080964ce. newness skips a note that is not an object (a null note threw on the page and blanked the
  //     board; a note that is a plain text or a list kept its card New for ever). Nothing to carry: the site already read only
  //     real notes - the view's is_new and src/boardview.ts were run against the page with this line on a local PostgreSQL with
  //     made-up cards whose notes hold a null, a text or a list, and agreed on every card.
  //   Since 12/07/2026 the top of render() is also RUN against the site (the checks under "the three lists" below), so of this
  //   text only turnOf and newness still rest on the code alone.
  test("turnOf, newness and the top of render(): the text is as it was when last carried into the site (12/07/2026)", () => {
    const now = createHash("sha256").update((String(orig.turnOf) + String(orig.newness) + tracker.slice(b, c)).replace(/\s+/g, "")).digest("hex").slice(0, 16);
    assert.equal(now, "cf1bd501080964ce", "the board's turn / new rule or its filter, sort, lists or counts changed in tracker.html. Carry the change into ehpa.insurance_refresh_cards (tools/db/neon_schema.sql: turn, is_new) and into passes() / visibleCards() / counts() / listSums() in src/boardview.ts, then put the new value (" + now + ") here with the date and what was carried");
  });
  // THE SECOND CODE (added after review) is taken over the REST of the page's render() - how it draws a card - its drawn(), and
  // what a press does on the page: the filter buttons, the row of lists, a list offered by an empty list, "Back to the lists".
  // The page's words for the lists that sit between them (KEEPS, tabTip) are run against the site instead.
  //   12/07/2026 - c4bda787b6883e5d. Read that day, and what became of each part:
  //     a card. RUN against the site since that day ("a card's body", below): its mark for the turn and for New, the facility
  //       badge, the name, the id line, the lead words, the first sentence, the lines under it (the rest of the need, the why,
  //       the other plans, "Seen at" and - carried that day - "Also on this chart"), the amount, the pills, when it last changed
  //       and how many lookups and notes it has. THE SITE'S OWN LAYOUT, as it was before: the lines under the first sentence
  //       show on the card where the board page folds them under "Details · N checks · M notes" (William 11/7, "far less on the
  //       card") - whether the site should fold them too is William's to decide; the newest note shows on the card; the notes,
  //       the lookup trail and the API results come when a card is opened ("Show notes (n), lookup trail (n), API results
  //       (n)"); a card with no name says so. No compose box, no Post, no Mark done, no face-sheet drop: the site is read-only.
  //     drawn(). RUN against the site: the line under the row shows while the default list is open (keepsShown) and "Back to
  //       the lists" shows under three cards or more (backShown, carried that day). NOT carried: bringing the row into view for
  //       a link that names a list - the site finds its views by the address, so a list is never in it.
  //     a press. A filter button sets the filter and leaves the list; a button of the row, or a list an empty list offers, sets
  //       the list and leaves the filter; a name that is no list is ignored; "Back to the lists" brings the row into view and
  //       puts the keyboard on the list in use. The site's browser code does the same (src/client/board.ts) and the
  //       real-browser part of this test presses it and holds every result against the page's own render(). NOT carried: the
  //       arrow keys along the row (the site's row is four plain buttons, each reached with Tab) and writing the list into the
  //       page's link.
  test("the rest of render(), drawn() and what a press does on the board page: the text is as it was when last carried into the site (12/07/2026)", () => {
    const now = createHash("sha256").update((tracker.slice(c, k1) + tracker.slice(k2, t1)).replace(/\s+/g, "")).digest("hex").slice(0, 16);
    assert.equal(now, "c4bda787b6883e5d", "how the board page draws a card, its drawn(), or what a press does on it changed in tracker.html. Read what changed, carry it into cardHtml() / keepsShown() / backShown() in src/boardview.ts and into src/client/board.ts (the checks under \"a card's body\" and the real-browser part say what still agrees), then put the new value (" + now + ") here with the date and what was carried");
  });

  // ---- the three lists: which list a card belongs to ---------------------------------------------------------------------------
  const LISTS = MAP_FILE.order, LABELS = Object.keys(MAP_FILE.by_label), ASKS = Object.keys(MAP_FILE.by_ask), YES = MAP_FILE.face_sheet.ask_yes, NO = MAP_FILE.face_sheet.ask_no, HD = MAP_FILE.face_sheet.headline;
  test("the map of the lists: the copy the site is built with is the board's file, and the board page carries the same copy", () => {
    assert.deepEqual(view.IRB_CATEGORIES, MAP_FILE, "the map bundled into the site is not boards/templates/irb_categories.json");
    assert.deepEqual(orig.IRB_CATEGORIES, MAP_FILE, "the map inside boards/templates/tracker.html is not boards/templates/irb_categories.json (run python3 boards/embed_categories.py - a page-side step)");
    assert.deepEqual(view.IRB_CATEGORIES, orig.IRB_CATEGORIES, "the site and the board page carry different maps of the lists");
    assert.deepEqual(view.LIST_TABS, orig.TAB_NAMES); assert.deepEqual(view.LIST_TABS, [...LISTS, "all"]);
    assert.deepEqual(view.LIST_TABS.map(view.listTitle), orig.TAB_NAMES.map(orig.catTitle));
    assert.deepEqual(view.LIST_TABS.map(view.listTitle), ["Insurance", "Denials", "Billing Questions", "All"], "the three lists William asked for on 12/07/2026, then All");
    assert.equal(view.DEFAULT_LIST, orig.tab0, "the list the view opens with is the one the board page opens with"); assert.equal(view.DEFAULT_LIST, "insurance");
  });
  // The sweep. Every label and every ask of the map, card ids of each shape, needs at every length around the numbers the
  // face-sheet step cuts at, cards with their own list name, and fields of the wrong kind (a number, a list, nothing at all).
  const WIDE = String.fromCodePoint(0x1F600);                              // one character that a browser keeps as two halves
  const LS = String.fromCodePoint(0x2028), PS = String.fromCodePoint(0x2029);   // the two unusual line breaks
  const up = (s) => "  " + s.toUpperCase() + " ";
  const labelOf = (list) => LABELS.find((l) => MAP_FILE.by_label[l] === list) || "NO SUCH LABEL";
  const ID_SHAPES = ["denial-1001-2002", "denial-12x4-77", "x-denials", "work-queue-denials", "denial-1001", "denial-1001-2002-b", "xdenial-1001-2002", "denial-abc-1", "DENIAL-1001-2002", "denial-1001-20y2", "-denials", "some-card-denials-2",
    "some-card-Denials", "some-card-denial", "plain-1", "", "denial-1-2\n", "a\n-denials", "a\r-denials", "a" + LS + "-denials", "a" + PS + "-denials", "denial-1-2 ", " denial-1-2", undefined, null, 7, true, {}, ["denial-1-2"], { toString: "x" }];
  const ASK_SHAPES = [undefined, null, "", ...ASKS, ...YES, ...NO, ...[...ASKS, ...YES, ...NO].flatMap((x) => [up(x), x + "\t", " " + x, x + "s"]), "no-such-ask", "toString", "constructor", "__proto__", "hasOwnProperty", 7, true, {}, [YES[0]], [ASKS[0]], { ask: ASKS[0] }];
  const CAT_SHAPES = [undefined, null, "", ...LISTS, ...LISTS.map(up), ...LISTS.map((x) => x + "s"), "all", "ALL", "no-such-list", "constructor", "__proto__", 7, true, {}, [LISTS[0]], { [LISTS[0]]: 1 }];
  const NEED_FEW = [undefined, null, "", 7, ["Face sheet needed."], { need: "x" }, "no label here", "Face sheet needed.", "Your call: is the member id right?", "WILLIAM: Face sheet needed. Then something else.", "CLAUDE: Your call: the card?",
    "SOME NEW LABEL ($80.5, v1): invented", ...LISTS.flatMap((l) => [labelOf(l) + ": invented", labelOf(l) + " ($80.5, v1, DOS 2026-11-29): invented"])];
  const FACE_WORDS = ["Face sheet needed for the 11/20 visit.", "face  sheet needed", "New facesheet please", "The insurance card is needed.", "Two cards are needed.", "Please discard the old claim.", "Member ID needed", "member number is wrong.",
    "Member # missing", "The Medicare number is missing!", "MBI needed?", "The mbis differ.", "Authorization needed for the stay.", "authorisation on file?", "Auth needed.", "The author is unknown.", "The name does not match Medicare.",
    "Number needed", "Policy ID needed.", "Paid needed.", "Nothing of the kind here.", "Your call: is the member id right?", "confirm or void the card", "Add the carrier, then the card.", "  which plan has the member id", "Two visits past the card date.",
    "WILLIAM: Face sheet needed. Then something else.", "william flag : member id needed", "CLAUDE: Your call: the card?", "DONE 11/20: card needed", "Rebilled 12/1 : auth needed", "NOTE: card needed", "WILLIAM: nothing of the kind",
    "RESOLVED by the run: card needed", "CLOSED (duplicate): card needed", "DONE" + "x".repeat(41) + ": card needed", "WILLIAM:", "WILLIAM:   ", "WILLIAM: WILLIAM: card needed",
    "A first sentence that says nothing at all. The card is needed.", "Short one. The card is needed.", "Is the first sentence a question? The card is needed.", "First line\nthe card is on the second line. Third sentence."];
  const NEED_WIDE = [...NEEDS, ...FACE_WORDS, ...NEED_FEW];
  for (const l of [...LABELS, "SOME NEW LABEL", "A", "DENIAL2", "DE'NIAL & CO/X-1"]) NEED_WIDE.push(l + ": invented", l + " (invented) and more words", " \t" + l.replace(/ /g, "   ") + "  : invented", l.toLowerCase() + ": small letters are not a label",
    l + " with neither a colon nor a bracket after it", "see " + l + ": the label is not at the start", l + ":", l + "(", l + " " + l + ": twice", "X" + l + ": glued to a letter", l + "\n: on the next line", "\n" + l + ": after a line break", l + " - " + l + " (x): y");
  // a label is read in the first 300 characters of the need: one that ends before, on and after that place
  for (let n = 280; n <= 302; n++) NEED_WIDE.push(" ".repeat(n) + labelOf(LISTS[1]) + ": invented", "A".repeat(n) + ": invented", "A".repeat(n) + " (invented)");
  // the face-sheet step's own cut of a long first sentence: around its numbers, to the character, with and without characters kept as two halves
  for (const w of ["", WIDE, WIDE.repeat(3)]) {
    for (let n = HD.max_len - 12; n <= HD.max_len + 12; n++) NEED_WIDE.push(w + "q".repeat(n) + " card", w + "q".repeat(n) + ". The card is needed.", w + "x".repeat(100) + " " + "y".repeat(n - 120) + " card " + "z".repeat(60));
    for (let n = HD.cut_min - 8; n <= HD.cut_min + 8; n++) NEED_WIDE.push(w + "x".repeat(n) + " " + "z".repeat(50) + "-card-" + "z".repeat(200), w + "x".repeat(n) + " " + "z".repeat(260));
    for (let n = HD.cut_at - 8; n <= HD.cut_at + 8; n++) NEED_WIDE.push(w + "x".repeat(100) + " " + "y".repeat(n - 107) + " card " + "z".repeat(60), w + "y".repeat(n) + " card " + "z".repeat(60));
    for (let n = 8; n <= 22; n++) NEED_WIDE.push(w + "x".repeat(n) + ". The card is needed.", w + "x".repeat(n) + "? The card is needed.", w + "x".repeat(n) + "! card", w + "x".repeat(n) + ".The card is needed.");
  }
  // (after review) three places the sweep did not reach. The face-sheet step's HARD cut: a first sentence with no blank to cut at,
  // so the cut falls on the character itself. Its trim: blanks and a line break before and after a sentence right at the longest
  // length. And a need that is a LIST holding a labelled text: it is not a text, so no label is read from it.
  for (let n = HD.cut_at - 12; n <= HD.cut_at + 3; n++) NEED_WIDE.push("x".repeat(n) + "facesheet" + "z".repeat(60), "x".repeat(n) + "-card-" + "z".repeat(60));
  for (let n = HD.max_len - 14; n <= HD.max_len + 2; n++) for (const pad of ["   ", "\n"]) NEED_WIDE.push(pad + "word ".repeat(60).slice(0, n - 11) + "the card is", "word ".repeat(60).slice(0, n - 11) + "the card is" + pad);
  NEED_FEW.push([labelOf(LISTS[0]) + ": invented"], [labelOf(LISTS[1]) + ": invented"]);
  const AROUND = [{}, { ask: YES[0] }, { ask: NO[0] }, { ask: ASKS[0] }, { ask: "no-such-ask" }, { ask: 7 }, { id: "denial-1001-2002" }, { id: "x-denials", ask: NO[0] }, { id: "denial-1001-2002", ask: YES[0] }, { cat: LISTS[0] }, { cat: up(LISTS[1]) },
    { cat: "no-such-list" }, { id: "denial-1001-2002", cat: LISTS[LISTS.length - 1] }];
  let compared = 0;
  test("which list a card belongs to: the site's catOf answers as the board page's catOf, card for card, over the whole sweep", () => {
    const seen = new Set();
    const same = (it) => { const theirs = orig.catOf(it), mine = view.catOf(it); compared++; seen.add(theirs); if (mine !== theirs) assert.fail("the board files this card under " + theirs + ", the site under " + mine + ": " + String(JSON.stringify(it)).slice(0, 300)); };
    for (const id of ID_SHAPES) for (const ask of ASK_SHAPES) for (const cat of CAT_SHAPES) for (const need of NEED_FEW) same({ id, ask, cat, need });
    for (const need of NEED_WIDE) for (const o of AROUND) same({ id: "plain-1", need, ...o });
    for (const it of [{}, { id: "denial-1001-2002" }, { need: "Face sheet needed." }, { ask: YES[0] }, { cat: LISTS[0] }]) same(it);        // a card with fields missing altogether
    assert.deepEqual([...seen].sort(), [...LISTS].sort(), "the sweep must reach every list");
    assert.ok(compared > 200000, "the sweep shrank: " + compared + " cards");
  });
  test("the list rule, case by case: the nine cases the rule was written with, each under the list written next to it - on both sides", () => {
    const NINE = [
      [{ id: "denial-9001-0001", ask: "facesheet", need: "DENIAL ($120, v1, DOS 2026-11-28): invented" }, "insurance"],          // an ask for a face sheet beats a DENIAL label and a denial id
      [{ id: "nine-2", need: "Face sheet needed for the 11/20 visit." }, "insurance"],                                             // no ask: the words say it
      [{ id: "nine-3", need: "Your call: write off or appeal?" }, "questions"],                                                   // a decision by its opening words
      [{ id: "denial-9001-0004", ask: "decision", need: "AUTHORIZATION ($80.5, v1, DOS 2026-11-29): paste the authorization" }, "insurance"],
      [{ id: "denial-9001-0005", ask: "decision", need: "WHICH SECONDARY ($80.5, v1): invented" }, "questions"],
      [{ id: "denial-9001-0006", ask: "decision", need: "SOME NEW LABEL ($80.5, v1): invented" }, "denials"],                      // a label the map does not know: the id files it
      [{ id: "some-card-denials", need: "" }, "denials"],                                                                         // an id that ends -denials
      [{ id: "nine-8", ask: "decision", need: "" }, "questions"],                                                                 // no id, no label, a decision: the default list
      [{ id: "denial-9001-0009", ask: "facesheet", need: "Face sheet needed.", cat: "questions" }, "questions"]];                 // the card's own list wins
    for (const [it, list] of NINE) { assert.equal(orig.catOf(it), list, "the board: " + JSON.stringify(it)); assert.equal(view.catOf(it), list, "the site: " + JSON.stringify(it)); }
    for (const l of LABELS) assert.equal(view.catOf({ id: "plain-1", need: l + ": invented" }), orig.catOf({ id: "plain-1", need: l + ": invented" }));
    // every label of the map files a card that has nothing else to go by under the list the map names for it (unless its words name a face sheet)
    for (const l of LABELS) if (!/AUTHORI[SZ]ATION|CARD/.test(l)) assert.equal(view.catOf({ id: "plain-1", need: l + ": invented" }), MAP_FILE.by_label[l], l);
    for (const k of ASKS) assert.equal(view.catOf({ id: "plain-1", ask: k, need: "no label here" }), MAP_FILE.by_ask[k], k);
  });
  // The same question asked the way the site really asks it: the stored card through the list query (viewRow), the server's
  // cardOf() and JSON, against the board page's catOf() on the card as the page reads it.
  test("which list a card belongs to, through the server: the list a card leaves the server with is the list the board page files it under", () => {
    let n = 0;
    const jsonable = (v) => v === undefined || JSON.stringify(JSON.parse(JSON.stringify({ v }))) === JSON.stringify({ v });
    const through = (docId, body) => { const s = { docId, body: JSON.parse(JSON.stringify(body)) }; n++; const theirs = orig.catOf(pageItem(s)), mine = siteCard(s).list;
      if (mine !== theirs) assert.fail("the board files this card under " + theirs + ", the site's server under " + mine + ": " + JSON.stringify(s).slice(0, 300)); };
    for (const docId of ID_SHAPES.filter((x) => typeof x === "string")) for (const ask of ASK_SHAPES.filter(jsonable)) for (const cat of CAT_SHAPES.filter(jsonable)) for (const need of NEED_FEW.filter(jsonable)) {
      const body = {}; if (ask !== undefined) body.ask = ask; if (cat !== undefined) body.cat = cat; if (need !== undefined) body.need = need; through(docId, body);
    }
    for (const need of NEED_WIDE.filter((x) => typeof x === "string")) for (const o of AROUND.filter((x) => x.id === undefined)) through("denial-1001-2002", { need, ...o });
    // a card that carries a field named id of its own: the board page reads that one, so the site's server must too
    for (const own of [null, 7, "", "plain-1", "denial-7001-7002", "x-denials", ["denial-1-2"]]) for (const docId of ["plain-1", "denial-1001-2002"]) through(docId, { id: own, need: "no label here" });
    assert.ok(n > 100000, "the sweep shrank: " + n + " cards");
  });

  // ---- the three lists: the row of lists, the tiles, which cards show and in what order, an empty list ----------------------------
  // Made-up boards of every size. The fields are dealt out by position so that every list, every turn and every kind of amount
  // meets every other; names repeat in capitals and small letters so that the order has ties to settle.
  const pick = (arr, i) => arr[i % arr.length];
  const B_STATUS = ["william", "claude", "done", "william", undefined, "waiting", "william", "done", "claude", "william", ""];
  const B_WHO = ["ZETA,ANN", "alpha,bob", "Alpha,Bob", "MIDDLE,CAT", "OMEGA,DAN", null, "", "DELTA,EVE", "delta,eve", "Ünder,Fay", "BETA,GUS", "beta,gus", "ÉCLAIR,HAL"];
  const B_AMOUNT = [100, 50, 500, null, 900, 0, "$315.00", "1,250.50", "$0 open (visit 77 settled)", "12", -20, "n/a", undefined, 80.5, " $ 45 ", 50, "open 45"];
  const B_NEED = ["Face sheet needed for the 11/20 visit.", labelOf("denials") + " ($80.5, v1): invented", labelOf("questions") + ": invented", "no label here", null, "WILLIAM: Member ID needed. Then rebill.", "Your call: write off or appeal?",
    labelOf("insurance") + ": invented", "SOME NEW LABEL: invented", "", "CLAUDE: Checking eligibility with the payer tonight. Will post the result.", 7, "DONE 9/14: Rebilled to the Medicare plan. Paid."];
  const B_ASK = [undefined, "facesheet", "decision", "carrier", "no-such-ask", null, undefined, "DECISION"];
  const B_CAT = [undefined, undefined, undefined, undefined, "denials", undefined, " QUESTIONS ", undefined, "all", undefined, "insurance", undefined, undefined, 7, undefined, undefined, undefined, undefined, undefined];
  const B_ID = [(i) => "card-" + i, (i) => "denial-" + (1000 + i) + "-" + (2000 + i), (i) => "wq-" + i + "-denials", (i) => "card-" + i, (i) => "card-" + i];
  const B_NOTES = [undefined, [], [{ who: "Claude", at: "2026-11-10T05:00:00Z", text: "made-up note" }], [{ who: "William", at: "2026-11-09T05:00:00Z", text: "made-up note" }, { who: "Claude", at: "2026-11-10T05:00:00Z", text: "made-up note" }],
    [{ who: "Claude", at: "2026-11-08T05:00:00Z", text: "made-up note" }, { who: "William", at: "2026-11-09T05:00:00Z", text: "made-up note" }], "not a list", [{ who: "William", at: "2026-11-09T05:00:00Z", text: "x".repeat(300) }]];
  // The rest of a card, so that a card's body has something of everything to show: chart numbers (most cards have their own, some
  // share one - with blanks around it, or as a number - some keep it under pid, some have a short one or none), dates of birth,
  // insurance ids, other plans, facilities, a why, when the card last changed, lookups and API results. All invented.
  const B_AMDID = [(i) => String(1000 + i), () => "5001", (i) => String(1000 + i), () => " 5001 ", () => undefined, (i) => String(1000 + i), () => 5002, () => "5002", () => "123", () => "", (i) => String(1000 + i), () => "5003", (i) => String(1000 + i)];
  const B_PID = [undefined, undefined, "5001", undefined, "7001", undefined, undefined];
  const B_DOB = ["1/1/1900", undefined, "12/31/1899", ""];
  const B_INS = [{ insid: "ABC123", inscarrier: "MEDICARE" }, {}, { mbi: "1AA0AA0AA00" }, { insid: "Z9" }, { insid: "", inscarrier: "X", mbi: "" }, {}];
  const B_PLANS = [undefined, "MEDICARE", "MEDICARE · MADE-UP SUPPLEMENT", undefined, "PLAN A · PLAN B · PLAN C"];
  const B_FACS = [{}, { facilities: "TMH 10/26 · Brookdale Hermitage ALF 8/26–10/26" }, { facnow: { name: "Aviata", kind: "SNF", dos: "10/26/2026" } }, { lastfac: "Seven Hills", lastdos: "10/02/2026" }, { facility: "SNF / ALF" }, {},
    { facilities: "Eden Springs 7/26 (Pam)" }, { facnow: { name: "TMH", dos: "11/01/2026", res: { name: "Brookdale Hermitage ALF" } }, facilities: "TMH 11/26 · Brookdale Hermitage ALF 9/26-10/26" }];
  const B_WHY = [undefined, "The plan on the chart ended. A made-up reason.", undefined, "Two lines\nof a made-up why", undefined, undefined];
  const B_UPDATED = ["2026-11-10T05:00:00Z", undefined, "2026-12-01T17:30:00.000Z", "2026-11-02", "", "2026-11-10T05:00:00Z", "2026-11-09T05:00:00Z"];
  const B_CHECKS = [undefined, [], [{ ok: "ok", src: "Stedi 271", result: "active", when: "9/14" }], [{ ok: "no", src: "AMD eligibility", result: "inactive" }, { result: "ok", step: "eligibility", text: "active", at: "2026-10-01T05:00:00Z" }], "not a list", undefined];
  const B_API = [undefined, undefined, [{ src: "eligibility", at: "2026-10-01", text: "{ }" }], [], undefined];
  const storedCard = (i) => { const body = { patient: pick(B_WHO, i), status: pick(B_STATUS, i), amount: pick(B_AMOUNT, i), need: pick(B_NEED, i), ask: pick(B_ASK, i), cat: pick(B_CAT, i), notes: pick(B_NOTES, i), amdid: pick(B_AMDID, i)(i),
      pid: pick(B_PID, i), dob: pick(B_DOB, i), ...pick(B_INS, i), insplans: pick(B_PLANS, i), ...pick(B_FACS, i), why: pick(B_WHY, i), updated: pick(B_UPDATED, i), checks: pick(B_CHECKS, i), api: pick(B_API, i) };
    for (const k of Object.keys(body)) if (body[k] === undefined) delete body[k];
    return { docId: pick(B_ID, i)(i), body }; };
  // A board on both sides. The board page gets its cards from its store in the order of their ids, so that is the order the page's
  // side has here; the site's side goes through the server (siteCards), which puts the rows in that order itself. A card is then
  // told apart by its place on the board, the same place on both sides.
  const byDocId = (x, y) => (x.docId < y.docId ? -1 : x.docId > y.docId ? 1 : 0);
  const boardOf = (stored0) => { const stored = stored0.slice().sort(byDocId);
    return { stored, items: stored.map(pageItem), site: { url: "https://example.invalid/board", synced_at: "2026-11-11T08:42:03Z", changed_at: "2026-11-11T08:42:00Z", items: siteCards(stored) } }; };
  const BOARDS = [0, 1, 2, 3, 5, 8, 13, 40, 400].map((n) => boardOf(Array.from({ length: n }, (_, i) => storedCard(i))));
  // boards where a list has nothing under a filter while another list has: one list only, one turn only, and so on
  const ALL400 = BOARDS[BOARDS.length - 1].stored;
  for (const l of [...LISTS]) BOARDS.push(boardOf(ALL400.filter((s) => orig.catOf(pageItem(s)) === l).slice(0, 30)), boardOf(ALL400.filter((s) => orig.catOf(pageItem(s)) !== l).slice(0, 40)));
  for (const t of ["william", "claude", "done"]) BOARDS.push(boardOf(ALL400.filter((s) => orig.turnOf(pageItem(s)) === t).slice(0, 30)), boardOf(ALL400.filter((s) => orig.turnOf(pageItem(s)) !== t).slice(0, 40)));
  BOARDS.push(boardOf(ALL400.filter((s) => orig.turnOf(pageItem(s)) === "william" && !orig.newness(pageItem(s))).slice(0, 25)));
  const FILTER_KEYS = ["william", "new", "open", "claude", "done", "all", "no-such-filter"];
  const usMoney = (1234.5).toLocaleString() === "1,234.5";   // the board page prints dollars in the reader's own way; this test expects the US way
  const sameText = (x, y) => (usMoney ? x === y : String(x).replace(/[^\d$·a-zA-Z ]/g, "") === String(y).replace(/[^\d$·a-zA-Z ]/g, ""));
  test("the machine prints dollars the US way, so the two sides can be compared to the character", () => assert.ok(usMoney, "this machine prints 1234.5 as " + (1234.5).toLocaleString() + "; the dollar texts were compared with their separators dropped"));
  test("which cards show, and in what order: under every list and every filter the site lists the cards the board page lists, in its order", () => {
    let views = 0, nonEmpty = 0;
    for (const B of BOARDS) for (const tab of orig.TAB_NAMES) for (const f of FILTER_KEYS) {
      const theirs = orig.draw({ items: B.items.slice(), filter: f, tab }).show;   // the page's own top of render()
      const mine = view.visibleCards(B.site, st({ filter: f, list: tab }));
      const where = "a board of " + B.items.length + " cards, list " + tab + ", filter " + f;
      // the same cards in the same order: told apart by their place on the board (a made-up name repeats)
      assert.deepEqual(mine.map((card) => B.site.items.indexOf(card)), theirs.map((it) => B.items.indexOf(it)), where);
      assert.equal(view.boardCountText(B.site, st({ filter: f, list: tab })), theirs.length + " card" + (theirs.length === 1 ? "" : "s"), where);
      views++; if (theirs.length) nonEmpty++;
    }
    assert.ok(views > 500 && nonEmpty > 250, "too few views compared: " + views + ", " + nonEmpty + " with cards");
  });
  // What an empty list says, on both sides: the sentence, and the other lists it offers with their counts (links on the board page,
  // buttons on the site). V is the site's code and pageEmpty the page's own words; it hands back how many lists are offered.
  const sameEmpty = (pageEmpty, V, site, stt, where) => {
    const pm = /^<div class="empty">([^<]*)(?:<div class="elsewhere">(.*)<\/div>)?<\/div>$/.exec(pageEmpty);
    assert.ok(pm, "the board page's empty list reads differently now: " + pageEmpty.slice(0, 200));
    const A = /<a href="#([a-z0-9_-]+)" data-go="([a-z0-9_-]+)">(\d+) in ([^<]*)<\/a>/g, BTN = /<button type="button" class="chipbtn" data-l="([a-z0-9_-]+)">(\d+) in ([^<]*)<\/button>/g;
    const theirOthers = [...(pm[2] || "").matchAll(A)].map((m) => [m[2], Number(m[3]), unesc(m[4])]);
    assert.equal((pm[2] || "").replace(A, "").replace(/, /g, ""), "", "the board page offers the other lists differently now: " + pageEmpty.slice(0, 300));
    const html = V.boardListHtml(site, stt);
    const sm = /^<div class="rb-empty">([^<]*)(?:<div class="rb-else">(.*)<\/div>)?<\/div>$/.exec(html);
    assert.ok(sm, where + ": " + html.slice(0, 200));
    const myOthers = [...(sm[2] || "").matchAll(BTN)].map((m) => [m[1], Number(m[2]), unesc(m[3])]);
    assert.equal((sm[2] || "").replace(BTN, ""), "", where + ": the site's empty list holds something else than its buttons: " + html.slice(0, 300));
    assert.equal(norm(sm[1]), norm(pm[1]), where);
    assert.deepEqual(myOthers, theirOthers, where);
    assert.deepEqual(V.emptyInfo(site, stt).others, theirOthers.map(([l, n]) => [l, n]), where);
    return theirOthers.length;
  };
  test("an empty list: the same sentence as the board page, and the same other lists offered with the same counts", () => {
    let empties = 0, offered = 0;
    for (const B of BOARDS) for (const tab of orig.TAB_NAMES) for (const f of FILTER_KEYS) {
      const p = orig.draw({ items: B.items.slice(), filter: f, tab });
      if (p.show.length) continue;
      const others = sameEmpty(p.empty, view, B.site, st({ filter: f, list: tab }), "a board of " + B.items.length + " cards, list " + tab + ", filter " + f);
      empties++; if (others) offered++;
    }
    assert.ok(empties > 100 && offered > 20, "too few empty lists compared: " + empties + ", " + offered + " that offer another list");
  });
  // The row of lists as the site draws it (shell), against the board page's own row: the page's render() has just run, so its
  // stand-in buttons (pel) hold each list's number, whether it holds nothing, and which list is in use. P is the page's code.
  const ROW_BTN = /<button type="button" class="rb-tab( zero)?" data-l="([^"]*)" aria-pressed="(true|false)" title="([^"]*)"><span class="rb-tl">([^<]*)<\/span><span class="rb-vh">([^<]*)<\/span><span class="chip rb-tn">([^<]*)<\/span><\/button>/g;
  const sameRow = (shell, P, pel, where) => {
    const row = /<div class="rb-tabs" id="board-l" role="group" aria-label="Lists of the board">(.*?)<\/div>\n/s.exec(shell);
    assert.ok(row, where + ": the row of lists is missing");
    const tabs = [...row[1].matchAll(ROW_BTN)];
    assert.equal(tabs.map((m) => m[0]).join(""), row[1], where + ": the row of lists holds something else than its buttons");
    assert.deepEqual(tabs.map((m) => unesc(m[2])), P.TAB_NAMES, where + ": the lists and their order");
    let withDollars = 0, zeros = 0;
    for (const m of tabs) {
      const name = unesc(m[2]), t = pel("#tab-" + name);
      assert.equal(unesc(m[5]), P.catTitle(name), where + ": the name of " + name);
      assert.ok(sameText(unesc(m[7]), t.querySelector(".tn").textContent), where + ": the number on " + name + " " + m[7] + " / " + t.querySelector(".tn").textContent);
      assert.equal(!!m[1], t.cls.has("zero"), where + ": " + name + " shown as holding nothing on William's turn");
      assert.equal(m[3], t.attrs["aria-selected"], where + ": " + name + " shown as the list in use");
      assert.equal(m[6], ", on your turn: ");
      assert.equal(norm(m[4]), norm(P.tabTip(name)), where + ": the words that show when the pointer rests on " + name);
      if (/\$/.test(m[7])) withDollars++; if (m[1]) zeros++;
    }
    return { withDollars, zeros };
  };
  test("the four tiles and the row of lists: the same counts, dollars, names and order as the board page, whatever list is open", () => {
    assert.ok(tracker.includes('<span class="vh">, on your turn: </span>') && tracker.includes("catTitle(CAT.fallback)+' also keeps '+KEEPS+'.'"), "the board page's row of lists is worded differently now: carry the words into listTabsHtml / keepsNote in src/boardview.ts");
    const pageNote = orig.catTitle(orig.CAT.fallback) + " also keeps " + orig.KEEPS + ".";
    assert.equal(norm(view.keepsNote), norm(pageNote));
    let withDollars = 0, zeros = 0;
    for (const B of BOARDS) for (const tab of orig.TAB_NAMES) {
      orig.draw({ items: B.items.slice(), filter: "william", tab });
      const where = "a board of " + B.items.length + " cards, list " + tab;
      const shell = view.boardShellHtml(B.site, st({ filter: "william", list: tab }), Date.parse("2026-11-11T20:00:00Z"));
      const tiles = [...shell.matchAll(/<div class="tile [a-z ]*"><div class="tile-l">([^<]*)<\/div><div class="tile-v">([^<]*)<\/div>(?:<div class="tile-s">([^<]*)<\/div>)?<\/div>/g)].map((m) => ({ l: unesc(m[1]), v: m[2], s: m[3] || "" }));
      assert.deepEqual(tiles.map((t) => t.l), ["Your turn", "Claude's turn", "$ waiting", "Done"], where);
      assert.ok(sameText(tiles[0].v, String(el("#n-william").textContent)), where + ": Your turn " + tiles[0].v + " / " + el("#n-william").textContent);
      assert.ok(sameText([tiles[0].l, tiles[0].s].filter(Boolean).join(" · "), el("#n-william-l").textContent), where + ": the Your turn line " + tiles[0].s + " / " + el("#n-william-l").textContent);
      assert.ok(sameText(tiles[1].v, String(el("#n-claude").textContent)), where + ": Claude's turn");
      assert.ok(sameText(tiles[2].v, el("#n-amount").textContent), where + ": $ waiting " + tiles[2].v + " / " + el("#n-amount").textContent);
      assert.ok(sameText(tiles[3].v, String(el("#n-done").textContent)), where + ": Done");
      const row = sameRow(shell, orig, el, where); withDollars += row.withDollars; zeros += row.zeros;
      // the line under the row that says what else the default list keeps: there while that list is open, as on the board page
      assert.equal(/<p id="board-keeps" class="rb-keeps">/.test(shell), tab === orig.CAT.fallback, where + ": the line under the row");
      assert.ok(shell.includes('<p id="board-keeps" class="rb-keeps"' + (tab === orig.CAT.fallback ? "" : " hidden") + ">" + view.esc(view.keepsNote) + "</p>"));
      // the three lists add up to the Your turn tile, and All repeats it
      const sums = view.listSums(B.site), n = view.counts(B.site);
      assert.equal(LISTS.reduce((s, l) => s + sums[l].n, 0), n.mine, where); assert.equal(sums.all.n, n.mine, where);
      assert.ok(Math.abs(LISTS.reduce((s, l) => s + sums[l].usd, 0) - n.mineUsd) < 1e-6 && Math.abs(sums.all.usd - n.mineUsd) < 1e-6, where);
    }
    assert.ok(withDollars > 50 && zeros > 10, "the made-up boards must show numbers with dollars and lists with nothing: " + withDollars + ", " + zeros);
  });
  test("the filters: the six the board page has, under the same names", () => {
    const chips = [...tracker.matchAll(/<button class="chip" data-f="([a-z]+)" aria-pressed="(?:true|false)"(?: title="([^"]*)")?>([^<]+)<\/button>/g)].map((m) => [m[1], unesc(m[3]), norm(m[2] || "")]);
    assert.equal(chips.length, 6, "could not read the six filter buttons out of tracker.html");
    assert.deepEqual(view.FILTERS.map(([k, l, tip]) => [k, l, norm(tip)]), chips);
  });

  // ---- a card's body (added after review): the page's WHOLE render() is run, and every card it draws is held against the site's ----
  // Each side's card is taken apart into the same pieces. The page folds the lines under the first sentence into "Details" and
  // the site prints them on the card (the site's own layout); the lines themselves must be the same, in the same order.
  const textOf = (s) => unesc(String(s).replace(/<[^>]*>/g, ""));
  const PAGE_CARD = /^<article class="item (william|claude|done)( new)?" id="it-([^"]*)">\s*<div>(.*?)<div class="who">([^<]*)<\/div>(?:<div class="idline" title="([^"]*)">(.*?)<\/div>)?<\/div>\s*<div class="need"><span class="lead">([^<]*)<\/span><div class="ask">(.*?)<\/div><\/div>\s*<div class="amt">([^<]*)<\/div>\s*<div>(?:<span class="pill new" title="([^"]*)">New<\/span>)?<span class="pill (?:william|claude|done)">([^<]*)<\/span><div class="ids" style="margin-top:6px">([^<]*)<\/div><\/div>\s*(?:<details class="more" data-more="[^"]*"><summary title="[^"]*">([^<]*)<\/summary><div class="morein">(.*)<\/div><\/details>)?\s*<\/article>\s*$/s;
  const SITE_CARD = /^<article class="rb-card t-(william|claude|done)( is-new)?" data-id="([^"]*)">\n<div>(.*?)<div class="rb-who">(.*?)<\/div>(?:<div class="rb-idline" title="([^"]*)">(.*?)<\/div>)?<\/div>\n<div class="rb-need"><span class="rb-lead">([^<]*)<\/span><div class="rb-ask">(.*?)<\/div>(.*?)<\/div>\n<div class="rb-amt">([^<]*)<\/div>\n<div>(?:<span class="rb-pill new" title="([^"]*)">New<\/span>)?<span class="rb-pill (?:william|claude|done)">([^<]*)<\/span><div class="rb-upd">([^<]*)<\/div><\/div>\n(.*)\n<\/article>$/s;
  // the lines under the first sentence, in order: the rest of the need, the why, the other plans, "Seen at", "Also on this chart"
  const LINE = /<div class="(rest|why|facs)(?: twins)?"(?: title="([^"]*)")?>([^<]*)<\/div>/y;
  const linesOf = (html) => { const out = []; let at = 0; for (;;) { LINE.lastIndex = at; const m = LINE.exec(html); if (!m) break; out.push({ kind: m[1], tip: m[2] || "", text: unesc(m[3]) }); at = LINE.lastIndex; } return { out, rest: html.slice(at) }; };
  const pageCards = (html) => html.split(/(?=<article class="item )/).filter((s) => s.startsWith("<article")).map((s) => {
    const m = PAGE_CARD.exec(s); assert.ok(m, "the board page draws a card differently now (this test takes its card apart; update PAGE_CARD and carry the change into cardHtml in src/boardview.ts): " + s.slice(0, 300));
    const under = linesOf(m[15] || "");
    assert.ok(/^(|<div class="(trail|api|thread)">.*)$/s.test(under.rest), "the board page's Details fold holds something this test does not know: " + under.rest.slice(0, 200));
    return { turn: m[1], isNew: !!m[2], id: unesc(m[3]), badge: m[4], who: unesc(m[5]), idTip: m[6] || "", idline: m[7] === undefined ? null : unesc(m[7]), lead: m[8], ask: textOf(m[9]), amount: m[10], newTip: m[11] || "", label: m[12], updated: m[13], fold: m[14] === undefined ? "" : unesc(m[14]), lines: under.out }; });
  const siteCardsOf = (html) => html.split(/(?=<article class="rb-card )/).filter((s) => s.startsWith("<article")).map((s) => {
    const m = SITE_CARD.exec(s); assert.ok(m, "the site's card could not be taken apart (update SITE_CARD in this test): " + s.slice(0, 300));
    const under = linesOf(m[10]), n = (re) => { const x = re.exec(m[15]); return x ? Number(x[1]) : 0; };
    assert.equal(under.rest, "", "something else than the known lines sits under the first sentence of the site's card: " + under.rest.slice(0, 200));
    return { turn: m[1], isNew: !!m[2], id: unesc(m[3]), badge: m[4], who: textOf(m[5]), idTip: m[6] || "", idline: m[7] === undefined ? null : unesc(m[7]), lead: m[8], ask: textOf(m[9]), lines: under.out, amount: m[11], newTip: m[12] || "", label: m[13], updated: m[14],
      notes: n(/notes \((\d+)\)/), checks: n(/lookup trail \((\d+)\)/) }; });
  const sameBadge = (mine, theirs, what) => {
    const pm = /^<div class="facbadge( unknown)?" title="([^"]*)">(.*)<\/div>$/s.exec(theirs), sm = /^<div class="rb-fac( unknown)?" title="([^"]*)">(.*)<\/div>$/s.exec(mine);
    assert.equal(!!sm, !!pm, "a badge on one side only: " + what);
    if (!pm) return "";
    assert.equal(sm[1], pm[1]); assert.equal(sm[3].replace(/&#39;/g, "'"), pm[3], "the badge of " + what); assert.equal(norm(sm[2]), norm(pm[2]), "the badge's words of " + what);
    return pm[2];
  };
  const sameCard = (p, s, item, where) => {
    assert.equal(s.id, p.id, where + ": which card"); assert.equal(s.turn, p.turn, where + ": whose turn it shows"); assert.equal(s.isNew, p.isNew, where + ": marked New");
    // left as it was: with no facility at all the site says "not on file yet" for a chart number kept under pid as well
    if (!(!item.amdid && item.pid && !orig.facInfo(item))) sameBadge(s.badge, p.badge, where);
    assert.equal(s.who, p.who || "(no name on the card)", where + ": the name");   // the site says so when a card has no name; the page leaves the place empty
    assert.equal(s.idline, p.idline, where + ": the id line");
    assert.ok(norm(p.idTip).startsWith(norm(s.idTip)), where + ": the words behind the id line");
    assert.equal(norm(s.lead), norm(p.lead), where + ": the lead words"); assert.equal(s.ask, p.ask, where + ": the first sentence");
    assert.deepEqual(s.lines.map((x) => [x.kind, x.text]), p.lines.map((x) => [x.kind, x.text]), where + ": the lines under the first sentence");
    s.lines.forEach((x, i) => assert.equal(norm(x.tip), norm(p.lines[i].tip), where + ": the words behind line " + (i + 1) + " under the first sentence"));
    assert.ok(sameText(s.amount, p.amount), where + ": the amount " + s.amount + " / " + p.amount);
    assert.equal(s.label, p.label, where + ": the pill"); assert.equal(norm(s.newTip), norm(p.newTip), where + ": the words behind the New pill");
    assert.ok(sameText(s.updated, p.updated), where + ": when it last changed " + s.updated + " / " + p.updated);
    const pn = (re) => { const x = re.exec(p.fold); return x ? Number(x[1]) : 0; };
    assert.equal(s.checks, pn(/(\d+) checks?/), where + ": how many lookups"); assert.equal(s.notes, pn(/(\d+) notes?/), where + ": how many notes");
  };
  const NOW = Date.parse("2026-11-11T20:00:00Z");
  test("a card's body: every card the board page draws, piece by piece, against the site's card - and the line under the row and \"Back to the lists\" as the page's drawn() sets them", () => {
    let cards = 0, withLines = 0, withTwins = 0, views = 0, kept = 0, backs = 0;
    for (const B of BOARDS) {
      const byId = new Map(B.items.map((it) => [it.id, it]));
      for (const tab of orig.TAB_NAMES) for (const f of FILTER_KEYS) {
        const where = "a board of " + B.items.length + " cards, list " + tab + ", filter " + f, stt = st({ filter: f, list: tab });
        const theirs = pageCards(orig.paint({ items: B.items.slice(), filter: f, tab })), mine = siteCardsOf(view.boardListHtml(B.site, stt));
        assert.equal(mine.length, theirs.length, where + ": how many cards are drawn");
        theirs.forEach((p, i) => { sameCard(p, mine[i], byId.get(p.id), where + ", card " + p.id); cards++; if (p.lines.length) withLines++; if (p.lines.some((x) => x.text.startsWith("Also on this chart: "))) withTwins++; });
        // the page's drawn() ran with its render(): the line under the row, and "Back to the lists" under three cards or more
        const shell = view.boardShellHtml(B.site, stt, NOW);
        assert.equal(view.keepsShown(stt), !el("#list-note").hidden, where + ": the line under the row");
        assert.equal(/<p id="board-keeps" class="rb-keeps">/.test(shell), !el("#list-note").hidden, where + ": the line under the row, as drawn");
        assert.equal(view.backShown(B.site, stt), !el("#uplink").hidden, where + ": Back to the lists");
        assert.equal(/<div id="board-up" class="rb-up">/.test(shell), !el("#uplink").hidden, where + ": Back to the lists, as drawn");
        views++; if (!el("#list-note").hidden) kept++; if (!el("#uplink").hidden) backs++;
      }
    }
    assert.ok(tracker.includes('<button class="btn" id="uplink-go" type="button" title="Scrolls back up to the row of lists">↑ Back to the lists</button>'), "the board page's Back to the lists button is worded differently now: carry the words into boardShellHtml in src/boardview.ts");
    assert.ok(view.boardShellHtml(BOARDS[BOARDS.length - 1].site, st({ filter: "all", list: "all" }), NOW).includes('<button type="button" class="btn" id="board-up-go" title="Scrolls back up to the row of lists">↑ Back to the lists</button>'));
    assert.ok(cards > 3000 && withLines > 1500 && withTwins > 300 && views > 500 && kept > 100 && backs > 200 && views - backs > 100, "too little compared: " + [cards, withLines, withTwins, views, kept, backs].join(", "));
  });
  // "Also on this chart" once more, on boards made for it: chart numbers of every shape, on cards of every turn.
  test("\"Also on this chart\": for every card the site's line is the board page's own (its chartSibs and sibsLine)", () => {
    assert.ok(tracker.includes("const sibs=chartSibs(it.amdid, it.id);") && tracker.includes(">Also on this chart: ${esc(sibsLine(sibs))}</div>"), "the board page works this line out differently now: carry it into sameChartLines / cardHtml in src/boardview.ts");
    const S_AMDID = ["6001", " 6001 ", 6001, "6001\n", "06001", "600", "6002", "6002", undefined, null, "", 0, "6003", "abc6001", "6001x", ["6001"], true, { n: 6001 }, "6004", "60010000", "6001"];
    const S_STATUS = ["william", "done", "claude", undefined, "waiting", "done", "william", "DONE", 7, ["done"], "done"];
    const S_UPDATED = ["2026-11-10T05:00:00Z", undefined, "2026-12-01", "short", "", null, 20261102, "2026-11-10T05:00:00Z and more", "2026-11-09T05:00:00Z"];
    const S_OWN_ID = [undefined, undefined, undefined, undefined, undefined, undefined, "own-1", undefined, "own-1", undefined, null, undefined, 7, undefined, undefined, undefined, undefined];   // a card that carries a field named id: the page reads that one
    const S_PID = [undefined, "6001", undefined, "6002", undefined];   // a chart number kept under pid does not count
    let lines = 0, cards = 0;
    for (const n of [0, 1, 2, 3, 7, 21, 60, 240]) {
      const stored = Array.from({ length: n }, (_, i) => { const body = { patient: pick(B_WHO, i), amdid: pick(S_AMDID, i), status: pick(S_STATUS, i), updated: pick(S_UPDATED, i), id: pick(S_OWN_ID, i), pid: pick(S_PID, i) };
        for (const k of Object.keys(body)) if (body[k] === undefined) delete body[k];
        return { docId: pick(B_ID, i)(i), body }; }).sort(byDocId);
      const theirs = orig.sibs(stored.map(pageItem)), mine = siteCards(stored);
      assert.deepEqual(mine.map((card) => card.id), stored.map((s) => s.docId), "a board of " + n + " cards: the cards leave the server in the order of their ids");
      mine.forEach((card, i) => { assert.equal(card.same_chart || "", theirs[i], "a board of " + n + " cards, card " + stored[i].docId + ": the board page says " + JSON.stringify(theirs[i]) + ", the site " + JSON.stringify(card.same_chart));
        assert.equal("same_chart" in card, theirs[i] !== "", "a card with no other card on its chart carries no line at all"); cards++; if (theirs[i]) lines++; });
    }
    assert.ok(cards > 300 && lines > 100, "too little compared: " + cards + " cards, " + lines + " with a line");
    // the words, on a small board: your turn / open / done with the day, joined by " · ", in the order of the cards
    const four = [{ docId: "a-1", body: { amdid: "6001", status: "william" } }, { docId: "a-2", body: { amdid: " 6001", status: "done", updated: "2026-11-10T05:00:00Z" } }, { docId: "a-3", body: { amdid: 6001, status: "claude" } }, { docId: "a-4", body: { pid: "6001", status: "william" } }];
    assert.deepEqual(siteCards(four).map((card) => card.same_chart), ["a-2 (done 2026-11-10) · a-3 (open)", "a-1 (your turn) · a-3 (open)", "a-1 (your turn) · a-2 (done 2026-11-10)", undefined]);
    assert.deepEqual(orig.sibs(four.map(pageItem)), ["a-2 (done 2026-11-10) · a-3 (open)", "a-1 (your turn) · a-3 (open)", "a-1 (your turn) · a-2 (done 2026-11-10)", ""]);
    // The one place the site reads something else than the board page: a card whose `updated` is not a text. A number reads as
    // the same digits on both; but for 0, yes / no, a list or an object the site has the text the database makes of it, where
    // the page reads 0 and "no" as nothing. The board and the runs write a text there, so this needs a malformed card.
    const odd = [{ docId: "b-1", body: { amdid: "6001", status: "william" } }, { docId: "b-2", body: { amdid: "6001", status: "done", updated: false } }];
    assert.equal(orig.sibs(odd.map(pageItem))[0], "b-2 (done )"); assert.equal(siteCards(odd)[0].same_chart, "b-2 (done false)");
  });
  // The card itself: its facility badge and its amount, as the browser draws them from what the server sent, against the board
  // page's own badge and amount for the stored card.
  test("a card's facility badge and amount, through the server: what the site draws is what the board page draws", () => {
    assert.ok(tracker.includes("<div class=\"amt\">${amt(it.amount)>0?money(amt(it.amount)):''}</div>"), "the board page's amount cell is written differently now: carry it into cardHtml in src/boardview.ts");
    let badges = 0, charge = 0, amounts = 0;
    const PLAIN_OBJECT_WORDS = ["toString", "constructor", "__proto__", "hasOwnProperty", "valueOf"];
    for (const f of [...FACS, ...CHARGE]) {
      const s = { docId: "card-1", body: JSON.parse(JSON.stringify(f)) }, item = pageItem(s), card = siteCard(s);
      assert.deepEqual(view.facInfo(card), orig.facInfo(item), "the facility of " + JSON.stringify(f));
      if (!item.amdid && item.pid) continue;   // left as it was: with no facility at all the site says "not on file yet" for a chart number kept under pid as well
      const theirs = orig.facBadge(item), html = view.cardHtml(card, st());
      const mine = /^<article[^>]*>\n<div>(.*?)<div class="rb-who">/s.exec(html)[1];
      const tip = sameBadge(mine, theirs, JSON.stringify(f));
      if (!tip) continue;
      badges++; if (/charge came from/.test(tip)) charge++;
    }
    // Two places where the site does NOT follow the board page, both on malformed cards only.
    // (1) How the charge was found, spelled like a built-in property name: the page's table of words is a plain object, so it
    //     prints a function into the tooltip; here it is simply an unknown word.
    for (const w of PLAIN_OBJECT_WORDS) { const html = view.cardHtml(siteCard({ docId: "card-1", body: { amdid: "1001", chargefac: cf({ how: w, chart_from: w }) } }), st()); assert.ok(html.includes("AMD&#39;s facility on the charge (visit 88001, 11/02/2026) - from the practice database\"") && !html.includes("native code"), w); }
    // (2) A LIST or an OBJECT in a badge where a text belongs (the runs write texts there). Only a badge's plain values leave the
    //     server - a text, a number, yes or no - so the site drops such a value where the board page prints it. A name stored as a
    //     list: the page shows that badge, the site falls back to the card's older facility. A list among "also billed at": the
    //     page prints it, and a missing value as the word null; the site leaves both out. The same holds for the older badge.
    { const named = { docId: "card-1", body: { ...older, amdid: "1001", chargefac: cf({ name: ["Aviata"] }) } };
      assert.equal(orig.facInfo(pageItem(named)).src, "charge"); assert.equal(orig.facInfo(pageItem(named)).name, "Aviata"); assert.equal(view.facInfo(siteCard(named)).src, "chart"); assert.equal(view.facInfo(siteCard(named)).name, "TMH");
      const also = { docId: "card-1", body: { ...older, amdid: "1001", chargefac: cf({ also: ["Lake Park", ["Seven Hills"], null] }) } };
      assert.deepEqual(orig.facInfo(pageItem(also)).also, ["Lake Park", "Seven Hills", "null"]); assert.deepEqual(view.facInfo(siteCard(also)).also, ["Lake Park"]);
      const old = { docId: "card-1", body: { ...blank, facnow: { name: ["Aviata"], kind: "SNF" }, lastfac: "Lake Park" } };
      assert.equal(orig.facInfo(pageItem(old)).name, "Aviata"); assert.equal(view.facInfo(siteCard(old)).name, "Lake Park"); }
    for (const v of AMOUNTS) {
      if (v !== undefined && JSON.stringify(JSON.parse(JSON.stringify({ v }))) !== JSON.stringify({ v })) continue;
      const s = { docId: "card-1", body: v === undefined ? {} : { amount: v } }, card = siteCard(s), want = orig.amt(pageItem(s).amount);
      assert.ok(Object.is(card.amount, want), "amount " + JSON.stringify(v) + ": the board reads " + want + ", the site's server sends " + card.amount);
      assert.ok(sameText(/<div class="rb-amt">([^<]*)<\/div>/.exec(view.cardHtml(card, st()))[1], want > 0 ? orig.money(want) : ""), "the amount on the card for " + JSON.stringify(v));
      amounts++;
    }
    assert.ok(badges > 150 && charge > 40 && amounts > 30, "too little compared: " + badges + " badges, " + charge + " of a charge, " + amounts + " amounts");
  });

  // ---- the list rule and the row of lists once more, under MADE-UP MAPS put into both sides (added after review) --------------------
  // With the board's own map two steps of the rule lead to the same list (an ask that names a face sheet, and the other asks, both
  // go to Insurance) and every title is plain letters - so a step asked out of turn, or a title drawn without esc(), would pass
  // every check above. Here both sides are handed the same made-up map: the board page's text gets it between its two markers,
  // and the site's two modules are built once more with a stand-in for the map's file. In the made-up map every step leads to a
  // list of its own (a face sheet to alpha, an ask to gamma, a label to delta, a denial id to denials, nothing to omega), a title
  // holds & < > and quotes, and the steps come in each of their 24 orders. Then maps with a part that cannot be used: both sides
  // must skip that part the same way.
  const MAP_A = "/*IRB_CATEGORIES_START*/", MAP_B = "/*IRB_CATEGORIES_END*/", mapA = tracker.indexOf(MAP_A), mapB = tracker.indexOf(MAP_B);
  assert.ok(mapA > a && mapB > mapA && mapB < b, "could not find the map of the lists inside tracker.html (between " + MAP_A + " and " + MAP_B + "); update the markers here");
  const pageWith = (map) => pageOf(tracker.slice(0, mapA + MAP_A.length) + "\nconst IRB_CATEGORIES=" + JSON.stringify(map) + ";\n" + tracker.slice(mapB));
  const mapped = join(tmp, "mapped");
  if (RULES) await build({ entryPoints: [resolve(root, "src/boardview.ts"), resolve(root, "src/board.ts")], outdir: mapped, bundle: true, format: "esm", platform: "node", target: ["node22"], outExtension: { ".js": ".mjs" }, logLevel: "silent",
    plugins: [{ name: "made-up-map", setup(bld) { bld.onResolve({ filter: /irb_categories\.json$/ }, () => ({ path: "the-map", namespace: "made-up-map" }));
      bld.onLoad({ filter: /.*/, namespace: "made-up-map" }, () => ({ contents: "export default globalThis.__IRB_MAP__;", loader: "js" })); } }] });
  let mapNo = 0;
  const siteWith = async (map) => { globalThis.__IRB_MAP__ = map; const q = "?map=" + ++mapNo;   // a new address each time, so the module is read afresh with this map
    try { return { view: await import(pathToFileURL(join(mapped, "boardview.mjs")).href + q), server: await import(pathToFileURL(join(mapped, "board.mjs")).href + q) }; } finally { delete globalThis.__IRB_MAP__; } };
  const STEPS = ["face_sheet", "by_ask", "by_label", "denial_id"];
  const orders = (arr) => (arr.length < 2 ? [arr] : arr.flatMap((x, i) => orders([...arr.slice(0, i), ...arr.slice(i + 1)]).map((rest) => [x, ...rest])));
  const FACE = MAP_FILE.face_sheet, face = (o) => ({ ...FACE, list: "alpha", ...o });
  const madeUp = (o = {}) => ({ what: "made up for this test", order: ["alpha", "denials", "gamma", "delta", "omega"], titles: { alpha: "A & B <b>", denials: 'Denials "two"', gamma: "  Gamma's  ", delta: "", omega: 7 }, rule_order: STEPS, face_sheet: face({}),
    by_ask: { carrier: "gamma", facesheet: "gamma", " Decision ": "gamma", other: "no-such-list" }, by_label: { DENIAL: "delta", "WHICH SECONDARY": "delta", "plan in  force": "delta", "SOME NEW LABEL": "no-such-list" },
    denial_id: MAP_FILE.denial_id, default: "omega", label_pattern: MAP_FILE.label_pattern, ...o });
  const IN_ORDER = "the steps in the order ";
  const MAPS = [["the board's own map, handed over the made-up way", MAP_FILE], ...orders(STEPS).map((ro) => [IN_ORDER + ro.join(", "), madeUp({ rule_order: ro })]),
    ["no order of the steps", madeUp({ rule_order: undefined })], ["three steps named", madeUp({ rule_order: STEPS.slice(1) })], ["a step named twice", madeUp({ rule_order: ["by_ask", "by_ask", "by_label", "denial_id"] })],
    ["five steps named", madeUp({ rule_order: [...STEPS].reverse().concat(["one more"]) })], ["the steps as a text", madeUp({ rule_order: "by_ask" })],
    ["list names that are no names", madeUp({ order: ["alpha", "all", "Alpha", "gamma", "alpha", 7, "denials", "9x", "a b", "delta", null, "omega"] })],
    ["no list called denials", madeUp({ order: ["alpha", "gamma", "delta", "omega"] })],
    ["a list called insurance that is not the first", madeUp({ order: ["alpha", "insurance", "denials", "omega"], by_ask: { carrier: "insurance" } })],
    ["no lists at all", madeUp({ order: [] })], ["the lists as a text", madeUp({ order: "alpha" })],
    ["a face-sheet step that leads to no list", madeUp({ face_sheet: face({ list: "no-such-list" }) })], ["no face-sheet step", madeUp({ face_sheet: null })],
    ["face-sheet words that are no pattern", madeUp({ face_sheet: face({ words_yes: { pattern: "(", flags: "i" } }) })],
    ["face-sheet numbers out of order", madeUp({ face_sheet: face({ headline: { ...FACE.headline, cut_min: 300 } }) })], ["a face-sheet number written as a text", madeUp({ face_sheet: face({ headline: { ...FACE.headline, max_len: "230" } }) })],
    ["face-sheet asks that are no list of words", madeUp({ face_sheet: face({ ask_yes: "facesheet", ask_no: [7, "decision", null] }) })],
    ["a denial id that is no pattern", madeUp({ denial_id: "(" })], ["a denial id that is a number", madeUp({ denial_id: 7 })],
    ["a label pattern that is no pattern", madeUp({ label_pattern: "(" })], ["no label pattern", madeUp({ label_pattern: undefined })],
    ["a default that is no list", madeUp({ default: "no-such-list", order: ["alpha", "denials", "gamma", "omega", "delta"] })],
    ["asks as a list and no labels", madeUp({ by_ask: ["carrier"], by_label: null })], ["no titles", madeUp({ titles: null })], ["titles as a text", madeUp({ titles: "text" })],
    ["a map that is nothing", null], ["a map that is a list", []], ["a map that is a text", "text"], ["a map that is a number", 7]].map(([name, map]) => [name, JSON.parse(JSON.stringify(map))]);
  // The made-up cards: every shape of id with every ask and every need, so that a card is answered by one step, by two, by all four.
  const M_ID = [(i) => "plain-" + i, (i) => "denial-" + (1000 + i) + "-" + (2000 + i), (i) => "wq-" + i + "-denials", (i) => "denial-12x4-" + i];
  const M_ASK = [undefined, "facesheet", "decision", "carrier", " CARRIER ", "no-such-ask", "FaceSheet"];
  const M_NEED = ["no label here", "Face sheet needed.", "DENIAL: the card is needed.", "DENIAL: invented", "WHICH SECONDARY ($80.5, v1): invented", "Your call: write off or appeal?", "SOME NEW LABEL: invented", "", undefined, "PLAN  IN FORCE: invented", 7];
  const M_CAT = [undefined, undefined, undefined, undefined, undefined, "alpha", " OMEGA ", "no-such-list", "all", undefined, undefined, undefined, "denials"];
  const M_STORED = [];
  for (const id of M_ID) for (const ask of M_ASK) for (const need of M_NEED) { const i = M_STORED.length, body = { patient: pick(B_WHO, i), status: pick(B_STATUS, i), amount: pick(B_AMOUNT, i), ask, need, cat: pick(M_CAT, i) };
    for (const k of Object.keys(body)) if (body[k] === undefined) delete body[k];
    M_STORED.push({ docId: id(i), body }); }
  M_STORED.sort(byDocId);
  const M_SMALL = M_STORED.filter((_, i) => i % 4 === 0);
  // and cards asked directly, with fields of the wrong kind that a stored card cannot hold or the database would hand over otherwise
  const D_ID = ["plain-1", "denial-1001-2002", "x-denials", "a\n-denials", undefined, 7, ["denial-1-2"], "DENIAL-1001-2002"];
  const D_ASK = [undefined, "facesheet", "decision", "carrier", " Carrier\t", "other", ["carrier"], 7, "toString", "__proto__"];
  const D_NEED = [...M_NEED, ["DENIAL: invented"], null, "A & B <b>: invented"];
  const D_CAT = [undefined, "alpha", "ALPHA ", "no-such-list", ["alpha"], "__proto__", "all"];
  const sides = [];
  if (RULES) for (const [name, map] of MAPS) sides.push({ name, map, site: await siteWith(map), page: pageWith(map) });
  test("the list rule and the row of lists under made-up maps put into both sides: every step leading to a list of its own, the steps in each of their 24 orders, a title with & < > and quotes, and maps with a part that cannot be used", () => {
    const answersOf = new Set(), listsSeen = new Set();
    let cardsCompared = 0, viewsCompared = 0, empties = 0, offered = 0, rows = 0, titled = 0;
    for (const { name, map, site, page } of sides) {
      const V = site.view, S = site.server, P = page.orig, pel = page.el, where = "under the made-up map \"" + name + "\"";
      assert.deepEqual(V.IRB_CATEGORIES, map, where + ": the site's code was not built with this map"); assert.deepEqual(P.IRB_CATEGORIES, map, where + ": the board page's code was not handed this map");
      assert.deepEqual(V.LIST_TABS, P.TAB_NAMES, where + ": the lists and their order");
      assert.deepEqual(V.LIST_TABS.map(V.listTitle), P.TAB_NAMES.map(P.catTitle), where + ": the names of the lists");
      assert.equal(V.DEFAULT_LIST, P.tab0, where + ": the list the view opens with");
      assert.equal(norm(V.keepsNote), norm(pel("#list-note").textContent), where + ": the words of the line under the row");
      // which list a card belongs to: asked directly ...
      for (const id of D_ID) for (const ask of D_ASK) for (const need of D_NEED) for (const cat of D_CAT) { const it = { id, ask, need, cat }, theirs = P.catOf(it), mine = V.catOf(it); cardsCompared++;
        if (mine !== theirs) assert.fail(where + " the board page files this card under " + theirs + ", the site under " + mine + ": " + String(JSON.stringify(it)).slice(0, 300)); }
      // ... and through the server, as the site really asks it
      const items = M_STORED.map(pageItem), cards = JSON.parse(JSON.stringify(S.cardsOf(mixed(M_STORED.map(viewRow)))));
      const answers = items.map((it, i) => { const theirs = P.catOf(it); cardsCompared++;
        if (cards[i].list !== theirs) assert.fail(where + " the board page files this card under " + theirs + ", the site's server under " + cards[i].list + ": " + JSON.stringify(M_STORED[i]).slice(0, 300));
        return theirs; });
      if (name.startsWith(IN_ORDER)) { answersOf.add(answers.join(",")); for (const x of answers) listsSeen.add(x); }
      // which cards show under every list and filter, what an empty list says, and the row of lists - on a smaller board
      const sItems = M_SMALL.map(pageItem), B = { url: "https://example.invalid/board", synced_at: "2026-11-11T08:42:03Z", changed_at: null, items: JSON.parse(JSON.stringify(S.cardsOf(mixed(M_SMALL.map(viewRow))))) };
      for (const tab of P.TAB_NAMES) for (const f of FILTER_KEYS) {
        const w = where + ", list " + tab + ", filter " + f, stt = st({ filter: f, list: tab }), p = P.draw({ items: sItems.slice(), filter: f, tab });
        assert.deepEqual(V.visibleCards(B, stt).map((card) => B.items.indexOf(card)), p.show.map((it) => sItems.indexOf(it)), w + ": which cards show, and in what order");
        if (!p.show.length) { empties++; if (sameEmpty(p.empty, V, B, stt, w)) offered++; }
        viewsCompared++;
      }
      for (const tab of P.TAB_NAMES) {
        const w = where + ", list " + tab, stt = st({ filter: "william", list: tab });
        P.paint({ items: sItems.slice(), filter: "william", tab });   // the page's whole render(), and with it its drawn()
        const shell = V.boardShellHtml(B, stt, NOW);
        sameRow(shell, P, pel, w);
        assert.equal(V.keepsShown(stt), !pel("#list-note").hidden, w + ": the line under the row");
        assert.equal(V.backShown(B, stt), !pel("#uplink").hidden, w + ": Back to the lists");
        rows++;
        // a title with & < > and quotes reaches the page as text: on the row of lists, and on the button an empty list offers
        if (name.startsWith(IN_ORDER)) {
          assert.ok(shell.includes('<span class="rb-tl">A &amp; B &lt;b&gt;</span>') && shell.includes('<span class="rb-tl">Denials &quot;two&quot;</span>') && shell.includes('<span class="rb-tl">Gamma&#39;s</span>') && shell.includes('<span class="rb-tl">delta</span>')
            && shell.includes('<span class="rb-tl">omega</span>') && !shell.includes("<b>"), w + ": a title of the made-up map is not drawn as text");
          const none = V.boardListHtml(B, st({ filter: "no-such-filter", list: tab }));
          assert.ok(!none.includes("<b>") && (tab !== "alpha" || none.startsWith('<div class="rb-empty">No a &amp; b &lt;b&gt; cards on the board.')), w + ": " + none.slice(0, 200));
          titled++;
        }
      }
    }
    assert.equal(sides.length, MAPS.length); assert.ok(MAPS.length >= 50 && MAPS.filter(([name]) => name.startsWith(IN_ORDER)).length === 24, "the made-up maps shrank");
    // the made-up cards tell every order of the steps from every other, and reach every list of the made-up map
    assert.equal(answersOf.size, 24, "two orders of the steps file the made-up cards the same way: the cards no longer tell the orders apart");
    assert.deepEqual([...listsSeen].sort(), ["alpha", "delta", "denials", "gamma", "omega"]);
    assert.ok(cardsCompared > 400000 && viewsCompared > 1900 && empties > 300 && offered > 50 && rows > 250 && titled >= 24 * 6, "too little compared: " + [cardsCompared, viewsCompared, empties, offered, rows, titled].join(", "));
  });

  // ---- what leaves the server with a card -----------------------------------------------------------------------------------
  const MARK = "MUST-NOT-LEAVE-THE-SERVER";
  // A card with everything on it, and the mark wherever something is stored that the page has no use for: beside the card's own
  // fields, inside the charge badge, and inside the older badge (the board's run stores a label, a time and an end date there too).
  const fullRow = () => { const row = viewRow({ docId: "denial-1001-2002", body: { patient: "ZETA,ANN", amdid: "1001", pid: "1009", chart: "pat 1001", status: "william", need: "no label here", ask: "decision", cat: " Denials ", amount: "$315.00", extra: MARK,
    facnow: { name: "TMH", kind: "HOSP", dos: "10/01/2026", label: MARK, at: MARK, more: { deep: MARK }, res: { name: "Brookdale Hermitage ALF", kind: "ALF", thru: MARK, more: [MARK] } },
    chargefac: { name: "Aviata", kind: "SNF", dos: "11/02/2026", cpt: "99308", visit: "88001", how: "visit", chart_from: "card id", also: ["Lake Park", { deep: MARK }, [MARK]], res: { name: "Elsewhere", kind: "ALF", more: MARK }, chart: "1001", more: MARK, nested: { deep: MARK } } } });
    row.card_raw.more = MARK; row.card_raw.ask = MARK; return row; };
  // a second card on the same chart number, done: it gives the first one its "Also on this chart" line
  const twinRow = () => { const row = viewRow({ docId: "card-7", body: { patient: "ZETA,ANN", amdid: "1001", status: "done", updated: "2026-11-10T05:00:00Z", need: "no label here", extra: MARK } }); row.card_raw.more = MARK; return row; };
  test("the server: a card leaves with the name of its list, its amount as a number, its two badges cut down to what they show and its line of other cards on the chart - and nothing else of what the query added", () => {
    const out = server.cardOf(fullRow()), json = JSON.stringify(out), back = JSON.parse(json);
    assert.deepEqual(Object.keys(back).sort(), [...CARD_KEYS, "chargefac"].sort());
    assert.deepEqual(back.chargefac, { name: "Aviata", kind: "SNF", dos: "11/02/2026", cpt: "99308", visit: "88001", how: "visit", chart_from: "card id", also: ["Lake Park"], res: { name: "Elsewhere", kind: "ALF" } });
    assert.deepEqual(back.facnow, { name: "TMH", kind: "HOSP", dos: "10/01/2026", res: { name: "Brookdale Hermitage ALF", kind: "ALF" } }, "the older badge leaves with its name, kind, date and where the patient lives - nothing else it stores");
    assert.ok(!json.includes(MARK) && !/card_raw|"ask"|"cat"|"amdid"|"pid"|need_text|1009|pat 1001/.test(json), "something the query added for the rules left the server: " + json.slice(0, 300));
    assert.equal(back.list, "denials"); assert.equal(back.amount, 315); assert.equal(back.chart, "1001");
    // an older badge that is no badge at all (a text, a list) leaves as nothing; a card without one stays without
    for (const odd of ["text", [MARK], 7]) { const row = fullRow(); row.facnow = odd; assert.equal(server.cardOf(row).facnow, null); }
    { const row = fullRow(); row.facnow = null; assert.equal(server.cardOf(row).facnow, null); }
    // the whole board (cardsOf): the cards in the order of their ids whatever order the rows came in, each with its line of the
    // other cards on its chart - and only that line: nothing else is added, and nothing marked leaves
    for (const rows of [[fullRow(), twinRow()], [twinRow(), fullRow()]]) {
      const all = server.cardsOf(rows), allJson = JSON.stringify(all), allBack = JSON.parse(allJson);
      assert.deepEqual(allBack.map((x) => x.id), ["card-7", "denial-1001-2002"]);
      assert.deepEqual(Object.keys(allBack[1]).sort(), [...CARD_KEYS, "chargefac", "same_chart"].sort()); assert.deepEqual(Object.keys(allBack[0]).sort(), [...CARD_KEYS, "same_chart"].sort());
      assert.equal(allBack[1].same_chart, "card-7 (done 2026-11-10)"); assert.equal(allBack[0].same_chart, "denial-1001-2002 (your turn)");
      assert.ok(!allJson.includes(MARK) && !/card_raw|"ask"|"cat"|"amdid"|"pid"|need_text|1009|pat 1001/.test(allJson), "something the query added for the rules left the server: " + allJson.slice(0, 300));
      assert.deepEqual(allBack[1], { ...back, same_chart: "card-7 (done 2026-11-10)" }, "a card of the whole board is the single card with its line added");
    }
    assert.deepEqual(server.cardsOf([]), []); assert.ok(!("same_chart" in server.cardsOf([fullRow()])[0]), "a card alone on its chart carries no line");
    // a badge worked out on a chart the card no longer has is not sent at all; neither is one with no name
    const moved = fullRow(); moved.card_raw.amdid = "1002"; moved.card_raw.pid = null; moved.card_raw.chart = null;
    assert.ok(!("chargefac" in server.cardOf(moved)));
    const nameless = fullRow(); nameless.card_raw.chargefac.name = ""; assert.ok(!("chargefac" in server.cardOf(nameless)));
    // a row with nothing added (the query answered an older shape): still a card, on the default list, amount 0
    const bare = server.cardOf({ id: "card-1", patient: null, need: "DENIAL: invented" });
    assert.deepEqual(bare, { id: "card-1", patient: null, need: "DENIAL: invented", amount: 0, list: MAP_FILE.default });
  });
  const asked = [];
  // the stand-in database hands the rows over in an order of its own, as a real one may
  const pool = { query: async (text, params) => { asked.push([text, params]); return /from ehpa\.insurance_refresh_cards c\b/.test(text) ? { rows: [fullRow(), viewRow(storedCard(1)), twinRow()] } : { rows: [{ synced_at: new Date("2026-11-11T08:42:03Z"), changed_at: null }] }; } };
  const answer = RULES ? await server.runBoard(pool) : null;
  test("the list query: the view's cards joined to the stored cards by id, and only the few stored fields the board's rules need", () => {
    const sql = asked[0][0];
    assert.ok(asked.length === 2 && asked[0][1] === undefined, "the board's list is two questions with nothing typed by a person in them");
    assert.ok(/from ehpa\.insurance_refresh_cards c\s+join raw\.documents d on d\.source = 'insurance_refresh_board' and d\.collection = 'items' and d\.doc_id = c\.doc_id\s*$/.test(sql), sql.slice(-220));
    const added = /jsonb_build_object\(([\s\S]*)\) as card_raw/.exec(sql);
    assert.ok(added, "the query no longer adds the stored fields as card_raw");
    assert.deepEqual([...added[1].matchAll(/(?<=^|[(,]\s*)'([a-z_]+)',/g)].map((m) => m[1]), ["id", "need_text", "ask", "cat", "amount", "chargefac", "amdid", "pid", "chart"]);
    // The query is never run by this test (it touches no database), so its words are held to the letter instead. The stand-in for
    // it above (viewRow) is written from these very words: a card's id is its own `id` field when it has one, else the document's
    // id; need_text is whether `need` is a text; every other field is handed over as stored.
    assert.equal(added[1].replace(/\s+/g, " ").trim(), "'id', coalesce(d.body->'id', to_jsonb(d.doc_id)), 'need_text', jsonb_typeof(d.body->'need') = 'string', 'ask', d.body->'ask', 'cat', d.body->'cat', 'amount', d.body->'amount', 'chargefac', d.body->'chargefac', 'amdid', d.body->'amdid', 'pid', d.body->'pid', 'chart', d.body->'chart'",
      "the stored fields the list query adds are worded differently now: read the change, write it into viewRow() in this test the same way, then put the new words here");
    assert.ok(!/\bd\.body\b(?!->'(id|need|ask|cat|amount|chargefac|amdid|pid|chart)')/.test(sql), "the query reads a stored field the rules do not need");
    assert.ok(!/\bnotes\b(?!_n)|\bchecks\b(?!_n)|\bapi\b(?!_n)/.test(sql.replace(/last_note_\w+/g, "")), "the list carries no note thread and no lookup trail");
    assert.equal(answer.synced_at, "2026-11-11T08:42:03.000Z"); assert.equal(answer.changed_at, null);
    // the answer: the cards in the order of their ids (not the order the database gave them), each with its list, its amount and its line
    assert.deepEqual(answer.items.map((x) => x.id), ["card-7", "denial-1001-2001", "denial-1001-2002"]);
    assert.deepEqual(answer.items.map((x) => x.same_chart), ["denial-1001-2002 (your turn)", undefined, "card-7 (done 2026-11-10)"]);
    const json = JSON.stringify(answer);
    assert.ok(!json.includes(MARK) && !json.includes("card_raw"), "the board's answer carries what the query added for the rules");
    for (const it of answer.items) assert.ok(view.LIST_TABS.includes(it.list) && it.list !== "all" && typeof it.amount === "number");
  });

  // ---- what only the site has ---------------------------------------------------------------------------------------------------
  const card = (o) => ({ id: "id-" + o.patient, patient: null, chart: null, dob: null, turn: "claude", need: null, why: null, amount: 0, insid: null, inscarrier: null, mbi: null, insplans: null,
    facnow: null, facilities: null, lastfac: null, lastdos: null, facility: null, updated: null, notes_n: 0, checks_n: 0, api_n: 0, is_new: false, last_note_who: null, last_note_at: null, last_note_text: null, last_note_more: false, list: "questions", ...o });
  const board = { url: "https://example.invalid/board", synced_at: "2026-11-11T08:42:03Z", changed_at: "2026-11-11T08:42:00Z", items: [
    card({ patient: "ZETA,ANN", turn: "william", is_new: true, amount: 100, chart: "1001", list: "insurance", need: "WILLIAM: Need a new facesheet from the facility. Then rebill.", facility: "SNF" }),
    card({ patient: "alpha,bob", turn: "william", is_new: false, amount: 50, chart: "1002", list: "questions", inscarrier: "MEDICARE", insid: "ABC123" }),
    card({ patient: "Alpha,Bob", turn: "claude", amount: 500, chart: "1003", list: "insurance", facilities: "Brookdale Hermitage ALF 9/26–10/26 · TMH 8/26" }),
    card({ patient: "MIDDLE,CAT", turn: "claude", amount: 0, chart: "1004", list: "questions", is_new: true }),          // new only counts on William's turn
    card({ patient: "OMEGA,DAN", turn: "done", amount: 900, chart: "1005", list: "insurance", lastfac: "Seven Hills" }),
    card({ patient: null, turn: "done", amount: 0, chart: null, list: "questions" }),
  ] };
  const names = (f, q = "", l = "all") => view.visibleCards(board, { filter: f, list: l, query: q }).map((c) => c.patient);
  test("filters: the six the board has", () => {
    assert.deepEqual(names("william"), ["alpha,bob", "ZETA,ANN"]);
    assert.deepEqual(names("new"), ["ZETA,ANN"]);
    assert.deepEqual(names("claude"), ["Alpha,Bob", "MIDDLE,CAT"]);
    assert.deepEqual(names("open"), ["Alpha,Bob", "alpha,bob", "MIDDLE,CAT", "ZETA,ANN"]);   // A to Z, then the larger amount first
    assert.deepEqual(names("done"), [null, "OMEGA,DAN"]);
    assert.equal(names("all").length, 6);
  });
  test("lists: the list picks the cards and the filter works inside it", () => {
    assert.deepEqual(names("william", "", "insurance"), ["ZETA,ANN"]);
    assert.deepEqual(names("william", "", "questions"), ["alpha,bob"]);
    assert.deepEqual(names("william", "", "denials"), []);
    assert.deepEqual(names("open", "", "insurance"), ["Alpha,Bob", "ZETA,ANN"]);
    assert.deepEqual(names("all", "", "insurance"), ["Alpha,Bob", "OMEGA,DAN", "ZETA,ANN"]);
    assert.deepEqual(names("done", "", "questions"), [null]);
    assert.deepEqual(names("all", "", "no-such-list"), []);
  });
  test("search: looks through every card, whatever the filter and whatever the list; every word must match", () => {
    assert.deepEqual(names("william", "omega"), ["OMEGA,DAN"]);
    assert.deepEqual(names("done", "1003"), ["Alpha,Bob"]);
    assert.deepEqual(names("done", "brookdale alpha"), ["Alpha,Bob"]);
    assert.deepEqual(names("all", "medicare abc123"), ["alpha,bob"]);
    assert.deepEqual(names("all", "facesheet"), ["ZETA,ANN"]);
    assert.deepEqual(names("all", "nobody-by-this-name"), []);
    assert.deepEqual(names("william", "   "), ["alpha,bob", "ZETA,ANN"]);
    assert.deepEqual(names("william", "omega", "denials"), ["OMEGA,DAN"]);     // a list that holds none of them: the search still finds the card
    assert.deepEqual(names("done", "alpha", "questions"), ["Alpha,Bob", "alpha,bob"]);
    assert.deepEqual(names("william", "aviata", "all"), []);
    assert.deepEqual(view.visibleCards({ ...board, items: [card({ patient: "CHARGE,IDA", chargefac: { name: "Aviata" } })] }, { filter: "done", list: "denials", query: "aviata" }).map((c) => c.patient), ["CHARGE,IDA"]);   // the facility of the card's charge is searched too
  });
  test("counts: your turn with its dollars, new, Claude's turn, dollars waiting, done", () => assert.deepEqual(view.counts(board), { mine: 2, mineUsd: 150, fresh: 1, claude: 2, waiting: 650, done: 2, all: 6 }));
  test("the numbers on the lists: the cards on William's turn in each, with their dollars", () => {
    assert.deepEqual({ ...view.listSums(board) }, { insurance: { n: 1, usd: 100 }, denials: { n: 0, usd: 0 }, questions: { n: 1, usd: 50 }, all: { n: 2, usd: 150 } });
    assert.equal(view.listSumText({ n: 3, usd: 1250.4 }), "3 · $1,250"); assert.equal(view.listSumText({ n: 3, usd: 0 }), "3"); assert.equal(view.listSumText({ n: 0, usd: 0 }), "0");
  });

  const balanced = (html) => { for (const t of ["article", "div", "span", "button", "p", "b"]) assert.equal((html.match(new RegExp("<" + t + "[ >]", "g")) || []).length, (html.match(new RegExp("</" + t + ">", "g")) || []).length, "unbalanced <" + t + ">"); };
  test("a card: the board's wording for each turn", () => {
    const mine = view.cardHtml(board.items[0], st());
    assert.ok(mine.includes("New: what I need from you") && mine.includes("Need a new facesheet from the facility.") && mine.includes(">Then rebill.<") && mine.includes("$100") && mine.includes('class="rb-pill new"'));
    assert.ok(view.cardHtml(board.items[1], st()).includes("What I need from you") && view.cardHtml(board.items[1], st()).includes("(nothing written yet)"));
    assert.ok(view.cardHtml(board.items[2], st()).includes("Claude is on it") && view.cardHtml(board.items[2], st()).includes("Seen at: Brookdale Hermitage ALF"));
    assert.ok(!view.cardHtml(board.items[3], st()).includes("rb-pill new"), "a card on Claude's turn is never New");
    assert.ok(view.cardHtml(board.items[5], st()).includes("(no name on the card)") && !view.cardHtml(board.items[5], st()).includes("no active plan"));
    assert.ok(view.cardHtml(board.items[1], st()).includes('<span class="car">MEDICARE</span>') && view.cardHtml(board.items[0], st()).includes("no active plan on the chart"));
    // the other cards on the same chart number: one line under the card's other lines, in the board page's words; a card without the line shows none
    const twin = view.cardHtml(card({ patient: "TWIN,AL", facilities: "TMH 8/26 · Lake Park 7/26", same_chart: "card-7 (done 2026-11-10) · card-9 (open)" }), st());
    assert.ok(twin.includes('>Seen at: TMH 8/26 · Lake Park 7/26</div><div class="facs" title="Other cards on this AMD chart number. The answer you are being asked for may already be on one of them.">Also on this chart: card-7 (done 2026-11-10) · card-9 (open)</div>'), twin);
    for (const c of board.items) assert.ok(!view.cardHtml(c, st()).includes("Also on this chart"));
    balanced(twin);
    for (const c of board.items) balanced(view.cardHtml(c, st()));
  });
  test("a card's notes: asked for only when opened; latest marked; Stedi lookups marked", () => {
    const c = card({ patient: "NOTES,ED", notes_n: 2, checks_n: 2, api_n: 1, last_note_who: "Claude", last_note_at: "2026-11-10T05:00:00Z", last_note_text: "x".repeat(280), last_note_more: true });
    const shut = view.cardHtml(c, st());
    assert.ok(shut.includes('aria-expanded="false"') && shut.includes("Show notes (2), lookup trail (2), API results (1)") && shut.includes("latest of 2") && !shut.includes("rb-detail"));
    assert.ok(view.cardHtml(c, st({ open: new Set([c.id]), details: new Map([[c.id, "loading"]]) })).includes("Loading the notes"));
    assert.ok(view.cardHtml(c, st({ open: new Set([c.id]), details: new Map([[c.id, { error: "Session expired - sign in again." }]]) })).includes("Session expired"));
    const detail = { id: c.id, notes: [{ who: "William", at: "2026-11-09T05:00:00Z", text: "first" }, { who: "Claude", at: "2026-11-10T05:00:00Z", text: "second" }],
      checks: [{ k: "ok", src: "Stedi 271", res: "active", when: "9/14", at: "" }, { k: "bogus", src: "AMD", res: "inactive", when: "", at: "2026-10-01T05:00:00Z" }], api: [{ src: "eligibility", at: "2026-10-01", text: "{ }" }] };
    const open = view.cardHtml(c, st({ open: new Set([c.id]), details: new Map([[c.id, detail]]) }));
    assert.ok(open.includes('aria-expanded="true"') && open.includes("Hide notes (2)") && open.includes("Notes · 2") && open.includes("<b>latest</b>") && open.includes('class="rb-by w"') && open.includes('class="rb-by c"'));
    assert.ok(open.includes('class="tr ok stedi"') && open.includes('class="tr na"') && open.includes("(9/14)") && open.includes('class="ab"'));
    balanced(open);
    assert.ok(!view.cardHtml(card({ patient: "BARE,AL" }), st()).includes("data-card"), "no button when there is nothing more to show");
  });
  test("nothing from a card reaches the page as markup", () => {
    const bad = '"><img src=x onerror=alert(1)><script>alert(2)</script>';
    const c = card({ id: 'x" onclick="y', patient: bad, chart: bad, dob: bad, need: "WILLIAM: " + bad + " and enough words to be a sentence. " + bad, why: bad, insid: bad, inscarrier: bad, insplans: bad + " · " + bad, list: bad,
      facnow: { name: bad, kind: bad, dos: bad, res: { name: bad, kind: bad } }, facilities: bad + " · " + bad, updated: bad, notes_n: 1, checks_n: 1, api_n: 1, last_note_who: bad, last_note_at: bad, last_note_text: bad, same_chart: bad + " (open) · " + bad });
    const charged = card({ id: "charged", patient: "CHARGE,IDA", list: "insurance", turn: "william", chargefac: { name: bad, kind: bad, dos: bad, cpt: bad, visit: bad, how: bad, chart_from: bad, also: [bad, bad + "2"], res: { name: bad + "3", kind: bad } } });
    const detail = { id: c.id, notes: [{ who: bad, at: bad, text: bad }], checks: [{ k: bad, src: bad, res: bad, when: bad, at: bad }], api: [{ src: bad, at: bad, text: bad }] };
    const html = view.cardHtml(c, st({ open: new Set([c.id]), details: new Map([[c.id, detail]]) })) + view.cardHtml(charged, st()) + view.boardShellHtml({ ...board, url: 'https://x.invalid/" onmouseover="z', items: [c, charged] }, st({ query: bad }))
      + view.boardShellHtml({ ...board, items: [c, charged] }, st({ filter: "william", list: "denials" })) + view.boardShellHtml({ ...board, items: [c, charged] }, st({ filter: "all", list: bad }));
    for (const s of ["<img", "<script", 'onclick="y', 'onmouseover="z', "onerror=alert(1)>"]) assert.ok(!html.includes(s), "unescaped: " + s);
    assert.ok(html.includes('data-id="x&quot; onclick=&quot;y"') && html.includes("&lt;img src=x onerror=alert(1)&gt;") && html.includes("also billed at <b>&quot;&gt;&lt;img") && html.includes("Also on this chart: &quot;&gt;&lt;img src=x onerror=alert(1)&gt;"));
    assert.ok(!/class="fkind [^"]*[^a-z "][^"]*"/.test(html), "a facility kind is only ever letters in the class");
    balanced(html);
  });
  test("the view: counts, the as-of line, the filters, the row of lists, the count line, the list", () => {
    const fresh = view.boardShellHtml(board, st(), Date.parse("2026-11-11T20:00:00Z"));
    assert.ok(fresh.includes("Copied from the board") && !fresh.includes("rb-asof stale") && fresh.includes(">$150 · 1 new<") && fresh.includes('class="tile accent"') && fresh.includes("$650") && fresh.includes('data-f="william" aria-pressed="true"') && fresh.includes('data-f="done" aria-pressed="false"'));
    assert.ok(fresh.includes('href="https://example.invalid/board" target="_blank" rel="noopener noreferrer"') && fresh.includes('<p id="board-count" class="rb-count" role="status" aria-live="polite">2 cards</p>'));
    // the search box: its hint is short enough to be read whole on a phone (the real-browser part measures it)
    assert.ok(fresh.includes('<input id="board-q" type="search" value="" placeholder="Find a patient, chart, facility or plan" aria-label="Find a card" autocomplete="off" spellcheck="false">'));
    const stale = view.boardShellHtml(board, st(), Date.parse("2026-11-13T09:00:00Z"));
    assert.ok(stale.includes("rb-asof stale") && stale.includes("The nightly copy has not run since"));
    assert.ok(view.boardShellHtml({ ...board, synced_at: null }, st()).includes("No copy of the board has been recorded yet."));
    assert.equal(view.boardCountText(board, st({ filter: "new" })), "1 card");
    assert.ok(view.boardListHtml({ ...board, items: [] }, st({ filter: "new" })).includes("Nothing new."));
    assert.ok(view.boardCountText(board, st({ query: "omega" })).startsWith("1 of 6 cards match") && view.boardCountText(board, st({ query: "omega" })).endsWith("Choose a list or a filter to clear the search.") && view.boardListHtml(board, st({ query: "zzzz" })).includes("No card matches that."));
    // while a search is typed no filter and no list is in force, so none shows as pressed
    assert.ok(!view.boardShellHtml(board, st({ filter: "done", list: "insurance", query: "omega" })).includes('aria-pressed="true"') && view.boardShellHtml(board, st({ filter: "done", query: "  " })).includes('data-f="done" aria-pressed="true"'));
    balanced(fresh);
  });
  test("the row of lists on the site: four buttons right above the cards, the list in use pressed, never a link", () => {
    const shell = view.boardShellHtml(board, st({ list: "insurance" }), Date.parse("2026-11-11T20:00:00Z"));
    const row = /<div class="rb-tabs" id="board-l" role="group" aria-label="Lists of the board">(.*?)<\/div>\n/s.exec(shell);
    assert.ok(row, "the row of lists is missing");
    assert.equal(row[1], '<button type="button" class="rb-tab" data-l="insurance" aria-pressed="true" title="The number is the cards on your turn in this list, with their dollars"><span class="rb-tl">Insurance</span><span class="rb-vh">, on your turn: </span><span class="chip rb-tn">1 · $100</span></button>'
      + '<button type="button" class="rb-tab zero" data-l="denials" aria-pressed="false" title="The number is the cards on your turn in this list, with their dollars"><span class="rb-tl">Denials</span><span class="rb-vh">, on your turn: </span><span class="chip rb-tn">0</span></button>'
      + '<button type="button" class="rb-tab" data-l="questions" aria-pressed="false" title="The number is the cards on your turn in this list, with their dollars. This list also keeps every card that fits no other list: older cards, and cards Claude is only watching."><span class="rb-tl">Billing Questions</span><span class="rb-vh">, on your turn: </span><span class="chip rb-tn">1 · $50</span></button>'
      + '<button type="button" class="rb-tab" data-l="all" aria-pressed="false" title="Every list together: the number is every card on your turn, with the dollars"><span class="rb-tl">All</span><span class="rb-vh">, on your turn: </span><span class="chip rb-tn">2 · $150</span></button>');
    // the order on the page: the tiles, the as-of line, the filters and the search box, the row of lists, the line under it, the count line, the cards
    const at = (s) => shell.indexOf(s);
    assert.ok(at('class="tiles"') >= 0 && at('class="tiles"') < at('class="rb-asof') && at('class="rb-asof') < at('id="board-f"') && at('id="board-f"') < at('id="board-q"') && at('id="board-q"') < at('id="board-l"') && at('id="board-l"') < at('id="board-keeps"')
      && at('id="board-keeps"') < at('id="board-count"') && at('id="board-count"') < at('id="board-list"') && at('id="board-list"') < at('id="board-up"'));
    // "Back to the lists" sits under the cards, shown under a list of three cards or more (one insurance card on William's turn here: hidden)
    assert.ok(shell.endsWith('</div>\n<div id="board-up" class="rb-up" hidden><button type="button" class="btn" id="board-up-go" title="Scrolls back up to the row of lists">↑ Back to the lists</button></div>'), shell.slice(-260));
    assert.ok(view.boardShellHtml(board, st({ filter: "all", list: "insurance" })).includes('<div id="board-up" class="rb-up"><button') && !view.backShown(board, st({ filter: "william", list: "all" })) && view.backShown(board, st({ filter: "open", list: "all" }))
      && view.backShown(board, st({ filter: "william", list: "denials", query: "a" })) && !view.backShown(board, st({ filter: "all", list: "all", query: "omega" })));
    assert.ok(!/<a [^>]*href="#/.test(shell), "the site finds its views by the address after the #: a list must never be a link to one");
    assert.ok(shell.includes('<p id="board-count" class="rb-count" role="status" aria-live="polite">1 card</p>') && shell.includes('<p id="board-keeps" class="rb-keeps" hidden>'));
    const q = view.boardShellHtml(board, st({ list: "questions" }));
    assert.ok(q.includes('<p id="board-keeps" class="rb-keeps">Billing Questions also keeps every card that fits no other list: older cards, and cards Claude is only watching.</p>') && q.includes('data-l="questions" aria-pressed="true"'));
    assert.ok(view.keepsShown(st({ list: "questions" })) && !view.keepsShown(st({ list: "questions", query: "omega" })) && !view.keepsShown(st({ list: "all" })) && !view.keepsShown(st({ list: "insurance" })));
    balanced(shell); balanced(q);
  });
  test("an empty list on the site: says which list and which filter, and offers the lists that do hold cards as buttons", () => {
    const html = view.boardListHtml(board, st({ filter: "william", list: "denials" }));
    assert.equal(html, '<div class="rb-empty">No denial cards on your turn.<div class="rb-else"><button type="button" class="chipbtn" data-l="insurance">1 in Insurance</button><button type="button" class="chipbtn" data-l="questions">1 in Billing Questions</button></div></div>');
    assert.equal(view.boardListHtml(board, st({ filter: "new", list: "questions" })), '<div class="rb-empty">No new billing questions. Every one on your turn already has your latest word on it.<div class="rb-else"><button type="button" class="chipbtn" data-l="insurance">1 in Insurance</button></div></div>');
    assert.equal(view.boardListHtml(board, st({ filter: "done", list: "denials" })), '<div class="rb-empty">No denial cards marked done.<div class="rb-else"><button type="button" class="chipbtn" data-l="insurance">1 in Insurance</button><button type="button" class="chipbtn" data-l="questions">1 in Billing Questions</button></div></div>');
    assert.equal(view.boardListHtml({ ...board, items: [] }, st({ filter: "all", list: "insurance" })), '<div class="rb-empty">No insurance cards on the board.</div>');
    assert.equal(view.boardListHtml({ ...board, items: [] }, st({ filter: "claude", list: "denials" })), '<div class="rb-empty">No denial cards on Claude&#39;s turn.</div>');
    assert.equal(view.boardListHtml({ ...board, items: [] }, st({ filter: "open", list: "all" })), '<div class="rb-empty">Nothing here.</div>');
    assert.equal(view.boardCountText(board, st({ filter: "william", list: "denials" })), "0 cards");
    balanced(html);
  });

  // ---- this test's own switch ------------------------------------------------------------------------------------------------------
  // Without a browser on the computer the real-browser part below is one SKIPPED line and the run passes. A deploy must not pass
  // that way: it runs this test with --need-browser. Tried here on this very file, with a name for Playwright that no computer
  // has (BOARD_PLAYWRIGHT).
  test("this test's own switch: with no browser on the computer the real-browser part is one SKIPPED line and the run passes; told that it needs one (--need-browser, as a deploy tells it) the same run FAILS", () => {
    const self = (args) => spawnSync(process.execPath, [fileURLToPath(import.meta.url), ...args], { cwd: root, encoding: "utf8", env: { ...process.env, BOARD_PLAYWRIGHT: "@ehpa/a-playwright-no-computer-has" } });
    const lenient = self(["--part", "browser"]), strict = self(["--part", "browser", "--need-browser"]), misuse = self(["--part", "rules", "--need-browser"]), unknown = self(["--no-such-option"]);
    const said = (r) => "exit " + r.status + " | " + String(r.stdout).slice(-300) + " | " + String(r.stderr).slice(-300);
    assert.ok(lenient.status === 0 && /^SKIPPED the real-browser part: Playwright could not be loaded on this computer/m.test(lenient.stdout) && /^all 0 checks passed \(only the real-browser part; SKIPPED the real-browser part\)$/m.test(lenient.stdout) && !/FAIL/.test(lenient.stdout + lenient.stderr),
      "without a browser the part must be one SKIPPED line and exit 0: " + said(lenient));
    assert.ok(strict.status === 1 && /^FAIL  the site's board was pressed in a real browser \(--need-browser: this run may not pass without one\)\n\s+Playwright could not be loaded on this computer/m.test(strict.stderr) && /^1 failed, 0 passed/m.test(strict.stdout) && !/SKIPPED/.test(strict.stdout + strict.stderr),
      "with --need-browser the same run must fail with the reason in a FAIL line, not a SKIPPED one: " + said(strict));
    assert.ok(misuse.status === 2 && /--need-browser asks for the real-browser part/.test(misuse.stderr) && misuse.stdout === "", "--need-browser with --part rules must be refused before anything runs: " + said(misuse));
    assert.ok(unknown.status === 2 && /unknown option "--no-such-option"/.test(unknown.stderr) && unknown.stdout === "", "an unknown option must be refused before anything runs: " + said(unknown));
  });

  // ---- THE REAL-BROWSER PART (added after review): the site's own browser code, in the site's own page, PRESSED ----------------------
  // Nothing above presses anything: it asks the site's functions what they would draw. What a press does is in
  // src/client/board.ts - and on the board page in the text the second code pins. Here that file is bundled the way the real
  // build bundles it, with ONE stand-in: its one call to the server (a card's notes) is answered by the test. It is put into the
  // page the site serves (src/page.ts, with the site's own styles; the page's two script tags are taken out, so nothing else
  // runs). The browser is handed that page as text under a made-up address; any other request is refused and counted. After
  // every press the test reads what the browser shows and holds it against what the board page's own render() and drawn() show
  // for the same cards, list and filter.
  const READ = () => {
    const all = (sel) => Array.from(document.querySelectorAll(sel)), shown = (e) => !!e && !e.hidden && getComputedStyle(e).display !== "none";
    const a = document.activeElement, none = document.querySelector("#board-list .rb-empty");
    return {
      lists: all("#board-l button[data-l]").map((b) => ({ name: b.dataset.l, pressed: b.getAttribute("aria-pressed"), zero: b.classList.contains("zero"), title: b.querySelector(".rb-tl").textContent, number: b.querySelector(".rb-tn").textContent })),
      filters: all("#board-f button").filter((b) => b.getAttribute("aria-pressed") === "true").map((b) => b.dataset.f),
      cards: all("#board-list article.rb-card").map((c) => [c.dataset.id, c.querySelector(".rb-who").textContent, c.querySelector(".rb-ask").textContent, c.querySelector(".rb-pill:not(.new)").textContent, c.querySelector(".rb-amt").textContent]),
      empty: none ? (none.firstChild && none.firstChild.nodeType === 3 ? none.firstChild.textContent : "") : null,
      offers: all("#board-list .rb-else button").map((b) => [b.dataset.l, b.textContent]),
      count: document.getElementById("board-count").textContent, keeps: shown(document.getElementById("board-keeps")), back: shown(document.getElementById("board-up")),
      search: document.getElementById("board-q").value,
      focus: !a || a === document.body ? "" : a.closest("#board-l") ? "list:" + a.dataset.l : a.closest("#board-list") && a.dataset.card ? "card:" + a.dataset.card : a.id ? "#" + a.id : a.tagName.toLowerCase(),
      address: location.href,
    };
  };
  // What the BOARD PAGE shows for a board, a filter and a list: its whole render() and drawn() are run, and its stand-in elements read.
  const wantOf = (B, f, tab) => {
    const drawn = pageCards(orig.paint({ items: B.items.slice(), filter: f, tab }));
    const lists = orig.TAB_NAMES.map((name) => { const t = el("#tab-" + name); return { name, pressed: t.attrs["aria-selected"], zero: t.cls.has("zero"), title: orig.catTitle(name), number: t.querySelector(".tn").textContent }; });
    const want = { lists, cards: drawn.map((c) => [c.id, c.who || "(no name on the card)", c.ask, c.label, c.amount]), empty: null, offers: [], keeps: !el("#list-note").hidden, back: !el("#uplink").hidden, count: drawn.length + " card" + (drawn.length === 1 ? "" : "s") };
    if (!drawn.length) { const pm = /^<div class="empty">([^<]*)(?:<div class="elsewhere">(.*)<\/div>)?<\/div>$/.exec(orig.draw({ items: B.items.slice(), filter: f, tab }).empty);
      assert.ok(pm, "the board page's empty list reads differently now");
      want.empty = unesc(pm[1]); want.offers = [...(pm[2] || "").matchAll(/<a href="#([a-z0-9_-]+)" data-go="([a-z0-9_-]+)">(\d+) in ([^<]*)<\/a>/g)].map((m) => [m[2], m[3] + " in " + unesc(m[4])]); }
    return want;
  };
  // what the browser shows (got) against what the board page shows (want), with the filter that must show as pressed
  const sameShown = (got, want, f, where, search = "") => {
    assert.deepEqual(got.lists.map((l) => l.name), want.lists.map((l) => l.name), where + ": the lists and their order");
    got.lists.forEach((l, i) => { const w = want.lists[i];
      assert.equal(l.title, w.title, where + ": the name of " + l.name); assert.ok(sameText(l.number, w.number), where + ": the number on " + l.name + ": the site shows " + l.number + ", the board page " + w.number);
      assert.equal(l.zero, w.zero, where + ": " + l.name + " shown as holding nothing on William's turn"); assert.equal(l.pressed, w.pressed, where + ": " + l.name + " shown as the list in use (" + l.pressed + " on the site, " + w.pressed + " on the board page)"); });
    assert.deepEqual(got.filters, [f], where + ": the filter shown as pressed");
    assert.deepEqual(got.cards.map((c) => c[0]), want.cards.map((c) => c[0]), where + ": which cards show, and in what order");
    got.cards.forEach((c, i) => { const w = want.cards[i]; assert.deepEqual(c.slice(1, 4), w.slice(1, 4), where + ", card " + c[0] + ": its name, first sentence and pill"); assert.ok(sameText(c[4], w[4]), where + ", card " + c[0] + ": its amount"); });
    assert.equal(got.empty === null, want.empty === null, where + ": an empty list on one side only");
    if (want.empty !== null) { assert.equal(norm(got.empty), norm(want.empty), where + ": what the empty list says"); assert.deepEqual(got.offers, want.offers, where + ": the lists the empty list offers"); }
    assert.equal(got.count, want.count, where + ": the count line");
    assert.equal(got.keeps, want.keeps, where + ": the line under the row"); assert.equal(got.back, want.back, where + ": Back to the lists");
    assert.equal(got.search, search, where + ": the search box");
  };
  const browserPart = async () => {
    const WHAT = "the site's board was pressed in a real browser";
    const noBrowser = (why) => { if (NEED_BROWSER) fail(WHAT + " (--need-browser: this run may not pass without one)", why + " - so nothing was pressed"); else SKIPPED.push("the real-browser part: " + why + " - so nothing was pressed, and the checks of the rules decide"); };
    let chromium, browser;
    try { ({ chromium } = createRequire(import.meta.url)(PLAYWRIGHT)); } catch { noBrowser("Playwright could not be loaded on this computer (node finds it through NODE_PATH)"); return; }
    try { browser = await chromium.launch(); } catch (e) { noBrowser("Playwright's Chromium did not start on this computer (" + String(e && e.message).split("\n")[0].slice(0, 160) + ")"); return; }
    try {
      const BASE = "http://ehpa-site.invalid/", asked = [], errors = [];
      let page = null;
      await press("the site's own page, with the site's own browser code for the board in it, opened in the browser", async () => {
        await build({ entryPoints: [resolve(root, "src/page.ts")], outdir: join(tmp, "press"), bundle: true, format: "esm", platform: "node", target: ["node22"], outExtension: { ".js": ".mjs" }, logLevel: "silent" });
        const { pageHtml } = await import(pathToFileURL(join(tmp, "press", "page.mjs")).href);
        let html = pageHtml("", "30", "ehpa");
        for (const tag of ['<script src="/theme.js"></script>', '<script src="/app.js" defer></script>']) {
          assert.equal(html.split(tag).length, 2, "the site's page no longer carries " + tag + " exactly once (this test takes the page's own two scripts out before it puts the board's code in)");
          html = html.replace(tag, "");
        }
        assert.ok(!/<script\b/i.test(html), "the site's page carries a script this test does not know");
        const entry = join(tmp, "press-entry.ts");
        writeFileSync(entry, "import { boardBlock, forgetBoard } from " + JSON.stringify(resolve(root, "src/client/board.ts")) + ";\n(window as any).__site = { boardBlock, forgetBoard };\n");
        // the stand-in for the one call to the server: it keeps what was asked, and answers with a made-up note
        const CORE = "export const apiPost = (path, body) => { (window.__posts = window.__posts || []).push([path, JSON.parse(JSON.stringify(body))]); return Promise.resolve({ id: body && body.id, notes: [{ who: 'Claude', at: '2026-11-10T05:00:00Z', text: 'A made-up note from the stand-in.' }], checks: [], api: [] }); };";
        const out = await build({ entryPoints: [entry], bundle: true, format: "iife", platform: "browser", target: ["es2022"], write: false, logLevel: "silent",
          plugins: [{ name: "server-stand-in", setup(bld) { bld.onResolve({ filter: /^\.\/core$/ }, (args) => (/[\\/]src[\\/]client[\\/]board\.ts$/.test(args.importer) ? { path: "core", namespace: "stand-in" } : undefined));
            bld.onLoad({ filter: /.*/, namespace: "stand-in" }, () => ({ contents: CORE, loader: "js" })); } }] });
        const js = out.outputFiles[0].text;
        assert.ok(js.includes("__posts") && js.includes("/api/board/item") && !/\bfetch\s*\(/.test(js), "the board's browser code was not bundled with the stand-in for its call to the server");
        const context = await browser.newContext({ locale: "en-US", timezoneId: "America/New_York", viewport: { width: 1440, height: 900 } });
        await context.route("**/*", (route) => { const url = route.request().url(); asked.push(url); return url === BASE ? route.fulfill({ status: 200, contentType: "text/html; charset=utf-8", body: html }) : route.abort(); });
        const pg = await context.newPage();
        pg.on("pageerror", (e) => errors.push(String(e && e.message))); pg.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
        await pg.goto(BASE);
        await pg.addScriptTag({ content: js + "\nwindow.__read = " + String(READ) + ";" });
        assert.equal(await pg.evaluate(() => typeof window.__site.boardBlock + " " + typeof window.__read + " " + getComputedStyle(document.getElementById("app")).display), "function function none");
        page = pg;
      });
      if (!page) return;
      // a made-up board put into the page the way the dashboard puts it (a heading, then the board), as after a fresh sign-in
      const load = (B) => page.evaluate((b) => { window.__site.forgetBoard(true); window.__posts = []; document.getElementById("app").hidden = false;
        document.getElementById("main").innerHTML = "<h1>Insurance Refresh Board</h1>" + window.__site.boardBlock(b); return window.__read(); }, B.site);
      const reopen = (B, all) => page.evaluate(([b, signOut]) => { window.__site.forgetBoard(signOut); document.getElementById("main").innerHTML = "<h1>Insurance Refresh Board</h1>" + window.__site.boardBlock(b); return window.__read(); }, [B.site, all]);
      const tap = (sel) => page.evaluate((q) => { const e = document.querySelector(q); if (!e) throw new Error("nothing to press at " + q); e.click(); return window.__read(); }, sel);   // a press made inside the page
      const read = () => page.evaluate(() => window.__read());
      const LIST = (name) => '#board-l button[data-l="' + name + '"]', FILTER = (f) => '#board-f button[data-f="' + f + '"]';
      const SIX = view.FILTERS.map(([k]) => k);
      const typeIn = async (text) => { await page.fill("#board-q", text); await page.waitForFunction((t) => document.getElementById("board-q").value === t && / match/.test(document.getElementById("board-count").textContent), text); return read(); };
      // the made-up boards that are pressed: none, two, 13 and 40 cards; one with no insurance card and one with no denial card;
      // one with nothing on William's turn; one where none of William's cards is new
      const PRESSED = [BOARDS[0], BOARDS[2], BOARDS[6], BOARDS[7], BOARDS[10], BOARDS[12], BOARDS[16], BOARDS[21]], MID = BOARDS[7];
      assert.ok(PRESSED.every(Boolean) && PRESSED[0].items.length === 0 && MID.items.length === 40 && PRESSED[4].items.length > 20 && PRESSED[4].items.every((it) => orig.catOf(it) !== LISTS[0]) && PRESSED[5].items.every((it) => orig.catOf(it) !== LISTS[1])
        && PRESSED[6].items.every((it) => orig.turnOf(it) !== "william") && PRESSED[7].items.length > 5 && PRESSED[7].items.every((it) => orig.turnOf(it) === "william" && !orig.newness(it)), "the made-up boards changed places: update PRESSED in this test");
      const sized = (B) => "a board of " + B.items.length + " cards";

      await press("the view opens on the list the board page opens on, under Your turn, and shows what the board page shows for them", async () => {
        assert.equal(orig.tab0, "insurance");
        // the very first look, before anything was pressed, chosen or forgotten: what the browser code starts with
        const first = await page.evaluate((b) => { window.__posts = []; document.getElementById("app").hidden = false; document.getElementById("main").innerHTML = "<h1>Insurance Refresh Board</h1>" + window.__site.boardBlock(b); return window.__read(); }, MID.site);
        sameShown(first, wantOf(MID, "william", orig.tab0), "william", sized(MID) + ", the very first look"); assert.equal(first.focus, "", "nothing has the keyboard when the view opens");
        // and after a sign-out and a fresh sign-in, on every made-up board
        for (const B of PRESSED) { const got = await load(B); sameShown(got, wantOf(B, "william", orig.tab0), "william", sized(B) + ", just opened"); assert.equal(got.focus, ""); }
      });
      await press("every list with every filter, on eight made-up boards: after each press the browser shows what the board page's own render() and drawn() show - the cards and their order, the number on every list, the list in use, the line under the row, Back to the lists, and what an empty list says and offers", async () => {
        let presses = 0, emptyOnes = 0, offering = 0, kept = 0, backs = 0, withCards = 0;
        for (const B of PRESSED) {
          await load(B); let tab = orig.tab0;
          for (const f of SIX) {
            sameShown(await tap(FILTER(f)), wantOf(B, f, tab), f, sized(B) + ": the filter " + f + " pressed while the list " + tab + " was open"); presses++;
            // the lists in a different order each round, so every list is left for every other
            for (const t of orig.TAB_NAMES.map((_, i, arr) => arr[(i + presses) % arr.length])) { const got = await tap(LIST(t)), want = wantOf(B, f, t); tab = t;
              sameShown(got, want, f, sized(B) + ": the list " + t + " pressed under the filter " + f); presses++;
              if (want.empty !== null) emptyOnes++; else withCards++; if (want.offers.length) offering++; if (want.keeps) kept++; if (want.back) backs++; }
          }
        }
        assert.ok(presses >= 8 * 6 * 5 && emptyOnes > 40 && offering > 10 && withCards > 60 && kept > 20 && backs > 20, "too little pressed: " + [presses, emptyOnes, offering, withCards, kept, backs].join(", "));
      });
      await press("the same with the pointer, on what is inside a button (a list's number, a list's name) and on the six filters", async () => {
        await load(MID); let tab = orig.tab0, f = "william", i = 0;
        for (const t of [...orig.TAB_NAMES].reverse()) { await page.click(LIST(t) + (i++ % 2 ? " .rb-tl" : " .rb-tn")); tab = t; const got = await read(); sameShown(got, wantOf(MID, f, tab), f, "the pointer on the list " + t); assert.equal(got.focus, "list:" + t); }
        for (const k of [...SIX].reverse()) { await page.click(FILTER(k)); f = k; sameShown(await read(), wantOf(MID, f, tab), f, "the pointer on the filter " + k); }
      });
      await press("a list that an empty list offers (\"2 in Denials\"): pressing it opens that list under the same filter and puts the keyboard on that list's button in the row", async () => {
        let at = null;
        for (const B of PRESSED) for (const f of SIX) for (const t of LISTS) { if (at) break; const want = wantOf(B, f, t); if (want.empty !== null && want.offers.length > 1) at = { B, f, t, want }; }
        assert.ok(at, "no made-up board has an empty list that offers two other lists");
        await load(at.B); await tap(FILTER(at.f)); sameShown(await tap(LIST(at.t)), at.want, at.f, sized(at.B) + ": the empty list " + at.t + " under " + at.f);
        const offered = at.want.offers[at.want.offers.length - 1][0];
        await page.click('#board-list .rb-else button[data-l="' + offered + '"]');
        const got = await read(); sameShown(got, wantOf(at.B, at.f, offered), at.f, sized(at.B) + ": the offered list " + offered + " pressed");
        assert.equal(got.focus, "list:" + offered, "the pressed button is gone with the empty list: the keyboard goes to the list's own button");
      });
      await press("a search looks through every card and shows no list and no filter as pressed; choosing a list, or a filter, is the way out - the box is emptied, and the list and the filter in force show what the board page shows", async () => {
        await load(MID); await tap(FILTER("open")); await tap(LIST("questions"));
        const during = (got, q, where) => { const stt = st({ filter: "no matter", list: "no matter", query: q }), hits = view.visibleCards(MID.site, stt);
          assert.ok(hits.length > 2 && hits.length < MID.items.length, where + ": the made-up search must find some cards, not all");
          assert.deepEqual(got.cards.map((c) => c[0]), hits.map((c) => c.id), where + ": the cards the search finds"); assert.equal(got.count, view.boardCountText(MID.site, stt), where);
          assert.ok(/^\d+ of 40 cards match, looking through every card\. Choose a list or a filter to clear the search\.$/.test(got.count), got.count);
          assert.ok(got.lists.every((l) => l.pressed === "false") && got.filters.length === 0, where + ": while a search is typed no list and no filter is in force, so none shows as pressed");
          assert.equal(got.keeps, false, where + ": the line under the row"); assert.equal(got.back, hits.length >= 3, where + ": Back to the lists"); };
        during(await typeIn("alpha"), "alpha", "the search for alpha");
        await page.click(LIST("denials") + " .rb-tl");
        sameShown(await read(), wantOf(MID, "open", "denials"), "open", "a list pressed during a search: the search is over, the filter is as it was");
        during(await typeIn("  ALPHA   bob "), "  ALPHA   bob ", "the search for ALPHA bob");
        await page.click(FILTER("done"));
        sameShown(await read(), wantOf(MID, "done", "denials"), "done", "a filter pressed during a search: the search is over, the list is as it was");
        // blanks alone are no search
        await page.fill("#board-q", "   "); await page.waitForTimeout(300);
        sameShown(await read(), wantOf(MID, "done", "denials"), "done", "blanks typed into the search box", "   ");
      });
      await press("a button whose name is no list is ignored, and so is a list's name on a button outside the board", async () => {
        await load(MID); await tap(FILTER("all")); await tap(LIST("denials"));
        await page.evaluate(() => { document.getElementById("board").insertAdjacentHTML("beforeend", '<button type="button" id="stray-in" data-l="no-such-list">made-up</button><button type="button" id="stray-word" data-l="constructor">made-up</button><button type="button" id="stray-none" data-l="">made-up</button>');
          document.getElementById("main").insertAdjacentHTML("beforeend", '<button type="button" id="stray-out" data-l="insurance">made-up</button>'); });
        for (const id of ["stray-in", "stray-word", "stray-none", "stray-out"]) { await page.click("#" + id); sameShown(await read(), wantOf(MID, "all", "denials"), "all", "the made-up button " + id + " pressed"); }
      });
      await press("leaving the page, or Refresh, keeps the chosen list, the filter and the search for the next look; signing out forgets all three", async () => {
        await load(MID); await tap(FILTER("done")); await tap(LIST("denials"));
        sameShown(await reopen(MID, false), wantOf(MID, "done", "denials"), "done", "the view drawn again after Refresh");
        await typeIn("alpha");
        const again = await reopen(MID, false);
        assert.equal(again.search, "alpha", "the search text is kept over a Refresh"); assert.ok(/ match/.test(again.count) && again.filters.length === 0 && again.lists.every((l) => l.pressed === "false"));
        sameShown(await reopen(MID, true), wantOf(MID, "william", orig.tab0), "william", "the view drawn again after signing out");
      });
      await press("\"Back to the lists\": under a long list on a phone it brings the row of lists back into view and puts the keyboard on the list in use; a short list has no such button", async () => {
        await page.setViewportSize({ width: 390, height: 844 });
        try {
          await load(MID); await tap(FILTER("all"));
          const long = await tap(LIST("all")); sameShown(long, wantOf(MID, "all", "all"), "all", "the whole board on a phone"); assert.ok(long.back && long.cards.length === 40);
          const away = await page.evaluate(() => { window.scrollTo(0, document.documentElement.scrollHeight); return document.getElementById("board-l").getBoundingClientRect().bottom; });
          assert.ok(away < 0, "the made-up list is not long enough to push the row of lists off the screen (" + away + ")");
          await page.click("#board-up-go");
          await page.waitForFunction(() => { const r = document.getElementById("board-l").getBoundingClientRect(); return r.top > -2 && r.top < innerHeight / 2; }, null, { timeout: 5000 });
          assert.equal((await read()).focus, "list:all", "the keyboard is on the list in use");
          const short = await tap(FILTER("new")); sameShown(short, wantOf(MID, "new", "all"), "new", "a short list on a phone");
          const two = PRESSED[1]; assert.equal((await load(two)).back, false); assert.equal((await tap(FILTER("all"))).back, wantOf(two, "all", orig.tab0).back);
        } finally { await page.setViewportSize({ width: 1440, height: 900 }); }
      });
      await press("a card's notes: asked for once, with the card's id in the body of a POST and nothing in the address; the keyboard stays on the card's button", async () => {
        await load(MID); await tap(FILTER("all")); await tap(LIST("all"));
        const id = MID.site.items.find((c) => c.notes_n > 0).id, btn = '#board-list button[data-card="' + id + '"]';
        const look = () => page.evaluate((q) => { const b = document.querySelector(q), d = b.closest("article").querySelector(".rb-detail"); return { posts: window.__posts, open: b.getAttribute("aria-expanded"), words: b.textContent, detail: d ? d.textContent : null, focus: window.__read().focus, address: location.href }; }, btn);
        await page.click(btn); await page.waitForFunction(() => { const d = document.querySelector("#board-list .rb-detail"); return !!d && d.textContent.includes("A made-up note from the stand-in."); });
        let s = await look();
        assert.deepEqual(s.posts, [["/api/board/item", { id }]], "one POST, with the card's id in its body"); assert.equal(s.open, "true"); assert.ok(s.words.startsWith("Hide ")); assert.equal(s.focus, "card:" + id); assert.equal(s.address, BASE);
        await page.click(btn); s = await look();
        assert.equal(s.detail, null); assert.equal(s.open, "false"); assert.ok(s.words.startsWith("Show ")); assert.equal(s.posts.length, 1); assert.equal(s.focus, "card:" + id);
        await page.click(btn); s = await look();
        assert.ok(s.detail && s.detail.includes("A made-up note from the stand-in.") && s.open === "true"); assert.equal(s.posts.length, 1, "the notes are kept while the rows are: not asked for a second time");
        // the open card stays open through a change of filter, and is asked for again only after fresh rows
        await tap(FILTER("open")); await tap(FILTER("all")); s = await look(); assert.equal(s.open, "true"); assert.equal(s.posts.length, 1);
        await load(MID); await tap(FILTER("all")); await tap(LIST("all")); s = await look(); assert.equal(s.open, "false"); assert.deepEqual(s.posts, []);
      });
      await press("the row of lists keeps its shape at every width: one row at desk width, four across and then two across on narrower screens; no number runs past its pill or leaves its button and nothing scrolls sideways, even with seven- and eight-figure totals; the search box's hint can be read whole on a phone", async () => {
        // made-up totals far larger than the board ever carries: eight cards on William's turn in each list, each close to a million dollars
        const BIG = boardOf(Array.from({ length: 24 }, (_, i) => ({ docId: "big-" + String(i).padStart(2, "0"), body: { patient: "ZETA,ANN", status: "william", amount: 987654.25 + i * 1111, need: labelOf(LISTS[i % LISTS.length]) + ": invented", amdid: String(3000 + i) } })));
        // `box` is where an element stands; `words` is where its own letters and digits are painted. The two differ exactly when a
        // text runs past the element that holds it (a number too long for its pill keeps the pill's box and paints beyond it).
        const measure = () => page.evaluate(() => { const row = document.getElementById("board-l"), box = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
          const words = (e) => { const range = document.createRange(); range.selectNodeContents(e); return box(range); };
          // the hint is measured in the letters it is drawn with (on the narrowest phones they are smaller than what is typed)
          const q = document.getElementById("board-q"), cs = getComputedStyle(q), hs = getComputedStyle(q, "::placeholder"), ctx = document.createElement("canvas").getContext("2d"); ctx.font = [hs.fontStyle, hs.fontWeight, hs.fontSize, hs.fontFamily].join(" ");
          return { display: getComputedStyle(row).display, sideways: document.documentElement.scrollWidth - document.documentElement.clientWidth, row: box(row),
            btns: Array.from(row.querySelectorAll("button")).map((b) => ({ name: b.dataset.l, box: box(b), num: box(b.querySelector(".rb-tn")), title: box(b.querySelector(".rb-tl")), digits: words(b.querySelector(".rb-tn")), letters: words(b.querySelector(".rb-tl")), number: b.querySelector(".rb-tn").textContent })),
            hint: { need: ctx.measureText(q.placeholder).width, have: q.getBoundingClientRect().width - parseFloat(cs.borderLeftWidth) - parseFloat(cs.borderRightWidth) - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight), words: q.placeholder, size: parseFloat(hs.fontSize), typed: parseFloat(cs.fontSize) } }; });
        const inside = (inner, outer) => inner[0] >= outer[0] - 0.6 && inner[1] >= outer[1] - 0.6 && inner[2] <= outer[2] + 0.6 && inner[3] <= outer[3] + 0.6;
        const WIDTHS = [320, 360, 390, 414, 560, 561, 600, 640, 641, 700, 820, 860, 861, 900, 926, 927, 1024, 1280, 1440];   // 926 / 927: where the search box joins the filters' line
        try {
          for (const [B, what] of [[BIG, "the made-up board with very large totals"], [MID, "a board of 40 cards"]]) {
            await load(B); await tap(FILTER("all")); await tap(LIST("all"));
            for (const w of WIDTHS) {
              await page.setViewportSize({ width: w, height: 800 });
              const m = await measure(), where = what + " at " + w + " px";
              assert.equal(m.btns.length, 4, where); assert.ok(m.sideways <= 0, where + ": the page scrolls sideways by " + m.sideways + " px");
              assert.equal(m.display, w > 860 ? "flex" : "grid", where + ": the row of lists lost its layout");
              for (const b of m.btns) {
                assert.ok(inside(b.box, m.row), where + ": the button " + b.name + " leaves the row " + JSON.stringify([b.box, m.row]));
                assert.ok(inside(b.num, b.box), where + ": the number " + b.number + " leaves its button " + b.name + " " + JSON.stringify([b.num, b.box]));
                assert.ok(inside(b.digits, b.num), where + ": the number " + b.number + " runs past its pill on the button " + b.name + " " + JSON.stringify([b.digits, b.num]));
                assert.ok(inside(b.title, b.box) && inside(b.letters, b.box), where + ": the name leaves its button " + b.name);
                assert.ok(b.box[3] - b.box[1] >= 43.5, where + ": the button " + b.name + " is lower than a finger needs (44 px)");
              }
              const across = new Set(m.btns.map((b) => Math.round(b.box[0]))).size, lines = new Set(m.btns.map((b) => Math.round(b.box[1]))).size;
              if (w <= 640) assert.ok(across === 2 && lines === 2, where + ": two across, " + across + " found"); else if (w <= 860) assert.ok(across === 4 && lines === 1, where + ": four across, " + across + " found");
              else if (B === MID && w >= 1024) assert.equal(lines, 1, where + ": the four lists stand in one row");
              assert.ok(m.hint.need > 100 && m.hint.need <= m.hint.have, where + ": the search box's hint (" + m.hint.words + ") needs " + Math.round(m.hint.need) + " px and has " + Math.round(m.hint.have));
              // what is typed stays at 16 px at every width (a phone zooms into a box with smaller letters), and the hint is never smaller than 14 px
              assert.ok(m.hint.typed >= 16 && m.hint.size >= 14, where + ": the search box's letters are too small (typed " + m.hint.typed + " px, the hint " + m.hint.size + " px)");
            }
            if (B === BIG) { const numbers = (await measure()).btns.map((b) => b.number); assert.ok(numbers.every((n) => /^\d+ · \$\d{1,2},\d{3},\d{3}$/.test(n)), "the made-up totals are not seven- and eight-figure ones: " + numbers.join(" | ")); }
          }
        } finally { await page.setViewportSize({ width: 1440, height: 900 }); }
      });
      await press("through all of it nothing was written to the browser's storage, the address never changed, the page asked the network for nothing and reported no error", async () => {
        const s = await page.evaluate(() => ({ local: localStorage.length, session: sessionStorage.length, cookie: document.cookie, address: location.href }));
        assert.deepEqual(s, { local: 0, session: 0, cookie: "", address: BASE }); assert.deepEqual(asked, [BASE], "the page asked for something else than itself"); assert.deepEqual(errors, []);
      });
    } finally { await browser.close(); }
  };
  if (BROWSER) await browserPart();
} finally {
  rmSync(tmp, { recursive: true, force: true });
}
for (const x of SKIPPED) console.log("SKIPPED " + x);
const said = [...(PART ? ["only the " + (PART === "rules" ? "rules" : "real-browser part")] : []), ...(RULES ? ["the board's rules in tracker.html and the port in src/boardview.ts agree"] : []),
  ...(BROWSER && !SKIPPED.length ? ["the site's board was pressed in a real browser and showed what the board page shows"] : []), ...SKIPPED.map((x) => "SKIPPED " + x.split(":")[0])];
console.log(failed ? `${failed} failed, ${passed} passed` + (SKIPPED.length ? " (" + SKIPPED.map((x) => "SKIPPED " + x.split(":")[0]).join("; ") + ")" : "") : `all ${passed} checks passed (${said.join("; ")})`);
process.exit(failed ? 1 : 0);
