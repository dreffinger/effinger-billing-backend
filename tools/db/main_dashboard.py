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
#              board will show them once it has applied that file - the same cards its face-sheets e-mail counts.
#     amd    - stand-ins for three AdvancedMD screens no program of ours can read: the claims submitted in the last 14 days, the
#              claims-efficiency grid and the financial-health tiles. Every number is made from OUR OWN records and says so.
#     cred   - the ONE next credentialing task and three counts.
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
#     run, so its time is now. A process with no proof is left out rather than guessed. The face-sheets register of the run that is
#     still running lies in its workspace (it reaches main with the run's commit): both folders are read, the newer one counts.
#   - A board card is William's when its status says so (the board's own turnOf). Its list is the one the board page's own catOf()
#     gives it (boards/templates/tracker.html - the two are kept in step): first the card's own `cat` field when it names one of the
#     lists (the page's "Add a patient" form writes it; it is only ever compared with the list names, never copied); then, in the
#     rule_order of boards/templates/irb_categories.json - as shipped: the leading capitals of its 'need' through the file's label
#     map, then a work-queue denial card id -> Denials, then its 'ask'; and the file's default list, Billing Questions, when none answers.
#   - The run's own hand-backs count: --board-file (the run's board_updates_<stamp>.json) is applied to the run's saved read of the
#     board IN MEMORY, with the board page's own apply rules (scripts/helpers/board_apply.py of this clone - the very call
#     facesheets_needed.py makes for the e-mail), before the cards are counted. Such lists are as of this run (as_of equals at).
#   - The next credentialing task (William's rule): the most dollars blocked comes first, EXCEPT that a task due within 14 days or
#     overdue jumps ahead, earliest deadline first. The tasks are the open cards of the Credentialing Board; a card's dollars blocked
#     are what Neon's live payer tracker shows billed and unpaid 45 days or more at the payers of that card that stopped or never
#     paid (the card of a payer code is read - never run - from CARD_FOR in scripts/helpers/run_alerts.py).
#     The date on a PAYER-ALERT card is not a deadline: run_alerts.py writes "the alert day plus 7" on every such card as a day to
#     look again, so by the rule as worded it would always jump ahead and dollars - which only these cards have - would never decide
#     anything. Such a card (it carries a payment alert, or its payer is on the tracker's stopped / never-paid list) competes on
#     dollars; the real deadlines of the other cards still jump ahead. The three counts stay as the board shows them.
#     practices/ehpa/dashboard_skip.json names tasks never to pick. A card list handed over with --cred-rows is used only when it is
#     this run's read: written within the last 6 hours and with a turn on its cards (the Billing Button's list of the same name has
#     none - every finished card would count as open); otherwise the database's copy is used and a fixed note says so.
#   - Month against month leaves the one-time start-up load of the feed out (the batch whose stamp is not a run stamp): it would make
#     every later month look like a collapse. The charts and the days in A/R keep it, as the Census inputs page does.
#   - No patient data in any document: counts, dollars, dates, fixed labels and sentences this code composes from numbers. Free text of
#     a board card, a run headline or a run log is NEVER copied. The ONE text taken from a card is a credentialing card's NAME (a payer
#     or an enrollment, not a patient): a card whose name looks like patient data is skipped, not shown (the Monday scorecard's own
#     test), and the name is clipped to 160 characters. A card's next step is NOT copied - on the live board that text holds names
#     and sign-in hints - the page gets a fixed sentence and the link to the card's board.
#   - series, lists, amd and cred are written only when they differ from the newest copy Neon holds, when that copy is older than 24
#     hours, when Neon cannot be asked, or with --force-all. When in doubt it writes - with ONE exception, so that the page never goes
#     back in time: a run that has no board read of its own takes Neon's daily copy of the board, and a document built from that copy
#     does not replace a stored one built from a NEWER read (the lists by their as_of; the credentialing task while the stored one is
#     of today). Nor does it replace lists a run built WITH its own board file until the copy shows that the board has loaded run
#     files since (a card's syncAt later than those lists) - for two days at most. The line then says "stored copy is newer".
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
#        [--no-neon | --neon-json <file>] [--now <ISO UTC>] [--force-all] [--url <dashboard page url>]
#   --run          the run's stamp, 20261207T0639Z or 2026-12-07T0639Z; it names every document (always without dashes)
#   --repo         default: the clone this file sits in        --ws   default: /home/claude/unbilled
#   --out          default: <ws>/outbox/main_dashboard/<the stamp exactly as --run gave it>/ - the way practice_db.py names its folder,
#                  so the folder a run looks for is the folder that exists (the live stamps carry dashes)
#   --board-items  the run's own read of the Insurance Refresh Board's collection "items": a folder of <card id>.json (or its items/
#                  sub-folder), or one JSON file {card id: card} / {"items": ...} / a list of cards with an id
#   --board-file   the run's own board file (outbox/board_updates_<stamp>.json), complete as it is uploaded; used only with --board-items
#   --cred-rows    the cred_board_rows.json the cascade saves in its STEP 4b (never the Billing Button's file of that name)
#   --neon-json    a file of canned answers in place of Neon (the self-test): {"stored": [...], "claim_runs": [...], "items": [...],
#                  "cred_cards": [...], "payer_stuck": [...], "scorecard": [...]} - each value the row list neon_db.py sql would print
import argparse, ast, datetime, glob, importlib.util, json, os, re, subprocess, sys, tempfile, time

