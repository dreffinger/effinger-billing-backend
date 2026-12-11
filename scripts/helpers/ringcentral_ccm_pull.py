# PLAIN ENGLISH (everything on the practice's RingCentral account, kept for the CCM notes - William 12/10/2026: "collect all the data on
#   that account for ccm"; 11/12/2026: "find all supporting documentation and add it later as a dated addendum ... once we get records
#   dated back and access to those on ring central").
# Decides: nothing about a note or a charge. Copies the account's communication history out of RingCentral into Neon (the practice's
#   HIPAA store), each item once, for every extension that has a mailbox:
#   - faxes, received AND sent, with each fax's pages (PDF, or TIFF on an account set to TIFF);
#   - the whole call log, with every recording of a call (each leg of a transferred call can have its own) and RingCentral's AI notes of
#     each recording where the plan has them (RingSense);
#   - voicemail, with the audio and RingCentral's transcription;
#   - text messages (SMS / MMS, with any picture; the words of a text are in its record, so its 'Text' file is not fetched again).
#   Messages deleted in the RingCentral app but not yet erased are copied too (RingCentral's availability Alive and Deleted); a Purged one
#   is recorded without its files, which RingCentral has already erased.
#   Why it cannot wait: RingCentral does not keep these for good (sent faxes 30 days, the newest 200 faxes / 30 days on an account with
#   its HIPAA setting on, recordings about 90 days, the call log about 12 months). What is not copied out is lost.
# Where things go (rewritten 12/10/2026 after the review - nothing is kept in the throw-away container any more): straight into Neon
#   raw.documents.
#   - One document per item: source 'ccm', collection faxes / calls / voicemails / texts, doc_id = RingCentral's id. It holds RingCentral's
#     record, the fields the ccm.* views read (tools/db/ccm_schema.sql), the list of its files (name, SHA-256, size) and its copy state.
#   - Each file in pieces: source 'ccm_files', the same collection, doc_id '<file name>.<piece>' (base64 of 768 KB of the file a piece).
#     `get` writes an item's files back out of Neon.
#   An item counts as copied only when every piece of every file is in Neon with the SHA-256 that was sent: the helper reads Neon's own
#   SHA-256 of each piece back before it writes the item's document. A run that is stopped or killed loses nothing - what Neon does not
#   hold is fetched again by the next run.
# Copy states: complete; pending (something can still arrive - a voicemail's transcription up to 7 days, an outbound fax or text still
#   queued 3 days, AI notes not ready 48 hours, any item under an hour old; later runs look again); incomplete (a download failed - tried
#   again by later runs, counted 5 times at most; a 403 refusal is not counted); final (given up - what is missing is named in it).
# Where a run starts (in Neon, so every fresh container knows): ops.settings 'ringcentral_ccm_progress' holds the end of the last recent
#   pass and, per kind, the months already fully copied. Each run: (1) the recent days of every kind, from 2 days before the last recent
#   pass (3 days on the first run, 35 at most); (2) items still pending or incomplete, re-read by id; (3) the history, month by month back
#   to January 2023: first the call months RingCentral purges soonest (ended within about 100 days, oldest first - recordings go after
#   about 90), then the newest fax / voicemail / text months (35 days), then everything else newest first. A month is marked done only
#   once every item of it is complete or final in Neon (the current month never). --max-minutes (default 25) stops a run; the next goes on.
# Chart matching is not done here: the documents keep RingCentral's numbers, and a view can match them to charts (a number of ONE chart
#   only; a fax never by its number - a facility's fax line serves many patients).
# Never: changes anything in RingCentral (every request but the sign-in is a GET - no delete, no "mark as read"); prints a key, a token, a
#   telephone number or a name (counts and RingCentral ids only); writes anything into the repository or the workspace (its temporary
#   folder is emptied as each batch reaches Neon).
# Pace: RingCentral's rate headers are followed (ringcentral_api.py waits out a spent rate group and a 429); --pause adds a fixed wait.
# Needs: the three RINGCENTRAL_* environment values (ringcentral_api.py; the app needs ReadMessages, ReadCallLog, ReadCallRecording,
#   ReadAccounts, and the key's user must be allowed to read every mailbox and the company call log) and NEON_DATABASE_URL with
#   ops.settings hipaa_enabled = 'true'. The key is looked at first (12/11/2026 - until William's key exists every daily firing ends
#   here): with none, the run ends at once (exit 4), without a request and without asking Neon anything. With a key, Neon is checked
#   next, before the sign-in: when it cannot be reached or is not marked HIPAA-ready, nothing is downloaded (exit 8).
# Storage: recordings are most of it (roughly 1 MB for 4 minutes of call); --no-recordings copies calls without them (not fetched later).
# NOT YET RUN AGAINST THE LIVE ACCOUNT (12/10/2026): RingCentral API access is still waiting on their support (ringcentral_api.py).
#   Proven on a stand-in: tools/selftest/test_ringcentral_ccm_pull.py. The daily feed (feed_daily.txt C6) starts `fetch` on its first firing that
#   finds the key in the routine's environment; `list` (needs no Neon, downloads nothing) can be run by hand first for the counts.
# Usage (run it in the background with its own log - a run lasts up to --max-minutes):
#   python3 ringcentral_ccm_pull.py list  [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--kinds fax,call,voicemail,sms]   counts only (90 days by default)
#   python3 ringcentral_ccm_pull.py fetch [--kinds ..] [--max-minutes 25] [--no-recordings] [--no-ringsense] [--ringsense-retry] [--pause 0]
#   python3 ringcentral_ccm_pull.py get --kind fax --id <RingCentral id> --out <folder in the workspace>    an item's files, SHA-256 checked
# Every run ends with ONE line 'RESULT ringcentral_ccm <command>: exit=<code>; ...', also when it stops on an error - always the last line.
#   Before it, a fetch that signed in writes a start line 'ringcentral_ccm fetch: started <time> - the RESULT line comes at the end' and,
#   after each of its three passes, one line of counts so far (counts only), each straight to its log (12/11/2026: stdout to a file waits
#   in a buffer, so the daily feed's 'still running' quoted an empty log). A fetch that ends at or before the sign-in (no key, Neon
#   refused, the sign-in refused, a usage error) prints the RESULT line alone. So does any command line argparse cannot read
#   (--max-minutes abc, an option this helper does not take - 12/11/2026: it printed argparse's usage block and no RESULT line, so the
#   feed would have waited its 30 minutes): exit 2 with argparse's reason, not repeated when it could quote a number or a key typed by
#   mistake; with no command named it reads 'RESULT ringcentral_ccm: exit=2; ...'. --help prints the usage, then its RESULT line.
# Exit: 0 done (also when --max-minutes stopped it), 2 usage, 3 network closed, 4 no RingCentral key, 5 sign-in refused, 6 RingCentral
#   answered an error, 7 RingCentral refused (403) a mailbox, the call log, the extension list or a kind of file - what could be read was
#   copied and the refusal is named, 8 Neon (cannot be reached, not marked HIPAA-ready, or what was sent did not come back as sent).
import os, sys, re, json, time, base64, shutil, signal, hashlib, datetime, argparse, subprocess, tempfile, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ringcentral_api as rc
from ccm_notes import local_day

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
NEON_DB = os.path.join(REPO, "tools", "db", "neon_db.py")
EXT_PATH = "/restapi/v1.0/account/~/extension"
MSG_LIST = "/restapi/v1.0/account/~/extension/%s/message-store"
MSG_ONE = "/restapi/v1.0/account/~/extension/%s/message-store/%s"
CALL_LIST = "/restapi/v1.0/account/~/call-log"
CALL_ONE = "/restapi/v1.0/account/~/call-log/%s"
RINGSENSE_PATH = "/ai/ringsense/v1/public/accounts/~/domains/pbx/records/%s/insights"
KINDS = ("fax", "call", "voicemail", "sms")
COLL = {"fax": "faxes", "call": "calls", "voicemail": "voicemails", "sms": "texts"}
MSG_TYPE = {"fax": "Fax", "voicemail": "VoiceMail", "sms": "SMS"}
AVAILABILITY = ["Alive", "Deleted", "Purged"]
FIRST_MONTH = "2023-01"                  # the CCM history in Neon starts January 2023
NO_MAILBOX = frozenset(("ParkLocation", "IvrMenu", "PagingOnly", "ApplicationExtension", "Bot", "Site", "ProxyAdmin", "GroupCallPickup",
                        "Announcement", "DelegatedLinesGroup"))      # extension types with no message store: not asked
