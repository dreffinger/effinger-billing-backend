#!/usr/bin/env python3
# PLAIN ENGLISH (the data step of the ehpa Main Dashboard - William, 12/2026: one private page that shows the practice at a glance. The
#   page can only read ITS OWN page database, so each scheduled billing run - the columns run every 6 hours, the nightly insurance cascade,
#   the daily Claimocity feed check, the Billing Button - calls this ONE plain command near its end. There is no new routine.)
# Decides: nothing in AdvancedMD and nothing about billing. It READS FILES (the repository clone and the run's workspace) and, when it
#   can, asks Neon read-only questions through tools/db/neon_db.py. From them it builds up to five small documents for the page:
#     status - the Claimocity feed (newest file, last ingest, last check), the four Claims Center columns after the newest run that really
#              scanned them (with the last 28 readings and up to four short lines), the back-end processes and when each last ran, the
#              quick links and the target numbers. Written on every call.
#     series - one number per Eastern day: visits pulled into AdvancedMD, visits by date of service (the hospital ones apart), the
#              nightly insurance cascade (checked, changed, dollars re-sent) and the claims AdvancedMD lists as submitted.
#     lists  - the Insurance Refresh Board's cards on William's turn in three lists (Insurance / Denials / Billing Questions) with their
#              open dollars; cards waiting on a run are only counted. A run that hands over its own board file gets the lists as the
#              board will show them once it has applied that file - the same cards its face-sheets e-mail counts. Under Insurance
#              the sub-group "Face sheet needed" holds exactly the cards that e-mail counts as face sheets. Each list names up to
#              four sub-groups: "Face sheet needed" first whenever it has a card (it never drops out behind groups with more
#              dollars), then the others, the most dollars first.
#     amd    - stand-ins for three AdvancedMD screens no program of ours can read: the claims submitted in the last 14 days, the
#              claims-efficiency grid and the financial-health tiles. Every number is made from OUR OWN records and says so.
#     cred   - the ONE next credentialing task, the two after it, five counts, and the hard cutoffs it knows (kept so that a later
#              call can carry them forward).
# Rules it uses:
#   - It never disturbs a billing run. A missing or broken input skips that SECTION and adds a fixed-text note to status.notes; the
#     command still exits 0 and prints its one report line. Only a usage error or a refused output folder exits 2. Nothing is retried.
#     All the database questions of one call share ONE time budget (30 seconds from the first; each gets 12 seconds at most): when it
#     is spent the database is left out for the rest of the call, exactly as after a failed question.
#   - The three census charts follow the Census inputs page (tools/db/practice_db_page.html) to the letter, from the same repository
#     files tools/db/practice_db.py builds that page's documents from: rows that share a chart-or-feed-message key (with the date and the
#     codes) are ONE encounter, what AdvancedMD got outranks a skip, equal rank goes to the newer batch; a bar counts status 'entered',
#     the amber part counts every status AdvancedMD did not get; the pull day is the Eastern day of the batch's time; one cascade
#     document per Eastern night, the later one wins; a night with no document is empty (null), a recorded zero is 0. When the
#     Practice Database page was sent a feed batch that main has no register for any more, a fixed note says the older days may read
#     low and summary.json names the batch.
#   - The four columns come from the newest reports/button/<stamp>.json whose summary.columns.after is filled. reports/button/latest.json
#     is NEVER read: the nightly cascade overwrites it with empty columns. A count is taken only when it IS a count: a whole number
#     the run wrote as a number, within a sane range (or the length of a list). A text is never turned into a count and a larger
#     number is left out - a chart or visit number that strayed into a count's place must never come out as one.
#     The short lines under the counts are the kinds of visits the run listed in a column BEFORE it worked that column (the engine,
#     tools/button/run_all.py, lists them from its first scan). They are shown only while they still describe the column: when they
#     add up to its count AFTER the run. A column the run cleared, or that grew, shows no line - the report does not say which
#     kinds are left, and a line must never contradict the count above it.
#   - A process is listed only when a file on main (or Neon's run log) proves when it last ran; the routine named by --routine has just
#     run, so its time is now. Named so, the columns run, the cascade and the Billing Button are ok unless (12/7/2026) the AdvancedMD
#     login lock lies in the run's workspace (.amd_login_lock: amd.py's relogin() leaves it when its one login try fails and refuses
#     to try again while it lies there - the line then reads "did not log in to AdvancedMD (login lock)") or, for the columns run and
#     the Billing Button, the run's own report says failed (own: it carries this run's stamp - for the columns run the newest such
#     report that is no press, or the newest column reading that is no press; for the Button the newest press) - on the run's own
#     call only: a later call of another routine builds the row from the files on main again.
#     A process with no proof is left out rather than guessed. The face-sheets register of the run that is
#     still running lies in its workspace (it reaches main with the run's commit): both folders are read, the newer one counts.
#   - A board card is William's when its status says so (the board's own turnOf). Its list is the one the board page's own catOf()
#     gives it (boards/templates/tracker.html - the two are kept in step): first the card's own `cat` field when it names one of the
#     lists (the page's "Add a patient" form writes it; it is only ever compared with the list names, never copied); then, in the
#     rule_order of boards/templates/irb_categories.json - as shipped: (1) face_sheet - a card the evening e-mail "current face
#     sheets needed" counts as a face sheet goes to Insurance (William 12/7/2026: the e-mail and the list "should be synced
#     together and showing the same thing"); it is the e-mail's own test, kind_of() in scripts/helpers/facesheets_needed.py,
#     written out here from the patterns the file carries (the helper is never imported): the card's `ask` says so, or the first
#     sentence of its 'need' names a face sheet, a card, a number or an authorization and does not open like a decision;
#     (2) its other asks; (3) the leading capitals of its 'need' through the file's label map; (4) a work-queue denial card id ->
#     Denials, asked last because every work-queue card carries one; and the file's default list, Billing Questions, when none
#     answers. A card the face_sheet test names is in the sub-group "Face sheet needed" whichever list it is on. When the cards
#     come from the database's copy, the database itself works out that one yes or no per card, from the same patterns
#     (fs_sql() builds the expression from the file, piece by piece): of a card's words only its ask and its leading label
#     leave the database, and neither is ever written. The two readers agree on plain text; a blank or a letter outside the
#     usual ones (an odd space, a letter with no capital form in English) may be read differently by the page, this step
#     and the database. A file whose denial_id or label_pattern the board page would read another way is refused whole
#     (id_pattern_ok() and LABEL_PATTERN below - the tool that copies the file into the page refuses the same files).
#   - The run's own hand-backs count: --board-file (the run's board_updates_<stamp>.json) is applied to the run's saved read of the
#     board IN MEMORY, with the board page's own apply rules (scripts/helpers/board_apply.py of this clone - the very call
#     facesheets_needed.py makes for the e-mail), before the cards are counted. Such lists are as of this run (as_of equals at).
#     Lists built from the database's copy are as of the newest finished copy run in the database's own load log (ops.load_log,
#     written by tools/db/neon_db.py load-docs), never earlier than the newest card: a copy run that found nothing changed is
#     still a fresh look at the board, and the card times alone would make the lists look older than they are.
#   - The next credentialing task (William's rule, 12/2026: "most dollars blocked" first, except that "a deadline inside 14 days
#     jumps ahead"). The tasks are the Credentialing Board's cards on WILLIAM's step (turn william), without the cards whose
#     dueNote starts with "Dropped" and without the tasks practices/ehpa/dashboard_skip.json names. A card's date is a real
#     deadline only when the card carries NO payment alert: run_alerts.py writes "the alert day plus 7" on every payer-alert card
#     as a day to look again, never a deadline. The first group that has a member gives the task:
#       1a  a HARD CUTOFF of the Enrollment and Contracts Calendar from today through 14 days ahead (Eastern days): an entry not
#           done, not Claude's, of kind "deadline" or whose title says LAST DAY, EXPIRES or ENDS;
#       1b  one of the practice's OWN CREDENTIALS (licenses, DEA, malpractice, Medicaid, Medicare, CAQH, OIG - OWN_CREDENTIALS
#           below) with a real date within 14 days or overdue. 1a and 1b are one list by date, a cutoff first on a tie;
#       2   a PAYER NOT PAYING: a card whose payer the live payer tracker in Neon shows as stopped or never paid, the most
#           dollars billed and unpaid 45 days or more first (the card of a payer code is read - never run - from CARD_FOR in
#           scripts/helpers/run_alerts.py; a code not listed there has the card pay-alert-<code>; when the board has no card
#           of that id, the card that carries the code in its own payment alert). Only LIVE dollars count. A card that
#           stands for several payers of which only some stopped says so ("1 of its 2 payers is not paying"). When Neon
#           cannot be asked, the cards that carry a payment alert ARE this group - run_alerts.py puts the alert on a card
#           when its payer stops and takes it off when the payer pays again - in the order of their ids, with no dollar
#           figure and ONE sentence that says the dollars could not be read; the two counts of payers not paying are then
#           empty (never 0) and a fixed note says so. An amount a card carries in its own alert is never used;
#       3   any other card overdue, the longest first;   4   a card with a date ahead, the earliest first;   5   a card with no date.
#     Only hard cutoffs and own credentials jump ahead of dollars: an overdue errand must not outrank a payer that pays nothing.
#     The two tasks after it follow in the same order. A hard cutoff whose title names a card (the card's name, as whole words)
#     is about that card: it carries the card's dollars when its payer is not paying, and the card is not listed a second time.
#     A card whose payer is not paying is also found by ONE of the names it stands for - a piece of its name between "/",
#     "(" and ")", of 4 characters or more ("Fake One / Fake Two" has two) - when that piece stands in the title as whole
#     words and in no other card's name. Only the title is compared: it is what a later call carries forward.
#     The cutoffs come from the run's own read of the calendar (--calendar). A call without one carries the cutoffs forward from
#     the newest copy of this document Neon holds while that copy's calendar read is at most 3 days old, testing each against
#     today again; after that the group is empty and a fixed note says the calendar was not read. (So the read a run hands
#     over must hold EVERY entry that is not done, not only the next two weeks: a cutoff 16 days ahead enters the 14 days
#     while the read is being carried.)
#     A card list handed over with --cred-rows is used only when it is this run's read: written within the last 6 hours and with
#     a turn on its cards (the Billing Button's list of the same name has none - every finished card would count as open). It
#     then gives each card's name, date, turn and payment alert, and the database's copy the dueNote of the same card (a
#     dueNote the list itself carries wins); otherwise the database's copy is the whole source and a fixed note says why the
#     list was not used. When the list carries no dueNote at all and the database's copy cannot be read, nothing says which
#     cards William dropped: the task is still built, and a fixed note and the printed line say it may show a dropped one.
#     A credentialing card's `need` is NEVER read: no question selects it, and a card list loses it the moment it is loaded.
#   - Month against month leaves the one-time start-up load of the feed out (the batch whose stamp is not a run stamp): it would make
#     every later month look like a collapse. The charts and the days in A/R keep it, as the Census inputs page does.
#   - No patient data in any document: counts, dollars, dates, fixed labels and sentences this code composes from numbers. Free text of
#     an Insurance Refresh Board card, a run headline or a run log is NEVER copied. THREE free texts are taken, all from the
#     credentialing side (a payer or an enrollment, not a patient), and each only after the STRICT SCRUB: a credentialing card's
#     NAME, its dueNote (the next step William wrote down for himself) and a calendar entry's TITLE. First the characters nobody
#     sees are taken out (control characters, the marks that join, hide or turn text around, half characters - visible() below), so
#     that none of them can split a number or a word the scrub looks for. Then a text is refused when it
#     looks like patient data by the Monday scorecard's own test (a Medicare or social security number, a birth or death date, a
#     member or chart number, AdvancedMD's LAST,FIRST), or holds a run of six or more digits, an e-mail address, a web address, or
#     one of the words that go with sign-in and identity details (STRICT below). For a refused name the card's id stands in, for
#     a refused title "Calendar item", for a refused next step a fixed sentence and the link to the board. A name is clipped to
#     160 characters, a next step to 200; a next step longer than 2,000 characters is not shown at all (and not scrubbed: two
#     of the scrub's tests take long on a long text), and neither is one that only says something is "not on file". A calendar
#     entry's kind is kept only when it is ONE plain small word ("deadline"); any other kind reads "other". A credentialing
#     card's `need` is never looked at: on the live board it holds names and sign-in hints.
#   - series, lists, amd and cred are written only when they differ from the newest copy Neon holds, when that copy is older than 24
#     hours, when Neon cannot be asked, or with --force-all. When in doubt it writes - with ONE exception, so that the page never goes
#     back in time: a run that has no board read of its own takes Neon's daily copy of the board, and a document built from that copy
#     does not replace a stored one built from a NEWER read (the lists by their as_of; the credentialing task while the stored one is
#     of today - a stored task that was itself built from the database's copy is as new as that copy, not as the call that built
#     it, so a later call from the same copy replaces it when it differs: a calendar read, changed payer dollars). Nor does it
#     replace lists a run built WITH its own board file until the copy shows that the board has loaded run files since (a card's
#     syncAt later than those lists) - for two days at most. The line then says "stored copy is newer" - and names a calendar
#     read that was handed over and went unkept that way (only the run that also hands over the card list should pass one).
#     A stored copy nobody can read (broken, or nested without end) is no copy: everything is written.
#   - Same inputs and the same --now give byte-identical files: one clock reading, sorted keys.
# Writes (into the WORKSPACE outbox; it REFUSES a folder inside a git checkout - the repository is public and carries no revenue totals -
#   and a folder whose docs/ leads into one through a link):
#   <out>/docs/<collection>/<run stamp>.json   one compact JSON per document it decided to write - the layout
#                                              `python3 tools/db/neon_db.py load-docs --src <out>/docs --source main_dashboard` reads
#   <out>/writes_1.json                        [{"op":"set","collection":..,"doc_id":..,"file_path":..}, ...] - the run hands this array
#                                              verbatim to ONE ArtifactData call, action "batch", url = the dashboard page
#   <out>/summary.json                         what was written, what was skipped and why, the headline numbers (stays in the outbox)
#   and EXACTLY ONE line on stdout, starting "main_dashboard:". Short diagnostics go to stderr.
# Never touches: AdvancedMD (no login), Gmail, Drive, any web host, the boards, the registers, the repository (it writes nothing into
#   a checkout - not even a cache file of the helper it loads), git. Neon is only ever READ, and only through tools/db/neon_db.py -
#   this file holds no connection logic and never sees, prints or stores a connection string, token or password.
#   It never deletes a page document either: the page database grows by about 15 small documents a day (status on every call), so
#   the documents older than about two months want clearing once a year - by hand; no run does it.
# Usage:
#   python3 tools/db/main_dashboard.py build --run <run stamp> [--routine columns|cascade|feed|button|manual] [--out <dir>]
#        [--repo <clone>] [--ws <workspace>] [--board-items <dir or file>] [--board-file <file>] [--cred-rows <file>]
#        [--calendar <dir or file>] [--no-neon | --neon-json <file>] [--now <ISO UTC>] [--force-all] [--url <dashboard page url>]
#   --run          the run's stamp, 20261207T0639Z or 2026-12-07T0639Z; it names every document (always without dashes)
#   --repo         default: the clone this file sits in        --ws   default: /home/claude/unbilled
#   --out          default: <ws>/outbox/main_dashboard/<the stamp exactly as --run gave it>/ - the way practice_db.py names its folder,
#                  so the folder a run looks for is the folder that exists (the live stamps carry dashes)
#   --board-items  the run's own read of the Insurance Refresh Board's collection "items": a folder of <card id>.json (or its items/
#                  sub-folder), or one JSON file {card id: card} / {"items": ...} / a list of cards with an id
#   --board-file   the run's own board file (outbox/board_updates_<stamp>.json), complete as it is uploaded; used only with --board-items
#   --cred-rows    the cred_board_rows.json the cascade saves in its STEP 4b (never the Billing Button's file of that name)
#   --calendar     the run's own read of the Enrollment and Contracts Calendar's collection "entries" - EVERY entry that is not
#                  done, whatever its date: a folder of <entry id>.json (or its entries/ sub-folder), or one JSON file holding a
#                  list / {entry id: entry} / {"entries": ...}; each entry has date "YYYY-MM-DD", title, kind, who, done. The
#                  read is as old as the file (its newest file) - or, when the one file says so itself, as its "read_at" (a
#                  UTC time; the file is then {"read_at": ..., "entries": ...}). A read older than 3 days is not used
#   --neon-json    a file of canned answers in place of Neon (the self-test): {"stored": [...], "claim_runs": [...], "items": [...],
#                  "cred_cards": [...], "payer_stuck": [...], "scorecard": [...]} - each value the row list neon_db.py sql would print
import argparse, ast, datetime, glob, importlib.util, json, os, re, subprocess, sys, tempfile, time

VERSION = "2026-12-07.7"
DASHBOARD_URL = "https://claude.ai/artifact/FrmDAQ4bN6VtKBJJtmCv3J"         # the ehpa Main Dashboard page (--url overrides it; --url "" = no page write on this call)
BOARD_URL = "https://claude.ai/artifact/NXKjnsha2dTyGHsiB4k6zg"    # the Insurance Refresh Board
CRED_URL = "https://claude.ai/artifact/CmAo5e3hAouWyFEqwbdo4M"     # the Credentialing Board
CALENDAR_URL = "https://claude.ai/artifact/37wkJofFcchfjnrkAcYCLG" # the Enrollment and Contracts Calendar
BUTTON_TRIGGER = "trig_01S771Si8VJ8DvcwgHMHGYB5"                    # the ehpa Billing Button (nightly/live/README.md): a report that carries it is a press
NEON_SOURCE = "main_dashboard"                                      # the slug these documents carry in Neon raw.documents
DEFAULT_WS = "/home/claude/unbilled"
# the board page's own apply rules, written out in Python - of THIS clone (the one the step itself runs from), never of --repo
BOARD_APPLY = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts", "helpers", "board_apply.py")
LINE_VISITS_MAX = 999                                               # the most visits one columns line can stand for (the largest on record is 211; the shortest chart number has 4 digits)
COLUMN_COUNT_MAX = 9999                                             # the most visits a column can hold (the largest on record is 266); a visit number has 8 digits
CRED_ROWS_MAX_AGE = datetime.timedelta(hours=6)                     # a card list older than this is not this run's read (the state bundle carries the file from run to run)
CUTOFF_DAYS = 14                                                    # William's rule: a deadline inside 14 days jumps ahead of dollars
CUTOFFS_MAX_AGE = datetime.timedelta(days=3)                        # a calendar read older than this is not trusted any more - handed over by a run or carried forward from the stored copy
CUTOFFS_KEPT = 12                                                   # the most hard cutoffs a cred document keeps for a later call to carry forward
# the practice's OWN credentials on the Credentialing Board (card ids): the only cards whose date may jump ahead of dollars
OWN_CREDENTIALS = frozenset(("we-license", "pg-license", "we-dea", "pg-dea", "grp-malpractice", "pg-malpractice", "we-medicaid", "pg-medicaid",
                             "grp-medicaid", "we-medicare", "pg-medicare", "grp-medicare", "we-caqh", "pg-caqh", "grp-oig"))
