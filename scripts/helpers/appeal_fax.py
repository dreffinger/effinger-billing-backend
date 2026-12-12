# PLAIN ENGLISH (appeal letters by fax through the practice's RingCentral number - William 12/10/2026: "i want you to be able to send
#   faxes with the appeals that we do for insurance denials").
# His answers of 12/10/2026 (multiple choice, the recommended option each time):
#   1. WHO SENDS: Claude drafts the appeal (Drive 'appeals' + a Gmail draft to him, as since 11/26/2026); he signs it and says "fax it" -
#      the "Fax the signed appeal" button on the visit's row of the Working Denials board, or "fax it" said in chat / on the appeal card
#      (the run files that as his `fax` command). The next run faxes it. NOTHING IS FAXED WITHOUT HIS "fax it": this helper sends only
#      for a `fax` command by William that is still queued, and only with --live.
#   2. FAX NUMBERS: a saved list of each payer's appeals fax number (practices/ehpa/registers/appeal_fax_numbers.json - payers' business
#      numbers, no patient). A number read from a denial letter or a payer's site goes in as PENDING; it is used only after he confirms
#      THOSE digits (`numbers confirm <carrier> --fax <the number he OK'd> --ok "board <cmd id>" | "chat <date>"`). A second, different
#      number read for a payer never replaces the first: both are kept and the payer is a CONFLICT until he says which one is right.
#   3. AFTER IT GOES THROUGH: the RingCentral record of the fax and the pages RingCentral sent are saved next to the letter
#      (outbox/appeals/<visit>/ - the run copies the files its PROOF line names to Drive 'appeals' / <visit> and confirms the copy with
#      `proof-saved`), the command is marked done with "appeal faxed <date>", and the 30-day follow-up starts by itself
#      (work_queue_appeals.json, the register of his 'sent' note - work_queue.py follows up).
# Which letter (the naming rule, 12/10/2026 after the review): the run titles the drafted appeal appeal_<visit id>_<payer code> (the code
#   of the payer the letter is ADDRESSED to, e.g. appeal_1000001_HUM01); William keeps that name and adds _signed. The run copies from
#   Drive 'appeals' only PDFs whose name carries the visit id into outbox/appeals/<visit>/. A letter is faxed only when exactly ONE file
#   there names the visit id (a whole number), the word "signed" (a whole word - never unsigned, not signed or draft) and ONE payer code
#   that is the command's own payer. Anything else holds the fax and says why (no letter, two letters, no payer code, another payer's code,
#   not a PDF). The letter's own file name is never sent and never written anywhere: RingCentral gets appeal_<visit>.pdf.
# The record of every try (practices/ehpa/registers/appeal_faxes.jsonl, next to the numbers file - the run commits it to main right
#   after each fax step; merge=union, so two runs' lines both stay): one line per event, ids and codes only - the command id, the visit
#   id, the payer code, the letter's SHA-256, RingCentral's message id and status, dates, and of the payer's fax number only its last
#   four digits on a try's lines. One kind of line keeps a whole number: a wait that asks William to confirm a payer's appeals fax number
#   (ASK-NUMBER - one pending number, or a conflict of several) shows that payer's full business fax number(s), because he must see the
#   digits to confirm them - payers' business numbers, never a patient's. No file name, no patient name, no note text. A line saying a
#   fax is BEING SENT is written before RingCentral is asked, so a run that dies or loses RingCentral's answer can never send it again:
#   an answer that was lost (a network break, a 5xx, an answer with no id) is 'unknown', and `check` looks for it in RingCentral's own
#   list of sent faxes (adopted when found; 'not sent' when RingCentral has no fax to that number within 15 minutes of the try). Right
#   before sending, RingCentral's list of sent faxes since the command was made is read: a fax to the same number that no line explains
#   ends the command unsent and tells William (an earlier run's line may have been lost, or he faxed it himself) - nothing is sent twice.
#   A run whose fax answer is lost sends no more faxes until `check` settles it.
# A command is tried ONCE (William 12/10/2026: "a failed fax is NOT retried by itself"): refused, failed, not sent or gone - he presses
#   Fax again (a new command) to try again. A command made BEFORE an earlier fax of the same letter failed is not his answer to that
#   failure and is closed unsent. The same letter (same SHA-256) is never faxed twice to the same number, whatever the visit; two commands
#   for one letter in one run send one fax.
# What the board is told (one place, `check`): every command's line is worked out from its record and written to
#   outbox/appeals/appeal_fax_updates_check_<time>_<random>.json until the run says it reached the board's inbox (`ack <that file>`), so a
#   line a run failed to upload comes back on the next run. A command that has to wait (a pending number, no letter yet, his note to read,
#   no RingCentral key in the run) keeps its status 'queued' - only its line changes - so the next run looks at it again by itself.
# Dates are the practice's Eastern day (ccm_notes.local_day): the cover's 'Date sent', 'appeal faxed <date>' (RingCentral's creationTime,
#   which a later change to the message cannot move) and the follow-up.
# The cover sheet: one page made here (to the payer's appeals department, from the practice, the claim facts, the page count when the
#   letter's page tree tells it - never a guess - and a confidentiality notice), sent first so the faxed packet and the proof are the same.
# NOT YET RUN AGAINST THE LIVE ACCOUNT (12/10/2026): RingCentral API access is still waiting on their support (see ringcentral_api.py).
#   Proven on a stand-in: tools/selftest/test_appeal_fax.py.
# 12/11/2026 (a read-only review of the merged code found nine things; all fixed, each proven in the self-test - a second look at the
#   fixes the same day found three more, and a third look five more: cancel goes by the time of William's word, plan reads his word
#   from the record, the commands file is read strictly, cancel names only a fax still with RingCentral or handed over since, and the
#   PROOF line names its files - all folded into items 2, 3 and 5 below):
#   1. 'SENT' TAKES A QUEUED FAX OFF THE QUEUE (close SENT-BY-WILLIAM). When William sends an appeal himself and says 'sent' (the run
#      records it with `work_queue.py sent <visit>` in work_queue_appeals.json), a fax command for that visit made on or before that day
#      (the command's Eastern day; a command with no readable time counts as made today) is closed unfaxed - before, it would have been
#      faxed as well once the RingCentral key came. Both copies of that register are read: <workspace>/registers/ and the one next to the
#      numbers file (practices/ehpa/registers/ on main, where step 10b copies it); a visit's latest day counts, and a day this helper
#      wrote there itself (its 'by' starts "appeal_fax.py": a fax that went through) never closes a new command.
#   2. TAKING A FAX BACK (close CANCELLED): `cancel <cmd id> --commands <file> --ok "board <cmd id>" | "chat <YYYY-MM-DD>" --said <ISO
#      time>`. His word is about the VISIT's fax, as of when he gave it (--said: the 'at' of his board note, or when he wrote the card note
#      or the chat message; the id only picks the visit). Every fax command of his for the visit in the commands file that is still open
#      (queued there, not ended and never handed to RingCentral in the record - a try RingCentral was too busy to take is no try) made at
#      or before his word, or whose time cannot be read, is closed CANCELLED - one record line each: his word, where it came from, its
#      time; one made after his word stays queued. The word itself is recorded every time (plan reads it: 3). The one RESULT line names
#      what was taken back, what stays queued, a fax of the visit already handed to RingCentral (not settled yet, or handed over since
#      those commands were made - never an earlier round's) and a named command that had already ended. Exit 0 once the word is applied,
#      also when nothing was open; exit 2 only for a bad --ok or --said, an id that is not a fax command in the file, or a file that
#      cannot be read. It writes the record only (no --live); the next check gives the board the 'done' lines, a card or chat command
#      keeping its visit and payer.
#   3. A NEWER FAX COMMAND FOR THE SAME VISIT REPLACES AN OLDER ONE (close SUPERSEDED): a fax command is closed when the same commands file
#      holds a later open one (a strictly later time) for its visit - by William, with a visit and a payer, queued and not ended in the
#      record. Equal or unreadable times replace nothing (DUPLICATE / HELD-EARLIER cover one letter pressed twice). It is William's way
#      out of PAYER-MISMATCH, which would wait for good (a row's payer is fixed): its line tells him to say 'fax it to <the letter's
#      payer>' for the visit (a new command - the old one then closes), or to rename the letter if the row's payer is right. Before that,
#      his recorded word (2) closes CANCELLED a queued fax command of the visit made at or before it, or whose time cannot be read -
#      whether or not the command he named is still in the file; one made after his latest word goes on as usual.
#   4. A PAYER CODE MISSING FROM practices/ehpa/carriers.json (wait UNKNOWN-PAYER): no appeals fax number can be saved for it, so the
#      command waits until the run adds the payer there (AdvancedMD's carrier id, the code and the name) - HIG06, HIGHMARK SENIOR HEALTH
#      COMPANY (car307793), was added this day. The letter's name counts the command's own payer code even when carriers.json lacks it,
#      and `numbers propose` for a code not there says to add it to practices/ehpa/carriers.json first.
#   5. THE COMMANDS FILE IS READ STRICTLY. Read as: a JSON list of the board's docs; a dict whose rows are under documents, results,
#      records or docs (the artifact db tool's {"docs": [...]}); or one JSON object per line. A doc has an id and a dict 'data' or a
#      'command'; {"id", "data", ...} is unwrapped, and so is an op row {"op": "upsert"|"create"|"set"|"merge"|"update", "id", "set":
#      {...}} of the commands collection (10b's FAX IT). The db tools' summary line ({"notice", "count", "nextCursor"}) counts what they
#      returned. EVERY other row must be a doc: one bare id, doc without its id, other collection's op or other line fails the whole file,
#      good docs beside it or not; so do a missing, unreadable or unknown file, a nextCursor (another page), a count above the docs held
#      and a doc the tool did not show (tooLarge). Then plan / run / cancel exit 2, nothing checked and nothing written - a queued fax is
#      never dropped unseen. An empty list, or the summary alone with count 0, is 0 commands (exit 0).
#   6. --notes-read may be given bare (no ids), and its ids may be split by commas and/or spaces - in one word (quoted when it has a
#      space): a second unquoted id was dropped unseen, so plan / run now refuse a word that is none of their own (exit 2).
#   7. Wording: until a run has signed in to RingCentral (the numbers file has no faxing_since) a wait for William's answer ends "and the
#      first run that has the RingCentral key faxes it", not "the next run"; a note on a fax command is answered in the board's command
#      queue (or on the visit's card); 'sent' said on the card or in chat takes a waiting fax off the queue (1).
#   8. The record paragraph above says which lines keep a payer's whole fax number (it said only the last four digits were kept).
#   9. A fax that goes through moves its visit's older 'sent' day (an earlier appeal round) to the fax day, so the 30-day follow-up starts
#      again; a same-day or newer day is left as it is.
# Usage (workspace = BILLING_WORKSPACE, else /home/claude/unbilled):
#   python3 appeal_fax.py numbers list
#   python3 appeal_fax.py numbers propose <carrier> <fax number> --source "<denial-letter|remit|eob|payer-site|provider-manual|payer-call|william> <YYYY-MM-DD or host>"
#   python3 appeal_fax.py numbers confirm <carrier> --fax <the number William OK'd> --ok "board <cmd id>" | "chat <YYYY-MM-DD>"
#   python3 appeal_fax.py plan  --commands <queued commands file> [--notes-read <cmd id,...>]   what would go now and what waits
#   python3 appeal_fax.py run   --commands <queued commands file> [--notes-read ..] [--live]   fax every ready "fax it" (dry without --live)
#   python3 appeal_fax.py cancel <cmd id> --commands <queued commands file> --ok "board <cmd id>" | "chat <YYYY-MM-DD>" --said <ISO time>
#                                                                William takes the visit's fax back as of his word (item 2 above)
#   python3 appeal_fax.py check [--live]                         settle the faxes sent; write the board's lines (prints the file's path)
#   python3 appeal_fax.py ack <appeal_fax_updates_... .json>     the run put that file's lines in its denials_updates file
#   python3 appeal_fax.py proof-saved <message id> --files N --bytes B    the proof files of that fax are in Drive (N files, B bytes)
#   The commands file (12/11/2026): a JSON list of the queued docs, each with its id - also {"docs"|"documents"|"results"|"records": [...]} or
#   one doc per line (the db tools' answer: its summary line must count every doc and show no nextCursor); an upsert op of the commands
#   collection counts as its doc, any other row fails the file. --notes-read: the ids of the fax commands whose note was read, split by
#   commas and/or spaces (bare = none). --said: an ISO time with its zone ('Z' or an offset), not later than the run's clock (5 minutes'
#   leeway for a device clock that runs ahead; a later time is refused - it would take back a press he makes after this run).
# Exit: 0 done, 2 usage, refused or a commands file that cannot be read, 3 network closed, 4 no RingCentral key, 5 sign-in refused,
#   6 RingCentral answered an error.
import os, sys, re, io, json, glob, zlib, hashlib, datetime, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ringcentral_api as rc
from ccm_notes import local_day

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
NUMBERS = os.path.join(REPO, "practices", "ehpa", "registers", "appeal_fax_numbers.json")
CARRIERS = os.path.join(REPO, "practices", "ehpa", "carriers.json")
FAX_PATH = "/restapi/v1.0/account/~/extension/~/fax"
MSG_PATH = "/restapi/v1.0/account/~/extension/~/message-store/%s"
LIST_PATH = "/restapi/v1.0/account/~/extension/~/message-store"
WAIT_DAYS = 30                                  # the follow-up (work_queue.py WAIT_DAYS)
KEEP_DAYS, WARN_DAYS = 30, 25                   # RingCentral keeps a sent fax 30 days: the proof must reach Drive before then
SETTLE = datetime.timedelta(minutes=15)         # RingCentral lists a fax it took at once; none within 15 minutes = not sent
CHECK_TRIES = 5                                 # a fax's status unreadable this many times: William is asked to look
SUCCESS = {"Sent", "Delivered"}                 # RingCentral messageStatus of a fax that went through
FAILED = {"SendingFailed", "DeliveryFailed"}
PRACTICE = {"name": "North Florida Senior Care", "legal": "Effinger Health PA", "npi": "1629515325"}
SOURCE_RE = re.compile(r"^(denial-letter|remit|eob|payer-site|provider-manual|payer-call|william) (\d{4}-\d{2}-\d{2}|[a-z0-9-]+(?:\.[a-z0-9-]+)+)$")
OK_RE = re.compile(r"^(board cmd-[A-Za-z0-9_.~:@+-]{1,80}|chat \d{4}-\d{2}-\d{2})$")
WAITS = ("NOTE", "UNKNOWN-PAYER", "NO-LETTER", "ASK-LETTER", "NO-ADDRESSEE", "PAYER-MISMATCH", "BAD-PDF", "NO-NUMBER", "ASK-NUMBER",
         "HELD-EARLIER", "WAIT-RC", "BUSY")
