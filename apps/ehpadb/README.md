# ehpa Practice Database app (Neon Function `ehpadb`)

PLAIN ENGLISH: William's own page over the practice's permanent store, live at https://app.ehpa.dev. It runs **inside the Neon
project** (ehpa-database, `steep-rain-79347575`) as a Neon Function, next to the Postgres that holds every board, run, register
and report (`tools/db/neon_db.py`, `tools/db/neon_schema.sql`, `tools/db/ccm_schema.sql`). Nothing is hosted anywhere else, so the
Neon BAA covers it. One sign-in opens the hub: Universal Practice Optimization, My practice, the **ehpa Practice Database** (the
billing dashboard and the Practice Database page's views), the **CCM notes** and Learn. One add-on page has an address of its
own: the **ehpa Main Dashboard** at `/dashboard` (its section is below). Since 12/10/2026 it is the page a signed-in person
sees first, with the hub one click away ("The landing page", below).

- **Sign-in:** Neon Auth (Managed Better Auth) on the branch, Google or email + password. The browser gets a 15-minute JWT and sends
  it as `Authorization: Bearer` on every `/api` call; the function verifies it against the branch's JWKS, then checks that the
  account's email is on `ALLOWED_EMAILS` in `neon.ts` AND that its owner confirmed it (`neon_auth."user"."emailVerified"`). Anything
  else gets 401/403 before a query runs. Idle sessions end after `SESSION_IDLE_MINUTES`.
- **Signing out** (the button, the idle limit, or another tab signing out) empties the page first and tells the sign-in
  service second, so nothing stays on screen while a request hangs. The idle limit is counted on the wall clock too (a sleeping
  laptop cannot outlast it). A sign-out the service did not confirm is said so, remembered in `localStorage` as a flag with no
  data in it, and finished on the next load, the next sign-in or when the connection returns. An answer from the server that
  arrives after the page moved on or the session ended is dropped, never drawn - on the dashboard and the Insurance Refresh Board,
  the Practice Database page's views and the CCM notes alike (and the header buttons are not put back on the sign-in page).
- **Public answers (no data):** `/` (the shell), `/theme.js` (applies the remembered color scheme before the first paint), `/app.js`
  (the bundled client), `/health`, and the Main Dashboard's shell and scripts (`/dashboard`, `/dashboard/shim.js`,
  `/dashboard/page-<n>.js`). None of them names a claude.ai page or carries a patient's data or a figure of the practice.