CUTOFF_TITLE_RE = re.compile(r"\b(LAST DAY|EXPIRES|ENDS)\b")        # a calendar entry that is a hard stop by its title's own words, capitals as written
NOTE_MAX = 2000                                                     # a next step (dueNote) longer than this is not shown - and not scrubbed: two of the scrub's tests take long on a long text
NAME_PIECE_MIN = 4                                                  # the shortest piece of a payer card's name ("Fake One / Fake Two") that may tie a calendar title to the card
PAYER_USD_MAX = 1e9                                                 # dollars stuck at ONE payer code above this are a broken value, not money: the row is left out
PROJECTION_HOLD = datetime.timedelta(hours=48)                      # how long lists built with a run's board file hold against the database's copy of a board that has not loaded files since
COLLECTIONS = ("status", "series", "lists", "amd", "cred")
COLS = ("charge_review", "claim_inspector", "unbilled", "exclusions")
INAMD = ("entered", "already", "voided", "unrecorded")             # what AdvancedMD got; any other status counts as not entered (the page's INAMD)
RANK = {"entered": 5, "voided": 4, "already": 3, "unrecorded": 2}   # the page's rowRank; anything else is 1
RESULTS = ("ingested", "nothing_new", "blocked", "failed")          # a feed check's result - the words practice_db.py --check-result takes
ROUTINES = ("columns", "cascade", "feed", "button", "manual")
BY = {"columns": "columns run", "cascade": "nightly cascade", "feed": "feed check", "button": "Billing Button", "manual": "manual run"}
TARGETS = {"column_max": 20, "hospital_min": 15, "hospital_max": 20, "expected_share": 0.5, "feed_stale_days": 2,
           "snapshot_amber_hours": 3, "snapshot_red_hours": 6, "efficiency_watch_days": 2}
PAGES = (
    ("ehpa Practice Database", "https://claude.ai/artifact/QrLJpUcpFv3cFRB9xHfLyk", "billing"),
    ("ehpa Billing Button", "https://claude.ai/artifact/5Eyw5K3ydS13uDHkR8JJyZ", "billing"),
    ("Insurance Refresh Board", BOARD_URL, "billing"),
    ("Outstanding Claims", "https://claude.ai/artifact/VNssV7RYwYrMrzvNwQtWwQ", "billing"),
    ("Working Denials", "https://claude.ai/artifact/HDcGSG4QQHFSwt33g8E5qo", "billing"),
    ("ehpa Weekly Scorecard", "https://claude.ai/artifact/HfjNRKjgvQTctnPP3bmQ8W", "billing"),
    ("Effinger Money Ledger", "https://claude.ai/artifact/6aYHyrozpmiCCf6GbM95EN", "billing"),
    ("Payment Worth", "https://claude.ai/artifact/3jwidJqpivRPVctE3VZA8v", "billing"),          # every payer by every code: what each pays and how often (12/10/2026)
    ("Mandatory Approvals", "https://claude.ai/artifact/HuYd2bSm2NxkFgYRqra7wR", "billing"),
    ("Current Practice Census", "https://claude.ai/artifact/EWatrc9gtCpWLtCnMF46dj", "practice"),
    ("CCM Documentation Hub", "https://claude.ai/artifact/GSd9jcvXoBmxc9NkX2mWmR", "practice"),
    ("Credentialing Board", CRED_URL, "practice"),
    ("Enrollment and Contracts Calendar", CALENDAR_URL, "practice"),
    ("Practice Optimization suite", "https://app.ehpa.dev/#home", "practice"),     # "#home": the site's bare address opens its own copy of this dashboard for a signed-in person; this link is for the applications page
    ("ehpa Home", "https://claude.ai/artifact/R6zTSimdzdGv9ZShvkG5GH", "practice"),
)
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FIN_LABELS = (("days_in_ar", "Days in A/R"), ("total_ar", "Total A/R"), ("unbilled", "Unbilled"), ("excluded", "Excluded"),
              ("encounters", "Encounters"), ("charges", "Charges"), ("payments", "Payments"), ("adjustments", "Adjustments"))
LABEL_PATTERN = r"^\s*([A-Z][A-Z0-9 '&/-]*?)\s*[(:]"                # a card's leading label: the capitals its 'need' starts with, up to the first ( or : - the category file must carry this very text (the board page reads a label with the file's)
LABEL_MAX = 300                                                     # ... looked for in the first 300 characters of 'need' only, as the board page does: no label is that long, and one capital before a long run of blanks would take minutes
RULE_ORDER = ("face_sheet", "by_ask", "by_label", "denial_id")      # the four questions of the list rule, in the order BOTH sides fall back to (this file and the board page) when irb_categories.json carries no usable rule_order of its own
LIST_NAME_RE = re.compile(r"^[a-z][a-z0-9_-]*$")                    # a list's name as the board page takes it (it is a tab link): plain lower case from its first character to its last, and never 'all' - the page's own tab
CAT_MAX = 40                                                        # a card's own `cat` longer than this (blanks around it aside) names no list: it is not kept, and the database hands over one character more at most
# a columns line's reason (AdvancedMD's or the clearinghouse's own words) -> a fixed plain phrase; the first match wins, the words themselves are never copied
KINDS = tuple((re.compile(rx), text) for rx, text in (
    (r"insurance order is missing", "insurance order missing on the visit"),
    (r"charges? .{0,40}have errors|charges with errors", "charge errors on the visit"),
    (r"unresolved claim inspector", "unresolved Claim Inspector errors"),
    (r"prior payo[re]", "waiting for the prior payer's payment"),
    (r"missing npi", "facility NPI missing"),
    (r"outside insurance coverage|coverage effective date", "service date outside the coverage dates"),
    (r"payment reason codes", "payment reason codes missing or out of balance"),
    (r"msp code", "Medicare secondary payer code missing"),
    (r"subscriber (member )?id", "subscriber ID rejected"),
    (r"subscriber sex|subscriber .{0,20}invalid", "subscriber details invalid"),
    (r"bill insurance", "charge set not to bill insurance"),
    (r"missing data", "missing data or diagnosis"),
    (r"advisory", "advisory only"),
    (r"future (dos|date)", "date of service in the future"),
    (r"invalid payer id|cpid", "payer ID rejected by the clearinghouse"),
    (r"unprcessble|unprocessable", "returned as unprocessable"),
    (r"missing payer city", "payer address incomplete"),
    (r"doc control num", "claim control number missing"),
    (r"original ref", "original claim number missing"),
    (r"inval(id)? info", "rejected for invalid information"),
    (r"acceptance into adjudication", "accepted, waiting to clear"),
    (r"resp seq", "payer order code invalid")))
KIND_NONE, KIND_OTHER = "reason not recorded", "other"
# the fixed notes of status.notes - a note is chosen by the code, never built from an error's own words. William reads them on the
# page: every one is in a physician-owner's words (no word of ours for a file, a branch or a database part)
NOTES = {
    "feed": "The Claimocity feed box is incomplete: our records of the feed could not be read.",
    "columns": "The four column counts are missing: no run report with a column reading could be read.",
    "processes": "Some back-end processes are left out: their records could not be read.",
    "series_feed": "The census charts are empty: our records of the feed could not be read.",
    "series_cascade": "The nightly insurance cascade chart is empty: our records of the cascade could not be read.",
    "series": "The daily charts were not rebuilt this time.",
    "feed_gap": "The census charts may read low on a few older days: one day's feed file is missing from our records.",
    "feed_gap_many": "The census charts may read low on some older days: more than one day's feed file is missing from our records.",
    "neon_off": "Our database could not be reached: claims submitted and the dollars stuck at payers are left out.",
    "neon_slow": "Our database answered too slowly and was left out this time, along with the numbers only it holds.",
    "neon_unused": "Our database was not asked this time: claims submitted and the dollars stuck at payers are left out.",
    "lists_none": "The three board lists were not rebuilt: no fresh copy of the board was on hand.",
    "lists_read": "The copy of the board this run brought held no card that could be read and was not used.",
    "lists_short": "The copy of the board this run brought was shorter than the last full one and was not used.",
    "lists_file": "The three board lists do not yet count what this run sent back to the board: its update file could not be applied.",
    "lists_map": "The three board lists were not rebuilt: the file that says which list a card belongs to could not be read.",
    "lists": "The three board lists were not rebuilt this time.",
    "amd": "The claims submitted, claims efficiency and financial health boxes were not rebuilt this time.",
    "amd_part": "Some of the claims submitted, claims efficiency and financial health boxes are empty: the records they are made from could not be read.",
    "cred_none": "The credentialing task was not rebuilt: no card list was on hand.",
    "cred_rows_read": "The credentialing card list this run brought held no card that could be read and was not used.",
    "cred_rows_turn": "The credentialing card list this run brought does not say whose turn each card is and was not used.",
    "cred_rows_old": "The credentialing card list this run brought was written more than 6 hours ago and was not used.",
    "cred_skip": "The credentialing task was not rebuilt: the list of tasks never to pick could not be read.",
    "cred_payers": "The credentialing task shows no dollars for the payers that are not paying: the dollars stuck with them could not be read.",
    "cred_payer_row": "A payer that is not paying may be missing from the credentialing task: the dollars stuck with it could not be read.",
    "cred_dropped": "The credentialing task may show a task you dropped: the next-step notes could not be read.",
    "cred_map": "A payer that is not paying may be missing from the credentialing task: the list that says which card belongs to which payer could not be read.",
    "cred_calendar": "The credentialing task may miss a hard cutoff: the Enrollment and Contracts Calendar was not read.",
    "cred_calendar_read": "The calendar entries this run brought held none that could be read and were not used.",
    "cred_calendar_old": "The calendar entries this run brought were read more than 3 days ago and were not used.",
    "cred": "The credentialing task was not rebuilt this time.",
    "unsafe": "One box was held back: a text in it looked like patient data.",
}
# the fixed remarks of the printed line: an input a run handed over that was NOT used (the digest must be able to tell)
REMARKS = {
    "read_none": "board read not used (no card could be read)",
    "read_short": "board read not used (shorter than the last full read)",
    "file": "board file not applied",
    "cred_none": "card list not used (no card could be read)",
    "cred_turn": "card list not used (no turn on its cards)",
    "cred_old": "card list not used (older than 6 hours)",
    "calendar_none": "calendar read not used (no entry could be read)",
    "calendar_old": "calendar read not used (older than 3 days)",
    "calendar_newer": "calendar read not kept (stored copy is newer)",
    "cred_notes": "card list used without its next-step notes (a dropped task may show)",
}
NOTE_SUBS = "Claims and dollars AdvancedMD sent in each nightly batch, by the date its Claims Submission Historical tab shows for the batch; a night whose batch sent nothing shows 0, and a day with no record at all is left empty."
NOTE_EFF = "Average days for the visits entered in AdvancedMD in each month, from the Claimocity feed: service to feed file, service to entered, feed file to entered; the billed columns are not in our records and the one-time start-up load is left out."
NOTE_FIN = "Made from our own records, not read from AdvancedMD's tiles: the open insurance balance the runs record, the two column counts, feed visits entered and their fees (without the one-time start-up load), payments the runs posted; adjustments are not recorded."
NEXT_STEP_BOARD = "Open this card on the Credentialing Board: its next step is written there."
NEXT_STEP_PAYER = "This payer stopped paying or never paid: check enrollment and network status, where its ERA and EFT go, and the unpaid claims. Details are on its card."
NEXT_STEP_CALENDAR = "Open the Enrollment and Contracts Calendar for the steps."
WHY_PAYER_UNREAD = "Not paying; the dollars stuck could not be read this time."     # the ONE sentence of a payer-alert card when the live payer tracker could not be asked

# ---- the Monday scorecard's test for card text that looks like patient data (scripts/helpers/weekly_scorecard.py - the self-test proves the two agree)
VOCAB = {"NPI", "CAQH", "PECOS", "DEA", "OIG", "LEIE", "CMS", "NPPES", "PTAN", "EFT", "ERA", "MD", "DO", "ARNP", "APRN", "PA", "LLC", "FL",
         "AHCA", "MMA", "LTC", "CME", "BCBS", "UHC", "AARP", "HMO", "PPO", "FAX", "URL", "ID", "TBD"}
PATIENT_LIKE = [
    re.compile(r"\b[1-9][AC-HJKMNP-RT-Y][AC-HJKMNP-RT-Y0-9]\d[AC-HJKMNP-RT-Y][AC-HJKMNP-RT-Y0-9]\d[AC-HJKMNP-RT-Y]{2}\d{2}\b"),   # a Medicare number
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),                                                                       # a social security number
    re.compile(r"(?i)\b(dob|dod|born|birth\w*|death|deceased|died)\b\W{0,14}\d{1,4}[/-]\d{1,2}"),                 # a birth or death date
    re.compile(r"(?i)\b(member|subscriber|mrn|mbi|hicn|chart|patient|pat)\s*(?:id|#|no\.?|number)?\s*[:#]?\s*[A-Z]{0,3}\d{5,}"),   # a member / chart number
]
LASTFIRST = re.compile(r"\b([A-Z][A-Z'\-]{1,}),\s?([A-Z][A-Za-z'\-]{1,})\b")      # AdvancedMD's LAST,FIRST (a provider's own words are mixed case)
# ---- the STRICT scrub, on top of that test: the only free texts a document takes are a credentialing card's name and dueNote and a
# calendar entry's title, and William's cards carry sign-in hints and identity numbers next to the next step. Any of these refuses
# the whole text (the sign-in words are written in pieces: this file never holds them whole)
STRICT = (
    re.compile(r"\d{6,}"),                                                                                       # a run of six or more digits
    re.compile(r"\b\d{3}[ .\-]\d{2}[ .\-]\d{4}\b"),                                                               # a social security number written with blanks or dots
    re.compile(r"\S@\S"),                                                                                         # an e-mail address
    # a web address: with a scheme of any kind or www, by a common ending, any name.ending/ that goes on with a path, a dotted
    # name of three or more parts, or four numbers with dots between them
    re.compile(r"(?i)\b(?:https?:|[a-z][a-z0-9+.-]*://|www\.)|\b[a-z0-9-]+\.(?:com|org|net|gov|edu|io|info|biz|us|co|ai|app|dev|me|health)\b|\b[a-z0-9-]+\.[a-z]{2,}/"
               r"|\b[a-z0-9-]+(?:\.[a-z0-9-]+)+\.[a-z]{2,}\b|\b\d{1,3}(?:\.\d{1,3}){3}\b"),
    # sign-in and identity words: written in two, in one, or joined by a hyphen or an underscore, in the plural, and in their short
    # forms; "log in" only where a value follows it ("Log in to the portal" is a next step, "log in: ..." is a sign-in detail)
    re.compile(r"(?i)\bpass[ _-]?(?:word|code|phrase)|\b(?:pwd?|p/w|otp|2fa|mfa)\b|\bpins?\b|\bpin\d|\bsecurity[ _-]?(?:code|answer|question)|\b(?:access|verification)[ _-]?code"
               r"|\buser[ _-]?(?:name|id)s?\b|\blog[ _-]?in\s*[:=]|\bone[ _-]?time\b|\bssns?\b|\bdob\b|\bmbi\b|\bmember[ _-]?ids?\b|\btax[ _-]?ids?\b"),
)
# marks that take no room on a line and that isprintable() lets through: variation selectors, the joiner of combining marks
ZERO_WIDTH_RE = re.compile("[\u034f\u180b-\u180f\ufe00-\ufe0f\U000e0100-\U000e01ef]")

UTC = datetime.timezone.utc
DAY = datetime.timedelta(days=1)
DAY_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")               # a day as it is written: ten characters, nothing after them
STAMP_RE = re.compile(r"\d{8}T\d{4}Z")
TIME_RE = re.compile(r"^\s*(\d{4})-?(\d{2})-?(\d{2})(?:[T ](\d{2}):?(\d{2})(?::?(\d{2})(?:\.\d+)?)?)?\s*(Z|UTC|[+-]\d{2}(?::?\d{2})?)?")
LABEL_RE = re.compile(LABEL_PATTERN)
try:                                                                # the time zone database; without it the US rule below
    from zoneinfo import ZoneInfo
    NEW_YORK = ZoneInfo("America/New_York")
except Exception:
    NEW_YORK = None


class Usage(Exception): pass


class Refused(Exception): pass


# ---- small readers ---------------------------------------------------------------------------------------------------------------------
def diag(msg): print("main_dashboard: %s" % msg, file=sys.stderr)


def load(path):
    """the JSON in a file, or None when it is missing or broken (a broken input never stops the step); a byte-order mark some
    programs put in front of a file is no part of it"""
    try:
        with open(path, encoding="utf-8-sig") as fh: return json.load(fh)
    except Exception: return None


def num(x):
    """a real number from a JSON value or a database text; None when it is not one (a whole number of hundreds of digits is not one:
    no sum can hold it)"""
    if isinstance(x, bool) or x is None: return None
    if not isinstance(x, (int, float)):
        try: x = float(str(x).strip().replace(",", ""))
        except ValueError: return None
    if isinstance(x, int) and not -1e300 < x < 1e300: return None
    return x if x == x and abs(x) != float("inf") else None


def whole(x):
    v = num(x); return None if v is None else int(round(v))


def count_of(x, most):
    """a COUNT a run wrote: a whole number from 0 to `most`, written as a number; None for anything else. A text is NEVER turned into a
    count and a larger number is not one - a chart or visit number that strayed into a count's place must not come out as a count."""
    if isinstance(x, bool) or not isinstance(x, (int, float)): return None
    if isinstance(x, float):
        if x != x or abs(x) == float("inf") or x != int(x): return None
        x = int(x)
    return x if 0 <= x <= most else None


def dollars(x):
    v = num(x); return None if v is None else round(float(v), 2)