CLOSES = ("NOT-WILLIAMS", "NO-VISIT", "NO-CARRIER", "SENT-BY-WILLIAM", "SUPERSEDED", "CANCELLED", "ALREADY", "PRESSED-BEFORE", "DUPLICATE",
          "HELD-UNEXPLAINED")                   # CANCELLED = William's word: by `cancel`, and by plan() from a word in the record (12/11/2026)
NEXT_RUN, FIRST_RUN = "the next run faxes it", "the first run that has the RingCentral key faxes it"     # 12/11/2026: no run has signed in yet = FIRST_RUN
BAD_FILE = ("RESULT appeal_fax %s: exit=2; the commands file %s is missing, unreadable or not a list of the board's docs - nothing was checked; "
            "write it again as a JSON list of the queued docs, each with its id")
LOST = ("unknown", "sending", "unclear")         # a try whose RingCentral message is not known yet
AGAIN = "William: press 'Fax the signed appeal' on the visit's row again (or say 'fax it'), or send it by portal"


def NOW(): return datetime.datetime.now(datetime.timezone.utc)          # the self-test sets the clock here
def _iso(t=None): return (t or NOW()).strftime("%Y-%m-%dT%H:%M:%SZ")
def _digits(s): return re.sub(r"\D", "", str(s or ""))
def _key(carrier): return re.sub(r"[^A-Z0-9]", "", str(carrier or "").upper())
def _sha(b): return hashlib.sha256(b).hexdigest()


def _parse(ts):
    """RingCentral's or the board's ISO time ('Z', milliseconds or an offset) -> an aware datetime; None when it is not one"""
    s = str(ts or "").strip()
    if not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", s): return None
    s = re.sub(r"(\.\d+)", "", s.replace("Z", "+00:00"))
    try: t = datetime.datetime.fromisoformat(s)
    except ValueError: return None
    return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


def _eday(ts):
    t = ts if isinstance(ts, datetime.datetime) else _parse(ts)
    return local_day(t).isoformat() if t else None


def _day(s):
    """a register's day as work_queue.py reads it (YYYY-MM-DD, also M/D/YYYY or YYYYMMDD) -> 'YYYY-MM-DD'; None when it is not a day"""
    s = str(s or "").strip()
    for rx, ymd in ((r"(\d{4})-(\d{2})-(\d{2})", (1, 2, 3)), (r"(\d{1,2})/(\d{1,2})/(\d{4})", (3, 1, 2)), (r"(\d{4})(\d{2})(\d{2})", (1, 2, 3))):
        m = re.match(rx, s)
        if m:
            try: return datetime.date(*(int(m.group(i)) for i in ymd)).isoformat()
            except ValueError: return None
    return None


def _load(p, default):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return default


def _save(p, j):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w") as f: json.dump(j, f, indent=1, sort_keys=True)
    os.replace(tmp, p)


# ---------------------------------------------------------------- the payers and their appeals fax numbers
def load_carriers(path=None):
    """{payer code (letters and digits): name} from carriers.json ({AdvancedMD id: [code, name]})"""
    for p in ([path] if path else [CARRIERS, os.path.join(rc.workspace(), "carriers.json")]):
        j = _load(p, None); out = {}
        for v in (j.values() if isinstance(j, dict) else []):
            if isinstance(v, list) and v and _key(v[0]): out[_key(v[0])] = re.sub(r"[^A-Za-z0-9 &.,'/-]", "", str(v[1] if len(v) > 1 else v[0]))[:60]
        if out: return out
    return {}


def load_numbers(path=None):
    j = _load(path or NUMBERS, {})
    if not isinstance(j, dict) or not isinstance(j.get("payers"), dict): j = {"payers": {}}
    j["schema"] = "appeal-fax-numbers/2"
    j["about"] = ("Each payer's appeals fax number (William 12/10/2026): every number read for a payer is kept as a candidate with where it "
                  "was read; a payer is 'pending' (one candidate) or 'conflict' (several) until William confirms the digits he checked, then "
                  "'confirmed' (fax = the number used). appeal_fax.py faxes only to a confirmed number. faxing_since = the first time a run "
                  "signed in to RingCentral (the appeal card offers the fax button from then on). Payers' business numbers only - no patient.")
    for p in j["payers"].values():
        p.setdefault("candidates", [{"fax": p["fax"], "source": p.get("source") or "", "at": p.get("proposed_at") or ""}] if p.get("fax") else [])
        if p.get("status") != "confirmed": p["fax"] = None
    return j


def propose(numbers, carriers, carrier, fax, source):
    """a number read for a payer -> (ok, changed, line); never drops or replaces a number already kept"""
    k = _key(carrier); num = rc.e164(fax); src = str(source or "").strip()
    if not k: return False, False, "numbers: no payer code was given"
    if carriers and k not in carriers:                     # 12/11/2026: say where it goes (HIG06 was on the work queue but not there)
        return False, False, ("numbers: %s is not a payer code of carriers.json - add it to practices/ehpa/carriers.json first (AdvancedMD's "
                              "carrier id, the code and the payer's name), then propose its number again" % k)
    if not num: return False, False, "numbers: that is not a US fax number (ten digits)"
    if not SOURCE_RE.match(src):
        return False, False, "numbers: --source must be '<denial-letter|remit|eob|payer-site|provider-manual|payer-call|william> <YYYY-MM-DD or host>'"
    p = numbers["payers"].setdefault(k, {"payer": carriers.get(k) or k, "status": "pending", "fax": None, "candidates": []})
    if num == p.get("fax") or any(c.get("fax") == num for c in p["candidates"]):
        return True, False, "numbers: %s already has %s (%s)" % (k, num, p.get("status"))
    p["candidates"].append({"fax": num, "source": src, "at": _iso()})
    if p.get("status") == "confirmed":
        return True, True, ("numbers: %s keeps its confirmed %s - %s (read from %s) is kept as a candidate; it is used only if William confirms "
                            "it: `numbers confirm %s --fax %s --ok ...`" % (k, p["fax"], num, src, k, num))
    if len(p["candidates"]) > 1:
        p["status"] = "conflict"
        return True, True, ("numbers: CONFLICT - %s now has %d candidate appeals fax numbers (%s); nothing is faxed to %s until William says "
                            "which one is right" % (k, len(p["candidates"]), ", ".join("%s from %s" % (c["fax"], c["source"]) for c in p["candidates"]), k))
    p["status"] = "pending"
    return True, True, "numbers: %s %s saved as PENDING - William confirms these digits the first time they are used" % (k, num)


def confirm(numbers, carrier, fax, ok):
    """William's OK of the digits he checked -> (ok, changed, line); the number must be one already read for that payer"""
    k = _key(carrier); num = rc.e164(fax); src = str(ok or "").strip()
    p = numbers["payers"].get(k)
    if not p: return False, False, "numbers: no number is kept for %s - `numbers propose` it first" % (k or "(no code)")
    if not num: return False, False, "numbers: --fax must be the ten-digit number William OK'd"
    if not OK_RE.match(src): return False, False, "numbers: --ok must say where his OK came from: 'board <cmd id>' or 'chat <YYYY-MM-DD>'"
    if p.get("status") == "confirmed" and p.get("fax") == num: return True, False, "numbers: %s %s is already confirmed" % (k, num)
    if not any(c.get("fax") == num for c in p["candidates"]):
        return False, False, ("numbers: %s is not a number read for %s (kept: %s) - nothing confirmed; ask William again"
                              % (num, k, ", ".join(c["fax"] for c in p["candidates"]) or "none"))
    if p.get("fax") and p.get("fax") != num: p["previous_fax"] = p["fax"]
    p.update({"fax": num, "status": "confirmed", "confirmed_by": "William", "confirmed_at": _iso(), "confirmed_ok": src})
    return True, True, "numbers: %s %s CONFIRMED by William (%s)" % (k, num, src)