- **Data - every route below is behind that gate, and every request is written to `ops.app_access_log`:**
  - `/api/views`, `/api/view/<name>`: the generic views (`src/views.ts`) over `ehpa.*` and `ops.*`; one of them,
    `insurance_refresh`, is the Insurance Refresh Board (below).
  - `POST /api/board/item`: one Insurance Refresh Board card's notes, lookup trail and API results (`src/board.ts`).
  - `/api/pdb/overview | feed?from&to | runs | run/<stamp> | era | era/<stamp> | approvals | mirror | data | data/<collection> |
    doc/<collection>/<id>` (`src/pdb.ts`): the Practice Database page's views - Overview (tiles and "Is it working?"), Census
    inputs (the Claimocity feed, its charts, the nightly cascade, the runs of the last 14 days, every feed charge with its
    AdvancedMD outcome), Billing runs, ERA, Approvals, Raw data (the practice database's own documents; the copies of other boards
    are left out because they can carry names) and Mirror & sources - from the same documents the page reads, in Neon. Chart ids,
    dates of service, codes and dollars only.
  - `/api/ccm/summary | month/<YYYY-MM> | note/<chart>_<YYYY-MM> | patients | patient/<chart> | signed` (`src/ccm.ts`): the CCM
    Documentation Hub's notes from `ccm.notes`, `ccm.signed_notes`, `ccm.patients`, `ccm.months`. **Read-only, and it shows patient
    names and birth dates** - only behind the gate. Signing stays on the hub page on claude.ai.
    **Where the `ccm.*` views come from:** `tools/db/ccm_schema.sql` on the branch `claude/ccm-documentation-hub`, which is not
    merged yet, so the file is not in this tree. The views were already applied to the practice database on 11/11/2026, so these
    routes need no schema change. Merge that branch (and draft PR #28, whose copy of this folder this branch starts from) before
    this one; once the file is here, `tools/selftest/test_ehpadb_app.py` checks that it builds every view `src/ccm.ts` reads.
  - `/api/upo/...` (`src/upo.ts`): Universal Practice Optimization; its work-list POST is the app's one write.
  - `/api/links`: the header buttons - Main Dashboard, Practice Database page, Insurance Refresh Board, CCM Documentation Hub,
    CCM Hub Build (`src/links.ts`). Main Dashboard is a page of this site and opens in the same tab (`/dashboard`); each of the
    other four opens its claude.ai page in a new tab; the Insurance Refresh Board button opens the board itself, where notes
    are posted (the board's read-only page on this site is in the Practice Database rail, `#db/insurance_refresh`).
  - `/api/dash` (`src/maindash.ts`): the Main Dashboard's five documents - counts, dollars, dates and fixed labels, no patient
    names. Read-only.
- **The Insurance Refresh Board** (`#db/insurance_refresh`) is the one dashboard page that shows patients: the board's cards
  from `ehpa.insurance_refresh_cards` (names, dates of birth, insurance ids), read-only, as fresh as the last nightly copy
  (`nightly/practice_db_sync_prompt_v1.txt`). `src/board.ts` reads it, `src/boardview.ts` draws the cards with the board's own
  rules (carried over from `boards/templates/tracker.html`; `npm test` runs both side by side and fails when they differ) and
  `src/client/board.ts` keeps the chosen list, the filters and the search. The list comes with the view; one card's notes and
  lookup trail come from `POST /api/board/item` with the card id in the body, so an id never sits in an address. Nothing of it
  is written to the browser's storage, and signing out empties the page. Posting a note or handing a patient to Claude stays on
  the board on claude.ai, which the page links to. It is drawn with the palette tokens, so it follows the five color schemes.
  - **The three lists (12/07/2026).** The view has the board's three lists - **Insurance**, **Denials**, **Billing
    Questions** - and then **All**, as a row of buttons right above the cards: the board's lists, in the board's order, with
    the board's names. A list picks the cards, and the filters (Your turn, New for you, Open, Claude's turn, Done,
    Everything) work inside it. The number on a list is the cards on your turn in that list, with their dollars. The view
    opens on Insurance. Billing Questions also keeps every card that fits no other list, and says so. A list with nothing
    to show under the chosen filter names the lists that do have cards, as buttons. A search looks through every card of
    every list. Under a list of three cards or more a button, **Back to the lists**, brings the row of lists back into view
    (a long list on a phone ends far below it).
  - **"Also on this chart"** (the board's line of 11/02/2026, carried 12/07/2026): a card says which other cards carry the
    same AMD chart number and where each one stands - "your turn", "open", or "done" with the day - because the answer being
    asked for may already be on one of them. The server works the line out from all the cards at once and sends only the
    finished line. Cards that tie on name and dollars also come out the same way round as on the board page: the server hands
    the cards over in the order of their ids, the order the board page gets them in.
  - **Which list a card belongs to is the board's own file**, `boards/templates/irb_categories.json` - the file the board page
    carries a copy of and the Main Dashboard's nightly step reads. The site has no second copy of that rule:
    `src/boardview.ts` reads the file when the site is built (`catOf`), the server asks it for every card (`cardOf` in
    `src/board.ts`) and sends each card with the name of its list. For that, the list of cards reads nine stored fields of
    each card next to the view (`raw.documents`, joined by the card's id): the card's id, whether its need is text, `ask`,
    `cat`, the amount, where its charge was seen, and the chart numbers that last one is checked against. No view of the
    database changed. Only four things made from them reach the browser: the list's name, the amount read the way the
    board reads it, the facility the card's charge came from when it still belongs to the card (the board's rule of
    11/12/2026), and the "Also on this chart" line. `ask`, `cat` and the stored chart numbers read for those never leave the
    server (a card's chart number comes from the view, as before). Both facility badges - the one of the card's charge and
    the older one of the chart's newest visit - leave cut down to what the card shows: name, kind, date, where the patient
    lives, and for the charge the visit, its code, how it was found and the other places billed.
  - **What keeps the two pages the same:** `scripts/test-boardview.mjs` cuts the board page's own code out of
    `boards/templates/tracker.html` and runs it next to the site's over made-up cards. It fails when the two would put a card
    in a different list, show different cards, count or add up differently, order or word anything differently, or when the
    file the site was built with is not the one the board page carries. Since the review of 12/07/2026 it also runs the
    page's whole drawing of a card and holds every card against the site's piece by piece (the mark for the turn and for New,
    the facility badge, the name, the id line, the lead words, the first sentence, every line under it, the amount, the
    pills, how many lookups and notes); it runs the page's own code for the line under the row of lists and for "Back to the
    lists"; and it asks both sides again with made-up files of the lists put into both (every step of the rule leading to a
    list of its own, the steps in each of their 24 orders, a title with `&`, `<` and quotes). What cannot be run next to each
    other is pinned by two short codes over the page's text - whose turn a card is and whether it is new (the database
    answers those on the site), and what a press does on the board page. When the board page changes any of it the test
    fails until the site is brought along; the test's own lines above each code say how.
  - **The same test presses the site's view in a real browser** (Playwright's Chromium; where it is not installed the test
    says SKIPPED and the rest decides, and with `--need-browser`, which a deploy gives, it fails instead). The site's own
    browser code is put into the site's own page with the site's own styles, with a stand-in for its one call to the server,
    and pressed: every list with every filter on eight made-up boards, a list that an empty list offers, a search and the two
    ways out of it, signing out, a button whose name is no list, a card's notes, "Back to the lists", and the row of lists
    at nineteen widths from 320 px to 1440 px with very large made-up totals. After each press what the browser shows is held
    against what the board page's own code shows for the same cards.
  - **Where the site is knowingly not the board page** (each is named in the test, with its reason): the site prints the
    lines under a card's first sentence on the card, where the board page folds them under "Details" (whether the site should
    fold them too is William's to decide); the site shows a card's newest note on the card and its notes, lookups and API
    results when the card is opened; a card with no facility at all says "facility not on file yet" on the site also when
    its chart number is kept under `pid` (the board page says it only for `amdid`); and on a malformed card - a list where a
    badge's name belongs, a last-change date that is not text - the site drops the value where the board page prints it.
