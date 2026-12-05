#!/usr/bin/env python3
# PLAIN ENGLISH (the practice census in the billing runs - William 12/5/2026, in chat: "all billing runs should check in with this current
#   practice census database when billing for example to know if they are on hospice they will need a gv modifier added, i dont want
#   anything in this to hold up billing codes though")
# Decides: ONE thing - whether the practice census shows a chart ON HOSPICE on a date of service. The census is the practice's own list
#   of its active patients - where each one lives and whether each is on hospice, kept up from the nurse practitioner's e-mails. The
#   billing runs read its billing view in the practice database (Neon: census.billing_status, one row per chart) with ONE read-only
#   question per start. A line entered for such a chart on such a day carries the hospice modifier GV (mcode713, "attending physician
#   not employed by the hospice"). This is William's standing rule put BEFORE the claim instead of after the denial: rules.md "Hospice
#   patients: Medicare with modifier GV" and the 9/20/2026 rule "HOSPICE DENIAL = GV + REBILL ... never hold it for a per-patient
#   GV/GW decision".
# IT ASKS FOR NO HOLD (the point of William's sentence): this helper has NO answer that means "do not bill", "wait", "ask William" or
#   "void". Its only two answers are "GV" and "as it is". When the census cannot be read (no connection string here, the view not made
#   yet, a time-out, an answer it cannot read), when it does not list the chart, when it does not know the day: the line goes as it is
#   - exactly what the runs did before 12/5/2026 - and the ONE line this helper prints says so. What follows a hospice denial is what
#   followed it before: a VISIT line gets GV and is sent again (the 9/20/2026 rule); a care-management line denied for hospice (CO-B9)
#   is written off, with or without GV (10/4/2026), and since William's answer of 12/5/2026 a care-management line denied for any
#   other reason, with or without GV, is worked like every other denial. Every function here answers and never raises; every command
#   ends with exit code 0, whatever happened - also when its line cannot be written; the read of the practice database is never waited
#   for longer than 30 seconds by the clock (one read per start; a read that has not answered by then is left behind and the run goes
#   on without the census).
# Who uses it:
#   - the charge feed (claimocity_import.py) asks gv_due() for every line it builds and puts GV on the lines of a visit it ENTERS for
#     such a chart. WHICH visits get GV, what happens when AdvancedMD refuses a visit that carries GV, and the two ways such a visit is
#     not entered are the import's own rules - its block THE PRACTICE CENSUS says them (a visit with a care-management code gets GV
#     too, William's answer of 12/5/2026; none on a visit with a reporting line until GV at entry is proven). The import's log
#     carries this helper's line (it starts "CENSUS: ") with the import's own counts in it. The import loads the repository's
#     copy of this file itself, so no run has to copy it anywhere.
#   - every billing run: `refresh` prints the same line for its digest.
#   A charge that reaches AdvancedMD another way (typed in by hand) is not changed by this helper: it goes out as it is, and a hospice
#   denial of it is worked as before 12/5/2026 (a visit line: GV and sent again, 9/20/2026; a care-management line: written off when
#   denied for hospice, CO-B9, 10/4/2026 - any other denial of it is worked like every other denial, 12/5/2026). This helper never
#   talks to AdvancedMD.
# What the census view must give (the contract with whoever builds it), one row per chart, under exactly these five names:
#   chart_id      = ADVANCEDMD'S PATIENT ID, written as AdvancedMD writes it: "pat12345". NEVER the chart number the front desk uses: a
#                   chart number that happens to equal another patient's id would put GV on that other patient's visit. So a chart_id
#                   that is a bare number (or anything else) is NOT read: such a row is passed over and counted, and a view with no
#                   row written "pat..." is no census - the line says so and every charge goes as it is.
#   hospice       = true / false.
#   hospice_since, hospice_until = plain dates (2026-12-05); either may be empty - leave a day EMPTY when it is not known (a day before
#                   the year 2000 is read as empty). An END day written with a time of day is read as the day BEFORE: a time kept in
#                   UTC can lie one day late for an evening here, and a visit after hospice ended must not get GV. An END day written
#                   in a form this helper does not read (anything but 2026-12-05 - with or without a time of day -, 12/05/2026 or
#                   20261205) is never taken for "no end": that row gives no GV on any day, and the line counts such rows.
#   as_of         = the day the census was last BROUGHT UP TO DATE (from the nurse practitioner's e-mails) - not the day the view is
#                   read. A view that names no such day is no census: nobody can tell how old it is.
#   No other column is read - no other name for one of these five is guessed - so the census can grow.
# ONE THING A VIEW CAN SAY THAT IS NOT BELIEVED (it ends as "no census": the line says why, every charge goes as it is):
#   from 20 charts on, more than half of them on hospice (a column that is true for everybody is a mistake of the view, not a census).
# GV on a date of service D only when the census POSITIVELY shows the chart on hospice on D: the row says hospice, D is on or after the
#   day hospice began and not after hospice_until (when given); or the row no longer says hospice but gives both days, D lies between
#   them AND the end day is not after the day the census was read (a visit made while the patient was on hospice; an end day still to
#   come says nothing about when the patient really left). A chart with several rows: one row that says so is enough. Never for a
#   day after the day the census was read: nobody has looked at that day yet. And when the census's own day (as_of) lies more than
#   14 days before the day it was read - a census nobody has brought up to date for that long - never for a day after as_of: a
#   patient who left hospice in between must not get GV on a new visit. The line then says so.
#   THE DAY HOSPICE BEGAN is the census's hospice_since. When the census names no day, it is the first day THIS HELPER saw the chart on
#   hospice (kept in the saved copy below and carried from run to run while the copy is no older than 14 days) - the census cannot
#   vouch for a day before it was told. A visit dated before that day goes as it is. Why the careful side: a VISIT line that goes WITHOUT
#   a GV it needed comes back denied for hospice and the 9/20/2026 rule adds GV and re-sends it by itself; a line that goes WITH a GV
#   it did not need has no such rule behind it.
# The saved copy: the charts the last census read showed on hospice are kept in the workspace's patient_db/census_snapshot.json (chart
#   ids, the hospice answer, its two days and the first day this helper saw it - patient_db/ is never in git; it travels between runs
#   in the state bundle). It answers for up to 14 days when the practice database cannot be reached, or when the view cannot be
#   believed - for dates of service up to the day it was read, never for a later day - and the line then says which day's copy it is.
#   This helper writes nothing else (a copy that could not be put in place is taken away again, and a half-written one an ended run
#   left behind is removed by a later save), and its line carries counts and days only: no chart id, no name, no birth date, no
#   building and no hospice day.
# Never touches: a charge's codes, days, diagnosis list, plans, amounts, payments or approval; the census itself (one SELECT);
#   AdvancedMD.
#   python3 census_advice.py refresh                               read the census, keep the copy, print the CENSUS line
#   python3 census_advice.py check <chart id> <date of service>    what the census says for one chart and day (GV, or as it is)
#   Both print their answer and exit 0.
import os, re, sys, json, time, datetime, threading, urllib.request, urllib.parse, urllib.error