def number_for(numbers, key, then=NEXT_RUN):
    """-> ('OK', number) or (verdict, the line that says why not); then = how the line ends (12/11/2026: FIRST_RUN until a run has signed in)"""
    p = numbers["payers"].get(key)
    if not p or not p.get("candidates") and not p.get("fax"):
        return "NO-NUMBER", ("no appeals fax number is saved for %s - the run reads it from the denial letter or the payer's site and "
                             "proposes it (`appeal_fax.py numbers propose`); William then confirms it" % key)
    if p.get("status") == "confirmed" and p.get("fax"): return "OK", p["fax"]
    c = p.get("candidates") or []
    if len(c) > 1:
        return "ASK-NUMBER", ("%s has %d different appeals fax numbers on file: %s - William: say which one is right and %s"
                              % (key, len(c), "; ".join("%s (read from %s)" % (x["fax"], x["source"]) for x in c), then))
    return "ASK-NUMBER", ("%s appeals fax %s is not confirmed yet (read from %s) - William: confirm these digits on the card or in chat and "
                          "%s" % (key, c[0]["fax"], c[0]["source"], then))


# ---------------------------------------------------------------- the signed letter (the naming rule)
def _tokens(name): return [t for t in re.split(r"[^A-Za-z0-9]+", os.path.splitext(os.path.basename(name))[0]) if t]


def _names_visit(name, vid): return any(t == vid or t.lower() == "v" + vid for t in _tokens(name))


def _says_signed(name):
    stem = os.path.splitext(os.path.basename(name))[0]
    if re.search(r"(?<![A-Za-z])(?:un|not|non)[\s_.-]*signed|unsign|draft", stem, re.I): return False
    return bool(re.search(r"(?<![A-Za-z])signed(?![A-Za-z])", stem, re.I))


def find_letter(vid, key, carriers, then=NEXT_RUN):
    """-> ('OK', (path, bytes)) or (verdict, line); the line never repeats a file's own name (it may carry a patient's name);
    then = how a line that waits on William ends (as number_for)"""
    d = os.path.join(rc.workspace(), "outbox", "appeals", vid)
    want = "appeal_%s_%s_signed.pdf" % (vid, key)
    pdfs = [p for p in sorted(glob.glob(os.path.join(d, "*"))) if p.lower().endswith(".pdf") and os.path.isfile(p)
            and not os.path.basename(p).lower().startswith(("fax_", "cover"))]
    cands = [p for p in pdfs if _names_visit(p, vid) and _says_signed(p)]
    if not cands:
        return "NO-LETTER", ("no signed appeal letter for visit %s yet - William: save it in Drive 'appeals' as %s (the draft's own name plus "
                             "_signed)%s" % (vid, want, ("; %d PDF(s) of this visit there are not named that way" % len(pdfs)) if pdfs else ""))
    by_sha = {}
    for p in cands:
        with open(p, "rb") as f: data = f.read()
        by_sha.setdefault(_sha(data), (p, data))
    if len(by_sha) > 1:
        return "ASK-LETTER", ("%d different signed letters are named for visit %s - William: keep only %s in Drive 'appeals' and %s"
                              % (len(by_sha), vid, want, then))
    p, data = next(iter(by_sha.values()))
    if not data.startswith(b"%PDF"):
        return "BAD-PDF", "the signed letter for visit %s is not a PDF file - William: save it again as a PDF named %s" % (vid, want)
    toks = {t.upper() for t in _tokens(p)}                  # 12/11/2026: the command's own code counts even when carriers.json lacks it
    codes = {t for t in toks if t in carriers} | ({key} if key in toks else set())
    if len(codes) != 1:
        return "NO-ADDRESSEE", ("the signed letter for visit %s names %s payer code - William: rename it %s so the run knows whom it is "
                                "addressed to" % (vid, "no" if not codes else "more than one (%s)" % " ".join(sorted(codes)), want))
    if codes != {key}:                                      # 12/11/2026: the line gives his way out - a new 'fax it' closes this one (SUPERSEDED)
        lc = next(iter(codes))
        return "PAYER-MISMATCH", ("the signed letter for visit %s is named for %s (%s) but this fax command's payer is %s (%s) - nothing faxed. "
                                  "William: to fax it to %s, say 'fax it to %s' for visit %s in chat or on its card (a new fax command - this one "
                                  "then closes); if %s is right, save the letter as appeal_%s_%s_signed.pdf"
                                  % (vid, lc, carriers.get(lc, lc), key, carriers.get(key, key), lc, lc, vid, key, vid, key))
    return "OK", (p, data)


# ---------------------------------------------------------------- the page count (the page tree, never a guess)
_OBJ = re.compile(rb"(\d+)\s+(\d+)\s+obj\b")


def _pages_stdlib(b):
    """the newest revision's /Root -> /Pages -> /Count, objects inside object streams included; None when it cannot be told"""
    try:
        objs = {}; pos = 0
        while True:
            m = _OBJ.search(b, pos)
            if not m: break
            num, i = int(m.group(1)), m.end()
            s, e = b.find(b"stream", i), b.find(b"endobj", i)
            if e < 0: break
            if 0 <= s < e:
                d = b[i:s]; k = s + 6
                k += 2 if b[k:k + 2] == b"\r\n" else (1 if b[k:k + 1] in (b"\n", b"\r") else 0)
                lm = re.search(rb"/Length\s+(\d+)(?!\s+\d+\s+R)", d)
                if lm: data = b[k:k + int(lm.group(1))]; e = b.find(b"endobj", k + int(lm.group(1)))
                else: es = b.find(b"endstream", k); data = b[k:es]; e = b.find(b"endobj", es)
                if e < 0: break
                objs[num] = (m.start(), d, data)
            else:
                objs[num] = (m.start(), b[i:e], None)
            pos = e + 6
        for num, (at, d, data) in list(objs.items()):
            if data is None or not re.search(rb"/Type\s*/ObjStm", d): continue
            raw = zlib.decompress(data) if re.search(rb"/FlateDecode", d) else data
            n, first = int(re.search(rb"/N\s+(\d+)", d).group(1)), int(re.search(rb"/First\s+(\d+)", d).group(1))
            nums = [int(x) for x in re.findall(rb"\d+", raw[:first])]
            pairs = list(zip(nums[0::2], nums[1::2]))[:n]
            for j, (onum, off) in enumerate(pairs):
                end = first + pairs[j + 1][1] if j + 1 < len(pairs) else len(raw)
                if onum not in objs or objs[onum][0] < at: objs[onum] = (at, raw[first + off:end], None)
        root = None
        t = b.rfind(b"trailer")
        if t >= 0:
            rm = re.search(rb"/Root\s+(\d+)\s+\d+\s+R", b[t:t + 4096]); root = int(rm.group(1)) if rm else None
        if root is None:
            xs = sorted((at, d) for at, d, _ in objs.values() if re.search(rb"/Type\s*/XRef", d))
            rm = re.search(rb"/Root\s+(\d+)\s+\d+\s+R", xs[-1][1]) if xs else None; root = int(rm.group(1)) if rm else None
        pm = re.search(rb"/Pages\s+(\d+)\s+\d+\s+R", objs[root][1])
        cm = re.search(rb"/Count\s+(\d+)(?!\s+\d+\s+R)", objs[int(pm.group(1))][1])
        n = int(cm.group(1))
        return n if n > 0 else None
    except Exception:
        return None


def pdf_pages(b):
    """how many pages a PDF has (pypdf when it can be imported, else the page tree read here); None when it cannot be told"""
    if not b or not b.startswith(b"%PDF"): return None
    try:
        import logging, pypdf
        logging.getLogger("pypdf").setLevel(logging.ERROR)
        n = len(pypdf.PdfReader(io.BytesIO(b), strict=False).pages)
        return n if n > 0 else None
    except Exception:
        return _pages_stdlib(b)


# ---------------------------------------------------------------- the cover sheet (one PDF page, standard library only)
def _pdf_text(s):
    s = str(s).encode("latin-1", "replace").decode("latin-1")
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def cover_pdf(lines):
    """a one-page letter-size PDF; lines = [(size, text)] top to bottom"""
    y = 740; ops = ["BT"]
    for size, text in lines:
        if text == "": y -= 10; continue
        ops.append("/F%s %d Tf 1 0 0 1 60 %d Tm (%s) Tj" % ("2" if size >= 14 else "1", size, y, _pdf_text(text)))
        y -= int(size * 1.5)
    ops.append("ET")
    stream = "\n".join(ops).encode("latin-1")
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"]
    out = b"%PDF-1.4\n"; offs = []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return out


def cover_lines(cmd, payer, fax, letter_pages):
    amt = cmd.get("amt")
    try: amt = "$%.2f" % float(amt)
    except Exception: amt = str(amt or "-")
    out = [(18, "FAX - APPEAL / REQUEST FOR RECONSIDERATION"), (10, ""),
           (12, "To: %s - Appeals / Reconsideration Department" % payer),
           (12, "Fax: %s" % fax), (10, ""),
           (12, "From: %s (%s)" % (PRACTICE["name"], PRACTICE["legal"])),
           (12, "Group NPI: %s" % PRACTICE["npi"]),
           (12, "Date sent: %s" % local_day(NOW()).strftime("%m/%d/%Y")), (10, ""),
           (12, "Claim number (ICN): %s" % (re.sub(r"[^A-Za-z0-9-]", "", str(cmd.get("icn") or "")) or "see the enclosed letter")),
           (12, "Date of service: %s" % (re.sub(r"[^0-9/-]", "", str(cmd.get("dos") or "")) or "see the enclosed letter")),
           (12, "Billed amount in question: %s" % amt),
           (12, "Practice reference: visit %s" % _digits(cmd.get("visitid")))]
    if letter_pages: out.append((12, "Pages, this cover included: %d" % (letter_pages + 1)))
    return out + [(10, ""), (11, "Enclosed: the signed appeal letter and its supporting documents."),
                  (11, "Please reply to the practice's address on the letter."), (10, ""),
                  (9, "CONFIDENTIAL: this fax contains protected health information meant only for the payer named above. If you received it"),
                  (9, "in error, please notify the sender by telephone and destroy every page. Any other use or disclosure is prohibited.")]


# ---------------------------------------------------------------- the record of every try (append-only, committed by the run)
def log_path(numbers_path): return os.path.join(os.path.dirname(os.path.abspath(numbers_path)), "appeal_faxes.jsonl")