VERSION = "2026-12-07.3"
DASHBOARD_URL = ""                                                  # the ehpa Main Dashboard page - not published yet: put its https link HERE (--url overrides it)
BOARD_URL = "https://claude.ai/artifact/NXKjnsha2dTyGHsiB4k6zg"    # the Insurance Refresh Board
CRED_URL = "https://claude.ai/artifact/CmAo5e3hAouWyFEqwbdo4M"     # the Credentialing Board
BUTTON_TRIGGER = "trig_01S771Si8VJ8DvcwgHMHGYB5"                    # the ehpa Billing Button (nightly/live/README.md): a report that carries it is a press
NEON_SOURCE = "main_dashboard"                                      # the slug these documents carry in Neon raw.documents
DEFAULT_WS = "/home/claude/unbilled"
# the board page's own apply rules, written out in Python - of THIS clone (the one the step itself runs from), never of --repo
BOARD_APPLY = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts", "helpers", "board_apply.py")
LINE_VISITS_MAX = 999                                               # the most visits one columns line can stand for (the largest on record is 211; the shortest chart number has 4 digits)
COLUMN_COUNT_MAX = 9999                                             # the most visits a column can hold (the largest on record is 266); a visit number has 8 digits
CRED_ROWS_MAX_AGE = datetime.timedelta(hours=6)                     # a card list older than this is not this run's read (the state bundle carries the file from run to run)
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
    ("Mandatory Approvals", "https://claude.ai/artifact/HuYd2bSm2NxkFgYRqra7wR", "billing"),
    ("Current Practice Census", "https://claude.ai/artifact/EWatrc9gtCpWLtCnMF46dj", "practice"),
    ("CCM Documentation Hub", "https://claude.ai/artifact/GSd9jcvXoBmxc9NkX2mWmR", "practice"),
    ("Credentialing Board", CRED_URL, "practice"),
    ("Enrollment and Contracts Calendar", "https://claude.ai/artifact/37wkJofFcchfjnrkAcYCLG", "practice"),
    ("Practice Optimization suite", "https://app.ehpa.dev/", "practice"),
    ("ehpa Home", "https://claude.ai/artifact/R6zTSimdzdGv9ZShvkG5GH", "practice"),
)
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FIN_LABELS = (("days_in_ar", "Days in A/R"), ("total_ar", "Total A/R"), ("unbilled", "Unbilled"), ("excluded", "Excluded"),
              ("encounters", "Encounters"), ("charges", "Charges"), ("payments", "Payments"), ("adjustments", "Adjustments"))
