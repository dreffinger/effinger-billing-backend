#!/usr/bin/env python3
# PLAIN ENGLISH (offline self-test, 11/12/2026): apps/ehpadb - the practice's Neon website (app.ehpa.dev), William's sign-in page over the
#   practice database, with the Practice Database page's views, the CCM notes and the header buttons added on 11/12/2026.
# Decides: nothing. It proves, reading the app's source files only (part 1) and then the app itself built with stand-ins (part 2):
#   1. the five ehpa color schemes are the Practice Database page's, token for token (tools/db/practice_db_page.html), Light is the
#      default, and the pick is applied before the first paint by a script from the site itself (/theme.js - the page's
#      Content-Security-Policy refuses inline scripts);
#   2. the header buttons go to the Practice Database page, the Insurance Refresh Board, the CCM Documentation Hub and the CCM Hub
#      Build, and no claude.ai page address is written into the public page or the browser script (they come from /api/links);
#      the board's own read-only page on this site (#db/insurance_refresh, from PR #28's 4ddfa291) is still the board's view and
#      links on to the board on claude.ai for posting;
#   3. every route group (the old ones, links, the Practice Database views, the CCM notes) is registered AFTER the sign-in gate in
#      src/index.ts, and the new route files send only SELECT statements - the CCM section is read-only (signing stays on the hub);
#   3b. (review of 11/12/2026) a CCM page's heading - a patient's name - never becomes the tab title (which browser history keeps) and
#      sign-out puts the page's own title back; the Practice Database and CCM routes never log an error's message (Postgres repeats
#      the stored value in it), only the route pattern and SQLSTATE; and the ccm.* views the CCM routes read are accounted for - built
#      by tools/db/ccm_schema.sql when that file is in the tree, else the README says where it is and that it is already applied;
#   4. part 2 runs apps/ehpadb/scripts/selftest.mjs (npm test): the real Function, built with stand-ins for Postgres and the Auth
#      server's keys, asked every /api question with no session, a forged token, a not-allowed email and an unconfirmed one (401/403,
#      no query, no data) and as the owner (runs, logged in ops.app_access_log with its route); the public answers carry no patient
#      data; /theme.js applies, ignores and survives what it should; a failing database is logged by route and SQLSTATE only; the
#      real browser code keeps the invented patient's name out of the tab title, before and after sign-out. Part 2 needs node and
#      `npm ci` in apps/ehpadb; without them it says SKIPPED and part 1 still decides.
#   5. (12/07/2026) the Main Dashboard add-on - /dashboard and /api/dash (src/maindash.ts, src/client/dashshim.ts,
#      scripts/bundle-dashboard.mjs). From the source: the header's first button is a page of this site (/dashboard, no claude.ai
#      address); the add-on is registered after the gate with one import and one line, with app.get only and ONE parameterised
#      SELECT on raw.documents, a failed query going through dbFail; the site keeps no second copy of the page (no html file under
#      apps/ehpadb, the generated bundle is git-ignored); the site's script for the page asks /api/dash only, writes no html from
#      text and keeps and logs nothing itself; and the build order - `npm run build` makes both bundles, `npm run dev`, `npm run
#      deploy` and scripts/deploy-api.sh (read as text here, never run) make the page bundle before the Function is bundled, and
#      scripts/bundle-function.mjs asks for it first. Then part 2 also runs apps/ehpadb/scripts/test-maindash.mjs (npm test): the
#      bundler on the real page and on spoiled pages, the site's script against a stand-in browser, and - when Playwright's Chromium
#      is on this computer; otherwise the test says SKIPPED and that line is repeated here - the real page in a real browser against
#      the real Function, both served on 127.0.0.1 by the test itself.
#   5b. (12/07/2026, after the review of the add-on) still from the source: NOTHING IS DEPLOYED UNTESTED - `npm run deploy` and
#      scripts/deploy-api.sh both run the three node tests after the bundles are made and before anything is uploaded, the page's
#      test and the board's test with --need-browser (a computer that cannot open them in a real browser then fails the deploy
#      instead of skipping), and the deploy script's last two checks cannot stop it silently; the page's last script (/dashboard/guard.js,
#      src/client/dashguard.ts) is there, served, and as quiet as the site's script; the list of collections is written in ONE
#      place (scripts/bundle-dashboard.mjs) and src/maindash.ts takes it from the generated bundle; and every name the site itself
#      keeps in the browser (its storage keys, the session's channel) is in the bundler's list of names the page may not use.
#   6. (12/07/2026) the Insurance Refresh Board's three lists on the site (Insurance / Denials / Billing Questions, then All). From
#      the source: which list a card belongs to is the board's own file (boards/templates/irb_categories.json), read when the site
#      is built - src/boardview.ts imports it, and no label, ask or pattern of that file is written a second time in the site's
#      source; the list of cards reads, next to the view, only the few stored fields the board's rules need (raw.documents joined
#      by the card's id - no view of the database changes), and the server drops them before a card leaves; the chosen list is
#      never written into the address or the browser's storage. Then part 2 also runs apps/ehpadb/scripts/test-boardview.mjs
#      (npm test): the board page's own code, cut out of boards/templates/tracker.html, next to the site's over made-up cards -
#      it fails when the two pages would file, count, order or word anything differently.
#   6b. (12/07/2026, after the review of the three lists) from the source: every card of the list goes through cardOf on its way
#      out (cardsOf, which also puts the cards in the order of their ids and adds the board's "Also on this chart" line). And
#      the board's test now has a real-browser part as well - the site's own browser code pressed in Playwright's Chromium, held
#      against the board page's own code after every press; without a browser on this computer it says SKIPPED and that line is
#      repeated here - and a deploy runs it with --need-browser (5b).
# Never touches: Neon, the Auth server, AdvancedMD, the network (Python's sockets are shut; the node parts replace fetch, pg and the
#   key set; the browser test talks only to two servers it starts itself on 127.0.0.1 and refuses every other address). Nothing is
#   deployed and no program under scripts/helpers, boards/ or core is started. No patient data: the one name the node part uses is
#   invented at run time, and the dashboard figures are invented numbers.
# Run: python3 tools/selftest/test_ehpadb_app.py   (exit 1 on any failure)
import os, re, sys, json, shutil, subprocess
import socket as _socket
def _no_network(*a, **k): raise RuntimeError("the self-test must not use the network")
_socket.socket.connect = _no_network; _socket.socket.connect_ex = _no_network; _socket.create_connection = _no_network
sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP = os.path.join(ROOT, "apps", "ehpadb")
FAILS = []; RAN = [0]
def check(name, cond, extra=""):
    RAN[0] += 1
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(extra)[:600]))
    if not cond: FAILS.append(name)