class Log:
    def __init__(self, path):
        self.path = path; self.seq = 0
        self.run = NOW().strftime("%Y%m%dT%H%M%SZ") + "-" + os.urandom(3).hex()
        self.events = []; seen = set()
        try:
            with open(path) as f:
                for line in f:
                    try: ev = json.loads(line)
                    except Exception: continue
                    if isinstance(ev, dict) and ev.get("n") not in seen: seen.add(ev.get("n")); self.events.append(ev)
        except FileNotFoundError: pass

    def add(self, ev):
        """one line, on disk before anything else happens"""
        self.seq += 1
        ev = dict({k: v for k, v in ev.items() if v not in (None, "")}, at=ev.get("at") or _iso(), n="%s.%06d" % (self.run, self.seq))
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        with open(self.path, "a") as f:
            f.write(json.dumps(ev, sort_keys=True, separators=(",", ":")) + "\n"); f.flush(); os.fsync(f.fileno())
        self.events.append(ev)
        return ev


def fold(events):
    """{command id: what its record says} - its latest waiting / closed line, its tries (a deferred try is no try), the last line reported,
    and every word of William's that `cancel` recorded naming it (12/11/2026: words = [{"said", "ok"}] - plan reads them; the board's line
    does not change for them)"""
    S = {}
    for ev in sorted(events, key=lambda e: str(e.get("at") or "")):         # stable: lines of one second keep the order they were written in
        cid = ev.get("cmd")
        if not cid: continue
        s = S.setdefault(cid, {"cmd": cid, "visit": "", "carrier": "", "cmd_at": "", "attempts": [], "waiting": None, "closed": None, "reported": None,
                               "words": []})
        for k in ("visit", "carrier", "cmd_at"):
            if ev.get(k) and not s[k]: s[k] = str(ev[k])
        e = ev.get("ev")
        if e == "waiting": s["waiting"] = {"verdict": ev.get("verdict"), "line": ev.get("line"), "at": ev["at"]}
        elif e == "closed": s["closed"] = {"verdict": ev.get("verdict"), "line": ev.get("line"), "at": ev["at"]}
        elif e == "reported": s["reported"] = ev.get("v")
        elif e == "word": s["words"].append({"said": ev.get("said"), "ok": ev.get("ok")})
        elif e == "sending":
            s["attempts"].append({"att": ev.get("att"), "at": ev["at"], "to": ev.get("to"), "sha256": ev.get("sha256"), "pages": ev.get("pages"),
                                  "state": "sending", "check_errors": 0, "proof": None})
        elif s["attempts"]:
            a = next((x for x in reversed(s["attempts"]) if ev.get("att") and x["att"] == ev.get("att")), None) or \
                next((x for x in reversed(s["attempts"]) if ev.get("mid") and x.get("mid") == ev.get("mid")), None) or s["attempts"][-1]
            if e == "queued": a.update(state="queued", mid=ev.get("mid"), rc=ev.get("rc"))
            elif e == "deferred": a["state"] = "deferred"
            elif e == "refused": a.update(state="refused", http=ev.get("http"), code=ev.get("code"), ended=ev["at"])
            elif e == "unknown": a.update(state="unknown", detail=ev.get("detail"))
            elif e == "adopted": a.update(state="queued", mid=ev.get("mid"), adopted=True)
            elif e == "unclear": a.update(state="unclear", detail=ev.get("detail"), ended=ev["at"])
            elif e == "not-sent": a.update(state="not-sent", detail=ev.get("detail"), ended=ev["at"])
            elif e == "faxed": a.update(state="faxed", mid=ev.get("mid") or a.get("mid"), rc=ev.get("rc"), day=ev.get("day"), created=ev.get("created"),
                                        modified=ev.get("modified"), fax_pages=ev.get("pages"), due=ev.get("due"))
            elif e == "failed": a.update(state="failed", rc=ev.get("rc"), errors=ev.get("errors"), ended=ev["at"])
            elif e == "gone": a.update(state="gone", ended=ev["at"])
            elif e == "check-error": a["check_errors"] += 1
            elif e == "proof-drive": a.update(proof="drive", proof_bytes=ev.get("bytes"))
    for s in S.values():
        real = [a for a in s["attempts"] if a["state"] != "deferred"]
        s["attempt"] = real[-1] if real else None
        s["tried"] = bool(real)
    return S


def known_mids(S): return {a["mid"] for s in S.values() for a in s["attempts"] if a.get("mid")}


def derive(s, carriers):
    """(status or None, the board's line) for one command, from its record alone; status None = the line only (it stays queued)"""
    payer = carriers.get(s["carrier"]) or s["carrier"] or "the payer"
    if s.get("closed"): return "done", s["closed"]["line"]
    a = s.get("attempt")
    if a:
        day, to, mid = _eday(a["at"]) or "?", a.get("to") or "?", a.get("mid")
        pages = ("%d pages" % a["pages"]) if a.get("pages") else "pages as RingCentral counts them"
        st = a["state"]
        if st == "sending":
            return "working", ("a fax of this appeal was being handed to RingCentral on %s when its run stopped - not sent again; the next run "
                               "looks for it in RingCentral's sent faxes" % day)
        if st == "queued":
            ln = ("fax handed to RingCentral %s: %s appeals fax %s, %s (RingCentral message %s) - the next run confirms it went through"
                  % (day, payer, to, pages, mid))
            if a["check_errors"] >= CHECK_TRIES: ln += "; its status could not be read %d or more times - William: check it in the RingCentral app" % CHECK_TRIES
            return "working", ln
        if st == "unknown":
            return "working", ("fax handed to RingCentral %s (%s appeals fax %s) but RingCentral's answer was lost (%s) - not sent again; the next "
                               "run looks for it in RingCentral's sent faxes" % (day, payer, to, a.get("detail") or "no answer"))
        if st == "unclear":
            return "working", ("RingCentral's sent faxes show %s to %s around the time this appeal was handed over (%s) and which one it is is "
                               "unclear - William: look in RingCentral's sent faxes; press 'Fax the signed appeal' again only if none of them is "
                               "this appeal" % (a.get("detail") or "several faxes", to, day))
        if st == "refused":
            return "done", "the fax was NOT sent - RingCentral refused it (HTTP %s %s). %s" % (a.get("http"), a.get("code") or "", AGAIN)
        if st == "not-sent":
            return "done", "the fax was NOT sent - RingCentral has no record of it (%s). %s" % (a.get("detail") or "none found", AGAIN)
        if st == "failed":
            return "done", ("the appeal fax to %s (fax %s) did NOT go through (%s%s) - nothing was re-sent. %s"
                            % (payer, to, a.get("rc") or "?", (" " + a["errors"]) if a.get("errors") else "", AGAIN))
        if st == "gone":
            return "done", ("the fax (RingCentral message %s, handed over %s) can no longer be read in RingCentral, so whether it went through "
                            "is unknown - William: check it in the RingCentral app; press 'Fax the signed appeal' again only if it did not go"
                            % (mid, day))
        if st == "faxed":
            n = a.get("fax_pages") or a.get("pages")
            age = (NOW() - (_parse(a.get("created")) or _parse(a["at"]))).days
            if a.get("proof") == "drive": proof = "the RingCentral record and the pages sent are saved in Drive 'appeals' / %s" % s["visit"]
            elif age >= KEEP_DAYS: proof = "its proof never reached Drive and RingCentral no longer keeps it - ask RingCentral support for it"
            elif age >= WARN_DAYS: proof = "its proof is NOT in Drive yet and RingCentral deletes sent faxes after %d days - copy it now" % KEEP_DAYS
            else: proof = "the RingCentral record and the pages sent are being copied to Drive 'appeals' / %s" % s["visit"]
            return "done", ("appeal faxed %s to %s appeals fax %s, %s (RingCentral message %s, status %s); %s; 30-day follow-up due %s"
                            % (a.get("day"), payer, to, ("%s pages" % n) if n else "pages as RingCentral counts them", mid, a.get("rc"), proof, a.get("due")))
    if s.get("waiting"): return None, "waiting: " + str(s["waiting"]["line"])
    return None, None


def _ver(status, line): return _sha(json.dumps([status, line]).encode())[:12]


def make_op(s, status, line, v):
    st = {"result": line}
    if status: st["status"] = status
    if status == "done": st["doneAt"] = _iso()
    if s["cmd"].startswith(("cmd-card-", "cmd-chat-")):          # filed from a card note or chat: the board has no document yet
        st = dict({"command": "fax", "by": "William", "target": "visit", "visitid": s["visit"], "carrier": s["carrier"],
                   "at": s.get("cmd_at") or _iso(), "status": "queued"}, **st)
        return {"op": "upsert", "collection": "commands", "id": s["cmd"], "set": st, "v": v}
    return {"op": "update", "collection": "commands", "id": s["cmd"], "set": st, "v": v}


def board_ops(S, carriers):
    """the line of every command whose current line the board's inbox has not had yet"""
    ops = []
    for cid in sorted(S):
        status, line = derive(S[cid], carriers)
        if line is None: continue
        v = _ver(status, line)
        if S[cid]["reported"] != v: ops.append(make_op(S[cid], status, line, v))
    return ops


# ---------------------------------------------------------------- what may go now
def william_sent(numbers_path=None):
    """{visit id: the latest day William marked its appeal 'sent'} (12/11/2026) from both copies of work_queue_appeals.json - the
    workspace's registers/ (work_queue.py sent writes it) and the one next to the numbers file (practices/ehpa/registers/ on main, where
    step 10b copies it); a value is {"sent": day, ...} or the day itself; a day this helper wrote (by "appeal_fax.py ...") never counts"""
    out = {}
    for p in (os.path.join(rc.workspace(), "registers", "work_queue_appeals.json"),
              os.path.join(os.path.dirname(os.path.abspath(numbers_path or NUMBERS)), "work_queue_appeals.json")):
        j = _load(p, {}); sent = j.get("sent") if isinstance(j, dict) else None
        for vid, v in (sent.items() if isinstance(sent, dict) else []):
            if isinstance(v, dict) and str(v.get("by") or "").startswith("appeal_fax.py"): continue
            day, k = _day(v.get("sent") if isinstance(v, dict) else v), _digits(vid)
            if day and k and day > out.get(k, ""): out[k] = day
    return out


def letter_index(S):
    idx = {}
    for s in S.values():
        for a in s["attempts"]:
            if a["state"] != "deferred": idx.setdefault((a.get("sha256"), s["carrier"], a.get("to")), []).append((s, a))
    return idx


def _word_line(vid, said, ok, readable):
    """the line of a fax command William's word took back (12/11/2026, the review's third look: his word, where it came from, its time)"""
    return ("not faxed - William took back visit %s's fax by his word of %s (%s)%s" % (vid or "-", said, ok, ", after this command was made"
            if readable else " - this command's time cannot be read, so it is taken back to be safe"))


