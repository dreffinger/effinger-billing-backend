#!/usr/bin/env python3
# PLAIN ENGLISH (self-test, 12/7/2026) - proves offline, with invented files only, that the Main Dashboard's data step
#   (tools/db/main_dashboard.py) does what its header says:
#   (1) the five documents have exactly the contract's keys, and every array of the series is as long as its list of days;
#   (2) the three census charts follow the Census inputs page: one row per encounter (a skip an entered retry replaced does not
#       count, an equal row goes to the newer batch), which statuses count, the Eastern pull day across midnight UTC, and the cascade's
#       empty night (null) against a recorded zero (0), the later of two documents of one night;
#   (3) the four columns come from the newest report that really scanned them - reports/button/latest.json is never read; a count is
#       only ever a count: a text of visit numbers, or a number too large to be a count, never comes out as one; the short lines (the
#       kinds the run listed before it worked a column) are shown only under a count they add up to - never under one the run changed;
#   (4) each back-end process shows its last proven time, and the routine that has just run is timed now; tonight's face-sheets
#       register is found while it still lies in the workspace; the run's own feed-check row is found whichever way the stamp is
#       written and never loses to a register row of the same check; a feed batch main has lost its register for is named;
#       the routine that has just run is NOT ok when the AdvancedMD login lock lies in its workspace (the columns run, the cascade,
#       the Billing Button: one fixed headline says it did not log in) or when its own report says failed (the columns run, the
#       Billing Button) - a row built for another routine, and an ordinary night, read as before (12/7/2026);
#   (5) the list rule, as the board page asks it: the card's own cat field first, then the file's rule_order - the face-sheet test
#       (the evening e-mail's own kind_of(), pinned to scripts/helpers/facesheets_needed.py pattern for pattern and swept over
#       invented cards), the other asks, every label of boards/templates/irb_categories.json (looked for in the first 300
#       characters of a card's words), a denial card id last (the pattern fitted to the WHOLE id), the default - and the lists'
#       counts, dollars, new cards and sub-groups ("Face sheet needed" is the e-mail's own count and always shows, first); a file
#       whose denial_id or label_pattern the board page would read another way gives no lists, and the tool that copies the file
#       into the page refuses the very same files; the database's
#       copy hands over ONE yes or no per card, worked out by an expression whose text is pinned here; lists from that copy are
#       as of its newest finished copy run; a board read far shorter than the last full one is not used (and never measured
#       against the run's own register); the run's own board file is applied to its read with the board's own rules, so its
#       hand-backs count - the cards its face-sheets e-mail counts - and such lists are not replaced by the database's copy until
#       that copy shows the board has loaded run files since;
#   (6) the AdvancedMD stand-ins: 14 days of claim submissions, the efficiency cells, the financial rows and their month-over-month
#       (without the one-time start-up load, without a span no visit can have, and never with an old open balance as today's);
#   (7) the next credentialing task by William's rule, group by group: a hard cutoff of the calendar or one of the practice's own
#       credentials within 14 days first (one list by date), then the payer that is not paying with the most live dollars (with
#       the database off: the cards that carry a payment alert, with no dollar figure and empty counts), then the other overdue
#       cards, the dated ones, the undated ones; the date on a payer-alert card is never a deadline; a hard cutoff is tied to the
#       card it names - by the card's whole name, or by ONE of the payers' names a not-paying card stands for; a card that stands
#       for several payers says how many of them stopped; a "Dropped" card and the skip file's tasks are never picked (and a
#       fixed note says when nothing could tell a dropped card); the card field `need` reaches no output; the strict scrub
#       refuses every shape it names - in a card's name, in its dueNote and in a calendar title, also when a character nobody
#       sees splits it - and no text costs more than a moment, however long; the cutoffs are carried forward for 3 days and no
#       longer; the payer-to-card map is read from the real helper file; and a card list that is not this run's read (no turn on
#       its cards, or older than 6 hours) is not used;
#   (8) planted patient-like text (a LAST,FIRST name, a birth date, a Medicare number, a member id, chart and visit numbers) in card
#       texts, run headlines, cascade notes, registers and the run's board file reaches NO output file and no printed line;
#   (9) an output folder inside a git checkout is refused (exit 2) - also through a link planted inside the folder -, a usage error
#       exits 2, and nothing else ever exits non-zero: each input removed or broken in turn, or holding an absurd value, still gives
#       exit 0, the other sections and a fixed note; the default folder is named by the stamp as the run wrote it;
#   (10) --no-neon, the canned answers of --neon-json, ONE failed database question turning the database off, ONE time budget for all
#        the questions of a call, change detection (and that a document built from the database's older daily copy of a board never
#        replaces one built from a newer read - while a stored task that was itself built from that copy holds nothing back, and a
#        stored copy nobody can read is no copy), byte-identical output for the same --now, the one stdout line - which names every
#        handed-over input that was not used -, and a writes file whose entries have exactly four keys and point at files that exist;
#   (11) the step imports the standard library only, asks the database read-only questions only, writes nothing into the clone, and
#        the new files pass the repository's privacy gate unchanged;
#        each of the four run texts (nightly/live/) carries ONE paragraph for this step - its command, the pointer to the runbook
#        and the rule, word for word - and each paragraph is, whole, what it was on 12/7/2026 and stands where it stood;
#   (12) every fixed sentence that can reach the page is in a physician-owner's words: none of our own words for a file, a branch
#        or a part of a database.
#   Run: python3 tools/selftest/test_main_dashboard.py
import ast, contextlib, datetime, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, time

sys.dont_write_bytecode = True                                      # this test leaves nothing behind in the clone, not even a cache folder
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "db"))
sys.path.insert(0, os.path.join(ROOT, "scripts", "helpers"))
sys.path.insert(0, os.path.join(ROOT, "tools", "mirror"))
sys.path.insert(0, os.path.join(ROOT, "boards"))
import main_dashboard as md
PAGE_URL = md.DASHBOARD_URL                                         # the page's link as shipped: check 10l looks at it, and at one call made as a command
md.DASHBOARD_URL = ""                                               # every call made in this process runs without a page link unless it passes --url (the lines pinned below end "page url not set")
import embed_categories as ec
import weekly_scorecard as wsc
import board_apply as ba
import facesheets_needed as fn
import phi_gate

FAILS = []
UTC = datetime.timezone.utc
NOW = datetime.datetime(2026, 12, 7, 6, 39, tzinfo=UTC); NOW_S = "2026-12-07T06:39:00Z"; STAMP = "20261207T0639Z"   # a Monday, 1:39 AM Eastern
# The samples of patient-like text are assembled at run time: the privacy gate scrubs every file a mirror commit carries, this one
# included - written out, they would be rewritten and the checks that look for them would prove nothing (the self-tests' 11/25/2026 rule).
MBI_S = "1EG4" + "TE5MK73"
NAME_S = "FAKELAST" + "," + "FAKEFIRST"
DOB_S = "01/02/" + "1950"
MEM_S = "ZZ" + "1234" + "56789"
CHART_S = "9100" + "0001"; VISIT_S = "9200" + "0001"; VISIT2_S = "9200" + "0002"; VISIT3_S = "9200" + "0003"
PLANT = "%s DOB %s mem%s id %s chart %s visit %s %s" % (NAME_S, DOB_S, "ber", MEM_S, CHART_S, VISIT_S, MBI_S)
SECRETS = (NAME_S, "FAKELAST", "FAKEFIRST", DOB_S, MBI_S, MEM_S, CHART_S, VISIT_S, VISIT2_S, VISIT3_S)
FOUR_KEYS = ["collection", "doc_id", "file_path", "op"]
FEED_KEYS = ["last_check_at", "last_check_result", "last_ingest_at", "last_ingest_entered", "newest_dos", "newest_file"]
SERIES_KEYS = ["casc_changed", "casc_checked", "casc_dollars", "d", "dos", "dos_hosp", "dos_not", "pulled", "pulled_not", "sub_n", "sub_usd"]
LIST_KEYS = ["n", "new", "top", "url", "usd"]
PROC_KEYS = ["cadence", "expect_every_h", "headline", "key", "label", "last_at", "last_ok"]
EFF_KEYS = ["label", "posted_billed", "received_posted", "service_billed", "service_posted", "service_received"]
CRED_KEYS = ["at", "counts", "cutoffs", "cutoffs_as_of", "next", "schema", "source", "stamp", "then"]
NEXT_KEYS = ["due", "kind", "next_step", "tier", "title", "url", "usd_blocked", "why"]
THEN_KEYS = ["due", "tier", "title", "usd_blocked"]
COUNT_KEYS = ["due_14", "not_paying", "open", "overdue", "usd_not_paying"]
# The face-sheet test as ONE database expression - what md.fs_sql() makes of the category file as shipped -, pinned word for word.
# It was proven equal to face_sheet() on a real PostgreSQL 16, over 24,251 invented cards, and again on the practice's own database
# (PostgreSQL 18), handed over character for character, over 11,520 invented needs (both 12/7/2026): the same answer for every
# need in plain characters (7,848 of them). The two differ only where a need holds a letter outside English that folds onto an
# English one (long s, dotted capital I, dotless i, the Kelvin sign: 313 needs) or a raised 2 right after one of the words (33).
# ANY change of this text - a changed pattern in the category file, a changed piece of fs_sql() - wants that sweep run again
# BEFORE this pin is moved. (Typed into a tool, the \uXXXX spellings below may not arrive as written - most of them arrive as the
# characters themselves, which reads the same: to run the text exactly as written, hand it over encoded and let the database
# decode it.)
# <SP> stands for the class of blanks below: every character Python's own \s and strip() take for a blank (the database's \s
# changes with its locale, so the class is written out).
SP = r"[\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]"
FS_SQL = (r"(select case when a in ('facesheet') then true when a in ('decision') then false else "
          r"h !~ '(?i)^<SP>*(your call|confirm or void|add the carrier|which plan|two visits past)' and "
          r"h ~ '(?i)face ?sheet|\ycard\y|member (id|number|#)|medicare number|\ymbi\y|authori[sz]ation|\yauth\y|does not match medicare|number needed|\yid needed' end "
          r"from (select a, case when length(h1) > 230 then coalesce(substring(left(h1, 215) from '^(.{81,}) '), left(h1, 215)) || chr(8230) else h1 end as h "
          r"from (select a, coalesce(substring(s from '^(?:^(.{15,230}?[.!?])(?=<SP>|$))'), s) as h1 "
          r"from (select case when jsonb_typeof(body->'ask') = 'string' then lower(body->>'ask') end as a, "
          r"regexp_replace(regexp_replace(case when jsonb_typeof(body->'need') = 'string' then body->>'need' else '' end, "
          r"'(?i)^<SP>*(?:WILLIAM(?: FLAG)?|CLAUDE|DONE[^:]{0,40}|RESOLVED[^:]{0,40}|CLOSED[^:]{0,40}|Rebilled[^:]{0,40})<SP>*:<SP>*', '', 'g'), "
          r"'^<SP>+|<SP>+$', '', 'g') as s) q1) q2) q3)").replace("<SP>", SP)
# What the strict scrub must refuse in the only free texts a document takes - a credentialing card's name, its dueNote, a calendar
# entry's title. Each sample holds ONE of the shapes and is put together here, at run time (the 11/25/2026 rule above).
SHAPES = (("a LAST,FIRST name", NAME_S), ("six digits in a row", "ref " + "123" + "456"), ("seven digits inside a word", "nr" + "7654" + "321" + "x"),
          ("an e-mail address", "fake" + "@" + "fake.example"), ("an https link", "https:" + "//fake.example/x"), ("an http link", "http:" + "//fake.example"),
          ("a www address", "www" + ".fake.example"), ("a bare .com address", "fakepayer" + ".com"), ("a bare .gov address", "fakeagency" + ".gov"),
          ("the sign-in word", "pass" + "word"), ("the sign-in word in two", "Pass" + " Word"), ("the other sign-in word", "pass" + "code"), ("PIN", "PIN"), ("pin", "pin"),
          ("security code", "Security" + " Code"), ("one-time", "one-" + "time"), ("one time", "One" + " time"), ("SSN", "SSN"), ("DOB", "dob"), ("MBI", "MBI"),
          ("member id", "mem" + "ber id"), ("member id in one word", "Mem" + "berID"), ("tax id", "tax" + " id"), ("tax id in one word", "TAX" + "ID"),
          ("member id with a hyphen", "mem" + "ber-ID"), ("tax id with an underscore", "tax" + "_id"), ("a link without its scheme", "fake.example" + "/x"), ("a bare .dev address", "fakeapp" + ".dev"),
          ("a Medicare number", MBI_S), ("a birth date", "born " + DOB_S), ("a social security number", "123-" + "45-" + "6789"), ("a chart number", "chart " + CHART_S),
          # the sign-in and identity words in their other spellings - short forms, plurals, with a value after them (12/7/2026: each was known in one form only)
          ("a pass phrase", "pass" + "-phrase"), ("the short sign-in word", "PW" + "D"), ("the shortest sign-in word", "P" + "W"), ("the sign-in word with a slash", "p" + "/w"),
          ("OTP", "OT" + "P"), ("2FA", "2" + "FA"), ("MFA", "MF" + "A"), ("PINs", "PIN" + "s"), ("a pin with its digits", "pin" + "4071"),
          ("security answer", "security" + " answer"), ("security question", "Security" + "-Question"), ("access code", "access" + " code"), ("verification code", "Verification" + "_code"),
          ("user name", "user" + "name"), ("user id", "User" + " ID"), ("a sign-in with its value", "log" + "in: fakevalue"), ("a sign-in in two words with its value", "Log" + " in = fakevalue"),
          ("SSNs", "SSN" + "s"), ("member ids", "mem" + "ber IDs"), ("tax ids", "tax" + "-ids"),
          # ... and more shapes of a web address
          ("a bare .org address", "fakeplan" + ".org"), ("a bare .net address", "fakeplan" + ".net"), ("a bare .health address", "fakeplan" + ".health"),
          ("a host of three parts", "portal.fakeplan" + ".example"), ("an address in numbers", "10.20" + ".30.40"), ("another scheme", "ftp:" + "//fakehost"))
SAFE = "Fake payer pinned an opinion: combine 12345 forms, then spin up the fake portal by 3 pm."     # nothing the scrub names: it must be shown
WHEN = "2026-12-06 08:30:00+00"                                    # when the canned database copy of the Credentialing Board was last brought up to date


def check(n, c, detail=None):
    print(("ok   " if c else "FAIL ") + n + ("" if c or detail is None else "  -> %r" % (detail,)))
    (c or FAILS.append(n))