def read(*p):
    path = os.path.join(*p)
    return open(path, encoding="utf-8").read() if os.path.exists(path) else ""
norm = lambda s: re.sub(r"\s+", " ", s or "").strip()

# ---- 1. the color schemes ---------------------------------------------------------------------------------------------------------
page = read(ROOT, "tools", "db", "practice_db_page.html")
pal = read(APP, "src", "palettes.ts")
check("the Practice Database page and src/palettes.ts are both there", page != "" and pal != "")
want = {k: norm(v) for k, v in re.findall(r':root\[data-ehpa="([a-z]+)"\]\{([^}]*)\}', page)[:5]}
got = {k: norm(v) for k, v in re.findall(r'^\s+([a-z]+): "([^"]*)",\s*$', pal.split("export const TOKENS", 1)[-1].split("};", 1)[0], re.M)}
check("the page offers the five ehpa schemes", sorted(want) == ["lapis", "light", "midnight", "navy", "plum"], sorted(want))
for k in ["lapis", "midnight", "navy", "plum", "light"]:
    check("the %s tokens are the Practice Database page's, word for word" % k, k in got and got.get(k) == want.get(k), (got.get(k) or "")[:160])
cas_page = dict((("light" if "data-ehpa" in sel else "dark"), norm(body)) for sel, body in re.findall(r'(:root(?:\[data-ehpa="light"\])?)\{(--cascade:[^}]*)\}', page))
check("the cascade chart's two purples are the page's (dark and Light)", 'CASCADE_DARK = "%s"' % cas_page.get("dark", "?") in pal and 'CASCADE_LIGHT = "%s"' % cas_page.get("light", "?") in pal, cas_page)
order = re.findall(r'\["([a-z]+)", "[A-Za-z]+", "#[0-9a-f]{6}", "#[0-9a-f]{6}"\]', pal)
page_order = re.findall(r'data-pal="([a-z]+)"', page)
check("the switcher's order and labels are the page's (Lapis, Midnight, Navy, Plum, Light)", order == page_order == ["lapis", "midnight", "navy", "plum", "light"], (order, page_order))
check('Light is the default (DEFAULT_PALETTE = "light")', re.search(r'DEFAULT_PALETTE = "light"', pal) is not None)
idx = read(APP, "src", "index.ts"); shell = read(APP, "src", "page.ts")
check("the remembered pick is applied before the first paint: /theme.js is served and loaded in <head> before the styles",
      'app.get("/theme.js"' in idx and shell.find('<script src="/theme.js"></script>') != -1 and shell.find('<script src="/theme.js"></script>') < shell.find("<style>"))
check("the Content-Security-Policy still refuses inline scripts (script-src 'self' only)", "script-src 'self';" in idx and "unsafe-inline'; img-src" in idx and "script-src 'self' 'unsafe-inline'" not in idx)