CENSUS_ADVICE_VERSION = "2026-12-05.5"            # change this line with every revision - tools/mirror/mirror.py PROTECTED names it
GV = "mcode713"                                   # modifier GV as AdvancedMD stores it (gv_rebill.py; rules.md 9/20/2026)
VIEW = "census.billing_status"                    # the practice census's billing view: one row per chart on the census
QUERY = "select to_jsonb(v) from %s v" % VIEW     # ONE read-only statement; every column travels, the ones not named above are ignored
TIMEOUT = 20                                      # seconds: no single step of the ONE read (connect, each answer part) waits longer
HARD_LIMIT = 30                                   # seconds by the clock: a read that has not answered by then is left behind
KEEP_DAYS = 14                                    # how long the saved copy answers when the practice database cannot be reached - and how old it may be to carry a first-seen day
MAX_ROWS = 20000                                  # a census is a few hundred charts; more rows than this is not a census
MAX_BYTES = 16 * 1024 * 1024                      # ... and an answer longer than this is not read to its end
MAX_COPY = 4 * 1024 * 1024                        # the saved copy of 20,000 charts is about 1.5 MB: a longer file is not this helper's copy and is not opened
SHARE_FROM = 20                                   # from this many charts on, a census with more than half of them on hospice is not believed
PART_AGE = 3600                                   # seconds after which a half-written copy an ended run left behind is removed
REAL_YEAR = 2000                                  # a day before this year is a placeholder ("1900-01-01"), read as no day
NO_HOLD = "nothing is held for the census"        # the words a CENSUS line ends with - unless its caller says a visit was not entered (line(held=True))
AS_BEFORE_ONLY = "every charge goes exactly as without the census"
AS_BEFORE = AS_BEFORE_ONLY + "; " + NO_HOLD
REPO = os.environ.get("EHPA_REPO") or "/home/claude/effinger-billing-backend"
WS = os.environ.get("BILLING_WORKSPACE") or os.environ.get("EHPA_WS") or "/home/claude/unbilled"
SNAP = os.path.join("patient_db", "census_snapshot.json")
_MEM = {}                                         # the census this process read (read ONCE per process)