def plan(commands, numbers, carriers, S, notes_read=(), sent=None):
    """each queued 'fax it' -> (cmd, verdict, details): READY, a wait (WAITS - it stays queued), a close (CLOSES), or CLOSED /
    ALREADY-TRIED (its record already answers it - nothing new is written); sent = william_sent() (12/11/2026, optional). William's
    words taking a visit's fax back are read from the record (the review's third look, 12/11/2026): a command made at or before one -
    or with a time that cannot be read, once there is one - closes CANCELLED, whether or not the command he named is in this file"""
    out = []; seen = set(); idx = letter_index(S); sent = sent or {}
    then = NEXT_RUN if numbers.get("faxing_since") else FIRST_RUN
    today = local_day(NOW()).isoformat()
    words = {}                      # visit -> [(time, where it came from)] of his words taking its fax back (cancel's 'word' lines)
    for s in S.values():
        for w in s.get("words") or []:
            t = _parse(w.get("said"))
            if t and s.get("visit"): words.setdefault(s["visit"], []).append((t, str(w.get("ok") or "")))
    later = {}                      # visit -> [(time, id, payer code)] of the OPEN fax commands that may replace an older one
    for c in commands:
        if not (isinstance(c, dict) and str(c.get("command")) == "fax" and str(c.get("status") or "queued") == "queued"): continue
        cid, vid, k, t = str(c.get("id") or ""), _digits(c.get("visitid")), _key(c.get("carrier")), _parse(c.get("at"))
        if cid and vid and k and t and str(c.get("by") or "") == "William" and not (S.get(cid) or {}).get("closed"):
            later.setdefault(vid, []).append((t, cid, k))
    for c in commands:
        if not isinstance(c, dict) or str(c.get("command")) != "fax" or str(c.get("status") or "queued") != "queued": continue
        cid = str(c.get("id") or "")
        if not cid or cid in seen: continue
        seen.add(cid)
        vid = _digits(c.get("visitid")); k = _key(c.get("carrier")); s = S.get(cid)
        base = {"cid": cid, "vid": vid, "key": k, "payer": carriers.get(k) or k, "cmd_at": str(c.get("at") or "")}
        def res(verdict, line, **kw): out.append((c, verdict, dict(base, line=line, **kw)))
        if s and s.get("closed"): res("CLOSED", s["closed"]["line"]); continue
        if s and s.get("tried"): res("ALREADY-TRIED", derive(s, carriers)[1]); continue
        if str(c.get("by") or "") != "William": res("NOT-WILLIAMS", "a fax command not filed by William - nothing faxed"); continue
        if not vid:
            res("NO-VISIT", "nothing faxed: the command names no visit - open the visit's row on the Working Denials board (its Command "
                            "button), then press 'Fax the signed appeal'"); continue
        if not k: res("NO-CARRIER", "nothing faxed: the command names no payer - open the visit's row on the Working Denials board and press Fax there"); continue
        cday = _eday(c.get("at")) or today                  # 12/11/2026: his 'sent' on or after the command's day takes it off the queue
        if sent.get(vid) and sent[vid] >= cday:
            res("SENT-BY-WILLIAM", "not faxed - William marked visit %s's appeal sent on %s, on or after this fax command (%s), so it is not faxed "
                                   "as well; to fax it anyway, press 'Fax the signed appeal' again on a later day" % (vid, sent[vid], cday)); continue
        t0 = _parse(c.get("at"))                            # 12/11/2026, the third look: his recorded word took the visit's fax back
        ws = [w for w in words.get(vid, []) if t0 is None or w[0] >= t0]
        if ws:
            wt, wok = max(ws)
            res("CANCELLED", _word_line(vid, _iso(wt.astimezone(datetime.timezone.utc)), wok, t0 is not None)); continue
        newer = [x for x in later.get(vid, []) if t0 and x[1] != cid and x[0] > t0]   # 12/11/2026: a later open fax command of his replaces this one
        if newer:
            t, nid, nk = max(newer, key=lambda x: x[0])
            res("SUPERSEDED", "not faxed - William's later fax command %s for visit %s (%s) replaces this one" % (nid, vid, nk)); continue
        if str(c.get("note") or "").strip() and cid not in notes_read:
            res("NOTE", "William's note on this fax command is read first - a note that changes the number, the payer or the pages holds the "
                        "fax and is answered in the board's command queue (or on the visit's card)"); continue
        if carriers and k not in carriers:                  # 12/11/2026: no number can be saved for a payer carriers.json does not know
            res("UNKNOWN-PAYER", "payer code %s is not in practices/ehpa/carriers.json, so no appeals fax number can be saved for it - the run "
                                 "adds it there (AdvancedMD's carrier id, the code and the payer's name) and the next run goes on" % k); continue
        lv, info = find_letter(vid, k, carriers, then)
        if lv != "OK": res(lv, info); continue
        path, data = info
        nv, num = number_for(numbers, k, then)
        if nv != "OK": res(nv, num); continue
        sha = _sha(data); to4 = rc.last4(num); at = _parse(c.get("at"))
        hits = [(x, a) for x, a in idx.get((sha, k, to4), []) if x["cmd"] != cid]
        live = [(x, a) for x, a in hits if a["state"] in ("sending", "queued", "unknown")]
        done = [(x, a) for x, a in hits if a["state"] == "faxed"]
        ended = [(x, a) for x, a in hits if a["state"] in ("refused", "failed", "not-sent", "gone", "unclear")
                 and (at is None or (_parse(a.get("ended")) or at) > at)]
        if live:
            x, a = live[-1]
            res("HELD-EARLIER", "an earlier fax of this same letter to %s (command %s, handed over %s) is still being settled - not sent twice; "
                                "this command is looked at again on the next run" % (to4, x["cmd"], _eday(a["at"]))); continue
        if done:
            x, a = done[-1]
            res("ALREADY", "this signed letter was already faxed to %s appeals fax %s on %s%s (RingCentral message %s) - not sent again"
                           % (base["payer"], to4, a.get("day"), (" for visit %s" % x["visit"]) if x["visit"] != vid else "", a.get("mid"))); continue
        if ended:
            x, a = ended[-1]
            res("PRESSED-BEFORE", "this command was made before the earlier fax of this letter (command %s) ended '%s' - not sent, because a "
                                  "fax that did not go is never sent again by itself. %s" % (x["cmd"], a["state"], AGAIN)); continue
        res("READY", "ready: visit %s to %s appeals fax %s" % (vid, base["payer"], to4), data=data, sha=sha, fax=num, to=to4, pages=pdf_pages(data))
    return out


def outbound(client, since):
    """RingCentral's sent faxes of this extension since a time (deleted ones too) -> [{mid, created, to (numbers), to4}]"""
    out = []
    for r in client.pages(LIST_PATH, {"messageType": "Fax", "direction": "Outbound", "availability": ["Alive", "Deleted"],
                                      "dateFrom": since.strftime("%Y-%m-%dT%H:%M:%S.000Z")}, "the sent faxes"):
        tos = [t.get("phoneNumber") for t in r.get("to") or [] if isinstance(t, dict) and t.get("phoneNumber")]
        out.append({"mid": str(r.get("id")), "created": _parse(r.get("creationTime")), "to": {rc.e164(t) for t in tos} - {None},
                    "to4": {rc.last4(t) for t in tos}})
    return out


def send_one(client, c, d, log):
    """the 'sending' line first, then the fax -> its outcome: queued, deferred, refused, unknown, network"""
    vid = d["vid"]
    cover = cover_pdf(cover_lines(c, d["payer"], d["fax"], d["pages"]))
    meta = {"to": [{"phoneNumber": d["fax"]}], "faxResolution": "High", "coverIndex": 0}
    ids = {"cmd": d["cid"], "att": log.run + "." + d["cid"][-12:]}
    log.add(dict(ids, ev="sending", visit=vid, carrier=d["key"], to=d["to"], sha256=d["sha"], pages=(d["pages"] + 1) if d["pages"] else None, cmd_at=d["cmd_at"]))
    try:
        st, ans = client.post_multipart(FAX_PATH, [("json", None, "application/json", json.dumps(meta).encode()),
                                                   ("attachment", "cover.pdf", "application/pdf", cover),
                                                   ("attachment", "appeal_%s.pdf" % vid, "application/pdf", d["data"])])
    except rc.RCError as e:
        if e.code != 3 or e.line.startswith("ringcentral: the network did not let the sign-in through"):
            log.add(dict(ids, ev="deferred")); return "deferred"                 # the sign-in failed before anything was sent
        log.add(dict(ids, ev="unknown", detail="the network broke during the send")); return "network"
    mid = ans.get("id")
    if st in (200, 201) and mid is not None:
        log.add(dict(ids, ev="queued", mid=str(mid), rc=rc._safe(ans.get("messageStatus"), 30)))
        folder = os.path.join(rc.workspace(), "outbox", "appeals", vid); os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "fax_cover_%s.pdf" % rc._safe(mid, 30)), "wb") as f: f.write(cover)
        return "queued"
    if st == 429: log.add(dict(ids, ev="deferred")); return "deferred"
    if 400 <= st < 500 and st != 408:
        log.add(dict(ids, ev="refused", http=st, code=rc._safe(ans.get("errorCode"), 40))); return "refused"
    log.add(dict(ids, ev="unknown", detail="HTTP %s%s" % (st, ", no message id" if st in (200, 201) else ""))); return "unknown"


# ---------------------------------------------------------------- after the send: settle, proof, follow-up
def _ext(ctype, data):
    t = str(ctype or "").lower()
    if "pdf" in t or data[:4] == b"%PDF": return ".pdf"
    if "tif" in t or data[:4] in (b"II*\x00", b"MM\x00*"): return ".tif"
    return ".bin"


def proof_files(vid, mid):
    """the proof of one fax in outbox/appeals/<visit>/: exactly the files this helper writes for that message - fax_confirmation_<mid>.json,
    fax_cover_<mid>.pdf, fax_sent_<mid>_<n>.<pdf|tif|bin> (12/11/2026: the PROOF line names them, so no other file's name can be listed)"""
    m = re.escape(rc._safe(mid, 30))
    own = re.compile(r"^fax_(?:confirmation_%s\.json|cover_%s\.pdf|sent_%s_\d+\.(?:pdf|tif|bin))$" % (m, m, m))
    return sorted(p for p in glob.glob(os.path.join(rc.workspace(), "outbox", "appeals", vid, "fax_*")) if own.match(os.path.basename(p)))


def proof_whole(vid, mid):
    """is the whole proof of that fax here: RingCentral's record (fax_confirmation_<mid>.json) and a page file for every rendered document
    that record lists, at least one (12/11/2026, the review: a page download that failed left the record alone, and the PROOF line still
    printed proof-saved - the proof was marked 'in Drive' without the pages sent, and no check fetched them again)"""
    fs = [os.path.basename(f) for f in proof_files(vid, mid)]
    conf = next((f for f in fs if f.startswith("fax_confirmation_")), None)
    sent = [f for f in fs if f.startswith("fax_sent_")]
    if not (conf and sent): return False
    try: j = json.load(open(os.path.join(rc.workspace(), "outbox", "appeals", vid, conf)))
    except (OSError, ValueError): return False
    if not isinstance(j, dict): return False
    docs = [x for x in (j.get("attachments") or []) if isinstance(x, dict) and x.get("uri") and str(x.get("type") or "RenderedDocument") == "RenderedDocument"]
    return len(sent) >= max(len(docs), 1)