# ---- 2. the header buttons ----------------------------------------------------------------------------------------------------------
links = read(APP, "src", "links.ts")
head = links.split("export const HEADER_LINKS", 1)[-1].split("];", 1)[0]
for label, art in [("Practice Database", "QrLJpUcpFv3cFRB9xHfLyk"), ("Insurance Refresh Board", "NXKjnsha2dTyGHsiB4k6zg"), ("CCM Documentation Hub", "GSd9jcvXoBmxc9NkX2mWmR"), ("CCM Hub Build", "Fsc6yZZLxuumAiJG9FAp8K")]:
    m = re.search(r'label: "%s", url: ([A-Z_]+)' % re.escape(label), head)
    const = m and re.search(r'export const %s = art\("([A-Za-z0-9]+)"\)' % m.group(1), links)
    check("header button: %s -> claude.ai/artifact/%s" % (label, art), bool(const) and const.group(1) == art)
# the board's own read-only page on this site stays (the Practice Database rail, #db/insurance_refresh) and links on to the board for posting
check("the board's own page on this site is still the board's view (views.ts insurance_refresh, board: true)", re.search(r"\binsurance_refresh: \{[^}]*\bboard: true", read(APP, "src", "views.ts")) is not None)
board_ts, boardview_ts = read(APP, "src", "board.ts"), read(APP, "src", "boardview.ts")
check("and it links on to the board on claude.ai/artifact/NXKjnsha2dTyGHsiB4k6zg for posting (BOARD_URL, drawn by src/boardview.ts)",
      'BOARD_URL = "https://claude.ai/artifact/NXKjnsha2dTyGHsiB4k6zg"' in board_ts and "url: BOARD_URL" in board_ts and 'href="${esc(b.url)}"' in boardview_ts)
# (12/07/2026) the three lists: the rule is the board's own file, read at build time - never a second copy written in the site
cats_txt = read(ROOT, "boards", "templates", "irb_categories.json")
try: cats = json.loads(cats_txt)
except ValueError: cats = {}
board_files = {"src/boardview.ts": boardview_ts, "src/board.ts": board_ts, "src/client/board.ts": read(APP, "src", "client", "board.ts")}
check("the board's file of the three lists is there (boards/templates/irb_categories.json: insurance, denials, questions) and src/boardview.ts reads it when the site is built",
      cats.get("order") == ["insurance", "denials", "questions"] and 'import IRB_FILE from "../../../boards/templates/irb_categories.json";' in boardview_ts
      and "export const IRB_CATEGORIES: unknown = IRB_FILE;" in boardview_ts and '"resolveJsonModule": true' in read(APP, "tsconfig.json"), cats.get("order"))
# the code of a file without its // comments (a comment starts a line or follows a space): the comments may name a list, the code may not
code_of = lambda src: "\n".join(re.sub(r"(^|\s)//.*$", "", l) for l in src.split("\n"))
board_code = {f: code_of(src) for f, src in board_files.items()}
fs = cats.get("face_sheet") or {}
labels = list(cats.get("by_label") or {})
quoted = labels + list(cats.get("by_ask") or {}) + list(fs.get("ask_yes") or []) + list(fs.get("ask_no") or []) + list((cats.get("titles") or {}).values())
by_hand = sorted(set([(f, w) for w in quoted for f, src in board_code.items() if any((q + w + q) in src for q in "\"'`")]
                     + [(f, w) for w in labels for f, src in board_code.items() if re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(w), src)]))
head_cut = fs.get("headline") or {}
list_rules = [x for x in [cats.get("denial_id"), cats.get("label_pattern"), (fs.get("words_yes") or {}).get("pattern"), (fs.get("words_no") or {}).get("pattern")] if x]
cut_rules = [x for x in [(head_cut.get("prefix") or {}).get("pattern"), (head_cut.get("first_sentence") or {}).get("pattern")] if x]
written = lambda x, src: x in src or x.replace("\\", "\\\\") in src
copied = [(f, x[:40]) for x in list_rules for f, src in board_code.items() if written(x, src)]
check("the rule is not written a second time by hand: no label, ask, list title or pattern of that file stands in the code of the site's three board files (%d words and %d patterns looked for)"
      % (len(quoted), len(list_rules)), len(labels) >= 10 and len(quoted) >= len(labels) + 5 and len(list_rules) == 4 and not by_hand and not copied, (by_hand[:6], copied[:3]))
# The face-sheet step cuts a card's first sentence its OWN way (the file's face_sheet.headline: the evening e-mail's cut). The card's
# display headline (headline() in src/boardview.ts, the board page's own headline(), compared side by side by test-boardview.mjs)
# opens with the same two patterns - so they stand once in that function and nowhere else, and the list rule never calls it.
la, lb = boardview_ts.find("// ---- the three lists"), boardview_ts.find("// ---- which cards show")
list_part = code_of(boardview_ts[la:lb]) if 0 <= la < lb else ""
ha, hb = boardview_ts.find("export function headline("), boardview_ts.find("\n}\n", boardview_ts.find("export function headline("))
no_headline = code_of(boardview_ts[:ha] + boardview_ts[hb:]) if 0 <= ha < hb else boardview_ts
check("the face-sheet step reads its own cut of the first sentence from the file: the list rule never calls the card's display headline(), and the file's two cut patterns stand nowhere but in that display function",
      len(cut_rules) == 2 and "export function catOf(" in list_part and "obj(f.headline)" in list_part and "headline(" not in list_part
      and not [x for x in cut_rules if written(x, list_part) or written(x, no_headline) or written(x, board_code["src/board.ts"]) or written(x, board_code["src/client/board.ts"])],
      "list part %d characters" % len(list_part))
