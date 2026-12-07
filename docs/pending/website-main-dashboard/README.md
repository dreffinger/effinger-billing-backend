# Pending: the Main Dashboard on the practice website (a safety copy)

This folder holds ONE file of finished work that is not applied anywhere yet: `site-dashboard.patch`.
No program reads it. Nothing is deployed, and nothing in the database changed because of it.

## What it is

The practice website (app.ehpa.dev) is built from the draft pull request #36 (branch `claude/ehpadb-mirror`), which is
not merged. On top of that branch, in a work folder of a cloud session on 12/7/2026, this was built and tested:

- the website's own copy of the ehpa Main Dashboard (the same page file, `tools/db/main_dashboard_page.html`, served
  behind the website's sign-in, reading the dashboard documents the scheduled runs copy into the practice database);
- the website's Insurance Refresh view brought in step with the board page as it is on this branch (the three lists,
  the charge's facility, the same-chart line), with a test that holds the website against the board page's own code;
- two faults a proof on a local database found: a sign-in check whose own database question fails now answers 500
  with a fixed sentence (it used to tell the owner "your email address has not been confirmed"), and a dashboard
  document whose time is not a text counts as having no time (its text form used to sort it first).

That work existed only in that work folder. This patch is its safety copy, kept here so that it cannot be lost when
the session's machine goes away. It is 26 files - 25 under `apps/ehpadb/` and `tools/selftest/test_ehpadb_app.py` -
as one `git diff`. Every card, name, address and number in its tests is invented.

## How to apply it

A later session does this once William has said how the website work should travel (inside this pull request, or in
the website's own pull request #36):

    git fetch origin claude/ehpadb-mirror claude/epic-planck-uiwhxr     (or main, once this pull request is merged)
    git checkout -b site-dashboard origin/claude/ehpadb-mirror          (commit 647c950d when this was written)
    git merge origin/claude/epic-planck-uiwhxr                          (merges cleanly; it brings the dashboard page, the board page and its list file)
    git apply --index docs/pending/website-main-dashboard/site-dashboard.patch

Proof that it restores the work exactly: after these four steps `git ls-tree -d $(git write-tree) apps/ehpadb` must
show the tree edd4c77d888d999cf5625aabc043890fb315460d and `git rev-parse :tools/selftest/test_ehpadb_app.py` the
file b34770cbeea1079475833326ac32eb9cf77bb49a. (The website's tests pin the text of two pages of this branch -
`tools/db/main_dashboard_page.html` and the "new" rule of `boards/templates/tracker.html`: a later change to either
moves one pinned value in `apps/ehpadb/scripts/`, and the test that fails says which.)

Then, in `apps/ehpadb`: `npm ci`, `npm run typecheck`, `npm test` (three suites: the site's self-test, the Main
Dashboard test and the board test, the last two in a real browser), and `python3 tools/selftest/test_ehpadb_app.py`.
All passed on 12/7/2026 on exactly that tree: type check clean; 326 + 386 + 50 checks; 73 checks.

## What was proven on a local database, and what a deploy still needs

On 12/7/2026 the website's real deploy bundle and the practice's own copy command ran against a throw-away local
PostgreSQL 16 that held only made-up data (no network, the live settings unset): the schema file stands up; the
dashboard read gives the newest document of each collection; the board's list query returns every card exactly
once, equal to the board page's own rules card by card; nothing but unnamed statements reaches the server (what a
pooler in transaction mode can carry); the list query uses the documents table's primary key and its cost grows
with the number of cards, not with the size of the table.

Not proven there, so to be looked at when the website is deployed (each needs William's word):

- The board view `ehpa.insurance_refresh_cards` must exist in the practice database: it comes from the website
  branch's `tools/db/neon_schema.sql`, which this branch and main do not carry yet. Without it the board page
  answers 500. (Looked, read-only, on 12/7/2026: it exists.)
- The role the website connects as must be allowed to read `raw.documents`, `ops.load_log` and the sign-in table,
  and to insert into `ops.app_access_log` and use that table's sequence. A missing right on the sequence shows
  nowhere on the page: the access trail just stays empty. After the first signed-in request, look at the trail's
  row count (`python3 tools/db/neon_db.py health --json`, the part "app").
- The first real request of the board's list on the deployed site: watch it, and roll back on a 500.

## What it does not do

- It deploys nothing. Deploying the website is a separate step and needs William's word.
- It changes no table or view: `tools/db/neon_schema.sql` is not part of it.

Remove this folder in the change that applies the patch.