def save_proof(client, vid, mid, j, lines):
    """RingCentral's record of the fax and every rendered page file (PDF or TIFF) -> outbox/appeals/<visit>/"""
    folder = os.path.join(rc.workspace(), "outbox", "appeals", vid); os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "fax_confirmation_%s.json" % rc._safe(mid, 30)), "w") as f: json.dump(j, f, indent=1, sort_keys=True)
    got = missed = 0
    for a in j.get("attachments") or []:
        if not (isinstance(a, dict) and a.get("uri")) or str(a.get("type") or "RenderedDocument") != "RenderedDocument": continue
        try: st, ct, data = client.download(a["uri"])
        except rc.RCError: st, data = 0, b""
        if st == 200 and data:
            got += 1
            with open(os.path.join(folder, "fax_sent_%s_%d%s" % (rc._safe(mid, 30), got, _ext(a.get("contentType") or ct, data))), "wb") as f: f.write(data)
        else: missed += 1
    if missed: lines.append("PROOF visit %s message %s: %d page file(s) could not be downloaded - the next run tries again" % (vid, mid, missed))
    return got, missed


def ensure_followups(S):
    """every fax that went through has its 30-day follow-up in work_queue_appeals.json: a day already there that is older than the fax
    day (an earlier appeal round, 12/11/2026) is moved to the fax day; a same-day or newer day is kept as it is"""
    p = os.path.join(rc.workspace(), "registers", "work_queue_appeals.json")
    j = _load(p, {}); j = j if isinstance(j, dict) else {}; changed = 0
    j.setdefault("about", "Appeals William marked 'sent' on their board cards (visit ids and dates only) - each starts a 30-day follow-up (work_queue.py, William 11/26/2026)")
    if not isinstance(j.get("sent"), dict): j["sent"] = {}
    for s in S.values():
        a = s.get("attempt")
        if not (a and a["state"] == "faxed" and s["visit"] and a.get("day")): continue
        old = j["sent"].get(s["visit"])
        had = _day(old.get("sent") if isinstance(old, dict) else old)
        if had and had >= a["day"]: continue
        j["sent"][s["visit"]] = {"sent": a["day"], "by": "appeal_fax.py - faxed through RingCentral (William 12/10/2026)"}; changed += 1
    if changed: _save(p, j)
    return changed


def settle(client, log, S, lines, counts):
    """every try not settled yet: an unknown one is looked for in RingCentral's sent faxes; a handed-over one is read; one row's error
    never stops the others (each line is on disk the moment it is known)"""
    def bump(k): counts[k] = counts.get(k, 0) + 1
    known = known_mids(S)
    lost = [(s, a) for s in S.values() for a in [s.get("attempt")] if a and a["state"] in LOST and not a.get("mid")]
    if lost:
        t0s = [_parse(a["at"]) for _, a in lost if _parse(a["at"])]
        try: outs = outbound(client, min(t0s) - datetime.timedelta(minutes=2)) if t0s else []
        except rc.RCError as e:
            outs = None
            for s, a in lost:
                log.add({"ev": "check-error", "cmd": s["cmd"], "att": a["att"], "detail": "sent faxes unreadable (HTTP %s %s)" % (e.status, e.err)}); bump("unreadable")
        for s, a in (lost if outs is not None else []):
            t0 = _parse(a["at"]) or NOW()
            if a["state"] == "sending" and NOW() - t0 < SETTLE: continue          # another run may be sending it right now
            c = [m for m in outs if m["mid"] not in known and a.get("to") in m["to4"] and m["created"]
                 and t0 - datetime.timedelta(minutes=2) <= m["created"] <= t0 + SETTLE]
            if len(c) == 1:
                log.add({"ev": "adopted", "cmd": s["cmd"], "att": a["att"], "mid": c[0]["mid"]}); known.add(c[0]["mid"])
                a.update(state="queued", mid=c[0]["mid"]); bump("found")
                lines.append("FOUND visit %s: the try whose answer was lost is RingCentral message %s" % (s["visit"], c[0]["mid"]))
            elif len(c) > 1:
                if a["state"] != "unclear": log.add({"ev": "unclear", "cmd": s["cmd"], "att": a["att"], "detail": "%d faxes" % len(c)})
                bump("unclear")
            elif NOW() - t0 >= SETTLE:
                log.add({"ev": "not-sent", "cmd": s["cmd"], "att": a["att"], "detail": "no fax to %s in RingCentral's sent faxes within 15 minutes of the try" % a.get("to")})
                bump("not sent")
    for s in sorted(S.values(), key=lambda x: x["cmd"]):
        a = s.get("attempt")
        if not (a and a["state"] == "queued" and a.get("mid")): continue
        try: j = client.get_json(MSG_PATH % rc._safe(a["mid"], 30), what="the fax's status")
        except rc.RCError as e:
            if e.status == 404: log.add({"ev": "gone", "cmd": s["cmd"], "att": a["att"], "mid": a["mid"]}); bump("gone")
            else:
                log.add({"ev": "check-error", "cmd": s["cmd"], "att": a["att"], "mid": a["mid"], "detail": ("HTTP %s %s" % (e.status, e.err)) if e.status else "network"})
                bump("unreadable")
            lines.append("visit %s message %s: %s" % (s["visit"], a["mid"], e.line)); continue
        status = rc._safe(j.get("messageStatus"), 30)
        if status in SUCCESS:
            created = _parse(j.get("creationTime")); day = _eday(created) or local_day(NOW()).isoformat()
            due = (datetime.date.fromisoformat(day) + datetime.timedelta(days=WAIT_DAYS)).isoformat()
            pages = j.get("faxPageCount") if isinstance(j.get("faxPageCount"), int) else None
            log.add({"ev": "faxed", "cmd": s["cmd"], "att": a["att"], "mid": a["mid"], "rc": status, "day": day, "due": due, "pages": pages,
                     "created": _iso(created) if created else None, "modified": rc._safe(j.get("lastModifiedTime"), 30)})
            got, _ = save_proof(client, s["visit"], a["mid"], j, lines); bump("faxed")
            lines.append("FAXED visit %s: RingCentral message %s %s on %s, %d page file(s) saved" % (s["visit"], a["mid"], status, day, got))
        elif status in FAILED:
            errs = " ".join(sorted({rc._safe(t.get("faxErrorCode"), 40) for t in j.get("to") or [] if isinstance(t, dict) and t.get("faxErrorCode")}))
            log.add({"ev": "failed", "cmd": s["cmd"], "att": a["att"], "mid": a["mid"], "rc": status, "errors": errs}); bump("failed")
            lines.append("FAILED visit %s: RingCentral message %s %s %s" % (s["visit"], a["mid"], status, errs))
        else:
            lines.append("still sending: visit %s RingCentral message %s status %s" % (s["visit"], a["mid"], status or "?"))
    for s in fold(log.events).values():                       # the proof of a fax that went through, until it is in Drive
        a = s.get("attempt")
        if not (a and a["state"] == "faxed" and a.get("proof") != "drive" and a.get("mid")) or proof_whole(s["visit"], a["mid"]): continue
        if (NOW() - (_parse(a.get("created")) or _parse(a["at"]) or NOW())).days >= KEEP_DAYS: continue
        try: save_proof(client, s["visit"], a["mid"], client.get_json(MSG_PATH % rc._safe(a["mid"], 30), what="the fax's record"), lines)
        except rc.RCError as e: lines.append("PROOF visit %s message %s: not downloaded again (%s)" % (s["visit"], a["mid"], e.line))


def needs_rc(S):
    """does any try still need RingCentral: an answer lost, a fax not settled, or the proof of a fax not in Drive and not here"""
    for s in S.values():
        a = s.get("attempt")
        if not a: continue
        if a["state"] in LOST and not a.get("mid"): return True
        if a["state"] == "queued" and a.get("mid"): return True
        if a["state"] == "faxed" and a.get("proof") != "drive" and (NOW() - (_parse(a.get("created")) or _parse(a["at"]) or NOW())).days < KEEP_DAYS:
            if not proof_whole(s["visit"], a["mid"]): return True
    return False


def proof_lines(S):
    out = []
    for s in S.values():
        a = s.get("attempt")
        if not (a and a["state"] == "faxed" and a.get("proof") != "drive"): continue
        fs = proof_files(s["visit"], a["mid"]); size = sum(os.path.getsize(f) for f in fs)
        if not fs: continue
        if not proof_whole(s["visit"], a["mid"]):           # 12/11/2026 (the review): no copy, no proof-saved while a page file is missing
            out.append("PROOF visit %s message %s: the pages sent are not all here yet - nothing to copy and no proof-saved this run; %s"
                       % (s["visit"], a["mid"], "the next check downloads them again" if (NOW() - (_parse(a.get("created")) or _parse(a["at"])
                          or NOW())).days < KEEP_DAYS else "RingCentral no longer keeps them (the board says so)"))
        else:                                               # 12/11/2026: the line names its files (the letter's own name is never among them)
            out.append("PROOF visit %s message %s: %d file(s), %d bytes in outbox/appeals/%s/ (%s) - copy them to Drive 'appeals' / %s, then: "
                       "appeal_fax.py proof-saved %s --files %d --bytes %d" % (s["visit"], a["mid"], len(fs), size, s["visit"],
                                                                              ", ".join(os.path.basename(f) for f in fs), s["visit"], a["mid"], len(fs), size))
    return out


def _updates_file(sub, ops):
    if not ops: return None
    d = os.path.join(rc.workspace(), "outbox", "appeals"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "appeal_fax_updates_%s_%s_%s.json" % (sub, NOW().strftime("%Y%m%dT%H%M%SZ"), os.urandom(3).hex()))
    with open(p, "x") as f:
        json.dump({"schema": "wd-board-updates/1", "source": "appeal_fax.py %s" % sub, "created": _iso(), "ops": ops}, f, indent=1, sort_keys=True)
    return p


ROWS = ("documents", "results", "records", "docs")
OPS = ("upsert", "create", "set", "merge", "update")       # 12/11/2026, the third look: an op row of the commands collection is read as its doc


def _isdoc(x):
    """one of the board's docs: an id and a dict 'data' (the db tools' wrapper) or a 'command' - never an op row"""
    return isinstance(x, dict) and "op" not in x and bool(x.get("id")) and (isinstance(x.get("data"), dict) or "command" in x)


def _doc(x):
    """one row of the commands file -> the board's doc it is, or None when it is none: a doc ({"id", "data", ...} unwrapped), or an op row
    {"op": upsert|create|set|merge|update, "id", "set": {...}} of the commands collection (or of none named) read as its set plus its id
    (12/11/2026, the third look: 10b's FAX IT op next to a board doc was dropped unseen); another collection's op, or one without a dict
    set, is no doc"""
    if isinstance(x, dict) and "op" in x:
        if not (x["op"] in OPS and x.get("collection") in (None, "commands") and isinstance(x.get("set"), dict) and x.get("id")): return None
        x = dict(x["set"], id=x["id"])
    if not _isdoc(x): return None
    if isinstance(x.get("data"), dict): return dict(x["data"], id=x["data"].get("id") or x["id"])
    return x