LABEL_PATTERN = r"^\s*([A-Z][A-Z0-9 '&/-]*?)\s*[(:]"                # a card's leading label: the capitals its 'need' starts with, up to the first ( or :
RULE_ORDER = ("denial_id", "by_label", "by_ask")                    # the three questions of the list rule, in the order BOTH sides fall back to (this file and the board page) when irb_categories.json carries no usable rule_order of its own
LIST_NAME_RE = re.compile(r"^[a-z][a-z0-9_-]*$")                    # a list's name as the board page takes it (it is a tab link): plain lower case, and never 'all' - the page's own tab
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
# the fixed notes of status.notes - a note is chosen by the code, never built from an error's own words
NOTES = {
    "feed": "The Claimocity feed block is incomplete: the feed registers could not be read.",
    "columns": "The four column counts are missing: no run report with a column reading could be read.",
    "processes": "Some back-end processes are left out: their records could not be read.",
    "series_feed": "The census series are empty: the feed registers could not be read.",
    "series_cascade": "The cascade series is empty: the cascade registers could not be read.",
    "series": "The daily series were not rebuilt in this call.",
    "feed_gap": "The census charts may read low on older days: the Practice Database page was sent a feed batch that main has no register for.",
    "neon_off": "The database could not be reached: claim submissions, dollars blocked and the comparison with the stored copies are left out.",
    "neon_slow": "The database answered too slowly: it was left out for the rest of this call, with what only it can tell.",
    "neon_unused": "The database was not asked in this call: claim submissions and dollars blocked are left out.",
    "lists_none": "The three board lists were not rebuilt: no board read was on hand.",
    "lists_read": "The board read handed to this step held no card that could be read and was not used.",
    "lists_short": "The board read handed to this step was shorter than the last full read and was not used.",
    "lists_file": "The three board lists do not count this run's own hand-backs: its board file could not be applied.",
    "lists_map": "The three board lists were not rebuilt: the category file could not be read.",
    "lists": "The three board lists were not rebuilt in this call.",
    "amd": "The AdvancedMD stand-ins were not rebuilt in this call.",
    "amd_part": "Some AdvancedMD stand-ins are empty: their source could not be read.",
    "cred_none": "The credentialing task was not rebuilt: no card list was on hand.",
    "cred_rows_read": "The credentialing card list handed to this step held no card that could be read and was not used.",
    "cred_rows_turn": "The credentialing card list handed to this step names no turn on any card and was not used.",
    "cred_rows_old": "The credentialing card list handed to this step was written more than 6 hours ago and was not used.",
    "cred_skip": "The credentialing task was not rebuilt: the skip file could not be read.",
    "cred": "The credentialing task was not rebuilt in this call.",
    "unsafe": "A document was held back: a text in it looked like patient data.",
}
# the fixed remarks of the printed line: an input a run handed over that was NOT used (the digest must be able to tell)
REMARKS = {
    "read_none": "board read not used (no card could be read)",
    "read_short": "board read not used (shorter than the last full read)",
    "file": "board file not applied",
    "cred_none": "card list not used (no card could be read)",
    "cred_turn": "card list not used (no turn on its cards)",
    "cred_old": "card list not used (older than 6 hours)",
}
NOTE_SUBS = "Claims and dollars AdvancedMD lists as sent in its claim runs, by the date it stamps on each run; the list can be incomplete and a day with no listed run is left empty."
NOTE_EFF = "Average days for the visits entered in AdvancedMD in each month, from the Claimocity feed: service to feed file, service to entered, feed file to entered; the billed columns are not in our records and the one-time start-up load is left out."
NOTE_FIN = "Stand-ins from our own records, not AdvancedMD's tiles: the open insurance balance the runs record, the two column counts, feed visits entered and their fees (without the one-time start-up load), payments the runs posted; adjustments are not recorded."
NEXT_STEP_BOARD = "Open this card on the Credentialing Board: its next step is written there."
NEXT_STEP_PAYER = "This payer stopped paying or never paid: check enrollment and network status, where its ERA and EFT go, and the unpaid claims. Details are on its card."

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