m = re.search(r"const LIST_SQL = `([^`]*)`", board_ts)
list_sql = m.group(1) if m else ""
stored = sorted(set(re.findall(r"d\.body->>?'([a-z_]+)'", list_sql)))
check("the list of cards reads the view and, joined by the card's id, only the nine stored fields the board's rules need (raw.documents, source insurance_refresh_board, collection items)",
      re.search(r"from ehpa\.insurance_refresh_cards c\s+join raw\.documents d on d\.source = 'insurance_refresh_board' and d\.collection = 'items' and d\.doc_id = c\.doc_id\s*$", list_sql) is not None
      and stored == sorted(["id", "need", "ask", "cat", "amount", "chargefac", "amdid", "pid", "chart"]) and "d.body," not in list_sql and not re.search(r"\bd\.body\b(?!->)", list_sql), stored or "no LIST_SQL in src/board.ts")
# (after review) every row goes out through cardsOf, which hands each one to cardOf: nothing but cardOf's card (and the line of
# other cards on the same chart, added to it) is returned, and runBoard returns nothing else as its cards
cards_of = re.search(r"export function cardsOf\(rows: Record<string, unknown>\[\]\): Record<string, unknown>\[\] \{\n(.*?)\n\}\n", board_ts, re.S)
cards_of = cards_of.group(1) if cards_of else ""
check("what the query added for the rules is dropped before a card leaves the server (cardOf takes card_raw out of every row of the list; the whole list goes through it in cardsOf)",
      "const { card_raw: stored, ...card } = row;" in board_ts and "items: cardsOf(cards.rows)" in board_ts and board_ts.count("pool.query(LIST_SQL)") == 1
      and cards_of.rstrip().endswith("return inOrder.map((row, i) => { const card = cardOf(row); if (lines[i]) card.same_chart = lines[i]; return card; });")
      and "rows.map(" not in board_ts.replace("inOrder.map(", ""), cards_of[-200:] or "no cardsOf in src/board.ts")
client_board = board_files["src/client/board.ts"]
check("the chosen list lives in the page's memory only: src/client/board.ts writes nothing to the address or to the browser's storage",
      "state.list" in client_board and not re.search(r"localStorage|sessionStorage|document\.cookie|location\.hash\s*=[^=]|location\.(assign|replace)|history\.(push|replace)State", client_board))
client_src = "".join(read(APP, "src", f) for f in ["client.ts", "page.ts"]) + "".join(read(APP, "src", "client", f) for f in sorted(os.listdir(os.path.join(APP, "src", "client"))) if os.path.isdir(os.path.join(APP, "src", "client")))
check("no claude.ai page, Drive folder or scheduled-task id is written into the public page or the browser code", not re.search(r"claude\.ai/artifact|drive\.google\.com|trig_0", client_src), re.findall(r"claude\.ai/artifact/\w+|trig_\w+", client_src)[:3])
check("the browser asks /api/links for the buttons after sign-in", '"/api/links"' in read(APP, "src", "client.ts"))

# ---- 3. the gate comes first, and the new routes only read ------------------------------------------------------------------------
gate = idx.find('app.use("/api/*"')
check("the sign-in gate (app.use(\"/api/*\")) is in src/index.ts", gate > 0)
for reg in ['app.get("/api/me"', 'app.get("/api/view/:name"', "registerUpo(app", 'app.get("/api/links"', "registerPdb(app", "registerCcm(app", "registerMainDash(app"]:
    at = idx.find(reg)
    check("%s...) is registered after the gate" % reg, at > gate > 0, at)
check("no /api route is registered before the gate", not re.search(r'app\.(get|post|put|patch|delete)\("/api', idx[:gate]))
for f in ["pdb.ts", "ccm.ts", "maindash.ts"]:
    src = read(APP, "src", f)
    check("src/%s exists and registers its routes with app.get only" % f, src != "" and "app.post(" not in src and "app.put(" not in src and "app.delete(" not in src)
    sql = re.findall(r"`([^`]*)`", src)
    bad = [s[:60] for s in sql if re.search(r"\b(insert\s+into|update\s+\w+\s+set|delete\s+from|drop\s|alter\s|create\s|grant\s|truncate\s)", s, re.I)]
    check("src/%s sends no write: every SQL text in it is a SELECT" % f, not bad, bad)
ccm = read(APP, "src", "ccm.ts")
check("the CCM section reads the ccm.* views only (ccm.notes, ccm.signed_notes, ccm.patients, ccm.months)", set(re.findall(r"\bccm\.([a-z_]+)", ccm)) <= {"notes", "signed_notes", "patients", "months", "evidence", "faxes", "ts"}, set(re.findall(r"\bccm\.([a-z_]+)", ccm)))