- **Audit:** every allowed `/api` request is written to `ops.app_access_log` (email, route, status, milliseconds); opening a
  card's notes records the chart number with the route (for a card without a chart number, a short one-way tag of its id).
- **Color schemes:** the five ehpa schemes of the Practice Database page (Lapis, Midnight, Navy, Plum, Light), its tokens word for
  word (`src/palettes.ts`), **Light by default**; the switcher in the header remembers the pick in that browser (localStorage
  `ehpa-palette`).
- **Tests:** `npm test` runs `scripts/selftest.mjs` (the real Function built with stand-ins, every `/api` route asked with no
  session, a forged token, a not-allowed email, an unconfirmed email and as the owner; the real browser code with a stand-in
  document, the landing rule included), `scripts/test-maindash.mjs` (the Main Dashboard add-on and, in a real browser, the
  landing page; both below) and `scripts/test-boardview.mjs` (the board's
  rules and its three lists: the site's side in `src/boardview.ts` and `src/board.ts` against `boards/templates/tracker.html`,
  and the site's view pressed in a real browser where one is installed; made-up cards only; `--part rules` or `--part
  browser` runs one half); `python3 tools/selftest/test_ehpadb_app.py` runs all three, plus the palette, header-button,
  three-lists and build-order checks against the source.
- **Idle limit, all tabs together (12/07/2026):** activity is shared between the open tabs of the site in one browser. A tab
  in use says so to the others (at most every 15 seconds; nothing but the word "seen" travels), so `SESSION_IDLE_MINUTES`
  now means "no activity in ANY tab of the site". Before, each tab counted alone, and a tab left in the background signed out
  the tab someone was working in. Sign-out itself is unchanged: it ends every tab.

## The landing page

PLAIN ENGLISH (12/10/2026): a signed-in person who opens https://app.ehpa.dev/ sees the **ehpa Main Dashboard** (`/dashboard`,
its own section is below) - the page William opens first every day. The home page with the practice's applications is one
click away from it, and it is where signing out and signing in still happen. Until 12/10/2026 the bare address showed the home
page, and no script of the site sent the browser anywhere by itself.

- **What a signed-in person sees at the bare address.** The home page's script (`src/client.ts`, "the landing page") sends the
  browser on to `/dashboard` by itself in two situations, and in no other. One: the page starts, the browser still holds a
  session, and the address is exactly `https://app.ehpa.dev/` - no `?...` part and no `#...` part. Two: a person has just
  signed in or created an account with the form on the page, and the address has no `#...` part (a `?...` part is allowed
  here). In both it first asks the site ONE thing, `GET /api/me`, with the session token in the `Authorization` header like
  every other `/api` request, and it goes on only when the answer is 200 with the account in it - that is, when the gate has
  let this account in. It goes with `location.replace`, so the browser's Back button does not come back to a page that would
  send it forward again, and it draws nothing of the home page before it leaves (the top line of the page - "ehpa · Practice
  Applications" and the color dots - is part of the page the server sends to everybody, and shows for that moment as it always
  did while the session was read).
- **Signing in with Google always ends on the Main Dashboard** - from whatever address the button was pressed, also from one
  with a `#...` part. Google comes back to the bare address (the address it has always come back to: a link into an
  application never survived a Google sign-in, it ended on the home page), so the page then starts as in situation one. The
  sign-in service puts a one-time word on that address (`?neon_auth_session_verifier=...`); the sign-in client reads the
  session with it and takes it off the address, which is why the script looks at the address after the session was read.
  To come back to a link into an application after a Google sign-in, open the link again.
- **When it stays on the home page - everything else.** An address with a `#...` part opens what it names:
  `/#home` is the home page, `/#db/overview` and every other link into an application still work. At start-up an address
  with a `?...` part stays too. Any other answer from `/api/me` - 401, 403 (an account that is not on the list, or never
  confirmed), 500, 503, no answer at all, an answer that is not the account - leaves the home page to show what it has always
  shown for that account. And when `/api/me` has not answered within 8 seconds (the time counts from the moment the script
  asks for its token), the home page is drawn, and an answer that comes later moves nothing. One thing about staying is new
  (after the review): a home page that stays, after another tab signed out while it was still starting or waiting for that
  answer, stays signed OUT and says "Signed out in another tab." - until then a page that had drawn nothing yet did not
  hear a sign-out, came up signed in, and took away the flag of a sign-out the sign-in service had not confirmed. (When the
  answer is 200 all the same, the page goes on as in the two situations, and the Main Dashboard shows a notice of its own
  and no figure: its script finds the session gone, or the flag of that sign-out.) A sign-out that was never confirmed is
  still finished first of all, before the session is read and before `/api/me` is asked.
- **How to get to the applications.** The Main Dashboard's header ends with a button the site adds, **Applications**, after
  Refresh. It opens `/#home` in the same tab: the home page, with every application and the Sign out button. From there the
  first header button, **Main Dashboard**, opens `/dashboard` again. The button is put in by the site's script for the page
  (`src/client/dashshim.ts`), not by the page file, so the claude.ai page does not have it. It is there as soon as the page
  shows - with figures, with none, or when the database answers with an error - it wears the page's own button look in every
  layout and color scheme, and it goes away with everything else when a notice takes the page's place. A page whose header
  has no row of controls gets it at the end of the header, and a page with no header at its top: it is never silently
  missing. A link on ANOTHER page that means the applications must name `https://app.ehpa.dev/#home`: the bare address
  means the Main Dashboard for a signed-in person now (the links called "Practice Optimization suite" on the practice's
  claude.ai pages and among the Main Dashboard's own quick links are such links; they are written under `tools/db/`).
- **When the Main Dashboard cannot be shown (after the review).** The notice for a page that did not load completely keeps
  its link to `/dashboard` ("Open the Main Dashboard again") and carries a second link, **Applications**, to `/#home`. While
  a file of the page does not arrive, the bare address leads a signed-in person to that notice again and again; the second
  link is the way to the applications and to Sign out, one click away. A build without the page answers `/dashboard` with
  503 and a small page that carries the same one link (it was bare text). So `/#home` is the way in while the Main
  Dashboard is broken.
- **Why the two pages cannot hand a person back and forth.** Three things together. The Main Dashboard's script never sends the
  browser anywhere by itself: each of its notices (no session, an expired one, the idle limit, a sign-out in another tab, a
  sign-out that was never confirmed, an account that is not allowed) is a link a person follows. That link goes to
  `/?from=dashboard`, and with a `?...` part the home page does not move when it starts - so a person who comes from a notice
  always reaches the home page itself, where an account can sign out and another can sign in. (Nothing reads the words after
  the `?`; that there is a `?...` part is what counts.) And the Applications button carries a `#...` part, with which the home
  page stays whenever it starts, and after a sign-in with its form. After a sign-in with the form at `/?from=dashboard` the
  home page opens the Main Dashboard again (situation two), and the last line of the sign-in notices says so; should the
  home page have stayed (the site had a bad moment), the Main Dashboard button at its top opens the page, and the home
  page's Refresh asks for the header buttons again (a Refresh that fails leaves the buttons that are there). The notice for
  a page that did not load completely keeps its link to `/dashboard`; its second link goes to `/#home` (above).
- **Nothing is kept, and no address from outside is followed.** The rule stores nothing - no cookie, nothing in the browser's
  storage - and no token is ever part of an address. The three addresses it uses (`/dashboard`, `/#home`,
  `/?from=dashboard`) are fixed texts in the two scripts; nothing read from an address, a form or an answer decides where the
  browser goes. The Function redirects nothing: `/` answers the same page for everybody, and the site's
  Content-Security-Policy is unchanged.
- **What it costs.** One more request per landing (`GET /api/me`, one row in `ops.app_access_log`) and the moment it takes
  before the Main Dashboard starts to load. In the Main Dashboard's header the button takes 95 px (89 px and a 6 px gap).
  Measured in the test browser, pixel by pixel, with the test's figures and in the fallback fonts the site shows (other
  fonts move these edges by a few px):
  - **1000 to about 1140 px wide** (a tablet held sideways, a small laptop window): the "Updated ..." sentence beside the
    controls - when the figures were updated, and how long ago - is cut short with "..." sooner than before. Without the
    button it was whole from about 1050 px; with it, at 1024 px only "Updated 7:26 AM ET, 1..." is left of "Updated 7:26 AM
    ET, 14 min ago, by billing run", and at 1080 px the sentence stops after "14 min ago,". The whole text is in the
    sentence's tooltip - which a touch screen does not show. A longer sentence is cut on wider windows too.
  - **344 to 437 px wide** (most phones held upright) and **610 to 703 px wide**: the controls take one more row, 38 px of
    height.
  - **Layout E, 1000 px and wider:** one more row as well (32 px).
  - **997 to 999 px wide:** the header is 67 px high where it was 32 px.
  - Nothing runs off the side because of the button: from 257 px up nothing does, and narrower than that the header runs
    off the side by the same amount with the button and without it.
  If that is too much, the remedy is a shorter label on narrow windows, set by the site's script (the page file stays as it
  is) - not done here; the owner decides.
  One more thing the rule costs, because it keeps nothing: a home page that WAS drawn at the bare address (the answer of
  `/api/me` was slow, or was not a 200) starts again when the browser's Back button returns to it from another page, and is
  then sent on to the Main Dashboard - that one Back seems to do nothing. The home page as `/#home` stays where it is.