UTC = datetime.timezone.utc
DAY = datetime.timedelta(days=1)
DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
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
    """the JSON in a file, or None when it is missing or broken (a broken input never stops the step)"""
    try:
        with open(path, encoding="utf-8") as fh: return json.load(fh)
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
    "stored": "select distinct on (collection) collection, body::text from raw.documents where source = 'main_dashboard' "
              "and collection in ('series','lists','amd','cred') order by collection, (body->>'at') desc nulls last, doc_id desc",
    "claim_runs": "select run_at::date::text, count(*), coalesce(sum(sent), 0), coalesce(sum(amount), 0), max(last_seen)::text "
                  "from amd.claim_runs where run_at >= '%s'::date group by 1 order by 1",
    # only what the list rule needs leaves the database: the id, the status, the ask, the amount, the leading label, the card's own list
    # name (cat - a short text, compared with the list names and never copied) and the times - never a name
    "items": "select coalesce(json_agg(json_build_object('id', doc_id, 'status', body->>'status', 'ask', body->>'ask', 'amount', body->'amount', "
             "'cat', case when jsonb_typeof(body->'cat') = 'string' then left(regexp_replace(body->>'cat', '^\\s+|\\s+$', '', 'g'), 41) end, "
             "'label', substring(body->>'need' from '^\\s*[A-Z][A-Z0-9 ''&/-]*\\s*[(:]'), 'stateAt', body->>'stateAt', 'updated', body->>'updated', "
             "'syncAt', body->>'syncAt', 'created', body->>'created', 'w', (select max(n->>'at') from jsonb_array_elements(case when "
             "jsonb_typeof(body->'notes') = 'array' then body->'notes' else '[]'::jsonb end) n where n->>'who' = 'William')))::text, '[]'), "
             "max(loaded_at)::text, count(*) from raw.documents where source = 'insurance_refresh_board' and collection = 'items' "
             "and (body->>'status') is distinct from 'done'",
    # the credentialing cards: id, name, deadline and whose step - never the card's free text
    "cred_cards": "select doc_id, name, due, turn, (select max(loaded_at)::text from raw.documents where source = 'credentialing_board' "
                  "and collection = 'cred') from ehpa.credentialing_items",
    # the live payer tracker: what is billed and unpaid 45+ days at each payer that stopped or never paid
    "payer_stuck": "select carrier_code, coalesce(unpaid_due_billed, 0)::text, status from amd.payer_tracker where status in ('WARNING', 'NEVER PAID')",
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
    if c.gap: c.note("feed_gap")
    c.board_turns = c.guard("the board-turn registers", lambda: board_turns(c), [])
    c.board_turn = (c.board_turns[-1][0], c.board_turns[-1][2]) if c.board_turns else None      # the newest one: (its time, the register)
    c.subs, c.subs_seen = None, None                                # claim runs by day: {day: (claims, dollars)} - only Neon has them
    # the entered encounters: (pull day, date of service, fee, feed file date, True when it came with the one-time start-up load - the batch whose stamp is not a run stamp)
    c.entered = None
    if c.rows is not None:
        c.entered = c.guard("the entered visits", lambda: [(pull_day(r, c.today), r.get("d") if isinstance(r.get("d"), str) else None, num(r.get("fee")) or 0.0, str(r.get("file") or ""),
                                                            not norm_stamp(r.get("stamp"))) for r in c.rows if r.get("s") == "entered"], None)


def read_claim_runs(c):
    """the claim runs AdvancedMD lists, by the day it stamps on each: {day: (claims, dollars)} for the 400 days the series can hold"""
    rows = c.neon.ask("claim_runs", (c.today_d - 400 * DAY).isoformat())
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
        head = (four(last["vals"]) + " after the run") if own else ("finished just now" + ("; last reading " + four(last["vals"]) if last else ""))
        return proc("columns", "Billing run (four columns)", "every 6 hours", 6, c.now, True, head)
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
        return proc("cascade", "Nightly insurance cascade", "daily", 24, c.now, True, head if own else "finished just now" + ("; last night on record: " + head if head else ""))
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
        return proc("button", "Billing Button", "on demand", None, c.now, True, head if own and cols else "finished just now")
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
    """the capitals a card's 'need' starts with, up to the first ( or : - '' when there are none, or when 'need' is not a text"""
    m = LABEL_RE.match(need) if isinstance(need, str) else None; return re.sub(r"\s+", " ", m.group(1)).strip().upper() if m else ""