def _issum(x):
    """the db tools' summary line {"notice", "count", "nextCursor"} (12/11/2026): no id, none of command / data / set / op, and a notice,
    a count or a nextCursor"""
    return (isinstance(x, dict) and not x.get("id") and not any(k in x for k in ("command", "data", "set", "op"))
            and any(k in x for k in ("notice", "count", "nextCursor")))


def _commands(path):
    """the board's docs in the commands file -> [doc]; None when the file is missing, unreadable or not the board's docs (12/11/2026: it
    was [] before, so a queued fax silently got no answer). Read as a JSON list; a dict whose rows are under documents / results / records
    / docs (the artifact db tool's {"docs": [...]}), or a dict that is itself a doc; or one JSON object per line. {"id", "data", ...} and an
    op row of the commands collection are unwrapped (_doc). EVERY other row must be a doc (the review's third look, 12/11/2026: one bare
    id, doc without its id, other collection's op or other line fails the whole file, good docs beside it or not - they were skipped);
    a line that is not a JSON object fails it too. An empty list is valid: no command. The db tools' summary line (the second look)
    counts what they returned: alone with count 0 it is no command; a nextCursor (another page not in the file) or a count above the docs
    the file holds fails the file, and so does a doc the tool did not show (tooLarge - its data is not there)."""
    try:
        with open(path, encoding="utf-8-sig") as f: text = f.read()
    except (OSError, UnicodeError, TypeError, ValueError): return None
    try: j = json.loads(text)
    except ValueError:
        j = []
        for line in text.splitlines():
            if not line.strip(): continue
            try: x = json.loads(line)
            except ValueError: return None
            if not isinstance(x, dict): return None
            j.append(x)                                                         # a doc, a summary or a tooLarge marker - checked below
        if not j: return None
    sums = []
    if isinstance(j, dict):
        lists = [j[k] for k in ROWS if isinstance(j.get(k), list)]
        if sum(1 for x in lists if x) > 1: return None                          # rows under two keys: one list would be dropped unseen
        if lists: sums, j = [j], next((x for x in lists if x), lists[0])          # the dict may carry the count and nextCursor itself
        elif _doc(j) or _issum(j): j = [j]
        else: return None
    if not isinstance(j, list): return None
    sums += [x for x in j if _issum(x)]; j = [x for x in j if not _issum(x)]
    if any(isinstance(x, dict) and x.get("tooLarge") for x in j): return None   # a doc the tool did not show: it is not all here
    rows = [_doc(x) for x in j]
    if any(r is None for r in rows): return None                                # a row that is no doc: never skipped unseen
    if any(s.get("nextCursor") for s in sums) or sum(s["count"] for s in sums if type(s.get("count")) is int) > len(rows):
        return None                                                             # the summary says the file lacks some of the docs
    return rows


def _sign_in(http, sleep, clock, numbers, numbers_path):
    client = rc.Client(http=http, sleep=sleep, clock=clock).sign_in()
    if not numbers.get("faxing_since"):
        numbers["faxing_since"] = _iso(); _save(numbers_path, numbers)
    return client


SAID_LEEWAY = datetime.timedelta(minutes=5)   # cancel's --said may be this far past the run's clock (a device clock that runs ahead), no more


def _zoned(s):
    """an ISO time WITH its zone ('Z' or an offset) -> an aware datetime; None otherwise - a time without its zone could be read on either
    clock, 5 hours apart (12/11/2026, for cancel's --said)"""
    s = str(s or "").strip()
    return _parse(s) if re.search(r"(?:Z|[+-]\d{2}:?\d{2})$", s) else None


def _handed(S, vid, cid, since):
    """the visit's OTHER fax commands whose fax was handed to RingCentral and may have gone - read from the record, so one the board no
    longer lists as queued counts too: a try not settled yet (sending, queued, unknown, unclear), or one faxed or gone that was handed over
    on or after 'since' (the review's third look, 12/11/2026: never an earlier appeal round's, settled weeks ago; with no 'since', unsettled
    tries only); a refused, failed or not-sent try never -> [(handed over at, command id)]"""
    out = []
    for x, s in S.items():
        a = s.get("attempt")
        if not (vid and a and x != cid and s.get("visit") == vid): continue
        t = _parse(a["at"])
        if a["state"] in ("sending", "queued", "unknown", "unclear") or (a["state"] in ("faxed", "gone") and since and t and t >= since):
            out.append((str(a["at"]), x))
    return out


def cancel(cid, docs, ok, said, log):
    """William takes a visit's fax back (12/11/2026). His word is about the VISIT's fax as of the time he gave it (the review's third
    look: --said - measured from the command named, a press made before his word could still be faxed in the same step); the id only
    picks the visit. Every fax command of his for that visit in the commands file that is still open - queued there, not ended and never
    handed to RingCentral in the record (a try RingCentral was too busy to take is no try) - made at or before his word, the one named
    included, is closed CANCELLED, one record line each; so is one whose time cannot be read, to be safe. One made after his word stays
    queued. The word itself is recorded every time it is applied (a 'word' line: plan closes a command made before it that reaches a later
    commands file). One RESULT line names each part, so the run tells William the truth: what was taken back, what stays queued, a fax of
    the visit already handed to RingCentral (_handed; the named one too - too late to take back) and a named command that had already
    ended. Exit 0 once the word is applied; exit 2 only for a refusal as written. Writes the record only - no --live."""
    if not OK_RE.match(ok):
        print("RESULT appeal_fax cancel: exit=2; --ok must say where William's word came from: 'board <cmd id>' or 'chat <YYYY-MM-DD>' - "
              "nothing taken back"); return 2
    w = _zoned(said)
    if w is None or w > NOW() + SAID_LEEWAY:              # 12/11/2026: no word dated past the run's clock (5 minutes' leeway)
        print("RESULT appeal_fax cancel: exit=2; --said must be when William gave his word (the 'at' of his board note, or when he wrote the "
              "card note or the chat message) as an ISO time with its zone, e.g. 2026-12-11T15:30:00Z%s - nothing taken back"
              % ("" if w is None else "; %s has not come yet" % _iso(w.astimezone(datetime.timezone.utc)))); return 2
    c = next((x for x in docs if isinstance(x, dict) and str(x.get("id") or "") == cid and str(x.get("command")) == "fax"), None)
    if not c: print("RESULT appeal_fax cancel: exit=2; %s is not a fax command in the commands file - nothing taken back" % cid); return 2
    S = fold(log.events); vid, k = _digits(c.get("visitid")), _key(c.get("carrier"))
    when = _iso(w.astimezone(datetime.timezone.utc))
    looked, seen = [], set()                # the one named, and the visit's other fax commands of William's in the file - each id once
    for x in docs:
        xid = str(x.get("id") or "") if isinstance(x, dict) else ""
        if xid and xid not in seen and str(x.get("command")) == "fax" and (xid == cid or (vid and str(x.get("by") or "") == "William"
                                                                                         and _digits(x.get("visitid")) == vid)):
            seen.add(xid); looked.append(x)
    back, after, handed, ended = [], [], [], []
    for x in looked:
        xid = str(x["id"]); xs = S.get(xid) or {}; a = xs.get("attempt")
        if xs.get("closed"):
            if xid == cid: ended.append("%s (%s)" % (xid, xs["closed"].get("verdict") or "closed"))
        elif xs.get("tried"):                                # the visit's other tries are named by _handed, from the record
            if xid == cid and a["state"] in ("refused", "failed", "not-sent"): ended.append("%s (its fax did not go through)" % xid)
            elif xid == cid: handed.append((str(a["at"]), xid))
        elif str(x.get("status") or "queued") != "queued":
            if xid == cid: ended.append("%s (status %s on the board)" % (xid, re.sub(r"[^A-Za-z-]", "", str(x.get("status")))[:20] or "?"))
        else:
            t = _parse(x.get("at"))
            (after if t and t > w else back).append(x)
    ts = [t for t in [_parse(x.get("at")) for x in [c] + back + after] if t]
    handed = sorted(handed + _handed(S, vid, cid, min(ts) if ts else None))
    log.add({"ev": "word", "cmd": cid, "visit": vid, "carrier": k, "cmd_at": str(c.get("at") or ""), "said": when, "ok": ok})
    for x in back:
        log.add({"ev": "closed", "cmd": str(x["id"]), "visit": vid, "carrier": _key(x.get("carrier")), "cmd_at": str(x.get("at") or ""),
                 "verdict": "CANCELLED", "line": _word_line(vid, when, ok, _parse(x.get("at")) is not None)})
    parts = ["taken back - " + ", ".join(str(x["id"]) for x in back) if back else
             "nothing made before his word to take back" if after else "nothing open to take back"]
    if after: parts.append("stays queued, made after his word - " + ", ".join(str(x["id"]) for x in after))
    if handed: parts.append("already handed to RingCentral - %s (too late to take back)" % ", ".join("%s on %s" % (x, _eday(at) or "?") for at, x in handed))
    if ended: parts.append("had already ended - " + ", ".join(ended))
    print("RESULT appeal_fax cancel: exit=0; William's word (%s, %s) for visit %s: %s%s" % (ok, when, vid or "-", "; ".join(parts), (
          "; the next check gives the board %s" % ("its 'done' line" if len(back) == 1 else "their 'done' lines")) if back else ""))
    return 0


WAIT_RC = {3: "the network did not let this run reach RingCentral", 4: "this run has no RingCentral key in its environment",
           5: "RingCentral refused this run's sign-in", 6: "RingCentral's list of sent faxes could not be read (it is read first so nothing is faxed twice)",
           "unknown": "RingCentral lost its answer to an earlier fax of this run, so this run sent no more"}