def ago(hours): return (NOW - datetime.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def put(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(obj if isinstance(obj, str) else json.dumps(obj))


def get(path):
    with open(path, encoding="utf-8") as fh: return json.load(fh)


def aged(path, hours=1 / 3.0):
    """give a file (or every file of a folder) a fixed age against NOW - a run's own read is 20 minutes old unless a check says otherwise"""
    t = (NOW - datetime.timedelta(hours=hours)).timestamp()
    for p in ([os.path.join(path, f) for f in os.listdir(path)] if os.path.isdir(path) else [path]): os.utime(p, (t, t))
    return path


def row(f, p, d, codes, s, pos=None, fee=None, file=None):
    r = {"f": f, "p": p, "d": d, "c": codes, "s": s, "dx": ["I10"], "prov": "FAKE", "u": 1, "file": file or ""}
    if pos: r.update({"pos": pos, "fee": fee, "fac": "FAKEFAC", "v": "vst" + VISIT_S, "ch": CHART_S, "lead": "FAKEPAYER"})
    return r


def report(stamp, ended, after=None, pay=None, ar=None, lines=None, col_ended=None, mode="live", trigger=None, status="ok"):
    sm = {"columns": {"before": {}, "after": after or {}}}
    if pay is not None: sm["posted"] = {"pay": pay, "woins": 0}
    if ar is not None: sm["outstanding"] = {"total": ar, "visits": 3, "charts": 3}
    steps = [{"name": "bootstrap", "status": "ok", "summary": "fake summary " + PLANT}]
    if after: steps.append({"name": "columns", "status": "ok", "started": ended, "ended": col_ended or ended, "summary": "fake columns " + PLANT, "lines": lines or []})
    j = {"schema": "button-run/1", "stamp": stamp, "mode": mode, "status": status, "started": ended, "ended": ended, "headline": "fake headline " + PLANT, "steps": steps, "summary": sm}
    if trigger: j["trigger"] = trigger
    return j


def cols(a, b, c, d): return {"charge_review": a, "claim_inspector": b, "unbilled": c, "exclusions": d}


def card(status, need, ask=None, amount=0, state=None, created=None, notes=None):
    c = {"patient": NAME_S, "dob": DOB_S, "mbi": MBI_S, "insid": MEM_S, "amdid": CHART_S, "facility": "FAKE FACILITY", "need": need, "why": "fake why " + PLANT,
         "amount": amount, "status": status, "notes": notes if notes is not None else [{"who": "Claude", "text": "fake note " + PLANT, "at": ago(200)}],
         "checks": [{"ok": True, "src": "fake", "result": PLANT}], "api": [{"text": PLANT}], "created": created or ago(300), "updated": ago(1), "syncAt": ago(1)}
    if ask: c["ask"] = ask
    if state: c["stateAt"] = state
    return c


def cards():
    return {
        "denial-12345-678901": card("william", "DENIAL ($120, v%s, DOS 2026-11-28, 99232, FAKEPAYER, CO-16): say what to do for %s" % (VISIT_S, NAME_S), amount=120, state=ago(2)),
        "denial-1234x-678902": card("william", "AUTHORIZATION ($80.5, v%s, DOS 2026-11-29): paste the authorization" % VISIT_S, ask="decision", amount="80.50", state=ago(30)),   # the work queue's card: it asks for a decision
        "fakecard-0001": card("william", "INSURANCE LOOK-UP: which plan for %s" % NAME_S, ask="facesheet", amount=200, state=ago(3)),
        "fakecard-0002": card("william", "no label here - %s chart %s" % (NAME_S, CHART_S), ask="carrier", amount="$1,250.50", state=ago(1),      # none of the face-sheet words: its ask files it
                              notes=[{"who": "Claude", "text": PLANT, "at": ago(1)}, {"who": "William", "text": "answered " + PLANT, "at": ago(0.5)}]),
        "fakecard-0003": card("william", "WILLIAM: please look at %s" % NAME_S, amount=0, state=ago(100)),
        "fakecard-0004": card("william", "ONE DECISION: keep or drop", ask="decision", amount=60, state=ago(48)),
        "fakecard-0005": card("claude", "DENIAL ($500, v%s): waiting on a run" % VISIT_S, amount=500, state=ago(2)),
        "fakecard-0006": card("done", "DENIAL: closed", amount=999, state=ago(2)),
        "fakecard-0007": card("someone-else", "ASK THE PAYER: fake", amount=10, state=ago(2)),
        "fakecard-0008": card("william", "", ask="decision", amount=40, created=ago(5)),
    }


def dbc(cid, name, note=None, turn="william", due="", codes=None, when=WHEN):
    """one credentialing card as the database's copy hands it over: id, name, dueNote, whose step, the date, the payer codes of its payment alert (a JSON text), the copy's time"""
    return [cid, name, note, turn, due, json.dumps(codes) if codes else None, when]


def payer(code, usd, status="WARNING", runs=1, oldest="2026-09-01", paid=None):
    """one row of the live payer tracker: payer code, dollars billed and unpaid 45+ days, status, claim runs, the oldest unpaid day, the last payment"""
    return [code, str(usd), status, str(runs), oldest, paid]


def entry(day, title, kind="deadline", who="William", done=False):
    """one entry of the Enrollment and Contracts Calendar: all but its date, title, kind, who and done is planted text that must go nowhere"""
    return {"date": day, "title": title, "kind": kind, "who": who, "done": done, "notes": "fake calendar note " + PLANT, "link": "fake link " + PLANT}


CRED_ROWS = [      # the cascade's export of the Credentialing Board: id, name, due, cycle, turn, need, contacts, holder, payment_alert
    {"id": "fake-a", "name": "Fake Payer A enrollment", "due": "2026-12-20", "turn": "claude", "need": "Send the fake form.", "holder": "Fake Holder", "contacts": "nobody",
     "payment_alert": {"FAKE4": "NEVER PAID fake reason"}},
    {"id": "fake-b", "name": "Fake Payer B revalidation", "due": "2026-11-30", "turn": "william", "payment_alert": {"FAKE3": "WARNING fake reason " + PLANT},   # a payer that stopped paying: its date is no deadline
     "need": "Call the fake line about " + PLANT + " and confirm the fake number. " + "Then read the fake letter and file the fake reply with the fake office. " * 3},
    {"id": "fake-c", "name": "Florida Community Care join network", "due": "2026-11-01", "turn": "william", "need": "Fake step."},
    {"id": "fake-d", "name": "Fake card " + NAME_S, "due": "2026-10-01", "turn": "william", "need": "fake " + PLANT},
    {"id": "fake-e", "name": "Fake Payer E", "due": "2027-03-01", "turn": "claude", "need": "Fake far step."},
    {"id": "fake-f", "name": "Fake done card", "due": "2026-11-15", "turn": "done", "need": "Fake."},
    {"id": "fake-g", "name": "Fake no-date card", "due": "TBD", "turn": "william", "need": "Fake undated step."},
    {"id": "fake-i", "name": "Fake license renewal", "due": "2026-12-05", "turn": "william", "need": "Mail the fake renewal about " + PLANT},   # an errand two days overdue, no payer behind it
]
NEON = {
    "stored": [],
    "claim_runs": [["2026-11-20", "1", "10", "1000.00", "2026-12-05 05:40:00+00"], ["2026-11-27", 2, 120, 20000.5, "2026-12-06 05:40:00+00"],
                   ["2026-12-03", "0", "0", "0", None],          # 12/11/2026: a night whose batch request was Complete but sent no claim run
                   ["2026-12-04", "1", "30", "6000.00", "2026-12-07 05:40:00.123456+00"]],
    # the database's copy of the Insurance Refresh Board: per card the few fields of the question - `fs` is the database's own yes or no to the face-sheet test
    "items": [[json.dumps([{"id": "denial-55555-000001", "status": "william", "ask": None, "amount": 75, "label": "DENIAL (", "fs": False, "stateAt": ago(1), "updated": ago(1), "syncAt": ago(1), "created": ago(9), "w": None},
                           {"id": "denial-55555-000002", "status": "william", "ask": None, "amount": 30, "label": None, "fs": True, "stateAt": ago(30), "updated": ago(30), "syncAt": ago(30), "created": ago(99), "w": None},
                           {"id": "fakecard-0100", "status": "claude", "ask": "facesheet", "amount": "12.50", "label": None, "fs": True, "stateAt": ago(1), "updated": ago(1), "syncAt": ago(1), "created": ago(9), "w": None}]),
               "2026-12-06 08:30:00.5+00", "3"]],
    # the database's copy of the Credentialing Board (seven columns, never `need`): the dueNote of fake-b for the card list above, and the whole source when no list is handed over
    "cred_cards": [dbc("fake-b", "Fake Payer B as the copy names it", "Call the fake payer line and ask for the fake status.", "claude", "2026-01-01", when="2026-12-06 08:30:00.5+00"),
                   dbc("we-dea", "Fake Neon credential", due="2026-12-10", when="2026-12-06 08:30:00.5+00"), dbc("fake-n2", "Fake Neon card two", turn="done", when="2026-12-05 08:30:00+00")],
    # the live payer tracker: code, dollars billed and unpaid 45+ days, status, claim runs, oldest unpaid day, last payment (a row of any other status is never counted)
    "payer_stuck": [payer("FAKE1", "5000.00", "NEVER PAID"), payer("FLO99", 9000), payer("FAKE2", 100), payer("FAKE3", "260.75", "WARNING", 3, "2026-08-14", "2026-06-02"), payer("FAKE4", 70, "NEVER PAID"),
                    payer("FAKE6", 0, runs=0, oldest=None), payer("FAKE8", 4000, "GREEN", paid="2026-12-01")],
    "scorecard": [["20261207T0000Z", "2026-12-07 05:50:00.123456+00", "ok", "2026-11-30", "2026-12-06"]],
}


def world(base):
    """an invented repository clone and workspace, as a run finds them at 1:39 AM Eastern on Monday 12/7/2026"""
    repo, ws = os.path.join(base, "repo"), os.path.join(base, "ws")
    os.makedirs(os.path.join(repo, ".git")); os.makedirs(ws)
    for rel in ("boards/templates/irb_categories.json", "practices/ehpa/dashboard_skip.json"):
        os.makedirs(os.path.dirname(os.path.join(repo, rel)), exist_ok=True); shutil.copy(os.path.join(ROOT, rel), os.path.join(repo, rel))
    put(os.path.join(repo, "scripts", "helpers", "run_alerts.py"), "raise SystemExit('this helper is only ever READ by the step - it was run')\n"
        "CARD_FOR = {'FAKE1': 'fake-e', 'FLO99': 'fake-c',\n            'FAKE3': 'fake-b'}\n")
    reg = os.path.join(repo, "practices", "ehpa", "registers"); rb = os.path.join(repo, "reports", "button")
    # --- the feed: five batches built to try every rule of the Census inputs page
    put(os.path.join(reg, "feed_recon_20261201T0312Z.json"), {"schema": "fake", "built": "2026-12-01T03:20:00Z", "counts": {"entered": 2}, "rows": [   # 10:20 PM Eastern the evening BEFORE
        row("F1", "C1", "2026-11-28", ["99232"], "entered", "21", 100.0, "20261130"),
        row("F2", "C2", "2026-11-28", ["99308"], "dx"),                                      # a skip the retry batch below enters
        row("F3", "C3", "2026-11-29", ["99309", "99497"], "entered", "31", 150.0, "20261130"),
        row("F4", "", "2026-11-29", ["99232"], "nochart"),
        row("F5", "C5", "2026-11-29", ["99233"], "already")]})
    put(os.path.join(reg, "feed_recon_20261202T1904ZR.json"), {"schema": "fake", "built": "2026-12-02T19:05:00Z", "at": "2026-12-02T19:10:00.123456Z", "counts": {"entered": 2}, "rows": [
        row("F2b", "C2", "2026-11-28", ["99308"], "entered", "32", 80.0, "20261202"),         # the same visit under a new feed id: the chart key joins them
        row("F3", "C3", "2026-11-29", ["99497", "99309"], "entered", "31", 150.0, "20261130")]})   # the same row again, codes in another order: the newer batch wins
    put(os.path.join(reg, "feed_recon_20261206T1239Z.json"), {"schema": "fake", "built": "2026-12-06T12:59:00Z", "at": "2026-12-06T13:02:01Z", "counts": {"entered": 1}, "rows": [
        row("F8", "C8", "2026-12-05", ["99232"], "entered", "21", 100.0, "20261206"),
        row("F9", "C9", "2026-12-05", ["99232"], "voided"),
        row("F10", "C10", "2026-12-05", ["99999"], "cpt"),
        row("F11", "C11", "2026-12-04", ["99231"], "some_new_status"),                         # a status nobody knows yet counts as not entered
        row("F1", "C1", "2026-11-28", ["99232"], "already")]})                                # 'already' never outranks the entered row of 12/1
    put(os.path.join(reg, "feed_recon_1028.json"), {"schema": "fake", "built": None, "rows": [row("F13", "C13", "2026-10-27", ["99232"], "entered", "21", 100.0)]})   # the MMDD backlog stamp
    put(os.path.join(reg, "feed_recon_20261205T0330Z.json"), {"schema": "fake", "rows": [      # no time written: the stamp says 10:30 PM Eastern on 12/4
        row("F14", "C14", "2026-12-03", ["99232"], "entered", "21", 100.0),
        row("F15", "C15", "2026-12-03", ["99232"], "deceased")]})
    put(os.path.join(reg, "claimocity_ingest.json"), {"files": {"20261130_fake_feed.hl7": {"at": "2026-12-01T03:15:00Z"}, "20261206_fake_feed_%s.hl7" % CHART_S: {"at": "2026-12-06T12:50:00Z"}},
        "runs": [{"stamp": "20261201T0312Z", "at": "2026-12-01T03:20:00.5Z", "live": True, "files": ["20261130_fake_feed.hl7"], "exit": 0, "note": PLANT},
                 {"stamp": "20261206T1239Z", "at": "2026-12-06T13:02:01.935156Z", "live": True, "files": ["20261206_fake_feed.hl7"], "exit": 0}]})
    put(os.path.join(reg, "practice_db_written.jsonl"), "\n".join(json.dumps(x) for x in (
        {"at": "2026-12-01T03:30:00Z", "by": "2026-12-01T0312Z", "k": "feed_batches/20261201T0312Z"},
        {"at": "2026-12-07T05:00:00Z", "by": "sweep 20261207T050000Z", "k": "feed_checks/20261201T0312Z"},    # swept later: its time is the stamp's, not the sweep's
        {"at": "2026-12-07T01:35:40Z", "by": "2026-12-07T0134Z", "k": "feed_checks/20261207T0134Z"})) + "\nnot json " + PLANT + "\n")
    put(os.path.join(repo, "reports", "feed", "feed_monitor.json"), {"schema": "feed-monitor/1", "coverage": {"last_file": "20261206", "dos_max": "2026-12-05"}})
    # --- the nightly cascade: a night with no date field, two documents of one night, a recorded zero, and nights with nothing
    cr = os.path.join(reg, "cascade_runs")
    put(os.path.join(cr, "2026-12-02T0329Z.json"), {"at": "2026-12-02T03:29:00Z", "checked": 5, "changed": 1, "dollars": 160, "finished": "2026-12-02T03:50:00Z", "done": PLANT, "note": PLANT})
    put(os.path.join(cr, "2026-12-03T0535Z.json"), {"at": "2026-12-03T05:35:00Z", "date": "2026-12-03", "checked": 9, "changed": 9, "dollars": 9, "finished": "2026-12-03T06:00:00Z", "done": PLANT})
    put(os.path.join(cr, "2026-12-03T0730Z.json"), {"at": "2026-12-03T07:30:00Z", "date": "2026-12-03", "checked": 26, "changed": 0, "dollars": 0, "finished": "2026-12-03T07:50:00Z", "done": PLANT})
    put(os.path.join(cr, "2026-12-04T0535Z.json"), {"at": "2026-12-04T05:35:00Z", "date": "2026-12-04", "checked": 20, "changed": 3, "dollars": 470, "finished": "2026-12-04T06:10:00Z", "done": PLANT})
    put(os.path.join(cr, "2026-12-05T0535Z.json"), {"at": "2026-12-05T05:35:00Z", "date": "2026-12-05", "checked": 0, "changed": 0, "dollars": 0, "finished": "2026-12-05T06:00:00Z", "done": PLANT})
    # --- the run reports
    # the kinds the run listed in the columns - they add up to the counts this run left (0 / 1 / 2 / 4, below): it left the columns as it found them
    lines = [{"column": "unbilled", "kind": "Insurance order is missing on visit", "visits": 1, "ids": [VISIT_S, CHART_S]},
             {"column": "exclusions run 1700001", "kind": "AAA01 PA RETURND AS UNPRCESSBLE CLM", "visits": 1, "ids": [VISIT_S]},
             {"column": "claim inspector", "kind": "missing data / dx", "visits": [VISIT_S]},
             {"column": "exclusions run 1700002", "kind": "ZZZ99 a text nobody mapped " + PLANT, "visits": 3},
             {"column": "unbilled", "kind": "?", "visits": 1}, {"column": "feed", "kind": PLANT, "visits": 9},
             {"action": "fake", "chart": CHART_S, "visit": VISIT_S, "dollars": 5}, PLANT]
    put(os.path.join(rb, "2026-11-06T0039Z.json"), report("2026-11-06T0039Z", "2026-11-06T01:00:00Z", cols(0, 0, 4, 2), pay=10.0, ar=900.0))
    put(os.path.join(rb, "2026-12-01T0039Z.json"), "{ this file is broken " + PLANT)
    put(os.path.join(rb, "2026-12-02T0039Z.json"), report("2026-12-02T0039Z", "2026-12-02T01:00:00Z", cols(5, 5, 5, 5), pay=999.0, mode="dry"))
    put(os.path.join(rb, "2026-12-03T1500Z.json"), report("2026-12-03T1500Z", "2026-12-03T15:40:00Z", cols(7, 7, 7, 7), trigger=md.BUTTON_TRIGGER))
    put(os.path.join(rb, "2026-12-04T0639Z-engine.json"), report("2026-12-04T0639Z-engine", "2026-12-04T06:50:00Z", cols(0, 0, 2, 6)))
    put(os.path.join(rb, "2026-12-05T0039Z.json"), report("2026-12-05T0039Z", "2026-12-05T01:10:00Z", cols(1, 2, 3, 5), pay=100.0, ar=1000.0, col_ended="2026-12-05T00:50:00Z"))
    put(os.path.join(rb, "2026-12-06T1839Z.json"), report("2026-12-06T1839Z", "2026-12-06T19:20:00Z", cols(0, 1, 2, 4), pay=50.0, ar=1100.0, lines=lines, col_ended="2026-12-06T18:47:00Z"))
    put(os.path.join(rb, "2026-12-07T0539Z.json"), report("2026-12-07T0539Z", "2026-12-07T06:05:00Z", None, pay=25.0))           # the cascade's own report: no columns
    put(os.path.join(rb, "latest.json"), report("2026-12-07T0539Z", "2026-12-07T06:30:00Z", cols(9, 9, 9, 9), pay=7777.0, ar=8888.0))   # THE TRAP: never read
    put(os.path.join(rb, "outstanding_latest.json"), {"schema": "outstanding-claims/1", "at": "2026-12-06T19:15:00Z", "total": 1100.0, "rows": [{"patientid": CHART_S, "visitid": VISIT_S}]})
    put(os.path.join(reg, "board_turn_2026-12-07T0039Z.json"), {"what": "fake", "at": "2026-12-07T01:02:00Z", "cards_read": 10, "your_turn": 6, "facesheet": {"n": 2, "dollars": 1.0},
                                                                 "decision": {"n": 4, "dollars": 2.0}, "rows": [{"charts": [CHART_S], "kind": "facesheet", "text": PLANT}]})
    put(os.path.join(reg, "board_turn_20261205T0039Z.json"), {"at": "2026-12-05T01:02:00Z", "cards_read": 99, "your_turn": 1, "facesheet": {"n": 1}, "decision": {"n": 0}})
    put(os.path.join(reg, "practice_db_copies.json"), {"schema": "fake", "boards": {"fake_board_a": {"last_checked": "2026-12-06T08:39:49Z"}, "fake_board_b": {"last_checked": "2026-12-06T08:39:48Z"}},
        "runs": {"20261205T0838Z": {"fake_board_a": {"changed": [], "unchanged": ["x"]}}, "20261206T0838Z": {"fake_board_a": {"changed": ["x"], "unchanged": []}, "fake_board_b": {"changed": [], "unchanged": ["y"]}}}})
    # --- the workspace: the run's own read of the board and the cascade's credentialing rows
    for cid, c in cards().items(): put(os.path.join(ws, "board_read", "items", cid + ".json"), c)
    put(os.path.join(ws, "board_read", "meta", "other.json"), {"text": PLANT})
    aged(os.path.join(ws, "board_read", "items"))
    put(os.path.join(ws, "cred_board_rows.json"), CRED_ROWS); aged(os.path.join(ws, "cred_board_rows.json"))
    put(os.path.join(ws, "neon.json"), NEON)
    return repo, ws


def run(*args):
    """the step in this process: (exit code, stdout, stderr)"""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try: code = md.main(list(args))
        except SystemExit as e: code = e.code
    return code, out.getvalue(), err.getvalue()


def build(repo, ws, out, *extra, stamp=STAMP, now=NOW_S):
    return run("build", "--run", stamp, "--repo", repo, "--ws", ws, "--out", out, "--now", now, *extra)


def full(repo, ws, out, *extra, **kw):
    return build(repo, ws, out, "--board-items", os.path.join(ws, "board_read"), "--cred-rows", os.path.join(ws, "cred_board_rows.json"), "--neon-json", os.path.join(ws, "neon.json"), *extra, **kw)


def docs(out, stamp=STAMP):
    d = {}
    for k in md.COLLECTIONS:
        p = os.path.join(out, "docs", k, stamp + ".json")
        if os.path.exists(p): d[k] = get(p)
    return d


def tree(folder):
    """every file under a folder with its content's hash - to prove a folder was left alone"""
    out = {}
    for root, _dirs, files in os.walk(folder):
        for f in files:
            p = os.path.join(root, f)
            with open(p, "rb") as fh: out[os.path.relpath(p, folder)] = hashlib.sha256(fh.read()).hexdigest()
    return out


def all_text(folder):
    out = []
    for root, _dirs, files in os.walk(folder):
        for f in files:
            with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh: out.append(fh.read())
    return "\n".join(out)


def at(days, day): return days["d"].index(day)


def copy_world(base, name):
    dst = os.path.join(base, name); shutil.copytree(os.path.join(base, "repo"), os.path.join(dst, "repo"), symlinks=True)
    return os.path.join(dst, "repo")


tmp = tempfile.mkdtemp(prefix="main_dashboard_selftest_")
try:
    repo, ws = world(tmp)
    before = tree(repo)
    out1 = os.path.join(tmp, "out1")
    code, line, err = full(repo, ws, out1)
    D = docs(out1); st, se, li, am, cr = (D.get(k) for k in md.COLLECTIONS)
    printed = [line, err]
    src = open(os.path.join(ROOT, "tools", "db", "main_dashboard.py"), encoding="utf-8").read(); parsed = ast.parse(src)

    def cred(name, rows=None, db=None, payers=None, cal=None, cal_path=None, stored=None, repo_=None, now=NOW_S, stamp=STAMP, neon=True, age=1 / 3.0, cal_age=1 / 3.0, force=True):
        """ONE call for the credentialing task, with invented inputs: a card list (--cred-rows), the database's copy of the cards, the live payer rows, a calendar read (--calendar)
        and a stored cred document to carry cutoffs from. Every document is written (--force-all) unless a check asks otherwise: most of these checks are about the rule, not about
        what is sent again."""
        args = ["--force-all"] if force else []
        if rows is not None: p = os.path.join(ws, "c7_%s_rows.json" % name); put(p, rows); aged(p, age); args += ["--cred-rows", p]
        if cal is not None: cal_path = os.path.join(ws, "c7_%s_cal.json" % name); put(cal_path, cal); aged(cal_path, cal_age)
        if cal_path: args += ["--calendar", cal_path]
        if neon:
            p = os.path.join(ws, "c7_%s_neon.json" % name); args += ["--neon-json", p]
            put(p, dict(NEON, cred_cards=db or [], payer_stuck=payers or [], stored=[["cred", json.dumps(stored)]] if stored else []))
        else: args.append("--no-neon")
        o = os.path.join(tmp, "out_c7_" + name); code, text, err = build(repo_ or repo, ws, o, *args, stamp=stamp, now=now); printed.extend([text, err])
        s = get(os.path.join(o, "summary.json")); d = docs(o, stamp)
        return {"code": code, "line": text, "doc": d.get("cred"), "facts": s["headline"]["facts"].get("cred"), "notes": d["status"]["notes"], "remarks": s["remarks"], "out": o,
                "skipped": s["skipped"], "because": s["headline"]["facts"].get("written_because", {})}

    def pick_of(db, cal_file=None, payers=None):
        """the credentialing task of one call, built in this process from canned answers (and a calendar file): the document alone, nothing is written"""
        c = md.Call(STAMP, STAMP, "manual", NOW, repo, ws, md.Neon("file", repo, ws, dict(NEON, cred_cards=db, payer_stuck=payers or [])))
        return md.build_cred(c, None, cal_file, None)[0]

    # ---- 1. the contract's shape -------------------------------------------------------------------------------------------------------
    check("1a. a full call exits 0, writes all five documents and names them in ONE line that starts 'main_dashboard:'",
          code == 0 and sorted(D) == sorted(md.COLLECTIONS) and line.count("\n") == 1 and line.startswith("main_dashboard: 5 document(s) [status, series, lists, amd, cred] -> ")
          and line.rstrip().endswith("page url not set"), (code, line, err))
    check("1b. every document carries its schema, the run stamp and the one clock reading",
          all(D[k]["schema"] == "ehpa-dashboard-%s/1" % k and D[k]["stamp"] == STAMP and D[k]["at"] == NOW_S for k in D), {k: (v.get("schema"), v.get("stamp"), v.get("at")) for k, v in D.items()})
    check("1c. status has exactly the contract's keys (feed, columns, processes, pages, targets, notes ...)",
          sorted(st) == sorted(["schema", "stamp", "at", "by", "today", "feed", "columns", "processes", "pages", "targets", "notes"]) and sorted(st["feed"]) == FEED_KEYS
          and sorted(st["columns"]) == sorted(list(md.COLS) + ["at", "trend", "lines"]) and sorted(st["columns"]["trend"]) == sorted(list(md.COLS) + ["at"])
          and all(sorted(p) == PROC_KEYS for p in st["processes"]) and all(sorted(p) == ["group", "title", "url"] for p in st["pages"])
          and all(sorted(x) == ["column", "text", "visits"] for x in st["columns"]["lines"]) and st["today"] == "2026-12-07" and st["by"] == "manual run", st)
    check("1d. the quick links and the targets are the fixed lists: 9 billing and 6 practice pages, every link https, the contract's 8 targets",
          [p["group"] for p in st["pages"]] == ["billing"] * 9 + ["practice"] * 6 and all(p["url"].startswith("https://") for p in st["pages"])
          and st["targets"] == {"column_max": 20, "hospital_min": 15, "hospital_max": 20, "expected_share": 0.5, "feed_stale_days": 2, "snapshot_amber_hours": 3,
                                "snapshot_red_hours": 6, "efficiency_watch_days": 2}, (st["pages"], st["targets"]))
    days = se["days"]
    check("1e. series: exactly the contract's arrays, each as long as the list of days; the days run from the first day on hand to today without a gap",
          sorted(se) == ["at", "days", "schema", "stamp"] and sorted(days) == SERIES_KEYS and len({len(v) for v in days.values()}) == 1
          and days["d"][0] == "2026-10-27" and days["d"][-1] == "2026-12-07" and len(days["d"]) == 42 and days["d"] == sorted(set(days["d"])), {k: len(v) for k, v in days.items()})
    check("1f. lists: three lists with n, usd, new, url and top, plus claude with n and usd; as_of is when the board was read",
          sorted(li) == sorted(["schema", "stamp", "at", "as_of", "insurance", "denials", "questions", "claude"]) and all(sorted(li[k]) == LIST_KEYS for k in ("insurance", "denials", "questions"))
          and sorted(li["claude"]) == ["n", "usd"] and all(sorted(t) == ["label", "n", "usd"] for k in ("insurance", "denials", "questions") for t in li[k]["top"])
          and li["as_of"] == "2026-12-07T06:19:00Z" and [li[k]["url"] for k in ("insurance", "denials", "questions")] == [md.BOARD_URL + "#" + k for k in ("insurance", "denials", "questions")], li)
    sub, eff, fin = am["submissions"], am["efficiency"], am["financial"]
    check("1g. amd: submissions, efficiency and financial with the contract's keys; every block says source 'ours' and carries one note; the financial rows keep their order",
          sorted(am) == sorted(["schema", "stamp", "at", "submissions", "efficiency", "financial"])
          and sorted(sub) == sorted(["from", "to", "claims", "dollars", "expected", "posted", "as_of", "source", "note", "days"]) and sorted(sub["days"]) == ["d", "n", "usd"]
          and sorted(eff) == ["as_of", "months", "note", "source"] and all(sorted(m) == EFF_KEYS for m in eff["months"])
          and sorted(fin) == sorted(["thru", "prev_label", "cur_label", "source", "note", "rows"]) and all(sorted(r) == ["cur", "key", "label", "pct", "unit"] for r in fin["rows"])
          and [r["key"] for r in fin["rows"]] == ["days_in_ar", "total_ar", "unbilled", "excluded", "encounters", "charges", "payments", "adjustments"]
          and [r["unit"] for r in fin["rows"]] == ["days", "usd", "count", "count", "count", "usd", "usd", "usd"]
          and all(b["source"] == "ours" and b["note"] and "\n" not in b["note"] for b in (sub, eff, fin)), am)
    check("1h. cred: next (title, why, usd_blocked, due, next_step, url, tier, kind), then (up to two more: title, usd_blocked, due, tier), counts (overdue, due_14, open, not_paying, "
          "usd_not_paying), the hard cutoffs with the time the calendar was read, and where each part came from - exactly the contract's keys; a kind is its group's fixed word",
          sorted(cr) == CRED_KEYS and sorted(cr["next"]) == NEXT_KEYS and len(cr["then"]) == 2 and all(sorted(t) == THEN_KEYS for t in cr["then"]) and sorted(cr["counts"]) == COUNT_KEYS
          and sorted(cr["source"]) == ["calendar", "cards", "cards_as_of", "payers"] and cr["cutoffs"] == [] and cr["cutoffs_as_of"] is None and cr["next"]["url"] == md.CRED_URL
          and cr["next"]["kind"] == md.TIER_KIND[cr["next"]["tier"]] and isinstance(cr["counts"]["usd_not_paying"], float)
          and md.TIER_KIND == {"1a": "cutoff", "1b": "credential", "2": "payer", "3": "overdue", "4": "dated", "5": "undated"}, cr)

    # ---- 2. the three charts -----------------------------------------------------------------------------------------------------------
    def col(name, day): return days[name][at(days, day)]
    check("2a. dedupe: the skip an entered retry replaced does not count, the same row in two batches is one visit and goes to the newer batch, 'already' never outranks 'entered'",
          (col("pulled", "2026-11-30"), col("pulled", "2026-12-02"), col("pulled_not", "2026-11-30"), col("dos", "2026-11-28"), col("dos", "2026-11-29")) == (1, 2, 1, 2, 1),
          [(d, days["pulled"][i], days["pulled_not"][i], days["dos"][i]) for i, d in enumerate(days["d"]) if days["pulled"][i] or days["pulled_not"][i] or days["dos"][i]])
    check("2b. statuses: a bar counts 'entered' only; the amber part counts every status AdvancedMD did not get, an unknown spelling included; 'already' and 'voided' are in neither",
          (col("pulled", "2026-12-06"), col("pulled_not", "2026-12-06"), col("dos", "2026-12-05"), col("dos_not", "2026-12-05"), col("dos_not", "2026-12-04"), col("dos_not", "2026-11-29"), col("dos_not", "2026-12-03"))
          == (1, 2, 1, 1, 1, 1, 1) and sum(days["pulled"]) == 6 and sum(days["pulled_not"]) == 4 and sum(days["dos"]) == 6 and sum(days["dos_not"]) == 4,
          (sum(days["pulled"]), sum(days["pulled_not"]), sum(days["dos"]), sum(days["dos_not"])))
    check("2c. the pull day is Eastern: a batch built 03:20Z belongs to the evening before, a batch with no time takes its stamp's (03:30Z -> the day before), an MMDD stamp takes this year",
          (col("pulled", "2026-11-30"), col("pulled", "2026-12-01"), col("pulled", "2026-12-04"), col("pulled", "2026-12-05"), col("pulled", "2026-10-28")) == (1, 0, 1, 0, 1), days["pulled"])
    check("2d. hospital visits are the entered ones whose place of service is 21, by date of service; days without rows are 0, not null",
          (col("dos_hosp", "2026-11-28"), col("dos_hosp", "2026-11-29"), col("dos_hosp", "2026-12-05"), col("dos_hosp", "2026-12-03"), col("dos_hosp", "2026-10-27")) == (1, 0, 1, 1, 1)
          and sum(days["dos_hosp"]) == 4 and all(v is not None for k in ("pulled", "pulled_not", "dos", "dos_not", "dos_hosp") for v in days[k]), days["dos_hosp"])
    casc = lambda day: (col("casc_checked", day), col("casc_changed", day), col("casc_dollars", day))
    check("2e. cascade: a night with no document is null, a recorded zero is 0, the later of two documents of one night wins, a document without a date takes the Eastern day of its time",
          (casc("2026-12-01"), casc("2026-12-02"), casc("2026-12-03"), casc("2026-12-04"), casc("2026-12-05"), casc("2026-12-06"), casc("2026-12-07"))
          == ((5, 1, 160), (None, None, None), (26, 0, 0), (20, 3, 470), (0, 0, 0), (None, None, None), (None, None, None)), [casc(d) for d in days["d"][-8:]])
    check("2f. claims submitted come from the claim runs by day: a number on a day with a listed run, 0 on a night whose batch sent nothing, null on every other day",
          (col("sub_n", "2026-11-20"), col("sub_usd", "2026-11-20"), col("sub_n", "2026-11-27"), col("sub_usd", "2026-11-27"), col("sub_n", "2026-12-03"), col("sub_usd", "2026-12-03"),
           col("sub_n", "2026-12-04"), col("sub_usd", "2026-12-04"), col("sub_n", "2026-12-05"))
          == (10, 1000.0, 120, 20000.5, 0, 0.0, 30, 6000.0, None) and sum(1 for v in days["sub_n"] if v is not None) == 4, days["sub_n"])
    rows5 = md.encounters(md.read_batches(repo)[0])
    check("2g. the rules themselves: 15 feed rows are 12 encounters; the page's day of a time text (a bare date is the evening before, no zone is the day as written, summer time is 4 hours)",
          len(rows5) == 12 and md.page_day("2026-12-07") == "2026-12-06" and md.page_day("2026-12-07T05:51:57") == "2026-12-07" and md.page_day("2026-12-07T03:00:00Z") == "2026-12-06"
          and md.page_day("2026-07-01T03:30:00Z") == "2026-06-30" and md.page_day("2026-07-01T04:30:00Z") == "2026-07-01" and md.page_day("2026-12-07 05:51:57.948271+00") == "2026-12-07"
          and md.page_day("2026-12-06T23:30:00-05:00") == "2026-12-06" and md.page_day("no time") is None and md.page_day(None) is None, len(rows5))
    t0 = datetime.datetime(2025, 1, 1, tzinfo=UTC); hours = [t0 + datetime.timedelta(hours=h) for h in range(0, 24 * 365 * 4, 1)]
    zone_ok = md.NEW_YORK is None or all(md.eastern(t) == md.eastern_rule(t) for t in hours)
    keep = md.NEW_YORK; md.NEW_YORK = None
    try: rule_day = (md.et_day(datetime.datetime(2026, 3, 8, 6, 59, tzinfo=UTC)), md.et_day(datetime.datetime(2026, 3, 8, 7, 0, tzinfo=UTC)), md.et_day(datetime.datetime(2026, 11, 1, 5, 59, tzinfo=UTC)),
                         md.et_day(datetime.datetime(2026, 11, 1, 6, 0, tzinfo=UTC)), md.et_day(datetime.datetime(2026, 12, 7, 4, 59, tzinfo=UTC)), md.et_day(datetime.datetime(2026, 7, 1, 3, 59, tzinfo=UTC)))
    finally: md.NEW_YORK = keep
    check("2h. Eastern time without a time zone database (the US rule) agrees with the database for every hour of four years, and turns at 07:00Z in March and 06:00Z in November",
          zone_ok and rule_day == ("2026-03-08", "2026-03-08", "2026-11-01", "2026-11-01", "2026-12-06", "2026-06-30"), (zone_ok, rule_day))

    # ---- 3. the four columns -----------------------------------------------------------------------------------------------------------
    c4 = st["columns"]
    check("3a. THE TRAP: reports/button/latest.json (9/9/9/9) is ignored and so is the cascade's newer report with empty columns - the newest reading that scanned them is used, at the time of the columns step",
          [c4[k] for k in md.COLS] == [0, 1, 2, 4] and c4["at"] == "2026-12-06T18:47:00Z" and 9 not in [v for k in md.COLS for v in c4["trend"][k]], c4)
    check("3b. the trend lists every reading oldest first (a suffixed report name and a dry run included, a broken file skipped), one time per reading",
          c4["trend"]["at"] == ["2026-11-06T01:00:00Z", "2026-12-02T01:00:00Z", "2026-12-03T15:40:00Z", "2026-12-04T06:50:00Z", "2026-12-05T00:50:00Z", "2026-12-06T18:47:00Z"]
          and c4["trend"]["exclusions"] == [2, 5, 7, 6, 5, 4] and c4["trend"]["charge_review"] == [0, 5, 7, 0, 1, 0], c4["trend"])
    check("3c. at most four lines (the fifth is cut), the largest first, then in the columns' order, each a column key, a fixed phrase and a visit COUNT: an unknown kind reads 'other', "
          "a kind of '?' reads 'reason not recorded', a line without a column is left out",
          c4["lines"] == [{"column": "exclusions", "text": "other", "visits": 3}, {"column": "claim_inspector", "text": "missing data or diagnosis", "visits": 1},
                          {"column": "unbilled", "text": "insurance order missing on the visit", "visits": 1}, {"column": "unbilled", "text": "reason not recorded", "visits": 1}], c4["lines"])
    kinds = {"Insurance order is missing on visit": "insurance order missing on the visit", "One or more charges within this visit have errors. Charges with errors": "charge errors on the visit",
             "Unresolved Claim Inspector errors": "unresolved Claim Inspector errors", "A payment from the prior payor is required before another claim can be": "waiting for the prior payer's payment",
             "Facility is missing NPI information": "facility NPI missing", "Date of service is outside insurance coverage effective dates": "service date outside the coverage dates",
             "Payment reason codes are missing or do not balance.": "payment reason codes missing or out of balance", "MSP code required": "Medicare secondary payer code missing",
             "Subscriber sex is invalid for insurance coverage": "subscriber details invalid", 'Bill Insurance = "No" at charge level': "charge set not to bill insurance",
             "missing data / dx": "missing data or diagnosis", "advisory": "advisory only", "future DOS from the feed": "date of service in the future",
             "AAA01 CH FH  PREF0288:INVALID PAYER ID/CPID": "payer ID rejected by the clearinghouse", "AAA01 PA CATEGORY: RETURNED AS UNPROCESSABLE CLAIM": "returned as unprocessable",
             "AAA01 CH EC  MISSING PAYER CITY": "payer address incomplete", "AAA01 CH FH  PREF0283:MISSING PAYER DOC CONTROL NUM": "claim control number missing",
             "AAA01 CH AM  PREF0201:MISSING ORIGINAL REF NUMBER": "original claim number missing", "AAA01 PA  REJCTD FOR INVAL INFO": "rejected for invalid information",
             "AAA01 PA  ACCEPTANCE INTO ADJUDICATION": "accepted, waiting to clear", "AAA01 PA SUBSCRIBER ID IS EIGHT NUMERIC CHARACTERS": "subscriber ID rejected",
             "AAA01 CH FI  PSBR0134:INVALID PAYER RESP SEQ NUM CODE": "payer order code invalid", None: "reason not recorded", "": "reason not recorded", "brand new words": "other"}
    wrong = {k: md.kind_phrase(k) for k, v in kinds.items() if md.kind_phrase(k) != v}
    check("3d. every kind of line seen in real reports maps to its fixed phrase, and the column names to the four keys",
          not wrong and [md.column_key(x) for x in ("unbilled", "claim inspector", "claim_inspector", "CI", "exclusions run 1700001", "exclusions", "EXC", "Charge Review", "feed", None)]
          == ["unbilled", "claim_inspector", "claim_inspector", "claim_inspector", "exclusions", "exclusions", "exclusions", "charge_review", None, None], wrong)
    # a count is only ever a count: what stands in a line's 'visits' can be the visit NUMBERS themselves (the three shapes real reports already carry on other lines)
    r2 = copy_world(tmp, "counts")
    odd = [{"column": "Unbilled", "kind": "brand new words", "visits": VISIT_S + "," + VISIT2_S},                 # a text of two visit numbers
           {"column": "Exclusions", "kind": "missing data / dx", "visits": int(VISIT3_S)},                        # one visit number, written as a number
           {"column": "Unbilled", "kind": "Insurance order is missing on visit", "visits": VISIT_S},              # one alone, as a text
           {"column": "claim inspector", "kind": "advisory", "visits": 3}, {"column": "unbilled", "kind": "?", "visits": 2.0},
           {"column": "claim inspector", "kind": "missing data / dx", "visits": "7", "ids": ["a", "b"]},          # a text is not read: the ids are counted
           {"column": "exclusions", "kind": "advisory", "visits": 1000}, {"column": "charge review", "kind": "advisory", "visits": True},
           {"column": "unbilled", "kind": "advisory", "visits": 2.5}, {"column": "unbilled", "kind": "advisory", "visits": -1}, {"column": "unbilled", "kind": "advisory", "visits": None}]
    put(os.path.join(r2, "reports", "button", "2026-12-07T0039Z.json"), report("2026-12-07T0039Z", "2026-12-07T01:10:00Z", cols("12", int(VISIT3_S), 2, 4.0), lines=odd))
    o = os.path.join(tmp, "out_counts"); c2, l2, e2 = full(r2, ws, o); printed += [l2, e2]; k2 = docs(o)["status"]["columns"]; t2 = all_text(o)
    check("3e. a count is only ever a count: a text of visit numbers, one visit number alone and a number too large for a line are left out (never turned into a count), a whole float and a list of ids count; "
          "a column count written as a text, or larger than a column can hold, is empty (its lines stay: no count stands above them) - and none of the numbers reaches any file",
          c2 == 0 and k2["lines"] == [{"column": "claim_inspector", "text": "advisory only", "visits": 3}, {"column": "claim_inspector", "text": "missing data or diagnosis", "visits": 2},
                                      {"column": "unbilled", "text": "reason not recorded", "visits": 2}]
          and [k2[k] for k in md.COLS] == [None, None, 2, 4] and (k2["trend"]["charge_review"][-1], k2["trend"]["claim_inspector"][-1], k2["trend"]["exclusions"][-1]) == (None, None, 4)
          and not any(s in t2 or s in l2 + e2 for s in (VISIT_S, VISIT2_S, VISIT3_S)) and all(isinstance(x["visits"], int) and 0 < x["visits"] <= md.LINE_VISITS_MAX for x in k2["lines"])
          and (md.count_of("12", 99), md.count_of(12, 99), md.count_of(12.0, 99), md.count_of(100, 99), md.count_of(True, 99), md.count_of(-1, 99), md.count_of(float("nan"), 99)) == (None, 12, 12, None, None, None, None),
          (c2, k2))
    # the lines are the kinds the run listed BEFORE it worked the columns (run_all.py lists them from its first scan): they may stand only under a count they add up to.
    # (The first real documents, 12/7/2026: a run that found a full Unbilled column and cleared most of it showed every kind it had found under the small count it left.)
    r3 = copy_world(tmp, "cleared")
    found = [{"column": "unbilled", "kind": "A payment from the prior payor is required before another claim can be", "visits": 9, "ids": "v%s v%s" % (VISIT_S, VISIT2_S)},
             {"column": "unbilled", "kind": "?", "visits": 3}, {"column": "unbilled", "kind": "Insurance order is missing on visit", "visits": 1},
             {"column": "exclusions run 1700003", "kind": "AAA01 PA  ACCEPTANCE INTO ADJUDICATION", "visits": 3},
             {"column": "exclusions run 1700003", "kind": "AAA01 CH FH  PREF0283:MISSING PAYER DOC CONTROL NUM", "visits": 1},
             {"column": "exclusions run 1700004", "kind": "AAA01 CH FH  PREF0288:INVALID PAYER ID/CPID", "visits": 1},
             {"column": "claim inspector", "kind": "missing data / dx", "visits": 2}]
    put(os.path.join(r3, "reports", "button", "2026-12-07T0039Z.json"), report("2026-12-07T0039Z", "2026-12-07T01:10:00Z", cols(0, 0, 3, 5), lines=found))
    o = os.path.join(tmp, "out_cleared"); c3, l3, e3 = full(r3, ws, o); printed += [l3, e3]; k3 = docs(o)["status"]["columns"]
    pairs = lambda got: [(x["column"], x["visits"]) for x in got]
    check("3f. the lines are what the run listed BEFORE it worked the columns: a column the run cleared (13 listed, 3 left) or emptied (2 listed, none left) shows no line - a line never contradicts "
          "the count above it; a column the run left as it found it (5 and 5) keeps its lines; a column whose count is not on hand keeps them too, and without any count every line is listed",
          c3 == 0 and [k3[k] for k in md.COLS] == [0, 0, 3, 5]
          and k3["lines"] == [{"column": "exclusions", "text": "accepted, waiting to clear", "visits": 3}, {"column": "exclusions", "text": "claim control number missing", "visits": 1},
                              {"column": "exclusions", "text": "payer ID rejected by the clearinghouse", "visits": 1}]
          and pairs(md.column_lines({"lines": found}, {"charge_review": 0, "claim_inspector": None, "unbilled": 13, "exclusions": 4})) == [("unbilled", 9), ("unbilled", 3), ("claim_inspector", 2), ("unbilled", 1)]
          and pairs(md.column_lines({"lines": found})) == [("unbilled", 9), ("unbilled", 3), ("exclusions", 3), ("claim_inspector", 2)]
          and md.column_lines({"lines": found}, {}) == md.column_lines({"lines": found}) and md.column_lines(None, cols(0, 0, 3, 5)) == [] and md.column_lines({"lines": found}, cols(0, 0, 0, 0)) == [],
          (c3, k3))

    # ---- 4. the back-end processes -----------------------------------------------------------------------------------------------------
    P = {p["key"]: p for p in st["processes"]}
    check("4a. seven processes, each with its last proven time and a headline composed from numbers; the Billing Button is on demand (never late)",
          list(P) == ["columns", "cascade", "feed", "db_copy", "facesheets", "scorecard", "button"]
          and (P["columns"]["last_at"], P["columns"]["headline"], P["columns"]["expect_every_h"]) == ("2026-12-06T18:47:00Z", "0 / 1 / 2 / 4 after the run", 6)
          and (P["cascade"]["last_at"], P["cascade"]["headline"], P["cascade"]["expect_every_h"]) == ("2026-12-05T06:00:00Z", "0 checked, 0 changed", 24)
          and (P["feed"]["last_at"], P["feed"]["headline"], P["feed"]["last_ok"]) == ("2026-12-07T01:35:40Z", "nothing new; newest file 12/06", True)
          and (P["db_copy"]["last_at"], P["db_copy"]["headline"]) == ("2026-12-06T08:39:49Z", "2 pages checked, 1 changed")
          and (P["facesheets"]["last_at"], P["facesheets"]["headline"]) == ("2026-12-07T01:02:00Z", "6 cards on your turn: 2 face sheets, 4 decisions")
          and (P["scorecard"]["last_at"], P["scorecard"]["headline"], P["scorecard"]["expect_every_h"]) == ("2026-12-07T05:50:00Z", "week of 11/30 to 12/06", 168)
          and (P["button"]["last_at"], P["button"]["headline"], P["button"]["expect_every_h"]) == ("2026-12-03T15:40:00Z", "7 / 7 / 7 / 7 after the press", None)
          and all(p["last_ok"] is True for p in P.values()), st["processes"])
    f4 = st["feed"]
    check("4b. the feed block: the newest file's date only (never the rest of a file name), the last ingest and what it entered, the last check - a swept row keeps its own time - and the newest date of service",
          f4 == {"newest_file": "20261206", "last_ingest_at": "2026-12-06T13:02:01Z", "last_ingest_entered": 1, "last_check_at": "2026-12-07T01:35:40Z", "last_check_result": "nothing_new",
                 "newest_dos": "2026-12-05"}, f4)
    seen = {}
    for routine, stamp in (("columns", "20261206T1839Z"), ("columns", STAMP), ("cascade", "20261205T0535Z"), ("cascade", STAMP), ("feed", STAMP), ("button", "20261203T1500Z"), ("button", STAMP)):
        o = os.path.join(tmp, "out_r_%s_%s" % (routine, stamp)); c2, l2, e2 = full(repo, ws, o, "--routine", routine, stamp=stamp); printed += [l2, e2]
        d2 = docs(o, stamp)["status"]; seen[(routine, stamp == STAMP)] = (c2, {p["key"]: p for p in d2["processes"]}[routine], d2["by"], d2["feed"])
    check("4c. the routine named by --routine has just run: its time is now and it is ok; its headline is its own numbers when its own record is on hand, else 'finished just now'",
          all(v[0] == 0 and v[1]["last_at"] == NOW_S and v[1]["last_ok"] is True for v in seen.values())
          and seen[("columns", False)][1]["headline"] == "0 / 1 / 2 / 4 after the run" and seen[("columns", True)][1]["headline"] == "finished just now; last reading 0 / 1 / 2 / 4"
          and seen[("cascade", False)][1]["headline"] == "0 checked, 0 changed" and seen[("cascade", True)][1]["headline"] == "finished just now; last night on record: 0 checked, 0 changed"
          and seen[("feed", True)][1]["headline"] == "nothing new; newest file 12/06" and seen[("feed", True)][3]["last_check_at"] == NOW_S
          and seen[("button", False)][1]["headline"] == "7 / 7 / 7 / 7 after the press" and seen[("button", True)][1]["headline"] == "finished just now"
          and [seen[k][2] for k in (("columns", True), ("cascade", True), ("feed", True), ("button", True))] == ["columns run", "nightly cascade", "feed check", "Billing Button"],
          {k: (v[1]["last_at"], v[1]["headline"]) for k, v in seen.items()})
    # 12/7/2026 - the light must tell the truth about its own run. Until then the columns run, the cascade and the Billing Button named by
    # --routine were written as ok whatever had happened to them. Two wrong nights: a login to AdvancedMD that failed (relogin() of
    # scripts/helpers/amd.py leaves its lock file in the workspace, and refuses to try again while the file lies there), and a run whose own
    # report says failed. One call per light, without the database.
    LOCKED = "did not log in to AdvancedMD (login lock)"
    lock_text = "attempt in progress %s\n" % NOW.strftime("%m/%d/%Y %I:%M:%S %p")     # what amd.py's relogin() writes into the file before its one try

    def light(world_, ws_, name, routine, stamp=STAMP, now=NOW_S):
        """ONE call for the run lights, without the database: (exit code, the process rows by key, the status notes)"""
        o_ = os.path.join(tmp, "out_light_" + name); code_, text_, err_ = build(world_, ws_, o_, "--no-neon", "--routine", routine, stamp=stamp, now=now); printed.extend([text_, err_])
        d_ = docs(o_, stamp)["status"]
        return code_, {x["key"]: x for x in d_["processes"]}, d_["notes"]

    def rows_but(key=None, **new):
        """the process rows the files alone give (check 4a's, without the database's scorecard) - ONE of them changed"""
        return {k: (dict(v, **new) if k == key else v) for k, v in P.items() if k != "scorecard"}

    def brief(p): return p and (p["last_at"], p["last_ok"], p["headline"])

    ws_lock = os.path.join(tmp, "ws_lock"); put(os.path.join(ws_lock, ".amd_login_lock"), lock_text)
    PAIRS = (("columns", "20261206T1839Z"), ("columns", STAMP), ("cascade", "20261205T0535Z"), ("cascade", STAMP), ("button", "20261203T1500Z"), ("button", STAMP))   # check 4c's calls: the run's own record on hand, and not
    lk = {(r, s == STAMP): light(repo, ws_lock, "lock_%s_%s" % (r, s), r, s) for r, s in PAIRS + (("feed", STAMP), ("manual", STAMP))}
    check("4c2. the AdvancedMD login lock in the run's workspace (.amd_login_lock - amd.py's relogin() leaves it when its one login try fails, and refuses to try again while it lies there): the "
          "columns run, the cascade and the Billing Button named by --routine are NOT ok and say so in the one fixed headline, in place of their numbers and of 'finished just now' - with the run's "
          "own record on hand or not; every row built for another routine, also under the feed check and under no routine at all, is what it is without the lock; no row and no note is lost",
          all(v[0] == 0 and md.NOTES["processes"] not in v[2] for v in lk.values())
          and all(lk[(r, s == STAMP)][1] == rows_but(r, last_at=NOW_S, last_ok=False, headline=LOCKED) for r, s in PAIRS)
          and lk[("feed", True)][1] == rows_but("feed", last_at=NOW_S) and lk[("manual", True)][1] == rows_but(),
          {k: [brief(v[1].get(x)) for x in ("columns", "cascade", "button")] for k, v in lk.items()})
    ws_calm = os.path.join(tmp, "ws_calm"); os.makedirs(ws_calm); RUN_S, ENDED_S = "2026-12-07T0639Z", "2026-12-07T06:38:00Z"     # a workspace without the lock; this run's stamp as its own report writes it, and when it ended
    READ = "finished just now; last reading 0 / 1 / 2 / 4"            # a columns run's own call when its own report holds no reading: the last reading on hand is the evening's
    # per report: the routine, the four columns it read (or none), its trigger, the headline on the run's own call, the headline on a call that is not the run's own (None: the files do not show the report)
    OWN = {"press": ("button", cols(3, 0, 1, 2), md.BUTTON_TRIGGER, "3 / 0 / 1 / 2 after the press", "3 / 0 / 1 / 2 after the press"),            # a press that read the four columns
           "press_bare": ("button", None, md.BUTTON_TRIGGER, "finished just now", "press finished; no column reading recorded"),                # a press that read none
           "run": ("columns", cols(3, 0, 1, 2), None, "3 / 0 / 1 / 2 after the run", "3 / 0 / 1 / 2 after the run"),                             # a columns run's own report, with its reading
           "run_bare": ("columns", None, None, READ, None)}       # ... and with none - the one shape in which the engine says failed (tools/button/run_all.py: its bootstrap failed, or every step did): no reading, so no later call sees it
    ownrep, ownworld, other = {}, {}, {}                               # per report and what it says: (the run's own call, a call that is not the run's own - the files alone)
    for knd, (r_, after_, trig_, _h1, _h2) in OWN.items():
        for stat in ("failed", "warn", "ok"):
            w_ = ownworld[(knd, stat)] = copy_world(tmp, "own_%s_%s" % (knd, stat)); put(os.path.join(w_, "reports", "button", RUN_S + ".json"), report(RUN_S, ENDED_S, after_, trigger=trig_, status=stat))
            ownrep[(knd, stat)] = (light(w_, ws_calm, "own_%s_%s" % (knd, stat), r_), light(w_, ws_calm, "own_%s_%s_files" % (knd, stat), "manual"))
        # the failed report once more, with ANOTHER run's newer report beside it (no press, no reading - as the cascade's engine report is): the newest report on hand is then not this run's
        w_ = copy_world(tmp, "own_%s_failed_other" % knd); put(os.path.join(w_, "reports", "button", RUN_S + ".json"), report(RUN_S, ENDED_S, after_, trigger=trig_, status="failed"))
        put(os.path.join(w_, "reports", "button", "2026-12-07T0635Z.json"), report("2026-12-07T0635Z", "2026-12-07T06:38:30Z", None)); other[knd] = light(w_, ws_calm, "own_%s_failed_other" % knd, r_)
    own_says = lambda stat, ok: all(ownrep[(knd, stat)][0][1] == rows_but(r_, last_at=NOW_S, last_ok=ok, headline=h_own)
                                    and ownrep[(knd, stat)][1][1] == (rows_but(r_, last_at=ENDED_S, last_ok=ok, headline=h_files) if h_files else rows_but())
                                    for knd, (r_, _a, _t, h_own, h_files) in OWN.items())
    casc_eng = light(ownworld[("run_bare", "failed")], ws_calm, "own_engine_failed_cascade", "cascade")     # a cascade night under the same stamp: that report is then the cascade's own engine report
    check("4c3. a run whose OWN report says failed is not ok on its own call: the Billing Button's press - with the four numbers it read, or 'finished just now' when it read none - and a columns "
          "run - with the reading its own report holds, or with none (the one shape in which the engine says failed) - also when another run's newer report lies beside it; a call that is not the "
          "run's own reads the files as it always did: a failed press and a failed report with a reading the same (that light does not turn with the next call), a failed report without a reading "
          "not at all (the last reading stands); the cascade does not follow its engine report (its ERA step's alone - cascade.txt STEP 3)",
          all(a[0] == 0 and b[0] == 0 and md.NOTES["processes"] not in a[2] + b[2] for a, b in ownrep.values()) and own_says("failed", False)
          and all(v[0] == 0 and v[1] == ownrep[(knd, "failed")][0][1] for knd, v in other.items())
          and casc_eng[0] == 0 and casc_eng[1] == dict(rows_but(), cascade=seen[("cascade", True)][1]),
          ({k: [brief(v[i][1].get(OWN[k[0]][0])) for i in (0, 1)] for k, v in ownrep.items() if k[1] == "failed"}, {k: brief(v[1].get(OWN[k][0])) for k, v in other.items()}, brief(casc_eng[1].get("cascade"))))
    calm = {(r, s == STAMP): light(repo, ws_calm, "calm_%s_%s" % (r, s), r, s) for r, s in PAIRS}
    LATER_S, LATER_NOW = "20261207T1239Z", "2026-12-07T12:39:00Z"     # the next run of the same routine, six hours on, its own report not on hand: the newest report on file is the failed one of the run before
    nextrun = {knd: light(ownworld[(knd, "failed")], ws_calm, "own_%s_failed_later" % knd, r_, LATER_S, LATER_NOW)[1] for knd, (r_, _a, _t, _h1, _h2) in OWN.items()}
    ws_swing = os.path.join(tmp, "ws_swing"); os.makedirs(ws_swing); swing = []
    for phase in ("before", "locked", "after"):
        if phase == "locked": put(os.path.join(ws_swing, ".amd_login_lock"), lock_text)
        if phase == "after": os.remove(os.path.join(ws_swing, ".amd_login_lock"))     # what amd.py does once a login worked
        swing.append(light(repo, ws_swing, "swing_" + phase, "columns")[1].get("columns"))
    check("4c4. an ordinary night reads as before - no lock, and the run's own report says ok or warn: ok, with its own numbers; no own report: ok, with the headlines of 4c - also when the "
          "newest report on file is the FAILED one of the run before (another run's report is not this run's) - and the light follows the lock: the night the lock lies in the workspace the "
          "run is not ok, and once a login that worked has removed it the same call is ok again, word for word as before",
          own_says("ok", True) and own_says("warn", True) and all(v[0] == 0 and v[1] == dict(rows_but(), **{k[0]: seen[k][1]}) for k, v in calm.items())
          and nextrun["press"] == nextrun["press_bare"] == rows_but("button", last_at=LATER_NOW, headline="finished just now")
          and nextrun["run"] == rows_but("columns", last_at=LATER_NOW, headline="finished just now; last reading 3 / 0 / 1 / 2") and nextrun["run_bare"] == rows_but("columns", last_at=LATER_NOW, headline=READ)
          and swing[0] == swing[2] == seen[("columns", True)][1] and swing[1] == dict(swing[0], last_ok=False, headline=LOCKED),
          ([brief(x) for x in swing], {k: brief(v[1].get(k[0])) for k, v in calm.items()}, {k: brief(v.get(OWN[k][0])) for k, v in nextrun.items()}))

    def ws_with(name, make):
        """a new workspace into which `make` puts one thing"""
        w_ = os.path.join(tmp, "ws_" + name); os.makedirs(w_); make(w_)
        return w_
    shapes = {"folder": lambda w_: os.makedirs(os.path.join(w_, ".amd_login_lock", "x")),                                          # a FOLDER of the lock's name, and not an empty one
              "like": lambda w_: [put(os.path.join(w_, n), lock_text) for n in (".amd_login_lock.old", "amd_login_lock", ".columns_run.lock", "registers/.amd_login_lock", "outbox/.amd_login_lock")],
              "link": lambda w_: os.symlink(os.path.join(w_, "gone"), os.path.join(w_, ".amd_login_lock"))}                        # a link of the lock's name that leads nowhere
    put(os.path.join(tmp, "ws_file"), "a file where the workspace should be\n")
    places = dict({name: ws_with("lock_" + name, make) for name, make in shapes.items()}, file=os.path.join(tmp, "ws_file"), none=os.path.join(tmp, "ws_none"))
    sh = {(name, r): light(repo, w_, "lock_%s_%s" % (name, r), r) for name, w_ in places.items() for r in ("columns", "cascade", "button")}     # each shape under each of the three routines that look for the lock
    amd_src = open(os.path.join(ROOT, "scripts", "helpers", "amd.py"), encoding="utf-8").read(); amd_lock = re.search(r'(?m)^LOCK = "([^"\n]+)"', amd_src)
    check("4c5. the lock is looked for where amd.py keeps it and the way amd.py asks for it (its LOCK is this very file of the default workspace, and its test is os.path.exists) - by the columns "
          "run, the cascade and the Billing Button alike: a FOLDER of that name is the lock all the same; a file of a like name, the name in another folder of the workspace, a link of that name "
          "that leads nowhere, a workspace that is a file or is not there at all: no lock - and none of them costs a row, a note or the exit code",
          amd_lock is not None and amd_lock.group(1) == os.path.join(md.DEFAULT_WS, ".amd_login_lock") and "if os.path.exists(LOCK):" in amd_src
          and all(v[0] == 0 and md.NOTES["processes"] not in v[2] for v in sh.values())
          and all(sh[("folder", r)][1] == rows_but(r, last_at=NOW_S, last_ok=False, headline=LOCKED) for r in ("columns", "cascade", "button"))
          and all(sh[(k, r)][1] == dict(rows_but(), **{r: seen[(r, True)][1]}) for k in ("like", "link", "file", "none") for r in ("columns", "cascade", "button")),
          {"%s/%s" % k: (v[0], brief(v[1].get(k[1]))) for k, v in sh.items()})
    # TWO reports under ONE stamp - <stamp>.json and, ended 40 seconds after it, <stamp>-engine.json (reports/button/ holds both kinds of name).
    # Per pair: the first report and the second (the columns it read or none, its trigger, what it says), the routine named, whether its light is ok, its headline
    ENDED2_S = "2026-12-07T06:38:40Z"; RAN, PRESSED = "3 / 0 / 1 / 2 after the run", "3 / 0 / 1 / 2 after the press"
    TWO = {"second_try": ((None, None, "failed"), (cols(3, 0, 1, 2), None, "ok"), "columns", True, RAN),                     # a first try that failed outright, a second that read the columns
           "then_failed": ((cols(3, 0, 1, 2), None, "ok"), (None, None, "failed"), "columns", False, RAN),                   # the columns read, then a report that says failed
           "reading_failed": ((cols(3, 0, 1, 2), None, "failed"), (None, None, "ok"), "columns", False, RAN),                # the run's own reading says failed: a later report without a reading does not mend it
           "press_beside": ((cols(3, 0, 1, 2), None, "ok"), (None, md.BUTTON_TRIGGER, "failed"), "columns", True, RAN),      # a failed press under the same stamp is the Button's, not the columns run's
           "run_beside": ((cols(3, 0, 1, 2), md.BUTTON_TRIGGER, "ok"), (None, None, "failed"), "button", True, PRESSED)}     # a failed run report under the same stamp is not the press's
    two = {}
    for name, (first, second, r_, _ok, _h) in TWO.items():
        w_ = copy_world(tmp, "two_" + name)
        for tail, ended, (after_, trig_, stat) in ((".json", ENDED_S, first), ("-engine.json", ENDED2_S, second)):
            put(os.path.join(w_, "reports", "button", RUN_S + tail), report(RUN_S, ended, after_, trigger=trig_, status=stat))
        two[name] = (light(w_, ws_calm, "two_" + name, r_), light(w_, ws_calm, "two_%s_files" % name, "manual"))     # the run's own call, and what the files alone give
    check("4c6. two reports under the run's own stamp: the columns run is not ok when the NEWEST of its reports (no press) says failed, or its own column reading does - a first try that failed "
          "and a second that read the columns: ok; the columns read and then a report that says failed: not ok; a reading that says failed and then a report that says ok: not ok - and a press "
          "under the same stamp is the Button's, a run's report under the same stamp is not the press's: each light follows its own; every other row is what the files alone give",
          all(a[0] == 0 and b[0] == 0 and a[1] == dict(b[1], **{r_: dict(P[r_], last_at=NOW_S, last_ok=ok, headline=h)}) for (a, b), (_f, _s, r_, ok, h) in zip(two.values(), TWO.values())),
          {k: brief(v[0][1].get(TWO[k][2])) for k, v in two.items()})
    put(os.path.join(ws, "outbox", "practice_db", STAMP, "docs", "feed_checks__%s.json" % STAMP), {"schema": "practice-feed-check/1", "stamp": STAMP, "at": ago(0.1), "result": "blocked", "line": PLANT})
    o = os.path.join(tmp, "out_blocked"); c2, l2, e2 = full(repo, ws, o, "--routine", "feed"); printed += [l2, e2]; d2 = docs(o)["status"]; pf = {p["key"]: p for p in d2["processes"]}["feed"]
    shutil.rmtree(os.path.join(ws, "outbox", "practice_db"))
    check("4d. a feed check that was blocked says so (the run's own Practice Database row is the one file that knows): result 'blocked', not ok, a fixed headline",
          c2 == 0 and d2["feed"]["last_check_result"] == "blocked" and pf["last_ok"] is False and pf["headline"] == "the last check was blocked; newest file 12/06" and pf["last_at"] == NOW_S, (d2["feed"], pf))
    # the live stamps carry dashes: practice_db.py names its folder by the stamp as given and the file by the stamp without dashes
    DASHED = "2026-12-07T0639Z"
    put(os.path.join(ws, "outbox", "practice_db", DASHED, "docs", "feed_checks__%s.json" % STAMP), {"schema": "practice-feed-check/1", "stamp": DASHED, "at": ago(0.1), "result": "blocked", "line": PLANT})
    o = os.path.join(tmp, "out_blocked_dashed"); c2, l2, e2 = build(repo, ws, o, "--no-neon", "--routine", "feed", stamp=DASHED); printed += [l2, e2]; d2 = docs(o)["status"]
    r2 = copy_world(tmp, "tie")                                        # the written register already lists this very check, at the same second, as an ordinary row
    with open(os.path.join(r2, "practices", "ehpa", "registers", "practice_db_written.jsonl"), "a", encoding="utf-8") as fh: fh.write(json.dumps({"at": NOW_S, "by": DASHED, "k": "feed_checks/" + STAMP}) + "\n")
    o = os.path.join(tmp, "out_blocked_tie"); c3, l3, e3 = build(r2, ws, o, "--no-neon", stamp=DASHED); printed += [l3, e3]; d3 = docs(o)["status"]
    shutil.rmtree(os.path.join(ws, "outbox", "practice_db"))
    o = os.path.join(tmp, "out_tie_plain"); c4, l4, e4 = build(r2, ws, o, "--no-neon", stamp=DASHED); printed += [l4, e4]; d4 = docs(o)["status"]
    check("4e. the run's own feed-check row is found when the run writes its stamp with dashes (the folder dashed, the file not), and it never loses to a register row of the same check at the same second",
          (c2, c3, c4) == (0, 0, 0) and d2["feed"]["last_check_result"] == "blocked" and d2["feed"]["last_check_at"] == NOW_S
          and (d3["feed"]["last_check_result"], d3["feed"]["last_check_at"]) == ("blocked", NOW_S) and {p["key"]: p for p in d3["processes"]}["feed"]["last_ok"] is False
          and (d4["feed"]["last_check_result"], d4["feed"]["last_check_at"]) == ("nothing_new", NOW_S), (d2["feed"], d3["feed"], d4["feed"]))
    # tonight's face-sheets register is still in the WORKSPACE when the step runs (it reaches main with the run's commit)
    ws3 = os.path.join(tmp, "ws_evening"); r3 = [dict(c, id=k) for k, c in list(cards().items())[:3]]
    put(os.path.join(ws3, "registers", "board_turn_%s.json" % DASHED), {"stamp": DASHED, "at": "2026-12-07T06:35:00Z", "cards_read": 3, "your_turn": 9, "facesheet": {"n": 4, "dollars": 1.0},
                                                                         "decision": {"n": 5, "dollars": 2.0}, "rows": [{"charts": [CHART_S], "kind": "facesheet", "text": PLANT}]})
    put(os.path.join(ws3, "items_three.json"), r3); aged(os.path.join(ws3, "items_three.json"))
    o = os.path.join(tmp, "out_evening"); c2, l2, e2 = build(repo, ws3, o, "--no-neon", "--routine", "columns", "--board-items", os.path.join(ws3, "items_three.json"), stamp=DASHED); printed += [l2, e2]
    d2 = docs(o)["status"]; pe = {p["key"]: p for p in d2["processes"]}["facesheets"]
    check("4f. tonight's face-sheets register is read from the workspace's registers folder as well: the status shows tonight's e-mail, not yesterday's - and the run's own register never measures "
          "its own board read (3 cards against the 10 of the run before: a page, not the board - not used, and the line says so)",
          c2 == 0 and (pe["last_at"], pe["headline"]) == ("2026-12-07T06:35:00Z", "9 cards on your turn: 4 face sheets, 5 decisions") and P["facesheets"]["last_at"] == "2026-12-07T01:02:00Z"
          and md.NOTES["lists_short"] in d2["notes"] and " ; board read not used (shorter than the last full read) ; page url not set" in l2 and "skipped lists (no source)" in l2, (pe, l2))
    r2 = copy_world(tmp, "gap")                                        # the Practice Database page was sent a batch (in two parts) that main has no register for
    with open(os.path.join(r2, "practices", "ehpa", "registers", "practice_db_written.jsonl"), "a", encoding="utf-8") as fh:
        fh.write("".join(json.dumps({"at": "2026-11-20T03:30:00Z", "by": "2026-11-20T0312Z", "k": k}) + "\n" for k in (
            "feed_batches/20261120T0312Z", "feed_batches/20261120T0312Z.p2", "feed_batches/20261202T1904ZR", "feed_batches/1028", "feed_batches/" + PLANT, "feed_checks/20261120T0312Z")))
    o = os.path.join(tmp, "out_gap"); c2, l2, e2 = full(r2, ws, o); printed += [l2, e2]; d2 = docs(o); g2 = get(os.path.join(o, "summary.json"))["headline"]["feed_batches_missing"]
    r3 = copy_world(tmp, "gap_two")                                    # ... and a second batch, the evening after
    shutil.copy(os.path.join(r2, "practices", "ehpa", "registers", "practice_db_written.jsonl"), os.path.join(r3, "practices", "ehpa", "registers", "practice_db_written.jsonl"))
    with open(os.path.join(r3, "practices", "ehpa", "registers", "practice_db_written.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"at": "2026-11-21T03:30:00Z", "by": "2026-11-21T0312Z", "k": "feed_batches/20261121T0312Z"}) + "\n")
    o = os.path.join(tmp, "out_gap_two"); c3, l3, e3 = full(r3, ws, o); printed += [l3, e3]; d3 = docs(o); g3 = get(os.path.join(o, "summary.json"))["headline"]["feed_batches_missing"]
    check("4g. a feed batch the Practice Database page was sent and main has no register for: a fixed note says the older days may read low and the summary names the batch once (its stamp only); "
          "two such batches get the note that says more than one; with every sent batch on hand there is no note",
          c2 == 0 and md.NOTES["feed_gap"] in d2["status"]["notes"] and md.NOTES["feed_gap_many"] not in d2["status"]["notes"] and g2 == {"n": 1, "stamps": ["20261120T0312Z"]} and d2["series"] == se
          and c3 == 0 and md.NOTES["feed_gap_many"] in d3["status"]["notes"] and md.NOTES["feed_gap"] not in d3["status"]["notes"] and g3 == {"n": 2, "stamps": ["20261120T0312Z", "20261121T0312Z"]}
          and not any(md.NOTES[k] in st["notes"] for k in ("feed_gap", "feed_gap_many")) and get(os.path.join(out1, "summary.json"))["headline"]["feed_batches_missing"] == {"n": 0, "stamps": []},
          (g2, g3, d2["status"]["notes"]))

    # ---- 5. the list rule (LIST-RULE 2) ------------------------------------------------------------------------------------------------
    cats_file = get(os.path.join(ROOT, "boards", "templates", "irb_categories.json")); cats = md.load_categories(ROOT); fsf = cats_file["face_sheet"]; DEN = "denial-12345-678901"
    def placed(cid, need, ask=None, c=None, **more): return md.category(md.card_view(cid, dict({"need": need, "ask": ask}, **more), c or cats), c or cats)[:2]
    def where(cid, need, ask=None, c=None): return placed(cid, need, ask, c)[0]
    bad = [k for k, v in cats_file["by_label"].items() if where("fakecard-1", k + ": fake text") != v or where("fakecard-1", "  " + k + " ($12, v1, DOS 2026-11-28, 99232): fake text") != v
           or where(DEN, k + ": fake text") != v or where(DEN, k + " ($80.5, v1, DOS 2026-11-29, 99232): fake text", "decision") != v
           or where("fakecard-1", k.lower() + ": fake text", "facesheet") != "insurance" or where(DEN, k + ": fake text", "carrier") != "insurance"]
    spec = {"insurance": ["INSURANCE LOOK-UP", "CARRIER NEEDED", "EMPLOYER PLAN CARD NEEDED", "AUTHORIZATION"],
            "denials": ["DENIAL", "APPEAL", "APPEAL FOLLOW-UP", "RECORDS", "CREDENTIALING", "PLACE OF SERVICE", "CORRECTED CLAIM", "HOSPICE AFTER GV", "RE-DATE NOT FINISHED", "ASK THE PAYER", "ASK THE SECONDARY"],
            "questions": ["WHICH SECONDARY", "PLAN IN FORCE", "ONE DECISION", "DECIDE", "YOUR CALL", "PAST 12 MONTHS"]}
    check("5a. every label of the category file lands in its list - before a colon or before the work queue's '($..., v..., DOS ...)', on a card with a denial id and the work queue's ask as well; "
          "an ask for a face sheet or for the carrier outranks any label and any id - and the file holds exactly the 21 labels of the rule and its four steps in order: the face-sheet test, the "
          "other asks (carrier alone: a decision is no list), the label, a denial card id (a denial's own id, or one that ends -denials)",
          not bad and cats_file["by_label"] == {k: lst for lst, ks in spec.items() for k in ks} and cats_file["order"] == ["insurance", "denials", "questions"]
          and cats_file["by_ask"] == {"carrier": "insurance"} and cats_file["default"] == "questions" and cats_file["denial_id"] == "^(denial-[0-9x]+-[0-9]+|.+-denials)$"
          and sorted(cats_file["top_labels"]) == sorted(cats_file["by_label"]) and cats_file["label_pattern"] == md.LABEL_PATTERN
          and cats_file["rule_order"] == ["face_sheet", "by_ask", "by_label", "denial_id"] == cats["rule"] == list(md.RULE_ORDER)
          and (fsf["list"], fsf["label"], fsf["ask_yes"], fsf["ask_no"]) == ("insurance", "Face sheet needed", ["facesheet"], ["decision"])
          and cats_file["top_ask"] == {"carrier": "Carrier needed", "decision": "Decision"} and cats_file["top_other"] == "Other", bad)
    # step 1 is the evening e-mail's own test - kind_of() in scripts/helpers/facesheets_needed.py, a file this work never changes: the category file carries its patterns as data
    htext = open(fn.__file__, encoding="utf-8").read(); fdef = {n.name: n for n in ast.parse(htext).body if isinstance(n, ast.FunctionDef)}
    consts = lambda name: [n.value for n in ast.walk(fdef[name]) if isinstance(n, ast.Constant) and not isinstance(n.value, bool)]
    hstr = [x for x in consts("headline") if isinstance(x, str)]; hnum = sorted(x for x in consts("headline") if isinstance(x, int) and x > 1); hd = fsf["headline"]
    check("5a2. the face-sheet test is the e-mail's own, pattern for pattern: the two word patterns with their flags, the prefix its headline drops, its first sentence, its three numbers, and the "
          "two asks kind_of() answers before it reads a word",
          (fsf["words_yes"]["pattern"], fsf["words_yes"]["flags"]) == (fn.ASK_FACESHEET.pattern, "i") and (fsf["words_no"]["pattern"], fsf["words_no"]["flags"]) == (fn.ASK_DECISION.pattern, "i")
          and bool(fn.ASK_FACESHEET.flags & re.I) and bool(fn.ASK_DECISION.flags & re.I)
          and hd["prefix"]["pattern"] in hstr and hd["first_sentence"]["pattern"] in hstr and (hd["prefix"]["flags"], hd["first_sentence"]["flags"]) == ("i", "")
          and "flags=re.I" in ast.get_source_segment(htext, fdef["headline"]) and ast.get_source_segment(htext, fdef["headline"]).count("re.") == 3
          and hnum == sorted([hd["max_len"], hd["cut_at"], hd["cut_at"], hd["cut_min"]]) == [80, 215, 215, 230]
          and sorted({x for x in consts("kind_of") if isinstance(x, str) and x.isalpha() and x not in ("ask", "need")}) == sorted(fsf["ask_yes"] + fsf["ask_no"]), (hstr, hnum))
    pre5 = ["", "WILLIAM: ", "william flag : ", "CLAUDE:", "DONE 11/20: ", "Resolved by the run: ", "Rebilled 12/1 : ", "NOTE: ", "DONE " + "x" * 41 + ": "]
    opn5 = ["", "Your call: ", "confirm or void ", "Add the carrier, then ", "which plan ", "Two visits past ", "Please ", "x" * 14 + ". ", "A first sentence that says nothing at all. "]
    wrd5 = ["face sheet", "Facesheet", "card", "cards", "discard", "member id", "member number", "member #", "medicare number", "MBI", "mbis", "authorization", "authorisation", "auth", "author",
            "does not match medicare", "number needed", "id needed", "paid needed", "nothing here"]
    tls5 = ["", " needed.", " needed for the visit. Then a second sentence with the word card in it.", "! more", " " + "y" * 240, " and " + "z " * 130]
    asks5 = ["", "facesheet", "decision", "carrier", "FACESHEET", "Decision", " facesheet ", "face sheet", 5]
    texts5 = [a + b + w + t for a in pre5 for b in opn5 for w in wrd5 for t in tls5]
    # the edges, to the character: a word that ends just before, at and just after the last place a cut may fall; the least place a cut may fall; the longest text
    # that is not cut; the shortest first sentence - and the same behind characters a browser stores in two halves (the e-mail counts each as one)
    wide5 = chr(0x1F600) * 3; face5 = lambda t: md.face_sheet({"need": t}, cats["fs"])
    edge5 = (["x" * 100 + " " + "y" * n + " card " + "z" * 60 for n in range(104, 116)] + ["x" * n + " " + "z" * 50 + "-card-" + "z" * 200 for n in range(77, 85)]
             + ["q" * n + " card" for n in range(221, 231)] + ["x" * n + ". The card is needed." for n in range(12, 18)]
             + [wide5 + "x" * 97 + " " + "y" * n + " card " + "z" * 60 for n in range(104, 116)] + [wide5 + "q" * n + " card" for n in range(218, 228)])
    edges5 = [[face5("x" * 100 + " " + "y" * n + " card " + "z" * 60) for n in (108, 109)], [face5("x" * n + " " + "z" * 50 + "-card-" + "z" * 200) for n in (80, 81)],
              [face5("q" * n + " card") for n in (225, 226)], [face5("x" * n + ". The card is needed.") for n in (14, 15)],
              [face5(wide5 + "x" * 97 + " " + "y" * n + " card " + "z" * 60) for n in (108, 109)], [face5(wide5 + "q" * n + " card") for n in (222, 223)]]
    swept = [{"need": t} for t in texts5 + edge5] + [{"need": t, "ask": a} for t in texts5[::7] for a in asks5]
    diff5 = [c for c in swept if md.face_sheet(c, cats["fs"]) != (fn.kind_of(c) == "facesheet")]; yes5 = sum(1 for c in swept if md.face_sheet(c, cats["fs"]))
    odd_needs = [None, 5, 0, ["Face sheet needed"], {"a": "card"}]
    check("5a3. swept over %d invented cards (status prefixes, opening words, every word of the vocabulary and its near misses, long and short texts, asks in every spelling), the step's test "
          "and the e-mail's kind_of() never part ways: step 1 says yes exactly when kind_of() says 'facesheet' - also at the edges, to the character: a blank at place 214 is the last a "
          "long text is cut at (215 is not), place 81 the first, 230 characters are not cut (231 are), a first sentence has 15 characters before its end mark, and a character a "
          "browser stores in two halves counts as one; a need that is not a text answers no here, as on the board page (the e-mail would read its written-out form)" % len(swept),
          not diff5 and edges5 == [[True, False]] * 6 and len(swept) > 20000 and 2000 < yes5 < len(swept) - 2000 and [md.face_sheet({"need": x}, cats["fs"]) for x in odd_needs] == [False] * 5
          and [fn.kind_of({"need": x}) == "facesheet" for x in odd_needs] == [False, False, False, True, True], (len(diff5), diff5[:2], yes5))
    emb = open(os.path.join(ROOT, "boards", "embed_categories.py"), encoding="utf-8").read(); emb_ast = ast.parse(emb)

    def piece(text, tree, name):
        """the source text of one function or one assignment of a file"""
        for n in tree.body:
            if (isinstance(n, ast.FunctionDef) and n.name == name) or (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)): return ast.get_source_segment(text, n)
        return None
    shared = [k for k in ("ASK_WORD", "PORTABLE_TOKEN", "ID_PATTERN", "LABEL_PATTERN", "portable", "face_sheet_problem", "id_pattern_ok")
              if not piece(src, parsed, k) or piece(src, parsed, k) != piece(emb, emb_ast, k)]
    steps_emb = next((ast.literal_eval(n.value) for n in emb_ast.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "STEPS" for t in n.targets)), None)
    blanks = {chr(i) for i in range(0x110000) if chr(i).isspace()}
    in_class = {chr(i) for a, b in re.findall(r"\\u([0-9A-F]{4})(?:-\\u([0-9A-F]{4}))?", SP) for i in range(int(a, 16), int(b or a, 16) + 1)}
    stmt = md.SQL["items"] % FS_SQL
    check("5a4. the database's copy hands over ONE yes or no per card: the expression that works it out is made from the category file (fs_sql) and is, word for word, the text pinned at the top "
          "of this file - the text proven on PostgreSQL; its class of blanks is exactly Python's; with it the board question is still ONE read-only statement, and the card's words are named "
          "only inside the database; the pieces the board page's tool shares with this step (what a pattern may hold, when the face_sheet object is refused, which denial_id is taken, the ONE "
          "label pattern, the steps of the rule) are the same text in both files",
          cats["fs_sql"] == FS_SQL == md.fs_sql(fsf) and len(FS_SQL) == 1545 and SP == md.PG_SPACE and in_class == blanks and len(blanks) == 29
          and md.SQL["items"].count("%s") == 1 and "'fs', %s, " in md.SQL["items"] and md.SQL["items"].count("body->>'need'") == 1 and stmt.count("body->>'need'") == 2
          and re.match(r"^select\b", stmt) is not None and ";" not in stmt and "%" not in stmt and not shared and steps_emb is not None and tuple(steps_emb) == md.RULE_ORDER, (shared, steps_emb, len(FS_SQL)))
    check("5a5. lists from the database's copy are as of its newest FINISHED copy run, never earlier than its newest card: asked inside the same question (no new one: six questions, as "
          "before, under the same 30 seconds); the credentialing cards the same way",
          "greatest(max(loaded_at), (select max(at) from ops.load_log where source = 'insurance_refresh_board' and command = 'load-docs insurance_refresh_board'))::text, count(*) from raw.documents" in md.SQL["items"]
          and "greatest(loaded_at, (select max(at) from ops.load_log where source = 'credentialing_board' and command = 'load-docs credentialing_board'))::text from raw.documents" in md.SQL["cred_cards"]
          and list(md.SQL) == ["stored", "claim_runs", "items", "cred_cards", "payer_stuck", "scorecard"] and (md.Neon.BUDGET_S, md.Neon.QUESTION_S, md.Neon.MIN_LEFT_S) == (30.0, 12.0, 1.0))
    cases = [   # (card id, need, ask, the card's own cat) -> (list, sub-group)
        ((DEN, "DENIAL ($120, v1, DOS 2026-11-28): fake text", "facesheet", None), ("insurance", "Face sheet needed")),            # an ask for a face sheet beats a DENIAL label and a denial id
        (("fakecard-1", "Face sheet needed for the 11/20 visit.", None, None), ("insurance", "Face sheet needed")),               # no ask: the words say it
        (("fakecard-1", "Your call: write off or appeal?", None, None), ("questions", "Other")),                                  # a decision by its opening words: step 1 says no
        ((DEN, "AUTHORIZATION ($80.5, v1, DOS 2026-11-29): paste the authorization", "decision", None), ("insurance", "Authorization")),   # the work queue's card: its ask is a decision, its label files it
        ((DEN, "WHICH SECONDARY ($80.5, v1): fake text", "decision", None), ("questions", "Which secondary")),
        ((DEN, "SOME NEW LABEL ($80.5, v1): fake text", "decision", None), ("denials", "Denial")),                                # a label the map does not know: the id files it
        (("some-card-denials", "", None, None), ("denials", "Denial")),                                                           # an id that ends -denials
        (("fakecard-1", "", "decision", None), ("questions", "Decision")),                                                        # no id, no label, a decision: the default list
        ((DEN, "Face sheet needed.", "facesheet", "questions"), ("questions", "Face sheet needed")),                              # the card's own list wins; the sub-group still says what it is
        ((DEN, "AUTHORIZATION: x", None, None), ("insurance", "Face sheet needed")),                                              # the same label with no ask: the e-mail counts it as a face sheet
        (("denial-1234x-678902", "", "facesheet", None), ("insurance", "Face sheet needed")),
        (("fakecard-1", "no label", "FACESHEET", None), ("insurance", "Face sheet needed")),                                     # the ask in capitals, as kind_of() reads it
        (("fakecard-1", "no label", " facesheet ", None), ("questions", "Other")),                                               # ... but not with blanks around it: kind_of() does not trim
        (("fakecard-1", "no label", "carrier", None), ("insurance", "Carrier needed")),
        (("fakecard-1", "no label", " Carrier ", None), ("insurance", "Carrier needed")),                                        # the other asks are trimmed, as the board page trims them
        (("fakecard-1", "Face sheet needed.", "carrier", None), ("insurance", "Face sheet needed")),
        (("fakecard-1", "INSURANCE LOOK-UP: fake text", "carrier", None), ("insurance", "Insurance look-up")),
        ((DEN, "ONE DECISION: keep or drop", "carrier", None), ("insurance", "One decision")),                                    # the ask comes before the label
        ((DEN, "no label", "decision", None), ("denials", "Denial")),
        ((DEN, "DENIAL ($1): x", "decision", None), ("denials", "Denial")),
        (("some-card-denials", "ONE DECISION: keep or drop", "decision", None), ("questions", "One decision")),                  # the label comes before the id
        (("fakecard-1", "WILLIAM: x", None, None), ("questions", "Other")),
        (("fakecard-1", "WILLIAM: Face sheet needed. Then something else.", None, None), ("insurance", "Face sheet needed")),     # the status prefix is dropped first
        (("fakecard-1", "A first sentence that says nothing at all. The card is needed.", None, None), ("questions", "Other")),   # only the first sentence is read
        (("fakecard-1", "Your call: is the member id right?", None, None), ("questions", "Other")),                               # the opening words are asked before the vocabulary
        (("fakecard-1", None, None, None), ("questions", "Other")), (("fakecard-1", "", "something else", None), ("questions", "Other")),
        (("denial-1x2-3", "", None, None), ("denials", "Denial")), (("a-denials", "", None, None), ("denials", "Denial")),
        (("denial-abc-1", "", None, None), ("questions", "Other")), (("xdenial-1-1", "", None, None), ("questions", "Other")), (("denial-1-2-3", "", None, None), ("questions", "Other")),
        (("-denials", "", None, None), ("questions", "Other")), (("some-card-denials-2", "", None, None), ("questions", "Other")),
    ]
    got5 = [placed(cid, need, ask, **({"cat": cat} if cat else {})) for (cid, need, ask, cat), _want in cases]
    check("5b. LIST-RULE 2, case by case (%d cards): the card's own list first; then the face-sheet test (the ask 'facesheet', or - when the ask is not 'decision' - the words of the need's "
          "first sentence); then the ask for the carrier; then the label; then a denial card id; then questions. Every card the face-sheet test names stands under 'Face sheet needed'; "
          "the id pattern is matched from the first character to the last (a line break in an id matches nothing, as in a browser)" % len(cases),
          got5 == [want for _c, want in cases] and md.denial_id("denial-12x-3", cats) and md.denial_id("x-denials", cats) and not md.denial_id("denial-1-2\n", cats)
          and not md.denial_id("x-denials\n", cats) and not md.denial_id("a\nb-denials", cats) and not md.denial_id("a\u2028b-denials", cats) and not md.denial_id(5, cats) and not md.denial_id(None, cats),
          [(c, g, w) for (c, w), g in zip(cases, got5) if g != w])
    wq = lambda label: where(DEN, "%s ($80.5, v1, DOS 2026-11-29, 99232): fake text" % label, "decision")
    check("5b2. the five labels only the work queue makes - its cards all carry a denial id and ask for a decision: AUTHORIZATION and INSURANCE LOOK-UP go to insurance, WHICH SECONDARY, PLAN IN FORCE "
          "and PAST 12 MONTHS to questions; a DENIAL card and a card with no label stay in denials",
          [wq(k) for k in ("AUTHORIZATION", "INSURANCE LOOK-UP", "WHICH SECONDARY", "PLAN IN FORCE", "PAST 12 MONTHS", "DENIAL")] == ["insurance", "insurance", "questions", "questions", "questions", "denials"]
          and where(DEN, "no label ($80.5, v1): fake text", "decision") == "denials", [wq(k) for k in ("AUTHORIZATION", "INSURANCE LOOK-UP", "WHICH SECONDARY", "PLAN IN FORCE", "PAST 12 MONTHS", "DENIAL")])

    t0 = time.monotonic(); blanks5 = "A" + " " * 200000
    crawl = [md.leading_label(blanks5 + "x"), where("fakecard-1", blanks5), where("fakecard-1", "DENIAL" + " " * 293 + ": x"), where("fakecard-1", "DENIAL" + " " * 294 + ": x")]; took5 = time.monotonic() - t0
    check("5b3. a label is looked for in the first 300 characters of a card's words, as on the board page: one capital before 200,000 blanks costs no time (well under 2 seconds - it took "
          "minutes), a label whose colon is the 300th character is read, one character later it is not",
          crawl == ["", "questions", "denials", "questions"] and took5 < 2 and md.LABEL_MAX == 300, (crawl, round(took5, 2)))
    changed5 = {}

    def cats_with(name, **change):
        """the category file with some keys changed (None takes a key away), as the step loads it from a clone of its own"""
        d = os.path.join(tmp, "cats_" + name); j = json.loads(json.dumps(cats_file))
        for k, v in change.items():
            if v is None: j.pop(k, None)
            else: j[k] = v
        put(os.path.join(d, "boards", "templates", "irb_categories.json"), j); changed5[name] = json.dumps(j); return md.load_categories(d)
    fs_with = lambda **change: dict(fsf, **change); head_with = lambda **change: dict(fsf, headline=dict(fsf["headline"], **change))
    alt = cats_with("alt", rule_order=["denial_id", "face_sheet", "by_ask", "by_label"]); norule = cats_with("norule", rule_order=None)
    refused = {"the three steps of the rule before": cats_with("old", rule_order=["by_label", "denial_id", "by_ask"]), "a step named twice": cats_with("twice", rule_order=["face_sheet", "face_sheet", "by_ask", "by_label"]),
               "five steps": cats_with("five", rule_order=list(md.RULE_ORDER) + ["by_ask"]), "no face_sheet": cats_with("nofs", face_sheet=None),
               "a pattern only Python reads": cats_with("digit", face_sheet=fs_with(words_yes={"pattern": "face ?sheet|\\d+", "flags": "i"})),
               "a look behind": cats_with("behind", face_sheet=fs_with(words_no={"pattern": "(?<=a)card", "flags": "i"})),
               "flags no reader shares": cats_with("flags", face_sheet=fs_with(words_yes=dict(fsf["words_yes"], flags="x"))),
               "an ask in capitals": cats_with("caps", face_sheet=fs_with(ask_yes=["Facesheet"])), "an ask on both sides": cats_with("both", face_sheet=fs_with(ask_no=["facesheet"])),
               "a list that is none": cats_with("list", face_sheet=fs_with(list="nowhere")), "a sub-group name of 41 characters": cats_with("label", face_sheet=fs_with(label="x" * 41)),
               "cut numbers out of order": cats_with("cut", face_sheet=head_with(cut_min=300)), "a number written as a text": cats_with("num", face_sheet=head_with(max_len="230")),
               "a first sentence with no group": cats_with("group", face_sheet=head_with(first_sentence={"pattern": "^[\\s\\S]{15,230}?[.!?](?=\\s|$)", "flags": ""})),
               "an ask that names no list": cats_with("ask", by_ask={"carrier": "nowhere"}), "no file": md.load_categories(os.path.join(tmp, "nowhere"))}
    check("5c. the file's rule_order is honoured: with the id asked first, a card with a denial id goes to denials even when it asks for a face sheet; a file with no rule_order is asked in the "
          "built-in order - what the board page falls back to as well; a file no reader could follow gives no lists rather than a guess: %s" % ", ".join(refused),
          alt is not None and alt["rule"] == ["denial_id", "face_sheet", "by_ask", "by_label"] and where(DEN, "DENIAL ($1): x", "facesheet", c=alt) == "denials"
          and where("fakecard-1", "no label", "facesheet", c=alt) == "insurance" and where(DEN, "no label", c=alt) == "denials" and where(DEN, "DENIAL ($1): x", "facesheet") == "insurance"
          and norule is not None and norule["rule"] == list(md.RULE_ORDER) == ["face_sheet", "by_ask", "by_label", "denial_id"] and not [k for k, v in refused.items() if v is not None],
          [k for k, v in refused.items() if v is not None])
    DID = cats_file["denial_id"]; LP = md.LABEL_PATTERN; nl5 = "insurance\n"
    damage = {"a denial_id that is no text": dict(denial_id=5), "one that does not compile": dict(denial_id="^(denial-[0-9x]+$"), "(?i) in front of it": dict(denial_id="(?i)" + DID),
              "a named group": dict(denial_id="^(?P<q>denial-[0-9x]+-[0-9]+|.+-denials)$"), "\\Z for its end": dict(denial_id=DID[:-1] + "\\Z"), "a \\d": dict(denial_id=DID.replace("[0-9]+", "\\d+")),
              "{,6}": dict(denial_id=DID.replace("[0-9x]+", "[0-9x]{,6}")), "a possessive repeat": dict(denial_id=DID.replace("[0-9x]+", "[0-9x]++")), "a comment group": dict(denial_id="(?#ids)" + DID),
              "no $ at its end": dict(denial_id=DID[:-1]), "no ^ and no $": dict(denial_id=DID[2:-2]),
              "a label_pattern that takes small letters": dict(label_pattern=LP.replace("[A-Z]", "[A-Za-z]")), "one that ends only at a colon": dict(label_pattern=LP.replace("[(:]", ":")),
              "one with (?i) in front": dict(label_pattern="(?i)" + LP), "no label_pattern": dict(label_pattern=None),
              "a list name that ends in a line break": dict(order=[nl5, "denials", "questions"], titles=dict(cats_file["titles"], **{nl5: "Insurance"}), by_ask={"carrier": nl5},
                                                           by_label={k: (nl5 if v == "insurance" else v) for k, v in cats_file["by_label"].items()}, face_sheet=fs_with(list=nl5)),
              "an ask that ends in a line break": dict(face_sheet=fs_with(ask_yes=["facesheet\n"])), "a headline longer than 10,000 characters": dict(face_sheet=head_with(max_len=10001)),
              "sub-group names that are a list": dict(top_labels=["Denial"])}
    refused2 = {k: cats_with("dmg%d" % i, **v) for i, (k, v) in enumerate(damage.items())}; tool5 = {k: ec.problem(changed5["dmg%d" % i]) for i, k in enumerate(damage)}
    second = cats_with("second", denial_id="^denial-[0-9x]+-[0-9]+|.+-denials$"); longest = cats_with("longest", face_sheet=head_with(max_len=10000))
    check("5c2. a file the board page would read another way gives no lists either, and the tool that copies the file into the page refuses the very same files, each in a few words that "
          "name the key (%d files: %s). A denial_id whose $ stands only on its second choice is taken by both - and it is fitted to the WHOLE id, here as on the page: an id that goes on "
          "after a denial id is none, one that ends -denials is; a headline of 10,000 characters is still taken" % (len(damage), ", ".join(damage)),
          len(damage) == 19 and not [k for k, v in refused2.items() if v is not None] and not [k for k, v in tool5.items() if not v]
          and all("denial_id" in tool5[k] for k in list(damage)[:11]) and all("label_pattern" in tool5[k] for k in list(damage)[11:15]) and "top_labels" in tool5["sub-group names that are a list"]
          and second is not None and ec.problem(changed5["second"]) is None and longest is not None and ec.problem(changed5["longest"]) is None and ec.problem(json.dumps(cats_file)) is None
          and md.denial_id("denial-1-2", second) and md.denial_id("denial-1-2-denials", second) and md.denial_id("x-denials", second) and not md.denial_id("denial-1-2zz", second)
          and not md.denial_id("x-denialsz", second) and where("denial-1-2-denials", "", c=second) == "denials" and where("denial-1-2zz", "", c=second) == "questions"
          and md.id_pattern_ok(DID) and not md.id_pattern_ok(None) and ec.LABEL_PATTERN == LP,
          ([k for k, v in refused2.items() if v is not None], {k: v for k, v in tool5.items() if not v}))
    check("5d. the lists: William's cards by list with count, dollars (a number or the number a text starts with), the cards whose turn began in the last 24 hours, and the sub-groups - "
          "'Face sheet needed' first, then the most dollars first; "
          "the card that asks for a face sheet stands under 'Face sheet needed' whatever its label; the work queue's AUTHORIZATION card (a denial id, its ask a decision) counts under insurance",
          li["insurance"] == {"n": 3, "usd": 1531.0, "new": 1, "url": md.BOARD_URL + "#insurance",
                              "top": [{"label": "Face sheet needed", "n": 1, "usd": 200.0}, {"label": "Carrier needed", "n": 1, "usd": 1250.5}, {"label": "Authorization", "n": 1, "usd": 80.5}]}
          and li["denials"] == {"n": 1, "usd": 120.0, "new": 1, "url": md.BOARD_URL + "#denials", "top": [{"label": "Denial", "n": 1, "usd": 120.0}]}
          and li["questions"] == {"n": 3, "usd": 100.0, "new": 1, "url": md.BOARD_URL + "#questions",
                                  "top": [{"label": "One decision", "n": 1, "usd": 60.0}, {"label": "Decision", "n": 1, "usd": 40.0}, {"label": "Other", "n": 1, "usd": 0.0}]}, li)
    crowd = {"fakecard-0401": card("william", "no label", ask="facesheet", state=ago(50)), "fakecard-0402": card("william", "no label", ask="facesheet", state=ago(50)),
             "denial-4001-0403": card("william", "AUTHORIZATION ($80, v1): fake text", ask="decision", amount=80, state=ago(50)),
             "fakecard-0404": card("william", "CARRIER NEEDED: fake text", ask="decision", amount=50, state=ago(50)),
             "fakecard-0405": card("william", "INSURANCE LOOK-UP: fake text", ask="decision", amount=40, state=ago(50)),
             "fakecard-0406": card("william", "EMPLOYER PLAN CARD NEEDED: fake text", ask="decision", amount=30, state=ago(50)),
             "fakecard-0407": card("claude", "DENIAL: waiting on a run", amount=5, state=ago(50)), "fakecard-0408": card("done", "DENIAL: closed", amount=5, state=ago(50))}
    cp5 = os.path.join(tmp, "items_crowd.json"); put(cp5, crowd); aged(cp5)
    o = os.path.join(tmp, "out_crowd"); c2, l2, e2 = build(repo, ws, o, "--no-neon", "--board-items", cp5); printed += [l2, e2]; d2 = docs(o).get("lists") or {}
    check("5d2. 'Face sheet needed' never drops out of the four sub-groups a list shows: two face-sheet cards with no dollars stand first, ahead of four sub-groups that each hold more "
          "dollars (the least of those is the one left out) - so the e-mail's count and the list's stay one number",
          c2 == 0 and (d2.get("insurance") or {}).get("n") == 6 and d2["insurance"]["top"] == [{"label": "Face sheet needed", "n": 2, "usd": 0.0}, {"label": "Authorization", "n": 1, "usd": 80.0},
                                                                                               {"label": "Carrier needed", "n": 1, "usd": 50.0}, {"label": "Insurance look-up", "n": 1, "usd": 40.0}], (l2, d2.get("insurance")))
    summ = get(os.path.join(out1, "summary.json")); his = [c for c in cards().values() if c["status"] == "william"]
    check("5e. cards waiting on a run are only counted (claude), a done card is nowhere, and the summary keeps only COUNTS: the labels the map does not cover, and the face sheets among his "
          "cards - the very number the evening e-mail's kind_of() gives for the same cards, and the size of the sub-group 'Face sheet needed'",
          li["claude"] == {"n": 2, "usd": 510.0} and summ["headline"]["facts"]["lists"] == {"source": "board read", "cards": 10, "unmapped_labels": 1, "face_sheets": 1}
          and sum(1 for c in his if fn.kind_of(c) == "facesheet") == 1 == sum(t["n"] for k in ("insurance", "denials", "questions") for t in li[k]["top"] if t["label"] == "Face sheet needed"),
          (li["claude"], summ["headline"]["facts"]))
    o = os.path.join(tmp, "out_neon_items"); c2, l2, e2 = build(repo, ws, o, "--neon-json", os.path.join(ws, "neon.json")); printed += [l2, e2]; d2 = docs(o)
    check("5f. without a board read the newest copy in the database is used: the face-sheet answer is the database's own yes or no - a card it says yes for is a face sheet whatever its id -; "
          "as_of is when that copy was last brought up to date (the second column of the question)",
          c2 == 0 and d2["lists"]["as_of"] == "2026-12-06T08:30:00Z" and (d2["lists"]["denials"]["n"], d2["lists"]["denials"]["usd"], d2["lists"]["denials"]["new"]) == (1, 75.0, 1)
          and d2["lists"]["insurance"] == {"n": 1, "usd": 30.0, "new": 0, "url": md.BOARD_URL + "#insurance", "top": [{"label": "Face sheet needed", "n": 1, "usd": 30.0}]}
          and d2["lists"]["claude"] == {"n": 1, "usd": 12.5}
          and get(os.path.join(o, "summary.json"))["headline"]["facts"]["lists"] == {"source": "database copy", "cards": 3, "unmapped_labels": 0, "face_sheets": 1}, d2.get("lists"))
    r2 = copy_world(tmp, "short"); bt = os.path.join(r2, "practices", "ehpa", "registers", "board_turn_2026-12-07T0039Z.json"); j = get(bt); j["cards_read"] = 100; put(bt, j)
    o = os.path.join(tmp, "out_short"); c2, l2, e2 = full(r2, ws, o); printed += [l2, e2]; d2 = docs(o)
    check("5g. a board read far shorter than the last full one (10 cards against 100) is not used: the database copy is, a fixed note says so and so does the printed line",
          c2 == 0 and d2["lists"]["as_of"] == "2026-12-06T08:30:00Z" and md.NOTES["lists_short"] in d2["status"]["notes"]
          and l2.rstrip().endswith("-> %s ; board read not used (shorter than the last full read) ; page url not set" % os.path.join(o, "writes_1.json")) and "board read not used" not in line,
          (d2.get("lists"), d2["status"]["notes"], l2))
    one = os.path.join(tmp, "items_one.json"); put(one, {"items": cards()}); lst = os.path.join(tmp, "items_list.json"); put(lst, [dict(c, id=k) for k, c in cards().items()])
    ids = lambda path: sorted(c["id"] for c in md.read_board_files(path, cats)[0])
    check("5h. a board read is taken in the shapes facesheets_needed.py takes: a folder (or its items/ sub-folder), {card id: card}, {'items': ...}, a list of cards with an id",
          ids(os.path.join(ws, "board_read")) == ids(os.path.join(ws, "board_read", "items")) == ids(one) == ids(lst) == sorted(cards())
          == sorted(fn.load_items(os.path.join(ws, "board_read"), None)) == sorted(fn.load_items(None, one)))
    # the card's own list name (cat) is asked first, as the board page asks it
    via = lambda cid, crd: md.category(md.card_view(cid, crd, cats), cats)[0]
    typed = {"fakecard-0201": dict(card("william", "typed in by hand", amount=60, state=ago(50)), cat="insurance"),                          # the board's own form: no label, no ask
             "fakecard-0202": dict(card("william", "ONE DECISION: keep or drop", ask="decision", amount=40, state=ago(50)), cat="insurance"),   # a run handed it back with a question
             "fakecard-0203": dict(card("william", "no label", ask="facesheet", amount=5, state=ago(50)), cat="Denials ")}
    rd = os.path.join(tmp, "items_cat.json"); put(rd, dict(cards(), **typed)); aged(rd)
    o = os.path.join(tmp, "out_cat_read"); c2, l2, e2 = build(repo, ws, o, "--no-neon", "--board-items", rd); printed += [l2, e2]; d2 = docs(o)["lists"]
    as_copy = lambda k, v: {"id": k, "status": v["status"], "ask": v.get("ask"), "amount": v["amount"], "label": (md.LABEL_RE.match(v["need"]) or [None])[0], "cat": v["cat"].strip(),
                            "fs": md.face_sheet(v, cats["fs"]), "stateAt": ago(50), "updated": ago(1), "syncAt": ago(1), "created": ago(300), "w": None}
    long_cat = {"id": "fakecard-0204", "status": "william", "ask": None, "amount": 7, "label": None, "cat": "insurance" + " " * (md.CAT_MAX - 8), "fs": False, "stateAt": ago(50), "created": ago(300), "w": None}
    put(os.path.join(ws, "neon_cat.json"), dict(NEON, items=[[json.dumps([as_copy(k, v) for k, v in typed.items()] + [long_cat]), "2026-12-06 08:30:00+00", "4"]]))
    o = os.path.join(tmp, "out_cat_copy"); c3, l3, e3 = build(repo, ws, o, "--neon-json", os.path.join(ws, "neon_cat.json")); printed += [l3, e3]; d3 = docs(o)["lists"]
    nu = lambda d: [(d[k]["n"], d[k]["usd"]) for k in ("insurance", "denials", "questions")]
    odd_cats = ["all", "nonsense", 5, ["insurance"], {"a": 1}, None, "", True, "insurance" + " " * 50 + "x", "q" * 100]
    check("5i. a card's own list name (cat) is asked first, as the board page asks it - its 'Add a patient' form writes 'insurance': such a card stays in its list whatever a run asks on it later, "
          "a face-sheet card included; a cat that names no list (a number, a list, 'all', a text longer than a list name) answers nothing and the rule decides; the same through a board read "
          "and through the database's copy",
          via("fakecard-1", {"cat": "insurance", "need": "typed in by hand"}) == "insurance" and via("fakecard-1", {"cat": "insurance", "need": "ONE DECISION: x", "ask": "decision"}) == "insurance"
          and via("fakecard-1", {"cat": " Denials \t", "ask": "facesheet"}) == "denials" and via(DEN, {"cat": "questions", "need": "DENIAL ($1): x"}) == "questions"
          and via("fakecard-1", {"cat": "insurance" + " " * 60, "need": "x"}) == "insurance"
          and all(via("fakecard-1", {"cat": x, "need": "x"}) == "questions" and via("fakecard-1", {"cat": x, "need": "x", "ask": "facesheet"}) == "insurance" for x in odd_cats)
          and (c2, c3) == (0, 0) and nu(d2) == [(5, 1631.0), (2, 125.0), (3, 100.0)] and nu(d3) == [(2, 100.0), (1, 5.0), (1, 7.0)] and len(long_cat["cat"]) == md.CAT_MAX + 1
          and d3["denials"]["top"] == [{"label": "Face sheet needed", "n": 1, "usd": 5.0}]
          and "'cat'" in md.SQL["items"] and md.card_view("x", {"cat": "q" * (md.CAT_MAX + 1)}, cats)["cat"] is None and md.card_view("x", {"cat": "  questions  "}, cats)["cat"] == "questions", (nu(d2), nu(d3)))
    # the run's own board file: its hand-backs are on the lists the same night, by the board's own rules (scripts/helpers/board_apply.py)
    bfile = os.path.join(ws, "board_updates_fake.json")
    ops = [{"id": "fakecard-0005", "set": {"status": "william", "need": "DENIAL ($500, v%s): say what to do for %s" % (VISIT_S, NAME_S)},                    # handed back to William
            "append": {"notes": [{"who": "Claude", "text": "handed back " + PLANT, "at": ago(0.75)}]}},
           {"id": "fakecard-0900", "set": {"status": "william", "need": "INSURANCE LOOK-UP: which plan for %s" % NAME_S, "ask": "facesheet", "amount": 33, "patient": NAME_S, "why": PLANT}},   # a new card
           {"id": "fakecard-0007", "set": {"status": "william"}},                                     # a second card handed back, by its turn alone: both hand-backs are counted
           {"id": "fakecard-0002", "set": {"status": "claude", "why": "fake why " + PLANT}},          # William answered after the file's moment: his word stands and the card stays his
           {"collection": "meta", "id": "other", "set": {"text": PLANT}}, "not an op " + PLANT]
    put(bfile, {"schema": "fake", "asof": ago(0.75), "ops": ops})
    args_b = ("--no-neon", "--board-items", os.path.join(ws, "board_read"), "--board-file", bfile)
    o = os.path.join(tmp, "out_bfile"); c2, l2, e2 = build(repo, ws, o, *args_b); printed += [l2, e2]; d2 = docs(o)["lists"]; f2 = get(os.path.join(o, "summary.json"))["headline"]["facts"]["lists"]
    mail = fn.build(fn.load_items(os.path.join(ws, "board_read"), None), get(bfile), now=NOW_S)["register"]     # what the evening e-mail counts for the same read and the same file
    check("5j. the run's own board file is applied to its read with the board's own rules: BOTH cards it hands back and the card it creates are on William's lists the same night, a card he answered "
          "after the file's moment stays his, an op of another collection and a broken op change nothing; as_of is now; the cards, the dollars and the face sheets are the ones the face-sheets "
          "e-mail counts",
          c2 == 0 and d2["as_of"] == NOW_S == d2["at"] and md.NOTES["lists_file"] not in docs(o)["status"]["notes"] and "board file" not in l2
          and d2["insurance"] == {"n": 4, "usd": 1564.0, "new": 2, "url": md.BOARD_URL + "#insurance",
                                  "top": [{"label": "Face sheet needed", "n": 2, "usd": 233.0}, {"label": "Carrier needed", "n": 1, "usd": 1250.5}, {"label": "Authorization", "n": 1, "usd": 80.5}]}
          and d2["denials"] == {"n": 3, "usd": 630.0, "new": 3, "url": md.BOARD_URL + "#denials", "top": [{"label": "Denial", "n": 2, "usd": 620.0}, {"label": "Ask the payer", "n": 1, "usd": 10.0}]}
          and d2["questions"] == li["questions"] and d2["claude"] == {"n": 0, "usd": 0.0}
          and f2 == {"source": "board read and this run's board file", "cards": 11, "unmapped_labels": 1, "face_sheets": 2, "board_file": {"ops": 4, "kept": 0, "stale": 1, "new": 1, "skipped": 1, "failed": 1}}
          and mail["your_turn"] == 10 == sum(d2[k]["n"] for k in ("insurance", "denials", "questions")) and mail["dollars"] == 2294.0 == sum(d2[k]["usd"] for k in ("insurance", "denials", "questions"))
          and mail["facesheet"]["n"] == 2 == f2["face_sheets"] and mail["facesheet"]["dollars"] == 233.0
          and {k: f2["board_file"][k] for k in mail["file"]} == mail["file"] and (li["denials"]["n"], li["denials"]["usd"]) == (1, 120.0) and li["claude"] == {"n": 2, "usd": 510.0},
          (d2, f2, mail["your_turn"], mail["dollars"], mail.get("facesheet")))
    undated = os.path.join(ws, "board_updates_undated.json"); put(undated, {"ops": ops})
    o = os.path.join(tmp, "out_bfile_undated"); c3, l3, e3 = build(repo, ws, o, "--no-neon", "--board-items", os.path.join(ws, "board_read"), "--board-file", undated); printed += [l3, e3]; d3 = docs(o)["lists"]
    check("5k. a board file with no time of its own is measured by the moment Drive receives it - now: his earlier answer no longer holds the card, which goes to the run",
          c3 == 0 and d3["as_of"] == NOW_S and (d3["insurance"]["n"], d3["insurance"]["usd"]) == (3, 313.5) and d3["claude"] == {"n": 1, "usd": 1250.5} and d3["denials"] == d2["denials"], d3)
    later = "2026-12-07T07:39:00Z"

    def copy_of_board(name, sync, loaded="2026-12-07 07:30:00+00"):
        """canned answers: the stored lists are the ones built with the board file; the database's copy of the board was loaded after them and shows `sync` as its last run-file time"""
        rows = [{"id": "denial-55555-000001", "status": "william", "ask": None, "amount": 75, "label": "DENIAL (", "fs": False, "stateAt": ago(9), "updated": sync, "syncAt": sync, "created": ago(9), "w": None}]
        path = os.path.join(ws, name); put(path, dict(NEON, stored=[["lists", json.dumps(d2)]], items=[[json.dumps(rows), loaded, "1"]])); return path
    hold = {}
    for name, sync, stamp2, now2 in (("held", ago(1), "20261207T0739Z", later), ("loaded", "2026-12-07T07:00:00Z", "20261207T0739Z", later), ("held47", ago(1), "20261209T0539Z", "2026-12-09T05:39:00Z"),
                                     ("after49", ago(1), "20261209T0739Z", "2026-12-09T07:39:00Z")):
        o = os.path.join(tmp, "out_hold_" + name); c3, l3, e3 = build(repo, ws, o, "--neon-json", copy_of_board("neon_hold_%s.json" % name, sync), stamp=stamp2, now=now2); printed += [l3, e3]
        hold[name] = (c3, l3, docs(o, stamp2).get("lists"), get(os.path.join(o, "summary.json"))["headline"]["facts"].get("written_because", {}).get("lists"))
    check("5l. lists built with a run's board file are not replaced by the database's copy of a board that has not loaded that file yet (the copy shows no run file applied since): the line says "
          "'stored copy is newer'; once the copy shows a later run-file time they are written from it, and after 48 hours they are written whatever it shows",
          all(v[0] == 0 for v in hold.values()) and "skipped lists (stored copy is newer)" in hold["held"][1] and hold["held"][2] is None
          and hold["loaded"][2] is not None and (hold["loaded"][2]["as_of"], hold["loaded"][2]["denials"]["n"], hold["loaded"][3]) == ("2026-12-07T07:30:00Z", 1, "changed")
          and "skipped lists (stored copy is newer)" in hold["held47"][1] and hold["after49"][2] is not None and hold["after49"][3] == "older than 24 hours", {k: (v[1], v[3]) for k, v in hold.items()})
    broken_file = os.path.join(ws, "board_updates_broken.json"); put(broken_file, "{ not a board file " + PLANT); not_ops = os.path.join(ws, "board_updates_shape.json"); put(not_ops, {"ops": PLANT})
    rem = {}
    for name, extra in (("no_read", ("--no-neon", "--board-file", bfile)), ("broken", ("--no-neon", "--board-items", os.path.join(ws, "board_read"), "--board-file", broken_file)),
                        ("shape", ("--no-neon", "--board-items", os.path.join(ws, "board_read"), "--board-file", not_ops)),
                        ("missing", ("--no-neon", "--board-items", os.path.join(ws, "board_read"), "--board-file", os.path.join(ws, "no_such_file.json"))),
                        ("nowhere", ("--no-neon", "--board-items", os.path.join(ws, "no_such_folder"))),
                        ("copy", ("--neon-json", os.path.join(ws, "neon.json"), "--board-items", os.path.join(ws, "no_such_folder"), "--board-file", bfile))):
        o = os.path.join(tmp, "out_remark_" + name); c3, l3, e3 = build(repo, ws, o, *extra); printed += [l3, e3]; s3 = get(os.path.join(o, "summary.json"))
        rem[name] = (c3, l3, docs(o).get("lists"), docs(o)["status"]["notes"], s3["remarks"], (s3["headline"]["facts"].get("lists") or {}).get("source"))
    check("5m. a handed-over input that was not used is named in the printed line and in status.notes, in fixed words: a board file without a board read, a board file that cannot be read or is not "
          "one (the lists then come from the bare read), a board read with no card in it (the database's copy is used when there is one)",
          all(v[0] == 0 and all(r in md.REMARKS.values() for r in v[4]) and all(" ; " + r in v[1] for r in v[4]) for v in rem.values())
          and rem["no_read"][2] is None and rem["no_read"][4] == ["board file not applied"] and md.NOTES["lists_file"] in rem["no_read"][3] and "skipped lists (no source), cred (no source) ; board file not applied ; page" in rem["no_read"][1]
          and all(rem[k][2] == li and rem[k][4] == ["board file not applied"] and md.NOTES["lists_file"] in rem[k][3] and rem[k][5] == "board read" for k in ("broken", "shape", "missing"))
          and rem["nowhere"][2] is None and rem["nowhere"][4] == ["board read not used (no card could be read)"] and md.NOTES["lists_read"] in rem["nowhere"][3]
          and rem["copy"][4] == ["board read not used (no card could be read)", "board file not applied"] and rem["copy"][5] == "database copy" and rem["copy"][2]["as_of"] == "2026-12-06T08:30:00Z"
          and get(os.path.join(out1, "summary.json"))["remarks"] == [], {k: (v[1], v[4], v[5]) for k, v in rem.items()})

    # ---- 6. the AdvancedMD stand-ins ---------------------------------------------------------------------------------------------------
    check("6a. submissions: the last 14 Eastern days, a number per day with a listed run, 0 on a night whose batch sent nothing and null otherwise, the totals, half of the dollars as expected, what the runs posted in the same days",
          (sub["from"], sub["to"], len(sub["days"]["d"]), sub["claims"], sub["dollars"], sub["expected"], sub["posted"], sub["as_of"]) == ("2026-11-24", "2026-12-07", 14, 150, 26000.5, 13000.25, 175.0, "2026-12-07T05:40:00Z")
          and sub["days"]["n"] == [None, None, None, 120, None, None, None, None, None, 0, 30, None, None, None] and sub["days"]["usd"][3] == 20000.5 and sub["days"]["usd"][9] == 0.0 and sub["days"]["usd"][10] == 6000.0, sub)
    check("6b. efficiency: the previous and the current month by the month a visit was entered; only the cells our records can give (service to feed file, service to entered, feed file to entered)",
          eff["months"] == [{"label": "Nov", "service_received": 2.0, "service_posted": 2.0, "service_billed": None, "received_posted": 0.0, "posted_billed": None},
                            {"label": "Dec", "service_received": 2.0, "service_posted": 2.2, "service_billed": None, "received_posted": 0.7, "posted_billed": None}]
          and eff["as_of"] == "2026-12-06T13:02:01Z", eff)
    F = {r["key"]: (r["cur"], r["pct"]) for r in fin["rows"]}
    check("6c. financial: the open balance the runs record, the two column counts, feed visits entered and their fees this month, payments the live runs posted (a dry run and latest.json never count), "
          "days in A/R by the formula; each against the same days of the month before where both sides exist; adjustments empty",
          F == {"days_in_ar": (73.3, None), "total_ar": (1100.0, 22.2), "unbilled": (2, -50.0), "excluded": (4, 100.0), "encounters": (4, None), "charges": (430.0, None), "payments": (175.0, 1650.0),
                "adjustments": (None, None)} and (fin["thru"], fin["prev_label"], fin["cur_label"]) == ("2026-12-07", "Nov", "Dec"), F)
    check("6d. the day one month earlier keeps its number, or the month's last day when that month is shorter",
          [md.prev_month_day(datetime.date(*d)).isoformat() for d in ((2026, 12, 7), (2026, 3, 31), (2028, 3, 30), (2027, 1, 15), (2026, 10, 31))]
          == ["2026-11-07", "2026-02-28", "2028-02-29", "2026-12-15", "2026-09-30"])
    fin_of = lambda folder: {r["key"]: (r["cur"], r["pct"]) for r in docs(folder)["amd"]["financial"]["rows"]}
    load3 = [row("F2%d" % i, "C2%d" % i, "2026-10-27", ["99232"], "entered", "21", 100.0, "20261028") for i in (1, 2, 3)]     # three October visits entered on one evening, 11/01 Eastern
    r2 = copy_world(tmp, "startup"); put(os.path.join(r2, "practices", "ehpa", "registers", "feed_recon_1028.json"), {"schema": "fake", "built": "2026-11-02T04:28:00Z", "rows": load3})
    o = os.path.join(tmp, "out_startup"); c2, l2, e2 = full(r2, ws, o); printed += [l2, e2]; d2 = docs(o); F2 = fin_of(o)
    r3 = copy_world(tmp, "startup_run"); put(os.path.join(r3, "practices", "ehpa", "registers", "feed_recon_20261102T0428Z.json"), {"schema": "fake", "built": "2026-11-02T04:28:00Z", "rows": load3})
    o = os.path.join(tmp, "out_startup_run"); c3, l3, e3 = full(r3, ws, o); printed += [l3, e3]; d3 = docs(o); F3 = fin_of(o)
    check("6e. the one-time start-up load (the batch whose stamp is no run stamp) stays on the charts but is no month's work: the efficiency months and this month's encounters and charges against "
          "last month's read as without it, and days in A/R still counts its fees; the same three visits in an ordinary batch do count for their month",
          (c2, c3) == (0, 0) and d2["series"]["days"]["pulled"][at(d2["series"]["days"], "2026-11-01")] == 3 == d3["series"]["days"]["pulled"][at(d3["series"]["days"], "2026-11-01")]
          and d2["amd"]["efficiency"]["months"] == eff["months"] and (F2["encounters"], F2["charges"]) == ((4, None), (430.0, None)) == (F["encounters"], F["charges"]) and F2["days_in_ar"] == (55.7, None)
          and (F3["encounters"], F3["charges"]) == ((4, 33.3), (430.0, 43.3)) and d3["amd"]["efficiency"]["months"][0] == dict(eff["months"][0], service_received=1.2, service_posted=4.2, received_posted=3.0)
          and d3["amd"]["efficiency"]["months"][1] == eff["months"][1], (F2, F3, d2["amd"]["efficiency"]["months"], d3["amd"]["efficiency"]["months"]))
    ar = {}
    for name, body in (("old", {"at": "2026-09-01T12:00:00Z", "total": 55555.0}), ("day_only", {"as_of": "2026-12-03", "total": 4321.0}), ("undated", {"total": 777.0}), ("ahead", {"at": "2026-12-09T12:00:00Z", "total": 888.0}),
                       ("day7", {"at": "2026-11-30T12:00:00Z", "total": 2222.0}), ("day8", {"as_of": "2026-11-29", "total": 3333.0}), ("other", {"schema": "something-else/1", "at": "2026-12-06T19:15:00Z", "total": 999.0}),
                       ("text", {"at": "2026-12-06T19:15:00Z", "total": "a lot"})):
        r2 = copy_world(tmp, "ar_" + name); put(os.path.join(r2, "reports", "button", "outstanding_latest.json"), dict({"schema": "outstanding-claims/1"}, **body))
        o = os.path.join(tmp, "out_ar_" + name); c2, l2, e2 = full(r2, ws, o); printed += [l2, e2]; ar[name] = (c2, fin_of(o)["total_ar"][0])
    check("6f. the open balance of outstanding_latest.json stands as today's only while the file itself says it is of the last 7 days (its time, else its day): an old file, one with no date, one dated "
          "ahead of the clock, another kind of file or a total that is no number gives way to the balance the runs recorded",
          ar == {"old": (0, 1100.0), "day_only": (0, 4321.0), "undated": (0, 1100.0), "ahead": (0, 1100.0), "day7": (0, 2222.0), "day8": (0, 1100.0), "other": (0, 1100.0), "text": (0, 1100.0)}, ar)
    r2 = copy_world(tmp, "spans")                                       # a mistyped year, and a date of service after the visit was entered: neither is a delay
    put(os.path.join(r2, "practices", "ehpa", "registers", "feed_recon_20261203T0312Z.json"), {"schema": "fake", "built": "2026-12-03T03:20:00Z", "rows": [
        row("F31", "C31", "2025-11-28", ["99232"], "entered", "21", 100.0), row("F32", "C32", "2026-12-20", ["99232"], "entered", "21", 100.0)]})
    o = os.path.join(tmp, "out_spans"); c2, l2, e2 = full(r2, ws, o); printed += [l2, e2]; d2 = docs(o)
    check("6g. a span no visit can have (more than a year from service to entered, or entered before the service) is left out of the efficiency averages",
          c2 == 0 and d2["amd"]["efficiency"]["months"] == eff["months"] and fin_of(o)["encounters"][0] == 6, d2["amd"]["efficiency"])

    # ---- 7. the next credentialing task (the rule CRED-NEXT) ---------------------------------------------------------------------------
    nx = cr["next"]; cf = summ["headline"]["facts"]["cred"]
    # (a call that wrote no cred document, or one with no task, gives a row of None here: its check then FAILS, the test does not stop)
    def nxt(g): n = (g.get("doc") or {}).get("next") or {}; return tuple(n.get(k) for k in ("tier", "title", "why", "usd_blocked", "due", "next_step", "url"))
    def then(g): return [(t.get("tier"), t.get("title"), t.get("usd_blocked"), t.get("due")) for t in (g.get("doc") or {}).get("then") or []]
    check("7a. the full call (the cascade's card list, the database's copy for the dueNote, the live payer rows, no calendar): the payer that is not paying comes before the overdue errands - "
          "ONE sentence gives its claim runs, the live dollars and the last payment, the next step is the dueNote William wrote; the two tasks after it follow in the rule's order; a card "
          "whose name looks like patient data stays on the list under its id; Florida Community Care (the skip file) is neither picked nor counted; the date on the payer card counts nowhere",
          nx == {"title": "Fake Payer B revalidation is not paying", "why": "Not paying: 3 claim runs unpaid 45+ days, $261 billed; last paid 6/2/2026.", "usd_blocked": 260.75, "due": None,
                 "next_step": "Call the fake payer line and ask for the fake status.", "url": md.CRED_URL, "tier": "2", "kind": "payer"}
          and cr["then"] == [{"title": "fake-d", "usd_blocked": None, "due": "2026-10-01", "tier": "3"}, {"title": "Fake license renewal", "usd_blocked": None, "due": "2026-12-05", "tier": "3"}]
          and cr["counts"] == {"overdue": 2, "due_14": 0, "open": 4, "not_paying": 1, "usd_not_paying": 260.75}
          and cr["source"] == {"cards": "card list", "cards_as_of": "2026-12-07T06:19:00Z", "payers": "live", "calendar": None} and md.NOTES["cred_calendar"] in st["notes"], cr)
    check("7b. summary.json keeps the trace of the pick in counts and fixed words only: where the cards and the dollars came from, how many cards are on his step, dropped, skipped by his rule, "
          "shown under their id, dated in a way no day can be read from; the payer codes, how many belong to a card of his and how many to a card elsewhere; the group picked",
          cf == {"source": "card list", "cards": 8, "pool": 4, "dropped": 0, "skipped_by_rule": 1, "withheld": 1, "deadlines_unreadable": 1, "dollars": "payer tracker", "calendar": "not read",
                 "cutoffs": 0, "listed": 4, "pick": {"tier": "2", "kind": "payer", "oldest_unpaid": "2026-08-14"}, "payer_codes": 6, "cards_not_paying": 1, "codes_elsewhere": 5, "card_map": 3}, cf)
    # the card field `need` (on the live board it holds names, sign-in hints and identity numbers) is never read, selected or copied
    nested = os.path.join(ws, "cred_nested.json")
    put(nested, {"rows": [{"id": "fake-n", "name": "Fake nested card", "turn": "william", "need": "ZQNEED one", "dueNote": "Fake note", "more": {"need": "ZQNEED two", "keep": [{"need": "ZQNEED three", "x": 1}]}}]})
    kept = md.load_cards(nested); rows7, _when = md.read_cred_rows(nested)
    cred_part = ("load_skips", "alert_codes", "load_cards", "read_cred_rows", "cred_copy", "card_map", "stuck_by_card", "read_calendar", "cutoff_title", "hard_stops", "carried_stops", "cutoffs_for",
                 "card_in_title", "in_days", "build_cred")
    needs = [n.value for f in parsed.body if isinstance(f, ast.FunctionDef) and f.name in cred_part for n in ast.walk(f) if isinstance(n, ast.Constant) and n.value == "need"]
    check("7c. the card field `need` is never read, selected or copied: the reader drops it while it reads, at any depth - so a card list hands over the id, the name, the date, the turn, the "
          "alert's payer codes and the dueNote, nothing else; the database question names its seven columns (no need, no whole card, not the view); in the credentialing part of the step the "
          "word stands once: where it is dropped; and no need text of the card list is in any output of the full call",
          kept == {"rows": [{"id": "fake-n", "name": "Fake nested card", "turn": "william", "dueNote": "Fake note", "more": {"keep": [{"x": 1}]}}]}
          and rows7 == [{"id": "fake-n", "name": "Fake nested card", "due": None, "alert": [], "turn": "william", "note": "Fake note"}]
          and md.SQL["cred_cards"].startswith("select doc_id, body->>'name', body->>'dueNote', body->>'turn', body->>'due', (select json_agg(k) from jsonb_object_keys(")
          and md.SQL["cred_cards"].endswith("from raw.documents where source = 'credentialing_board' and collection = 'cred'")
          and "need" not in md.SQL["cred_cards"] and "*" not in md.SQL["cred_cards"] and not any("credentialing_items" in q for q in md.SQL.values())
          and len([f for f in parsed.body if isinstance(f, ast.FunctionDef) and f.name in cred_part]) == len(cred_part) and needs == ["need"]
          and not any(x in all_text(out1) for x in ("fake line", "fake form", "Fake step", "fake renewal", "Fake undated step", "Fake far step", "fake letter")), (kept, rows7, needs))
    # each group of the rule is picked when it should be: one board with a member of every group - the top task is taken away, call after call
    T = [{"id": "pg-license", "name": "Fake state license", "due": "2026-12-17", "turn": "william", "need": "fake need " + PLANT},
         {"id": "pay-alert-fk1", "name": "Fake Payer One", "due": "2026-12-01", "turn": "william", "payment_alert": {"FK1": "NEVER PAID fake reason"}},
         {"id": "pay-alert-fk2", "name": "Fake Payer Two", "due": "2026-11-20", "turn": "william", "payment_alert": {"FK2": "WARNING fake reason"}},
         {"id": "fake-errand", "name": "Fake overdue errand", "due": "2026-09-28", "turn": "william"},
         {"id": "fake-today", "name": "Fake card due today", "due": "2026-12-07", "turn": "william"},
         {"id": "fake-later", "name": "Fake renewal form", "due": "2027-02-03", "turn": "william"},
         {"id": "fake-undated", "name": "Fake undated card", "due": "", "turn": "william"},
         {"id": "fake-claude", "name": "Fake card on Claude's step", "due": "2026-12-08", "turn": "claude"}]
    PAY = [payer("FK1", "900.00", "NEVER PAID", 4, "2026-07-01"), payer("FK2", 300, "WARNING", 1, "2026-09-01", "2026-06-02")]
    CAL = [entry("2026-12-12", "William - Fake plan window ENDS", kind="window")]
    rows7, cal7, seq, whole7, last7 = list(T), CAL, [], None, None
    for i in range(12):
        g = cred("tier_%d" % i, rows=rows7, payers=PAY, cal=cal7); n7 = (g["doc"] or {}).get("next"); whole7 = whole7 or g; last7 = g
        if not n7: seq.append(None); break
        seq.append((n7["tier"], n7["kind"]) + nxt(g)[1:])
        if n7["tier"] == "1a": cal7 = None
        else: rows7 = [r for r in rows7 if r["name"] != n7["title"].replace(" is not paying", "")]
    want7 = [("1a", "cutoff", "Fake plan window ENDS", "Hard cutoff in 5 days, Sat 12/12.", None, "2026-12-12", md.NEXT_STEP_CALENDAR, md.CALENDAR_URL),
             ("1b", "credential", "Fake state license", "Your own credential is due in 10 days, 12/17/2026.", None, "2026-12-17", md.NEXT_STEP_BOARD, md.CRED_URL),
             ("2", "payer", "Fake Payer One is not paying", "Not paying: 4 claim runs unpaid 45+ days, $900 billed; never paid.", 900.0, None, md.NEXT_STEP_PAYER, md.CRED_URL),
             ("2", "payer", "Fake Payer Two is not paying", "Not paying: 1 claim run unpaid 45+ days, $300 billed; last paid 6/2/2026.", 300.0, None, md.NEXT_STEP_PAYER, md.CRED_URL),
             ("3", "overdue", "Fake overdue errand", "Overdue by 70 days.", None, "2026-09-28", md.NEXT_STEP_BOARD, md.CRED_URL),
             ("4", "dated", "Fake card due today", "Due today, 12/7/2026.", None, "2026-12-07", md.NEXT_STEP_BOARD, md.CRED_URL),
             ("4", "dated", "Fake renewal form", "Due 2/3/2027.", None, "2027-02-03", md.NEXT_STEP_BOARD, md.CRED_URL),
             ("5", "undated", "Fake undated card", "No date on file.", None, None, md.NEXT_STEP_BOARD, md.CRED_URL), None]
    check("7d. each group of the rule is picked when it should be - one board with a member of every group, the top task taken away call after call: a hard cutoff inside 14 days; the practice's "
          "own credential due inside 14 days; the payer not paying with the most live dollars, then the next payer; the errand overdue; the card due today, then the card dated ahead; the card "
          "with no date - and no task at all when no card is left on William's step. Each comes with ONE sentence made from numbers and dates, its group's number and word, and its link",
          seq == want7 and last7["doc"]["then"] == [] and last7["doc"]["counts"] == {"overdue": 0, "due_14": 0, "open": 0, "not_paying": 0, "usd_not_paying": 0.0}, [s for s, w in zip(seq, want7) if s != w] or seq)
    d7 = whole7["doc"]; f7 = whole7["facts"]
    check("7d2. the same board whole: the two tasks after the pick follow in the rule's order; the counts are the board's - 1 card overdue (a payer card's date never counts), 3 due inside 14 days "
          "(the cutoff, the credential, the card due today), 7 open, 2 payers not paying with their live dollars; the cutoff is kept with the time the calendar was read",
          then(whole7) == [("1b", "Fake state license", None, "2026-12-17"), ("2", "Fake Payer One is not paying", 900.0, None)]
          and d7["counts"] == {"overdue": 1, "due_14": 3, "open": 7, "not_paying": 2, "usd_not_paying": 1200.0}
          and d7["cutoffs"] == [{"date": "2026-12-12", "title": "Fake plan window ENDS", "kind": "window"}] and d7["cutoffs_as_of"] == "2026-12-07T06:19:00Z"
          and d7["source"] == {"cards": "card list", "cards_as_of": "2026-12-07T06:19:00Z", "payers": "live", "calendar": "read now"}
          and (f7["pool"], f7["listed"], f7["cutoffs"], f7["calendar"], f7["cards_not_paying"], f7["pick"]) == (7, 8, 1, "read now", 2, {"tier": "1a", "kind": "cutoff", "oldest_unpaid": None})
          and md.NOTES["cred_calendar"] not in whole7["notes"] and md.NOTES["cred_calendar"] in last7["notes"] and whole7["remarks"] == [], (d7, f7))
    # a card that carries a payment alert has no deadline: its date is run_alerts.py's "alert day plus 7", a day to look again
    AL = [{"id": "pay-alert-fk1", "name": "Fake Payer One", "due": "2026-12-09", "turn": "william", "payment_alert": {"FK1": "NEVER PAID fake reason"}},
          {"id": "we-medicaid", "name": "Fake Medicaid enrollment", "due": "2026-12-08", "turn": "william", "payment_alert": {"FK9": "WARNING fake reason"}},
          {"id": "fake-errand", "name": "Fake overdue errand", "due": "2026-09-28", "turn": "william"}]
    PAY2 = [payer("FK1", 900, "NEVER PAID", 4, "2026-07-01"), payer("FK9", "50.5", "WARNING", 2, "2026-08-01", "2026-06-02")]
    a1 = cred("alert", rows=AL, payers=PAY2); a3 = cred("alert_own", rows=AL + [{"id": "pg-dea", "name": "Fake DEA renewal", "due": "2026-11-07", "turn": "william"}], payers=PAY2)
    check("7e. a card that carries a payment alert never has a deadline (its date is the alert's check-back day): a payer card dated inside 14 days does not jump ahead - not even when it is one "
          "of the practice's own credentials - and is neither overdue nor due; among the payers the most live dollars come first, and the errand 70 days overdue waits behind them; the "
          "practice's own credential 30 days overdue (no alert on it) does jump ahead of the dollars",
          nxt(a1) == ("2", "Fake Payer One is not paying", "Not paying: 4 claim runs unpaid 45+ days, $900 billed; never paid.", 900.0, None, md.NEXT_STEP_PAYER, md.CRED_URL)
          and then(a1) == [("2", "Fake Medicaid enrollment is not paying", 50.5, None), ("3", "Fake overdue errand", None, "2026-09-28")]
          and a1["doc"]["counts"] == {"overdue": 1, "due_14": 0, "open": 3, "not_paying": 2, "usd_not_paying": 950.5}
          and nxt(a3) == ("1b", "Fake DEA renewal", "Your own credential is overdue by 30 days, due 11/7/2026.", None, "2026-11-07", md.NEXT_STEP_BOARD, md.CRED_URL)
          and then(a3) == [("2", "Fake Payer One is not paying", 900.0, None), ("2", "Fake Medicaid enrollment is not paying", 50.5, None)]
          and a3["doc"]["counts"] == {"overdue": 2, "due_14": 0, "open": 4, "not_paying": 2, "usd_not_paying": 950.5}, (a1["doc"], a3["doc"]))
    a2 = cred("alert_off", rows=AL, neon=False); a4 = cred("alert_off2", rows=AL[:2], neon=False); a5 = cred("alert_gone", rows=AL[:2], payers=PAY2[:1])
    z1 = cred("zero", rows=AL, payers=[payer("FK1", 0, "WARNING", 0, None, "2026-11-01"), payer("FK9", "0.00", "NEVER PAID", 0, None)])
    z2 = pick_of([dbc("pay-alert-fk9", "Fake Payer Nine", codes=["FK9"])], payers=[payer("FK9", 0, "NEVER PAID", 0, None)])
    check("7e2. without the database there are no live dollars - and still the cards that carry a payment alert ARE the payers not paying (the alert goes on a card when its payer stops and "
          "comes off when it pays again): they keep their place ahead of the overdue errand, in the order of their ids, each with the ONE fixed sentence that says the dollars could not be "
          "read, no dollar figure (the amounts a card carries in its own alert are never used) and the payer's fixed next step; the two counts of payers not paying are EMPTY, never 0, and "
          "a fixed note says so. With the database on, an alert card the live list does not name is no payer not paying (a card with no date); a payer on the live list with nothing "
          "unpaid 45+ days yet is still a payer not paying, with no dollar figure",
          nxt(a2) == ("2", "Fake Payer One is not paying", md.WHY_PAYER_UNREAD, None, None, md.NEXT_STEP_PAYER, md.CRED_URL)
          and then(a2) == [("2", "Fake Medicaid enrollment is not paying", None, None), ("3", "Fake overdue errand", None, "2026-09-28")]
          and a2["doc"]["counts"] == {"overdue": 1, "due_14": 0, "open": 3, "not_paying": None, "usd_not_paying": None}
          and a2["doc"]["source"] == {"cards": "card list", "cards_as_of": "2026-12-07T06:19:00Z", "payers": None, "calendar": None}
          and md.NOTES["cred_payers"] in a2["notes"] and md.NOTES["cred_payers"] not in a1["notes"] and a2["facts"]["dollars"] == "not read"
          and a2["facts"]["pick"] == {"tier": "2", "kind": "payer", "oldest_unpaid": None} and a2["doc"]["next"]["kind"] == "payer"
          and nxt(a4) == ("2", "Fake Payer One is not paying", md.WHY_PAYER_UNREAD, None, None, md.NEXT_STEP_PAYER, md.CRED_URL) and then(a4) == [("2", "Fake Medicaid enrollment is not paying", None, None)]
          and md.WHY_PAYER_UNREAD == "Not paying; the dollars stuck could not be read this time." and "$" not in json.dumps(a2["doc"]) + json.dumps(a4["doc"])
          and nxt(a5)[:4] == ("2", "Fake Payer One is not paying", "Not paying: 4 claim runs unpaid 45+ days, $900 billed; never paid.", 900.0)
          and then(a5) == [("5", "Fake Medicaid enrollment", None, None)] and a5["doc"]["counts"] == {"overdue": 0, "due_14": 0, "open": 2, "not_paying": 1, "usd_not_paying": 900.0}
          and nxt(z1) == ("2", "Fake Payer One is not paying", "Not paying: nothing unpaid 45+ days yet; last paid 11/1/2026.", None, None, md.NEXT_STEP_PAYER, md.CRED_URL)
          and then(z1) == [("2", "Fake Medicaid enrollment is not paying", None, None), ("3", "Fake overdue errand", None, "2026-09-28")]
          and z1["doc"]["counts"] == {"overdue": 1, "due_14": 0, "open": 3, "not_paying": 2, "usd_not_paying": 0.0}
          and z2["next"]["why"] == "Not paying: nothing unpaid 45+ days yet; never paid." and z2["next"]["usd_blocked"] is None, (a2["doc"], a4["doc"], a5["doc"], z1["doc"], z2))
    B = [{"id": "we-caqh", "name": "Fake CAQH attestation", "due": "2026-12-21", "turn": "william"}, {"id": "grp-oig", "name": "Fake OIG check", "due": "2026-12-22", "turn": "william"},
         {"id": "pay-alert-fk1", "name": "Fake Payer One", "due": "2026-12-01", "turn": "william", "payment_alert": {"FK1": "NEVER PAID fake reason"}}]
    b1 = cred("day14", rows=B, payers=PAY2[:1]); b2 = cred("day15", rows=B[1:], payers=PAY2[:1])
    tie = cred("tie", rows=[{"id": "pg-license", "name": "Fake state license", "due": "2026-12-16", "turn": "william"}],
               cal=[entry("2026-12-16", "Fake window LAST DAY"), entry("2026-12-08", "Fake form EXPIRES", kind="renewal", done=True)])
    check("7f. the practice's own credentials (license, DEA, malpractice, Medicaid, Medicare, CAQH, OIG - fifteen card ids) jump ahead when due inside 14 days: day 14 still does, day 15 does not "
          "(the payer comes first, the credential is one more dated card); a hard cutoff and a credential on the same day: the cutoff first; the words for today and tomorrow",
          nxt(b1) == ("1b", "Fake CAQH attestation", "Your own credential is due in 14 days, 12/21/2026.", None, "2026-12-21", md.NEXT_STEP_BOARD, md.CRED_URL)
          and then(b1) == [("2", "Fake Payer One is not paying", 900.0, None), ("4", "Fake OIG check", None, "2026-12-22")]
          and b1["doc"]["counts"] == {"overdue": 0, "due_14": 1, "open": 3, "not_paying": 1, "usd_not_paying": 900.0}
          and nxt(b2)[:2] == ("2", "Fake Payer One is not paying") and then(b2) == [("4", "Fake OIG check", None, "2026-12-22")] and b2["doc"]["counts"]["due_14"] == 0
          and nxt(tie) == ("1a", "Fake window LAST DAY", "Hard cutoff in 9 days, Wed 12/16.", None, "2026-12-16", md.NEXT_STEP_CALENDAR, md.CALENDAR_URL)
          and then(tie) == [("1b", "Fake state license", None, "2026-12-16")] and tie["doc"]["counts"]["due_14"] == 2 and len(tie["doc"]["cutoffs"]) == 1
          and (md.in_days(0), md.in_days(1), md.in_days(2)) == ("today", "tomorrow", "in 2 days") and md.CUTOFF_DAYS == 14
          and sorted(md.OWN_CREDENTIALS) == sorted(["we-license", "pg-license", "we-dea", "pg-dea", "grp-malpractice", "pg-malpractice", "we-medicaid", "pg-medicaid", "grp-medicaid", "we-medicare",
                                                     "pg-medicare", "grp-medicare", "we-caqh", "pg-caqh", "grp-oig"]), (b1["doc"], b2["doc"], tie["doc"]))
    # the calendar: which entries are hard cutoffs
    far = [dbc("fake-far", "Fake far card", due="2027-06-01")]
    CAL_A = [entry("2026-12-07", "Fake filing window"), entry("2026-12-09", "William - Fake coverage EXPIRES", kind="renewal"), entry("2026-12-10", "Fake thing ends soon", kind="note"),
             entry("2026-12-10", "Fake WEEKENDS only", kind="note"), entry("2026-12-11", "Fake done item LAST DAY", done=True), entry("2026-12-11", "Fake done item two LAST DAY", done="yes"),
             entry("2026-12-11", "Fake Claude item LAST DAY", who=" Claude "), entry("2026-12-06", "Fake past item LAST DAY"), entry("12/13/2026", "Fake bad date LAST DAY"),
             {"date": "2026-12-13", "title": 5, "kind": "deadline"}, entry("2026-12-14", NAME_S + " file LAST DAY"), entry("2026-12-15", "Fake text done LAST DAY", kind="Deadline ", done="false"),
             entry("2026-12-21", "Fake day fourteen ENDS", kind="window"), entry("2026-12-22", "Fake day fifteen ENDS", kind="A Free Text Kind"), "not an entry", None]
    g = cred("calendar", db=far, cal=CAL_A); gd = g["doc"]
    many = md.hard_stops([entry("2026-12-%02d" % d, "Fake stop %02d" % d) for d in range(21, 7, -1)], "2026-12-07")
    check("7g. the calendar's hard cutoffs: an entry of kind 'deadline', or one whose title says LAST DAY, EXPIRES or ENDS in capitals (not 'ends', not WEEKENDS), that is not done, not Claude's "
          "and dated today or later, as a day; a title the scrub refuses reads 'Calendar item', a leading 'William - ' is dropped, a kind is kept only as one plain small word; the cutoffs "
          "inside 14 days (day 14 still) lead the list by date, a later one is only kept; nothing else of an entry goes anywhere; the nearest 12 are kept",
          gd["cutoffs"] == [{"date": "2026-12-07", "title": "Fake filing window", "kind": "deadline"}, {"date": "2026-12-09", "title": "Fake coverage EXPIRES", "kind": "renewal"},
                            {"date": "2026-12-14", "title": "Calendar item", "kind": "deadline"}, {"date": "2026-12-15", "title": "Fake text done LAST DAY", "kind": "deadline"},
                            {"date": "2026-12-21", "title": "Fake day fourteen ENDS", "kind": "window"}, {"date": "2026-12-22", "title": "Fake day fifteen ENDS", "kind": "other"}]
          and nxt(g) == ("1a", "Fake filing window", "Hard cutoff today, Mon 12/7.", None, "2026-12-07", md.NEXT_STEP_CALENDAR, md.CALENDAR_URL) and gd["next"]["kind"] == "cutoff"
          and then(g) == [("1a", "Fake coverage EXPIRES", None, "2026-12-09"), ("1a", "Calendar item", None, "2026-12-14")]
          and gd["counts"] == {"overdue": 0, "due_14": 5, "open": 1, "not_paying": 0, "usd_not_paying": 0.0} and gd["cutoffs_as_of"] == "2026-12-07T06:19:00Z"
          and gd["source"] == {"cards": "database copy", "cards_as_of": "2026-12-06T08:30:00Z", "payers": "live", "calendar": "read now"}
          and (g["facts"]["calendar"], g["facts"]["cutoffs"], g["facts"]["listed"]) == ("read now", 6, 6) and g["remarks"] == [] and md.NOTES["cred_calendar"] not in g["notes"]
          and len(many) == md.CUTOFFS_KEPT == 12 and [x["date"] for x in many] == ["2026-12-%02d" % d for d in range(8, 20)]
          and md.CUTOFF_TITLE_RE.pattern == r"\b(LAST DAY|EXPIRES|ENDS)\b" and md.CUTOFF_TITLE_RE.flags & re.I == 0, (gd, g["facts"]))
    # a hard cutoff whose title names a card is about that card
    ab = cred("about", rows=CRED_ROWS, db=NEON["cred_cards"], payers=NEON["payer_stuck"], cal=[entry("2026-12-15", "William - fake payer b REVALIDATION window ENDS", kind="window")])
    ab2 = cred("about2", rows=CRED_ROWS, db=NEON["cred_cards"], payers=NEON["payer_stuck"],
               cal=[entry("2026-12-15", "William - fake payer b REVALIDATION window ENDS", kind="window"), entry("2026-12-10", "Fake License Renewal LAST DAY")])
    pool_u = [{"id": "a", "name": "Fake Payer"}, {"id": "b", "name": "Fake Payer B revalidation"}, {"id": "c", "name": "ab"}, {"id": "d", "name": "Fake Pay"}]
    check("7h. a hard cutoff whose title names a card of his (the card's name as whole words, capitals aside, the longest name when several fit) is about that card: it links to the board, its "
          "next step is the card's dueNote, it carries the card's live dollars when its payer is not paying (none otherwise), and the card is not listed a second time",
          nxt(ab) == ("1a", "fake payer b REVALIDATION window ENDS", "Hard cutoff in 8 days, Tue 12/15.", 260.75, "2026-12-15", "Call the fake payer line and ask for the fake status.", md.CRED_URL)
          and then(ab) == [("3", "fake-d", None, "2026-10-01"), ("3", "Fake license renewal", None, "2026-12-05")] and ab["facts"]["listed"] == 4
          and ab["doc"]["counts"] == {"overdue": 2, "due_14": 1, "open": 4, "not_paying": 1, "usd_not_paying": 260.75}
          and nxt(ab2) == ("1a", "Fake License Renewal LAST DAY", "Hard cutoff in 3 days, Thu 12/10.", None, "2026-12-10", md.NEXT_STEP_BOARD, md.CRED_URL)
          and then(ab2) == [("1a", "fake payer b REVALIDATION window ENDS", 260.75, "2026-12-15"), ("3", "fake-d", None, "2026-10-01")] and ab2["facts"]["listed"] == 4
          and ab2["doc"]["counts"]["due_14"] == 2
          and md.card_in_title("the fake payer b REVALIDATION ends", pool_u)["id"] == "b" and md.card_in_title("Fake Payer window", pool_u)["id"] == "a"
          and md.card_in_title("Fake Payers window ab", pool_u) is None and md.card_in_title("", pool_u) is None, (ab["doc"], ab2["doc"]))
    # ... and a card that stands for several payers ("One / Two", "Group (One / Two)") is found by ONE of their names - only while its payer is not paying, and only by a name no other card carries
    TWO = [{"id": "pay-two", "name": "Fakeone Health / Fakesprung", "due": "2026-12-09", "turn": "william", "payment_alert": {"FK5": "WARNING fake reason"}, "dueNote": "Ring the fake plan desk."},
           {"id": "pay-brk", "name": "Fake Centene (Fakeshine / Fakecare)", "due": "", "turn": "william", "payment_alert": {"FK6": "NEVER PAID fake reason"}},
           {"id": "fake-mcd", "name": "Fake Medicaid enrollment", "due": "2027-01-15", "turn": "william"},
           {"id": "pay-mcd", "name": "Fake Medicaid / Fakeplan", "due": "", "turn": "william", "payment_alert": {"FK7": "WARNING fake reason"}},
           {"id": "pay-paid", "name": "Fakepaid One / Fakepaid Two", "due": "2027-02-01", "turn": "william"}]
    PAY3 = [payer("FK5", 700, "WARNING", 2, "2026-08-01", "2026-05-30"), payer("FK6", 90, "NEVER PAID", 1, "2026-09-01"), payer("FK7", 40)]
    CAL3 = [entry("2026-12-10", "Fakesprung - LAST DAY to open the fake messages"), entry("2026-12-12", "Group - FAKESHINE - finish the two fake courses"),
            entry("2026-12-14", "Fake Medicaid - provider agreement EXPIRES", kind="other"), entry("2026-12-16", "Fakepaid Two window ENDS", kind="window")]
    tw = cred("two_names", rows=TWO, payers=PAY3, cal=CAL3); tw_off = cred("two_names_off", rows=TWO, cal=CAL3, neon=False)
    pool_p = [{"id": "p1", "name": "Fakeone Health / Fakesprung"}, {"id": "p2", "name": "Fake Centene (Fakeshine / Fakecare)"}, {"id": "p3", "name": "Fake Medicaid enrollment"},
              {"id": "p4", "name": "Fake Medicaid / Fakeplan"}, {"id": "p5", "name": "Abc / Fakelong"}]
    all_p = {p["id"] for p in pool_p}
    def tied(title, stopped=all_p): return (md.card_in_title(title, pool_p, stopped) or {}).get("id")
    ties = [tied("Fakesprung LAST DAY"), tied("Fakesprung LAST DAY", ()), tied("Fakesprung LAST DAY", {"p2"}), (md.card_in_title("Fakesprung LAST DAY", pool_p) or {}).get("id"),
            tied("the FAKECARE window ENDS"), tied("Fakeshine courses"), tied("Fake Centene ENDS"), tied("Fake Medicaid EXPIRES"), tied("Fakeplan EXPIRES"), tied("Abc window ENDS"),
            tied("Fakelong window ENDS"), tied("Fakesprungs LAST DAY"), tied("XFakesprung LAST DAY"), tied("Fake Medicaid enrollment and Fakesprung ENDS"), tied("Fakeone Health and Fakecare ENDS")]
    check("7h2. a card that stands for several payers is tied to a hard cutoff by ONE of the names it stands for - a piece of its name between '/', '(' and ')', of 4 characters or more, as "
          "whole words, capitals aside - but only while its payer is not paying, and only when no other card's name holds that piece ('Fake Medicaid' stands in two names: no tie, the "
          "cutoff stays a calendar item); the tied cutoff carries the card's live dollars and its dueNote and the card is not listed again; a paying card is never tied by a piece; a "
          "whole name wins over a piece, and of two pieces the longer; with the database off the cards that carry a payment alert are tied the same way, with no dollar figure",
          nxt(tw) == ("1a", "Fakesprung - LAST DAY to open the fake messages", "Hard cutoff in 3 days, Thu 12/10.", 700.0, "2026-12-10", "Ring the fake plan desk.", md.CRED_URL)
          and then(tw) == [("1a", "Group - FAKESHINE - finish the two fake courses", 90.0, "2026-12-12"), ("1a", "Fake Medicaid - provider agreement EXPIRES", None, "2026-12-14")]
          and tw["facts"]["listed"] == 7 and tw["doc"]["counts"] == {"overdue": 0, "due_14": 4, "open": 5, "not_paying": 3, "usd_not_paying": 830.0}
          and nxt(tw_off) == ("1a", "Fakesprung - LAST DAY to open the fake messages", "Hard cutoff in 3 days, Thu 12/10.", None, "2026-12-10", "Ring the fake plan desk.", md.CRED_URL)
          and then(tw_off) == [("1a", "Group - FAKESHINE - finish the two fake courses", None, "2026-12-12"), ("1a", "Fake Medicaid - provider agreement EXPIRES", None, "2026-12-14")]
          and tw_off["facts"]["listed"] == 7 and tw_off["doc"]["counts"] == {"overdue": 0, "due_14": 4, "open": 5, "not_paying": None, "usd_not_paying": None}
          and ties == ["p1", None, None, None, "p2", "p2", "p2", None, "p4", None, "p5", None, None, "p3", "p1"] and md.NAME_PIECE_MIN == 4, (tw["doc"], tw["facts"], tw_off["doc"], ties))
    # "Dropped" and the skip file
    DROP = [dbc("fake-drop1", "Fake dropped card", "  dropped 11/30 - no longer wanted", due="2026-12-01"), dbc("fake-drop2", "Fake dropped payer card", "DROPPED per the fake call", due="2026-11-01", codes=["FK1"]),
            dbc("fake-keep", "Fake kept card", "Not dropped: still wanted", due="2026-12-02"), dbc("fake-skip1", "FLORIDA Community Care fake task", due="2026-10-01"),
            dbc("fake florida community care id", "", due="2026-10-02"), dbc("fake-claude", "Fake Claude card", "Dropped", "claude", "2026-12-01")]
    as_list = lambda rows: [{"id": r[0], "name": r[1], "due": r[4], "turn": r[3], "need": "fake need " + PLANT} for r in rows]
    dr1 = cred("drop_copy", db=DROP, payers=PAY2); dr2 = cred("drop_list", rows=as_list(DROP), db=DROP, payers=PAY2); dr4 = cred("drop_off", rows=as_list(DROP), neon=False)
    own_notes = [{"id": "fake-keep", "name": "Fake kept card", "due": "2026-12-02", "turn": "william", "dueNote": "Dropped by the list itself"},
                 {"id": "fake-drop1", "name": "Fake dropped card", "due": "2026-12-01", "turn": "william", "dueNote": "Do the fake thing first"}]
    dr3 = cred("drop_own", db=DROP, rows=own_notes); dr5 = cred("drop_own_off", rows=own_notes, neon=False)
    told_dropped = "card list used without its next-step notes (a dropped task may show)"
    kept_pick = ("3", "Fake kept card", "Overdue by 5 days.", None, "2026-12-02", "Not dropped: still wanted", md.CRED_URL)
    check("7i. a card whose dueNote starts with 'Dropped' (any capitals, blanks before it) is never picked and never counted - nor are its dollars -, and neither is a task the skip file names, "
          "by its name or, with no name, by its id: through the database's copy alone, and through a card list whose dueNotes come from that copy; a dueNote the list itself carries wins "
          "over the copy's; with the database off a card list cannot tell a dropped card (the list carries no dueNote) - the skip file still holds, and a fixed note and the printed "
          "line say that a task he dropped may show; a list that carries its own dueNotes needs no database to tell (and no such note)",
          nxt(dr1) == kept_pick and then(dr1) == [] and dr1["doc"]["counts"] == {"overdue": 1, "due_14": 0, "open": 1, "not_paying": 0, "usd_not_paying": 0.0}
          and (dr1["facts"]["cards"], dr1["facts"]["pool"], dr1["facts"]["dropped"], dr1["facts"]["skipped_by_rule"], dr1["facts"]["cards_not_paying"], dr1["facts"]["codes_elsewhere"]) == (6, 1, 2, 2, 0, 2)
          and dr1["doc"]["source"]["cards"] == "database copy" and nxt(dr2) == kept_pick and dr2["doc"]["counts"] == dr1["doc"]["counts"] and dr2["doc"]["source"]["cards"] == "card list"
          and (dr2["facts"]["pool"], dr2["facts"]["dropped"], dr2["facts"]["skipped_by_rule"]) == (1, 2, 2)
          and nxt(dr3) == ("3", "Fake dropped card", "Overdue by 6 days.", None, "2026-12-01", "Do the fake thing first", md.CRED_URL) and (dr3["facts"]["pool"], dr3["facts"]["dropped"]) == (1, 1)
          and (dr4["facts"]["pool"], dr4["facts"]["dropped"], dr4["facts"]["skipped_by_rule"]) == (3, 0, 2) and nxt(dr4)[:2] == ("3", "Fake dropped payer card")
          and md.NOTES["cred_dropped"] in dr4["notes"] and dr4["remarks"] == [told_dropped] and " ; %s ; page url not set" % told_dropped in dr4["line"] and md.REMARKS["cred_notes"] == told_dropped
          and not any(md.NOTES["cred_dropped"] in x["notes"] or x["remarks"] for x in (dr1, dr2, dr3, dr5, whole7))
          and (dr5["facts"]["pool"], dr5["facts"]["dropped"]) == (1, 1) and nxt(dr5)[:2] == ("3", "Fake dropped card"), (dr1["doc"], dr1["facts"], dr3["doc"], dr4["facts"], dr4["remarks"], dr5["remarks"]))
    # the strict scrub: the only free texts a document takes are a card's name, its dueNote and a calendar title
    calp = os.path.join(ws, "scrub_cal.json"); passed = {}
    for what, s in SHAPES:
        put(calp, [entry("2026-12-09", "Fake " + s + " window ENDS")]); aged(calp)
        a = pick_of([dbc("fake-s", "Fake " + s + " card", "First do " + s + " then call", due="2026-12-01")]); b = pick_of(far, calp)
        if not (a["next"]["title"] == "fake-s" and a["next"]["next_step"] == md.NEXT_STEP_BOARD and b["next"]["title"] == "Calendar item" and b["cutoffs"] == [{"date": "2026-12-09", "title": "Calendar item", "kind": "deadline"}]
                and md.strict_unsafe("x " + s + " y") and md.strict_unsafe(s)): passed[what] = (a["next"]["title"], a["next"]["next_step"], b["next"]["title"])
    put(calp, [entry("2026-12-09", "William - Fake opinion window ENDS on a combined date")]); aged(calp)
    okc = pick_of([dbc("fake-s", "Fake pinned card", SAFE, due="2026-12-01")])["next"]; okt = pick_of(far, calp)["next"]
    DOTS = chr(8230); long_note = "Do the fake step " * 20; cut_note = pick_of([dbc("fake-s", "Fake card", long_note, due="2026-12-01")])["next"]["next_step"]
    rows_s = [{"id": "fake-s%02d" % i, "name": "Fake " + s + " card", "dueNote": "First do " + s + " then call", "need": "need " + s, "due": "2026-11-%02d" % (i % 28 + 1), "turn": "william"} for i, (_w, s) in enumerate(SHAPES)]
    sc = cred("scrub", rows=rows_s, cal=[entry("2026-12-%02d" % (8 + i % 12), "Fake " + s + " window ENDS") for i, (_w, s) in enumerate(SHAPES)]); sc_text = json.dumps(sc["doc"]) + sc["line"]
    check("7j. the strict scrub refuses a whole text for any ONE of %d shapes - %s: in a card's name (the card's id stands in), in its dueNote (the fixed sentence stands in), in a calendar "
          "title ('Calendar item'); a text with none of them is shown as written ('pinned', 'opinion' and 'combine' are no sign-in words, five digits are no identity number); a long "
          "dueNote is cut at a word within 200 characters and ends with the one-character dots; and with every shape planted on one board, none is in the document or the printed line"
          % (len(SHAPES), ", ".join(w for w, _s in SHAPES)),
          not passed and len(SHAPES) == 58 and (okc["title"], okc["next_step"]) == ("Fake pinned card", SAFE) and okt["title"] == "Fake opinion window ENDS on a combined date" and not md.strict_unsafe(SAFE)
          and cut_note == "Do the fake step " * 11 + "Do the fake" + DOTS and len(cut_note) == 199 and md.clip_words("a" * 190 + " - " + "b" * 30) == "a" * 190 + DOTS and md.clip_words("y" * 200) == "y" * 200 and md.clip_words("y" * 201) == "y" * 199 + DOTS
          and md.clip_words("word " * 39 + "tail-end words") == ("word " * 39).strip() + DOTS
          and sc["doc"]["next"]["title"] == "Calendar item" and {x["title"] for x in sc["doc"]["cutoffs"]} == {"Calendar item"} and len(sc["doc"]["cutoffs"]) == 12
          and (sc["facts"]["pool"], sc["facts"]["withheld"]) == (58, 58) and not [w for w, s in SHAPES if s in sc_text] and all(len(x) <= 200 for x in (md.NEXT_STEP_BOARD, md.NEXT_STEP_PAYER, md.NEXT_STEP_CALENDAR)),
          (passed, okc, okt, cut_note, [w for w, s in SHAPES if s in sc_text]))
    # ... also when a character nobody sees splits the number or the word: such characters are taken out before the scrub reads - and before "Dropped" and the skip file's names are looked for
    ZW, WJ, VS, CGJ, NUL, HALF = chr(0x200B), chr(0x2060), chr(0xFE0F), chr(0x34F), chr(0), chr(0xD800)
    split = (("six digits split by a zero-width blank", "ref 123" + ZW + "456"), ("the sign-in word split by a word joiner", "pass" + WJ + "word"), ("six digits split by a variation mark", "ref 12" + VS + "3456"),
             ("the sign-in word split by a joining mark", "pass" + CGJ + "code"), ("six digits split by a NUL", "ref 1234" + NUL + "56"), ("the sign-in word split by half a character", "pass" + HALF + "word"),
             ("a LAST,FIRST name split by a zero-width blank", NAME_S.replace(",", ZW + ",")), ("a www address split by a zero-width blank", "www" + ZW + ".fake.example"))
    unseen = {}
    for what, s in split:
        put(calp, [entry("2026-12-09", "Fake " + s + " window ENDS")]); aged(calp)
        a = pick_of([dbc("fake-s", "Fake " + s + " card", "First do " + s + " then call", due="2026-12-01")]); b = pick_of(far, calp)
        if not (a["next"]["title"] == "fake-s" and a["next"]["next_step"] == md.NEXT_STEP_BOARD and b["next"]["title"] == "Calendar item" and md.strict_unsafe(md.visible(s)) and not md.strict_unsafe(s)):
            unseen[what] = (a["next"]["title"], a["next"]["next_step"], b["next"]["title"], md.strict_unsafe(s))
    plain = pick_of([dbc("fake-s", "Fake" + ZW + " plain" + VS + " card", "Do the fake" + WJ + " thing" + HALF + " first", due="2026-12-01")])["next"]
    put(calp, [entry("2026-12-09", "William - Fake" + ZW + " plain window" + NUL + " ENDS")]); aged(calp); plain_t = pick_of(far, calp)["next"]["title"]
    gone = [pick_of([dbc("fake-s", "Fake card", "Dro" + ZW + "pped 11/30", due="2026-12-01")])["next"], pick_of([dbc("fake-s", "Florida Comm" + WJ + "unity Care fake task", due="2026-12-01")])["next"]]
    def said(n, **kw): return pick_of([dbc("fake-s", "Fake card", n, due="2026-12-01")], **kw)["next"]["next_step"]
    stock = [said("last approval date not on file"), said("Fake approval date NOT ON FILE."), said("The fake form is not on file with them yet: send it again"), said("Log in to PECOS and sign the fake form")]
    stock_p = pick_of([dbc("pay-alert-fk1", "Fake Payer One", "last payment date not on file", codes=["FK1"])], payers=PAY2[:1])["next"]["next_step"]
    check("7j2. a character nobody sees cannot split what the scrub looks for - %s: every text is read without the characters that show nothing (control characters, the marks that join, hide "
          "or turn text around, half a character, a mark that takes no room), so the same three texts are refused; a harmless text simply loses them (none reaches a document), and "
          "'Dropped' and the skip file's names are found behind them too; every kind of blank stays a blank. A dueNote that only says something is 'not on file' is the board's own stock "
          "remark, not a next step (the fixed sentence stands in; the same words inside a sentence are shown); 'Log in to ...' is a next step and is shown" % ", ".join(w for w, _s in split),
          not unseen and len(split) == 8 and (plain["title"], plain["next_step"]) == ("Fake plain card", "Do the fake thing first") and plain_t == "Fake plain window ENDS" and gone == [None, None]
          and md.visible("a" + ZW + "b\tc\nd" + chr(0xA0) + "e" + chr(0x3000) + "f") == "ab\tc\nd" + chr(0xA0) + "e" + chr(0x3000) + "f"
          and stock == [md.NEXT_STEP_BOARD, md.NEXT_STEP_BOARD, "The fake form is not on file with them yet: send it again", "Log in to PECOS and sign the fake form"] and stock_p == md.NEXT_STEP_PAYER,
          (unseen, plain, plain_t, gone, stock, stock_p))
    # the cutoffs are carried forward from the stored copy of this document while the calendar read behind them is at most 3 days old
    cards9 = [dbc("fake-far", "Fake far card", due="2027-06-01"), dbc("fake-late", "Fake late card", due="2026-12-01")]
    c0 = cred("carry0", db=cards9, cal=CAL)                                                                                    # Monday 12/7, 06:39Z: the calendar is read (at 06:19Z)
    c1 = cred("carry1", db=cards9, stored=c0["doc"], now="2026-12-08T06:39:00Z", stamp="20261208T0639Z")                       # a day later, no calendar handed over
    c2 = cred("carry2", db=cards9, stored=c1["doc"], now="2026-12-10T06:19:00Z", stamp="20261210T0619Z")                       # exactly 3 days after the read (carried on from a carried copy)
    c3 = cred("carry3", db=cards9, stored=c2["doc"], now="2026-12-10T06:20:00Z", stamp="20261210T0620Z")                       # one minute more
    c4 = cred("carry_ahead", db=cards9, stored=dict(c0["doc"], cutoffs_as_of="2026-12-08T00:00:00Z"))                          # a read time ahead of the clock
    dirty = dict(c0["doc"], cutoffs=[{"date": "2026-12-06", "title": "Fake past stop", "kind": "deadline"}, {"date": "2026-12-09", "title": NAME_S + " file", "kind": "A Kind"},
                                     {"date": "2026-12-08", "title": "William - Fake kept stop", "kind": "window"}, {"date": "12/09/2026", "title": "Fake bad date", "kind": "deadline"}, "not a cutoff", {"title": "Fake no date"}])
    c5 = cred("carry_dirty", db=cards9, stored=dirty)
    c6 = cred("carry_wins", db=cards9, stored=c0["doc"], cal=[entry("2026-12-20", "Fake other stop LAST DAY")])
    one_stop = [{"date": "2026-12-12", "title": "Fake plan window ENDS", "kind": "window"}]
    check("7k. the hard cutoffs are carried forward: a call with no calendar takes them from the stored copy of this document - each tested again against today - and keeps the time of the "
          "ORIGINAL read; exactly 3 days after that read they are still carried, a minute later they are gone and a fixed note says the calendar was not read; a read time ahead of the "
          "clock carries nothing; a carried title goes through the scrub again, a past day drops out; a calendar read handed over now always wins; a kind with a line break after it is "
          "no plain word (it reads 'other') and a day with one is no day",
          (c0["doc"]["cutoffs"], c0["doc"]["cutoffs_as_of"], c0["doc"]["source"]["calendar"], nxt(c0)[2]) == (one_stop, "2026-12-07T06:19:00Z", "read now", "Hard cutoff in 5 days, Sat 12/12.")
          and (c1["doc"]["cutoffs"], c1["doc"]["cutoffs_as_of"], c1["doc"]["source"]["calendar"], nxt(c1)[2]) == (one_stop, "2026-12-07T06:19:00Z", "carried", "Hard cutoff in 4 days, Sat 12/12.")
          and (c2["doc"]["cutoffs"], c2["doc"]["cutoffs_as_of"], c2["doc"]["source"]["calendar"], nxt(c2)[2]) == (one_stop, "2026-12-07T06:19:00Z", "carried", "Hard cutoff in 2 days, Sat 12/12.")
          and (c1["facts"]["calendar"], c1["remarks"]) == ("carried", []) and not any(md.NOTES["cred_calendar"] in x["notes"] for x in (c0, c1, c2))
          and (c3["doc"]["cutoffs"], c3["doc"]["cutoffs_as_of"], c3["doc"]["source"]["calendar"]) == ([], None, None) and md.NOTES["cred_calendar"] in c3["notes"]
          and nxt(c3)[:3] == ("3", "Fake late card", "Overdue by 9 days.") and c3["facts"]["calendar"] == "not read"
          and (c4["doc"]["cutoffs"], c4["doc"]["source"]["calendar"]) == ([], None) and md.NOTES["cred_calendar"] in c4["notes"]
          and c5["doc"]["cutoffs"] == [{"date": "2026-12-08", "title": "Fake kept stop", "kind": "window"}, {"date": "2026-12-09", "title": "Calendar item", "kind": "other"}]
          and (c5["doc"]["source"]["calendar"], c5["doc"]["cutoffs_as_of"], nxt(c5)[2]) == ("carried", "2026-12-07T06:19:00Z", "Hard cutoff tomorrow, Tue 12/8.")
          and (c6["doc"]["cutoffs"], c6["doc"]["source"]["calendar"]) == ([{"date": "2026-12-20", "title": "Fake other stop LAST DAY", "kind": "deadline"}], "read now")
          and md.carried_stops({"cutoffs": [{"date": "2026-12-09", "title": "Fake stop", "kind": "window\n"}, {"date": "2026-12-09\n", "title": "Fake stop two", "kind": "window"}],
                                "cutoffs_as_of": "2026-12-07T06:19:00Z"}, NOW, "2026-12-07")[0] == [{"date": "2026-12-09", "title": "Fake stop", "kind": "other"}]
          and md.as_date("2026-12-09\n") is None and md.as_date("2026-12-09") == datetime.date(2026, 12, 9)
          and md.CUTOFFS_MAX_AGE == datetime.timedelta(days=3), [(x["doc"]["cutoffs"], x["doc"]["cutoffs_as_of"], x["doc"]["source"]["calendar"]) for x in (c0, c1, c2, c3, c4, c5, c6)])
    c7 = cred("carry_broken", db=cards9, stored=c0["doc"], cal="{ not a calendar " + PLANT); c8 = cred("cal_old", db=cards9, cal=CAL, cal_age=72.1); c9 = cred("cal_72", db=cards9, cal=CAL, cal_age=72)
    c10 = cred("cal_missing", db=cards9, cal_path=os.path.join(ws, "no_such_calendar")); c11 = cred("cal_unusable", db=cards9, cal=[{"title": 5, "date": "2026-12-09"}, {"title": "Fake no date ENDS"}, "x"])
    check("7k2. a calendar read that cannot be used is named in fixed words, in status.notes and in the printed line - one that cannot be read or holds no entry with a day and a title (the "
          "stored cutoffs are carried in its place, when there are any), one read more than 3 days ago (72 hours is still used) - and never stops the call",
          all(x["code"] == 0 for x in (c7, c8, c9, c10, c11))
          and c7["remarks"] == ["calendar read not used (no entry could be read)"] and md.NOTES["cred_calendar_read"] in c7["notes"] and " ; calendar read not used (no entry could be read) ; page url not set" in c7["line"]
          and (c7["doc"]["cutoffs"], c7["doc"]["source"]["calendar"], c7["doc"]["cutoffs_as_of"]) == (one_stop, "carried", "2026-12-07T06:19:00Z") and md.NOTES["cred_calendar"] not in c7["notes"]
          and c8["remarks"] == ["calendar read not used (older than 3 days)"] and {md.NOTES["cred_calendar_old"], md.NOTES["cred_calendar"]} <= set(c8["notes"]) and c8["doc"]["cutoffs"] == []
          and (c9["doc"]["cutoffs"], c9["doc"]["source"]["calendar"], c9["doc"]["cutoffs_as_of"], c9["remarks"]) == (one_stop, "read now", "2026-12-04T06:39:00Z", [])
          and all(x["remarks"] == ["calendar read not used (no entry could be read)"] and {md.NOTES["cred_calendar_read"], md.NOTES["cred_calendar"]} <= set(x["notes"]) and x["doc"]["cutoffs"] == [] for x in (c10, c11))
          and not any(md.NOTES[k] in st["notes"] for k in ("cred_calendar_read", "cred_calendar_old")), [(x["remarks"], x["doc"]["cutoffs"], x["doc"]["source"]) for x in (c7, c8, c9, c10, c11)])
    ents = {"e1": entry("2026-12-12", "Fake plan window ENDS", kind="window"), "e2": entry("2026-12-30", "Fake far stop LAST DAY")}; forms = {}
    d = os.path.join(ws, "cal_folder"); forms["a folder"] = d
    for k, v in ents.items(): put(os.path.join(d, k + ".json"), v)
    d = os.path.join(ws, "cal_sub"); forms["its entries sub-folder"] = d; put(os.path.join(d, "meta", "x.json"), {"title": "not an entry", "date": "2026-12-09", "kind": "deadline"})
    for k, v in ents.items(): put(os.path.join(d, "entries", k + ".json"), v)
    for name, body in (("a list", list(ents.values())), ("a map by id", ents), ("entries as a list", {"entries": list(ents.values())}), ("entries as a map", {"entries": ents}),
                       ("export lines", [{"id": k, "data": v} for k, v in ents.items()])):
        forms[name] = os.path.join(ws, "cal_%s.json" % name.replace(" ", "_")); put(forms[name], body)
    titles = {k: sorted(e.get("title") for e in md.read_calendar(v)[0]) for k, v in forms.items()}
    aged(forms["a folder"]); fo = cred("cal_folder", db=cards9, cal_path=forms["a folder"])
    check("7l. a calendar read is taken as a folder of <entry id>.json (or its entries/ sub-folder), or as one file holding a list, {entry id: entry} or {'entries': either}, export lines "
          "included; a folder's time is its newest file's",
          all(v == ["Fake far stop LAST DAY", "Fake plan window ENDS"] for v in titles.values()) and len(titles) == 7 and md.read_calendar(os.path.join(ws, "no_such_calendar")) == ([], None)
          and fo["doc"]["cutoffs"] == [{"date": "2026-12-12", "title": "Fake plan window ENDS", "kind": "window"}, {"date": "2026-12-30", "title": "Fake far stop LAST DAY", "kind": "deadline"}]
          and (fo["doc"]["cutoffs_as_of"], fo["doc"]["source"]["calendar"], fo["doc"]["counts"]["due_14"]) == ("2026-12-07T06:19:00Z", "read now", 1), (titles, fo["doc"]))
    # a file may say itself when the calendar was read ("read_at" beside "entries"): it is then as old as it says, whatever the file's own time
    def cal_file(name, body, hours=1 / 3.0, mark=False):
        p = os.path.join(ws, "cal_said_%s.json" % name)
        with open(p, "w", encoding="utf-8-sig" if mark else "utf-8") as fh: fh.write(json.dumps(body))
        return aged(p, hours)
    def said_at(name, read_at, hours=1 / 3.0): return cred("read_at_" + name, db=cards9, cal_path=cal_file(name, {"read_at": read_at, "entries": CAL}, hours))
    r_old = said_at("old", "2026-12-04T06:38:00Z"); r_new = said_at("new", "2026-12-07T05:39:00Z", 100); r_edge = said_at("edge", "2026-12-04T06:39:00Z", 0)
    r_ahead = said_at("ahead", "2026-12-09T00:00:00Z"); r_odd = said_at("odd", "yesterday", 2)
    r_bom = cred("cal_bom", db=cards9, cal_path=cal_file("bom", CAL, mark=True)); r_fut = cred("cal_future", db=cards9, cal=CAL, cal_age=-5); l_fut = cred("rows_future", rows=T, payers=PAY, age=-5)
    rows_bom = os.path.join(ws, "cred_rows_bom.json")
    with open(rows_bom, "w", encoding="utf-8-sig") as fh: fh.write(json.dumps(T))
    def seen7(g): return (g["doc"]["cutoffs"], g["doc"]["cutoffs_as_of"], g["doc"]["source"]["calendar"], g["remarks"]) if g["doc"] else None
    check("7l2. a calendar file may say itself when it was read ('read_at' beside 'entries') and is then as old as it says, whatever the file's own time: a fresh file that says 3 days and a "
          "minute ago is not used (fixed words say so), a file four days old that says an hour ago is, exactly 3 days still is; a time ahead of the clock - said, or the file's own, on a "
          "calendar file or a card list - counts as now; a said time nobody can read gives way to the file's; a byte-order mark in front of a calendar file or a card list is no part of it",
          seen7(r_old) == ([], None, None, ["calendar read not used (older than 3 days)"]) and {md.NOTES["cred_calendar_old"], md.NOTES["cred_calendar"]} <= set(r_old["notes"])
          and seen7(r_new) == (one_stop, "2026-12-07T05:39:00Z", "read now", []) and seen7(r_edge) == (one_stop, "2026-12-04T06:39:00Z", "read now", [])
          and seen7(r_ahead) == (one_stop, NOW_S, "read now", []) and seen7(r_fut) == (one_stop, NOW_S, "read now", []) and seen7(r_odd) == (one_stop, "2026-12-07T04:39:00Z", "read now", [])
          and seen7(r_bom) == (one_stop, "2026-12-07T06:19:00Z", "read now", []) and md.read_calendar(os.path.join(ws, "cal_said_new.json"))[1] == md.parse_time("2026-12-07T05:39:00Z")
          and (l_fut["doc"]["source"]["cards"], l_fut["doc"]["source"]["cards_as_of"], l_fut["remarks"]) == ("card list", NOW_S, [])
          and len(md.read_cred_rows(rows_bom)[0] or []) == len(T) == 8 and md.load(rows_bom) is not None,
          [seen7(x) for x in (r_old, r_new, r_edge, r_ahead, r_fut, r_odd, r_bom)])
    # which card a payer code belongs to: CARD_FOR of scripts/helpers/run_alerts.py - the real file, read and never run
    rmap = copy_world(tmp, "realmap"); shutil.copy(os.path.join(ROOT, "scripts", "helpers", "run_alerts.py"), os.path.join(rmap, "scripts", "helpers", "run_alerts.py")); real = md.card_map(rmap)
    R = [dbc("pay-tricare", "Fake Tricare card", due="2026-12-01", codes=["TRI05"]), dbc("pay-cigna", "Fake Cigna card", due="2026-12-02", codes=["CIG09"]), dbc("pay-alert-zzz9", "Fake unlisted payer card"),
         dbc("fake-own", "Fake own-alert card", codes=["QQ77"]), dbc("fake-plain", "Fake plain card", due="2026-11-30")]
    RP = [payer("TRI05", "8123.40", "WARNING", 7, "2026-06-15", "2026-04-18"), payer("TRI00", "100.25", "NEVER PAID", 1, "2026-05-01"), payer("CIG09", 500, "NEVER PAID", 2, "2026-08-01"), payer("ZZ-Z9", 50),
          payer("QQ77", 20), payer("NOCARD1", 999), payer("GRN01", 7777, "GREEN", 0, None, "2026-12-01"), payer("", 5)]
    m1 = cred("realmap", db=R, payers=RP, repo_=rmap)
    check("7m. the payer-to-card map is read from the real helper file (never run, never imported): TRI05 belongs to pay-tricare and CIG09 to pay-cigna; two codes of one card add up (dollars "
          "and claim runs summed, the latest payment, the oldest unpaid day); a code the map does not list belongs to the card pay-alert-<code> (small letters and digits only); when no "
          "card has that id, to the card that carries the code in its own alert; a code with no card anywhere adds nothing; a row of any other status and a row with no code are not counted; "
          "a card that stands for more payers than stopped says so (the real map gives pay-cigna two codes: '1 of its 2 payers is not paying')",
          real is not None and real.get("TRI05") == "pay-tricare" and real.get("CIG09") == "pay-cigna" and len(real) >= 20 and "run_alerts" not in sys.modules
          and md.card_map(repo) == {"FAKE1": "fake-e", "FLO99": "fake-c", "FAKE3": "fake-b"}
          and nxt(m1) == ("2", "Fake Tricare card is not paying", "Not paying: 8 claim runs unpaid 45+ days, $8,224 billed; last paid 4/18/2026.", 8223.65, None, md.NEXT_STEP_PAYER, md.CRED_URL)
          and then(m1) == [("2", "Fake Cigna card: 1 of its 2 payers is not paying", 500.0, None), ("2", "Fake unlisted payer card is not paying", 50.0, None)]
          and m1["doc"]["counts"] == {"overdue": 1, "due_14": 0, "open": 5, "not_paying": 4, "usd_not_paying": 8793.65}
          and (m1["facts"]["payer_codes"], m1["facts"]["cards_not_paying"], m1["facts"]["codes_elsewhere"], m1["facts"]["card_map"], m1["facts"]["pick"]["oldest_unpaid"]) == (6, 4, 1, len(real), "2026-05-01"),
          (real, m1["doc"], m1["facts"]))
    nomap = copy_world(tmp, "nomap"); os.unlink(os.path.join(nomap, "scripts", "helpers", "run_alerts.py"))
    m2 = cred("nomap", rows=CRED_ROWS, db=NEON["cred_cards"], payers=NEON["payer_stuck"], repo_=nomap)
    for name, body in (("oddmap", "import os\nCARD_FOR = dict(FAKE1=os.sep)\n"), ("badmap", "CARD_FOR = {'FAKE1': \n"), ("emptymap", "CARD_FOR = {}\n"), ("othermap", "OTHER = {'FAKE1': 'fake-e'}\n")):
        put(os.path.join(tmp, name, "scripts", "helpers", "run_alerts.py"), body)
    check("7m2. without the map (the helper missing, its table not a plain one, broken or empty) every payer code counts as not listed and a fixed note says a payer may be missing: the payer "
          "card is still found by the code in its own alert, and the pick is the same",
          md.card_map(nomap) is None and all(md.card_map(os.path.join(tmp, k)) is None for k in ("oddmap", "badmap", "emptymap", "othermap", "nowhere"))
          and m2["doc"]["next"] == nx and m2["doc"]["then"] == cr["then"] and m2["doc"]["counts"] == cr["counts"] and md.NOTES["cred_map"] in m2["notes"] and md.NOTES["cred_map"] not in st["notes"]
          and (m2["facts"]["card_map"], m2["facts"]["payer_codes"], m2["facts"]["cards_not_paying"], m2["facts"]["codes_elsewhere"]) == (0, 6, 1, 5), (m2["doc"], m2["facts"]))
    # a card that stands for several payers of which only some stopped says so - in its title and in its ONE sentence (a map of its own, in a throwaway clone)
    many = copy_world(tmp, "manymap"); put(os.path.join(many, "scripts", "helpers", "run_alerts.py"), "CARD_FOR = {'FKA': 'pay-many', 'FKB': 'pay-many', 'FKC': 'pay-many', 'FKD': 'pay-solo', 'FKM': 'we-medicaid'}\n")
    MANY = [dbc("pay-many", "Fake Many Plans", codes=["FKA"]), dbc("pay-solo", "Fake Solo Plan", codes=["FKD"])]
    q_a, q_b = payer("FKA", 500, "WARNING", 2, "2026-08-01", "2026-05-30"), payer("FKB", 50, "WARNING", 1, "2026-09-02", "2026-06-15")
    q_c, q_d = payer("FKC", 100, "NEVER PAID", 1, "2026-09-01"), payer("FKD", 20, "NEVER PAID", 1, "2026-09-03")
    k1 = cred("many1", db=MANY, payers=[q_a], repo_=many); k2 = cred("many2", db=MANY, payers=[q_a, q_c], repo_=many); k3 = cred("many3", db=MANY, payers=[q_a, q_b, q_c, q_d], repo_=many)
    k4 = cred("many4", db=MANY, payers=[q_c], repo_=many)
    own_pay = cred("own_and_payer", db=[dbc("we-medicaid", "Fake Medicaid enrollment", due="2026-12-12"), dbc("pay-solo", "Fake Solo Plan", codes=["FKD"])],
                   payers=[payer("FKM", 333, "WARNING", 1, "2026-09-01", "2026-06-01"), q_d], repo_=many)
    cap = cred("payer_cap", rows=AL[:2], payers=[payer("FK1", "1000000000.01", "NEVER PAID", 4, "2026-07-01"), payer("FK9", 1000000000, "WARNING", 2, "2026-08-01", "2026-06-02")])
    check("7m3. a card that stands for several payers (three codes of the map lead to it) says how many of them stopped - '1 of its 3 payers is not paying', '2 of its 3 payers are not paying' "
          "- and its ONE sentence says whose last payment it names ('that payer', 'those payers'); when all of them stopped it reads as any payer card. One of the practice's own "
          "credentials that is due AND whose payer stopped stays a credential task: no dollar figure on its line, its dollars in the counts, and it is not listed a second time. Dollars no "
          "payer can owe (more than a billion at ONE payer code) are a broken row: it is left out and a fixed note says a payer may be missing; a billion itself still counts",
          nxt(k1) == ("2", "Fake Many Plans: 1 of its 3 payers is not paying", "Not paying: 2 claim runs unpaid 45+ days, $500 billed; that payer last paid 5/30/2026.", 500.0, None, md.NEXT_STEP_PAYER, md.CRED_URL)
          and then(k1) == [("5", "Fake Solo Plan", None, None)]
          and nxt(k2)[:4] == ("2", "Fake Many Plans: 2 of its 3 payers are not paying", "Not paying: 3 claim runs unpaid 45+ days, $600 billed; those payers last paid 5/30/2026.", 600.0)
          and nxt(k3)[:4] == ("2", "Fake Many Plans is not paying", "Not paying: 4 claim runs unpaid 45+ days, $650 billed; last paid 6/15/2026.", 650.0) and then(k3) == [("2", "Fake Solo Plan is not paying", 20.0, None)]
          and nxt(k4)[:4] == ("2", "Fake Many Plans: 1 of its 3 payers is not paying", "Not paying: 1 claim run unpaid 45+ days, $100 billed; that payer never paid.", 100.0)
          and nxt(own_pay) == ("1b", "Fake Medicaid enrollment", "Your own credential is due in 5 days, 12/12/2026.", None, "2026-12-12", md.NEXT_STEP_PAYER, md.CRED_URL)
          and then(own_pay) == [("2", "Fake Solo Plan is not paying", 20.0, None)] and own_pay["doc"]["counts"] == {"overdue": 0, "due_14": 1, "open": 2, "not_paying": 2, "usd_not_paying": 353.0}
          and nxt(cap) == ("2", "Fake Medicaid enrollment is not paying", "Not paying: 2 claim runs unpaid 45+ days, $1,000,000,000 billed; last paid 6/2/2026.", 1000000000.0, None, md.NEXT_STEP_PAYER, md.CRED_URL)
          and then(cap) == [("5", "Fake Payer One", None, None)] and cap["doc"]["counts"] == {"overdue": 0, "due_14": 0, "open": 2, "not_paying": 1, "usd_not_paying": 1000000000.0}
          and md.NOTES["cred_payer_row"] in cap["notes"] and not any(md.NOTES["cred_payer_row"] in x["notes"] for x in (a1, k1, k3, own_pay)) and md.PAYER_USD_MAX == 1e9,
          (k1["doc"], k2["doc"], k3["doc"], k4["doc"], own_pay["doc"], cap["doc"]))
    o = os.path.join(tmp, "out_cred_neon"); c2, l2, e2 = build(repo, ws, o, "--neon-json", os.path.join(ws, "neon.json")); printed += [l2, e2]; n3 = docs(o)["cred"]
    check("7n. without a card list the cards come from the database's copy alone: the practice's own credential due in 3 days is next (no dueNote on it: the fixed sentence), a done card and a "
          "card on Claude's step are not open, and the document says the cards are the copy's and of when it was last brought up to date",
          c2 == 0 and n3["next"] == {"title": "Fake Neon credential", "why": "Your own credential is due in 3 days, 12/10/2026.", "usd_blocked": None, "due": "2026-12-10", "next_step": md.NEXT_STEP_BOARD,
                                     "url": md.CRED_URL, "tier": "1b", "kind": "credential"}
          and n3["then"] == [] and n3["counts"] == {"overdue": 0, "due_14": 1, "open": 1, "not_paying": 0, "usd_not_paying": 0.0}
          and n3["source"] == {"cards": "database copy", "cards_as_of": "2026-12-06T08:30:00Z", "payers": "live", "calendar": None}, n3)
    # a card list that is not this run's own read is not used: the Billing Button's list of the same name (no turn on its cards), an old file, an unreadable one
    button_rows = [{"id": "fake-x1", "name": "Fake finished card", "due": "2026-01-15", "cycle": "none"}, {"id": "fake-x2", "name": "Fake other card", "due": "2026-12-10", "cycle": "yearly"}]
    lists7 = {"button": (button_rows, 1 / 3.0), "old": (CRED_ROWS, 7), "fresh": (CRED_ROWS, 5.9), "broken": ("{ not a list " + PLANT, 1 / 3.0), "empty": ([], 1 / 3.0), "no_cards": (["x", 5], 1 / 3.0)}
    used = {}
    for name, (body, hours) in lists7.items():
        path = os.path.join(ws, "cred_%s.json" % name); put(path, body); aged(path, hours)
        o = os.path.join(tmp, "out_credlist_" + name); c2, l2, e2 = build(repo, ws, o, "--neon-json", os.path.join(ws, "neon.json"), "--cred-rows", path); printed += [l2, e2]; s2 = get(os.path.join(o, "summary.json"))
        used[name] = (c2, s2["headline"]["facts"]["cred"]["source"], docs(o)["cred"]["next"]["title"], docs(o)["cred"]["counts"], s2["remarks"], docs(o)["status"]["notes"], l2)
    path = os.path.join(ws, "cred_button.json"); o = os.path.join(tmp, "out_credlist_button_off"); c3, l3, e3 = build(repo, ws, o, "--no-neon", "--cred-rows", path); printed += [l3, e3]
    check("7o. a card list that is not this run's own read is not used - the database's copy is, and fixed words say so in status.notes and in the printed line: the Billing Button's list of the "
          "same name (no turn on its cards: its finished card would be an open task 326 days overdue), a list older than 6 hours, one that cannot be read or holds no card; 5.9 hours old is still used",
          all(v[0] == 0 for v in used.values()) and used["fresh"][1:5] == ("card list", "Fake Payer B revalidation is not paying", cr["counts"], [])
          and all(used[k][1:4] == ("database copy", "Fake Neon credential", n3["counts"]) for k in ("button", "old", "broken", "empty", "no_cards"))
          and used["button"][4] == ["card list not used (no turn on its cards)"] and md.NOTES["cred_rows_turn"] in used["button"][5] and " ; card list not used (no turn on its cards) ; page url not set" in used["button"][6]
          and used["old"][4] == ["card list not used (older than 6 hours)"] and md.NOTES["cred_rows_old"] in used["old"][5]
          and all(used[k][4] == ["card list not used (no card could be read)"] and md.NOTES["cred_rows_read"] in used[k][5] for k in ("broken", "empty", "no_cards"))
          and c3 == 0 and "skipped lists (no source), cred (no source) ; card list not used (no turn on its cards) ; page url not set" in l3
          and not any(md.NOTES[k] in st["notes"] for k in ("cred_rows_turn", "cred_rows_old", "cred_rows_read")), {k: v[1:5] for k, v in used.items()})
    long_name = "patient" + " " * 1600 + "x"; huge = "Fake payer " + "y" * 600; odd_id = "fake-" + "7654" + "321"
    odd7 = [{"id": "fake-l1", "name": long_name, "due": "2026-12-01", "turn": "william"}, {"id": "fake-l2", "name": huge, "due": "2026-11-20", "turn": "william"},
            {"id": "fake-l3", "name": "Fake  spaced\t card\n name", "due": "12/01/2026", "turn": "william"}, {"id": "fake-l4", "name": "Fake dated card", "due": "2026-12-02T00:00:00Z", "turn": "claude"},
            {"id": odd_id, "name": "Fake " + NAME_S, "due": "2026-12-03", "turn": "william"}]
    t0 = time.monotonic(); ab7 = cred("odd", rows=odd7, neon=False); took = time.monotonic() - t0
    check("7p. an absurd card costs no time and shows nothing it should not: a name of 1,600 blanks is read with its blanks collapsed (well under 5 seconds); a name longer than 500 characters, "
          "or one the scrub refuses, gives way to the card's id - and when the id is refused too, to the fixed words 'Credentialing card'; a date not written as a day ('12/01/2026') counts "
          "as none and is counted in summary.json",
          ab7["code"] == 0 and took < 5 and nxt(ab7)[:5] == ("3", "fake-l2", "Overdue by 17 days.", None, "2026-11-20")
          and then(ab7) == [("3", "patient x", None, "2026-12-01"), ("3", "Credentialing card", None, "2026-12-03")]
          and ab7["doc"]["counts"] == {"overdue": 3, "due_14": 0, "open": 4, "not_paying": None, "usd_not_paying": None}
          and (ab7["facts"]["withheld"], ab7["facts"]["deadlines_unreadable"], ab7["facts"]["pool"], ab7["facts"]["listed"]) == (2, 1, 4, 4)
          and "y" * 50 not in all_text(ab7["out"]) and odd_id not in all_text(ab7["out"]) + ab7["line"] and md.CARD_NO_NAME == "Credentialing card", (took, ab7["doc"], ab7["facts"]))
    # no text costs more than a moment, however long: a next step is scrubbed only up to NOTE_MAX characters, a name or a title up to 500, an id up to 80
    t0 = time.monotonic()
    big = pick_of([dbc("fake-big", "Fake big card", "A-" * 100000, due="2026-12-01")])["next"]
    put(calp, [entry("2026-12-09", "FAKE-" * 40000 + "LAST DAY", kind="window")]); aged(calp); big_t = pick_of(far, calp)
    took_big = time.monotonic() - t0
    n2000 = ("Do the fake step " * 118)[:2000]; at_max = [said(n2000), said(n2000 + "s")]
    id80 = "fake-" + "x" * 75; by_id = [pick_of([dbc(i, "Fake " + NAME_S, due="2026-12-01")])["next"]["title"] for i in (id80, id80 + "x", "fake-" + "x" * 195)]
    turns = [(pick_of([dbc("fake-s", "Fake card", turn=t, due="2026-12-01")])["next"] or {}).get("title") for t in (" WILLIAM ", "William", "williams", "", None)]
    check("7p2. no text costs more than a moment, however long: a next step of 200,000 characters and a calendar title as long are not shown and not scrubbed (well under 5 seconds for both); "
          "a next step of exactly %d characters still is shown and one character more is not; a refused name gives way to the card's id only up to 80 characters; whose step a card is on "
          "is read with blanks and capitals aside ('williams' is nobody's)" % md.NOTE_MAX,
          took_big < 5 and (big["title"], big["next_step"]) == ("Fake big card", md.NEXT_STEP_BOARD) and big_t["next"]["title"] == "Calendar item"
          and big_t["cutoffs"] == [{"date": "2026-12-09", "title": "Calendar item", "kind": "window"}]
          and md.NOTE_MAX == 2000 and len(n2000) == 2000 and at_max == [cut_note, md.NEXT_STEP_BOARD]
          and by_id == [id80, md.CARD_NO_NAME, md.CARD_NO_NAME] and len(id80) == 80 and turns == ["Fake card", "Fake card", None, None, None], (took_big, big, at_max, by_id, turns))
    sa = cred("same_a", rows=T, payers=PAY, cal=CAL); sb = cred("same_b", rows=T, payers=PAY, cal=CAL); raw7 = lambda x: open(os.path.join(x["out"], "docs", "cred", STAMP + ".json"), "rb").read()
    sn = cred("same_next_day", db=cards9, cal=CAL); sn2 = cred("same_next_day2", db=cards9, cal=CAL, now="2026-12-07T09:39:00Z", stamp="20261207T0939Z")
    check("7q. the same inputs and the same --now give a byte-identical cred document - card list, payer rows and calendar read included; the same inputs three hours later the same day differ "
          "only in the stamp and the time",
          raw7(sa) == raw7(sb) == raw7(whole7) and b'"calendar":"read now"' in raw7(sa)
          and {k: v for k, v in sn["doc"].items() if k not in ("stamp", "at")} == {k: v for k, v in sn2["doc"].items() if k not in ("stamp", "at")} and sn["doc"]["at"] != sn2["doc"]["at"], (sa["doc"], sn["doc"], sn2["doc"]))

    # ---- 8. no patient data anywhere ---------------------------------------------------------------------------------------------------
    outs = [os.path.join(tmp, d) for d in os.listdir(tmp) if d.startswith("out")]
    text = "\n".join(all_text(o) for o in outs); leaks = sorted({s for s in SECRETS if s in text or any(s in p for p in printed)})
    check("8a. the planted name, birth date, Medicare number, member id, chart and visit numbers are in NO output file of any call above (%d folders) and in no printed line" % len(outs),
          len(outs) >= 14 and not leaks and PLANT not in text, leaks)
    check("8b. every note in status.notes is one of the fixed sentences; no document carries a text that looks like patient data - and that last look finds such a text at any depth, in an "
          "object, a list or a pair",
          all(n in md.NOTES.values() for o in outs for n in (docs(o).get("status") or {}).get("notes", [])) and not any(md.unsafe_text(d) for o in outs for d in docs(o).values())
          and md.unsafe_text({"a": [{"b": ("x", {"c": NAME_S})}]}) and md.unsafe_text(["x", ("y", [MBI_S])]) and md.unsafe_text(("born " + DOB_S,))
          and not md.unsafe_text({"a": [{"b": ("x", {"c": "Fake Payer B revalidation"})}], "n": 5, "z": None, "t": ()}))
    check("8c. the test for patient-like text is the Monday scorecard's own, pattern for pattern, and the planted text trips it",
          md.VOCAB == wsc.VOCAB and [r.pattern for r in md.PATIENT_LIKE] == [r.pattern for r in wsc.PATIENT_LIKE] and md.LASTFIRST.pattern == wsc.LASTFIRST.pattern
          and all(md.patient_like(s) == wsc.patient_like(s) for s in (PLANT, NAME_S, "born " + DOB_S, MBI_S, "chart " + CHART_S, "CAQH, PECOS and NPI", "Fake Payer B revalidation", ""))
          and md.patient_like(PLANT) and md.patient_like(NAME_S) and not md.patient_like("Fake Payer B revalidation"))
    check("8d. amounts and turns are read as the board reads them (board_apply.py), and the refusal test is the scorecard's",
          all(md.amount_of(v) == ba.amount_of(v) for v in (0, 12, 12.5, "80.50", "$1,250.50", "x", None, True, float("nan"), "-3", " 7 "))
          and all(md.inside_checkout(p) == wsc.inside_checkout(p) for p in (repo, os.path.join(repo, "a", "b"), tmp, ws, os.path.join(ws, "outbox"))))

    # ---- 9. refusals, usage errors, soft failures --------------------------------------------------------------------------------------
    inside = os.path.join(repo, "outbox", "dash"); c2, l2, e2 = full(repo, ws, inside)
    link = os.path.join(tmp, "link_into_clone"); os.symlink(os.path.join(repo, "reports"), link); c3, l3, e3 = full(repo, ws, os.path.join(link, "dash"))
    # a link planted INSIDE an output folder that itself lies outside every checkout: <out>/docs, or one collection folder under it, leads into a clone
    r4 = copy_world(tmp, "planted"); victim = os.path.join(r4, "reports", "feed", STAMP + ".json"); put(victim, "a file of the clone that must stay")
    pa = os.path.join(tmp, "planted_a"); os.makedirs(pa); os.symlink(os.path.join(r4, "reports"), os.path.join(pa, "docs"))
    pb = os.path.join(tmp, "planted_b"); os.makedirs(os.path.join(pb, "docs")); os.symlink(os.path.join(r4, "reports", "feed"), os.path.join(pb, "docs", "amd"))
    was4 = tree(r4); c4, l4, e4 = full(repo, ws, pa); c5, l5, e5 = full(repo, ws, pb); printed += [l2, e2, l3, e3, l4, e4, l5, e5]
    check("9a. an output folder inside a git checkout is REFUSED - exit 2, one clear line, nothing written - also when a link leads into the checkout, and when a link planted inside the folder "
          "(its docs folder, or one collection under it) does: no document lands in the clone and no file of the clone is cleared",
          (c2, c3, c4, c5) == (2, 2, 2, 2) and l2.startswith("main_dashboard: REFUSED - ") and "inside a git checkout" in l2 and l2.count("\n") == 1
          and all(x.startswith("main_dashboard: REFUSED - ") and "inside a git checkout" in x and x.count("\n") == 1 for x in (l3, l4, l5))
          and not os.path.exists(inside) and not os.path.exists(os.path.join(repo, "reports", "dash")) and tree(r4) == was4 and tree(repo) == before
          and os.listdir(pa) == ["docs"] and os.listdir(pb) == ["docs"] and os.listdir(os.path.join(pb, "docs")) == ["amd"], (c2, l2, c3, l3, c4, l4, c5, l5))
    usage = [run("build"), run("build", "--run", "12/07/2026"), run("build", "--run", STAMP, "--now", "yesterday"), run("build", "--run", STAMP, "--no-neon", "--neon-json", "x"),
             run("build", "--run", STAMP, "--routine", "nightly"), run(), run("build", "--run", STAMP, "--url", "ftp://fake"), run("build", "--run", STAMP, "--neon-json", os.path.join(tmp, "missing.json")),
             run("build", "--run", "20261340T0639Z")]
    check("9b. a usage error exits 2 with ONE line that starts 'main_dashboard: usage error' (no stamp, a bad stamp or time, both database switches, an unknown routine, no command, a bad link, a missing answers file)",
          all(c == 2 and l.startswith("main_dashboard: usage error - ") and l.count("\n") == 1 for c, l, _e in usage), [(c, l) for c, l, _e in usage])
    c2, l2, e2 = run("build", "--run", "2026-12-07T0639Z", "--repo", repo, "--ws", ws, "--no-neon", "--now", NOW_S)
    dflt = os.path.join(ws, "outbox", "main_dashboard", "2026-12-07T0639Z"); named = os.path.dirname(l2.split(" -> ")[1].split(" ; ")[0]) if " -> " in l2 else ""
    c3, l3, e3 = run("build", "--run", STAMP, "--repo", repo, "--ws", ws, "--no-neon", "--now", NOW_S); dflt3 = os.path.join(ws, "outbox", "main_dashboard", STAMP); printed += [l2, e2, l3, e3]
    check("9c. the default output folder is <workspace>/outbox/main_dashboard/<the stamp as the run wrote it>/ - the live stamps carry dashes, and the folder a run looks for must be the folder that "
          "exists; the documents in it are named by the stamp without dashes, and the runbook's '<the folder of the writes file the line named>/docs' is a directory that holds them",
          c2 == 0 and named == dflt and os.path.isfile(os.path.join(dflt, "writes_1.json")) and os.path.isdir(os.path.join(named, "docs")) and os.path.isfile(os.path.join(named, "docs", "status", STAMP + ".json"))
          and all(e["doc_id"] == STAMP and e["file_path"].startswith(os.path.join(dflt, "docs") + os.sep) and os.path.isfile(e["file_path"]) for e in get(os.path.join(dflt, "writes_1.json")))
          and get(os.path.join(dflt, "summary.json"))["neon_copy"] == "python3 tools/db/neon_db.py load-docs --src %s --source main_dashboard" % os.path.join(named, "docs")
          and c3 == 0 and os.path.isfile(os.path.join(dflt3, "docs", "status", STAMP + ".json")) and dflt3 in l3 and dflt3 != dflt, (c2, l2, c3, l3))

    def broken(name, change, *extra):
        r3 = copy_world(tmp, "soft_" + name); change(r3); o3 = os.path.join(tmp, "out_soft_" + name); c3, l3, e3 = full(r3, ws, o3, *extra)
        printed.extend([l3, e3]); return c3, l3, docs(o3)
    regdir = lambda r: os.path.join(r, "practices", "ehpa", "registers")
    def no_feed(r):
        for f in os.listdir(regdir(r)):
            if f.startswith("feed_recon_"): os.unlink(os.path.join(regdir(r), f))
    soft = {
        "feed": broken("feed", no_feed), "reports": broken("reports", lambda r: shutil.rmtree(os.path.join(r, "reports", "button"))),
        "cascade": broken("cascade", lambda r: shutil.rmtree(os.path.join(regdir(r), "cascade_runs"))),
        "cats": broken("cats", lambda r: os.unlink(os.path.join(r, "boards", "templates", "irb_categories.json"))),
        "skip": broken("skip", lambda r: put(os.path.join(r, "practices", "ehpa", "dashboard_skip.json"), "{ broken")),
        "ingest": broken("ingest", lambda r: [put(os.path.join(regdir(r), "claimocity_ingest.json"), "not json"), put(os.path.join(regdir(r), "practice_db_written.jsonl"), "\x00\x01 not json"),
                                              put(os.path.join(regdir(r), "feed_recon_20261206T1239Z.json"), "[1, 2"), put(os.path.join(regdir(r), "practice_db_copies.json"), "[]"),
                                              put(os.path.join(regdir(r), "board_turn_2026-12-07T0039Z.json"), "{"), put(os.path.join(r, "reports", "button", "outstanding_latest.json"), "null")]),
        "all": broken("all", lambda r: [shutil.rmtree(os.path.join(r, "practices", "ehpa", "registers")), shutil.rmtree(os.path.join(r, "reports"))]),
    }
    ok_exit = all(v[0] == 0 and v[1].startswith("main_dashboard: ") and v[1].count("\n") == 1 and "status" in v[2] for v in soft.values())
    notes = {k: v[2]["status"]["notes"] for k, v in soft.items()}
    check("9d. each input removed or broken in turn: exit 0, one line, status still written", ok_exit, {k: (v[0], v[1]) for k, v in soft.items()})
    sf = soft["feed"][2]
    check("9e. no feed registers: the census arrays are null with a fixed note, the cascade and the columns are untouched, the feed block falls back to the ingest register and the feed monitor",
          md.NOTES["series_feed"] in notes["feed"] and all(v is None for k in ("pulled", "pulled_not", "dos", "dos_hosp", "dos_not") for v in sf["series"]["days"][k])
          and sf["series"]["days"]["casc_checked"][-3:] == [0, None, None] and [sf["status"]["columns"][k] for k in md.COLS] == [0, 1, 2, 4]
          and sf["status"]["feed"]["newest_file"] == "20261206" and sf["status"]["feed"]["newest_dos"] == "2026-12-05" and sf["status"]["feed"]["last_ingest_at"] is None
          and sorted(sf) == sorted(md.COLLECTIONS) and sf["amd"]["efficiency"] is None and sf["amd"]["financial"]["rows"][4]["cur"] is None, (notes["feed"], sf["status"]["feed"]))
    sr = soft["reports"][2]
    check("9f. no run reports: the four columns are null with a fixed note and empty lists, the columns run and the Billing Button are left out of the processes, the other sections are written",
          md.NOTES["columns"] in notes["reports"] and [sr["status"]["columns"][k] for k in md.COLS] == [None] * 4 and sr["status"]["columns"]["lines"] == [] and sr["status"]["columns"]["trend"]["at"] == []
          and [p["key"] for p in sr["status"]["processes"]] == ["cascade", "feed", "db_copy", "facesheets", "scorecard"] and sorted(sr) == sorted(md.COLLECTIONS)
          and sr["series"]["days"]["pulled"] == days["pulled"] and sr["amd"]["submissions"]["posted"] is None, (notes["reports"], sr["status"]["columns"]))
    sc = soft["cascade"][2]
    check("9g. no cascade registers: the cascade arrays are null with a fixed note, the cascade is left out of the processes, the census arrays are unchanged",
          md.NOTES["series_cascade"] in notes["cascade"] and all(v is None for v in sc["series"]["days"]["casc_checked"]) and sc["series"]["days"]["dos"] == days["dos"]
          and "cascade" not in [p["key"] for p in sc["status"]["processes"]], notes["cascade"])
    check("9h. no category file: the lists are skipped with a fixed note, named in the line; a broken skip file: the credentialing task is skipped the same way; the other four documents are written",
          md.NOTES["lists_map"] in notes["cats"] and sorted(soft["cats"][2]) == ["amd", "cred", "series", "status"] and "skipped lists (could not be built)" in soft["cats"][1]
          and md.NOTES["cred_skip"] in notes["skip"] and sorted(soft["skip"][2]) == ["amd", "lists", "series", "status"] and "skipped cred (could not be built)" in soft["skip"][1], (soft["cats"][1], soft["skip"][1]))
    si = soft["ingest"][2]
    check("9i. broken registers (not JSON, or the wrong shape) are skipped one by one: the broken batch drops out, the other batches still count, the processes without a record are left out",
          si["series"]["days"]["pulled"][at(si["series"]["days"], "2026-12-06")] == 0 and si["series"]["days"]["pulled"][at(si["series"]["days"], "2026-12-02")] == 2
          and si["status"]["feed"]["newest_file"] == "20261206" and si["status"]["feed"]["last_check_at"] is None
          and [p["key"] for p in si["status"]["processes"]] == ["columns", "cascade", "facesheets", "scorecard", "button"]
          and {p["key"]: p for p in si["status"]["processes"]}["facesheets"]["last_at"] == "2026-12-05T01:02:00Z" and si["amd"]["financial"]["rows"][1]["cur"] == 1100.0, (si["status"]["feed"], si["status"]["processes"]))
    sa = soft["all"][2]
    check("9j. nothing to read at all: still exit 0 - status with its links, targets and notes; lists and the credentialing task from what the run handed over; the series skipped by name",
          sorted(sa) == ["amd", "cred", "lists", "status"] and "skipped series (could not be built)" in soft["all"][1] and len(sa["status"]["pages"]) == 15 and sa["status"]["targets"]["column_max"] == 20
          and {md.NOTES["feed"], md.NOTES["columns"], md.NOTES["series_feed"], md.NOTES["series_cascade"], md.NOTES["amd_part"]} <= set(notes["all"])
          and [p["key"] for p in sa["status"]["processes"]] == ["scorecard"] and sa["amd"]["efficiency"] is None and sa["amd"]["submissions"]["claims"] == 150, (soft["all"][1], notes["all"]))
    keep = md.read_inputs; md.read_inputs = lambda c: 1 / 0
    try: c2, l2, e2 = full(repo, ws, os.path.join(tmp, "out_crash"))
    finally: md.read_inputs = keep
    check("9k. even a fault in the step itself never reaches the run: exit 0 and one line 'nothing written'", c2 == 0 and l2.startswith("main_dashboard: nothing written (") and l2.count("\n") == 1, (c2, l2))
    # ONE absurd value costs at most its own section, never the call (and never the status document)
    r2 = copy_world(tmp, "absurd"); rg = regdir(r2); fb = os.path.join(rg, "feed_recon_20261206T1239Z.json"); j = get(fb); j["at"] = "0001-01-01T00:00:00Z"; put(fb, j)     # a batch dated in year 1
    fb = os.path.join(rg, "feed_recon_20261205T0330Z.json"); j = get(fb); j["rows"].append(row("F41", "C41", "2026-12-03", ["99231"], "entered", "21", 10 ** 400, "20261204")); put(fb, j)   # a fee of 400 digits
    huge = dict(cards(), **{"fakecard-0301": card("william", "DENIAL: fake", amount="9" * 400, state=ago(50)), "fakecard-0302": card("william", "DENIAL: fake", amount=10 ** 400, state=ago(50)),
                            "fakecard-0303": card("william", "DENIAL: fake", amount=float("inf"), state=ago(50)), "fakecard-0304": card("william", "DENIAL: fake", amount=float("nan"), state=ago(50))})
    hp = os.path.join(tmp, "items_huge.json"); put(hp, huge); aged(hp)
    o = os.path.join(tmp, "out_absurd"); c2, l2, e2 = build(r2, ws, o, "--neon-json", os.path.join(ws, "neon.json"), "--board-items", hp); printed += [l2, e2]; d2 = docs(o)
    c3, l3, e3 = run("build", "--run", STAMP, "--repo", repo, "--ws", ws, "--out", os.path.join(tmp, "out_year1"), "--no-neon", "--now", "0001-01-01T00:00:00Z"); printed += [l3, e3]
    F9 = fin_of(o) if d2.get("amd") and d2["amd"].get("financial") else {}
    check("9l. ONE absurd value costs at most its own section, never the call: a feed batch dated in year 1 (its visits then have no pull day), a fee and card amounts of 400 digits (as a text and "
          "as a number), an infinite amount - exit 0, all five documents, such an amount adds $0; --now in year 1 is a usage error",
          c2 == 0 and l2.startswith("main_dashboard: 5 document(s) [status, series, lists, amd, cred] -> ") and (d2["lists"]["denials"]["n"], d2["lists"]["denials"]["usd"]) == (5, 120.0)
          and (F9.get("encounters"), F9.get("charges"), F9.get("days_in_ar")) == ((4, None), (330.0, None), (73.3, None)) and d2["series"]["days"]["pulled"][at(d2["series"]["days"], "2026-12-04")] == 2
          and d2["status"]["feed"]["last_ingest_at"] == "2026-12-06T12:39:00Z" and c3 == 2 and l3.startswith("main_dashboard: usage error - "), (c2, l2, c3, l3, d2["lists"]["denials"], F9, d2["status"]["feed"]))

    # ---- 10. the database switches, change detection, determinism, the writes file -----------------------------------------------------
    o = os.path.join(tmp, "out_noneon"); c2, l2, e2 = build(repo, ws, o, "--no-neon", "--board-items", os.path.join(ws, "board_read"), "--cred-rows", os.path.join(ws, "cred_board_rows.json")); d2 = docs(o)
    s2 = get(os.path.join(o, "summary.json")); printed += [l2, e2]
    check("10a. --no-neon: no question is asked; the series keep their census and cascade numbers with null submissions, the scorecard is left out, the claim submissions are empty, a fixed note says why",
          c2 == 0 and sorted(d2) == sorted(md.COLLECTIONS) and all(v is None for v in d2["series"]["days"]["sub_n"] + d2["series"]["days"]["sub_usd"]) and d2["series"]["days"]["pulled"] == days["pulled"]
          and d2["amd"]["submissions"] is None and d2["amd"]["financial"] == fin and "scorecard" not in [p["key"] for p in d2["status"]["processes"]]
          and md.NOTES["neon_unused"] in d2["status"]["notes"] and s2["neon"] == {"state": "off", "reads": {k: "not asked" for k in md.SQL}} and d2["lists"] == li, (l2, s2["neon"]))
    o = os.path.join(tmp, "out_nosource"); c2, l2, e2 = build(repo, ws, o, "--no-neon"); printed += [l2, e2]
    check("10b. --no-neon with nothing handed over: lists and the credentialing task are skipped as 'no source', named in the line and in status.notes; three documents are written",
          c2 == 0 and l2.startswith("main_dashboard: 3 document(s) [status, series, amd] -> ") and "skipped lists (no source), cred (no source)" in l2
          and {md.NOTES["lists_none"], md.NOTES["cred_none"]} <= set(docs(o)["status"]["notes"]), l2)

    def stored_from(folder, when=None):
        rows = []
        for k in ("series", "lists", "amd", "cred"):
            b = get(os.path.join(folder, "docs", k, STAMP + ".json"))
            if when: b["at"] = when
            rows.append([k, json.dumps(b)])
        return rows

    def answers(name, stored):
        p = os.path.join(ws, name); put(p, dict(NEON, stored=stored)); return p
    later = "2026-12-07T07:39:00Z"; args2 = ("--board-items", os.path.join(ws, "board_read"), "--cred-rows", os.path.join(ws, "cred_board_rows.json"))
    o = os.path.join(tmp, "out_same"); c2, l2, e2 = build(repo, ws, o, "--neon-json", answers("neon_same.json", stored_from(out1)), *args2, stamp="20261207T0739Z", now=later); printed += [l2, e2]
    check("10c. change detection: an hour later with nothing changed only status is written; the line names the four unchanged documents and no stale file is left",
          c2 == 0 and l2.startswith("main_dashboard: 1 document(s) [status] -> ") and "skipped series (unchanged), lists (unchanged), amd (unchanged), cred (unchanged)" in l2
          and sorted(os.listdir(os.path.join(o, "docs"))) == ["status"] and [e["collection"] for e in get(os.path.join(o, "writes_1.json"))] == ["status"], l2)
    r2 = copy_world(tmp, "changed")
    put(os.path.join(r2, "practices", "ehpa", "registers", "cascade_runs", "2026-12-07T0535Z.json"), {"at": "2026-12-07T05:35:00Z", "date": "2026-12-07", "checked": 17, "changed": 0, "dollars": 0, "finished": "2026-12-07T06:20:00Z"})
    o = os.path.join(tmp, "out_changed"); c2, l2, e2 = build(r2, ws, o, "--neon-json", answers("neon_same.json", stored_from(out1)), *args2, stamp="20261207T0739Z", now=later); printed += [l2, e2]
    check("10d. one new cascade night: the series are written again (tonight's bar is 17 / 0 / 0), the three unchanged documents are not",
          c2 == 0 and l2.startswith("main_dashboard: 2 document(s) [status, series] -> ") and "skipped lists (unchanged), amd (unchanged), cred (unchanged)" in l2
          and docs(o, "20261207T0739Z")["series"]["days"]["casc_checked"][-1] == 17, l2)
    o = os.path.join(tmp, "out_old"); c2, l2, e2 = build(repo, ws, o, "--neon-json", answers("neon_old.json", stored_from(out1, "2026-12-06T06:00:00Z")), *args2, stamp="20261207T0739Z", now=later); printed += [l2, e2]
    o2 = os.path.join(tmp, "out_force"); c3, l3, e3 = build(repo, ws, o2, "--neon-json", answers("neon_same.json", stored_from(out1)), "--force-all", *args2, stamp="20261207T0739Z", now=later); printed += [l3, e3]
    check("10e. a stored copy older than 24 hours is written again even when nothing changed, and --force-all writes everything",
          c2 == 0 and c3 == 0 and l2.startswith("main_dashboard: 5 document(s)") and l3.startswith("main_dashboard: 5 document(s)") and "skipped" not in l2 + l3, (l2, l3))
    o = os.path.join(tmp, "out_back"); c2, l2, e2 = build(repo, ws, o, "--neon-json", answers("neon_same.json", stored_from(out1)), stamp="20261207T0739Z", now=later); printed += [l2, e2]
    check("10e2. never back in time: a call with no board read of its own would take the database's older daily copy - the stored lists (built from a newer read) and the stored credentialing task "
          "(built today from the cascade's own rows) are left alone, and the line says why",
          c2 == 0 and l2.startswith("main_dashboard: 1 document(s) [status] -> ") and "skipped series (unchanged), lists (stored copy is newer), amd (unchanged), cred (stored copy is newer)" in l2
          and sorted(os.listdir(os.path.join(o, "docs"))) == ["status"], l2)
    older = [[k, json.dumps(dict(json.loads(b), as_of="2026-12-05T00:00:00Z"))] if k == "lists" else [k, b] for k, b in stored_from(out1)]
    put(os.path.join(ws, "neon_fwd.json"), dict(NEON, stored=older, cred_cards=[r[:6] + ["2026-12-07 07:00:00+00"] for r in NEON["cred_cards"]]))
    o = os.path.join(tmp, "out_fwd"); c2, l2, e2 = build(repo, ws, o, "--neon-json", os.path.join(ws, "neon_fwd.json"), stamp="20261207T0739Z", now=later); printed += [l2, e2]; d2 = docs(o, "20261207T0739Z")
    check("10e3. ... and forward it goes: a database copy NEWER than what the stored document was built from is used and written",
          c2 == 0 and l2.startswith("main_dashboard: 3 document(s) [status, lists, cred] -> ") and "skipped series (unchanged), amd (unchanged)" in l2
          and d2["lists"]["as_of"] == "2026-12-06T08:30:00Z" and d2["cred"]["next"]["title"] == "Fake Neon credential", l2)
    o = os.path.join(tmp, "out_dayroll"); c2, l2, e2 = build(repo, ws, o, "--neon-json", answers("neon_same.json", stored_from(out1)), stamp="20261208T0600Z", now="2026-12-08T06:00:00Z"); printed += [l2, e2]
    d2 = docs(o, "20261208T0600Z")
    check("10e4. the credentialing task counts days, so a stored one from YESTERDAY (Eastern) is rebuilt from the database copy all the same; the lists still never go back",
          c2 == 0 and l2.startswith("main_dashboard: 4 document(s) [status, series, amd, cred] -> ") and "skipped lists (stored copy is newer)" in l2
          and d2["cred"]["next"]["why"] == "Your own credential is due in 2 days, 12/10/2026." and d2["series"]["days"]["d"][-1] == "2026-12-08", l2)
    ahead = [[k, json.dumps(dict(json.loads(b), at="2026-12-05T06:39:00Z", as_of="2026-12-08T06:39:00Z", claude={"n": 99, "usd": 1.0}))] if k == "lists" else [k, b] for k, b in stored_from(out1)]
    o = os.path.join(tmp, "out_ahead"); c2, l2, e2 = build(repo, ws, o, "--neon-json", answers("neon_ahead.json", ahead), stamp="20261207T0739Z", now=later); printed += [l2, e2]; s2 = get(os.path.join(o, "summary.json"))
    check("10e5. a stored copy whose read time is AHEAD of the clock (a broken file time) must not hold the page still: it cannot be compared, so the lists are written",
          c2 == 0 and "lists" in s2["written"] and s2["headline"]["facts"]["written_because"]["lists"] == "no comparison" and "lists (stored copy is newer)" not in l2
          and docs(o, "20261207T0739Z")["lists"]["as_of"] == "2026-12-06T08:30:00Z", (l2, s2["headline"]["facts"].get("written_because")))
    not_numbers = [[k, b[:-1] + ',"odd":NaN,"odd2":Infinity,"odd3":-Infinity,"odd4":1e999}'] for k, b in stored_from(out1)]
    o = os.path.join(tmp, "out_notnum"); c2, l2, e2 = build(repo, ws, o, "--neon-json", answers("neon_notnum.json", not_numbers), *args2, stamp="20261207T0739Z", now=later); printed += [l2, e2]
    s2 = get(os.path.join(o, "summary.json")) if os.path.isfile(os.path.join(o, "summary.json")) else {}
    check("10e6. stored copies that hold values no number can be (NaN, Infinity) never stop the call: they are compared as they are, found different, and all five documents are written",
          c2 == 0 and l2.startswith("main_dashboard: 5 document(s) [status, series, lists, amd, cred] -> ") and s2.get("headline", {}).get("facts", {}).get("written_because") == {k: "changed" for k in ("series", "lists", "amd", "cred")}
          and all(v in ("NaN", "Infinity", "-Infinity", "nan", "inf", "-inf") for v in (md.canon(float("nan")), md.canon(float("inf")), md.canon(-float("inf")))) and md.canon(2.0) == 2, (c2, l2))
    # a stored task that was itself built from the database's copy is as new as that copy, not as the call that built it
    cc = [dbc("we-dea", "Fake Neon credential", due="2026-12-10"), dbc("pay-alert-fk1", "Fake Payer One", codes=["FK1"])]
    s0 = cred("copy_first", db=cc, payers=PAY2[:1]); kw2 = dict(db=cc, now=later, stamp="20261207T0739Z", force=False)
    s1 = cred("copy_cal", payers=PAY2[:1], stored=s0["doc"], cal=[entry("2026-12-08", "Fake window LAST DAY")], **kw2)
    s3 = cred("copy_usd", payers=[payer("FK1", 950, "NEVER PAID", 4, "2026-07-01")], stored=s0["doc"], **kw2); s4 = cred("copy_same", payers=PAY2[:1], stored=s0["doc"], **kw2)
    check("10e7. a stored credentialing task that was itself built from the database's copy holds nothing back: a later call the same day from the same copy is written when it has something "
          "new to say - a calendar read the run brought (its hard cutoff comes first), other live dollars at a payer - and skipped as unchanged when it has not; none is turned away as older",
          s0["doc"]["source"] == {"cards": "database copy", "cards_as_of": "2026-12-06T08:30:00Z", "payers": "live", "calendar": None} and nxt(s0)[:2] == ("1b", "Fake Neon credential")
          and s1["because"].get("cred") == "changed" and nxt(s1)[:3] == ("1a", "Fake window LAST DAY", "Hard cutoff tomorrow, Tue 12/8.") and s1["remarks"] == []
          and s3["because"].get("cred") == "changed" and then(s3) == [("2", "Fake Payer One is not paying", 950.0, None)]
          and s4["skipped"].get("cred") == "unchanged" and s4["doc"] is None and "cred (unchanged)" in s4["line"]
          and not any("stored copy is newer" in x["line"] for x in (s1, s3, s4)), [(x["because"], x["skipped"], x["remarks"]) for x in (s1, s3, s4)])
    n0 = cred("list_first", rows=T, db=cc, payers=PAY)
    n1 = cred("list_then_cal", payers=PAY, stored=n0["doc"], cal=CAL, **kw2); n2 = cred("list_then_none", payers=PAY, stored=n0["doc"], **kw2)
    n3 = cred("list_then_both", rows=T, payers=PAY, stored=n0["doc"], cal=CAL, **kw2); kept_not = "calendar read not kept (stored copy is newer)"
    check("10e8. never back in time, said out loud: a task built today from a run's own card list is not replaced by a later call that has only the database's older copy of the cards - and "
          "when that call brought a calendar read, the printed line and the summary say in fixed words that the read was not kept (a call that brought none says nothing); the same read "
          "handed over WITH the card list is written, its hard cutoff first",
          n0["doc"]["source"]["cards"] == "card list" and n1["skipped"].get("cred") == "stored copy is newer" and n1["doc"] is None and n1["remarks"] == [kept_not]
          and " ; %s ; page url not set" % kept_not in n1["line"] and md.REMARKS["calendar_newer"] == kept_not
          and n2["skipped"].get("cred") == "stored copy is newer" and n2["remarks"] == []
          and n3["because"].get("cred") == "changed" and nxt(n3)[:2] == ("1a", "Fake plan window ENDS") and n3["remarks"] == [], [(x["because"], x["skipped"], x["remarks"]) for x in (n1, n2, n3)])
    deep = "[" * 100000 + "]" * 100000
    o = os.path.join(tmp, "out_deep"); c2, l2, e2 = build(repo, ws, o, "--neon-json", answers("neon_deep.json", [[k, deep] if k in ("series", "cred") else [k, b] for k, b in stored_from(out1)]), *args2,
                                                          stamp="20261207T0739Z", now=later)
    printed += [l2, e2]; s2 = get(os.path.join(o, "summary.json")) if os.path.isfile(os.path.join(o, "summary.json")) else {}
    check("10e9. a stored copy nested deeper than any document is (100,000 brackets) is no copy at all: it is left out, never an error - the two documents it stood for are written as first "
          "copies, the other two are compared as always",
          c2 == 0 and l2.startswith("main_dashboard: 3 document(s) [status, series, cred] -> ") and "skipped lists (unchanged), amd (unchanged)" in l2
          and s2.get("headline", {}).get("facts", {}).get("written_because") == {"series": "first copy", "cred": "first copy"}, (c2, l2))
    put(os.path.join(ws, "neon_bad.json"), dict(NEON, stored="not a row list")); o = os.path.join(tmp, "out_neon_bad")
    c2, l2, e2 = build(repo, ws, o, "--neon-json", os.path.join(ws, "neon_bad.json"), *args2); s2 = get(os.path.join(o, "summary.json")); d2 = docs(o); printed += [l2, e2]
    check("10f. ONE failed database question turns the database off for the whole call: nothing else is asked, everything that needs no database is still written (when in doubt, write), a fixed note says so",
          c2 == 0 and s2["neon"]["state"] == "failed" and s2["neon"]["reads"] == dict({k: "not asked" for k in md.SQL}, stored="failed") and sorted(d2) == sorted(md.COLLECTIONS)
          and md.NOTES["neon_off"] in d2["status"]["notes"] and d2["amd"]["submissions"] is None and d2["lists"] == li, (l2, s2["neon"]))
    log = os.path.join(tmp, "tool_calls.log"); fake = os.path.join(tmp, "fake_neon_tool.py")
    put(fake, "import json, sys\nopen(%r, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\nsys.stderr.write('postgres://fake-user:fake-word@fake-host/db')\nsys.exit(1)\n" % log)
    keep = md.Neon.TOOL; md.Neon.TOOL = fake
    try: c2, l2, e2 = build(repo, ws, os.path.join(tmp, "out_tool_down"), *args2)
    finally: md.Neon.TOOL = keep
    calls = [json.loads(x) for x in open(log, encoding="utf-8").read().splitlines()]; printed += [l2, e2]
    check("10g. the real route: tools/db/neon_db.py is run with 'sql' and ONE read-only statement; when it fails it is asked ONCE, its own words are never printed, the call still exits 0 with five documents",
          c2 == 0 and len(calls) == 1 and calls[0][0] == "sql" and calls[0][1] == md.SQL["stored"] and calls[0][2:] == ["--repo", repo, "--ws", ws] and "fake-word" not in l2 + e2
          and l2.startswith("main_dashboard: 5 document(s)") and md.Neon.TOOL == os.path.join(ROOT, "tools", "db", "neon_db.py"), (c2, l2, e2, calls))
    put(fake, "import json, sys\nq = sys.argv[2]\nrows = json.load(open(%r))\nname = [k for k, v in %r.items() if q.startswith(v.split('%%s')[0].split(' where ')[0])][0]\nprint(json.dumps(rows[name]))\n"
        % (os.path.join(ws, "neon.json"), dict(md.SQL)))
    md.Neon.TOOL = fake
    try: c2, l2, e2 = build(repo, ws, os.path.join(tmp, "out_tool_up"), *args2)
    finally: md.Neon.TOOL = keep
    printed += [l2, e2]
    check("10h. answered through the tool, the documents are the same as with the canned answers", c2 == 0 and docs(os.path.join(tmp, "out_tool_up")) == D, (c2, l2, e2))
    # ONE time budget for all the questions of a call: a database that answers slowly, or not at all, can hold a run for the budget at most
    tlog = os.path.join(tmp, "timed_calls.log")
    timed = ("import json, os, sys, time\nq = sys.argv[2]\nopen(%r, 'a').write(json.dumps([os.environ.get('NEON_CONNECT_TIMEOUT'), os.environ.get('NEON_HTTP_TIMEOUT'), q]) + '\\n')\ntime.sleep(NAP)\n"
             "rows = json.load(open(%r))\nname = [k for k, v in %r.items() if q.startswith(v.split('%%s')[0].split(' where ')[0])][0]\nprint(json.dumps(rows[name]))\n" % (tlog, os.path.join(ws, "neon.json"), dict(md.SQL)))
    keep = (md.Neon.TOOL, md.Neon.BUDGET_S, md.Neon.QUESTION_S, md.Neon.MIN_LEFT_S); md.Neon.TOOL = fake; timing = {}
    try:
        for name, nap, budget, least in (("quick", 0, keep[1], keep[3]), ("slow", 0.4, 1.6, 0.6), ("hangs", 60, 1.0, 0.6)):
            put(fake, timed.replace("NAP", repr(nap))); md.Neon.BUDGET_S, md.Neon.MIN_LEFT_S = budget, least
            if os.path.exists(tlog): os.unlink(tlog)
            o = os.path.join(tmp, "out_timed_" + name); t0 = time.monotonic(); c2, l2, e2 = build(repo, ws, o); took = time.monotonic() - t0; printed += [l2, e2]
            envs = [json.loads(x) for x in open(tlog, encoding="utf-8").read().splitlines()] if os.path.exists(tlog) else []
            timing[name] = (c2, took, get(os.path.join(o, "summary.json"))["neon"], docs(o)["status"]["notes"], envs, l2)
    finally: md.Neon.TOOL, md.Neon.BUDGET_S, md.Neon.QUESTION_S, md.Neon.MIN_LEFT_S = keep
    order = ["stored", "claim_runs", "scorecard", "items", "cred_cards", "payer_stuck"]; sl = [timing["slow"][2]["reads"][k] for k in order]; cut = sl.index("no time left") if "no time left" in sl else -1
    asked = [e[2] for e in timing["quick"][4]]
    check("10h2. ONE time budget for all the questions of a call (30 seconds as shipped, 12 a question, 5 to connect - handed to the tool): a database that answers every question slowly is asked "
          "until the budget is nearly spent, then left out for the rest of the call - the call ends within the budget, with a fixed note that says 'too slowly'; a database that never answers costs "
          "the budget once; in both cases the call exits 0 and the documents that need no database are written. The six questions go out in one fixed order, each as ONE statement - the board "
          "question with the face-sheet expression in it, word for word the text pinned at the top of this file",
          keep[1:] == (30.0, 12.0, 1.0) and all(v[0] == 0 for v in timing.values())
          and timing["quick"][2] == {"state": "on", "reads": {k: "ok" for k in md.SQL}} and [e[:2] for e in timing["quick"][4]] == [["5", "12"]] * 6 and len(asked) == 6 and asked[0] == md.SQL["stored"]
          and re.fullmatch(re.escape(md.SQL["claim_runs"]).replace("%s", r"\d{4}-\d\d-\d\d"), asked[1]) is not None and asked[2] == md.SQL["scorecard"] and asked[3] == md.SQL["items"] % FS_SQL
          and asked[4:] == [md.SQL["cred_cards"], md.SQL["payer_stuck"]] and md.NOTES["neon_slow"] not in timing["quick"][3]
          and cut >= 1 and sl[:cut] == ["ok"] * cut and sl[cut + 1:] == ["not asked"] * (len(sl) - cut - 1) and timing["slow"][2]["state"] == "slow" and timing["slow"][1] < 1.6 + 1.5
          and md.NOTES["neon_slow"] in timing["slow"][3] and md.NOTES["neon_off"] not in timing["slow"][3] and len(timing["slow"][4]) == cut
          and all(int(a) <= 5 and int(b) <= 12 and int(a) >= 1 and int(b) >= 1 for a, b, _q in timing["slow"][4])
          and [int(b) for _a, b, _q in timing["slow"][4]] == sorted((int(b) for _a, b, _q in timing["slow"][4]), reverse=True)
          and timing["hangs"][2] == {"state": "slow", "reads": dict({k: "not asked" for k in md.SQL}, stored="failed")} and timing["hangs"][1] < 1.0 + 2.5 and md.NOTES["neon_slow"] in timing["hangs"][3]
          and timing["hangs"][5].startswith("main_dashboard: 3 document(s) [status, series, amd] -> ") and "skipped lists (database not reachable), cred (database not reachable)" in timing["hangs"][5],
          {k: (v[0], round(v[1], 2), v[2], [e[:2] for e in v[4]]) for k, v in timing.items()})
    oa, ob = os.path.join(tmp, "out_det_a"), os.path.join(tmp, "out_det_b"); full(repo, ws, oa); full(repo, ws, ob); full(repo, ws, oa)
    same = all(open(os.path.join(oa, "docs", k, STAMP + ".json"), "rb").read() == open(os.path.join(ob, "docs", k, STAMP + ".json"), "rb").read() == open(os.path.join(out1, "docs", k, STAMP + ".json"), "rb").read()
               for k in md.COLLECTIONS)
    raw = open(os.path.join(out1, "docs", "status", STAMP + ".json"), encoding="utf-8").read()
    check("10i. the same inputs and the same --now give byte-identical documents, in another folder and on a second call into the same folder; a document is compact JSON with sorted keys",
          same and raw == json.dumps(json.loads(raw), sort_keys=True, separators=(",", ":")) and get(os.path.join(oa, "summary.json"))["written"] == list(md.COLLECTIONS), same)
    w = get(os.path.join(out1, "writes_1.json"))
    check("10j. writes_1.json is a JSON array in the order status, series, lists, amd, cred; each entry has exactly the four keys op, collection, doc_id, file_path, the op is 'set', the id is the run stamp, "
          "the path is absolute and the file exists and is the document",
          isinstance(w, list) and [e["collection"] for e in w] == list(md.COLLECTIONS) and all(sorted(e) == FOUR_KEYS and e["op"] == "set" and e["doc_id"] == STAMP and os.path.isabs(e["file_path"])
          and os.path.isfile(e["file_path"]) and get(e["file_path"]) == D[e["collection"]] for e in w) and line.split(" -> ")[1].split(" ; ")[0] == os.path.join(out1, "writes_1.json"), w)
    layout = sorted(os.path.relpath(os.path.join(r, f), os.path.join(out1, "docs")) for r, _d, fs in os.walk(os.path.join(out1, "docs")) for f in fs)
    check("10k. the documents lie as <out>/docs/<collection>/<run stamp>.json - what neon_db.py load-docs reads - and summary.json names the load command, what was written and why",
          layout == sorted("%s/%s.json" % (k, STAMP) for k in md.COLLECTIONS) and summ["written"] == list(md.COLLECTIONS) and summ["skipped"] == {} and summ["neon"]["state"] == "on"
          and summ["neon_copy"] == "python3 tools/db/neon_db.py load-docs --src %s --source main_dashboard" % os.path.join(out1, "docs") and summ["headline"]["columns"]["exclusions"] == 4
          and summ["headline"]["facts"]["written_because"] == {k: "first copy" for k in ("series", "lists", "amd", "cred")}, (layout, summ["written"]))
    c2, l2, e2 = full(repo, ws, os.path.join(tmp, "out_url"), "--url", "https://claude.ai/artifact/FAKEFAKEFAKE"); printed += [l2, e2]
    c3u, l3u, e3u = full(repo, ws, os.path.join(tmp, "out_url_off"), "--url", ""); printed += [l3u, e3u]
    check("10l. the page's link is one constant - the published page's own https link - that --url overrides (an empty --url: no page write on that call); the line and the summary name it",
          re.match(r"^https://claude\.ai/artifact/[A-Za-z0-9]{16,40}$", PAGE_URL) is not None and l2.rstrip().endswith(" ; page https://claude.ai/artifact/FAKEFAKEFAKE")
          and get(os.path.join(tmp, "out_url", "summary.json"))["url"] == "https://claude.ai/artifact/FAKEFAKEFAKE"
          and c3u == 0 and l3u.rstrip().endswith(" ; page url not set") and get(os.path.join(tmp, "out_url_off", "summary.json"))["url"] == "", (PAGE_URL, l2, l3u))
    p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "db", "main_dashboard.py"), "build", "--run", STAMP, "--repo", repo, "--ws", ws, "--out", os.path.join(tmp, "out_cli"), "--now", NOW_S, "--no-neon",
                        "--routine", "cascade", "--cred-rows", os.path.join(ws, "cred_board_rows.json")], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    q = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "db", "main_dashboard.py"), "build", "--run", STAMP, "--repo", repo, "--ws", ws, "--out", os.path.join(repo, "x")], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    check("10m. as a command: exit 0 and exactly one line on stdout, which ends with the page's own link; a refused folder exits 2",
          p.returncode == 0 and p.stdout.decode().count("\n") == 1 and p.stdout.decode().startswith("main_dashboard: 4 document(s) [status, series, amd, cred] -> ") and q.returncode == 2
          and p.stdout.decode().rstrip().endswith(" ; page " + PAGE_URL) and get(os.path.join(tmp, "out_cli", "summary.json"))["url"] == PAGE_URL
          and q.stdout.decode().startswith("main_dashboard: REFUSED - "), (p.returncode, p.stdout, p.stderr, q.returncode, q.stdout))

    # ---- 11. what the step is made of --------------------------------------------------------------------------------------------------
    check("11a. after every call above the clone is byte for byte what it was: the step writes nothing into a repository", tree(repo) == before, sorted(set(tree(repo)) ^ set(before)))
    imports = sorted({a.name.split(".")[0] for n in ast.walk(parsed) if isinstance(n, ast.Import) for a in n.names} | {n.module.split(".")[0] for n in ast.walk(parsed) if isinstance(n, ast.ImportFrom) and n.module})
    code_only = "\n".join(ln.split("  #")[0] for ln in src.splitlines() if not ln.lstrip().startswith("#"))
    check("11b. standard library only, no web or mail module, one place that starts another program (the database tool), no connection string read anywhere",
          imports == ["argparse", "ast", "datetime", "glob", "importlib", "json", "os", "re", "subprocess", "sys", "tempfile", "time", "zoneinfo"] and code_only.count("subprocess.run(") == 1
          and not re.search(r"urllib|http\.client|\brequests\b|socket|smtplib|NEON_DATABASE_URL|DATABASE_URL|password", code_only), imports)
    board_q = md.SQL["items"] % cats["fs_sql"]                          # the board question as it is sent: the face-sheet expression stands where the template leaves room
    check("11c. every database question is ONE read-only statement neon_db.py's sql accepts (it starts with select, has no semicolon) - the board question as it is sent, too - and the board "
          "question fetches no name, note or free text: it reads a card's words twice, for the leading label and for the ONE yes or no, and hands over neither; the two credentialing "
          "questions never name the card field `need`",
          all(re.match(r"^(select|with)\b", q, re.I) and ";" not in q and not re.search(r"\b(insert|update|delete|drop|alter|create|truncate|grant)\b", q, re.I) for q in list(md.SQL.values()) + [board_q])
          and not re.search(r"patient|'dob'|'mbi'|'why'|'text'|insid|amdid", board_q) and md.SQL["items"].count("body->>'need'") == 1 and "substring(body->>'need' from" in md.SQL["items"]
          and md.SQL["items"].count("%s") == 1 and board_q.count("body->>'need'") == 2 and board_q.count("body->'need'") == 1 and "%" not in board_q
          and "need" not in md.SQL["cred_cards"] and "need" not in md.SQL["payer_stuck"] and [k for k, q in md.SQL.items() if "%s" in q] == ["claim_runs", "items"])
    news = ("tools/db/main_dashboard.py", "tools/selftest/test_main_dashboard.py", "nightly/main_dashboard_step.md", "boards/templates/irb_categories.json", "practices/ehpa/dashboard_skip.json")
    gate = {}
    for rel in news:
        fp = os.path.join(ROOT, rel)
        if not os.path.isfile(fp): gate[rel] = "missing"; continue
        t = open(fp, encoding="utf-8").read(); ext = os.path.splitext(fp)[1]
        if phi_gate.redact(t, {}, code=(ext in phi_gate.CODE_EXT) or None) != t: gate[rel] = "the gate would rewrite it"
        elif phi_gate.check(t): gate[rel] = "the gate finds an id pattern"
        elif phi_gate.warn_names(t, {}): gate[rel] = "the gate warns about a name"
        elif phi_gate.DRIVE_ONLY.search(os.path.basename(fp)) and ext not in phi_gate.CODE_EXT: gate[rel] = "the gate would drop the file"
    check("11d. the five new files pass the repository's privacy gate unchanged (tools/mirror/phi_gate.py): nothing to scrub, no id pattern, no name warning", not gate, gate)
    skipf = get(os.path.join(ROOT, "practices", "ehpa", "dashboard_skip.json"))
    check("11e. the skip file names Florida Community Care with William's reason, and the runbook paragraph names the one command, the one batch call and the Neon copy",
          [x["match"] for x in skipf["cred_skip"]] == ["florida community care"] and all("why" in x for x in skipf["cred_skip"]) and md.load_skips(ROOT) == ["florida community care"]
          and all(s in open(os.path.join(ROOT, "nightly", "main_dashboard_step.md"), encoding="utf-8").read()
                  for s in ("tools/db/main_dashboard.py build --run", "ArtifactData", "batch", "load-docs --src", "--source main_dashboard", "never retry")))
    # The runbook is what a run follows word for word, so its wording is pinned to the helper: the folder the command is started in, the
    # flags it may add and when, the two lines that mean "no call", the copy command as the helper's summary names it (one plain command), and what a refusal means.
    book = open(os.path.join(ROOT, "nightly", "main_dashboard_step.md"), encoding="utf-8").read()
    pins = ("`cd <the attached clone's own path> && python3 tools/db/main_dashboard.py build --run <stamp> --routine <columns | button | cascade | feed>`",
            "With this run's stamp as the run writes it", "adds `--cred-rows /home/claude/unbilled/cred_board_rows.json` (the Billing Button never does: its card list of that name carries no turn)",
            "ONLY a run that already saved the whole board", "`--board-items <scratchpad>/board_items --board-file /home/claude/unbilled/outbox/board_updates_<stamp>.json`", "it saved no whole board and adds neither",
            "Never read or save the board for this step.", "ONE line that starts \"main_dashboard:\"", "A line that says \"nothing written\" or ends \"page url not set\": no call, no Neon copy.", "\"nothing written\" is always the step's own failure",
            "A line that says \"usage error\" or \"REFUSED\" (the command ended 2) is an error: step 4.",
            "ends \"page <link>\": ONE ArtifactData call, action batch", "NOT one of the boards of the BOARD ACCESS RULE", "Only after that call answered without an error",
            "`cd <the attached clone's own path> && %s --src <the folder of the writes file the line named>/docs --source %s`" % (summ["neon_copy"].split(" --src ")[0], md.NEON_SOURCE),
            "one try - any error, refusal or request for an approval: no retry, no debugging, one line in the digest and go on - and this step never delays, repeats or changes any step above it and is skipped without a word when the helper file is missing.",
            "No second call either", "never retry, never debug, never let this step delay billing", "never waited for, never a package, an e-mail or a notification",
            "DASHBOARD_URL in the helper", "The FIRST batch write to the page was made in an attended session before the four texts pointed here: a run checks nothing about it and waits for nothing.",
            "`--calendar <a folder or a file>`", "The nightly cascade is the run that passes it (cascade.txt STEP 5d", "its command ends `--calendar /home/claude/unbilled/calendar_entries.json`",
            "one line in the digest, write no file, and the command goes without --calendar", "only the file THIS run wrote after THIS read is ever passed", "loses nothing", "carried along for 3 days",
            "EVERY entry that is not done, never a part of them", "which may say when it was read: \"read_at\"", "only a run that also adds `--cred-rows` should", "may not be kept; the line then says so")
    named = sorted(set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", book))); asked = re.search(r"--routine <([^>]*)>", book)
    check("11e2. the runbook's wording is pinned: the clone's folder first, --cred-rows for the cascade only, --board-items with --board-file only after a saved board, --calendar for a run's own "
          "saved read of the calendar (EVERY entry that is not done; the nightly cascade is the run that passes it - its own file, written after its own read -, only a run that also passes the card list should, and a run that does not loses nothing), "
          "the two lines that mean no call (the one that says nothing written is the step's own failure and goes into the digest), "
          "the copy from the folder the line named as one plain command, the ONE rule (a request for an approval is a refusal; no second call; on the Billing Button never an approval package), the first write attended; every flag it names is one the two tools take",
          not [s for s in pins if s not in book] and len(book.splitlines()) <= 17 and not re.search(r"\$\s?\d|\d{6,}", book)
          and named == ["--board-file", "--board-items", "--calendar", "--cred-rows", "--routine", "--run", "--source", "--src"] and all('"%s"' % f in src for f in named if f not in ("--src", "--source"))
          and asked is not None and sorted(asked.group(1).split(" | ")) == sorted(set(md.ROUTINES) - {"manual"}) and summ["neon_copy"].split(" --src ")[0] in book,
          ([s for s in pins if s not in book], len(book.splitlines()), named))
    live = {n: open(os.path.join(ROOT, "nightly", "live", n + ".txt"), encoding="utf-8").read() for n in ("columns", "cascade", "feed_daily", "billing_button")}
    RULE = ("THE RULE: one try - any error, refusal or request for an approval: no retry, no debugging, one line in the digest and go on - and this step never delays, "
            "repeats or changes any step above it and is skipped without a word when the helper file is missing.")
    CMD = "`cd /home/claude/effinger-billing-backend && python3 tools/db/main_dashboard.py build --run <stamp> --routine "
    TAIL = {"columns": "columns`", "cascade": "cascade --cred-rows /home/claude/unbilled/cred_board_rows.json --calendar /home/claude/unbilled/calendar_entries.json`", "feed_daily": "feed`", "billing_button": "button`"}
    BOARD = "`--board-items <scratchpad>/board_items --board-file /home/claude/unbilled/outbox/board_updates_<stamp>.json`"
    POINT = {n: "Then as nightly/main_dashboard_step.md says (read it from the clone): at most ONE ArtifactData batch call%s and ONE Neon copy." % (" (not a board: allowed)" if n in ("columns", "billing_button") else "") for n in live}
    SHAPE = ('{"read_at": "<the UTC time of the read, as YYYY-MM-DDTHH:MM:SSZ>", "entries": [{id,date,title,kind,who,done}, ...]} - no other field',
             "one line in the digest, write no file, and the command goes without --calendar")
    wired = {n: [l for l in t.split("\n") if "main_dashboard" in l] for n, t in live.items()}
    check("11e3. each of the four run texts carries ONE paragraph for this step - ONE line, and no other line of the text names the helper, its outbox folder or the runbook (a further mention "
          "would be a second instruction for this step: it fails here until somebody has looked at it): its one command with its own routine name, the pointer to the runbook and the rule word "
          "for word; the board options in the columns and Button texts only, as the runbook writes them; the card list and the calendar in the cascade only, the calendar file's shape and the "
          "failed read as the runbook writes them",
          all(len(p) == 1 and (CMD + TAIL[n]) in p[0] and p[0].count("main_dashboard.py") == 1 and POINT[n] in p[0] and RULE in p[0]
              and (BOARD in p[0]) == (n in ("columns", "billing_button")) and ("--board-" in p[0]) == (n in ("columns", "billing_button"))
              and ("--cred-rows /home/claude" in p[0]) == (n == "cascade") and ("--calendar /home/claude" in p[0]) == (n == "cascade")
              and all((s in p[0]) == (n == "cascade") for s in SHAPE)
              for n, p in wired.items()) and BOARD in book and RULE in book and all(s in book for s in SHAPE),
          {n: len(p) for n, p in wired.items()})
    # Each paragraph pinned WHOLE (12/7/2026): its own words around the pieces 11e3 names, and its place - the line of its text it stands before, and the runbook's own sentence of
    # the four places. The four texts are what the runs follow, so an edit of ANY word of a paragraph, or a paragraph moved, fails here on purpose: a paragraph that is reworded
    # is reworded here in the same change.
    SAID = '(William 12/7/2026: "ehpa main dashboard the first thing i look at to monitor practice performance"). '
    STAMPED = "ONE command, with this run's stamp as the run writes it"
    SAVED = "ONLY a run that already saved the whole board for the face-sheets email (%s) adds " + BOARD + ". Never read or save the board for this step%s. "
    WORDS = {   # per text: (its words before the command, between the command and the pointer, after the rule, the first words of the line of the text that follows the paragraph)
        "columns": ("MAIN DASHBOARD STEP - EVERY RUN, the last thing before the mirror step " + SAID + STAMPED + " (e.g. 2026-12-07T0639Z): ",
                    ". " + SAVED % ("the evening run, in its step (c)", " (BOARD ACCESS RULE)"), "", "TRIPLE MIRROR STEP - EVERY RUN, after st"),
        "cascade": ("STEP 5d - MAIN DASHBOARD (EVERY night, after STEP 5b, on Mondays after STEP 5c, before STEP 6; " + SAID[1:] + "First read the Enrollment and Contracts Calendar inline, ONE query (read_db, url "
                    + md.CALENDAR_URL + ', db_op query, collection entries, query.where [["done","==",false]], query.limit 200, page with next_cursor; no out_dir): EVERY entry that is not done, whatever its date, '
                    "never a part of them. Then write /home/claude/unbilled/calendar_entries.json yourself with the Write tool as " + SHAPE[0] + ". A read that failed, missed a page or asked for an approval: " + SHAPE[1]
                    + " (the last read's hard cutoffs are carried along for 3 days). Only the file THIS run wrote after THIS read is ever passed. Then " + STAMPED + ": ",
                    " (the clone of STEP 5b). ", "", "STEP 6 - Mirror (END of every run): with"),
        "feed_daily": ("PHASE D - MAIN DASHBOARD - EVERY firing, right after PHASE C: on a nothing-new run inside A5, before its digest; after an ingest between B5b and B6 " + SAID + STAMPED
                       + " (the dashed run stamp of A1, the one practice_db.py build got): ",
                       ". ", " That one line stands right after the PHASE C line and is no reason for a PushNotification.", "STANDING FLAGS: never a group number on "),
        "billing_button": ("MAIN DASHBOARD STEP - EVERY run, dry or live, after the report file, before the mirror " + SAID + STAMPED + ": ",
                           " (never --cred-rows: step 8's card list of that name carries no turn). " + SAVED % ("a live run, in step 11", ""), "", "TRIPLE MIRROR STEP - EVERY LIVE RUN, aft"),
    }
    PLACES = ("Its place, in each text's own words: columns.txt - MAIN DASHBOARD STEP, EVERY RUN, the last thing before the mirror step; cascade.txt - STEP 5d, EVERY night, after STEP 5b, on Mondays "
              "after STEP 5c, before STEP 6; feed_daily.txt - PHASE D, EVERY firing, right after PHASE C: on a nothing-new run inside A5, before its digest; after an ingest between B5b and B6; "
              "billing_button.txt - MAIN DASHBOARD STEP, EVERY run, dry or live, after the report file, before the mirror.")
    UNREAD = ("it is run ONCE, never a second time from here", "It logs in nowhere, edits no register and writes only under /home/claude/unbilled/outbox/main_dashboard/<stamp>/.",
              "then the run writes /home/claude/unbilled/calendar_entries.json itself",
              "the evening columns run in its step (c), a live Billing Button run in its step 11")     # four sentences of the runbook that no check above reads
    whole = {n: a + CMD + TAIL[n] + b + POINT[n] + " " + RULE + c for n, (a, b, c, _nx) in WORDS.items()}
    after = {n: next((l for l in t.split("\n")[t.split("\n").index(wired[n][0]) + 1:] if l.strip()), "") if len(wired[n]) == 1 else None for n, t in live.items()}
    check("11e4. each of the four paragraphs is pinned WHOLE, word for word - its own words around the command, the pointer and the rule of 11e3 - and stands where it stood: before the same line "
          "of its text, and as the runbook's own sentence of the four places says; four more sentences of the runbook are pinned too: the command is run once, it logs in nowhere, edits no "
          "register and writes only under its own outbox folder, the cascade writes its calendar file itself, and which two runs hand over a saved board",
          all(wired[n] == [whole[n]] and str(after[n]).startswith(WORDS[n][3]) for n in live) and PLACES in book and not [s for s in UNREAD if s not in book],
          ({n: (next((i for i, (x, y) in enumerate(zip(wired[n][0], whole[n])) if x != y), min(len(wired[n][0]), len(whole[n]))) if wired[n] and wired[n][0] != whole[n] else None, after[n] and after[n][:30]) for n in live},
           PLACES in book, [s for s in UNREAD if s not in book]))
    printed += [x.decode("utf-8", "replace") for x in (p.stdout, p.stderr, q.stdout, q.stderr)]
    outs = [os.path.join(tmp, d) for d in sorted(os.listdir(tmp)) if d.startswith("out")] + [os.path.join(ws, "outbox")]
    text = "\n".join(all_text(o) for o in outs); leaks = sorted({s for s in SECRETS if s in text or any(s in x for x in printed)})
    needs = [x for x in ("fake line", "fake need", "fake letter", "Fake far step", "Fake undated step") if x in text or any(x in y for y in printed)]
    check("11f. and once more at the very end: the planted patient-like text is in NO output file of ANY call of this test (%d folders, %d printed texts), and neither is a word of any "
          "credentialing card's `need`" % (len(outs), len(printed)),
          len(outs) >= 100 and len(printed) >= 200 and not leaks and not needs and PLANT not in text, (leaks, needs))
    # ---- 12. plain words ---------------------------------------------------------------------------------------------------------------
    # William reads the page; a word of ours for a file, a branch or a part of a database tells him nothing. The fixed sentences are
    # tested letter by letter (not even inside a longer word); what the calls of this test wrote is tested word by word, because a
    # page's own name may hold one of them inside another word (the "CCM Documentation Hub").
    OURS = ("main", "register", "clone", "document", "collection", "schema", "null", "sync", "stale", "tracker", "stand-in")
    OURS_RE = re.compile(r"(?i)\b(?:main|register(?:s|ed)?|clone[sd]?|document(?:s|ed)?|collections?|schemas?|nulls?|sync\w*|stale|trackers?|stand-ins?)\b")
    fixed = (list(md.NOTES.values()) + list(md.REMARKS.values()) + [md.NOTE_SUBS, md.NOTE_EFF, md.NOTE_FIN, md.NEXT_STEP_BOARD, md.NEXT_STEP_PAYER, md.NEXT_STEP_CALENDAR, md.WHY_PAYER_UNREAD, md.CARD_NO_NAME,
             md.CUTOFF_NO_TITLE, md.KIND_NONE, md.KIND_OTHER] + [t for _rx, t in md.KINDS] + list(md.BY.values()) + [t for _k, t in md.FIN_LABELS] + list(md.TIER_KIND.values())
             + list(md.MONTHS) + list(md.WEEKDAYS) + list(cats_file["top_labels"].values()) + list(cats_file["top_ask"].values()) + [cats_file["top_other"], cats_file["face_sheet"]["label"]]
             + list(cats_file["titles"].values()))
    hits = sorted({(w, s) for s in fixed for w in OURS if w in s.lower()})
    check("12a. plain words: no fixed sentence that can reach the page holds one of our own words (%s), not even inside a longer word - the %d notes, the three longer notes under the "
          "AdvancedMD boxes, the next-step sentences, the sentence of a payer whose dollars could not be read, the words that stand for a withheld name or title, the column reasons, who "
          "made the copy, the financial labels, the groups of the "
          "credentialing rule, and the list names and sub-group labels of the category file; nor does a fixed remark of the printed line" % (", ".join(OURS), len(md.NOTES)),
          len(fixed) > 90 and all(isinstance(s, str) and s for s in fixed) and not hits and len(md.NOTES) == 33 and len(md.REMARKS) == 10 and len(OURS) == 11, hits)

    def texts(v):
        """every text VALUE of a document, at any depth (a key is the contract's, not a sentence)"""
        if isinstance(v, str): yield v
        elif isinstance(v, dict):
            for x in v.values(): yield from texts(x)
        elif isinstance(v, list):
            for x in v: yield from texts(x)
    n_docs, kinds, odd = 0, set(), set()
    for o in outs:
        for root, _dirs, files in os.walk(o):
            if os.path.basename(os.path.dirname(root)) != "docs": continue
            for f in files:
                n_docs += 1; kinds.add(os.path.basename(root)); odd |= {(os.path.basename(root), m.group(0).lower()) for s in texts(get(os.path.join(root, f))) for m in OURS_RE.finditer(s)}
    check("12b. ... and in every document every call of this test wrote (%d documents of the five kinds: every note, every sentence the code composes - each group's ONE sentence, the "
          "process lines, the column reasons -, every label and every page name) none of these words stands as a word of its own" % n_docs,
          n_docs >= 400 and kinds == set(md.COLLECTIONS) and not odd and not [p[0] for p in md.PAGES if OURS_RE.search(p[0])]
          and OURS_RE.search("our main register") and OURS_RE.search("a stale sync") and not OURS_RE.search("CCM Documentation Hub, maintained"), sorted(odd))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("\n%d failure(s)" % len(FAILS) if FAILS else "\nall checks passed")
sys.exit(1 if FAILS else 0)