def load_categories(repo):
    j = load(os.path.join(repo, "boards", "templates", "irb_categories.json"))
    if not isinstance(j, dict): return None
    try:
        order = [str(x) for x in j["order"]]; default = str(j["default"])
        rule = [str(x) for x in j.get("rule_order") or RULE_ORDER]
        cats = {"order": order, "default": default, "denial_re": re.compile(str(j["denial_id"])), "rule": rule,
                "by_label": {re.sub(r"\s+", " ", str(k)).strip().upper(): str(v) for k, v in j["by_label"].items()},
                "by_ask": {str(k).strip().lower(): str(v) for k, v in j["by_ask"].items()},
                "top_labels": {re.sub(r"\s+", " ", str(k)).strip().upper(): clip(v, 40) for k, v in (j.get("top_labels") or {}).items()},
                "top_ask": {str(k).strip().lower(): clip(v, 40) for k, v in (j.get("top_ask") or {}).items()},
                "top_other": clip(j.get("top_other") or "Other", 40)}
    except Exception: return None
    ok = (len(order) >= 1 and default in order and "denials" in order and sorted(rule) == sorted(RULE_ORDER)
          and len(set(order)) == len(order) and all(LIST_NAME_RE.match(x) and x != "all" for x in order)     # the names the board page takes for its tabs
          and all(v in order for v in list(cats["by_label"].values()) + list(cats["by_ask"].values())))
    return cats if ok else None


def category(card, cats):
    """(the list a card belongs to, its sub-group label, True when its leading label is not in the map). The board page's own rule
    (catOf in boards/templates/tracker.html), step for step: the card's own `cat` field when it names one of the lists; then, in the
    file's rule_order - as shipped: the leading label, a denial card id, the ask - and the default list when none of them answers.
    A field is read only when it is a TEXT, as the page reads it; `cat` is compared with the list names and never copied."""
    label = card.get("label") or ""; ask = card.get("ask").strip().lower() if isinstance(card.get("ask"), str) else ""; known = label in cats["by_label"]
    top = cats["top_labels"].get(label) if known else None; odd = bool(label) and not known
    own = card.get("cat").strip().lower() if isinstance(card.get("cat"), str) else ""
    if own in cats["order"]: return own, top or cats["top_ask"].get(ask) or cats["top_other"], odd
    for step in cats["rule"]:
        if step == "denial_id" and cats["denial_re"].match(str(card.get("id") or "")): return "denials", top or cats["top_labels"].get("DENIAL") or "Denial", odd
        if step == "by_label" and known: return cats["by_label"][label], top or cats["top_other"], odd
        if step == "by_ask" and ask in cats["by_ask"]: return cats["by_ask"][ask], top or cats["top_ask"].get(ask) or cats["top_other"], odd
    return cats["default"], top or cats["top_other"], odd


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