def today(): return datetime.date.today()
def chart_key(x):
    """A chart id as a CALLER asks about it (the import holds AdvancedMD's own id) - the digits of "pat12345" or "12345"; "" for
    anything else (a chart number with letters or a dash is another kind of number and is never guessed into a chart id). Never
    raises."""
    try:
        m = re.fullmatch(r"(?:pat)?(\d{1,12})", str(x if x is not None else "").strip().lower())
        return (m.group(1).lstrip("0") or "0") if m else ""
    except Exception: return ""
def view_key(x):
    """A chart id as the CENSUS VIEW must write it - AdvancedMD's own spelling "pat12345" (capitals or not) and nothing else: a
    column of bare numbers may hold the front desk's chart numbers, and nothing here could tell. "" for anything else. Never raises."""
    try:
        m = re.fullmatch(r"pat(\d{1,12})", str(x if x is not None else "").strip().lower())
        return (m.group(1).lstrip("0") or "0") if m else ""
    except Exception: return ""
def day(x):
    """A day from 2026-12-05, 2026-12-05T04:00:00Z, 12/05/2026, 20261205 or a date - None for anything else. Never raises."""
    try:
        if isinstance(x, datetime.datetime): return x.date()
        if isinstance(x, datetime.date): return x
        s = str(x if x is not None else "").strip()
        for pat, order in ((r"(\d{4})-(\d{2})-(\d{2})(?:$|[T ])", (1, 2, 3)), (r"(\d{1,2})/(\d{1,2})/(\d{4})$", (3, 1, 2)), (r"(\d{4})(\d{2})(\d{2})$", (1, 2, 3))):
            m = re.match(pat, s)
            if m: return datetime.date(*(int(m.group(i)) for i in order))
    except Exception: pass
    return None
def yes(x):
    """True for a census answer that says yes (true, "true", "t", "yes", "y", 1, "1"). Never raises."""
    return x is True or (not isinstance(x, bool) and str(x if x is not None else "").strip().lower() in ("true", "t", "yes", "y", "1"))
def _iso(x):
    """The day as 2026-12-05 - None for what is no day, and for a placeholder day (before the year REAL_YEAR)."""
    d = day(x); return d.isoformat() if d and d.year >= REAL_YEAR else None
def _end(x):
    """An END day as 2026-12-05. One written with a time of day is read as the day BEFORE (a time kept in UTC can lie one day late
    for an evening here - the careful side: GV ends a day early, never a day late)."""
    d = day(x)
    if d and (isinstance(x, datetime.datetime) or re.match(r"\d{4}-\d{2}-\d{2}[T ]", str(x).strip())): d = d - datetime.timedelta(days=1)
    return d.isoformat() if d and d.year >= REAL_YEAR else None

def shape(rows):
    """The rows of the census view (dicts) -> the census this helper works with:
    {"total": charts on the census, "charts": {chart: [[hospice, since, until, seen], ...]} - only the charts with a hospice answer or a
    hospice period; seen (the first day this helper saw it on hospice) is filled by carry() -, "as_of": the census's own newest day,
    "unread": rows without a chart id written "pat12345", "badend": hospice rows whose end day is written but does not read as a day}.
    Only the five columns of the contract are read, under their own names. Never raises: a row it cannot read is counted and passed over."""
    charts = {}; seen = set(); unread = 0; badend = 0; newest = None
    for row in rows or []:
        try:
            k = view_key(row.get("chart_id")) if isinstance(row, dict) else ""      # ONLY the column named chart_id, ONLY written "pat12345": another number of the census is never taken for a chart
            if not k: unread += 1; continue
            seen.add(k)
            u = row.get("hospice_until")
            r = [yes(row.get("hospice")), _iso(row.get("hospice_since")), _end(u), None]
            if r[0] and r[2] is None and day(u) is None and str(u if u is not None else "").strip():      # 12/5/2026 (third review): an END day written but not read is never "no end" - no GV from this row on any day
                r[0] = False; badend += 1
            if r[0] or (r[1] and r[2]): charts.setdefault(k, []).append(r)
            a = day(_iso(row.get("as_of")))
            if a and (newest is None or a > newest): newest = a
        except Exception: unread += 1
    return {"total": len(seen), "charts": charts, "as_of": newest.isoformat() if newest else None, "unread": unread, "badend": badend}