def read_time(s):
    """(UTC time, a clock time was written, a zone was written) of an ISO time, a database timestamp, 'YYYY-MM-DD HH:MM UTC', a run stamp
    with or without dashes, a bare date, or a count of milliseconds; None when it cannot be read. A time with no zone is read as UTC.
    A year outside 1990-2200 is a broken value, not a time (and every sum with it would run off the calendar)."""
    if isinstance(s, bool) or s is None: return None
    if isinstance(s, (int, float)):
        try:
            secs = s / 1000.0 if abs(s) > 1e11 else float(s)
            if not 1e9 <= secs < 7.2e9: return None
            return datetime.datetime.fromtimestamp(int(secs), UTC), True, True
        except (OverflowError, OSError, ValueError): return None
    m = TIME_RE.match(str(s))
    if not m: return None
    y, mo, d, hh, mi, ss, zone = m.groups()
    if not 1990 <= int(y) <= 2200: return None
    try: t = datetime.datetime(int(y), int(mo), int(d), int(hh or 0), int(mi or 0), int(ss or 0), tzinfo=UTC)
    except ValueError: return None
    if zone and zone[0] in "+-":
        digits = re.sub(r"\D", "", zone); off = datetime.timedelta(hours=int(digits[:2]), minutes=int(digits[2:4] or 0))
        t = t - off if zone[0] == "+" else t + off
    return t, hh is not None, bool(zone)


def parse_time(s):
    r = read_time(s); return r[0] if r else None


def iso(t): return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ") if t else None


def norm_stamp(s):
    """the run stamp in a text, without dashes: 2026-12-07T0639Z-engine -> 20261207T0639Z ('' when there is none)"""
    m = STAMP_RE.search(re.sub(r"[^0-9TZ]", "", str(s or ""))); return m.group(0) if m else ""


def _sunday(year, month, n):
    first = datetime.datetime(year, month, 1, tzinfo=UTC)
    return first + datetime.timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))


def eastern_rule(t):
    """Eastern wall time by the US rule: daylight time from the 2nd Sunday of March 07:00Z to the 1st Sunday of November 06:00Z"""
    edt = _sunday(t.year, 3, 2) + datetime.timedelta(hours=7) <= t < _sunday(t.year, 11, 1) + datetime.timedelta(hours=6)
    return (t - datetime.timedelta(hours=4 if edt else 5)).replace(tzinfo=None)


def eastern(t):
    if NEW_YORK is not None:
        try: return t.astimezone(NEW_YORK).replace(tzinfo=None)
        except Exception: pass
    try: return eastern_rule(t)
    except (OverflowError, ValueError): return t.replace(tzinfo=None)   # a time at the very edge of the calendar: as written, never an error


def et_day(t): return eastern(t).strftime("%Y-%m-%d")


def page_day(s):
    """the Eastern day the Census inputs page gives a time text (its etDate): a bare date is midnight UTC - the evening before in
    Florida; a time with no zone is the viewer's own clock, the day as written; a time with a zone is converted; None when unreadable"""
    r = read_time(s)
    if not r: return None
    t, clock, zone = r
    return t.strftime("%Y-%m-%d") if clock and not zone else et_day(t)


def as_date(s):
    try: return datetime.date(int(s[:4]), int(s[5:7]), int(s[8:10])) if isinstance(s, str) and DAY_RE.match(s) else None
    except ValueError: return None


def days_between(a, b):
    out, d = [], a
    while d <= b: out.append(d.isoformat()); d += DAY
    return out


def us_day(d): return "%d/%d/%d" % (d.month, d.day, d.year)


def short_day(d): return "%02d/%02d" % (d.month, d.day)


def count(n): return "?" if n is None else format(int(n), ",")


def money(x): return "$%s" % format(int(round(x)), ",")


def plural(n, one, many=None): return "%s %s" % (count(n), one if n == 1 else (many or one + "s"))


def patient_like(s):
    """True when a text looks like it holds patient data - it is then withheld (the Monday scorecard's test)"""
    s = str(s or "")
    if any(rx.search(s) for rx in PATIENT_LIKE): return True
    return any(a not in VOCAB for a, _b in LASTFIRST.findall(s))


def clip(s, limit=160):
    """a text on one line, at most `limit` characters: a longer one is cut at a word and ends with three dots"""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    if len(s) <= limit: return s
    cut = s[:limit - 3]; word = cut.rsplit(" ", 1)[0]
    return (word if len(word) >= limit * 0.6 else cut).rstrip(" ,;:-") + "..."


def visible(s):
    """a free text as a person sees it, for the scrub to look at: without the characters that show nothing - control characters,
    the marks that join, hide or turn text around, the halves of a broken character, a mark that takes no room - so that none of
    them can split a number or a word the scrub looks for (or reach a document); every kind of blank stays, as a blank"""
    return ZERO_WIDTH_RE.sub("", "".join(ch for ch in s if ch.isprintable() or ch.isspace()))


def strict_unsafe(s):
    """True when a free text from a credentialing card or a calendar entry must not be shown: it looks like patient data, or holds a
    run of six or more digits, an e-mail or web address, or a sign-in / identity word (the strict scrub). Two of its tests take
    long on a long text: every caller hands over a text of bounded length (a name or a title of 500 characters, a next step of
    NOTE_MAX, an id of 80)."""
    s = str(s or ""); return patient_like(s) or any(rx.search(s) for rx in STRICT)


def clip_words(s, limit=200):
    """a text on one line, at most `limit` characters: a longer one is cut at the end of a word and ends with the one-character dots"""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    if len(s) <= limit: return s
    cut = s[:limit - 1]; word = cut if s[limit - 1] == " " or " " not in cut else cut.rsplit(" ", 1)[0]
    return word.rstrip(" ,;:-") + "…"


def unsafe_text(x):
    """True when any text inside a document looks like patient data - the last look before a document is written"""
    if isinstance(x, str): return patient_like(x)
    if isinstance(x, dict): return any(unsafe_text(v) for v in x.values())
    if isinstance(x, (list, tuple)): return any(unsafe_text(v) for v in x)
    return False


def inside_checkout(path):
    p = os.path.abspath(path)
    while True:
        if os.path.lexists(os.path.join(p, ".git")): return True
        up = os.path.dirname(p)
        if up == p: return False
        p = up


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".part_")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh: fh.write(text)
        os.chmod(tmp, 0o644)                                        # readable like every other outbox file (a temporary file starts private)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)


def compact(obj): return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


# ---- Neon, read only, through tools/db/neon_db.py --------------------------------------------------------------------------------------
SQL = {
    # the newest stored document of each collection, as the website picks it (apps/ehpadb/src/maindash.ts): by its own time, a text;
    # (12/7/2026) a time that is not a text - a number, a list: a hand edit, this helper writes a text - counts as no time and comes last
    "stored": "select distinct on (collection) collection, body::text from raw.documents where source = 'main_dashboard' "
              "and collection in ('series','lists','amd','cred') "
              "order by collection, (case when jsonb_typeof(body->'at') = 'string' then body->>'at' end) desc nulls last, doc_id desc",
    # (12/11/2026, William: AdvancedMD sends a batch every night "so it should have one evey day even if zero amount"; 12/12/2026 "yes")
    # the claims sent, by night: each nightly batch request of Claims Submission > Historical (amd.claim_requests, STEP 5a2) counts on
    # the date AdvancedMD shows for it, with its claims and dollars - 0 for a night that sent nothing, whatever its status text says
    # ("Processing Complete"). The claim runs of the Run Alerts tab (amd.claim_runs, STEP 5a) count only for days before the first
    # batch request on record and the day before it, since Run Alerts dates a batch's run the evening before. The first %s bounds the
    # nightly batches, the second the claim runs.
    "claim_runs": "select d::text, sum(n), sum(s), sum(a), max(ls)::text from (select requested_at::date d, count(*) n, "
                  "coalesce(sum(claims), 0) s, coalesce(sum(amount), 0) a, max(last_seen) ls from amd.claim_requests "
                  "where requested_at >= '%s'::date group by 1 union all select run_at::date, count(*), coalesce(sum(sent), 0), "
                  "coalesce(sum(amount), 0), max(last_seen) from amd.claim_runs where run_at >= '%s'::date and run_at::date < "
                  "coalesce((select min(requested_at)::date - 1 from amd.claim_requests), 'infinity'::date) group by 1) t "
                  "group by d order by d",
    # only what the list rule needs leaves the database: the id, the status, the ask, the amount, the leading label, the card's own list
    # name (cat - a short text, compared with the list names and never copied), ONE yes or no - does the evening e-mail count the
    # card as a face sheet (fs: the expression fs_sql() builds from the category file goes where the %s stands; the database works
    # it out from the card's words and hands over only the answer) - and the times; never a name. The second column is when the
    # copy was last brought up to date: the newest finished copy run in the load log, never earlier than the newest card
    "items": "select coalesce(json_agg(json_build_object('id', doc_id, 'status', body->>'status', 'ask', body->>'ask', 'amount', body->'amount', "
             "'cat', case when jsonb_typeof(body->'cat') = 'string' then left(regexp_replace(body->>'cat', '^\\s+|\\s+$', '', 'g'), 41) end, "
             "'label', substring(body->>'need' from '^\\s*[A-Z][A-Z0-9 ''&/-]*\\s*[(:]'), 'fs', %s, 'stateAt', body->>'stateAt', 'updated', body->>'updated', "
             "'syncAt', body->>'syncAt', 'created', body->>'created', 'w', (select max(n->>'at') from jsonb_array_elements(case when "
             "jsonb_typeof(body->'notes') = 'array' then body->'notes' else '[]'::jsonb end) n where n->>'who' = 'William')))::text, '[]'), "
             "greatest(max(loaded_at), (select max(at) from ops.load_log where source = 'insurance_refresh_board' and command = "
             "'load-docs insurance_refresh_board'))::text, count(*) from raw.documents where source = 'insurance_refresh_board' "
             "and collection = 'items' and (body->>'status') is distinct from 'done'",
    # the credentialing cards as the database's copy of the board holds them: id, name, the next step William wrote down (dueNote),
    # whose step, the date, the payer codes of a payment alert (the codes only) and when the copy was last brought up to date -
    # NEVER the card's `need`, and never the whole card
    "cred_cards": "select doc_id, body->>'name', body->>'dueNote', body->>'turn', body->>'due', (select json_agg(k) from jsonb_object_keys(case when "
                  "jsonb_typeof(body->'payment_alert') = 'object' then body->'payment_alert' else '{}'::jsonb end) k)::text, "
                  "greatest(loaded_at, (select max(at) from ops.load_log where source = 'credentialing_board' and command = "
                  "'load-docs credentialing_board'))::text from raw.documents where source = 'credentialing_board' and collection = 'cred'",
    # the live payer tracker: what is billed and unpaid 45+ days at each payer that stopped or never paid, in how many claim runs,
    # since when, and when the payer last paid
    "payer_stuck": "select carrier_code, coalesce(unpaid_due_billed, 0)::text, status, coalesce(runs_unpaid_due, 0)::text, oldest_unpaid_due::text, "
                   "last_paid::text from amd.payer_tracker where status in ('WARNING', 'NEVER PAID')",
    "scorecard": "select stamp, finished_at::text, status, summary->>'period_from', summary->>'period_to' from ops.routine_runs "
                 "where routine = 'scorecard' order by finished_at desc nulls last limit 1",
}


class Neon:
    """read-only questions, one statement each. mode 'tool' runs neon_db.py (which alone knows how to connect); 'file' answers from a
    canned file; 'off' answers nothing. ONE failed question turns the database off for the rest of the call - nothing is retried.
    All the questions of a call share ONE time budget, counted from the first: each request of a question gets QUESTION_S at most and
    never more than what is left (the tool may make two - its probe and the statement - so the tool itself is stopped after twice that,
    or when the budget ends, whichever is sooner); with less than MIN_LEFT_S left no question is started and the database is off for
    the rest of the call, as after a failure. So the database can hold a run for BUDGET_S at most, however many questions there are
    and however slowly each one answers."""
    TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "neon_db.py")
    BUDGET_S, QUESTION_S, MIN_LEFT_S = 30.0, 12.0, 1.0

    def __init__(self, mode, repo, ws, canned=None):
        self.mode, self.repo, self.ws, self.canned = mode, repo, ws, canned
        self.on = mode != "off"; self.failed = False; self.slow = False; self.reads = {}; self.deadline = None

    def ask(self, name, *params):
        if not self.on: self.reads.setdefault(name, "not asked"); return None
        try:
            if self.mode == "file":
                rows = self.canned.get(name, [])
            else:
                clock = time.monotonic()                            # a stopwatch only: it bounds the wait and never reaches a document
                if self.deadline is None: self.deadline = clock + self.BUDGET_S
                left = self.deadline - clock
                if left < self.MIN_LEFT_S:
                    self.on = False; self.failed = True; self.slow = True; self.reads[name] = "no time left"
                    diag("the database's time budget is spent before question '%s' - the database is left out for the rest of this call" % name)
                    return None
                per = min(self.QUESTION_S, left)
                env = dict(os.environ); env["NEON_CONNECT_TIMEOUT"] = str(max(1, int(min(5, per)))); env["NEON_HTTP_TIMEOUT"] = str(max(1, int(per)))
                p = subprocess.run([sys.executable, self.TOOL, "sql", SQL[name] % params if params else SQL[name], "--repo", self.repo, "--ws", self.ws],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=min(2 * per + 1.0, left), env=env)
                if p.returncode != 0: raise ValueError("exit")
                lines = [ln for ln in p.stdout.decode("utf-8", "replace").splitlines() if ln.strip().startswith("[")]
                rows = json.loads(lines[-1])
            if not isinstance(rows, list) or not all(isinstance(r, list) for r in rows): raise ValueError("shape")
        except Exception as e:                                     # never the tool's own words: they are not ours to print
            self.on = False; self.failed = True; self.reads[name] = "failed"
            if isinstance(e, subprocess.TimeoutExpired): self.slow = True     # stopped by the clock: slow, not unreachable
            diag("database question '%s' failed (%s) - the database is left out for the rest of this call" % (name, type(e).__name__))
            return None
        self.reads[name] = "ok"
        return rows

    def state(self): return "off" if self.mode == "off" else ("slow" if self.slow else ("failed" if self.failed else "on"))


# ---- the Claimocity feed: batches, one row per encounter, the days ---------------------------------------------------------------------
def read_batches(repo):
    """every feed batch register on hand, as the Census inputs page receives them: the stamp is the file's own, the time is at, else built"""
    reg = os.path.join(repo, "practices", "ehpa", "registers"); out, bad = [], 0
    for p in sorted(glob.glob(os.path.join(glob.escape(reg), "feed_recon_*.json"))):
        j = load(p)
        if not isinstance(j, dict) or not isinstance(j.get("rows"), list): bad += 1; continue
        out.append({"stamp": os.path.basename(p)[len("feed_recon_"):-len(".json")], "bat": j.get("at") or j.get("built"),
                    "rows": [r for r in j["rows"] if isinstance(r, dict)], "counts": j.get("counts") if isinstance(j.get("counts"), dict) else {}})
    return out, bad


def js_text(x):
    """a value as the page's JavaScript writes it into a row key"""
    if isinstance(x, bool): return "true" if x else "false"
    if isinstance(x, float) and x == int(x): return str(int(x))
    return str(x)


def row_keys(r):
    c = r.get("c"); t = "|" + js_text(r.get("d") or "") + "|" + ("+".join(sorted(js_text(x) for x in c)) if isinstance(c, list) else "")
    return [k + js_text(r[f]) + t for k, f in (("p:", "p"), ("f:", "f")) if r.get(f)]


def row_rank(r):
    s = r.get("s"); return RANK.get(s, 1) if isinstance(s, str) else 1