def card_view(cid, card):
    """the few fields the list rule needs from a card as a run read it - its texts and its patient stay behind. `cat` (the card's own
    list name) is kept only when it is a text and, without the blanks around it, no longer than a list name can be (CAT_MAX): it is
    compared, never copied."""
    w = None; cat = card.get("cat").strip() if isinstance(card.get("cat"), str) else ""
    for n in (card.get("notes") if isinstance(card.get("notes"), list) else []):
        t = parse_time(n.get("at")) if isinstance(n, dict) and n.get("who") == "William" else None
        if t and (w is None or t > w): w = t
    return {"id": str(cid), "status": card.get("status"), "ask": card.get("ask"), "amount": card.get("amount"), "label": leading_label(card.get("need")),
            "cat": cat if len(cat) <= CAT_MAX else None,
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


def read_board_files(path):
    """(the card views, as-of time) of a run's saved read of the board"""
    rows, when = read_board_rows(path)
    return [card_view(k, r) for k, r in rows.items()], when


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


def read_board_neon(c):
    """(the card views, when the copy was loaded, the last time the copy shows the board applied a run file - its newest syncAt) from
    the database's daily copy of the board; (None, None, None) when it has none"""
    rows = c.neon.ask("items")
    if not rows or len(rows[0]) < 2: return None, None, None
    try: data = json.loads(rows[0][0]) if isinstance(rows[0][0], str) else rows[0][0]
    except ValueError: return None, None, None
    if not isinstance(data, list) or not data: return None, None, None
    def own(v): return v if isinstance(v, str) and len(v) <= CAT_MAX else None     # the database trims `cat` and hands over CAT_MAX + 1 characters at most: that many names no list
    cards = [dict(r, id=str(r.get("id") or ""), label=leading_label(r.get("label")), cat=own(r.get("cat"))) for r in data if isinstance(r, dict)]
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
            cards = [card_view(k, r) for k, r in rows.items() if isinstance(r, dict)]
    if board_file and source != SOURCE_FILE: c.note("lists_file"); c.remark("file")
    if cards is None:
        got, when, sync = c.guard("the board copy", lambda: read_board_neon(c), (None, None, None))
        if got: cards, as_of, source = got, when, SOURCE_COPY; c.lists_from_copy = True; c.board_sync = sync
    if cards is None:
        c.note("lists_none"); return None, ("database not reachable" if c.neon.failed and not board_items else "no source")
    groups = {k: {"n": 0, "usd": 0.0, "new": 0, "top": {}} for k in cats["order"]}; claude = {"n": 0, "usd": 0.0}; unmapped = 0
    for card in cards:
        st = card.get("status")
        if st == "done": continue
        usd = amount_of(card.get("amount")); cat, top, odd = category(card, cats); unmapped += 1 if odd else 0
        if st != "william": claude["n"] += 1; claude["usd"] += usd; continue          # the board's turnOf: anything but william or done waits on a run
        g = groups[cat]; g["n"] += 1; g["usd"] += usd
        t = g["top"].setdefault(top, [0, 0.0]); t[0] += 1; t[1] += usd
        began = turn_began(card); w = parse_time(card.get("w"))
        if began and c.now - datetime.timedelta(hours=24) <= began <= c.now + datetime.timedelta(minutes=5) and not (w and w >= began): g["new"] += 1
    doc = {"schema": "ehpa-dashboard-lists/1", "as_of": iso(as_of), "claude": {"n": claude["n"], "usd": round(claude["usd"], 2)}}
    if as_of: c.basis["lists"] = as_of
    for k in cats["order"]:
        g = groups[k]; top = sorted(g["top"].items(), key=lambda kv: (-kv[1][1], -kv[1][0], kv[0]))[:4]
        doc[k] = {"n": g["n"], "usd": round(g["usd"], 2), "new": g["new"], "url": BOARD_URL + "#" + k,
                  "top": [{"label": label, "n": n, "usd": round(usd, 2)} for label, (n, usd) in top]}
    c.facts["lists"] = {"source": source, "cards": len(cards), "unmapped_labels": unmapped}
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
def load_skips(repo):
    j = load(os.path.join(repo, "practices", "ehpa", "dashboard_skip.json"))
    if not isinstance(j, dict) or not isinstance(j.get("cred_skip"), list): return None
    return [str(x.get("match") or "").strip().lower() for x in j["cred_skip"] if isinstance(x, dict) and str(x.get("match") or "").strip()]


def read_cred_rows(path):
    """(the cards of cred_board_rows.json, when the file was written): a list, or {"rows" / "cards": [...]}, or {card id: card};
    (None, None) when the file cannot be read"""
    j = load(path)
    if isinstance(j, dict):
        inner = next((j[k] for k in ("rows", "cards") if isinstance(j.get(k), list)), None)
        j = inner if inner is not None else [dict(v, id=v.get("id") or k) for k, v in j.items() if isinstance(v, dict)]
    if not isinstance(j, list): return None, None
    return [r for r in j if isinstance(r, dict)], datetime.datetime.fromtimestamp(int(os.path.getmtime(path)), UTC)


def card_map(repo):
    """payer code -> Credentialing Board card id: CARD_FOR of scripts/helpers/run_alerts.py, READ as text (the helper is never run or
    imported); {} when it cannot be read - then only a payer's own alert card and the codes a card carries itself are known"""
    try:
        with open(os.path.join(repo, "scripts", "helpers", "run_alerts.py"), encoding="utf-8") as fh: tree = ast.parse(fh.read())
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CARD_FOR" for t in node.targets):
                m = ast.literal_eval(node.value)
                return {str(k): str(v) for k, v in m.items()} if isinstance(m, dict) else {}
    except (OSError, ValueError, SyntaxError, RecursionError, MemoryError): pass
    return {}


def stuck_by_card(c, cards):
    """({card id: dollars billed and unpaid 45+ days at its payers that stopped or never paid}, the ids of the cards of ALL such payers -
    with or without dollars) from Neon's live payer tracker; (None, empty) when Neon cannot say. A payer code belongs to the card
    run_alerts.py gives it (CARD_FOR, else pay-alert-<code>); when that card is not among the cards, to the card that carries the
    code in its own payment_alert."""
    rows = c.neon.ask("payer_stuck")
    if rows is None: return None, set()
    cmap = card_map(c.repo); ids = {str(r.get("id") or "") for r in cards}; own = {}
    for r in cards:
        if isinstance(r.get("payment_alert"), dict):
            for code in r["payment_alert"]: own.setdefault(str(code), str(r.get("id") or ""))
    out, alerted, lost = {}, set(), 0
    for r in rows:
        code = str(r[0] if r else "").strip(); usd = dollars(r[1]) if len(r) > 1 else None
        if not code: continue
        cid = cmap.get(code) or "pay-alert-" + re.sub(r"[^a-z0-9]", "", code.lower())
        if cid not in ids: cid = own.get(code, cid)
        if cid in ids: alerted.add(cid)                             # the payer's card carries an alert, whatever is blocked there
        if not usd or usd <= 0: continue
        if cid not in ids: lost += 1; continue
        out[cid] = round(out.get(cid, 0.0) + usd, 2)
    c.facts["cred_dollars"] = {"payer_codes": len(rows), "cards_with_dollars": len(out), "codes_without_card": lost, "card_map": len(cmap)}
    return out, alerted


def build_cred(c, cred_rows):
    skips = load_skips(c.repo)
    if skips is None: c.note("cred_skip"); return None, "could not be built"
    cards, source, copied = None, None, None
    if cred_rows:
        got, written = c.guard("the credentialing rows", lambda: read_cred_rows(cred_rows), (None, None))
        if not got: c.note("cred_rows_read"); c.remark("cred_none")
        elif not any("turn" in r for r in got): c.note("cred_rows_turn"); c.remark("cred_turn")     # the Billing Button's list of the same name: every finished card would count as open
        elif written is None or c.now - written > CRED_ROWS_MAX_AGE: c.note("cred_rows_old"); c.remark("cred_old")   # not this run's read: the state bundle carries the file from run to run
        else: cards, source = got, "card list"
    if not cards:
        rows = c.neon.ask("cred_cards")
        cards = [{"id": r[0], "name": r[1], "due": r[2], "turn": r[3]} for r in rows or [] if len(r) >= 4] or None
        if cards: source = "database copy"; copied = max([t for t in (parse_time(r[4]) for r in rows if len(r) > 4) if t], default=None)
    if not cards:
        c.note("cred_none"); return None, ("database not reachable" if c.neon.failed and not cred_rows else "no source")
    # the run's own read is of now (it was accepted only as this run's: fresh, with a turn on its cards); Neon's copy is as old as its
    # newest card. A cred document names no read time of its own, so a stored one is as new as the call that built it.
    basis = c.now if source == "card list" else copied
    if basis: c.basis["cred"] = basis
    stuck, alerted = c.guard("the payer tracker", lambda: stuck_by_card(c, cards), (None, set()))
    cands, withheld, skipped, unreadable = [], 0, 0, 0; counts = {"overdue": 0, "due_14": 0, "open": 0}; soon = (c.today_d + 14 * DAY).isoformat()
    for r in cards:
        turn = str(r.get("turn") or "").strip().lower(); turn = turn if turn in ("william", "done") else "claude"
        if turn == "done": continue                                 # only open tasks
        written_due = str(r.get("due") or "").strip(); due = written_due if as_date(written_due) else None
        if written_due and not due: unreadable += 1                 # a deadline not written YYYY-MM-DD counts as none - and leaves a trace in summary.json
        counts["open"] += 1
        if due and due < c.today: counts["overdue"] += 1
        elif due and due <= soon: counts["due_14"] += 1
        title = re.sub(r"\s+", " ", str(r.get("name") or r.get("id") or "")).strip()
        if len(title) > 500 or patient_like(title): withheld += 1; continue     # a card whose name looks like patient data - or is no name at all - is skipped, not shown
        title = clip(title)
        if not title: continue
        if any(x in title.lower() for x in skips): skipped += 1; continue      # William's skip list: never picked
        cid = str(r.get("id") or ""); usd = (stuck or {}).get(cid) or None
        # a payer-alert card: dollars blocked there, a payment alert on it, its payer on the tracker's stopped / never-paid list, or
        # the alert's own card. Its date is run_alerts.py's "alert day plus 7" - a day to look again, not a deadline.
        payer = bool(usd) or cid in alerted or cid.startswith("pay-alert-") or bool(isinstance(r.get("payment_alert"), dict) and r["payment_alert"])
        cands.append({"title": title, "due": due, "usd": usd, "turn": turn, "payer": payer})
    urgent = [x for x in cands if x["due"] and x["due"] <= soon and not x["payer"]]     # real deadlines jump ahead, earliest first
    pick = (min(urgent, key=lambda x: (x["due"], x["title"].lower())) if urgent else
            min(cands, key=lambda x: (-(x["usd"] or 0), x["due"] or "9999", x["title"].lower())) if cands else None)
    nxt = None
    if pick:
        due = as_date(pick["due"]) if pick["due"] else None; left = (due - c.today_d).days if due else None; why = []
        near = left is not None and left <= 14
        if near and not pick["payer"]:
            why.append("Overdue by %s (due %s)." % (plural(-left, "day"), us_day(due)) if left < 0 else "Due today." if left == 0 else "Due in %s (%s)." % (plural(left, "day"), us_day(due)))
        elif near:                                                  # a payer alert's date, near or past: say why it did not jump ahead
            why.append("The most dollars blocked; a payer alert's date is a check-back day, not a deadline." if pick["usd"] else
                       "A payer alert's date is a check-back day, not a deadline; no dollars blocked on record; first on the list.")
        elif pick["usd"]: why.append("The most dollars blocked; no deadline within 14 days.")
        else: why.append("No deadline within 14 days and no dollars blocked on record; first on the list.")
        if pick["usd"]: why.append("%s billed and unpaid for 45 days or more." % money(pick["usd"]))
        why.append("William's turn." if pick["turn"] == "william" else "Claude's turn.")
        nxt = {"title": pick["title"], "why": clip(" ".join(why)), "usd_blocked": pick["usd"], "due": pick["due"],
               "next_step": NEXT_STEP_PAYER if pick["payer"] else NEXT_STEP_BOARD, "url": CRED_URL}
    c.facts["cred"] = dict({"source": source, "candidates": len(cands), "withheld": withheld, "skipped_by_rule": skipped, "deadlines_unreadable": unreadable,
                            "dollars": "payer tracker" if stuck is not None else "not read"}, **c.facts.pop("cred_dollars", {}))
    return {"schema": "ehpa-dashboard-cred/1", "next": nxt, "counts": counts}, None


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
    """the newest copy of each document Neon holds: {collection: body}; None when Neon cannot say"""
    rows = c.neon.ask("stored")
    if rows is None: return None
    out = {}
    for r in rows:
        try: body = json.loads(r[1]) if isinstance(r[1], str) else r[1]
        except (ValueError, IndexError): continue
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

    stored = read_stored(c)                                         # the first question is the probe: if it fails, Neon is off for this call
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
    cred, cred_why = c.guard("the credentialing task", lambda: build_cred(c, a.cred_rows), (None, "could not be built"), "cred")
    for name, doc, why in (("series", series, "could not be built"), ("lists", lists, lists_why), ("amd", amd, "database not reachable" if neon.failed and c.entered is None else "could not be built"), ("cred", cred, cred_why)):
        if doc is None: skipped[name] = why or "could not be built"; continue
        if unsafe_text(doc): c.note("unsafe"); skipped[name] = "could not be built"; continue
        try: reason = why_write(c, name, doc, stored, a.force_all)
        except Exception as e:                                      # a stored copy nobody can compare with: when in doubt, write
            diag("the stored %s copy could not be compared (%s)" % (name, type(e).__name__)); reason = "no comparison"
        if reason in (SKIP_SAME, SKIP_NEWER): skipped[name] = reason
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
    b.add_argument("--out"); b.add_argument("--repo"); b.add_argument("--ws"); b.add_argument("--board-items"); b.add_argument("--board-file"); b.add_argument("--cred-rows")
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