def _on(r, d, read=None):
    """One census answer [hospice, since, until, seen] on the day d; read = the day the census was read. On hospice: from the day it
    began - the census's own day (since) or, when the census names none, the first day this helper saw the chart on hospice (seen) -
    to `until` when given; with neither day nobody knows since when, and the answer is no. Not on hospice any more: only between the
    two days the census gives, and only when the end day is not after the day the census was read (an end day still to come is a
    planned day, not the day the patient left)."""
    since, until, seen = day(r[1]), day(r[2]), (day(r[3]) if len(r) > 3 else None)
    if r[0]:
        start = since or seen
        return bool(start) and start <= d and not (until and d > until)
    return bool(since and until and read and since <= d <= until <= read)
def _cap(c):
    """The last date of service a census answers for: the day it was read - or its own day (as_of) when that lies more than
    KEEP_DAYS before the read. None when it names one of the two days not at all (then it answers for no day)."""
    read, own = day(c.get("read_on")), day(c.get("as_of"))
    if read is None or own is None: return None
    return own if (read - own).days > KEEP_DAYS else read
def carry(c, before):
    """Fill the first-seen day of every hospice answer the census gives no start day for: the day the saved copy already holds for
    that chart (before: {chart: day}), else today. Then the two counts: charts on hospice today, and how many of them the census
    names no start day for. Never raises."""
    t = today()
    try:
        for k, rs in c["charts"].items():
            for r in rs:
                if r[0] and not r[1]: r[3] = _iso((before or {}).get(k)) or t.isoformat()
    except Exception: pass
    try:
        c["hospice"] = sum(1 for rs in c["charts"].values() if any(_on(r, t, t) for r in rs))
        c["nostart"] = sum(1 for rs in c["charts"].values() if any(r[0] for r in rs) and not any(r[0] and r[1] for r in rs))
    except Exception: c["hospice"] = 0; c["nostart"] = 0
    return c