SOURCE, FILES = "ccm", "ccm_files"
PROGRESS_KEY = "ringcentral_ccm_progress"
CHUNK = 768 * 1024                       # bytes of a file in one Neon piece (about 1 MB once in base64)
MAX_TRIES = 5
SETTLE = datetime.timedelta(hours=1)
WAIT_TRANSCRIPT, WAIT_STATUS, WAIT_AI = datetime.timedelta(days=7), datetime.timedelta(days=3), datetime.timedelta(hours=48)
VM_WAIT = frozenset(("InProgress", "Unknown"))
FAX_WAIT = frozenset(("Queued", "SendingInProgress"))
SMS_WAIT = frozenset(("Queued", "SendingInProgress", "Sent"))   # 'Sent' can still become Delivered or DeliveryFailed
RINGSENSE_403_LIMIT = 3                  # RingSense answered 403 this many times in a row (across runs): not asked again until --ringsense-retry
REFUSE_AFTER = 3                         # one kind of file answered 403 this many times in a run: not asked for again in that run
RECENT_OVERLAP, RECENT_FIRST, RECENT_MAX = datetime.timedelta(days=2), datetime.timedelta(days=3), datetime.timedelta(days=35)
CALL_FIRST_DAYS, MSG_FIRST_DAYS = 100, 35
FLUSH_BYTES, FLUSH_ITEMS, FLUSH_SECONDS = 24 * 1024 * 1024, 150, 300
RETRY_LIMIT = 200                        # unfinished items re-read by id, per kind and run
ID_RE = re.compile(r"^[0-9A-Za-z_-]{1,80}$")
NAME_RE = re.compile(r"^[0-9A-Za-z_.-]{1,160}$")
CT_EXT = {"application/pdf": ".pdf", "image/tiff": ".tif", "image/tif": ".tif", "audio/mpeg": ".mp3", "audio/mp3": ".mp3", "audio/wav": ".wav",
          "audio/x-wav": ".wav", "audio/wave": ".wav", "audio/mp4": ".m4a", "audio/amr": ".amr", "audio/ogg": ".ogg", "text/plain": ".txt",
          "text/html": ".html", "text/vcard": ".vcf", "text/x-vcard": ".vcf", "image/jpeg": ".jpg", "image/png": ".png", "image/gif": ".gif",
          "image/bmp": ".bmp", "video/mp4": ".mp4", "video/3gpp": ".3gp", "application/json": ".json"}
MAGIC = ((b"%PDF", ".pdf"), (b"II*\x00", ".tif"), (b"MM\x00*", ".tif"), (b"\x89PNG", ".png"), (b"\xff\xd8\xff", ".jpg"), (b"GIF8", ".gif"),
         (b"ID3", ".mp3"))


class StoreError(Exception):
    """Neon did not do what was asked; .line is safe to print"""
    def __init__(self, line): super().__init__(line); self.line = line


class Interrupted(Exception):
    """the run was told to stop (SIGTERM): what is staged still goes to Neon"""


class UsageError(Exception):
    """argparse found the command line wrong; str() is argparse's own reason (main puts it in the RESULT line)"""


def NOW(): return datetime.datetime.now(datetime.timezone.utc)          # the self-test sets the clock here
def _iso(t): return t.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def _sha(b): return hashlib.sha256(b).hexdigest()
def _dumps(x): return json.dumps(x, separators=(",", ":"), sort_keys=True, default=str)   # = neon_db.py dumps(): body_sha256 is the SHA-256 of this
def _doc_sha(body): return _sha(_dumps(body).encode("utf-8"))
def _rid(x): return re.sub(r"[^0-9A-Za-z_-]", "", str(x if x is not None else ""))[:80]


def _int(x):
    try: return int(round(float(x)))
    except (TypeError, ValueError): return None


def _parse(ts):
    """RingCentral's ISO time ('Z', milliseconds or an offset) -> an aware datetime; None when it is not one"""
    s = str(ts or "").strip()
    if not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", s): return None
    s = re.sub(r"(\.\d+)", "", s.replace("Z", "+00:00"))
    try: t = datetime.datetime.fromisoformat(s)
    except ValueError: return None
    return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


def _norm(ts):
    t = _parse(ts)
    return _iso(t) if t else None


def _emonth(ts):
    """the practice's CCM month (Eastern time) of a RingCentral time - a call at 9 PM on October 31 belongs to October"""
    t = _parse(ts)
    return local_day(t).strftime("%Y-%m") if t else None


def _day(s, default):
    s = s or default
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s): raise ValueError(s)
    datetime.date.fromisoformat(s)
    return s