- **The tests.** `scripts/selftest.mjs` (part 9) runs the home page's real script against a stand-in document: every
  situation above, the refusals, the 8 seconds, and that the site's browser scripts send the browser somewhere in exactly
  three places (the two moves to `/dashboard`, and the reload of a kept copy). `scripts/test-maindash.mjs` does it in a real
  browser against the real Function and a stand-in sign-in service: the landing (history does not grow, nothing of the home
  page was drawn, nothing was kept in the browser for it), every address and answer that must stay, the form, the Google
  return, the Applications button in every layout and color scheme and at 360 and 320 px, and every notice's link. After
  the review both also hold: where "Continue with Google" asks to come back to (pressed at `/`, `/?from=dashboard` and at
  `#...` addresses - in the real browser the whole trip, which ends on `/dashboard`), a sign-out that was never confirmed
  coming first, a sign-out in another tab while the page waits, and the page's status line - empty when the page leaves at
  start-up, nothing after "Signing in…" when it leaves after the form. `scripts/selftest.mjs` alone holds the 8 seconds
  after the form, Refresh asking for the header buttons again (and a Refresh that fails taking none away), the sign-in
  page's list, and this section's own sentences. `scripts/test-maindash.mjs` alone holds the second link of the "did not
  load" notice at work (from the bare address to the home page's Sign out in one click, while a file of the page is kept
  from the browser; the selftest holds its fixed address in the source) and the 503 page of a build without the page.