def encounters(batches):
    """one row per encounter - the page's allRows(): rows that share a chart key or a feed-message key (each with the date and the
    codes) are one encounter; what AdvancedMD got outranks a skip; equal rank goes to the newer batch stamp, else to the first row"""
    raw = []
    for b in batches:
        for r in b["rows"]:
            m = {"stamp": b["stamp"], "bat": b["bat"]}; m.update(r); raw.append(m)
    up = list(range(len(raw)))

    def find(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    first = {}
    for i, r in enumerate(raw):
        for k in row_keys(r):
            if k not in first: first[k] = i
            else:
                a, b = find(i), find(first[k])
                if a != b: up[a] = b
    best = {}
    for i, r in enumerate(raw):
        g = find(i); cur = best.get(g)
        if cur is None or row_rank(r) > row_rank(raw[cur]) or (row_rank(r) == row_rank(raw[cur]) and str(r.get("stamp")) > str(raw[cur].get("stamp"))):
            best[g] = i
    return [r for i, r in enumerate(raw) if best[find(i)] == i]


def pull_day(r, today):
    """the Eastern day a row's batch was pulled into AdvancedMD - the page's pulledDay(): the batch's time, else its stamp, else an MMDD stamp"""
    if r.get("bat"): return page_day(r["bat"])
    st = str(r.get("stamp") or "")
    m = re.match(r"^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})Z", st)
    if m: return page_day("%s-%s-%sT%s:%s:00Z" % m.groups())
    m = re.match(r"^(\d{2})(\d{2})$", st)
    return "%s-%s-%s" % (today[:4], m.group(1), m.group(2)) if m else None


def feed_days(rows, today):
    """per day: pulled / pulled_not by pull day, dos / dos_not by date of service, dos_hosp = entered visits whose place of service is 21"""
    out = {k: {} for k in ("pulled", "pulled_not", "dos", "dos_not", "dos_hosp")}

    def bump(k, day): out[k][day] = out[k].get(day, 0) + 1
    for r in rows:
        s = r.get("s"); entered = s == "entered"
        if not entered and s in INAMD: continue
        pd = pull_day(r, today); d = r.get("d")
        if pd: bump("pulled" if entered else "pulled_not", pd)
        if isinstance(d, str) and d:
            bump("dos" if entered else "dos_not", d)
            if entered and str(r.get("pos") or "").strip() == "21": bump("dos_hosp", d)
    return out


# ---- the nightly cascade ---------------------------------------------------------------------------------------------------------------
def read_cascade(repo):
    folder = os.path.join(repo, "practices", "ehpa", "registers", "cascade_runs"); out = []
    for p in sorted(glob.glob(os.path.join(glob.escape(folder), "20*.json"))):
        j = load(p)
        if isinstance(j, dict): out.append((os.path.basename(p)[:-len(".json")], j))
    return out


def cascade_nights(docs):
    """one document per Eastern night, as the page: the night is the document's date, else the Eastern day of its time; the later time wins"""
    by = {}
    for _stem, r in docs:
        at = r.get("at")
        if not at: continue
        k = r.get("date") or page_day(at)
        if not as_date(k): continue
        if k not in by or str(at) > str(by[k].get("at") or ""): by[k] = r
    return by


# ---- the run reports and the four columns ----------------------------------------------------------------------------------------------
def read_reports(repo):
    """every run report on hand (reports/button/<stamp>*.json), oldest first by the time the run ended. Files without a run stamp in
    their name - latest.json, outstanding_latest.json and the like - are not run reports and are never read here."""
    folder = os.path.join(repo, "reports", "button"); out = []
    for p in glob.glob(os.path.join(glob.escape(folder), "*.json")):
        name = os.path.basename(p)
        if not norm_stamp(name): continue
        j = load(p)
        if not isinstance(j, dict): continue
        t = parse_time(j.get("ended")) or parse_time(j.get("started")) or parse_time(norm_stamp(name))
        if not t: continue
        sm = j.get("summary") if isinstance(j.get("summary"), dict) else {}
        steps = [s for s in j["steps"] if isinstance(s, dict)] if isinstance(j.get("steps"), list) else []
        out.append({"t": t, "name": name, "stamp": norm_stamp(j.get("stamp")) or norm_stamp(name), "key": re.sub(r"[^0-9A-Za-z]", "", str(j.get("stamp") or name[:-5])),
                    "j": j, "summary": sm, "steps": steps, "press": j.get("trigger") == BUTTON_TRIGGER, "failed": str(j.get("status") or "").lower() == "failed",
                    "live": j.get("schema") == "button-run/1" and j.get("mode") == "live"})
    out.sort(key=lambda r: (r["t"], r["name"]))
    return out


def column_readings(reports):
    """the reports that really scanned the four columns (summary.columns.after is filled), oldest first by the time of the reading"""
    out = []
    for r in reports:
        cols = r["summary"].get("columns"); after = cols.get("after") if isinstance(cols, dict) else None
        if not isinstance(after, dict): continue
        vals = {c: count_of(after.get(c), COLUMN_COUNT_MAX) for c in COLS}
        if all(v is None for v in vals.values()): continue
        step = next((s for s in r["steps"] if s.get("name") == "columns"), None)
        out.append(dict(r, vals=vals, step=step, t=(parse_time(step.get("ended")) if step else None) or r["t"]))
    out.sort(key=lambda r: (r["t"], r["name"]))
    return out


def reading_before(readings, day):
    """the newest reading on or up to 7 days before an Eastern day; None when there is none"""
    lo = (day - 7 * DAY).isoformat(); hi = day.isoformat()
    hit = [r for r in readings if lo <= et_day(r["t"]) <= hi]
    return hit[-1] if hit else None


def column_key(c):
    s = str(c or "").strip().lower().replace("_", " ")
    if s == "unbilled": return "unbilled"
    if s in ("claim inspector", "ci"): return "claim_inspector"
    if s.startswith("exclusions") or s == "exc": return "exclusions"
    if s == "charge review": return "charge_review"
    return None


def kind_phrase(kind):
    s = re.sub(r"\s+", " ", str(kind if kind is not None else "")).strip().lower()
    if s in ("", "?", "none"): return KIND_NONE
    return next((text for rx, text in KINDS if rx.search(s)), KIND_OTHER)


def line_visits(ln):
    """how many visits one columns line stands for: the length of its list of visits, else the whole number the run wrote there, else
    the length of its list of ids; None when none of them is a count. What stands in 'visits' can be the visit NUMBERS themselves (a
    text of them, or one alone): a text is never read as a number, and a number larger than any line can hold is not a count."""
    v = ln.get("visits")
    if isinstance(v, list): n = len(v)
    elif count_of(v, LINE_VISITS_MAX) is not None: n = count_of(v, LINE_VISITS_MAX)
    elif isinstance(ln.get("ids"), list): n = len(ln["ids"])
    else: return None
    return n if 0 < n <= LINE_VISITS_MAX else None


def column_lines(step, after=None):
    """at most four short lines of what stands in the columns: the column, a fixed phrase for the kind, the visit COUNT - never an id.
    The run lists a column's visits by kind BEFORE it works the column (run_all.py, from its first scan), so a column's lines are
    kept only while they still describe it: when they add up to its count AFTER the run (`after`: the reading's four counts). A
    column the run cleared, or that grew, shows none - the report does not say which kinds are left, and a line must never
    contradict the count above it. A column whose count is not on hand has nothing to contradict: its lines stay."""
    tot, listed = {}, {}
    for ln in (step.get("lines") if step and isinstance(step.get("lines"), list) else []):
        if not isinstance(ln, dict): continue
        col = column_key(ln.get("column"))
        if not col: continue
        n = line_visits(ln)
        if not n: continue
        k = (col, kind_phrase(ln.get("kind"))); tot[k] = tot.get(k, 0) + n; listed[col] = listed.get(col, 0) + n
    stands = {col for col, n in listed.items() if not isinstance(after, dict) or after.get(col) is None or after.get(col) == n}
    top = sorted(((k, n) for k, n in tot.items() if k[0] in stands), key=lambda kv: (-kv[1], COLS.index(kv[0][0]), kv[0][1]))[:4]
    return [{"column": col, "text": text, "visits": n} for (col, text), n in top]


def four(vals): return " / ".join(count(vals[c]) for c in COLS)


# ---- one call --------------------------------------------------------------------------------------------------------------------------
class Call:
    """what one call knows: its options, the one clock reading, the inputs it read and the notes it took"""
    def __init__(self, stamp, run_raw, routine, now, repo, ws, neon):
        self.stamp, self.run_raw, self.routine, self.now, self.repo, self.ws, self.neon = stamp, run_raw, routine, now, repo, ws, neon
        self.today = et_day(now); self.today_d = as_date(self.today)
        self.reg = os.path.join(repo, "practices", "ehpa", "registers")
        self.notes = []; self.remarks = []; self.facts = {}
        self.basis = {}                                             # lists / cred: the time of the board read each was built from
        self.lists_from_copy = False; self.board_sync = None        # the lists came from the database's copy of the board; the last time that copy shows the board applied a run file

    def note(self, key):
        if NOTES[key] not in self.notes: self.notes.append(NOTES[key])

    def remark(self, key):
        if REMARKS[key] not in self.remarks: self.remarks.append(REMARKS[key])

    def guard(self, what, fn, fallback=None, note=None):
        """one section: its failure skips it, adds its fixed note and never reaches the run"""
        try: return fn()
        except Exception as e:
            diag("%s could not be built (%s)" % (what, type(e).__name__))
            if note: self.note(note)
            return fallback


def board_turns(c):
    """every board_turn_<stamp>.json on hand (the evening run's face-sheets step writes one), oldest first: (its time, its file name,
    the register). The run that wrote tonight's still has it in its workspace - it reaches main only with the run's commit - so the
    workspace's registers folder is read as well (it is the same register: counts and dollars, no names)."""
    out = []
    for folder in (c.reg, os.path.join(c.ws, "registers")):
        for p in glob.glob(os.path.join(glob.escape(folder), "board_turn_*.json")):
            j = load(p)
            if not isinstance(j, dict): continue
            t = parse_time(j.get("at")) or parse_time(norm_stamp(os.path.basename(p)))
            if t: out.append((t, os.path.basename(p), j))
    return sorted(out, key=lambda x: x[:2])


def last_full_read(c):
    """how many cards the newest EARLIER run's face-sheets step read - what a board read is measured against (facesheets_needed.py's
    last_read). This run's own register counts this run's own read and can never measure it. None when no earlier run left one."""
    best = None
    for _t, name, j in c.board_turns:
        st = norm_stamp(j.get("stamp")) or norm_stamp(name); n = j.get("cards_read")
        if isinstance(n, int) and not isinstance(n, bool) and st and st != c.stamp and (best is None or st > best[0]): best = (st, n)
    return best[1] if best else None


def written_rows(c):
    """the feed rows of the Practice Database's written register (practice_db_written.jsonl on main): one {"k": "<collection>/<document
    id>", "at", "by"} for every document sent to that page; [] when the register cannot be read"""
    try:
        with open(os.path.join(c.reg, "practice_db_written.jsonl"), encoding="utf-8") as fh: lines = fh.read().splitlines()
    except Exception: return []
    out = []
    for ln in lines:
        if '"feed_' not in ln: continue
        try: j = json.loads(ln)
        except ValueError: continue
        if isinstance(j, dict) and isinstance(j.get("k"), str): out.append(j)
    return out


def feed_gap(c):
    """the feed batches the Practice Database page was sent that main has no register for any more: their stamps, sorted. The census
    charts are built from the registers on main, so such a batch is missing from their older days. Only a stamp is ever reported."""
    have = {os.path.basename(p)[len("feed_recon_"):-len(".json")] for p in glob.glob(os.path.join(glob.escape(c.reg), "feed_recon_*.json"))}
    sent = {re.sub(r"\.p\d+$", "", j["k"].split("/", 1)[1]) for j in c.written if j["k"].startswith("feed_batches/")}   # a large batch goes out in parts: <stamp>, <stamp>.p2, ...
    return sorted(s for s in sent - have if re.fullmatch(r"\d{8}T\d{4}Z[A-Z]?|\d{4}", s))


def read_inputs(c):
    c.batches, c.bad_batches = c.guard("the feed batches", lambda: read_batches(c.repo), ([], 0))
    c.rows = c.guard("the feed encounters", lambda: encounters(c.batches), None) if c.batches else None
    c.reports = c.guard("the run reports", lambda: read_reports(c.repo), [])
    c.readings = c.guard("the column readings", lambda: column_readings(c.reports), [])
    c.cascade = c.guard("the cascade registers", lambda: read_cascade(c.repo), [])
    c.nights = c.guard("the cascade nights", lambda: cascade_nights(c.cascade), {})
    c.ingest = load(os.path.join(c.reg, "claimocity_ingest.json"))
    c.monitor = load(os.path.join(c.repo, "reports", "feed", "feed_monitor.json"))
    c.written = c.guard("the written register", lambda: written_rows(c), [])
    c.gap = c.guard("the feed batches on main", lambda: feed_gap(c), [])
    if c.gap: c.note("feed_gap" if len(c.gap) == 1 else "feed_gap_many")
    c.board_turns = c.guard("the board-turn registers", lambda: board_turns(c), [])
    c.board_turn = (c.board_turns[-1][0], c.board_turns[-1][2]) if c.board_turns else None      # the newest one: (its time, the register)
    c.subs, c.subs_seen = None, None                                # claim runs by day: {day: (claims, dollars)} - only Neon has them
    # the entered encounters: (pull day, date of service, fee, feed file date, True when it came with the one-time start-up load - the batch whose stamp is not a run stamp)
    c.entered = None
    if c.rows is not None:
        c.entered = c.guard("the entered visits", lambda: [(pull_day(r, c.today), r.get("d") if isinstance(r.get("d"), str) else None, num(r.get("fee")) or 0.0, str(r.get("file") or ""),
                                                            not norm_stamp(r.get("stamp"))) for r in c.rows if r.get("s") == "entered"], None)


def read_claim_runs(c):
    """the claims AdvancedMD sent, by night (each nightly batch; older days from the claim runs): {day: (claims, dollars)} for the 400 days the series can hold"""
    since = (c.today_d - 400 * DAY).isoformat()
    rows = c.neon.ask("claim_runs", since, since)
    if rows is None: return
    subs, seen = {}, None
    for r in rows:
        if len(r) < 4 or not as_date(str(r[0])): continue
        subs[str(r[0])] = (whole(r[2]) or 0, dollars(r[3]) or 0.0)
        t = parse_time(r[4]) if len(r) > 4 else None
        if t and (seen is None or t > seen): seen = t
    c.subs, c.subs_seen = subs, seen


# ---- status: the feed block ------------------------------------------------------------------------------------------------------------
def batch_time(b): return parse_time(b["bat"]) or parse_time(norm_stamp(b["stamp"]))


def run_result(run):
    files = run.get("files"); ex = run.get("exit")
    if ex not in (0, None): return "failed"
    return "ingested" if (len(files) if isinstance(files, (list, dict)) else (num(files) or 0)) else "nothing_new"


def feed_checks(c):
    """every feed check the files prove: (time, result, stamp). The ingest register lists the runs that looked at the bucket; the written
    register of the Practice Database lists every feed_checks row sent to that page - the daily nothing-new check leaves no other file."""
    out = []; batch_stamps = {norm_stamp(b["stamp"]) for b in c.batches if norm_stamp(b["stamp"])}; by_stamp = {}
    for run in (c.ingest.get("runs") if isinstance(c.ingest, dict) and isinstance(c.ingest.get("runs"), list) else []):
        if not isinstance(run, dict): continue
        st = norm_stamp(run.get("stamp")); t = parse_time(run.get("at")) or parse_time(st)
        if t: out.append((t, run_result(run), st))
        if st: by_stamp[st] = run_result(run)
    for j in c.written:
        k = j["k"]
        if not k.startswith("feed_checks/"): continue
        st = norm_stamp(k.split("/", 1)[1])
        t = (parse_time(j.get("at")) if norm_stamp(j.get("by")) == st else None) or parse_time(st)   # a row swept later carries the sweep's time: the stamp is its own
        if t and st: out.append((t, "ingested" if st in batch_stamps else by_stamp.get(st, "nothing_new"), st))
    # this run's own Practice Database row, when practice_db.py has just packed it: it alone can say blocked or failed. practice_db.py
    # names its folder by the stamp as the run gave it (the live stamps carry dashes) and the file by the stamp without dashes.
    own = None
    for folder in dict.fromkeys((c.run_raw, c.stamp)):
        for name in dict.fromkeys((c.stamp, c.run_raw)):
            own = own or load(os.path.join(c.ws, "outbox", "practice_db", folder, "docs", "feed_checks__%s.json" % name))
    own = own["result"] if isinstance(own, dict) and own.get("result") in RESULTS else None
    mine = [x[0] for x in out if x[2] == c.stamp]                   # what the registers already say of this run's own check
    if c.routine == "feed" or own:                                  # the run's own word replaces theirs: it never loses a tie to a register row of the same check
        out = [x for x in out if x[2] != c.stamp]
        result = own or ("ingested" if c.stamp in batch_stamps else by_stamp.get(c.stamp, "nothing_new"))
        when = c.now if c.routine == "feed" else max(mine + [parse_time(c.stamp) or c.now])   # the feed check has just run: its time is now
        out.append((when, result, c.stamp))
    out.sort(key=lambda x: (x[0], x[2], x[1]))
    return out


def feed_block(c):
    files = c.ingest.get("files") if isinstance(c.ingest, dict) and isinstance(c.ingest.get("files"), dict) else {}
    cov = c.monitor.get("coverage") if isinstance(c.monitor, dict) and isinstance(c.monitor.get("coverage"), dict) else {}
    names = [m.group(0) for m in (re.match(r"\d{8}", str(k)) for k in files) if m] or [str(cov.get("last_file") or "")]
    newest = max((n for n in names if re.fullmatch(r"\d{8}", n) and as_date("%s-%s-%s" % (n[:4], n[4:6], n[6:]))), default=None)   # the file's date only - the rest of a file name is never copied
    last = max(((batch_time(b), b["stamp"], b) for b in c.batches if batch_time(b)), key=lambda x: x[:2], default=None)
    entered = None
    if last:
        entered = whole(last[2]["counts"].get("entered"))
        if entered is None: entered = sum(1 for r in last[2]["rows"] if r.get("s") == "entered")
    checks = feed_checks(c)
    dos = [x[1] for x in (c.entered or []) if as_date(x[1]) and x[1] <= c.today]
    newest_dos = max(dos, default=None) or (cov.get("dos_max") if as_date(cov.get("dos_max")) else None)
    c.facts["feed"] = {"newest_file": newest, "check": checks[-1] if checks else None, "ingest_entered": entered, "ingest_stamp": norm_stamp(last[1]) if last else ""}
    if not c.batches and not files: c.note("feed")
    return {"newest_file": newest, "last_ingest_at": iso(last[0]) if last else None, "last_ingest_entered": entered,
            "last_check_at": iso(checks[-1][0]) if checks else None, "last_check_result": checks[-1][1] if checks else None, "newest_dos": newest_dos}


# ---- status: the four columns ----------------------------------------------------------------------------------------------------------
def columns_block(c):
    empty = {"at": None, "charge_review": None, "claim_inspector": None, "unbilled": None, "exclusions": None,
             "trend": {"at": [], "charge_review": [], "claim_inspector": [], "unbilled": [], "exclusions": []}, "lines": []}
    if not c.readings: c.note("columns"); return empty
    last = c.readings[-1]; trend = c.readings[-28:]
    out = {"at": iso(last["t"]), "trend": {"at": [iso(r["t"]) for r in trend]}, "lines": column_lines(last["step"], last["vals"])}
    for k in COLS:
        out[k] = last["vals"][k]; out["trend"][k] = [r["vals"][k] for r in trend]
    return out


# ---- status: the back-end processes ----------------------------------------------------------------------------------------------------
def proc(key, label, cadence, every, last, ok, headline):
    return {"key": key, "label": label, "cadence": cadence, "expect_every_h": every, "last_at": iso(last), "last_ok": bool(ok), "headline": headline}


def p_columns(c):
    just = c.routine == "columns"; rd = [r for r in c.readings if not r["press"]]; last = rd[-1] if rd else None
    if not last and not just: return None
    if just:
        own = bool(last) and last["stamp"] == c.stamp
        mine = [r for r in c.reports if not r["press"] and r["stamp"] == c.stamp]     # this run's own report, column reading or not: the engine (tools/button/run_all.py) says failed when its bootstrap failed or every step did, and such a report holds no reading
        locked = os.path.exists(os.path.join(c.ws, ".amd_login_lock"))     # amd.py's own test of its LOCK: relogin() leaves the file when its one login try fails, and refuses to try again while it lies there
        head = (four(last["vals"]) + " after the run") if own else ("finished just now" + ("; last reading " + four(last["vals"]) if last else ""))
        return proc("columns", "Billing run (four columns)", "every 6 hours", 6, c.now, not locked and not (own and last["failed"]) and not (mine and mine[-1]["failed"]),
                    "did not log in to AdvancedMD (login lock)" if locked else head)
    return proc("columns", "Billing run (four columns)", "every 6 hours", 6, last["t"], not last["failed"], four(last["vals"]) + " after the run")


def p_cascade(c):
    just = c.routine == "cascade"; best = None
    for stem, r in c.cascade:
        t = parse_time(r.get("finished")) or parse_time(r.get("at")) or parse_time(norm_stamp(stem))
        if t and (best is None or (t, stem) > best[:2]): best = (t, stem, r)
    if not best and not just: return None
    head = "%s checked, %s changed" % (count(whole(best[2].get("checked")) or 0), count(whole(best[2].get("changed")) or 0)) if best else ""
    if just:
        own = bool(best) and norm_stamp(best[1]) == c.stamp
        locked = os.path.exists(os.path.join(c.ws, ".amd_login_lock"))     # the cascade logs in through the same amd.py; its engine report is its ERA step's alone (cascade.txt STEP 3) and does not count here
        return proc("cascade", "Nightly insurance cascade", "daily", 24, c.now, not locked,
                    "did not log in to AdvancedMD (login lock)" if locked else (head if own else "finished just now" + ("; last night on record: " + head if head else "")))
    return proc("cascade", "Nightly insurance cascade", "daily", 24, best[0], True, head)


def p_feed(c):
    f = c.facts.get("feed") or {}; chk = f.get("check")
    if not chk: return None
    t, result, st = chk; day = as_date("%s-%s-%s" % (f["newest_file"][:4], f["newest_file"][4:6], f["newest_file"][6:])) if f.get("newest_file") else None
    tail = "; newest file %s" % short_day(day) if day else ""
    if result == "ingested":
        n = f.get("ingest_entered") if st and st == f.get("ingest_stamp") else None
        head = ("%s entered" % count(n) if n is not None else "new file ingested") + tail
    elif result == "nothing_new": head = "nothing new" + tail
    else: head = ("the last check was blocked" if result == "blocked" else "the last check failed") + tail
    return proc("feed", "Claimocity feed check", "daily", 24, t, result in ("ingested", "nothing_new"), head)


def p_db_copy(c):
    j = load(os.path.join(c.reg, "practice_db_copies.json"))
    if not isinstance(j, dict): return None
    boards = j.get("boards") if isinstance(j.get("boards"), dict) else {}; runs = j.get("runs") if isinstance(j.get("runs"), dict) else {}
    times = [t for t in (parse_time(b.get("last_checked")) for b in boards.values() if isinstance(b, dict)) if t]
    keys = sorted(k for k in runs if norm_stamp(k)); newest = runs.get(keys[-1]) if keys else None
    last = max(times, default=None) or (parse_time(norm_stamp(keys[-1])) if keys else None)
    if not last: return None
    head = "copies checked"
    if isinstance(newest, dict):
        changed = sum(1 for v in newest.values() if isinstance(v, dict) and v.get("changed"))
        head = "%s checked, %s changed" % (plural(len(newest), "page"), count(changed))
    return proc("db_copy", "Board copies to the database", "daily", 24, last, True, head)


def p_facesheets(c):
    if not c.board_turn: return None
    t, j = c.board_turn; fs = j.get("facesheet") if isinstance(j.get("facesheet"), dict) else {}; dc = j.get("decision") if isinstance(j.get("decision"), dict) else {}
    head = "%s on your turn: %s, %s" % (plural(whole(j.get("your_turn")) or 0, "card"), plural(whole(fs.get("n")) or 0, "face sheet"), plural(whole(dc.get("n")) or 0, "decision"))
    return proc("facesheets", "Face sheets needed e-mail", "daily, evening run", 24, t, True, head)


def p_scorecard(c):
    rows = c.neon.ask("scorecard")
    if not rows or len(rows[0]) < 5: return None
    _stamp, finished, status, frm, to = rows[0][:5]; t = parse_time(finished); a, b = as_date(str(frm or "")), as_date(str(to or ""))
    if not t: return None
    return proc("scorecard", "Monday scorecard", "weekly", 168, t, str(status or "").lower() == "ok", "week of %s to %s" % (short_day(a), short_day(b)) if a and b else "scorecard written")


def p_button(c):
    just = c.routine == "button"; presses = [r for r in c.reports if r["press"]]; last = presses[-1] if presses else None
    if not last and not just: return None
    cols = next((r for r in reversed(c.readings) if last and r["name"] == last["name"]), None)
    head = (four(cols["vals"]) + " after the press") if cols else "press finished; no column reading recorded"
    if just:
        own = bool(last) and last["stamp"] == c.stamp
        locked = os.path.exists(os.path.join(c.ws, ".amd_login_lock"))     # as for the columns run
        return proc("button", "Billing Button", "on demand", None, c.now, not locked and not (own and last["failed"]),
                    "did not log in to AdvancedMD (login lock)" if locked else (head if own and cols else "finished just now"))
    return proc("button", "Billing Button", "on demand", None, last["t"], not last["failed"], head)


def processes(c):
    out = []
    for what, fn in (("the columns run", p_columns), ("the cascade", p_cascade), ("the feed check", p_feed), ("the board copies", p_db_copy),
                     ("the face sheets e-mail", p_facesheets), ("the scorecard", p_scorecard), ("the Billing Button", p_button)):
        p = c.guard(what, lambda fn=fn: fn(c), None, "processes")
        if p and p["last_at"]: out.append(p)
    return out


# ---- series: one number per Eastern day ------------------------------------------------------------------------------------------------
def build_series(c):
    feed = c.guard("the census days", lambda: feed_days(c.rows, c.today), None, "series_feed") if c.rows is not None else None
    if feed is None: c.note("series_feed")
    if not c.nights: c.note("series_cascade")
    known = [d for k in (feed or {}) for d in feed[k] if as_date(d) and d <= c.today] + [d for d in c.nights if d <= c.today]
    if not known: return None
    days = days_between(as_date(min(known)), c.today_d)[-400:]

    def casc(field):
        out = []
        for d in days:
            r = c.nights.get(d); v = num(r.get(field)) if r else None
            out.append(None if r is None else (v or 0))
        return out
    body = {"d": days}
    for k in ("pulled", "pulled_not", "dos", "dos_hosp", "dos_not"): body[k] = [feed[k].get(d, 0) for d in days] if feed else [None] * len(days)
    body["casc_checked"], body["casc_changed"], body["casc_dollars"] = casc("checked"), casc("changed"), casc("dollars")
    body["sub_n"] = [c.subs[d][0] if c.subs is not None and d in c.subs else None for d in days]
    body["sub_usd"] = [c.subs[d][1] if c.subs is not None and d in c.subs else None for d in days]
    return {"schema": "ehpa-dashboard-series/1", "days": body}


# ---- lists: the Insurance Refresh Board in three lists ---------------------------------------------------------------------------------
def leading_label(need):
    """the capitals a card's 'need' starts with, up to the first ( or : - '' when there are none, or when 'need' is not a text.
    Only the first LABEL_MAX characters are looked at, as on the board page."""
    m = LABEL_RE.match(need[:LABEL_MAX]) if isinstance(need, str) else None; return re.sub(r"\s+", " ", m.group(1)).strip().upper() if m else ""


# ---- the face_sheet step of the list rule: the evening e-mail's own test, read from the category file's "face_sheet" object.
# The next pieces - the three patterns, portable(), face_sheet_problem() and id_pattern_ok() (and LABEL_PATTERN above) - are kept
# WORD FOR WORD the same as in boards/embed_categories.py (the self-test fails when they differ): the tool that copies the file into
# the board page refuses exactly the file this step refuses, so the page and the dashboard can never part ways over it without a word.
ASK_WORD = re.compile(r"^[a-z][a-z0-9_-]*$")          # an ask as the face_sheet test compares it: a plain word in small letters
PORTABLE_TOKEN = re.compile(r"\\[sb]|\[\\s\\S\]|\[\^?[A-Za-z0-9 .!?:#,/&]+\]|\(\?[:=]|[()|^$]|[?*+]\??|\{[0-9]{1,3}(?:,[0-9]{1,3})?\}\??|[A-Za-z0-9 #:,/&-]")
ID_PATTERN = re.compile(r"\^[ -~]*\$")                # the denial_id pattern as every reader takes it: plain characters from its ^ to its $


def id_pattern_ok(p):
    """True when `denial_id` is a pattern Python and a browser read the same way, from an id's first character to its last: it
    starts with ^ and ends with $, holds no backslash, no (? group, no {m,n} repeat, no empty class and no repeat of a repeat
    (each reader has its own writing for those), and compiles."""
    if not (isinstance(p, str) and ID_PATTERN.fullmatch(p)) or re.search(r"\\|\(\?|\{|\[\^?\]|[*+?]\+", p):
        return False
    try:
        re.compile(p)
    except re.error:
        return False
    return True


def portable(p):
    """The pieces of a pattern that Python, a browser and PostgreSQL all read the same way, in order; None when the pattern
    holds anything else, repeats something that cannot be repeated everywhere, or does not compile."""
    if not isinstance(p, str) or not p:
        return None
    out, i, groups, last = [], 0, [], ""
    while i < len(p):
        m = PORTABLE_TOKEN.match(p, i)
        if not m:
            return None
        t = m.group(0)
        i = m.end()
        if t[0] in "?*+{":                             # a repeat: only after a letter, a class, \s or a closed plain group
            if last not in ("atom", "group") or any(int(n) > 255 for n in re.findall(r"[0-9]+", t)):
                return None
            last = "repeat"
        elif t in ("(", "(?:", "(?="):
            groups.append(t)
            last = "open"
        elif t == ")":
            if not groups:
                return None
            last = "look" if groups.pop() == "(?=" else "group"
        elif t in ("|", "^", "$", "\\b"):
            last = "mark"
        else:
            last = "atom"
        out.append(t)
    try:
        re.compile(p)
    except re.error:
        return None
    return None if groups else out


def face_sheet_problem(fs, order):
    """None when `face_sheet` is complete and every reader can use it, else a few words that say why not."""
    if not isinstance(fs, dict):
        return "`face_sheet` must be an object (the evening e-mail's test for a face-sheet card)"
    if fs.get("list") not in order:
        return "`face_sheet.list` must be a list in `order`"
    if not (isinstance(fs.get("label"), str) and 0 < len(fs["label"].strip()) <= 40):
        return "`face_sheet.label` must name the sub-group in 40 characters or fewer"
    yes, no = fs.get("ask_yes"), fs.get("ask_no")
    if not (isinstance(yes, list) and isinstance(no, list) and all(isinstance(a, str) and ASK_WORD.fullmatch(a) for a in yes + no)
            and not set(yes) & set(no)):
        return "`face_sheet.ask_yes` and `face_sheet.ask_no` must list plain small-letter words, none in both"
    head = fs.get("headline") if isinstance(fs.get("headline"), dict) else {}
    for name, part in (("words_yes", fs.get("words_yes")), ("words_no", fs.get("words_no")),
                       ("headline.prefix", head.get("prefix")), ("headline.first_sentence", head.get("first_sentence"))):
        if not (isinstance(part, dict) and portable(part.get("pattern")) and part.get("flags") in ("", "i")):
            return "`face_sheet.%s` must be a pattern every reader reads the same way, with its flags (\"\" or \"i\")" % name
    if re.compile(head["first_sentence"]["pattern"]).groups < 1:
        return "`face_sheet.headline.first_sentence` must have one group, the sentence"
    nums = [head.get(k) for k in ("cut_min", "cut_at", "max_len")]
    if not (all(isinstance(n, int) and not isinstance(n, bool) for n in nums) and 0 <= nums[0] < nums[1] <= nums[2] <= 10000 and nums[0] < 255):
        return "`face_sheet.headline` must give whole numbers with cut_min < cut_at <= max_len (cut_min under 255, max_len 10000 at most)"
    return None


# every character Python's \s and strip() take for a blank, as a PostgreSQL class: the database's own \s changes with its locale
PG_SPACE = "[\\u0009-\\u000D\\u001C-\\u0020\\u0085\\u00A0\\u1680\\u2000-\\u200A\\u2028\\u2029\\u202F\\u205F\\u3000]"
PG_PIECE = {"\\s": PG_SPACE, "\\b": "\\y", "[\\s\\S]": "."}       # the three pieces PostgreSQL writes differently; every other piece of portable() it reads as written


def fs_sql(fs):
    """The face_sheet step as ONE PostgreSQL expression over a card's `body`: true exactly when face_sheet() below says yes for
    that card - the same asks, the same prefix dropped, the same first sentence, the same cut, the same two word tests. It is put
    together from the category file's own patterns, piece by piece from portable() (letters, digits, blanks and a few marks - no
    quote, no backslash but \\s and \\b, no percent sign, no semicolon), so nothing else of the file can reach the statement; the
    asks are plain small-letter words and the three numbers are whole numbers (face_sheet_problem() has seen to all of it).
    The database reads a choice between alternatives its own way (the longest match, not the first): for the patterns as shipped
    the prefix dropped and the first sentence kept are proven the same on a sweep of invented texts against a real PostgreSQL -
    a changed pattern wants that sweep run again (the self-test pins this text and fails on any change)."""
    hd = fs["headline"]

    def pat(part, pre="", post=""):
        return ("(?i)" if part["flags"] == "i" else "") + pre + "".join(PG_PIECE.get(t, t) for t in portable(part["pattern"])) + post

    def said(words): return "a in (%s)" % ", ".join("'%s'" % w for w in words) if words else "false"
    need = "case when jsonb_typeof(body->'need') = 'string' then body->>'need' else '' end"
    s = "regexp_replace(regexp_replace(%s, '%s', '', 'g'), '^%s+|%s+$', '', 'g')" % (need, pat(hd["prefix"]), PG_SPACE, PG_SPACE)
    h1 = "coalesce(substring(s from '%s'), s)" % pat(hd["first_sentence"], "^(?:", ")")
    h = ("case when length(h1) > %d then coalesce(substring(left(h1, %d) from '^(.{%d,}) '), left(h1, %d)) || chr(8230) else h1 end"
         % (hd["max_len"], hd["cut_at"], hd["cut_min"] + 1, hd["cut_at"]))
    return ("(select case when %s then true when %s then false else h !~ '%s' and h ~ '%s' end from (select a, %s as h from (select a, %s as h1 "
            "from (select case when jsonb_typeof(body->'ask') = 'string' then lower(body->>'ask') end as a, %s as s) q1) q2) q3)"
            % (said(fs["ask_yes"]), said(fs["ask_no"]), pat(fs["words_no"]), pat(fs["words_yes"]), h, h1, s))


def headline_of(need, fs):
    """the e-mail's headline of a card's 'need' - headline() in scripts/helpers/facesheets_needed.py, written out here from the
    category file's data (the helper is never imported): the status prefix dropped, the first sentence (the whole text when it has
    none), and a text longer than max_len cut at the last blank before cut_at when that blank lies after cut_min, else at cut_at"""
    s = fs["prefix"].sub("", need).strip()
    if not s: return ""
    m = fs["first"].match(s); h = m.group(1) if m and m.group(1) is not None else s
    if len(h) > fs["max_len"]:
        cut = h.rfind(" ", 0, fs["cut_at"]); h = h[:cut if cut > fs["cut_min"] else fs["cut_at"]] + "\u2026"
    return h


def face_sheet(card, fs):
    """True when the evening e-mail "current face sheets needed" counts this card as a face sheet - kind_of() in
    scripts/helpers/facesheets_needed.py says 'facesheet': its `ask` in small letters is one of the yes asks; or it is none of
    the no asks, and the headline of its 'need' does not match words_no and does match words_yes. `ask` and 'need' are read only
    when they are TEXT, as the board page reads them. Takes the card as a run read it - its words go no further than this answer."""
    ask = card.get("ask"); k = ask.lower() if isinstance(ask, str) else ""
    if k in fs["yes"]: return True
    if k in fs["no"]: return False
    need = card.get("need"); h = headline_of(need, fs) if isinstance(need, str) else ""
    return not fs["words_no"].search(h) and bool(fs["words_yes"].search(h))


def load_categories(repo):
    j = load(os.path.join(repo, "boards", "templates", "irb_categories.json"))
    if not isinstance(j, dict): return None
    try:
        order = [str(x) for x in j["order"]]; default = str(j["default"])
        rule = [str(x) for x in j.get("rule_order") or RULE_ORDER]
        if face_sheet_problem(j.get("face_sheet"), order): return None
        # the board page reads a card's id with the file's denial_id and its label with the file's label_pattern: a file whose
        # denial_id the two would read differently, or whose label_pattern is not the one this step reads with, is refused whole
        if not id_pattern_ok(j.get("denial_id")) or j.get("label_pattern") != LABEL_PATTERN: return None
        f = j["face_sheet"]; hd = f["headline"]
        def rx(part): return re.compile(part["pattern"], re.I if part["flags"] == "i" else 0)
        fs = {"list": f["list"], "label": clip(f["label"], 40), "yes": frozenset(f["ask_yes"]), "no": frozenset(f["ask_no"]),
              "words_yes": rx(f["words_yes"]), "words_no": rx(f["words_no"]), "prefix": rx(hd["prefix"]), "first": rx(hd["first_sentence"]),
              "max_len": hd["max_len"], "cut_at": hd["cut_at"], "cut_min": hd["cut_min"]}
        cats = {"order": order, "default": default, "denial_re": re.compile(j["denial_id"]), "rule": rule, "fs": fs, "fs_sql": fs_sql(f),
                "by_label": {re.sub(r"\s+", " ", str(k)).strip().upper(): str(v) for k, v in j["by_label"].items()},
                "by_ask": {str(k).strip().lower(): str(v) for k, v in j["by_ask"].items()},
                "top_labels": {re.sub(r"\s+", " ", str(k)).strip().upper(): clip(v, 40) for k, v in (j.get("top_labels") or {}).items()},
                "top_ask": {str(k).strip().lower(): clip(v, 40) for k, v in (j.get("top_ask") or {}).items()},
                "top_other": clip(j.get("top_other") or "Other", 40)}
    except Exception: return None
    ok = (len(order) >= 1 and default in order and "denials" in order and sorted(rule) == sorted(RULE_ORDER)
          and len(set(order)) == len(order) and all(LIST_NAME_RE.fullmatch(x) and x != "all" for x in order)     # the names the board page takes for its tabs (a name that ends in a line break is none)
          and all(v in order for v in list(cats["by_label"].values()) + list(cats["by_ask"].values())))
    return cats if ok else None


def denial_id(cid, cats):
    """True when a card id matches the file's denial_id pattern from its first character to its last, the way the board page's
    test reads it (the page wraps the pattern so that it must fit the whole id; here fullmatch does): a browser's $ is the very
    end of the id and its dot stops at a line break of any kind, so an id that holds one (no card id does) matches nothing -
    here and on the page"""
    if not isinstance(cid, str) or re.search("[\n\r\u2028\u2029]", cid): return False
    return cats["denial_re"].fullmatch(cid) is not None


def category(card, cats):
    """(the list a card belongs to, its sub-group label, True when its leading label is not in the map). The board page's own rule
    (catOf in boards/templates/tracker.html), step for step: the card's own `cat` field when it names one of the lists; then, in the
    file's rule_order - as shipped: the face-sheet test (the view's `fs`: face_sheet() above, or the database's own answer), the
    other asks, the leading label, a denial card id - and the default list when none of them answers.
    A field is read only when it is a TEXT, as the page reads it; `cat` is compared with the list names and never copied.
    The sub-group: "Face sheet needed" for EVERY card the face-sheet test names, whichever list it is on (so that the sub-group
    is the e-mail's face-sheet count); else the label's own, the ask's own, "Denial" for a card filed by its id, or "Other"."""
    label = card.get("label") or ""; ask = card.get("ask").strip().lower() if isinstance(card.get("ask"), str) else ""; known = label in cats["by_label"]
    fs = card.get("fs") is True; top = cats["fs"]["label"] if fs else (cats["top_labels"].get(label) if known else None); odd = bool(label) and not known
    own = card.get("cat").strip().lower() if isinstance(card.get("cat"), str) else ""
    if own in cats["order"]: return own, top or cats["top_ask"].get(ask) or cats["top_other"], odd
    for step in cats["rule"]:
        if step == "face_sheet" and fs: return cats["fs"]["list"], top, odd
        if step == "by_ask" and ask in cats["by_ask"]: return cats["by_ask"][ask], top or cats["top_ask"].get(ask) or cats["top_other"], odd
        if step == "by_label" and known: return cats["by_label"][label], top or cats["top_other"], odd
        if step == "denial_id" and denial_id(card.get("id"), cats): return "denials", top or cats["top_labels"].get("DENIAL") or "Denial", odd
    return cats["default"], top or cats["top_ask"].get(ask) or cats["top_other"], odd


def amount_of(v):
    """the board's own reading of an amount: a number, or the number a text starts with ('$315.00', '1,250.50'); anything else is 0"""
    if isinstance(v, bool): return 0.0
    if not isinstance(v, (int, float)):
        m = re.match(r"^-?\d+(?:\.\d+)?", re.sub(r"[$,\s]", "", str(v if v is not None else "")))
        if not m: return 0.0
        v = m.group(0)
    try: x = float(v)
    except (OverflowError, ValueError): return 0.0
    return x if x == x and abs(x) != float("inf") else 0.0          # hundreds of digits read as infinity: not an amount


def card_view(cid, card, cats):
    """the few fields the list rule needs from a card as a run read it - its texts and its patient stay behind. `cat` (the card's own
    list name) is kept only when it is a text and, without the blanks around it, no longer than a list name can be (CAT_MAX): it is
    compared, never copied. `fs` is the face-sheet test's yes or no (face_sheet() with the category file's data) - the one thing the
    database's copy hands over in place of the card's words."""
    w = None; cat = card.get("cat").strip() if isinstance(card.get("cat"), str) else ""
    for n in (card.get("notes") if isinstance(card.get("notes"), list) else []):
        t = parse_time(n.get("at")) if isinstance(n, dict) and n.get("who") == "William" else None
        if t and (w is None or t > w): w = t
    return {"id": str(cid), "status": card.get("status"), "ask": card.get("ask"), "amount": card.get("amount"), "label": leading_label(card.get("need")),
            "cat": cat if len(cat) <= CAT_MAX else None, "fs": face_sheet(card, cats["fs"]),
            "stateAt": card.get("stateAt"), "updated": card.get("updated"), "syncAt": card.get("syncAt"), "created": card.get("created"), "w": iso(w)}


def read_board_rows(path):
    """({card id: the card, whole}, as-of time) from a run's saved read of the board's collection "items" - the shapes
    facesheets_needed.py takes. The whole cards stay in memory (the run's board file is applied to them); only card_view()'s few
    fields are ever looked at afterwards."""
    rows, newest = {}, None

    def bare(card):                                                 # an export line wraps the card in "data"
        return card["data"] if not any(k in card for k in ("status", "need", "notes")) and isinstance(card.get("data"), dict) else card

    def seen(p):
        nonlocal newest
        t = os.path.getmtime(p); newest = t if newest is None or t > newest else newest
    if os.path.isdir(path):
        d = os.path.join(path, "items") if glob.glob(os.path.join(glob.escape(path), "items", "*.json")) else path
        for p in sorted(glob.glob(os.path.join(glob.escape(d), "*.json"))):
            j = load(p)
            if isinstance(j, dict): rows[os.path.basename(p)[:-len(".json")]] = bare(j); seen(p)
    elif os.path.isfile(path):
        data = load(path); seen(path)
        if isinstance(data, dict) and isinstance(data.get("items"), (dict, list)): data = data["items"]
        pairs = list(data.items()) if isinstance(data, dict) else [((r.get("id") if isinstance(r, dict) else None), r) for r in (data if isinstance(data, list) else [])]
        for k, r in pairs:
            if isinstance(r, dict) and str(k or "").strip(): rows[str(k)] = bare(r)
    return rows, (datetime.datetime.fromtimestamp(int(newest), UTC) if newest is not None else None)


def read_board_files(path, cats):
    """(the card views, as-of time) of a run's saved read of the board"""
    rows, when = read_board_rows(path)
    return [card_view(k, r, cats) for k, r in rows.items()], when


def load_board_apply():
    """the board page's apply rules, written out in Python (scripts/helpers/board_apply.py of this clone), loaded as a module: plain
    functions on the dicts they are given, standard library only. No cache file is left beside it - this step writes nothing into a
    checkout."""
    keep = sys.dont_write_bytecode; sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("ehpa_board_apply", BOARD_APPLY)
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        return mod
    finally: sys.dont_write_bytecode = keep


def apply_board_file(rows, path, now):
    """(the cards as the board will hold them once it has loaded the run's board file, the counts of what the file did). The very call
    facesheets_needed.py makes for the evening e-mail, on a copy of the cards, in memory. A file with neither `asof` nor `created` is
    measured by the time Drive receives it - about now. Only counts come back, never a word of the file. Raises when the file is
    not a board file."""
    with open(path, encoding="utf-8") as fh: body = json.load(fh)
    if not isinstance(body, dict) or not isinstance(body.get("ops"), list): raise ValueError("not a board file")
    after = json.loads(json.dumps(rows))
    res = load_board_apply().apply_file(after, body, iso(now), iso(now))
    return after, {k: int(res.get(k) or 0) for k in ("ops", "kept", "stale", "new", "skipped", "failed")}


def read_board_neon(c, cats):
    """(the card views, when the copy was last brought up to date - the newest finished copy run, never earlier than its newest card -,
    the last time the copy shows the board applied a run file - its newest syncAt) from the database's daily copy of the board;
    (None, None, None) when it has none. The face-sheet test's yes or no comes from the database itself (fs_sql())."""
    rows = c.neon.ask("items", cats["fs_sql"])
    if not rows or len(rows[0]) < 2: return None, None, None
    try: data = json.loads(rows[0][0]) if isinstance(rows[0][0], str) else rows[0][0]
    except ValueError: return None, None, None
    if not isinstance(data, list) or not data: return None, None, None
    def own(v): return v if isinstance(v, str) and len(v) <= CAT_MAX else None     # the database trims `cat` and hands over CAT_MAX + 1 characters at most: that many names no list
    cards = [dict(r, id=str(r.get("id") or ""), label=leading_label(r.get("label")), cat=own(r.get("cat")), fs=r.get("fs") is True) for r in data if isinstance(r, dict)]
    return cards, parse_time(rows[0][1]), max((t for t in (parse_time(r.get("syncAt")) for r in cards) if t), default=None)


def turn_began(card):
    """when the card last came to its present turn: the time a run file last set its state (stateAt), or a direct write by someone else
    (updated, when the page did not stamp it itself: it differs from syncAt); the card's creation when neither is written"""
    ts = [parse_time(card.get("stateAt"))]
    if card.get("updated") and card.get("updated") != card.get("syncAt"): ts.append(parse_time(card.get("updated")))
    ts = [t for t in ts if t]
    return max(ts) if ts else parse_time(card.get("created"))


SOURCE_READ, SOURCE_FILE, SOURCE_COPY = "board read", "board read and this run's board file", "database copy"


def build_lists(c, board_items, board_file=None):
    cats = load_categories(c.repo)
    if not cats: c.note("lists_map"); return None, "could not be built"
    cards, as_of, source, did = None, None, None, None
    if board_items:
        rows, when = c.guard("the board read", lambda: read_board_rows(board_items), ({}, None))
        floor = last_full_read(c)
        if not rows: c.note("lists_read"); c.remark("read_none")
        elif floor and len(rows) < 0.8 * floor: c.note("lists_short"); c.remark("read_short")   # facesheets_needed.py's rule: a read far shorter than the last full one is a page, not the board
        else:
            as_of, source = when, SOURCE_READ
            if board_file:                                          # the run's own hand-backs: the board as it will stand once it has loaded this run's file
                after, did = c.guard("the run's board file", lambda: apply_board_file(rows, board_file, c.now), (None, None))
                if after is not None: rows, as_of, source = after, c.now, SOURCE_FILE
            cards = [card_view(k, r, cats) for k, r in rows.items() if isinstance(r, dict)]
    if board_file and source != SOURCE_FILE: c.note("lists_file"); c.remark("file")
    if cards is None:
        got, when, sync = c.guard("the board copy", lambda: read_board_neon(c, cats), (None, None, None))
        if got: cards, as_of, source = got, when, SOURCE_COPY; c.lists_from_copy = True; c.board_sync = sync
    if cards is None:
        c.note("lists_none"); return None, ("database not reachable" if c.neon.failed and not board_items else "no source")
    groups = {k: {"n": 0, "usd": 0.0, "new": 0, "top": {}} for k in cats["order"]}; claude = {"n": 0, "usd": 0.0}; unmapped = 0; sheets = 0
    for card in cards:
        st = card.get("status")
        if st == "done": continue
        usd = amount_of(card.get("amount")); cat, top, odd = category(card, cats); unmapped += 1 if odd else 0
        if st != "william": claude["n"] += 1; claude["usd"] += usd; continue          # the board's turnOf: anything but william or done waits on a run
        sheets += 1 if card.get("fs") is True else 0                # what the evening e-mail counts as face sheets among his cards
        g = groups[cat]; g["n"] += 1; g["usd"] += usd
        t = g["top"].setdefault(top, [0, 0.0]); t[0] += 1; t[1] += usd
        began = turn_began(card); w = parse_time(card.get("w"))
        if began and c.now - datetime.timedelta(hours=24) <= began <= c.now + datetime.timedelta(minutes=5) and not (w and w >= began): g["new"] += 1
    doc = {"schema": "ehpa-dashboard-lists/1", "as_of": iso(as_of), "claude": {"n": claude["n"], "usd": round(claude["usd"], 2)}}
    if as_of: c.basis["lists"] = as_of
    for k in cats["order"]:
        # up to four sub-groups: "Face sheet needed" first whenever it has a card (William, 12/7/2026: the e-mail and the list show
        # the same thing - it must not drop out behind four groups with more dollars), then the others, the most dollars first
        g = groups[k]; top = sorted(g["top"].items(), key=lambda kv: (kv[0] != cats["fs"]["label"], -kv[1][1], -kv[1][0], kv[0]))[:4]
        doc[k] = {"n": g["n"], "usd": round(g["usd"], 2), "new": g["new"], "url": BOARD_URL + "#" + k,
                  "top": [{"label": label, "n": n, "usd": round(usd, 2)} for label, (n, usd) in top]}
    c.facts["lists"] = {"source": source, "cards": len(cards), "unmapped_labels": unmapped, "face_sheets": sheets}
    if did: c.facts["lists"]["board_file"] = did                    # what the run's board file did to the read: counts only
    return doc, None


# ---- amd: stand-ins for three AdvancedMD screens ---------------------------------------------------------------------------------------
def prev_month_day(day):
    """the same day number one month earlier (the month's last day when that month is shorter)"""
    y, m = (day.year, day.month - 1) if day.month > 1 else (day.year - 1, 12)
    last = ((datetime.date(y, m, 28) + 4 * DAY).replace(day=1) - DAY).day
    return datetime.date(y, m, min(day.day, last))


def payments_by_day(c):
    """what the runs posted, by Eastern day: summary.posted.pay of every live run report, one per run stamp"""
    out, seen = {}, set()
    for r in sorted(c.reports, key=lambda r: r["name"]):
        posted = r["summary"].get("posted"); pay = num(posted.get("pay")) if isinstance(posted, dict) else None
        if not r["live"] or pay is None or r["key"] in seen: continue
        seen.add(r["key"]); d = et_day(r["t"]); out[d] = out.get(d, 0.0) + pay
    return out


def window_sum(by_day, lo, hi):
    """the sum of a {day: value} over the days lo..hi; None when no day in the window is recorded"""
    vals = [v for d, v in by_day.items() if lo.isoformat() <= d <= hi.isoformat()]
    return sum(vals) if vals else None


def build_submissions(c):
    if c.subs is None: return None
    days = days_between(c.today_d - 13 * DAY, c.today_d)
    n = [c.subs[d][0] if d in c.subs else None for d in days]; usd = [c.subs[d][1] if d in c.subs else None for d in days]
    total = round(sum(v for v in usd if v is not None), 2); posted = window_sum(payments_by_day(c), as_date(days[0]), c.today_d)
    return {"from": days[0], "to": days[-1], "claims": sum(v for v in n if v is not None), "dollars": total, "expected": round(total * TARGETS["expected_share"], 2),
            "posted": None if posted is None else round(posted, 2), "as_of": iso(c.subs_seen), "source": "ours", "note": NOTE_SUBS, "days": {"d": days, "n": n, "usd": usd}}


def build_efficiency(c):
    if c.entered is None: return None
    months = []
    for first in (prev_month_day(c.today_d).replace(day=1), c.today_d.replace(day=1)):
        key = first.isoformat()[:7]; spans = {"service_received": [], "service_posted": [], "received_posted": []}
        for pd, d, _fee, file, start_up in c.entered:
            if start_up or not pd or pd[:7] != key: continue        # the one-time start-up load is not a month's work
            p, s = as_date(pd), as_date(d); f = as_date("%s-%s-%s" % (file[:4], file[4:6], file[6:8])) if re.fullmatch(r"\d{8}", file) else None
            for name, a, b in (("service_received", s, f), ("service_posted", s, p), ("received_posted", f, p)):
                if a and b and 0 <= (b - a).days <= 365: spans[name].append((b - a).days)   # a span of more than a year is a mistyped date, not a delay
        cell = {k: (round(sum(v) / float(len(v)), 1) if v else None) for k, v in spans.items()}
        months.append({"label": MONTHS[first.month - 1], "service_received": cell["service_received"], "service_posted": cell["service_posted"],
                       "service_billed": None, "received_posted": cell["received_posted"], "posted_billed": None})
    newest = max((t for t in (batch_time(b) for b in c.batches) if t), default=None)
    return {"as_of": iso(newest), "source": "ours", "note": NOTE_EFF, "months": months}


def days_in_ar(total, entered, end):
    """the back end's formula (metrics_compute.py): total A/R / (charges of the last 90 days / 90), with the feed's fees by date of
    service as the charges. When the feed does not reach back 90 days the days it does cover are used (never fewer than 30); a handful
    of visits dated long before the feed began (the earliest 1 in 100) do not stretch that window."""
    dated = sorted((as_date(d), fee) for _pd, d, fee, _file, _start_up in entered if as_date(d) and as_date(d) <= end)
    if total is None or not dated: return None
    start = max(end - 89 * DAY, dated[len(dated) // 100][0]); span = (end - start).days + 1
    charges = sum(fee for d, fee in dated if d >= start)
    return round(total / (charges / float(span)), 1) if span >= 30 and charges > 0 else None


def ar_before(c, day):
    """the open insurance balance a run recorded on or up to 7 days before an Eastern day (summary.outstanding.total); None when none did"""
    lo, hi = (day - 7 * DAY).isoformat(), day.isoformat(); best = None
    for r in c.reports:
        o = r["summary"].get("outstanding"); v = num(o.get("total")) if isinstance(o, dict) else None
        if v is not None and lo <= et_day(r["t"]) <= hi: best = v
    return best


def ar_latest(c):
    """the open insurance balance of reports/button/outstanding_latest.json - only while the file itself says it is of the last 7 days
    (the Eastern day of its `at`, else its `as_of` day): nothing promises the file is fresh, and an old total must not stand as today's"""
    j = load(os.path.join(c.repo, "reports", "button", "outstanding_latest.json"))
    if not isinstance(j, dict) or j.get("schema") != "outstanding-claims/1": return None
    t = parse_time(j.get("at")); day = et_day(t) if t else (j.get("as_of") if as_date(j.get("as_of")) else None)
    return num(j.get("total")) if day and (c.today_d - 7 * DAY).isoformat() <= day <= c.today else None


def build_financial(c):
    today = c.today_d; then = prev_month_day(today); cur0, then0 = today.replace(day=1), then.replace(day=1)
    val = {k: (None, None) for k, _label in FIN_LABELS}
    ar = ar_latest(c)
    if ar is None: ar = ar_before(c, today)
    ar_then = ar_before(c, then); val["total_ar"] = (ar, ar_then)
    now_r = c.readings[-1] if c.readings else None; then_r = reading_before(c.readings, then)
    for key, col in (("unbilled", "unbilled"), ("excluded", "exclusions")):
        val[key] = (now_r["vals"][col] if now_r else None, then_r["vals"][col] if then_r else None)
    if c.entered is not None:
        def entered_in(lo, hi):                                     # without the one-time start-up load: it would make every later month look like a collapse
            return [fee for pd, _d, fee, _file, start_up in c.entered if pd and not start_up and lo.isoformat() <= pd <= hi.isoformat()]
        a, b = entered_in(cur0, today), entered_in(then0, then)
        val["encounters"] = (len(a), len(b)); val["charges"] = (sum(a), sum(b))
        val["days_in_ar"] = (days_in_ar(ar, c.entered, today), days_in_ar(ar_then, c.entered, then))
    pays = payments_by_day(c); val["payments"] = (window_sum(pays, cur0, today), window_sum(pays, then0, then))
    rows = []
    for key, label in FIN_LABELS:
        cur, prev = val[key]; unit = "days" if key == "days_in_ar" else ("count" if key in ("unbilled", "excluded", "encounters") else "usd")
        pct = round((cur - prev) / float(prev) * 100.0, 1) if cur is not None and prev is not None and prev > 0 else None
        rows.append({"key": key, "label": label, "cur": None if cur is None else (int(cur) if unit == "count" else round(float(cur), 1 if unit == "days" else 2)), "pct": pct, "unit": unit})
    return {"thru": c.today, "prev_label": MONTHS[then.month - 1], "cur_label": MONTHS[today.month - 1], "source": "ours", "note": NOTE_FIN, "rows": rows}


def build_amd(c):
    parts = {"submissions": c.guard("the claim submissions", lambda: build_submissions(c), None, "amd_part"),
             "efficiency": c.guard("the efficiency grid", lambda: build_efficiency(c), None, "amd_part"),
             "financial": c.guard("the financial tiles", lambda: build_financial(c), None, "amd_part")}
    if c.entered is None: c.note("amd_part")
    if all(v is None for v in parts.values()): return None
    return dict(parts, schema="ehpa-dashboard-amd/1")


# ---- cred: the one next credentialing task ---------------------------------------------------------------------------------------------
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
TIER_KIND = {"1a": "cutoff", "1b": "credential", "2": "payer", "3": "overdue", "4": "dated", "5": "undated"}
CARD_NO_NAME, CUTOFF_NO_TITLE = "Credentialing card", "Calendar item"  # what stands in for a card with no name or id that may be shown, and for a calendar entry whose title is refused
KIND_WORD_RE = re.compile(r"^[a-z][a-z_-]{0,23}\Z")                 # a calendar entry's kind is kept only as ONE plain small word (nothing after it, not even a line break); anything else reads "other"
NOT_ON_FILE_RE = re.compile(r"(?i)\bnot on file\.?\Z")              # a dueNote that only says something is "not on file" is the board's own stock remark, not a next step


def load_skips(repo):
    j = load(os.path.join(repo, "practices", "ehpa", "dashboard_skip.json"))
    if not isinstance(j, dict) or not isinstance(j.get("cred_skip"), list): return None
    return [str(x.get("match") or "").strip().lower() for x in j["cred_skip"] if isinstance(x, dict) and str(x.get("match") or "").strip()]


def alert_codes(v):
    """the payer codes of a card's payment alert, sorted: run_alerts.py writes the alert as an object keyed by payer code. Anything
    else - missing, empty, not an object - is no alert. Only the codes are taken, never the amounts the alert carries."""
    return sorted(str(k) for k in v) if isinstance(v, dict) else []


def load_cards(path):
    """the JSON of a card list WITHOUT any field named `need`, at any depth: the reader drops it while it reads, so that text is
    never held, looked at or passed on; None when the file is missing or broken"""
    try:
        with open(path, encoding="utf-8-sig") as fh: return json.load(fh, object_pairs_hook=lambda pairs: {k: v for k, v in pairs if k != "need"})
    except Exception: return None


def read_cred_rows(path):
    """(the cards of cred_board_rows.json, when the file was written): a list, or {"rows" / "cards": [...]}, or {card id: card};
    (None, None) when the file cannot be read. Of each card only the id, the name, the date, whose step it is, the payer codes of
    its payment alert and - when the list carries one - its dueNote are kept; `need` is dropped while the file is read."""
    j = load_cards(path)
    if isinstance(j, dict):
        inner = next((j[k] for k in ("rows", "cards") if isinstance(j.get(k), list)), None)
        j = inner if inner is not None else [dict(v, id=v.get("id") or k) for k, v in j.items() if isinstance(v, dict)]
    if not isinstance(j, list): return None, None
    out = []
    for r in j:
        if not isinstance(r, dict): continue
        card = {"id": str(r.get("id") or ""), "name": r.get("name"), "due": r.get("due"), "alert": alert_codes(r.get("payment_alert"))}
        if "turn" in r: card["turn"] = r.get("turn")
        if isinstance(r.get("dueNote"), str): card["note"] = r["dueNote"]
        out.append(card)
    return out, datetime.datetime.fromtimestamp(int(os.path.getmtime(path)), UTC)


def cred_copy(c):
    """({card id: card}, when the copy was last brought up to date - its newest finished copy run, never earlier than its newest
    card) - the credentialing cards as the database's copy of the board holds them: id, name, dueNote, whose step, the date and the
    payer codes of a payment alert; (None, None) when the database cannot say or holds none. The question never selects `need`."""
    out, when = {}, None
    for r in c.neon.ask("cred_cards") or []:
        if len(r) < 5 or not str(r[0] or "").strip(): continue
        codes = r[5] if len(r) > 5 else None
        if isinstance(codes, str):
            try: codes = json.loads(codes)
            except ValueError: codes = None
        out[str(r[0])] = {"id": str(r[0]), "name": r[1], "note": r[2] if isinstance(r[2], str) else None, "turn": r[3], "due": r[4],
                          "alert": sorted(str(k) for k in codes) if isinstance(codes, list) else []}
        t = parse_time(r[6]) if len(r) > 6 else None
        if t and (when is None or t > when): when = t
    return (out or None), when


def card_map(repo):
    """payer code -> Credentialing Board card id: CARD_FOR of scripts/helpers/run_alerts.py - the ONE copy of that map in the
    repository -, READ as text (the helper is never run or imported); None when it cannot be read - then every payer code counts
    as not listed there"""
    try:
        with open(os.path.join(repo, "scripts", "helpers", "run_alerts.py"), encoding="utf-8") as fh: tree = ast.parse(fh.read())
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CARD_FOR" for t in node.targets):
                m = ast.literal_eval(node.value)
                if isinstance(m, dict) and m: return {str(k): str(v) for k, v in m.items()}
    except (OSError, ValueError, SyntaxError, RecursionError, MemoryError): pass
    return None


def stuck_by_card(c, cards, pool):
    """{card id: {"usd", "runs", "last_paid", "oldest", "payers", "of"}} for the cards of the pool whose payer the LIVE payer tracker
    in Neon shows as stopped or never paid: the dollars billed and unpaid 45+ days, in how many claim runs, when a payer last paid
    (the latest of them), the oldest unpaid day, how many of the card's payers stopped and how many payers the card stands for
    (the codes CARD_FOR gives it - never fewer than the ones that stopped). None when Neon cannot say - the amounts a card
    carries in its own payment alert are never used in their place. A payer code belongs to the card run_alerts.py gives it
    (CARD_FOR, else pay-alert-<code>); when no card on the board has that id, to the card that carries the code in its own
    payment alert. A row whose dollars no payer can owe (above PAYER_USD_MAX) is a broken row: it is left out and a fixed note
    says a payer may be missing."""
    rows = c.neon.ask("payer_stuck")
    if rows is None: return None
    cmap = card_map(c.repo)
    if cmap is None: c.note("cred_map")
    ids = {r["id"] for r in cards}; own = {}
    for r in cards:
        for code in r["alert"]: own.setdefault(code, r["id"])
    out, codes, elsewhere = {}, 0, 0
    for r in rows:
        code = str(r[0] if r else "").strip()
        if not code or (len(r) > 2 and str(r[2] or "").strip().upper() not in ("WARNING", "NEVER PAID")): continue
        codes += 1; cid = (cmap or {}).get(code) or "pay-alert-" + re.sub(r"[^a-z0-9]", "", code.lower())
        if cid not in ids: cid = own.get(code, cid)
        if cid not in pool: elsewhere += 1; continue                # its card is not on William's step (or not on the board at all)
        usd = dollars(r[1]) if len(r) > 1 else None; runs = whole(r[3]) if len(r) > 3 else None
        if usd is not None and usd > PAYER_USD_MAX: c.note("cred_payer_row"); continue
        oldest = as_date(str(r[4] or "")[:10]) if len(r) > 4 else None; paid = as_date(str(r[5] or "")[:10]) if len(r) > 5 else None
        p = out.setdefault(cid, {"usd": 0.0, "runs": 0, "last_paid": None, "oldest": None, "payers": 0, "of": sum(1 for v in (cmap or {}).values() if v == cid)})
        p["usd"] = round(p["usd"] + max(usd or 0.0, 0.0), 2); p["runs"] += max(min(runs or 0, 999999), 0); p["payers"] += 1; p["of"] = max(p["of"], p["payers"])
        if paid and (p["last_paid"] is None or paid > p["last_paid"]): p["last_paid"] = paid
        if oldest and (p["oldest"] is None or oldest < p["oldest"]): p["oldest"] = oldest
    c.facts["cred_dollars"] = {"payer_codes": codes, "cards_not_paying": len(out), "codes_elsewhere": elsewhere, "card_map": len(cmap) if cmap else 0}
    return out


def read_calendar(path):
    """(the entries of a run's read of the Enrollment and Contracts Calendar's collection "entries", when it was read - the newest
    file's time): a folder of <entry id>.json (or its entries/ sub-folder), or one JSON file holding a list, {entry id: entry} or
    {"entries": either of the two}; ([], None) when there is nothing to read. A file that says itself when the calendar was read
    ("read_at", beside "entries") is as old as it says, whatever the file's own time. Only an entry's date, title, kind, who and
    done are ever looked at."""
    rows, newest, said = [], None, None

    def bare(e):                                                    # an export line wraps the entry in "data"
        return e["data"] if not any(k in e for k in ("date", "title", "kind")) and isinstance(e.get("data"), dict) else e

    def seen(p):
        nonlocal newest
        t = os.path.getmtime(p); newest = t if newest is None or t > newest else newest
    if os.path.isdir(path):
        d = os.path.join(path, "entries") if glob.glob(os.path.join(glob.escape(path), "entries", "*.json")) else path
        for p in sorted(glob.glob(os.path.join(glob.escape(d), "*.json"))):
            j = load(p)
            if isinstance(j, dict): rows.append(bare(j)); seen(p)
    elif os.path.isfile(path):
        data = load(path); seen(path)
        if isinstance(data, dict) and isinstance(data.get("entries"), (dict, list)): said = parse_time(data.get("read_at")); data = data["entries"]
        rows = [bare(e) for e in (list(data.values()) if isinstance(data, dict) else data if isinstance(data, list) else []) if isinstance(e, dict)]
    return rows, said or (datetime.datetime.fromtimestamp(int(newest), UTC) if newest is not None else None)


def cutoff_title(title):
    """a calendar entry's title as it may be shown: without the characters nobody sees, on one line, a leading "William - "
    dropped, at most 160 characters; the fixed words "Calendar item" when it is longer than 500 characters or the strict scrub
    refuses it"""
    t = re.sub(r"\s+", " ", visible(title)).strip() if isinstance(title, str) else ""
    if not t or len(t) > 500 or strict_unsafe(t): return CUTOFF_NO_TITLE
    return clip(re.sub(r"^William\s*[-–—]\s*", "", t)) or CUTOFF_NO_TITLE


def hard_stops(entries, today):
    """the hard cutoffs among calendar entries, from `today` on: [{"date", "title", "kind"}] by date and title, the nearest
    CUTOFFS_KEPT. An entry counts when it is not done, not Claude's, carries a date written YYYY-MM-DD and is of kind "deadline"
    or says LAST DAY, EXPIRES or ENDS in its title (capitals as written). Its title is scrubbed here and its kind kept only as
    one plain small word - nothing else of an entry goes any further."""
    out = []
    for e in entries:
        day = str(e.get("date") or "").strip(); title = visible(e["title"]) if isinstance(e.get("title"), str) else ""
        kind = e.get("kind").strip().lower() if isinstance(e.get("kind"), str) else ""; done = e.get("done")
        if isinstance(done, str): done = done.strip().lower() not in ("", "false", "no", "0")
        if not as_date(day) or day < today or done or str(e.get("who") or "").strip().lower() == "claude": continue
        if kind != "deadline" and not CUTOFF_TITLE_RE.search(title): continue
        out.append({"date": day, "title": cutoff_title(title), "kind": kind if KIND_WORD_RE.match(kind) else "other"})
    return sorted(out, key=lambda x: (x["date"], x["title"], x["kind"]))[:CUTOFFS_KEPT]


def carried_stops(old, now, today):
    """(the hard cutoffs the stored copy of this document keeps, when its calendar was read) while that read is at most 3 days old;
    (None, None) when there is nothing to carry. Each one is tested again: a day that has passed drops out, and a title goes
    through the scrub once more."""
    if not isinstance(old, dict) or not isinstance(old.get("cutoffs"), list): return None, None
    t = parse_time(old.get("cutoffs_as_of"))
    if not t or t > now or now - t > CUTOFFS_MAX_AGE: return None, None
    out = []
    for x in old["cutoffs"]:
        if not isinstance(x, dict) or not isinstance(x.get("date"), str) or not as_date(x["date"]) or x["date"] < today: continue
        kind = x.get("kind") if isinstance(x.get("kind"), str) and KIND_WORD_RE.match(x["kind"]) else "other"
        out.append({"date": x["date"], "title": cutoff_title(x.get("title")), "kind": kind})
    return sorted(out, key=lambda x: (x["date"], x["title"], x["kind"]))[:CUTOFFS_KEPT], t


def cutoffs_for(c, calendar, stored):
    """(the hard cutoffs from today on, where they come from - "read now", "carried" or None -, when the calendar was read). The
    run's own read (--calendar) when it holds an entry that can be read and is at most 3 days old; else what the stored copy of
    this document carries; else none, with the fixed note that the calendar was not read."""
    if calendar:
        entries, when = c.guard("the calendar read", lambda: read_calendar(calendar), ([], None))
        usable = [e for e in entries if isinstance(e.get("title"), str) and as_date(str(e.get("date") or "").strip())]
        if not usable or when is None: c.note("cred_calendar_read"); c.remark("calendar_none")
        elif c.now - when > CUTOFFS_MAX_AGE: c.note("cred_calendar_old"); c.remark("calendar_old")
        else: return hard_stops(usable, c.today), "read now", min(when, c.now)
    old, when = c.guard("the stored cutoffs", lambda: carried_stops((stored or {}).get("cred"), c.now, c.today), (None, None))
    if old is not None: return old, "carried", when
    c.note("cred_calendar"); return [], None, None


def card_in_title(title, pool, stopped=()):
    """the card of the pool a calendar title is about: the one whose name stands in the title as whole words, capitals aside - the
    longest name when several do (a name shorter than 3 characters names nothing). When no name does, a card whose payer is not
    paying (its id in `stopped`) is also found by ONE of the names it stands for - a piece of its name between "/", "(" and ")"
    of NAME_PIECE_MIN characters or more (a name with one slash has two pieces) - when that piece stands in the title as whole
    words and in no other card's name: the longest such piece. None when nothing fits."""
    def inside(words, text): return len(words) <= len(text) and re.search(r"(?<![A-Za-z0-9])" + re.escape(words) + r"(?![A-Za-z0-9])", text, re.I) is not None
    best = None
    for p in pool:
        name = p["name"]
        if len(name) >= 3 and (best is None or len(name) > len(best["name"])) and inside(name, title): best = p
    if best is not None: return best
    size = 0
    for p in pool:
        if p["id"] not in stopped or len(p["name"]) > 500: continue
        for piece in (x.strip() for x in re.split(r"[/()]", p["name"])):
            if len(piece) >= max(NAME_PIECE_MIN, size + 1) and inside(piece, title) and not any(inside(piece, q["name"]) for q in pool if q is not p): best, size = p, len(piece)
    return best


def in_days(n): return "today" if n == 0 else "tomorrow" if n == 1 else "in %s" % plural(n, "day")


def build_cred(c, cred_rows, calendar=None, stored=None):
    skips = load_skips(c.repo)
    if skips is None: c.note("cred_skip"); return None, "could not be built"
    # ---- the cards: this run's own list when it is one (name, date, whose step, payment alert), with the database's copy for the
    # dueNote of the same card; the database's copy alone when no list was accepted
    listed, written = None, None
    if cred_rows:
        got, when = c.guard("the credentialing rows", lambda: read_cred_rows(cred_rows), (None, None))
        if not got: c.note("cred_rows_read"); c.remark("cred_none")
        elif not any("turn" in r for r in got): c.note("cred_rows_turn"); c.remark("cred_turn")     # the Billing Button's list of the same name: every finished card would count as open
        elif when is None or c.now - when > CRED_ROWS_MAX_AGE: c.note("cred_rows_old"); c.remark("cred_old")   # not this run's read: the state bundle carries the file from run to run
        else: listed, written = got, min(when, c.now)
    copy, copied = c.guard("the credentialing copy", lambda: cred_copy(c), (None, None))
    # the run's own read is of now (it was accepted only as this run's: fresh, with a turn on its cards); the database's copy is as
    # old as its last copy run. A stored cred document is as new as the call that built it.
    if listed:
        cards = [dict(r, note=r["note"] if "note" in r else ((copy or {}).get(r["id"]) or {}).get("note")) for r in listed]
        source, as_of, basis = "card list", written, c.now
        # a list with no dueNote of its own while the database's copy could not be asked for them: nothing says which cards William dropped
        if not copy and c.neon.reads.get("cred_cards") != "ok" and not any("note" in r for r in listed): c.note("cred_dropped"); c.remark("cred_notes")
    elif copy: cards = list(copy.values()); source, as_of, basis = "database copy", copied, copied
    else:
        c.note("cred_none"); return None, ("database not reachable" if c.neon.failed and not cred_rows else "no source")
    if basis: c.basis["cred"] = basis
    cards.sort(key=lambda r: r["id"])
    # ---- the pool: the cards on William's step, without the dropped ones and the ones his skip list names
    soon = (c.today_d + CUTOFF_DAYS * DAY).isoformat(); pool, dropped, skipped, withheld, unreadable = [], 0, 0, 0, 0
    for r in cards:
        if str(r.get("turn") or "").strip().lower() != "william": continue
        # the three texts are read without the characters nobody sees - before "Dropped" is looked for, and before the scrub
        note = re.sub(r"\s+", " ", visible(r["note"])).strip() if isinstance(r.get("note"), str) else ""
        if note.lower().startswith("dropped"): dropped += 1; continue
        name = re.sub(r"\s+", " ", visible(r["name"])).strip() if isinstance(r.get("name"), str) else ""
        if any(x in (name or r["id"]).lower() for x in skips): skipped += 1; continue      # William's skip list: never picked, never counted
        shown = clip(name) if name and len(name) <= 500 and not strict_unsafe(name) else None
        if name and not shown: withheld += 1                        # a name the strict scrub refuses: the card stays, its id stands in
        if not shown:
            own_id = visible(r["id"][:200]).strip()
            shown = own_id if own_id and len(r["id"]) <= 80 and not strict_unsafe(own_id) else CARD_NO_NAME
        written_due = str(r.get("due") or "").strip(); day = written_due if as_date(written_due) else None
        if written_due and not day: unreadable += 1                 # a deadline not written YYYY-MM-DD counts as none - and leaves a trace in summary.json
        # a card that carries a payment alert never has a deadline: its date is run_alerts.py's "alert day plus 7", a day to look again
        pool.append({"id": r["id"], "name": name, "title": shown, "due": None if r["alert"] else day, "note": note, "alert": bool(r["alert"])})
    stuck = c.guard("the payer tracker", lambda: stuck_by_card(c, cards, {p["id"] for p in pool}), None)
    if stuck is None: c.note("cred_payers")                         # no live dollars: the cards that carry a payment alert are the payers not paying, with no dollar figure
    # the cards whose payer is not paying: by the live tracker - or, when it cannot be asked, the cards that carry a payment alert
    stopped = set(stuck) if stuck is not None else {p["id"] for p in pool if p["alert"]}
    stops, cal_source, cal_at = cutoffs_for(c, calendar, stored)
    # ---- the groups, in order: 1a hard cutoffs and 1b own credentials as ONE list by date (a cutoff first on a tie), 2 the payers
    # not paying by live dollars, 3 the other overdue cards, 4 the cards dated ahead, 5 the cards with no date
    first = []
    for s in stops:
        if s["date"] <= soon:
            first.append(((s["date"], 0, s["title"].lower()), {"tier": "1a", "date": s["date"], "title": s["title"], "card": card_in_title(s["title"], pool, stopped) if s["title"] != CUTOFF_NO_TITLE else None}))
    for p in pool:
        if p["id"] in OWN_CREDENTIALS and p["due"] and p["due"] <= soon: first.append(((p["due"], 1, p["id"]), {"tier": "1b", "date": p["due"], "title": p["title"], "card": p}))
    members = [m for _key, m in sorted(first, key=lambda x: x[0])]; placed = {m["card"]["id"] for m in members if m["tier"] == "1b"}
    # the payers not paying: the most live dollars first; with no live dollars (the tracker could not be asked) in the order of their ids
    paying = sorted((p for p in pool if p["id"] in stopped), key=lambda p: (-stuck[p["id"]]["usd"] if stuck is not None else 0, p["id"]))
    left = [p for p in pool if p["id"] not in placed and p["id"] not in stopped]

    def payer_title(p):
        """"<name> is not paying" - or, when the card stands for more payers than stopped, how many of them did"""
        pay = stuck.get(p["id"]) if stuck is not None else None
        if not pay or pay["payers"] >= pay["of"]: return p["title"] + " is not paying"
        return "%s: %d of its %d payers %s not paying" % (p["title"], pay["payers"], pay["of"], "is" if pay["payers"] == 1 else "are")
    for tier, group in (("2", [p for p in paying if p["id"] not in placed]),
                        ("3", sorted((p for p in left if p["due"] and p["due"] < c.today), key=lambda p: (p["due"], p["id"]))),
                        ("4", sorted((p for p in left if p["due"] and p["due"] >= c.today), key=lambda p: (p["due"], p["id"]))),
                        ("5", [p for p in left if not p["due"]])):
        members += [{"tier": tier, "date": p["due"], "title": payer_title(p) if tier == "2" else p["title"], "card": p} for p in group]
    order, told = [], set()
    for m in members:                                               # a card is not listed again after a hard cutoff that is about it
        cid = m["card"]["id"] if m["card"] else None
        if m["tier"] == "1a":
            if cid: told.add(cid)
        elif cid in told: continue
        order.append(m)

    def entry(m):
        pay = stuck.get(m["card"]["id"]) if stuck and m["card"] and m["tier"] in ("1a", "2") else None
        return {"title": m["title"], "usd_blocked": pay["usd"] if pay and pay["usd"] > 0 else None, "due": m["date"], "tier": m["tier"]}

    def why(m):                                                     # ONE sentence, made here from numbers and dates
        t = m["tier"]; day = as_date(m["date"]) if m["date"] else None; n = (day - c.today_d).days if day else None
        if t == "1a": return "Hard cutoff %s, %s %d/%d." % (in_days(n), WEEKDAYS[day.weekday()], day.month, day.day)
        if t == "1b": return "Your own credential is due %s, %s." % (in_days(n), us_day(day)) if n >= 0 else "Your own credential is overdue by %s, due %s." % (plural(-n, "day"), us_day(day))
        if t == "2":
            if stuck is None: return WHY_PAYER_UNREAD               # the card carries a payment alert; what is stuck could not be read - no amount of the alert stands in
            pay = stuck[m["card"]["id"]]; part = pay["payers"] < pay["of"]; who = "" if not part else "that payer " if pay["payers"] == 1 else "those payers "
            head = "Not paying: %s unpaid 45+ days, %s billed" % (plural(pay["runs"], "claim run"), money(pay["usd"])) if pay["runs"] or pay["usd"] else "Not paying: nothing unpaid 45+ days yet"
            return head + ("; %slast paid %s." % (who, us_day(pay["last_paid"])) if pay["last_paid"] else "; %snever paid." % who)
        if t == "3": return "Overdue by %s." % plural(-n, "day")
        if t == "4": return "Due today, %s." % us_day(day) if n == 0 else "Due %s." % us_day(day)
        return "No date on file."

    def step(m):                                                    # the next step William wrote on the card - only after the strict scrub; else a fixed sentence
        card = m["card"]
        # a note longer than NOTE_MAX is not shown (and not handed to the scrub), nor is the board's stock remark "... not on file"
        if card and card["note"] and len(card["note"]) <= NOTE_MAX and not NOT_ON_FILE_RE.search(card["note"]) and not strict_unsafe(card["note"]): return clip_words(card["note"])
        return NEXT_STEP_CALENDAR if not card else NEXT_STEP_PAYER if card["id"] in stopped else NEXT_STEP_BOARD
    nxt = None
    if order:
        m = order[0]; nxt = dict(entry(m), why=why(m), next_step=step(m), url=CRED_URL if m["card"] else CALENDAR_URL, kind=TIER_KIND[m["tier"]])
    # the two counts of payers not paying are LIVE numbers: empty (never 0) when the tracker could not be asked
    counts = {"overdue": sum(1 for p in pool if p["due"] and p["due"] < c.today),
              "due_14": sum(1 for s in stops if s["date"] <= soon) + sum(1 for p in pool if p["due"] and c.today <= p["due"] <= soon),
              "open": len(pool), "not_paying": len(paying) if stuck is not None else None,
              "usd_not_paying": round(sum(stuck[p["id"]]["usd"] for p in paying) + 0.0, 2) if stuck is not None else None}
    pick = order[0] if order else None; oldest = stuck[pick["card"]["id"]]["oldest"] if pick and pick["tier"] == "2" and stuck is not None else None
    c.facts["cred"] = dict({"source": source, "cards": len(cards), "pool": len(pool), "dropped": dropped, "skipped_by_rule": skipped, "withheld": withheld,
                            "deadlines_unreadable": unreadable, "dollars": "payer tracker" if stuck is not None else "not read",
                            "calendar": cal_source or "not read", "cutoffs": len(stops), "listed": len(order),
                            "pick": {"tier": pick["tier"], "kind": TIER_KIND[pick["tier"]], "oldest_unpaid": oldest.isoformat() if oldest else None} if pick else None},
                           **c.facts.pop("cred_dollars", {}))
    return {"schema": "ehpa-dashboard-cred/1", "next": nxt, "then": [entry(m) for m in order[1:3]], "counts": counts, "cutoffs": stops, "cutoffs_as_of": iso(cal_at),
            "source": {"cards": source, "cards_as_of": iso(as_of), "payers": "live" if stuck is not None else None, "calendar": cal_source}}, None


# ---- what changed since the copy Neon holds --------------------------------------------------------------------------------------------
def canon(x):
    """a value in one form, whatever wrote it: whole floats as integers, the rest to 6 places (a float that is not a number at all -
    only a broken stored copy can hold one - as its text, so that the comparison never fails on it)"""
    if isinstance(x, dict): return {str(k): canon(v) for k, v in x.items()}
    if isinstance(x, list): return [canon(v) for v in x]
    if isinstance(x, float):
        if x != x or abs(x) == float("inf"): return str(x)
        return int(x) if x == int(x) else round(x, 6)
    return x


def content(doc):
    """what a document says, without the two fields every call changes (its stamp and its time)"""
    return compact(canon({k: v for k, v in doc.items() if k not in ("stamp", "at")}))


def read_stored(c):
    """the newest copy of each document Neon holds: {collection: body}; None when Neon cannot say. A copy that cannot be read -
    broken, or nested deeper than any document is - is left out, never an error."""
    rows = c.neon.ask("stored")
    if rows is None: return None
    out = {}
    for r in rows:
        try: body = json.loads(r[1]) if isinstance(r[1], str) else r[1]
        except (ValueError, IndexError, RecursionError, MemoryError): continue
        if isinstance(body, dict): out[str(r[0])] = body
    return out


SKIP_SAME, SKIP_NEWER = "unchanged", "stored copy is newer"


def why_write(c, name, doc, stored, force):
    """why a document is written - or one of the two reasons it is skipped (SKIP_SAME, SKIP_NEWER). When in doubt, it is written."""
    if force: return "forced"
    if stored is None: return "no comparison"
    old = stored.get(name)
    if not old: return "first copy"
    t = parse_time(old.get("at"))
    if not t or t > c.now: return "no comparison"
    read = parse_time(old.get("as_of")); seen = read or t           # the time of the read the stored copy was built from: its as_of, else when it was built
    if name == "cred":                                              # a stored task built from the database's copy is as new as that copy, not as the call that built it:
        src = old.get("source") if isinstance(old.get("source"), dict) else {}     # a later call from the same copy (a calendar read, changed payer dollars) must be able to replace it
        if src.get("cards") == "database copy": seen = parse_time(src.get("cards_as_of")) or seen
    if seen > c.now: return "no comparison"                         # a read time ahead of the clock is a broken file time: it must not hold the page still
    if name == "lists" and c.lists_from_copy and read == t and c.now - t <= PROJECTION_HOLD and (c.board_sync is None or c.board_sync <= t):
        return SKIP_NEWER                                           # lists a run built WITH its board file (as_of equals at) stand until the copy shows the board has loaded run files since
    basis = c.basis.get(name)                                       # the time of the board read this document was built from (lists, cred)
    if basis is not None and seen > basis and (name != "cred" or et_day(t) == c.today): return SKIP_NEWER     # never back in time (the credentialing task counts days, so only within one day)
    if c.now - t > datetime.timedelta(hours=24): return "older than 24 hours"
    return SKIP_SAME if content(doc) == content(old) else "changed"


# ---- the command -----------------------------------------------------------------------------------------------------------------------
def build(a):
    stamp = norm_stamp(a.run)
    if not re.fullmatch(r"\d{4}-?\d{2}-?\d{2}T\d{4}Z", str(a.run).strip()) or not parse_time(stamp):
        raise Usage("--run takes a run stamp like 20261207T0639Z or 2026-12-07T0639Z")
    now = datetime.datetime.now(UTC).replace(microsecond=0)
    if a.now is not None:
        r = read_time(a.now)
        if not r or not r[1]: raise Usage("--now takes an ISO time in UTC, like 2026-12-07T06:39:00Z")
        now = r[0]
    if a.no_neon and a.neon_json: raise Usage("--no-neon and --neon-json exclude each other")
    url = DASHBOARD_URL if a.url is None else a.url.strip()
    if url and not re.match(r"^https://\S+$", url): raise Usage("--url takes the dashboard page's https link")
    repo = os.path.abspath(a.repo or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    ws = os.path.abspath(a.ws or DEFAULT_WS)
    out = os.path.abspath(a.out or os.path.join(ws, "outbox", "main_dashboard", str(a.run).strip()))     # the stamp as the run wrote it: the folder a run looks for is the folder that exists
    refusal = "%s is inside a git checkout; the dashboard's documents hold dollars and never go into the repository (it is public)"
    if inside_checkout(out) or inside_checkout(os.path.realpath(out)): raise Refused(refusal % out)
    canned = None
    if a.neon_json:
        canned = load(a.neon_json)
        if not isinstance(canned, dict): raise Usage("--neon-json takes a JSON file of canned answers, one row list per question")
    neon = Neon("off" if a.no_neon else ("file" if canned is not None else "tool"), repo, ws, canned)
    c = Call(stamp, str(a.run).strip(), a.routine, now, repo, ws, neon)
    try:                                                            # only the files this step writes for this stamp are cleared - a rebuild never leaves a stale document behind
        os.makedirs(out, exist_ok=True)
        for p in [os.path.join(out, "docs")] + [os.path.join(out, "docs", k) for k in COLLECTIONS]:      # a link planted in the folder must not lead a document into a checkout
            if inside_checkout(os.path.realpath(p)): raise Refused(refusal % p)
        for p in [os.path.join(out, "docs", k, stamp + ".json") for k in COLLECTIONS] + [os.path.join(out, "writes_1.json"), os.path.join(out, "summary.json")]:
            if os.path.lexists(p): os.unlink(p)
    except OSError:
        print("main_dashboard: nothing written (the output folder could not be written)"); return 0

    stored = c.guard("the stored copies", lambda: read_stored(c), None)     # the first question is the probe: if it fails, Neon is off for this call
    read_inputs(c)
    c.guard("the claim runs", lambda: read_claim_runs(c))
    empty_feed = {"newest_file": None, "last_ingest_at": None, "last_ingest_entered": None, "last_check_at": None, "last_check_result": None, "newest_dos": None}
    feed = c.guard("the feed block", lambda: feed_block(c), empty_feed, "feed")
    cols = c.guard("the four columns", lambda: columns_block(c), None, "columns")
    if cols is None: cols = {"at": None, "charge_review": None, "claim_inspector": None, "unbilled": None, "exclusions": None,
                             "trend": {"at": [], "charge_review": [], "claim_inspector": [], "unbilled": [], "exclusions": []}, "lines": []}
    procs = c.guard("the processes", lambda: processes(c), [], "processes")
    docs, skipped = {}, {}
    series = c.guard("the daily series", lambda: build_series(c), None, "series")
    lists, lists_why = c.guard("the board lists", lambda: build_lists(c, a.board_items, a.board_file), (None, "could not be built"), "lists")
    amd = c.guard("the AdvancedMD stand-ins", lambda: build_amd(c), None, "amd")
    cred, cred_why = c.guard("the credentialing task", lambda: build_cred(c, a.cred_rows, a.calendar, stored), (None, "could not be built"), "cred")
    for name, doc, why in (("series", series, "could not be built"), ("lists", lists, lists_why), ("amd", amd, "database not reachable" if neon.failed and c.entered is None else "could not be built"), ("cred", cred, cred_why)):
        if doc is None: skipped[name] = why or "could not be built"; continue
        if unsafe_text(doc): c.note("unsafe"); skipped[name] = "could not be built"; continue
        try: reason = why_write(c, name, doc, stored, a.force_all)
        except Exception as e:                                      # a stored copy nobody can compare with: when in doubt, write
            diag("the stored %s copy could not be compared (%s)" % (name, type(e).__name__)); reason = "no comparison"
        if reason in (SKIP_SAME, SKIP_NEWER):
            skipped[name] = reason
            # a calendar read a run handed over that ends in a task not written: the digest must be able to tell
            if name == "cred" and reason == SKIP_NEWER and (doc.get("source") or {}).get("calendar") == "read now": c.remark("calendar_newer")
        else: docs[name] = doc; c.facts.setdefault("written_because", {})[name] = reason
    if neon.slow: c.note("neon_slow")
    elif neon.failed: c.note("neon_off")
    elif neon.mode == "off": c.note("neon_unused")
    status = {"schema": "ehpa-dashboard-status/1", "by": BY[a.routine], "today": c.today, "feed": feed, "columns": cols, "processes": procs,
              "pages": [{"title": t, "url": u, "group": g} for t, u, g in PAGES], "targets": dict(TARGETS), "notes": list(c.notes)}
    docs["status"] = status
    written, entries = [], []
    for name in COLLECTIONS:
        if name not in docs: continue
        path = os.path.join(out, "docs", name, stamp + ".json")
        try: write_text(path, compact(dict(docs[name], stamp=stamp, at=iso(now))))
        except (OSError, ValueError) as e:
            diag("the %s document could not be written (%s)" % (name, type(e).__name__)); skipped[name] = "could not be built"; continue
        written.append(name); entries.append({"op": "set", "collection": name, "doc_id": stamp, "file_path": path})
    wfile = os.path.join(out, "writes_1.json")
    if written: write_text(wfile, json.dumps(entries, indent=0))
    last = c.readings[-1] if c.readings else None
    summary = {"schema": "ehpa-dashboard-summary/1", "version": VERSION, "stamp": stamp, "at": iso(now), "routine": a.routine, "today": c.today, "url": url,
               "out": out, "written": written, "skipped": skipped, "notes": list(c.notes), "remarks": list(c.remarks),
               "neon": {"state": neon.state(), "reads": {k: neon.reads.get(k, "not asked") for k in SQL}},
               "writes_file": wfile if written else None, "neon_copy": "python3 tools/db/neon_db.py load-docs --src %s --source %s" % (os.path.join(out, "docs"), NEON_SOURCE),
               "headline": {"columns": dict(last["vals"], at=iso(last["t"])) if last else None, "feed": feed, "processes": [p["key"] for p in procs],
                            "series_days": len(series["days"]["d"]) if series else 0,
                            "lists": {k: {"n": lists[k]["n"], "usd": lists[k]["usd"], "new": lists[k].get("new")} for k in lists if isinstance(lists[k], dict) and "n" in lists[k]} if lists else None,
                            "cred": cred["counts"] if cred else None, "facts": {k: v for k, v in c.facts.items() if k in ("lists", "cred", "written_because")},
                            "feed_registers_unreadable": c.bad_batches,
                            "feed_batches_missing": {"n": len(c.gap), "stamps": c.gap[:10]}}}     # sent to the Practice Database page, no register on main (stamps only)
    try: write_text(os.path.join(out, "summary.json"), json.dumps(summary, sort_keys=True, indent=1, default=str))
    except (OSError, ValueError): diag("summary.json could not be written")
    tail = " ; skipped " + ", ".join("%s (%s)" % (k, skipped[k]) for k in COLLECTIONS if k in skipped) if skipped else ""
    tail += "".join(" ; " + r for r in c.remarks)                   # an input the run handed over that was not used: the digest must be able to tell
    page = " ; page %s" % url if url else " ; page url not set"
    if not written: print("main_dashboard: nothing written (no document could be written)%s" % tail); return 0
    print("main_dashboard: %d document(s) [%s] -> %s%s%s" % (len(written), ", ".join(written), wfile, tail, page))
    return 0


class Parser(argparse.ArgumentParser):
    def error(self, message): raise Usage(message)


def main(argv=None):
    p = Parser(prog="main_dashboard.py", description="Build the ehpa Main Dashboard's documents from files (and, read-only, Neon). See the header of this file.")
    sub = p.add_subparsers(dest="cmd")
    b = sub.add_parser("build", help="build the documents and the writes file for one run")
    b.add_argument("--run", required=True); b.add_argument("--routine", choices=ROUTINES, default="manual")
    b.add_argument("--out"); b.add_argument("--repo"); b.add_argument("--ws"); b.add_argument("--board-items"); b.add_argument("--board-file"); b.add_argument("--cred-rows"); b.add_argument("--calendar")
    b.add_argument("--no-neon", action="store_true"); b.add_argument("--neon-json"); b.add_argument("--now"); b.add_argument("--force-all", action="store_true"); b.add_argument("--url")
    try:
        a = p.parse_args(sys.argv[1:] if argv is None else argv)
        if a.cmd != "build": raise Usage("say what to do: build --run <run stamp>")
        return build(a)
    except Usage as e:
        print("main_dashboard: usage error - %s" % e); return 2
    except Refused as e:
        print("main_dashboard: REFUSED - %s" % e); return 2
    except Exception as e:                                          # nothing here may ever reach a billing run as a crash
        diag("stopped by an unexpected %s" % type(e).__name__)
        print("main_dashboard: nothing written (an unexpected error stopped the step: %s)" % type(e).__name__); return 0


if __name__ == "__main__":
    sys.exit(main())