# ---- 3b. (review of 11/12/2026) no patient data in the tab title or the Function's logs; where the ccm.* views come from -------------
cl = read(APP, "src", "client.ts")
route_fn = cl.split("async function route()", 1)[-1].split("\n}\n", 1)[0]
signin_fn = cl.split("function showSignIn(", 1)[-1].split("\n}\n", 1)[0]
m = re.search(r"document\.title\s*=([^;]*);", route_fn)
expr = m.group(1) if m else ""
check('route() never makes a CCM page\'s heading (a patient\'s name) the tab title: app === "ccm" is decided before the h1 is read',
      'app === "ccm"' in expr and 'querySelector("h1")' in expr and expr.index('app === "ccm"') < expr.index('querySelector("h1")'), expr.strip()[:160] or "no title in route()")
check("showSignIn() puts the page's own title back, so no page's title outlives the session (the idle sign-out included)",
      "document.title = SIGNED_OUT_TITLE" in signin_fn and re.search(r"const SIGNED_OUT_TITLE = document\.title\b", cl) is not None, signin_fn.strip()[:160])
own_titles = [f for f in sorted(os.listdir(os.path.join(APP, "src", "client"))) if "document.title" in read(APP, "src", "client", f)] if os.path.isdir(os.path.join(APP, "src", "client")) else []
check("no page under src/client/ sets the tab title itself (only route() and showSignIn() in src/client.ts do)", not own_titles and cl.count("document.title =") == 2, own_titles or cl.count("document.title ="))
for f in ["pdb.ts", "ccm.ts", "sql.ts", "maindash.ts"]:
    src = read(APP, "src", f)
    check("src/%s logs no error message (Postgres repeats the stored value it choked on there)" % f, not re.search(r"console\.\w+\([^;]*\.message", src), re.findall(r"console\.\w+\([^;]*\.message[^;]*", src)[:2])
sqlts, pdbts = read(APP, "src", "sql.ts"), read(APP, "src", "pdb.ts")
fail_line = re.search(r"export function dbFail\([^)]*\)\s*\{\s*console\.error\(([^;]*)\);", sqlts)
check("a failed query is logged by route pattern and SQLSTATE only (dbFail in src/sql.ts), and pdb.ts and ccm.ts both use it",
      bool(fail_line) and norm(fail_line.group(1)) == '"database error", c.req.method, routePath(c), sqlState(e)'
      and "const fail = dbFail;" in pdbts and "const fail = dbFail;" in ccm, fail_line.group(1) if fail_line else "no dbFail in src/sql.ts")
readme = read(APP, "README.md")
schema = read(ROOT, "tools", "db", "ccm_schema.sql")
used = set(re.findall(r"\bccm\.([a-z_]+)\b", ccm)) - {"ts"}
if schema:
    built = set(re.findall(r"create\s+(?:or\s+replace\s+)?view\s+ccm\.([a-z_]+)", schema, re.I))
    check("every ccm.* view src/ccm.ts reads is built by tools/db/ccm_schema.sql", used <= built, sorted(used - built))
else:
    note = next((p for p in re.split(r"\n(?=\s*- )|\n\s*\n", readme) if "tools/db/ccm_schema.sql" in p and "claude/ccm-documentation-hub" in p), "")
    check("tools/db/ccm_schema.sql is not in this tree, so the README says where the ccm.* views come from (claude/ccm-documentation-hub) and that they were applied 11/11/2026",
          note != "" and "applied to the practice database" in norm(note) and "11/11/2026" in note, norm(note)[:200] or "no such note in apps/ehpadb/README.md")

# ---- 3c. (12/07/2026) the Main Dashboard add-on: /dashboard and /api/dash, from the source ---------------------------------------------
md, shim = read(APP, "src", "maindash.ts"), read(APP, "src", "client", "dashshim.ts")
m = re.search(r'\{ key: "dash", label: "Main Dashboard", url: "([^"]*)"', head)
check("header button: Main Dashboard -> /dashboard, a page of this site - the first button, and no claude.ai address",
      bool(m) and m.group(1) == "/dashboard" and 0 <= head.find('key: "dash"') < head.find('key: "pdb"'), m.group(1) if m else "no such button in src/links.ts")
check("the add-on is one import and one line in src/index.ts", idx.count('import { registerMainDash } from "./maindash";') == 1 and len(re.findall(r"\bregisterMainDash\(", idx)) == 1, idx.count("registerMainDash"))
stmt = re.search(r"export const DASH_SQL = `([^`]*)`;", md)
q = stmt.group(1) if stmt else ""
check("src/maindash.ts asks the database ONE question: a SELECT on raw.documents with its two values as parameters, nothing spliced into the text",
      re.match(r"\s*select\b", q, re.I) is not None and "from raw.documents" in q and "$1" in q and "$2" in q and "${" not in q and md.count("`") == 2
      and md.count("pool.query(") == 1 and "pool.query(DASH_SQL, [DASH_SOURCE, [...DASH_COLLECTIONS]])" in md and 'DASH_SOURCE = "main_dashboard"' in md, q[:160] or "no DASH_SQL in src/maindash.ts")