## The ehpa Main Dashboard at `/dashboard` (add-on, 12/07/2026)

PLAIN ENGLISH: the first page of the day - the nine squares, financial health, the three work lists, credentialing and the
back-end runs - as a page of this site. It is **the same page** as the ehpa Main Dashboard on claude.ai: one file,
`tools/db/main_dashboard_page.html`. The site keeps no copy of it: `scripts/bundle-dashboard.mjs` reads that file when the site
is built and hands it to the Function (`src/maindash.ts`). So the site shows the page as it was at its last deploy: after the
page file changes, the claude.ai page is republished and this site is deployed again.

- **Where its numbers come from:** the practice's Neon Postgres - `raw.documents`, the rows with `source = 'main_dashboard'`.
  They are the same five documents the claude.ai page reads from its own database (status, series, lists, amd, cred); a
  billing run copies them to Neon with `python3 tools/db/neon_db.py load-docs --src <folder>/docs --source main_dashboard`.
  The page always shows the newest one of each. Until the first copy it says "Nothing has been reported here yet" - the
  normal empty state, not an error.
- **Who sees them:** `/dashboard` itself is public and holds only the page's layout - no figure and no claude.ai address
  (its links arrive with the documents). The figures come from `GET /api/dash`, behind the same sign-in as every other `/api`
  route, and each request is written to `ops.app_access_log`. With no session the page shows "Sign in to see the Main
  Dashboard" and a link to the home page's sign-in (`/?from=dashboard`; after signing in there the Main Dashboard opens
  again - "The landing page", above). The page has no Sign out button of its own: signing out is done on the home page, which
  the **Applications** button in the page's header opens.
  When the session ends - a sign-out there (in this tab or another), an expired sign-in, an account that is not on the
  site's list, or `SESSION_IDLE_MINUTES` without activity in any tab of the site, which signs the browser out just as it
  does on the home page - the figures are taken off the screen and one notice stands in their place. Working on the home
  page in another tab counts as activity for this page too, and the other way round. So it is not a page to leave on a wall
  display: with nobody at the browser, it signs out.