def main(argv, http=None, sleep=None, clock=None):
    ap = argparse.ArgumentParser(prog="appeal_fax.py")
    ap.add_argument("cmd", choices=["numbers", "plan", "run", "cancel", "check", "ack", "proof-saved"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--commands"); ap.add_argument("--live", action="store_true")
    ap.add_argument("--notes-read", nargs="?", const="", default="")          # 12/11/2026: bare = none read; ids split by commas and/or spaces
    ap.add_argument("--source", default=""); ap.add_argument("--fax", default=None); ap.add_argument("--ok", default="")
    ap.add_argument("--said", default="")                                     # 12/11/2026: cancel - when William gave his word (ISO, with its zone)
    ap.add_argument("--numbers", default=NUMBERS); ap.add_argument("--carriers", default=None)
    ap.add_argument("--files", type=int, default=None); ap.add_argument("--bytes", type=int, default=None)
    try: a = ap.parse_args(argv)
    except SystemExit: return 2
    numbers = load_numbers(a.numbers); carriers = load_carriers(a.carriers)
    if a.cmd == "numbers":
        sub = (a.rest or ["list"])[0]
        if sub == "list":
            for k, p in sorted(numbers["payers"].items()):
                other = [c for c in p["candidates"] if c["fax"] != p.get("fax")]
                print("%-8s %-30s %-9s %s%s" % (k, (p.get("payer") or "")[:30], p.get("status"), p.get("fax") or "-",
                                                ("  candidates: " + ", ".join("%s (%s)" % (c["fax"], c["source"]) for c in other)) if other else ""))
            print("RESULT appeal_fax numbers: %d payer(s), %d confirmed%s" % (len(numbers["payers"]), sum(1 for p in numbers["payers"].values() if p.get("status") == "confirmed"),
                                                                            ("; faxing since %s" % numbers["faxing_since"]) if numbers.get("faxing_since") else ""))
            return 0
        if sub == "propose" and len(a.rest) == 3: ok, changed, line = propose(numbers, carriers, a.rest[1], a.rest[2], a.source)
        elif sub == "confirm" and len(a.rest) == 2: ok, changed, line = confirm(numbers, a.rest[1], a.fax, a.ok)
        else:
            print("usage: appeal_fax.py numbers list | propose <carrier> <fax> --source '<kind> <date or host>' | confirm <carrier> --fax <number> --ok 'board <cmd id>'|'chat <date>'")
            return 2
        if ok and changed: _save(a.numbers, numbers)
        print(line); return 0 if ok else 2
    log = Log(log_path(a.numbers))
    if a.cmd == "ack":
        j = _load(a.rest[0], None) if a.rest else None
        if not isinstance(j, dict) or j.get("schema") != "wd-board-updates/1" or not str(j.get("source") or "").startswith("appeal_fax.py"):
            print("usage: appeal_fax.py ack <an appeal_fax_updates_... .json file check wrote>"); return 2
        n = 0
        for op in j.get("ops") or []:
            if isinstance(op, dict) and op.get("id") and op.get("v"): log.add({"ev": "reported", "cmd": str(op["id"]), "v": str(op["v"])}); n += 1
        print("RESULT appeal_fax ack: %d line(s) recorded as in the board's inbox" % n); return 0
    if a.cmd == "proof-saved":
        S = fold(log.events)
        mid = a.rest[0] if a.rest else ""
        hit = next(((s, at) for s in S.values() for at in [s.get("attempt")] if at and at.get("mid") == mid and at["state"] == "faxed"), None)
        if not hit or a.files is None or a.bytes is None:
            print("usage: appeal_fax.py proof-saved <message id of a fax that went through> --files N --bytes B"); return 2
        s, at = hit; fs = proof_files(s["visit"], mid); here = sum(os.path.getsize(f) for f in fs)
        if fs and not proof_whole(s["visit"], mid):         # 12/11/2026 (the review): the pages sent must be here too
            print("appeal_fax proof-saved: REFUSED - the pages sent of message %s are not all here yet (%d file(s)); the next check downloads them "
                  "again - nothing recorded" % (mid, len(fs))); return 2
        if not fs or (len(fs), here) != (a.files, a.bytes):
            print("appeal_fax proof-saved: REFUSED - the Drive copy (%d file(s), %d bytes) does not match the proof here (%d file(s), %d bytes); "
                  "copy every file again" % (a.files, a.bytes, len(fs), here)); return 2
        log.add({"ev": "proof-drive", "cmd": s["cmd"], "att": at["att"], "mid": mid, "bytes": here})
        print("RESULT appeal_fax proof-saved: visit %s message %s - %d file(s), %d bytes in Drive" % (s["visit"], mid, len(fs), here)); return 0
    if a.cmd == "check":
        code = 0; lines = []; counts = {}
        if a.live:
            need = needs_rc(fold(log.events))
            if need or not numbers.get("faxing_since"):            # nothing to settle: one sign-in only until the key is known to work
                try:
                    client = _sign_in(http, sleep, clock, numbers, a.numbers)
                    if need: settle(client, log, fold(log.events), lines, counts)
                except rc.RCError as e:
                    lines.append(e.line)
                    if need or e.code != 4: code = e.code              # no key and nothing waiting on RingCentral: not an error yet
        S = fold(log.events)
        if a.live: ensure_followups(S); lines += proof_lines(S)
        else: lines += ["would read visit %s RingCentral message %s" % (s["visit"], s["attempt"]["mid"]) for s in S.values()
                        if s.get("attempt") and s["attempt"]["state"] == "queued" and s["attempt"].get("mid")]
        ops = board_ops(S, carriers)
        p = _updates_file("check", ops) if a.live else None
        for l in lines: print(l)
        print("RESULT appeal_fax check: exit=%d; %s; %d line(s) for the board%s%s" % (code, ", ".join("%s %d" % kv for kv in sorted(counts.items())) or "nothing settled",
              len(ops), (" -> %s (put its ops in this run's denials_updates file, then: appeal_fax.py ack %s)" % (p, p)) if p else "",
              "" if a.live else " [dry - nothing read, nothing written]"))
        return code
    if (a.cmd == "cancel" and len(a.rest) != 1) or not a.commands:
        print("usage: appeal_fax.py %s --commands <queued commands file>%s" % (
            "cancel <cmd id>" if a.cmd == "cancel" else a.cmd,
            " --ok 'board <cmd id>'|'chat <YYYY-MM-DD>' --said <ISO time of William's word>" if a.cmd == "cancel" else "")); return 2
    if a.cmd != "cancel" and a.rest:                     # 12/11/2026: an unquoted second --notes-read id would be dropped here unseen
        print("usage: appeal_fax.py %s --commands <queued commands file> [--notes-read <cmd id,...>]%s - '%s' is not one of its words (several "
              "--notes-read ids go in one word, split by commas, or quoted with spaces)" % (a.cmd, " [--live]" if a.cmd == "run" else "", a.rest[0])); return 2
    docs = _commands(a.commands)
    if docs is None: print(BAD_FILE % (a.cmd, a.commands)); return 2              # 12/11/2026: never read as "no command"
    if a.cmd == "cancel": return cancel(a.rest[0], docs, str(a.ok or "").strip(), str(a.said or "").strip(), log)
    live = a.cmd == "run" and a.live
    S = fold(log.events)
    rows = plan(docs, numbers, carriers, S, {x for x in re.split(r"[\s,]+", a.notes_read or "") if x}, sent=william_sent(a.numbers))
    ready = [r for r in rows if r[1] == "READY"]
    code = 0; client = outs = None; blocked = None; counts = {}; claimed = {}
    if live and ready:
        try:
            client = _sign_in(http, sleep, clock, numbers, a.numbers)
            ats = [_parse(d["cmd_at"]) for _, _, d in ready]
            since = min([t - datetime.timedelta(minutes=10) for t in ats if t] + ([NOW() - datetime.timedelta(days=3)] if None in ats else []))
            outs = outbound(client, max(since, NOW() - datetime.timedelta(days=KEEP_DAYS)))
        except rc.RCError as e: code, blocked = e.code, e.code
    known = known_mids(S)
    lost = [(a.get("to"), _parse(a["at"])) for s in S.values() for a in s["attempts"] if a["state"] in LOST and not a.get("mid") and _parse(a["at"])]
    def explained(m):                     # a sent fax that a try of this record accounts for (its message id, or a try whose answer was lost)
        return m["mid"] in known or any(to in m["to4"] and m["created"] and t0 - datetime.timedelta(minutes=2) <= m["created"] <= t0 + SETTLE
                                        for to, t0 in lost)
    for c, verdict, d in rows:
        if verdict == "READY" and live:
            key3 = (d["sha"], d["key"], d["to"])
            if blocked:
                verdict, d = "WAIT-RC", dict(d, line="ready to fax (visit %s to %s appeals fax %s), but %s - it goes out on the first run that can; "
                                                      "if the appeal deadline is near, send it yourself and say 'sent' on its card or in chat - that "
                                                      "takes this fax off the queue" % (d["vid"], d["payer"], d["to"], WAIT_RC.get(blocked, "RingCentral answered an error")))
            elif key3 in claimed and claimed[key3][1] == "deferred":
                verdict, d = "BUSY", dict(d, line="waits for command %s, a fax of this same letter that RingCentral was too busy to take - it goes out on "
                                                   "the next run" % claimed[key3][0])
            elif key3 in claimed:
                verdict, d = "DUPLICATE", dict(d, line="duplicate of command %s - this letter was handed to RingCentral once in this run - not sent again" % claimed[key3][0])
            else:
                at = _parse(d["cmd_at"])
                un = [m for m in outs if d["fax"] in m["to"] and not explained(m) and (at is None or (m["created"] and m["created"] >= at - datetime.timedelta(minutes=10)))]
                if un:
                    newest = max((m["created"] for m in un if m["created"]), default=None)
                    verdict, d = "HELD-UNEXPLAINED", dict(d, line="RingCentral already shows %d fax(es) to %s appeals fax %s sent since this command was made (newest %s) that no "
                                                                    "record here explains - NOT sent, so the appeal is never faxed twice. William: if that fax was this appeal, say "
                                                                    "'sent' on its card or in chat; otherwise press 'Fax the signed appeal' again (or send it by portal)"
                                                                    % (len(un), d["payer"], d["to"], _eday(newest) or "?"))
                else:
                    outcome = send_one(client, c, d, log)
                    claimed[key3] = (d["cid"], outcome)
                    counts[outcome] = counts.get(outcome, 0) + 1
                    if outcome == "deferred":
                        log.add({"ev": "waiting", "cmd": d["cid"], "visit": d["vid"], "carrier": d["key"], "cmd_at": d["cmd_at"], "verdict": "BUSY",
                                 "line": "RingCentral was busy (too many requests) or its sign-in lapsed - it goes out on the next run"})
                    print("%s visit %s: %s" % (outcome.upper(), d["vid"], derive(fold(log.events)[d["cid"]], carriers)[1]))
                    if outcome == "network": code = blocked = 3
                    elif outcome == "unknown": blocked = "unknown"          # RingCentral lost an answer: no more faxes in this run
                    continue
        counts[verdict] = counts.get(verdict, 0) + 1
        print("%s visit %s: %s" % (verdict, d["vid"] or "-", d["line"]))
        if not live or verdict in ("CLOSED", "ALREADY-TRIED"): continue
        s = fold(log.events).get(d["cid"]) or {}
        if verdict in CLOSES:
            log.add({"ev": "closed", "cmd": d["cid"], "visit": d["vid"], "carrier": d["key"], "cmd_at": d["cmd_at"], "verdict": verdict, "line": d["line"]})
        elif verdict in WAITS and (s.get("waiting") or {}).get("line") != d["line"]:
            log.add({"ev": "waiting", "cmd": d["cid"], "visit": d["vid"], "carrier": d["key"], "cmd_at": d["cmd_at"], "verdict": verdict, "line": d["line"]})
    print("RESULT appeal_fax %s: exit=%d; %d queued fax command(s) - %s%s" % (a.cmd, code, len(rows), ", ".join("%s %d" % kv for kv in sorted(counts.items())) or "none",
          "" if live else " [dry - nothing sent, nothing written]"))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