# ---- the ONE read of the practice database -------------------------------------------------------------------------------------------
def _url():
    """The practice database's connection string - "" when there is none. Looked for under the two environment names and the three
    file names tools/db/neon_db.py uses (the clone is EHPA_REPO, else /home/claude/effinger-billing-backend; the workspace is
    BILLING_WORKSPACE, else EHPA_WS, else /home/claude/unbilled). A file that cannot be read is passed over - the next place is still
    looked at. It is a secret: never printed, never part of any message this helper makes. Never raises."""
    try:
        for k in ("NEON_DATABASE_URL", "DATABASE_URL"):
            v = re.sub(r"\s+", "", os.environ.get(k) or "")
            if v.startswith("postgres"): return v
        for p in (os.path.join(REPO, "secrets", "neon_database_url"), os.path.join(WS, "secrets", "neon_database_url"), os.path.expanduser("~/.config/ehpa/neon_database_url")):
            try:
                if not os.path.isfile(p): continue
                raw = open(p, "rb").read()
                v = re.sub(r"\s+", "", raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig", "replace"))
                if v.startswith("postgres"): return v
            except Exception: continue
    except Exception: pass
    return ""
def fetch(url=None, timeout=TIMEOUT, opener=None):
    """ONE read-only statement over Neon's HTTPS SQL route (the route tools/db/neon_db.py and ccm_build.py use) -> (the view's rows as
    dicts, "") or (None, why in a few fixed words). The words name the kind of failure only - never the connection string, never the
    server's text. Never raises."""
    try:
        url = _url() if url is None else url
        if not url: return None, "no connection string for the practice database in this container"
        host = urllib.parse.urlparse(url).hostname
        if not host: return None, "the practice database's connection string does not read as a URL"
        req = urllib.request.Request("https://%s/sql" % host, data=json.dumps({"query": QUERY, "params": []}).encode("utf-8"), method="POST",
                                     headers={"Neon-Connection-String": url, "Content-Type": "application/json", "Neon-Array-Mode": "true", "Neon-Raw-Text-Output": "true"})
        with (opener or urllib.request.urlopen)(req, timeout=timeout) as r: raw = r.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES: return None, "the census view answered more than %d bytes - that is not a census" % MAX_BYTES
        j = json.loads(raw.decode("utf-8"))
        out = []
        for row in (j.get("rows") if isinstance(j, dict) else None) or []:
            v = row[0] if isinstance(row, (list, tuple)) and row else row
            if isinstance(v, str):
                try: v = json.loads(v)
                except Exception: continue      # a cell that is no JSON is no census row: passed over like every other row that is none - it does not lose the read
            if isinstance(v, dict): out.append(v)
            if len(out) > MAX_ROWS: return None, "the census view answered more than %d rows - that is not a census" % MAX_ROWS
        return out, ""
    except urllib.error.HTTPError as e:
        code = ""; http = 0
        try: code = str((json.loads(e.read(MAX_BYTES).decode("utf-8", "replace")) or {}).get("code") or "")
        except Exception: pass
        try: http = int(getattr(e, "code", 0) or 0)
        except Exception: pass
        if code in ("42P01", "3F000"): return None, "the census view %s is not in the practice database yet" % VIEW
        return None, "the practice database answered HTTP %d%s" % (http, (" (Postgres %s)" % code) if re.fullmatch(r"[0-9A-Z]{5}", code) else "")
    except Exception as e:
        return None, "the practice database could not be reached (%s)" % (re.sub(r"[^A-Za-z]", "", type(e).__name__)[:40] or "error")

def bounded(fn, seconds=HARD_LIMIT):
    """fn() with a limit by the clock: its answer, or (None, why) when it has not come within `seconds`. The read then goes on in a
    thread that is left behind (a daemon thread: it never keeps a run alive and its late answer is dropped). Never raises."""
    box = []
    def run():
        try: box.append(fn())
        except Exception as e: box.append((None, "the practice database could not be reached (%s)" % (re.sub(r"[^A-Za-z]", "", type(e).__name__)[:40] or "error")))
    try:
        t = threading.Thread(target=run, daemon=True); t.start(); t.join(seconds)
    except Exception as e: return None, "the read of the practice database could not be started (%s)" % (re.sub(r"[^A-Za-z]", "", type(e).__name__)[:40] or "error")
    return box[0] if box else (None, "the practice database did not answer within %s seconds" % ("%g" % seconds))

# ---- the saved copy (the workspace's patient_db/ - never in git) ----------------------------------------------------------------------
def _snap_path(ws=None): return os.path.join(ws or WS, SNAP)
def save(c, ws=None):
    """Keep what was just read for a run that cannot reach the practice database. Only when the workspace is there (it is never made
    for this); a copy that cannot be written is simply not kept - and what was written of it is taken away again. Never raises."""
    tmp = None
    try:
        ws = ws or WS
        if not os.path.isdir(ws): return False
        folder = os.path.join(ws, "patient_db"); os.makedirs(folder, exist_ok=True)
        _sweep(folder)
        tmp = _snap_path(ws) + ".%d.%s.part" % (os.getpid(), os.urandom(4).hex())      # a name of this save's own: two runs at once never write into each other's file
        with open(tmp, "w") as f: json.dump({"schema": "census-snapshot/1", "view": VIEW, "read_on": c.get("read_on") or today().isoformat(), "as_of": c.get("as_of"), "total": c.get("total"), "hospice": c.get("hospice"), "charts": c.get("charts")}, f)
        os.replace(tmp, _snap_path(ws)); return True
    except Exception:
        try:
            if tmp and os.path.isfile(tmp): os.remove(tmp)
        except Exception: pass
        return False
def _sweep(folder):
    """Remove the half-written copies an ended run left behind (census_snapshot.json.<...>.part, older than PART_AGE seconds - a
    younger one may be another run's save in progress). They hold what the copy holds. Never raises."""
    try:
        for n in os.listdir(folder):
            p = os.path.join(folder, n)
            if n.startswith(os.path.basename(SNAP) + ".") and n.endswith(".part") and os.path.isfile(p) and time.time() - os.path.getmtime(p) > PART_AGE: os.remove(p)
    except Exception: pass
def _copy(ws=None):
    """The saved copy as written, whatever its age: (the day it was read, {chart: [[hospice, since, until, seen], ...]}, the file's
    own fields) - or None when it is not there or does not read. Never raises."""
    try:
        if not os.path.isfile(_snap_path(ws)) or os.path.getsize(_snap_path(ws)) > MAX_COPY: return None      # a regular file of the copy's size only: nothing else is ever opened here (a pipe in its place would be waited for)
        with open(_snap_path(ws)) as f: s = json.load(f)
        d = day(s.get("read_on"))
        if s.get("schema") != "census-snapshot/1" or not isinstance(s.get("charts"), dict) or d is None: return None
        charts = {}
        for k, v in s["charts"].items():
            rs = [[r[0] is True, _iso(r[1]), _iso(r[2]), _iso(r[3]) if len(r) > 3 else None] for r in (v if isinstance(v, list) else []) if isinstance(r, list) and len(r) >= 3]
            if chart_key(k) and rs: charts.setdefault(chart_key(k), []).extend(rs)
        return d, charts, s
    except Exception: return None
def seen_before(ws=None):
    """{chart: the first day this helper saw it on hospice} from the saved copy - when the copy is no older than KEEP_DAYS: a chart
    that was on hospice then and is on hospice now is taken to have been on hospice since. An older copy (a workspace brought back
    from an old state) carries nothing: nobody looked in between, and the first day seen is today. Never raises."""
    try:
        x = _copy(ws); out = {}
        if not x or not (0 <= (today() - x[0]).days <= KEEP_DAYS): return {}
        for k, rs in x[1].items():
            days = sorted(d for d in (day(r[3]) for r in rs if r[0]) if d)
            if days: out[k] = days[0].isoformat()
        return out
    except Exception: return {}
def saved(ws=None):
    """The saved copy when it is there, readable, not older than KEEP_DAYS and carries the census's own day - else None. Never
    raises."""
    try:
        x = _copy(ws)
        if not x or not (0 <= (today() - x[0]).days <= KEEP_DAYS): return None
        c = {"total": int(x[2].get("total") or 0), "charts": x[1], "as_of": _iso(x[2].get("as_of")), "unread": 0, "read_on": x[0].isoformat()}
        if not c["as_of"]: return None
        t = today()
        c["hospice"] = sum(1 for rs in c["charts"].values() if any(_on(r, t, x[0]) for r in rs))
        c["nostart"] = sum(1 for rs in c["charts"].values() if any(r[0] for r in rs) and not any(r[0] and r[1] for r in rs))
        return c
    except Exception: return None

# ---- the census of this run -----------------------------------------------------------------------------------------------------------
def census(force=False, fetcher=None, ws=None, limit=HARD_LIMIT):
    """The census this process works with, read ONCE (force=True reads again):
    {"ok": True, "source": "the practice database" | "the saved copy", "total", "hospice", "nostart", "charts", "as_of", "note"} or
    {"ok": False, "note": why}. ok False - no census - changes nothing on any charge. Never raises, never takes longer than `limit`
    seconds by the clock."""
    if _MEM.get("c") is not None and not force: return _MEM["c"]
    try:
        rows, why = bounded(fetcher or fetch, limit)
        c = shape(rows) if rows is not None else None
        if c is not None and not c["total"]:
            why = ("the census view answered %d row(s) and none carries a chart id written as AdvancedMD writes it (pat12345)" % len(rows)) if rows else "the census view is empty"; c = None
        if c is not None and not c["as_of"]:
            why = "the census view names no day it was last brought up to date (as_of)"; c = None
        if c is not None:
            c["read_on"] = today().isoformat()      # the day this census was read: it answers for no later day, however long the process runs
            carry(c, seen_before(ws))
            if c["total"] >= SHARE_FROM and c["hospice"] * 2 > c["total"]:
                why = "the census view shows %d of its %d chart(s) on hospice - more than half is not a census" % (c["hospice"], c["total"]); c = None
        if c is not None:
            c.update(ok=True, source="the practice database", note="; ".join(w for w in (("%d row(s) without a chart id written pat12345 passed over" % c["unread"]) if c["unread"] else "",
                     ("%d row(s) on hospice with an end day that does not read as a day: no GV for them" % c["badend"]) if c.get("badend") else "") if w))
            save(c, ws)
        else:
            s = saved(ws)
            c = dict(s, ok=True, source="the saved copy", note=why) if s else {"ok": False, "note": why}
    except Exception as e:
        c = {"ok": False, "note": "an error of the census helper's own (%s)" % (re.sub(r"[^A-Za-z]", "", type(e).__name__)[:40] or "error")}
    _MEM["c"] = c
    return c
def gv_due(chart_id, dos, c=None):
    """True when the census shows this chart ON HOSPICE on that date of service - the line carries GV. False for everything else: no
    census, a chart it does not list, a chart not on hospice that day, a day that does not read as a day, a day AFTER the day the
    census was read (the saved copy: its own day) - or after the census's own day when that is more than KEEP_DAYS older -, an
    error of this helper's own: the line goes as it is. Never raises, never asks anything twice (the census is read once)."""
    try:
        c = census() if c is None else c
        if not c.get("ok"): return False
        k = chart_key(chart_id); d = day(dos)
        if not k or d is None: return False
        last = _cap(c)      # the last day somebody vouches for: the day the census was read (the copy: its own day), or the census's own day when it is old
        if last is None or d > last: return False
        return any(_on(r, d, day(c.get("read_on"))) for r in (c.get("charts") or {}).get(k, ()))
    except Exception: return False
def line(c=None, did="", held=False):
    """The ONE line for a run's log and digest: counts and days only - never a chart id, a name or a hospice day. did = what the
    caller's run did with the census, in the caller's own words (the charge feed: its GV counts). held = the caller says a visit was
    NOT entered - the line then does not end with the words that nothing is held (the caller's words follow it). Never raises."""
    try:
        c = census() if c is None else c; did = (" - " + str(did)) if did else ""
        if not c.get("ok"): return "CENSUS: not read (%s) - %s%s" % (c.get("note") or "no reason given", AS_BEFORE_ONLY if held else AS_BEFORE, did)
        copy = c.get("source") == "the saved copy"
        s = "CENSUS: %d chart(s) on the practice census, %d on hospice (%s%s%s)" % (c.get("total") or 0, c.get("hospice") or 0, c.get("source"),
            (" of %s" % c["read_on"]) if copy and c.get("read_on") else "", (", census as of %s" % c["as_of"]) if c.get("as_of") else "")
        if copy: s += " [the copy answers for dates of service up to its own day]"
        if _cap(c) != day(c.get("read_on")): s += " [the census was last brought up to date more than %d days before it was read: GV only for dates of service up to that day]" % KEEP_DAYS
        if c.get("nostart"): s += " [%d on hospice with no start day on the census: GV from the first day the billing runs saw each on hospice]" % int(c["nostart"])
        if c.get("note"): s += " [%s]" % c["note"]
        return s + did + ("" if held else " - " + NO_HOLD)
    except Exception: return "CENSUS: not read (the line could not be built) - " + (AS_BEFORE_ONLY if held is True else AS_BEFORE)

def _say(s):
    """Print one line. A line that cannot be written (a closed pipe, a full disk) is dropped and the output is pointed at nothing, so
    the command still ends with exit code 0. Never raises."""
    try: sys.stdout.write(str(s) + "\n"); sys.stdout.flush()
    except Exception:
        try: os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        except Exception: pass
        try: sys.stdout = open(os.devnull, "w")
        except Exception: pass
def main(argv):
    try:
        cmd = argv[0] if argv else "refresh"
        if cmd == "refresh": _say(line(census(force=True)))
        elif cmd == "check" and len(argv) >= 3:
            c = census(); k = chart_key(argv[1]); d = day(argv[2])
            if not c.get("ok"): _say("AS IT IS: no census was read (%s) - %s" % (c.get("note") or "no reason given", AS_BEFORE))
            elif not k or d is None: _say("AS IT IS: that is not a chart id and a day this helper reads (pat12345 or 12345; 12/05/2026 or 2026-12-05) - %s" % NO_HOLD)      # what was typed is not printed back
            elif gv_due(k, d, c): _say("GV: the practice census shows chart pat%s on hospice on that day - GV (%s) is due on a visit line entered for it; %s" % (k, GV, NO_HOLD))
            else: _say("AS IT IS: the practice census does not show chart pat%s on hospice on that day - the line goes as it is; %s" % (k, NO_HOLD))
        else: _say("census_advice: refresh | check <chart id> <date of service> - it only reads the census and prints; %s" % NO_HOLD)
    except Exception as e:
        _say("CENSUS: not read (%s) - %s" % (re.sub(r"[^A-Za-z]", "", type(e).__name__)[:40] or "error", AS_BEFORE))
    return 0
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