- **It changes nothing.** The add-on asks the database one question, a SELECT; it writes to no table. Nothing of the figures
  is kept in the browser (the page remembers only its own display choices there: color scheme, layout, time window).
- **The way in and back (changed 12/10/2026):** a signed-in person who opens the site's bare address lands here ("The
  landing page", above). The way to the home page is the **Applications** button the site adds at the end of the page's
  header (`/#home`, same tab); on the home page the first header button, **Main Dashboard**, opens `/dashboard` again, and
  the browser's Back button goes between the two. Besides that one button the page carries only the links its documents
  list. Before 12/10/2026 the home page was the way in, and the page had no link of the site's.
- **What the site does to the page:** it moves the page's scripts into files of the site (the site's policy refuses inline
  scripts), takes out the Google Fonts tags (the site loads nothing from other sites, so the page shows in its fallback
  fonts) and adds two scripts of its own: before the page's scripts `src/client/dashshim.ts`, which answers the page's one
  database call from `/api/dash`, and after them `src/client/dashguard.ts`. The first of the two also puts the one thing
  of the site's into what the page shows: the **Applications** button at the end of the header's row of controls
  (12/10/2026; the page file itself is unchanged). When one of the page's files does not arrive (a deploy in flight, a
  weak connection) the page says "The page did not load completely" with a link that opens it again and a second link,
  Applications, to the home page (`/#home`) - never the page's own "Open this page inside claude.ai", and never a page
  that waits for ever.
- **What the page may and may not do (the bundler's rules).** The bundler refuses a page it could not serve unchanged, and
  names the line: an inline event handler, an outside resource (also one set by a script or named in `image-set()`), a
  database call of another shape, a collection the site does not serve, an answer read in a way the site's answer does not
  offer, a script that names something of the site's as a text (its storage keys, the session's channel, the id of its
  Applications button - the same name in the page's markup or style sheet is not looked for), a `<script>` a browser and
  the bundler could read differently (a commented-out script counts: delete it), an address that is not `https://` in a
  link, and - the page is public - a claude.ai address, an e-mail address or a dollar figure written into the page. WHICH
  collections the site serves is written in one place, `COLLECTIONS` in `scripts/bundle-dashboard.mjs`: a new collection
  of the page is added there (and loaded into Neon), nowhere else.
- **Fonts.** The site ships no web fonts, so the page shows in the fallback fonts it names, which are a little wider. Where a
  block is too small the page leaves a whole line out, and with the wider fonts that happens to two footer lines that fit in
  the page's own fonts (the footer of "Pulled into AdvancedMD" on a 1440x900 screen with 30 days or All chosen, the footer of
  the cascade graph on a 1280x720 screen). The test holds every line the page leaves out against a written list
  (`LEAVES_OUT` in `scripts/maindash-fixture.mjs`), in every layout and window at both screen sizes; given the page's font
  files (`--fonts <folder>`, they are not in the repository) it also draws the page in its own fonts and names the lines
  only the fallback fonts lose. Serving the two font families from the site itself would end the difference; that is William's
  decision.