check("a failed query of it goes through dbFail (the route and SQLSTATE in the log, a fixed sentence to the browser)", 'import { dbFail } from "./sql";' in md and re.search(r"catch \(e\) \{\s*return dbFail\(c, ", md) is not None)
htmls = []
for d, dirs, files in os.walk(APP):
    dirs[:] = [x for x in dirs if x not in ("node_modules", "dist", ".neon")]
    htmls += [os.path.relpath(os.path.join(d, f), APP) for f in files if f.lower().endswith((".html", ".htm"))]
bundler = read(APP, "scripts", "bundle-dashboard.mjs")
check("the site keeps no second copy of the page: no html file under apps/ehpadb; the page is tools/db/main_dashboard_page.html, bundled into a git-ignored file that src/maindash.ts serves",
      not htmls and os.path.exists(os.path.join(ROOT, "tools", "db", "main_dashboard_page.html")) and 'resolve(repo, "tools/db/main_dashboard_page.html")' in bundler
      and 'from "./generated/dashboard-bundle"' in md and re.search(r"^apps/ehpadb/src/generated/\s*$", read(ROOT, ".gitignore"), re.M) is not None, htmls)
check("the site's script for the page (src/client/dashshim.ts) asks /api/dash and no other /api route", shim != "" and set(re.findall(r'"(/api/[^"]*)"', shim)) == {"/api/dash"}, sorted(set(re.findall(r'"(/api/[^"]*)"', shim))))
wrong = re.findall(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function|localStorage|sessionStorage|document\.cookie|console\.\w+", shim)
check("it writes no html from text, runs no text as code, and keeps and logs nothing itself (no storage, no cookie, no console)", shim != "" and not wrong, wrong[:4])
# (after the review) the page's LAST script: it speaks up when the site's script above did not arrive. Served by the add-on, its
# address written once in the bundler, and - with the notice both scripts draw - as quiet as the site's script: no html from text,
# no storage, no cookie, no console, and no network call at all.
guard, notice = read(APP, "src", "client", "dashguard.ts"), read(APP, "src", "client", "dashnotice.ts")
code = lambda src: "\n".join(l for l in src.splitlines() if not l.lstrip().startswith("//"))
loud = re.findall(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function|localStorage|sessionStorage|document\.cookie|console\.\w+|\bfetch\(|XMLHttpRequest|sendBeacon|WebSocket|EventSource|\bimport\(", code(guard) + code(notice))
check("the page's last script (src/client/dashguard.ts -> /dashboard/guard.js) is there, the add-on serves it, and it and the notice it draws keep, log and ask nothing",
      guard != "" and notice != "" and not loud and 'app.get("/dashboard/guard.js"' in md and 'export const GUARD_PATH = "/dashboard/guard.js";' in bundler
      and "DASH_GUARD_JS" in md and 'from "./dashnotice"' in guard and 'from "./dashnotice"' in shim, loud[:4] or "a piece is missing")
# (after the review) WHICH collections the site serves is written once - in the bundler, which refuses a page that asks for another
# and hands the list on in the generated bundle. No second list in src/ that could drift from it.
lists = re.findall(r"^export const COLLECTIONS = (\[[^\]]*\]);$", bundler, re.M)
served = json.loads(lists[0]) if len(lists) == 1 else []
second = [f for f in ["maindash.ts", os.path.join("client", "dashshim.ts"), os.path.join("client", "dashguard.ts"), os.path.join("client", "dashnotice.ts")]
          if any(re.search(r"[\"'`]%s[\"'`]" % re.escape(n), code(read(APP, "src", f))) for n in served if n != "status")]
check("the list of collections is written in ONE place (scripts/bundle-dashboard.mjs); src/maindash.ts takes it from the generated bundle and no file of the add-on repeats it",
      len(served) >= 5 and not second and "JSON.stringify(COLLECTIONS)" in bundler and re.search(r"import \{[^}]*\bDASH_COLLECTIONS\b[^}]*\} from \"\./generated/dashboard-bundle\";", md) is not None
      and "for (const name of DASH_COLLECTIONS) collections[name] = null;" in md, second or lists)
# (after the review) the page shares the browser's storage with the site: every name the site itself keeps there (a storage key,
# the session's channel) must be in the bundler's SITE_KEYS, so a page that uses one of them is refused. Read from the source:
# every "ehpa-..." name written in the site's browser code, but for the ids of the notice the site's script draws (ehpa-ended...).
# (12/10/2026) The names found include one that is not kept in storage: "ehpa-apps", the id of the Applications link the site's
# script adds to the page's header. A page script that names it is refused like the others, so it is counted here too.
keys_m = re.search(r"^export const SITE_KEYS = (\[[^\]]*\]);$", bundler, re.M)
site_keys = set(json.loads(keys_m.group(1))) if keys_m else set()
cdir = os.path.join(APP, "src", "client")
browser = "".join(read(APP, "src", f) for f in ["client.ts", "page.ts", "palettes.ts"]) + "".join(read(cdir, f) for f in (sorted(os.listdir(cdir)) if os.path.isdir(cdir) else []) if f.endswith(".ts"))
named = set(re.findall(r"[\"'`](ehpa-[a-z0-9-]+)[\"'`]", browser))
kept = {n for n in named if not n.startswith("ehpa-ended")}
stale = sorted(k for k in site_keys if k not in browser)
check("every name the site keeps in the browser (%d found in its source: storage keys, the session's channel and the id of the link its script adds to the page's header) is in the bundler's SITE_KEYS, and SITE_KEYS names nothing the site does not use" % len(kept),
      len(kept) >= 7 and kept <= site_keys and not stale and {"better-auth.message", "data-ehpa-shim"} <= site_keys, sorted(kept - site_keys) or stale or "SITE_KEYS not found")
pkg = (json.loads(read(APP, "package.json") or "{}").get("scripts") or {})
check("`npm run build` makes both bundles - the hub's and the Main Dashboard page's - and `npm run dev` and `npm run deploy` build first",
      pkg.get("build:dashboard") == "node scripts/bundle-dashboard.mjs" and pkg.get("build") == "npm run build:client && npm run build:dashboard"
      and pkg.get("dev") == "npm run build && neon dev" and (pkg.get("deploy") or "").startswith("npm run build && ") and (pkg.get("deploy") or "").endswith(" && neon deploy"), {k: pkg.get(k) for k in ("build", "build:dashboard", "dev", "deploy")})
check("`npm run deploy` deploys nothing untested: build, then the three node tests with the browser REQUIRED for the page's and the board's (test:deploy: --need-browser), then neon deploy",
      pkg.get("deploy") == "npm run build && npm run test:deploy && neon deploy"
      and pkg.get("test:deploy") == "node scripts/selftest.mjs && node scripts/test-maindash.mjs --need-browser && node scripts/test-boardview.mjs --need-browser", {k: pkg.get(k) for k in ("deploy", "test:deploy")})
check("`npm test` runs scripts/test-maindash.mjs right after scripts/selftest.mjs", (pkg.get("test") or "").startswith("node scripts/selftest.mjs && node scripts/test-maindash.mjs"), pkg.get("test"))
check("`npm test` also runs the board's test (scripts/test-boardview.mjs: the board page's rules next to the site's)", (pkg.get("test") or "").endswith(" && node scripts/test-boardview.mjs"), pkg.get("test"))
deploy_sh = read(APP, "scripts", "deploy-api.sh")   # read as text only: this test never runs it
steps = [deploy_sh.find("\nnode scripts/%s\n" % f) for f in ("bundle-client.mjs", "bundle-dashboard.mjs", "bundle-function.mjs")]
check("scripts/deploy-api.sh (read here, never run) makes the page bundle before it bundles the Function, and uploads only after both",
      all(n > 0 for n in steps) and steps == sorted(steps) and steps[2] < deploy_sh.find('"$API/deployments"'), steps)
# (after the review) nothing is uploaded untested. The three tests run as whole lines of the script, after the bundles and before
# the Function is bundled and uploaded; the page's test and the board's test with --need-browser. Each line pipes the test through
# a filter (only what is not "ok" is shown), so what makes a failing test stop the script is `set -euo pipefail` - which must be
# there, above, and never undone.
QUIET = " | grep -Ev '^(ok   |---- |$)'"
tests = [deploy_sh.find("\nnode scripts/selftest.mjs" + QUIET + "\n"), deploy_sh.find("\nnode scripts/test-maindash.mjs --need-browser" + QUIET + "\n"),
         deploy_sh.find("\nnode scripts/test-boardview.mjs --need-browser" + QUIET + "\n")]
strict = deploy_sh.find("\nset -euo pipefail\n")
undone = re.findall(r"set \+[euo]|set \+o pipefail|\|\| true\s*$|\|\| :\s*$", "\n".join(l for l in deploy_sh.splitlines() if l.startswith("node scripts/")), re.M)
check("scripts/deploy-api.sh runs the three node tests after the bundles and before the Function is bundled and uploaded - the page's test and the board's test with --need-browser - and a failing test stops it (set -euo pipefail, never undone)",
      all(n > 0 for n in tests) and 0 < strict < steps[1] < tests[0] < tests[1] < tests[2] < steps[2] < deploy_sh.find('"$API/deployments"') and not undone
      and not re.search(r"^\s*set \+", deploy_sh, re.M) and len(re.findall(r"^node scripts/[a-z-]+\.mjs", deploy_sh, re.M)) == 6, (strict, steps, tests, undone))
# the board's test: both of its halves are there, and its switch (--need-browser) is tried by the test itself
board_test = read(APP, "scripts", "test-boardview.mjs")
check("the board's test has its real-browser part and its switch: without a browser it says SKIPPED, with --need-browser it fails, and the test tries both on itself",
      'if (NEED_BROWSER) fail(' in board_test and 'SKIPPED.push("the real-browser part: "' in board_test and "if (BROWSER) await browserPart();" in board_test
      and 'createRequire(import.meta.url)(PLAYWRIGHT)' in board_test and 'self(["--part", "browser", "--need-browser"])' in board_test and "strict.status === 1" in board_test and "lenient.status === 0" in board_test)
last = [l for l in deploy_sh.splitlines() if re.match(r"(health|dash)=\$\(curl ", l)]
check("its last two checks (/health and /dashboard on the new deployment) cannot stop the script without a word: a check that gets no answer still reaches the last line, which then fails",
      len(last) == 2 and all(re.search(r'" \|\| true\)', l) for l in last) and deploy_sh.rstrip().endswith('[ "$health" = 200 ] && [ "$dash" = 200 ]'), last)
bf = read(APP, "scripts", "bundle-function.mjs")
check("scripts/bundle-function.mjs asks for the page bundle before it builds anything, and stops with its sentence when it is missing or out of date",
      'import { builtProblem } from "./bundle-dashboard.mjs";' in bf and 0 < bf.find("const unbuilt = builtProblem();") < bf.find('if (unbuilt) { console.error("bundle-function: " + unbuilt); process.exit(1); }') < bf.find("await build("), bf[:200])

# ---- 4. the app itself, built with stand-ins (node) -----------------------------------------------------------------------------------
node = shutil.which("node")
if not node or not os.path.isdir(os.path.join(APP, "node_modules", "esbuild")) or not os.path.isdir(os.path.join(APP, "node_modules", "jose")):
    print("SKIPPED part 2 (node, or apps/ehpadb/node_modules, is missing - run `npm ci` in apps/ehpadb to include it)")
else:
    env = dict(os.environ, HTTPS_PROXY="http://proxy.invalid:9", HTTP_PROXY="http://proxy.invalid:9", NO_PROXY="")
    for k in ("NEON_DATABASE_URL", "DATABASE_URL", "NEON_API_KEY"): env.pop(k, None)
    r = subprocess.run([node, os.path.join("scripts", "selftest.mjs")], cwd=APP, env=env, capture_output=True, text=True, timeout=600)
    lines = (r.stdout or "").splitlines()
    fails = [l for l in lines if l.startswith("FAIL ")]
    summary = next((l for l in reversed(lines) if l.startswith("ehpadb selftest:")), "")
    check("apps/ehpadb/scripts/selftest.mjs passes (%s)" % (summary or "no summary"), r.returncode == 0 and not fails and summary != "", "\n".join(fails[:12]) or (r.stderr or "")[-600:])
    # (12/07/2026) the Main Dashboard add-on: the bundler, the site's script for the page and - with Playwright's Chromium on this
    # computer - the real page in a real browser against the real Function on 127.0.0.1. What it could not do it says in a SKIPPED line.
    r = subprocess.run([node, os.path.join("scripts", "test-maindash.mjs")], cwd=APP, env=env, capture_output=True, text=True, timeout=900)
    lines = (r.stdout or "").splitlines()
    fails = [l for l in lines if l.startswith("FAIL ")]
    summary = next((l for l in reversed(lines) if l.startswith("ehpadb maindash test:")), "")
    for l in lines:
        if l.startswith("SKIPPED "): print(l)
    check("apps/ehpadb/scripts/test-maindash.mjs passes (%s)" % (summary or "no summary"), r.returncode == 0 and not fails and summary != "", "\n".join(fails[:12]) or (r.stderr or "")[-600:])
    # (12/07/2026) the Insurance Refresh Board: the board page's own rules (cut out of boards/templates/tracker.html) next to the
    # site's, over made-up cards - the three lists, the counts, the order, a card's body, the facility badge, the amounts - and,
    # with Playwright's Chromium on this computer, the site's view pressed in a real browser (the page is handed to the browser
    # as text; nothing is served and nothing is asked of the network). What it could not do it says in a SKIPPED line.
    r = subprocess.run([node, os.path.join("scripts", "test-boardview.mjs")], cwd=APP, env=env, capture_output=True, text=True, timeout=900)
    out = (r.stdout or "") + (r.stderr or "")
    for l in (r.stdout or "").splitlines():
        if l.startswith("SKIPPED "): print(l)
    fails = [l for l in out.splitlines() if l.startswith("FAIL ")]
    summary = next((l for l in reversed((r.stdout or "").splitlines()) if re.match(r"all \d+ checks passed|\d+ failed, \d+ passed", l)), "")
    check("apps/ehpadb/scripts/test-boardview.mjs passes: the site shows the board's cards as the board page does (%s)" % (summary or "no summary"),
          r.returncode == 0 and not fails and summary.startswith("all "), "\n".join(fails[:12]) or out[-600:])

print("\ntest_ehpadb_app: %d checks, %d failed" % (RAN[0], len(FAILS)))
sys.exit(1 if FAILS else 0)