def _clean(x):
    """a value Postgres jsonb takes: no NUL character, no half of a surrogate pair (either would make Neon refuse the whole batch, run
    after run)"""
    if isinstance(x, str):
        if "\x00" in x: x = x.replace("\x00", "")
        try: x.encode("utf-8")
        except UnicodeEncodeError: x = x.encode("utf-8", "replace").decode("utf-8")
        return x
    if isinstance(x, dict): return {_clean(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [_clean(v) for v in x]
    return x


def _ctype(*cands):
    norm = [str(c or "").split(";")[0].strip().lower() for c in cands]
    for c in norm:
        if c in CT_EXT: return c
    return next((c for c in norm if c), "application/octet-stream")


def _ext(ctype, data):
    for sig, e in MAGIC:
        if data[:len(sig)] == sig: return e
    return CT_EXT.get(ctype, ".bin")


# ---------------------------------------------------------------- Neon (tools/db/neon_db.py, run as its own process)
def _neon_process(args):
    p = subprocess.run([sys.executable, NEON_DB] + list(args), capture_output=True, text=True, timeout=900)
    return p.returncode, p.stdout, p.stderr


def _why(err, out):
    """neon_db.py's own one-line reason (its wording carries no patient data); a driver's message, which can quote a document, is not repeated"""
    for text in (err, out):
        lines = [l.strip() for l in str(text or "").splitlines() if l.strip()]
        if lines and lines[-1].startswith("neon_db: ") and not re.search(r"\d{5}|[{}\"]", lines[-1]): return lines[-1][:200]
    return "python3 tools/db/neon_db.py health shows why"


class NeonStore:
    """the questions this helper asks Neon. neon_db.py reads its arguments when it is imported, so it runs as its own process;
    runner(args) -> (exit code, stdout, stderr) is a stand-in in the self-test. Every value put into a query is a RingCentral id or file
    name checked against ID_RE / NAME_RE, or one of this file's own words - never patient data."""
    SUMMARY = ("json_build_object('id', doc_id, 'state', body->'state', 'tries', body->'tries', 'files', body->'files', 'first_seen', "
               "body->'first_seen', 'ai_none', body->'ai_none', 'transcript', body->'transcript', 'ai', body->'ai', 'chart', body->'chart')")

    def __init__(self, runner=None):
        self.runner = runner or _neon_process; self.calls = 0

    def _do(self, args):
        self.calls += 1
        try: code, out, err = self.runner(list(args))
        except subprocess.TimeoutExpired: raise StoreError("neon: %s did not finish in time" % args[0])
        except Exception as e: raise StoreError("neon: %s could not be started (%s)" % (args[0], type(e).__name__))
        if code != 0: raise StoreError("neon: %s failed (%s)" % (args[0], _why(err, out)))
        return out or ""

    def rows(self, q):
        out = self._do(["sql", q])
        for line in reversed(out.strip().splitlines()):
            line = line.strip()
            if line.startswith("["):
                try: return json.loads(line)
                except ValueError: break
        raise StoreError("neon: sql answered something that is not rows")

    def one(self, q):
        """the first cell of the first row; JSON text (the HTTPS route answers json as text) is read as JSON"""
        rows = self.rows(q)
        v = rows[0][0] if rows and isinstance(rows[0], list) and rows[0] else None
        if isinstance(v, str):
            try: v = json.loads(v)
            except ValueError: pass
        return v

    @staticmethod
    def _in(ids, pattern=ID_RE):
        ids = list(ids)
        if not ids or not all(isinstance(x, str) and pattern.match(x) for x in ids): raise StoreError("neon: refused to ask with an id that is not RingCentral's")
        return ",".join("'%s'" % x for x in ids)

    def ready(self):
        return str(self.one("select value from ops.settings where key = 'hipaa_enabled'")).lower() == "true"

    def progress(self):
        v = self.one("select value from ops.settings where key = '%s'" % PROGRESS_KEY)
        return v if isinstance(v, dict) else {}

    def save_progress(self, p):
        self._do(["set", "--key", PROGRESS_KEY, "--value", _dumps(p)])

    def known(self, coll, ids):
        """{doc_id: what Neon holds of it (state, tries, files, ...)} for the ids it holds"""
        out = {}; ids = sorted(set(ids))
        for i in range(0, len(ids), 400):
            q = "select json_agg(%s) from raw.documents where source = '%s' and collection = '%s' and doc_id in (%s)" % (
                self.SUMMARY, SOURCE, coll, self._in(ids[i:i + 400]))
            for r in self.one(q) or []:
                if isinstance(r, dict) and r.get("id"): out[str(r["id"])] = r
        return out

    def unfinished(self, coll, limit, ai_retry=False):
        """the whole documents of items still incomplete or pending (oldest first) - and, with ai_retry, of calls whose AI notes were not asked for"""
        cond = "body->>'state' in ('incomplete', 'pending')"
        if ai_retry: cond = "(%s or body->>'ai' = 'skipped')" % cond
        q = ("select json_agg(body order by body->>'at') from (select body from raw.documents where source = '%s' and collection = '%s' and %s "
             "order by body->>'at' limit %d) t" % (SOURCE, coll, cond, int(limit)))
        return [b for b in (self.one(q) or []) if isinstance(b, dict) and ID_RE.match(str(b.get("rc_id") or ""))]

    def load(self, source, folder):
        out = self._do(["load-docs", "--src", folder, "--source", source])
        m = re.search(r"-> (\d+) new, (\d+) updated, (\d+) unchanged", out)
        if not m: raise StoreError("neon: load-docs did not say what it stored")
        return tuple(int(x) for x in m.groups())

    def shas(self, source, coll, ids):
        """{doc_id: the body_sha256 Neon computed from what it stored}"""
        out = {}; ids = sorted(set(ids))
        for i in range(0, len(ids), 400):
            v = self.one("select json_object_agg(doc_id, body_sha256) from raw.documents where source = '%s' and collection = '%s' and doc_id in (%s)"
                         % (source, coll, self._in(ids[i:i + 400], NAME_RE)))
            if isinstance(v, dict): out.update({str(k): str(x) for k, x in v.items()})
        return out

    def item(self, coll, rid):
        return self.one("select body from raw.documents where source = '%s' and collection = '%s' and doc_id = %s" % (SOURCE, coll, self._in([rid])))

    def pieces(self, coll, name, parts):
        """[[part, parts, file SHA-256, base64], ...] of one file, in order - read by their doc_ids, 8 pieces (about 8 MB) a question"""
        ids = ["%s.%d" % (name, i) for i in range(1, max(1, int(parts or 1)) + 1)]; out = []
        for i in range(0, len(ids), 8):
            out += self.one("select json_agg(json_build_array(body->'part', body->'parts', body->>'file_sha256', body->>'b64') order by (body->>'part')::int) "
                            "from raw.documents where source = '%s' and collection = '%s' and doc_id in (%s)" % (FILES, coll, self._in(ids[i:i + 8], NAME_RE))) or []
        return out


class Batch:
    """files and item documents on their way to Neon (a temporary folder), sent together: the files' pieces first, each checked against the
    SHA-256 Neon stored, then the documents of the items - checked the same way. Nothing of a batch counts as copied until all of it did."""
    def __init__(self, store, clock):
        self.store = store; self.clock = clock; self.root = tempfile.mkdtemp(prefix="rc_ccm_")
        self.stored_files = 0; self.stored_bytes = 0
        self._reset()

    def _reset(self):
        shutil.rmtree(self.root, ignore_errors=True); os.makedirs(self.root, mode=0o700, exist_ok=True)
        self.pieces = {}; self.items = {}; self.size = 0; self.nfiles = 0; self.fbytes = 0; self.started = self.clock()

    def _write(self, part, coll, did, body):
        d = os.path.join(self.root, part, coll); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, did + ".json"), "w") as f: json.dump(body, f, separators=(",", ":"), sort_keys=True)

    def add_file(self, coll, name, data, ctype):
        n = max(1, -(-len(data) // CHUNK)); fsha = _sha(data)
        for i in range(n):
            body = {"file": name, "part": i + 1, "parts": n, "file_sha256": fsha, "bytes": len(data), "content_type": ctype,
                    "b64": base64.b64encode(data[i * CHUNK:(i + 1) * CHUNK]).decode("ascii")}
            did = "%s.%d" % (name, i + 1)
            self._write("files", coll, did, body); self.pieces[(coll, did)] = _doc_sha(body); self.size += len(body["b64"])
        self.nfiles += 1; self.fbytes += len(data)
        return {"name": name, "sha256": fsha, "bytes": len(data), "parts": n, "content_type": ctype}

    def add_item(self, coll, did, body):
        self.items[(coll, did)] = _clean(body)

    def due(self):
        return self.size >= FLUSH_BYTES or len(self.items) >= FLUSH_ITEMS or bool(self.items and self.clock() - self.started >= FLUSH_SECONDS)

    def _check(self, source, want):
        by = {}
        for (coll, did), h in want.items(): by.setdefault(coll, {})[did] = h
        bad = []
        for coll, m in sorted(by.items()):
            got = self.store.shas(source, coll, list(m))
            bad += ["%s/%s" % (coll, did) for did, h in sorted(m.items()) if got.get(did) != h]
        return bad

    def flush(self):
        """send the batch -> {(collection, doc_id): document} of the items stored; StoreError when Neon did not store what was sent"""
        if not self.pieces and not self.items: return {}
        if self.pieces:
            self.store.load(FILES, os.path.join(self.root, "files"))
            bad = self._check(FILES, self.pieces)
            if bad: raise StoreError("neon: %d file piece(s) did not come back as sent (%s) - their items were not marked copied" % (len(bad), ", ".join(bad[:3])))
        want = {}
        for (coll, did), body in self.items.items():
            self._write("items", coll, did, body); want[(coll, did)] = _doc_sha(body)
        if want:
            self.store.load(SOURCE, os.path.join(self.root, "items"))
            bad = self._check(SOURCE, want)
            if bad: raise StoreError("neon: %d item document(s) did not come back as sent (%s)" % (len(bad), ", ".join(bad[:3])))
        stored = dict(self.items); self.stored_files += self.nfiles; self.stored_bytes += self.fbytes
        self._reset()
        return stored

    def close(self):
        shutil.rmtree(self.root, ignore_errors=True)


# ---------------------------------------------------------------- one run
class Run:
    def __init__(self, client, store, opts, clock, progress, sleep):
        self.client, self.store, self.opts, self.clock, self.progress, self.sleep = client, store, opts, clock, progress, sleep
        self.start = clock(); self.stopped = False; self.net_fail = 0
        self.batch = Batch(store, clock) if store is not None else None
        self.states = {k: {} for k in KINDS}                 # RingCentral id -> the copy state this run saw or reached
        self.exts = None; self.types_skipped = 0; self.read_ext = set(); self.no_mailbox = set()
        self.refused = {}                                    # what RingCentral refused -> '403 <errorCode>'
        self.refused_ext = set()                             # mailboxes (extension ids) RingCentral refused in this run
        self.refused_roles = set(); self.dl403 = {}
        self.to_mark = []; self.recent_mark = None
        self.stored = {k: {} for k in KINDS}                 # kind -> copy state -> items that reached Neon in this run
        self.problems = []                                   # (kind, id, state, what is missing) of those
        self.already = 0                                     # items listed that Neon already held complete or final

    def out_of_time(self):
        reserve = min(120.0, self.opts["max_seconds"] * 0.1)
        if self.clock() - self.start > self.opts["max_seconds"] - reserve: self.stopped = True
        return self.stopped

    def refuse(self, what, e):
        self.refused.setdefault(what, ("403 " + (getattr(e, "err", "") or "")).strip())

    def refuse_mailbox(self, ext, typ, e):
        self.refused_ext.add(ext)
        self.refused.setdefault("mailbox %s" % ext, ("%s403 %s" % ("(%s) " % typ if typ else "", getattr(e, "err", "") or "")).strip())

    def mailboxes(self):
        if self.exts is None:
            self.exts = []
            try:
                for r in self.client.pages(EXT_PATH, {"perPage": 1000}, "the account's extensions"):
                    if r.get("id") is None: continue
                    t = str(r.get("type") or "")
                    if t in NO_MAILBOX: self.types_skipped += 1; continue
                    self.exts.append({"id": _rid(r["id"]), "type": _rid(t) or "unknown"})
            except rc.RCError as e:
                if e.status != 403: raise
                self.refuse("the list of extensions", e)
        return self.exts

    def flush(self, force=False):
        """send the batch when it is due (or now), then record the months and the recent pass it completed -> True when progress changed"""
        if self.batch is None or not (force or self.batch.due()): return False
        for (coll, did), body in self.batch.flush().items():
            kind = body.get("rc_kind"); st = body.get("state")
            if kind in self.stored: self.stored[kind][st] = self.stored[kind].get(st, 0) + 1
            if st in ("incomplete", "final") and body.get("missing"):
                what = sorted({"%s %s" % (m.get("role") or m.get("key"), m.get("why")) for m in body["missing"] if isinstance(m, dict)})
                self.problems.append((kind, did, st, ", ".join(what)[:140]))
        changed = False
        if self.to_mark:
            done = self.progress.setdefault("done", {})
            for kind, m in self.to_mark:
                if m not in done.setdefault(kind, []): done[kind].append(m)
            for kind in done: done[kind].sort()
            self.to_mark = []; changed = True
        if self.recent_mark:
            self.progress["recent_until"] = self.recent_mark; self.recent_mark = None; changed = True
        if changed and not force: self.save()
        return changed

    def save(self):
        self.progress["updated"] = _iso(NOW()); self.store.save_progress(self.progress)


def _tos(rec):
    to = rec.get("to")
    to = to if isinstance(to, list) else ([to] if isinstance(to, dict) else [])
    return [t for t in to if isinstance(t, dict)]


def _num(side):
    side = side if isinstance(side, dict) else {}
    return side.get("phoneNumber") or side.get("extensionNumber") or None


def _recordings(rec):
    """every distinct recording of a call: the call's own and each leg's (a transferred call can be recorded leg by leg)"""
    seen = {}
    legs = rec.get("legs") if isinstance(rec.get("legs"), list) else []
    for r in [rec.get("recording")] + [l.get("recording") for l in legs if isinstance(l, dict)]:
        if isinstance(r, dict) and r.get("contentUri") and r.get("id") is not None:
            i = _rid(r["id"])
            if i and i not in seen: seen[i] = {"id": i, "uri": r["contentUri"], "ctype": r.get("contentType")}
    return list(seen.values())


def _parts(kind, rec, opts):
    """the files of an item: every attachment of a message (not an SMS's 'Text' - its words are in 'subject'), every recording of a call"""
    out = []
    if kind == "call":
        if opts["recordings"]:
            for r in _recordings(rec): out.append({"key": "rec" + r["id"], "uri": r["uri"], "role": "recording", "stem": "recording_" + r["id"], "ctype": r["ctype"]})
        return out
    for i, a in enumerate(rec.get("attachments") or []):
        if not (isinstance(a, dict) and a.get("uri")): continue
        typ = _rid(a.get("type"))
        if kind == "sms" and typ == "Text" and str(rec.get("subject") or "").strip(): continue
        aid = _rid(a.get("id")) or str(i + 1)
        out.append({"key": "a" + aid, "uri": a["uri"], "role": typ or "attachment", "stem": "a" + aid, "ctype": a.get("contentType")})
    return out


def _errors(rec):
    codes = {str(rec[k]) for k in ("deliveryErrorCode", "faxErrorCode") if rec.get(k)}
    for t in _tos(rec):
        for k in ("faxErrorCode", "deliveryErrorCode"):
            if t.get(k): codes.add(str(t[k]))
    return sorted(codes)


def _view_fields(kind, rec, files, transcript, at):
    """the fields the ccm.* views read (tools/db/ccm_schema.sql)"""
    frm = _num(rec.get("from")); tos = ",".join(n for n in (_num(t) for t in _tos(rec)) if n) or None
    if kind == "fax":
        pages = [f for f in files if str(f.get("name") or "").endswith((".pdf", ".tif"))]
        doc = next((f for f in pages if f.get("role") == "RenderedDocument"), pages[0] if pages else None)
        return {"received_at": at, "from": frm, "to": tos, "pages": _int(rec.get("faxPageCount")), "file": doc["name"] if doc else None,
                "sha256": doc["sha256"] if doc else None, "kind": None}
    if kind == "call":
        recs = [f["name"] for f in files if f.get("role") == "recording"]
        notes = [f["name"] for f in files if f.get("role") == "ai-notes"]
        return {"start": at, "duration": _int(rec.get("duration")), "result": rec.get("result"), "type": rec.get("type"), "from": frm, "to": tos,
                "recorded": bool(_recordings(rec)), "recording_file": recs[0] if recs else None, "ai_notes_file": notes[0] if notes else None,
                "recording_files": recs, "ai_notes_files": notes}
    if kind == "voicemail":
        durs = [_int(a.get("vmDuration")) for a in rec.get("attachments") or []
                if isinstance(a, dict) and str(a.get("type") or "AudioRecording") == "AudioRecording" and _int(a.get("vmDuration")) is not None]
        audio = next((f["name"] for f in files if f.get("role") == "AudioRecording"), None) or \
            next((f["name"] for f in files if str(f.get("name") or "").endswith((".mp3", ".wav", ".m4a", ".ogg"))), None)
        return {"received_at": at, "duration": max(durs) if durs else _int(rec.get("vmDuration")), "from": frm, "to": tos,
                "transcript": transcript, "transcription_status": rec.get("vmTranscriptionStatus"), "audio_file": audio}
    return {"text": str(rec.get("subject") or "")[:5000] or None, "from": frm, "to": tos}


def _rc_address(uri):
    """True for an https address of RingCentral's own (media.ringcentral.com, platform.ringcentral.com, ...): the sign-in token is sent
    with every download, so it goes nowhere else"""
    try: u = urllib.parse.urlparse(str(uri or ""))
    except ValueError: return False
    host = (u.hostname or "").lower()
    return u.scheme == "https" and (host == "ringcentral.com" or host.endswith(".ringcentral.com")
                                    or host == (urllib.parse.urlparse(rc.SERVER).hostname or "").lower())


def _download(run, p):
    """-> (status, content type, bytes, None), or a reason in the last place when the file could not be had"""
    role = p["role"]
    if not _rc_address(p["uri"]): return None, None, None, "not a RingCentral address - not fetched"
    if role in run.refused_roles: return None, None, None, "refused by RingCentral (403) earlier in this run"
    if run.opts["pause"]: run.sleep(run.opts["pause"])
    try: st, ct, data = run.client.download(p["uri"])
    except rc.RCError as e:
        if e.code != 3: raise
        run.net_fail += 1
        if run.net_fail >= 3: raise                       # the network is down, not one file
        return None, None, None, "network"
    run.net_fail = 0
    if st == 200 and data: return st, ct, data, None
    if st == 403:
        run.dl403[role] = run.dl403.get(role, 0) + 1
        if run.dl403[role] >= REFUSE_AFTER:
            run.refused_roles.add(role); run.refused.setdefault("downloads of %s files" % role, ("403 " + rc._err_text(data or b"")).strip())
        return st, ct, data, "refused by RingCentral (HTTP 403)"
    return st, ct, data, "HTTP %s" % st


def _ai_notes(run, recid, age):
    """RingSense's notes of one recording -> (ok | none | wait | skipped | missing, bytes, reason)"""
    if not run.opts["ringsense"] or run.progress.get("ringsense_off"): return "skipped", None, None
    try: st, hd, data = run.client.request("GET", RINGSENSE_PATH % recid)
    except rc.RCError as e:
        if e.code != 3: raise
        return "missing", None, "network"
    if st != 403 and run.progress.get("ringsense_403"): run.progress["ringsense_403"] = 0
    if st == 200 and data: return "ok", data, None
    if st == 403:                                           # not on the plan, or the app lacks the permission
        run.progress["ringsense_403"] = int(run.progress.get("ringsense_403") or 0) + 1
        if run.progress["ringsense_403"] >= RINGSENSE_403_LIMIT: run.progress["ringsense_off"] = True
        return "skipped", None, "HTTP 403"
    if st == 404: return ("wait" if age < WAIT_AI else "none"), None, "HTTP 404"   # not ready yet; after 48 hours: there are none
    return "missing", None, "HTTP %s" % st


def copy_item(run, kind, ext, rec, prev=None):
    """copy one item: the files Neon does not hold yet go into the batch, then its document -> the copy state it reached"""
    now = NOW(); coll = COLL[kind]; prev = prev if isinstance(prev, dict) else {}
    rid = _rid(rec.get("id"))
    files = [f for f in (prev.get("files") or []) if isinstance(f, dict) and f.get("key")]
    have = {f["key"] for f in files}
    ai_none = {str(x) for x in (prev.get("ai_none") or [])}
    at = _norm(rec.get("creationTime") or rec.get("startTime"))
    born = _parse(at); age = (now - born) if born else WAIT_TRANSCRIPT
    availability = str(rec.get("availability") or "Alive")
    transcript = prev.get("transcript") if isinstance(prev.get("transcript"), str) else None
    missing, pending, gave_up = [], [], []
    for p in _parts(kind, rec, run.opts):
        if p["key"] in have: continue
        if availability == "Purged":
            missing.append({"key": p["key"], "role": p["role"], "why": "erased by RingCentral before it was copied", "retry": False}); continue
        st, ct, data, why = _download(run, p)
        if why:
            foreign = why.startswith("not a RingCentral")
            missing.append({"key": p["key"], "role": p["role"], "why": why, "retry": not foreign, "counts": not (foreign or why.startswith("refused"))}); continue
        ctype = _ctype(p.get("ctype"), ct)
        f = run.batch.add_file(coll, "%s_%s%s" % (rid, p["stem"], _ext(ctype, data)), data, ctype)
        f.update(key=p["key"], role=p["role"]); files.append(f); have.add(p["key"])
        if p["role"] == "AudioTranscription": transcript = data.decode("utf-8", "replace")[:20000]
    ai = None
    recs = _recordings(rec) if kind == "call" else []
    if recs:
        ai = "asked"
        for r in recs:
            key = "ai" + r["id"]
            if key in have or r["id"] in ai_none: continue
            ans, data, why = _ai_notes(run, r["id"], age)
            if ans == "ok":
                f = run.batch.add_file(coll, "%s_ai_notes_%s.json" % (rid, r["id"]), data, "application/json")
                f.update(key=key, role="ai-notes", recording=r["id"]); files.append(f); have.add(key)
            elif ans == "none": ai_none.add(r["id"])
            elif ans == "wait": pending.append("ai-notes")
            elif ans == "skipped": ai = "skipped"
            else: missing.append({"key": key, "role": "ai-notes", "why": why, "retry": True, "counts": True})
    status = rec.get("messageStatus"); direction = rec.get("direction"); vm = str(rec.get("vmTranscriptionStatus") or "")
    if kind == "voicemail" and vm in VM_WAIT and not transcript: (pending if age < WAIT_TRANSCRIPT else gave_up).append(("transcript", vm))
    if kind == "fax" and direction == "Outbound" and status in FAX_WAIT: (pending if age < WAIT_STATUS else gave_up).append(("final status", status))
    if kind == "sms" and direction == "Outbound" and status in SMS_WAIT:
        if age < WAIT_STATUS: pending.append(("final status", status))
        elif status != "Sent": gave_up.append(("final status", status))
    if age < SETTLE: pending.append(("settling", ""))
    pending = sorted({p[0] if isinstance(p, tuple) else p for p in pending})
    missing += [{"key": what, "role": what, "why": "never came (RingCentral still says %s)" % said, "retry": False} for what, said in gave_up]
    tries = int(prev.get("tries") or 0) + (1 if any(m.get("counts") for m in missing) else 0)
    if any(m["retry"] for m in missing) and tries < MAX_TRIES: state = "incomplete"
    elif pending: state = "pending"
    elif missing: state = "final"
    else: state = "complete"
    doc = {"rc_id": rid, "rc_kind": kind, "at": at, "month": _emonth(at), "extension": ext, "direction": direction,
           "status": rec.get("result") if kind == "call" else status, "availability": availability, "error_codes": _errors(rec), "chart": prev.get("chart"),
           "record": rec, "files": files, "state": state, "pending": pending,
           "missing": [{k: m[k] for k in ("key", "role", "why", "retry") if k in m} for m in missing],
           "tries": tries, "first_seen": prev.get("first_seen") or _iso(now), "copied_at": _iso(now), "ai": ai, "ai_none": sorted(ai_none)}
    doc.update(_view_fields(kind, rec, files, transcript, at))
    run.batch.add_item(coll, rid, doc); run.states[kind][rid] = state
    return state


def gone(run, kind, prev):
    """RingCentral no longer has the item (404): what was copied stays, the rest is named, the item is final"""
    rid = _rid(prev.get("rc_id")); doc = dict(prev)
    left = [m for m in (doc.get("missing") or []) if isinstance(m, dict)]
    left += [{"key": p, "role": p, "why": "no longer in RingCentral", "retry": False} for p in doc.get("pending") or [] if p != "settling"]
    left.append({"key": "record", "role": "record", "why": "no longer in RingCentral (404) - the copy holds what was there before", "retry": False})
    doc.update(state="final", pending=[], missing=left, copied_at=_iso(NOW()))
    run.batch.add_item(COLL[kind], rid, doc); run.states[kind][rid] = "final"


def list_window(run, kind, t0, t1):
    """-> ([(extension id or None, record)], listed in full?) - a mailbox or call log RingCentral refused makes it not in full"""
    out = []
    if kind == "call":
        if "the call log" in run.refused: return out, False
        try:
            for r in run.client.pages(CALL_LIST, {"view": "Detailed", "dateFrom": t0, "dateTo": t1, "perPage": 1000}, "the account's call log"):
                if r.get("id") is not None: out.append((None, r))
        except rc.RCError as e:
            if e.status != 403: raise
            run.refuse("the call log", e); return out, False
        return out, True
    full = "the list of extensions" not in run.refused
    for e in run.mailboxes():
        if e["id"] in run.no_mailbox: continue
        if e["id"] in run.refused_ext: full = False; continue
        try:
            for r in run.client.pages(MSG_LIST % e["id"], {"messageType": MSG_TYPE[kind], "availability": AVAILABILITY, "dateFrom": t0, "dateTo": t1,
                                                          "perPage": 250}, "the %s messages of a mailbox" % kind):
                if r.get("id") is not None: out.append((e["id"], r))
            run.read_ext.add(e["id"])
        except rc.RCError as x:
            if x.status == 404 or (x.status == 403 and x.err == "CMN-403"): run.no_mailbox.add(e["id"]); continue   # this type has no message store
            if x.status != 403: raise
            run.refuse_mailbox(e["id"], e["type"], x); full = False
    return out, full


def do_window(run, kind, t0, t1):
    """copy one kind's items between t0 and t1 -> (listed in full, every item complete or final)"""
    if run.out_of_time(): return False, False
    records, full = list_window(run, kind, t0, t1)
    rids = [_rid(r.get("id")) for _, r in records]
    fresh = sorted({x for x in rids if x and x not in run.states[kind]})
    known = run.store.known(COLL[kind], fresh) if fresh else {}
    redo_ai = kind == "call" and run.opts["ringsense_retry"] and run.opts["ringsense"] and not run.progress.get("ringsense_off")
    settled = True
    for (ext, r), rid in zip(records, rids):
        if not rid: continue
        st = run.states[kind].get(rid)
        if st is None:
            prev = known.get(rid)
            if prev and prev.get("state") in ("complete", "final") and not (redo_ai and prev.get("ai") == "skipped"):
                run.states[kind][rid] = prev["state"]; run.already += 1; continue
            if run.out_of_time(): return full, False
            st = copy_item(run, kind, ext, r, prev)
            run.flush()
        if st not in ("complete", "final"): settled = False
    return full, settled


def recent_pass(run, kinds):
    now = NOW(); last = _parse(run.progress.get("recent_until"))
    since = max((last - RECENT_OVERLAP) if last else (now - RECENT_FIRST), now - RECENT_MAX)
    for kind in kinds: do_window(run, kind, _iso(since), _iso(now))
    if not run.stopped: run.recent_mark = _iso(now)            # recorded with the next batch that reaches Neon


def retry_pass(run, kinds):
    """items Neon holds as pending or incomplete (outside the windows this run listed): re-read by id, then copied like any other"""
    for kind in kinds:
        if run.out_of_time(): return
        for prev in run.store.unfinished(COLL[kind], RETRY_LIMIT, ai_retry=bool(run.opts["ringsense_retry"] and kind == "call")):
            rid = _rid(prev.get("rc_id")); ext = prev.get("extension")
            if rid in run.states[kind]: continue
            if kind != "call" and (not ID_RE.match(str(ext or "")) or str(ext) in run.refused_ext): continue
            if run.out_of_time(): return
            raw = prev["record"].get("id") if isinstance(prev.get("record"), dict) and prev["record"].get("id") is not None else rid
            pid = urllib.parse.quote(str(raw), safe="")
            rec = None
            try:
                if kind == "call": rec = run.client.get_json(CALL_ONE % pid, {"view": "Detailed"}, "a call of the call log")
                else: rec = run.client.get_json(MSG_ONE % (ext, pid), None, "a %s message" % kind)
            except rc.RCError as e:
                if e.status == 403:
                    if kind == "call": run.refuse("the call log", e)
                    else: run.refuse_mailbox(str(ext), None, e)
                    continue
                if e.status != 404: raise
            if isinstance(rec, dict) and _rid(rec.get("id")) == rid: copy_item(run, kind, ext, rec, prev)
            else: gone(run, kind, prev)
            run.flush()


def _months(first, last):
    y, m = int(first[:4]), int(first[5:7]); out = []
    while "%04d-%02d" % (y, m) <= last:
        out.append("%04d-%02d" % (y, m)); m += 1
        if m == 13: y, m = y + 1, 1
    return out


def _month_end(month):
    y, m = int(month[:4]), int(month[5:7])
    return datetime.datetime(y + (m == 12), 1 if m == 12 else m + 1, 1, tzinfo=datetime.timezone.utc)


def backfill_order(progress, kinds, now):
    """the months not yet done, in the order they are copied: what RingCentral removes soonest first"""
    done = progress.get("done") or {}
    todo = [(k, m) for k in kinds for m in _months(FIRST_MONTH, now.strftime("%Y-%m")) if m not in (done.get(k) or [])]
    def ended(m): return max(0, (now - _month_end(m)).days)
    first = sorted([t for t in todo if t[0] == "call" and ended(t[1]) <= CALL_FIRST_DAYS], key=lambda t: t[1])
    second = sorted([t for t in todo if t[0] != "call" and ended(t[1]) <= MSG_FIRST_DAYS], key=lambda t: (t[1], KINDS.index(t[0])))
    taken = set(first) | set(second)
    rest = sorted([t for t in todo if t not in taken], key=lambda t: (-int(t[1].replace("-", "")), KINDS.index(t[0])))
    return first + second + rest


def backfill(run, kinds):
    now = NOW()
    for kind, month in backfill_order(run.progress, kinds, now):
        if run.out_of_time(): return
        end = _month_end(month)
        full, settled = do_window(run, kind, month + "-01T00:00:00Z", _iso(min(end, now)))
        if full and settled and end <= now: run.to_mark.append((kind, month))   # marked with the next batch that reaches Neon


def history(progress, kinds, now):
    past = _months(FIRST_MONTH, now.strftime("%Y-%m"))[:-1]
    done = progress.get("done") or {}
    out = []
    for k in kinds:
        n = len([m for m in past if m in (done.get(k) or [])])
        out.append("%s %s" % (k, "complete" if n == len(past) else "%d of %d months" % (n, len(past))))
    return ", ".join(out)


def result_line(cmd, run, kinds, code, notes):
    bits = ["exit=%d" % code]
    if run is not None and run.batch is not None:
        by = {k: sum(run.stored[k].values()) for k in kinds}; tot = sum(by.values())
        bits.append("into Neon: %d item(s)%s, %d file(s), %.1f MB" % (tot, (" (%s)" % ", ".join("%s %d" % (k, by[k]) for k in kinds if by[k])) if tot else "",
                                                                   run.batch.stored_files, run.batch.stored_bytes / 1048576.0))
        if run.already: bits.append("%d listed item(s) already in Neon" % run.already)
        pend = sum(run.stored[k].get("pending", 0) for k in kinds)
        if pend: bits.append("%d pending (something can still arrive - later runs look again)" % pend)
        for st, words in (("incomplete", "incomplete, tried again by the next run"), ("final", "given up, copied without")):
            p = [x for x in run.problems if x[2] == st]
            if p: bits.append("%d %s: %s%s" % (len(p), words, "; ".join("%s %s (%s)" % (k, i, w) for k, i, _, w in p[:6]), "; ..." if len(p) > 6 else ""))
        bits.append("history (months fully copied back to %s): %s" % (FIRST_MONTH, history(run.progress, kinds, NOW())))
    if run is not None:
        if run.exts is not None:
            refused_mb = len([w for w in run.refused if w.startswith("mailbox ")])
            bits.append("mailboxes: %d read, %d without one, %d refused%s" % (len(run.read_ext), len(run.no_mailbox), refused_mb,
                        ("; %d extension(s) of a type without a mailbox not asked" % run.types_skipped) if run.types_skipped else ""))
        if run.refused: bits.append("REFUSED by RingCentral - " + "; ".join("%s %s" % kv for kv in sorted(run.refused.items())))
        if run.progress.get("ringsense_off"):
            bits.append("AI notes off (RingSense answered 403 %s times - --ringsense-retry asks again)" % run.progress.get("ringsense_403"))
        if run.stopped: bits.append("STOPPED at --max-minutes %g - the next run goes on from what Neon holds" % (run.opts["max_seconds"] / 60.0))
    bits += notes
    return "RESULT ringcentral_ccm %s: %s" % (cmd, "; ".join(bits))


def pass_line(run, kinds, n):
    """the line after pass n (1 to 3), for the log the daily feed quotes while a run goes on (12/11/2026) - counts only: what reached Neon
    so far, what still waits in the batch, what Neon held already"""
    what = ("the recent days", "items still pending or incomplete", "the history, month by month")[n - 1]
    by = {k: sum(run.stored[k].values()) for k in kinds}; tot = sum(by.values())
    return "ringcentral_ccm fetch: pass %d of 3 (%s) %s - in Neon so far: %d item(s)%s, %d file(s), %.1f MB; %d more waiting to be sent; %d listed item(s) were in Neon already" % (
        n, what, "cut short by --max-minutes" if run.stopped else "done", tot, (" (%s)" % ", ".join("%s %d" % (k, by[k]) for k in kinds if by[k])) if tot else "",
        run.batch.stored_files, run.batch.stored_bytes / 1048576.0, len(run.batch.items), run.already)


def _say(line):
    """a line written straight to the run's log (stdout to a file is block-buffered; the feed reads the log while the run goes on) -
    a line that cannot be written never stops the copy"""
    try: print(line, flush=True)
    except (OSError, ValueError): pass


# ---------------------------------------------------------------- commands
def cmd_list(a, kinds, http, sleep):
    today = NOW().date()
    try:
        since = _day(a.since, (today - datetime.timedelta(days=90)).isoformat()); until = _day(a.until, today.isoformat())
    except ValueError:
        print("RESULT ringcentral_ccm list: exit=2; --since / --until are days written YYYY-MM-DD"); return 2
    run = None; code = 0; notes = []; parts = []
    t1 = _iso(datetime.datetime.fromisoformat(until).replace(tzinfo=datetime.timezone.utc) + datetime.timedelta(days=1))
    try:
        client = rc.Client(http=http, sleep=sleep).sign_in()
        run = Run(client, None, {"pause": 0, "recordings": False, "ringsense": False, "ringsense_retry": False, "max_seconds": 1e9}, time.monotonic, {}, sleep)
        for kind in kinds:
            recs, full = list_window(run, kind, since + "T00:00:00Z", t1)
            r = [x for _, x in recs]
            extra = []
            if kind == "call":
                rec_ids = {x["id"] for y in r for x in _recordings(y)}
                extra.append("%d recorded, %d recording(s)" % (len([y for y in r if _recordings(y)]), len(rec_ids)))
            else:
                if kind == "fax": extra.append("%d received, %d sent" % (len([y for y in r if y.get("direction") == "Inbound"]), len([y for y in r if y.get("direction") == "Outbound"])))
                dl = len([y for y in r if y.get("availability") == "Deleted"]); pg = len([y for y in r if y.get("availability") == "Purged"])
                if dl: extra.append("%d deleted in the app, not yet erased" % dl)
                if pg: extra.append("%d erased (record only)" % pg)
            parts.append("%s %d%s%s" % (kind, len(r), (" (%s)" % ", ".join(extra)) if extra else "", "" if full else " - NOT all of it could be read"))
    except rc.RCError as e:
        code = e.code; notes.append(e.line)
    if code == 0 and run is not None and run.refused: code = 7
    line = result_line("list %s..%s" % (since, until), run, kinds, code, parts + notes)
    print(line + " [list - nothing downloaded]")
    return code


def cmd_fetch(a, kinds, http, sleep, clock, store):
    opts = {"recordings": not a.no_recordings, "ringsense": not a.no_ringsense, "ringsense_retry": a.ringsense_retry, "pause": max(0.0, a.pause),
            "max_seconds": a.max_minutes * 60.0}
    client = rc.Client(http=http, sleep=sleep)                 # reads the key; makes no request
    if not client.key:                                         # 12/11/2026: no key = the answer at once - Neon is not asked (two round trips every firing)
        try: client.sign_in()                                  # without a key it stops before any request: its error is the no-key line
        except rc.RCError as e:
            print("RESULT ringcentral_ccm fetch: exit=%d; %s - nothing was downloaded" % (e.code, e.line)); return e.code
    try:
        if not store.ready():
            print("RESULT ringcentral_ccm fetch: exit=8; Neon is not marked HIPAA-ready (ops.settings hipaa_enabled) - nothing was downloaded"); return 8
        progress = store.progress()
    except StoreError as e:
        print("RESULT ringcentral_ccm fetch: exit=8; %s - nothing was downloaded" % e.line); return 8
    if a.ringsense_retry: progress.pop("ringsense_off", None); progress["ringsense_403"] = 0
    progress.setdefault("schema", "ringcentral-ccm-progress/1"); progress.setdefault("first_run", _iso(NOW()))
    try: client.sign_in()
    except rc.RCError as e:
        print("RESULT ringcentral_ccm fetch: exit=%d; %s - nothing was downloaded" % (e.code, e.line)); return e.code
    run = Run(client, store, opts, clock, progress, sleep)
    code = 0; notes = []
    try:
        try:
            _say("ringcentral_ccm fetch: started %s - the RESULT line comes at the end" % _iso(NOW()))
            recent_pass(run, kinds); _say(pass_line(run, kinds, 1))
            retry_pass(run, kinds); _say(pass_line(run, kinds, 2))
            backfill(run, kinds); _say(pass_line(run, kinds, 3))
        except rc.RCError as e: code = e.code; notes.append(e.line)
        except StoreError as e: code = 8; notes.append(e.line)
        except Interrupted: run.stopped = True; notes.append("told to stop (SIGTERM)")
        if code != 8:
            try:
                run.flush(force=True)
                if code == 0 and run.refused: code = 7
                progress["last_run"] = {"at": _iso(NOW()), "exit": code, "items": sum(sum(v.values()) for v in run.stored.values())}
                run.save()
            except StoreError as e: code = 8; notes.append(e.line)
    finally:
        run.batch.close()
    print(result_line("fetch", run, kinds, code, notes))
    return code


def cmd_get(a, store):
    kind, rid = a.kind, str(a.id or "")
    if kind not in KINDS or not ID_RE.match(rid) or not a.out:
        print("RESULT ringcentral_ccm get: exit=2; usage: get --kind fax|call|voicemail|sms --id <RingCentral id> --out <folder>"); return 2
    written = []; bad = []
    try:
        body = store.item(COLL[kind], rid)
        if not isinstance(body, dict):
            print("RESULT ringcentral_ccm get %s %s: exit=2; Neon holds no such item" % (kind, rid)); return 2
        os.makedirs(a.out, exist_ok=True)
        for f in body.get("files") or []:
            name = str((f or {}).get("name") or "")
            if not NAME_RE.match(name): continue
            try: parts = int(f.get("parts") or 1)
            except (TypeError, ValueError): parts = 0
            if not 0 < parts <= 100000: bad.append(name); continue
            ps = [p for p in store.pieces(COLL[kind], name, parts) if isinstance(p, list) and len(p) == 4]
            try: data = b"".join(base64.b64decode(p[3] or "") for p in ps)
            except ValueError: data = b""
            if len(ps) != parts or _sha(data) != f.get("sha256"): bad.append(name); continue
            with open(os.path.join(a.out, name), "wb") as fh: fh.write(data)
            written.append(name)
    except StoreError as e:
        print("RESULT ringcentral_ccm get %s %s: exit=8; %s" % (kind, rid, e.line)); return 8
    print("RESULT ringcentral_ccm get %s %s: exit=%d; %d file(s) written to %s, SHA-256 checked (copy state %s)%s" % (
        kind, rid, 8 if bad else 0, len(written), a.out, body.get("state"), ("; %d file(s) did not come back whole: %s" % (len(bad), ", ".join(bad))) if bad else ""))
    return 8 if bad else 0


class Args(argparse.ArgumentParser):
    """argparse that raises UsageError instead of printing its usage block and exiting: a command line it cannot read ends with the RESULT
    line like every other run (12/11/2026 - the daily feed waits for a line that starts 'RESULT ringcentral_ccm fetch:')"""
    def error(self, message): raise UsageError(message)


def _usage(msg):
    """argparse's reason, for the RESULT line - not repeated when it could quote a telephone number or a key typed by mistake (5 digits or
    more, or a word of 20 characters or more: argparse's own words for this command line have neither)"""
    msg = " ".join(str(msg or "").split())
    if not msg or len(re.findall(r"\d", msg)) >= 5 or re.search(r"[^\s'\",()]{20,}", msg): return "the command line is not one this helper reads"
    return msg[:200]


def main(argv, http=None, sleep=None, clock=None, store=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    ap = Args(prog="ringcentral_ccm_pull.py")
    ap.add_argument("cmd", choices=["list", "fetch", "get"])
    ap.add_argument("--since"); ap.add_argument("--until"); ap.add_argument("--kinds", default=",".join(KINDS))
    ap.add_argument("--no-recordings", action="store_true"); ap.add_argument("--no-ringsense", action="store_true")
    ap.add_argument("--ringsense-retry", action="store_true")
    ap.add_argument("--pause", type=float, default=0.0); ap.add_argument("--max-minutes", type=float, default=25.0)
    ap.add_argument("--kind"); ap.add_argument("--id"); ap.add_argument("--out")
    named = next((" " + x for x in argv if x in ("list", "fetch", "get")), "")     # the command, for the RESULT line of a command line argparse cannot read
    try: a = ap.parse_args(argv)
    except UsageError as e:
        print("RESULT ringcentral_ccm%s: exit=2; %s (--help shows the usage)" % (named, _usage(e))); return 2
    except SystemExit:                                                             # --help: argparse printed the usage
        print("RESULT ringcentral_ccm%s: exit=2; the usage was shown (--help) - nothing was done" % named); return 2
    sl = sleep or time.sleep
    if a.cmd == "get": return cmd_get(a, store or NeonStore())
    kinds = [k.strip() for k in a.kinds.split(",") if k.strip()]
    if not kinds or any(k not in KINDS for k in kinds):
        print("RESULT ringcentral_ccm %s: exit=2; --kinds is a list of %s" % (a.cmd, ",".join(KINDS))); return 2
    if a.cmd == "list": return cmd_list(a, kinds, http, sl)
    if a.since or a.until:
        print("RESULT ringcentral_ccm fetch: exit=2; fetch keeps its own place in Neon - --since / --until are for list"); return 2
    if not a.max_minutes > 0:
        print("RESULT ringcentral_ccm fetch: exit=2; --max-minutes must be more than 0"); return 2
    return cmd_fetch(a, kinds, http, sl, clock or time.monotonic, store or NeonStore())


def _on_term(signum, frame): raise Interrupted()


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, _on_term)
    sys.exit(main(sys.argv[1:]))