- **Build and test:** `npm run build` makes both bundles (`npm run build:dashboard` this one alone); `npm test` includes
  `scripts/test-maindash.mjs`: the bundler on the real page and on spoiled pages, the site's script, and - where Playwright's
  Chromium is installed (it is not a package of this folder; node finds it through `NODE_PATH`), otherwise it says SKIPPED -
  the real page in a real browser against the real Function on this computer, with invented numbers (the same part opens
  the home page too and holds the landing rule: when it goes on to `/dashboard`, and every case in which it must stay). `node
  scripts/test-maindash.mjs --page <another copy of the page> --shots <a folder outside the repository>` tests another copy
  and keeps screenshots; `--need-browser` turns the SKIPPED into a failure (a deploy uses it). The test's expected texts and
  its list of left-out lines follow the page: when the page's design changes what is shown, the test stops and names it.
- **Deploying it is William's decision.** Nothing here deploys by itself. When he says so: `scripts/deploy-api.sh preview`,
  look at the preview, then `scripts/deploy-api.sh prod`. The page shows figures only once the documents are in Neon (the
  `load-docs` line above). **A deploy runs the tests first** - `scripts/selftest.mjs`, `scripts/test-maindash.mjs
  --need-browser` and `scripts/test-boardview.mjs --need-browser`, after the bundles are made and before anything is uploaded
  (`npm run deploy` does the same through `npm run test:deploy`). So the deploy computer needs Playwright and its Chromium
  where node finds them - the ehpa cloud environment has both; elsewhere, once, in this folder: `npm install --no-save
  playwright && npx playwright install chromium`. Without them the deploy stops, on purpose: a page nobody has opened in a
  browser does not go out.
- **When the page is refused.** The page file is edited for the claude.ai page too. If an edit makes the bundler refuse it, or
  makes its test fail, EVERY deploy of the site stops - the home page's fixes included - until the page is repaired. The way
  out when the site must go out today is to deploy with the last page that worked:
  `git show <last good commit>:tools/db/main_dashboard_page.html > /tmp/page.html`, then
  `DASH_PAGE=/tmp/page.html scripts/deploy-api.sh prod` (the bundlers and the two tests that read the page honour
  `DASH_PAGE`).
- **When the board page changed.** The third test of a deploy holds the site's Insurance Refresh view against the board page,
  `boards/templates/tracker.html`, and against the file of the three lists. So a change to the board page's rules, to how it
  draws a card or to what a press does there stops EVERY deploy of the site until the same change is carried into the site
  (`src/boardview.ts`, `src/board.ts`, `src/client/board.ts`) - the failing line of `scripts/test-boardview.mjs` says what
  changed and where it goes. There is no switch around it, on purpose: the two pages are to show the same thing. When the
  site must go out before the change can be carried, deploy from the last commit where the test passed.
- **What it costs.** The Function grows from about 0.99 MB to 1.73 MB (`dist/function.zip` from about 250 KB to 422 KB,
  measured 12/07/2026 with `node scripts/bundle-function.mjs`). Nearly all of it is a second copy of the Neon Auth client
  inside `/dashboard/shim.js`: the page and the home page share ONE piece of session code (`src/client/session.ts`) on
  purpose, so there is one way to sign out, not two. Check the archive against Neon's Function size limit on the preview
  branch before production. And each read of `/api/dash` is one row in `ops.app_access_log` - about twelve an hour while the
  page is open and in view - so the Routines page's "App sign-ins and requests" (the newest 50) fills with them.
- **Besides the shared idle limit, two changes reach the home page**, both deliberate: its script no longer raises one policy violation per page load (the
  sign-in client's schema library is told not to try building code from text, `src/client/nojit.ts`), and a copy of the home
  page that the browser kept in its Back/Forward memory is hidden and read anew when it is put back, as the Main Dashboard's
  is (`src/client/session.ts`). (A third came on 12/10/2026: the home page sends a signed-in person on to this page - "The
  landing page", above.)

## Work on it

```bash
cd apps/ehpadb
npm ci
neon link --project-id steep-rain-79347575 --org-id org-sparkling-silence-16346164 -y --no-env-pull   # once; writes .neon (git-ignored)
npm run build               # both bundles: src/client.ts -> src/generated/client-bundle.ts (served as /app.js), and
                            # tools/db/main_dashboard_page.html -> src/generated/dashboard-bundle.ts (served as /dashboard)
npx tsc --noEmit && npm test    # scripts/selftest.mjs, scripts/test-maindash.mjs, then scripts/test-boardview.mjs
                            # (the last two also open a real browser when Playwright's Chromium is installed)
neon dev                    # local loop with DATABASE_URL and the Auth URLs injected (`npm run dev` builds first)
npm run deploy              # build both bundles, run the three tests with the browser required (npm run test:deploy), then
                            # `neon deploy` (applies neon.ts: Auth + the function) - a bare `neon deploy` skips the build
                            # and the tests and ships whatever src/generated holds
#   or, from a container with no neon CLI session: scripts/deploy-api.sh prod   (Neon API; builds and tests first; keeps the deployed environment)
neon functions get ehpadb   # the invocation_url
neon neon-auth domain add https://<that url>     # the Auth server only redirects to trusted origins
neon logs query --source function --since 1h     # the function's logs
```

After a deploy, check: `curl -s https://app.ehpa.dev/health` says ok; `/` has `data-ehpa="light"` and loads `/theme.js`;
`curl -s -o /dev/null -w '%{http_code}' https://app.ehpa.dev/api/ccm/summary` (and `/api/pdb/overview`, `/api/links`) answers
401 without a session; `/app.js` contains no `claude.ai/artifact`; signed in, `https://app.ehpa.dev/#home` shows the home page
and its five header buttons (Main Dashboard opens `/dashboard` in the same tab, each of the other four its claude.ai page in a
new tab, Insurance Refresh Board the board itself), a picked scheme survives a reload, every Practice Database view, the board
(`#db/insurance_refresh`) and the CCM notes open, and the requests appear in `ops.app_access_log`. For the Main Dashboard:
`/api/dash` answers 401 without a session; `/dashboard` opened without a session shows the sign-in notice and no figure;
signed in, it shows the squares (or "Nothing has been reported here yet" until the documents are loaded), and its requests
appear in `ops.app_access_log` as `/api/dash`. For the landing page: signed in, the bare address `https://app.ehpa.dev/` ends
on `/dashboard` (one `/api/me` in `ops.app_access_log`), and Back does not return to the home page; the last button of the
Main Dashboard's header, Applications, opens the home page (`/#home`), which stays; signed out, the link of the Main
Dashboard's notice opens the sign-in page at `/?from=dashboard`, and signing in there opens the Main Dashboard again;
"Continue with Google" pressed at `https://app.ehpa.dev/#home` ends on the Main Dashboard too, with nothing after
`/dashboard` in the address; on the Main Dashboard the quick link "Practice Optimization suite" opens the home page - it
does once the documents carry `https://app.ehpa.dev/#home` for it (written by `tools/db/main_dashboard.py`); while they
carry the bare address, the link opens the Main Dashboard itself. Should the Main Dashboard not open after a deploy ("The
page did not load completely", or "The Main Dashboard cannot be shown" with 503), `https://app.ehpa.dev/#home` is the way
in to the applications and to Sign out; the Applications link on either page leads there.

Custom domain: `neon functions domains register app.ehpa.dev --slug ehpadb --output json` prints the CNAME target; create
the CNAME (DNS only, no proxy), then `neon functions domains list` until `active`, and add `https://app.ehpa.dev` as a trusted
Auth domain. The apex `ehpa.dev` works only with a DNS provider that flattens CNAMEs at the apex.

Secrets: none in this folder. `DATABASE_URL`, `NEON_AUTH_BASE_URL` and `NEON_AUTH_JWKS_URL` are injected by Neon at runtime;
`.neon`, `.env` and `.env.local` are git-ignored.
