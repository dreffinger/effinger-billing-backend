#!/usr/bin/env python3
# PLAIN ENGLISH (offline self-test, rewritten 12/10/2026 with the helper after the review): copying the practice's RingCentral history for
#   CCM into Neon (scripts/helpers/ringcentral_ccm_pull.py).
# Decides: nothing. Proves, on a stand-in RingCentral account with invented messages and numbers only, and a stand-in Neon that keeps
#   documents the way tools/db/neon_db.py load-docs does (the same SHA-256, and Postgres' refusal of a NUL character):
#   - `list` needs no Neon, counts what is there and downloads nothing; a mailbox RingCentral refuses (403) is named and exits 7, an
#     extension without a mailbox (404) is counted, a type without one (a park location) is not asked;
#   - `fetch` without a RingCentral key ends at once with its one RESULT line (exit 4): not one RingCentral request, Neon not asked
#     (12/11/2026 - until William's key exists, that is every daily firing);
#   - `fetch` downloads nothing when Neon cannot be reached or is not marked HIPAA-ready (exit 8, not one RingCentral request); a fetch
#     that ends before or at the sign-in prints its RESULT line alone - also on a command line argparse cannot read (--max-minutes abc,
#     an unknown command): exit 2 with argparse's reason, no usage block, never a number or a key typed by mistake; --help ends with its
#     RESULT line too (12/11/2026);
#   - a fetch that signed in writes its start line straight to its log (flushed: the log shows it before the copy's first request) and
#     one line of counts after each of its three passes; the RESULT line is always the last (12/11/2026);
#   - night 1 copies faxes both ways (PDF and TIFF, deleted-in-the-app included, a purged one recorded without files), every recording of
#     a call (each leg's, each once), RingSense notes (404 on a new recording = pending, on an old one = none), voicemail (duration from
#     its audio, transcription; still transcribing = pending), texts (the 'Text' part not fetched again, an MMS picture kept, a file at an
#     address that is not RingCentral's never asked for); a failed download = incomplete; a failed fax or text keeps RingCentral's status
#     and error codes; the month is the Eastern one; a file larger than a piece is stored in pieces and `get` puts it back together;
#   - night 2 fetches only what is missing, finishes the pending items, gives up after the tries allowed, and an item RingCentral no
#     longer has (404) is final; a month is marked copied only when every item of it is complete or final, never the current month;
#   - a run stopped by --max-minutes keeps everything it downloaded and the next run goes on (no file is downloaded twice);
#   - a piece that does not come back from Neon as sent stops the run (exit 8) without marking its item copied; the next run repairs it;
#   - RingSense refusing (403) three times in a row turns AI notes off; --ringsense-retry asks again, recent calls included;
#   - nothing printed carries a telephone number, the key or the token; every request but the sign-in is a GET.
# Never touches: RingCentral, Neon, Drive. The network is closed first. Its own temporary folder (/tmp/rc_ccm_test_*) is removed when it
#   ends, also after a failure (12/11/2026); older ones are left alone.
# CCM_TEST_PG=postgresql://... runs the same nights against a real Postgres through tools/db/neon_db.py, to prove the SQL too. Only a
#   THROW-AWAY UTF-8 database (as Neon's are): `neon_db.py init` and `set --key hipaa_enabled --value true` first; the test leaves its
#   rows there under source names of its own (ccmt<process>_<n>).
# Run: python3 tools/selftest/test_ringcentral_ccm_pull.py   (exit 1 on any failure)
import os, sys, re, io, json, base64, shutil, atexit, tempfile, contextlib, datetime, urllib.parse
import socket as _socket
def _no_network(*a, **k): raise RuntimeError("the self-test must not use the network")
_socket.socket.connect = _no_network; _socket.socket.connect_ex = _no_network; _socket.create_connection = _no_network
sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts", "helpers"))
FAILS = []; RAN = [0]
def check(name, cond, extra=""):
    RAN[0] += 1
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(extra)[:600]))
    if not cond: FAILS.append(name)

REAL = os.environ.get("CCM_TEST_PG", "").strip()
WS = tempfile.mkdtemp(prefix="rc_ccm_test_")
atexit.register(shutil.rmtree, WS, ignore_errors=True)        # 12/11/2026: this run's own folder only, at the end - also after a failed check or a crash
os.environ["BILLING_WORKSPACE"] = WS
os.environ.update({"RINGCENTRAL_CLIENT_ID": "cid", "RINGCENTRAL_CLIENT_SECRET": "csecret", "RINGCENTRAL_JWT": "S3CRET-jwt"})
os.environ.pop("RINGCENTRAL_SERVER", None)
if REAL: os.environ["NEON_DATABASE_URL"] = REAL
import ringcentral_ccm_pull as rp
rp.CHUNK = 64            # a file of a few hundred bytes goes in several pieces
rp.FLUSH_ITEMS = 3       # several batches a night
rp.MAX_TRIES = 2         # a file that never comes is given up on night 2 (5 in real runs)

UTC = datetime.timezone.utc
N1 = datetime.datetime(2026, 11, 2, 15, 0, tzinfo=UTC)        # night 1: Monday 10 AM Eastern
N2 = N1 + datetime.timedelta(days=3)                           # night 2
def ago(**k): return rp._iso(N1 - datetime.timedelta(**k))
PATIENT, SHARED, FACILITY_FAX, PRACTICE, PAYER_FAX = "+18505550100", "+18505550177", "+18505550111", "+18505550123", "+18005550199"
NUMBERS = [x[2:] for x in (PATIENT, SHARED, FACILITY_FAX, PRACTICE, PAYER_FAX)]
MEDIA = "https://media.ringcentral.com/restapi/v1.0/account/1/extension/101/message-store/%s/content/%s"
RECORDING = "https://media.ringcentral.com/restapi/v1.0/account/1/recording/%s/content"
FOREIGN = "https://files.example.com/picture.jpg"
TIFF = b"II*\x00" + bytes(range(256))                          # 260 bytes: 5 pieces of 64


def att(mid, aid, typ, ctype, **extra):
    d = {"id": aid, "uri": MEDIA % (mid, aid), "type": typ, "contentType": ctype}; d.update(extra); return d


def account(night):
    """the stand-in account as RingCentral lists it on night 1 or 2 (invented numbers and words only)"""
    def fax(i, direction, at, status, ctype="application/pdf", availability="Alive", **extra):
        r = {"id": i, "type": "Fax", "direction": direction, "creationTime": at, "faxPageCount": 2, "messageStatus": status, "availability": availability,
             "from": {"phoneNumber": PRACTICE if direction == "Outbound" else FACILITY_FAX},
             "to": [{"phoneNumber": PAYER_FAX if direction == "Outbound" else PRACTICE}], "attachments": [att(i, 1, "RenderedDocument", ctype)]}
        r.update(extra); return r
    faxes = [fax(11, "Inbound", ago(days=1), "Received"),
             fax(12, "Outbound", "2026-10-20T13:00:00.000Z", "SendingFailed", availability="Deleted",
                 to=[{"phoneNumber": PAYER_FAX, "messageStatus": "SendingFailed", "faxErrorCode": "LineBusy"}]),
             fax(13, "Inbound", "2026-10-15T13:00:00Z", "Received", ctype="image/tiff"),
             fax(14, "Outbound", ago(hours=2), "Queued" if night == 1 else "Sent"),
             fax(15, "Inbound", "2026-09-10T13:00:00Z", "Received", availability="Purged"),
             fax(16, "Inbound", ago(minutes=10), "Received")]
    def vm(i, at, status, frm, atts):
        return {"id": i, "type": "VoiceMail", "direction": "Inbound", "creationTime": at, "vmTranscriptionStatus": status, "availability": "Alive",
                "from": {"phoneNumber": frm}, "to": [{"phoneNumber": PRACTICE}], "attachments": atts}
    vms = [vm(21, "2026-10-09T13:00:00Z", "Completed", PATIENT,
              [att(21, 1, "AudioRecording", "audio/mpeg", vmDuration=33), att(21, 2, "AudioTranscription", "text/plain")]),
           vm(23, ago(hours=47), "InProgress" if night == 1 else "Completed", SHARED,
              [att(23, 1, "AudioRecording", "audio/mpeg", vmDuration=12)] + ([] if night == 1 else [att(23, 2, "AudioTranscription", "text/plain")]))]
    if night == 1: vms.append(vm(22, ago(days=1), "InProgress", PATIENT, [att(22, 1, "AudioRecording", "audio/mpeg", vmDuration=8)]))  # gone by night 2
    def sms(i, direction, at, subject, status, atts, **extra):
        r = {"id": i, "type": "SMS", "direction": direction, "creationTime": at, "subject": subject, "messageStatus": status, "availability": "Alive",
             "from": {"phoneNumber": PRACTICE if direction == "Outbound" else PATIENT},
             "to": [{"phoneNumber": SHARED if direction == "Outbound" else PRACTICE}], "attachments": atts}
        r.update(extra); return r
    texts = [sms(31, "Outbound", "2026-10-10T13:00:00Z", "Your appointment is tomorrow", "Delivered", [att(31, 1, "Text", "text/plain")]),
             sms(32, "Inbound", "2026-10-11T13:00:00Z", "See the picture", "Received",
                 [att(32, 1, "Text", "text/plain"), att(32, 2, "MmsAttachment", "image/jpeg"),
                  {"id": 3, "uri": FOREIGN, "type": "MmsAttachment", "contentType": "image/jpeg"}]),
             sms(33, "Outbound", "2026-11-01T01:00:00Z", "Call us back\u0000 please", "DeliveryFailed", [att(33, 1, "Text", "text/plain")],
                 deliveryErrorCode="SMS-UP-410")]
    def call(i, at, direction, result, rec_ids, legs=None):
        r = {"id": i, "sessionId": "s" + i, "startTime": at, "duration": 120, "direction": direction, "type": "Voice", "result": result,
             "from": {"phoneNumber": PATIENT if direction == "Inbound" else PRACTICE}, "to": {"phoneNumber": PRACTICE if direction == "Inbound" else SHARED}}
        if rec_ids: r["recording"] = {"id": rec_ids[0], "contentUri": RECORDING % rec_ids[0], "contentType": "audio/mpeg"}
        if legs: r["legs"] = [{"legType": "Accept", "recording": {"id": x, "contentUri": RECORDING % x}} for x in legs]
        return r
    calls = [call("c-1", "2026-10-21T14:00:00.000Z", "Inbound", "Accepted", ["555"], legs=["555", "556"]),   # 555 twice: copied once
             call("c-2", ago(days=1), "Inbound", "Accepted", ["557"]),
             call("c-3", "2026-10-22T14:00:00Z", "Outbound", "Call connected", []),
             call("c-4", "2026-10-25T14:00:00Z", "Inbound", "Accepted", ["558"]),                            # 503 on night 1
             call("c-5", "2026-10-26T14:00:00Z", "Inbound", "Accepted", ["559"])]                            # 500 always
    return {"Fax": faxes, "VoiceMail": vms, "SMS": texts, "calls": calls}


def content(url, night):
    u = urllib.parse.urlparse(url)
    m = re.search(r"/message-store/(\d+)/content/(\d+)$", u.path)
    if m:
        mid, aid = int(m.group(1)), int(m.group(2))
        if mid == 13: return 200, "image/tiff", TIFF
        if 11 <= mid <= 16: return 200, "application/pdf", b"%PDF-1.4 fax " + str(mid).encode()
        if mid in (21, 22, 23): return (200, "audio/mpeg", b"ID3 voicemail " + str(mid).encode()) if aid == 1 else \
            (200, "text/plain;charset=utf-8", b"Hi this is the nurse at the facility about medications")
        if mid == 32 and aid == 2: return 200, "image/jpeg", b"\xff\xd8\xff picture"
        return 200, "text/plain", b"the words of a text"            # a text's 'Text' part - never asked for
    m = re.search(r"/recording/(\d+)/content$", u.path)
    if m:
        r = m.group(1)
        if r == "558" and night == 1: return 503, "application/json", b'{"errorCode":"CMN-211"}'
        if r == "559": return 500, "application/json", b'{"errorCode":"CMN-201"}'
        return 200, "audio/mpeg", b"ID3 recording " + r.encode()
    return 404, "application/json", b"{}"


FAKES = []


class FakeRC:
    """the http stand-in ringcentral_api.Client calls: (method, url, headers, body) -> (status, headers, body)"""
    def __init__(self, night=1, ringsense="ok", refuse=False):
        self.night, self.mode, self.refuse = night, ringsense, refuse
        self.acct = account(night); self.calls = []; self.ok_media = []; FAKES.append(self)

    def _page(self, q, records):
        one = lambda k, d: (q.get(k) or [d])[0]
        lo, hi = one("dateFrom", ""), one("dateTo", "9999")
        records = [r for r in records if lo <= rp._norm(r.get("creationTime") or r.get("startTime")) < hi]
        n = int(one("page", "1")); size = 2                     # small pages: the paging is followed
        nav = {"nextPage": {"uri": "next"}} if n * size < len(records) else {}
        return 200, {}, json.dumps({"records": records[(n - 1) * size:n * size], "navigation": nav}).encode()

    def _find(self, rid):
        for k in ("Fax", "VoiceMail", "SMS", "calls"):
            for r in self.acct[k]:
                if str(r["id"]) == rid: return r
        return None

    def __call__(self, method, url, headers=None, body=None):
        self.calls.append((method, url))
        u = urllib.parse.urlparse(url); q = urllib.parse.parse_qs(u.query)
        if u.path == "/restapi/oauth/token": return 200, {}, b'{"access_token":"TOKEN-xyz","expires_in":3600}'
        if u.netloc == "media.ringcentral.com":
            st, ct, data = content(url, self.night)
            if st == 200: self.ok_media.append(url)
            return st, {"Content-Type": ct}, data
        if u.netloc != "platform.ringcentral.com": return 599, {}, b""
        if u.path == "/restapi/v1.0/account/~/extension":
            recs = [{"id": 101, "type": "User"}, {"id": 102, "type": "Department"}, {"id": 103, "type": "ParkLocation"}]
            if self.refuse: recs.append({"id": 104, "type": "User"})
            return 200, {}, json.dumps({"records": recs, "navigation": {}}).encode()
        m = re.match(r"^/restapi/v1\.0/account/~/extension/(\d+)/message-store$", u.path)
        if m:
            if m.group(1) == "102": return 404, {}, b'{"errorCode":"CMN-102","message":"Resource for parameter [extensionId] is not found"}'
            if m.group(1) == "104": return 403, {}, b'{"errorCode":"CMN-408","message":"In order to call this API endpoint, user needs to have [ReadMessages] permission"}'
            if m.group(1) != "101": return 500, {}, b'{"errorCode":"CMN-201"}'
            wanted = q.get("availability") or ["Alive"]
            return self._page(q, [r for r in self.acct[(q.get("messageType") or [""])[0]] if r["availability"] in wanted])
        m = re.match(r"^/restapi/v1\.0/account/~/extension/(\d+)/message-store/([^/]+)$", u.path)
        if m:
            r = self._find(urllib.parse.unquote(m.group(2)))
            return (200, {}, json.dumps(r).encode()) if r and m.group(1) == "101" and r.get("type") != "Voice" else (404, {}, b'{"errorCode":"CMN-102"}')
        if u.path == "/restapi/v1.0/account/~/call-log": return self._page(q, self.acct["calls"])
        m = re.match(r"^/restapi/v1\.0/account/~/call-log/([^/]+)$", u.path)
        if m:
            r = self._find(urllib.parse.unquote(m.group(1)))
            return (200, {}, json.dumps(r).encode()) if r and r.get("type") == "Voice" else (404, {}, b'{"errorCode":"CMN-102"}')
        m = re.match(r"^/ai/ringsense/v1/public/accounts/~/domains/pbx/records/([^/]+)/insights$", u.path)
        if m:
            if self.mode == "403": return 403, {}, b'{"errorCode":"CMN-401"}'
            ok = {"555", "558"} | ({"557"} if self.night == 2 else set())
            if m.group(1) in ok: return 200, {}, json.dumps({"summary": "invented notes of recording " + m.group(1)}).encode()
            return 404, {}, b'{"errorCode":"CMN-102"}'
        return 404, {}, b"{}"


class FakeStore:
    """stands in for rp.NeonStore: documents kept the way neon_db.py load-docs keeps them (the body and the SHA-256 of the same dump), the
    same answers to the same questions"""
    def __init__(self, hipaa=True):
        self.docs = {}; self.settings = {"hipaa_enabled": "true" if hipaa else "false"}

    def ready(self): return self.settings.get("hipaa_enabled") == "true"

    def progress(self):
        try: v = json.loads(self.settings.get(rp.PROGRESS_KEY) or "{}")
        except ValueError: v = {}
        return v if isinstance(v, dict) else {}

    def save_progress(self, p): self.settings[rp.PROGRESS_KEY] = rp._dumps(p)

    def load(self, source, folder):
        if not self.ready(): raise rp.StoreError("neon: load-docs failed (neon_db: REFUSED to load)")
        n = [0, 0, 0]
        for root, dirs, files in os.walk(folder):
            rel = os.path.relpath(root, folder).replace(os.sep, "/")
            if rel == ".": continue
            for f in sorted(files):
                if not f.endswith(".json"): continue
                text = open(os.path.join(root, f), encoding="utf-8").read()
                if "\\u0000" in text: raise rp.StoreError("neon: load-docs failed (neon_db: unsupported Unicode escape sequence)")   # Postgres jsonb
                body = json.loads(text); h = rp._doc_sha(body); k = (source, rel, f[:-5]); old = self.docs.get(k)
                if old and old[1] == h: n[2] += 1; continue
                n[0 if old is None else 1] += 1; self.docs[k] = (body, h)
        return tuple(n)

    def shas(self, source, coll, ids): return {i: self.docs[(source, coll, i)][1] for i in ids if (source, coll, i) in self.docs}

    def _bodies(self, coll): return [(k[2], v[0]) for k, v in self.docs.items() if k[0] == rp.SOURCE and k[1] == coll]

    def known(self, coll, ids):
        keys = ("state", "tries", "files", "first_seen", "ai_none", "transcript", "ai", "chart")
        return {did: dict({"id": did}, **{k: b.get(k) for k in keys}) for did, b in self._bodies(coll) if did in ids}

    def unfinished(self, coll, limit, ai_retry=False):
        bs = [b for _, b in self._bodies(coll) if b.get("state") in ("incomplete", "pending") or (ai_retry and b.get("ai") == "skipped")]
        return sorted(bs, key=lambda b: str(b.get("at") or ""))[:limit]

    def item(self, coll, rid): return (self.docs.get((rp.SOURCE, coll, rid)) or (None,))[0]

    def pieces(self, coll, name, parts):
        want = {"%s.%d" % (name, i) for i in range(1, int(parts) + 1)}
        ps = [b for k, (b, _) in self.docs.items() if k[0] == rp.FILES and k[1] == coll and k[2] in want]
        return [[b["part"], b["parts"], b["file_sha256"], b["b64"]] for b in sorted(ps, key=lambda b: int(b["part"]))]

    def doc_ids(self, coll): return {did for did, _ in self._bodies(coll)}
    def doc(self, kind, rid): return self.item(rp.COLL[kind], str(rid)) or {}


class RealStore(rp.NeonStore):
    """the helper's own NeonStore against the CCM_TEST_PG database, with two questions for the checks"""
    def doc_ids(self, coll):
        return set(self.one("select json_agg(doc_id) from raw.documents where source = '%s' and collection = '%s'" % (rp.SOURCE, coll)) or [])
    def doc(self, kind, rid): return self.item(rp.COLL[kind], str(rid)) or {}


SEQ = [0]
def fresh_store():
    SEQ[0] += 1
    if not REAL: return FakeStore()
    tag = "ccmt%d_%d" % (os.getpid(), SEQ[0])
    rp.SOURCE, rp.FILES, rp.PROGRESS_KEY = tag, tag + "_files", tag + "_progress"
    return RealStore()


OUTS = []
def run(argv, fake, store, clock=None, now=N1, log=None):
    rp.NOW = lambda: now
    buf = log if log is not None else io.StringIO()
    with contextlib.redirect_stdout(buf): code = rp.main(argv, http=fake, sleep=lambda s: None, clock=clock or (lambda: 0.0), store=store)
    out = buf.getvalue(); OUTS.append(out)
    return code, out


def media(fake): return [u for m, u in fake.calls if "media.ringcentral.com" in u]
def asked_ai(fake): return [u.split("/records/")[1].split("/")[0] for m, u in fake.calls if "/ai/ringsense/" in u]
def total(store): return sum(len(store.doc_ids(c)) for c in rp.COLL.values())
def roles(d): return sorted(str(f.get("role")) for f in d.get("files") or [])


if REAL:
    try: ok = RealStore().ready()
    except rp.StoreError as e: ok = False; print("CCM_TEST_PG: " + e.line)
    if not ok:
        print("CCM_TEST_PG: run `python3 tools/db/neon_db.py init` and `set --key hipaa_enabled --value true` on the THROW-AWAY database first")
        sys.exit(1)

# ---------------------------------------------------------------- NeonStore's own reading (a stand-in for neon_db.py's process)
class Runner:
    def __init__(self, answers): self.answers = list(answers); self.seen = []
    def __call__(self, args): self.seen.append(list(args)); return self.answers.pop(0)
s = rp.NeonStore(Runner([(0, '[["{\\"a\\": 1}"]]\n', ""), (0, "[[[1, 2]]]\n", ""), (0, "[]\n", "")]))
check("Neon's answer is read whether a JSON cell comes as text (the HTTPS route) or as JSON (psycopg / pg8000); no row is nothing",
      s.one("select 1") == {"a": 1} and s.one("select 1") == [1, 2] and s.one("select 1") is None)
s = rp.NeonStore(Runner([(0, "neon load-docs via psycopg: ccm -> 4 document(s) in 1 collection(s) [faxes] -> 3 new, 1 updated, 0 unchanged (2 KB, 9 ms)\n", ""),
                         (0, "something else\n", "")]))
ok1 = s.load("ccm", WS) == (3, 1, 0)
try: s.load("ccm", WS); ok2 = False
except rp.StoreError: ok2 = True
check("load-docs' counts are read; an answer without them stops the run", ok1 and ok2)
check("only neon_db.py's own reason is repeated - never a driver's message, which can quote a document",
      rp._why("Traceback ...\nneon_db: REFUSED to load artifact documents of ccm - the database is not marked HIPAA-ready (ops.settings hipaa_enabled).", "").startswith("neon_db: REFUSED")
      and rp._why('psycopg.errors.InvalidTextRepresentation: invalid input syntax for type json DETAIL: Token "Doe" is invalid', "") == "python3 tools/db/neon_db.py health shows why"
      and rp._why("neon_db: chart 900001 refused", "") == "python3 tools/db/neon_db.py health shows why")
try: rp.NeonStore(Runner([])).known("faxes", ["bad'id"]); ok = False
except rp.StoreError: ok = True
check("a value that is not a RingCentral id never goes into a query", ok)

# ---------------------------------------------------------------- list: counts only, no Neon
neon_calls = []; real_process = rp._neon_process
rp._neon_process = lambda args: neon_calls.append(args) or (1, "", "")
fake = FakeRC(refuse=True)
code, out = run(["list", "--since", "2026-09-01", "--until", "2026-11-02"], fake, None)
rp._neon_process = real_process
check("list counts faxes both ways, deleted and erased ones, calls and their recordings", "fax 6 (4 received, 2 sent, 1 deleted in the app, not yet erased, "
      "1 erased (record only)" in out and "call 5 (4 recorded, 5 recording(s))" in out and "[list - nothing downloaded]" in out, out)
check("list downloads nothing and asks Neon nothing", not media(fake) and not asked_ai(fake) and not neon_calls, (media(fake), neon_calls))
check("a mailbox RingCentral refuses (403) is named and the run exits 7; what could be read was counted",
      code == 7 and "REFUSED by RingCentral - mailbox 104 (User) 403 CMN-408" in out and "NOT all of it could be read" in out, out)
check("an extension without a mailbox (404) is counted; a park location is not asked at all",
      "mailboxes: 1 read, 1 without one, 1 refused; 1 extension(s) of a type without a mailbox not asked" in out
      and not any("/extension/103/" in u for _, u in fake.calls), out)

# ---------------------------------------------------------------- fetch without a RingCentral key (12/11/2026: every daily firing until the key exists)
KEYS = ("RINGCENTRAL_CLIENT_ID", "RINGCENTRAL_CLIENT_SECRET", "RINGCENTRAL_JWT")
saved = {k: os.environ.pop(k) for k in KEYS if k in os.environ}       # the fake keys set above - back right after this run
try:
    nokey = not os.path.exists(os.path.join(WS, "secrets", "ringcentral.json")) and rp.rc.keys() is None
    fk = FakeRC(); asked = Runner([(0, '[["true"]]\n', ""), (0, "[[null]]\n", "")])   # a Neon that is up and HIPAA-ready, were it asked
    code, out = run(["fetch"], fk, rp.NeonStore(asked))
finally:
    os.environ.update(saved)
check("fetch without a RingCentral key ends at once: exit 4 and one line - its RESULT line, naming the missing key",
      nokey and code == 4 and len(out.splitlines()) == 1 and out.startswith("RESULT ringcentral_ccm fetch: exit=4;") and "no RingCentral key" in out
      and out.rstrip().endswith("- nothing was downloaded"), (nokey, code, out))
check("... without one RingCentral request and without asking Neon anything - the key is looked at before Neon",
      not fk.calls and not asked.seen, (fk.calls, asked.seen))

# ---------------------------------------------------------------- fetch refuses without a HIPAA-ready Neon
fake = FakeRC()
code, out = run(["fetch"], fake, rp.NeonStore(lambda args: (1, "", "neon_db: no path to the database (psycopg not installed; pg8000 not installed)")))
check("fetch downloads nothing when Neon cannot be reached (exit 8, not one RingCentral request)",
      code == 8 and not fake.calls and "nothing was downloaded" in out and "no path to the database" in out, out)
fake = FakeRC(); code, out = run(["fetch"], fake, FakeStore(hipaa=False))
check("... or when Neon is not marked HIPAA-ready", code == 8 and not fake.calls and "HIPAA-ready" in out, out)
codes = [run(a, FakeRC(), FakeStore())[0] for a in (["fetch", "--since", "2026-10-01"], ["fetch", "--kinds", "fax,email"], ["fetch", "--max-minutes", "0"])]
check("fetch keeps its own place (--since is for list), an unknown kind and --max-minutes 0 are usage errors", codes == [2, 2, 2], codes)
refused = lambda method, url, headers=None, body=None: (400, {}, b'{"error":"invalid_grant"}')
before = [run(["fetch"], FakeRC(), FakeStore(hipaa=False)), run(["fetch", "--max-minutes", "0"], FakeRC(), FakeStore()), run(["fetch"], refused, FakeStore())]
check("a fetch that ends before or at the sign-in (Neon not ready, a usage error, the sign-in refused) prints its RESULT line alone",
      [c for c, _ in before] == [8, 2, 5] and all(len(o.splitlines()) == 1 and o.startswith("RESULT ringcentral_ccm fetch: exit=") for _, o in before), before)
# a command line argparse cannot read (12/11/2026: it printed argparse's usage block and no RESULT line - the feed waits for that line)
err = io.StringIO(); fu = FakeRC(); asked = Runner([])
with contextlib.redirect_stderr(err): code, out = run(["fetch", "--max-minutes", "abc"], fu, rp.NeonStore(asked))
check("a command line argparse cannot read (fetch --max-minutes abc) ends with its RESULT line alone: exit 2 and argparse's reason, no usage block, "
      "nothing asked of RingCentral or Neon", code == 2 and len(out.splitlines()) == 1 and out.startswith("RESULT ringcentral_ccm fetch: exit=2;")
      and "argument --max-minutes: invalid float value: 'abc'" in out and not err.getvalue() and not fu.calls and not asked.seen, (code, out, err.getvalue(), asked.seen))
err = io.StringIO()
with contextlib.redirect_stderr(err):
    other = [run(a, FakeRC(), FakeStore()) for a in (["fetc"], [], ["list", "--since"], ["get", "--kind"], ["fetch", "--help"])]
lh = other[-1][1].splitlines()
check("... so do an unknown command, a missing command and an option without its value - the RESULT line names the command when there is one; "
      "--help prints the usage, then its RESULT line",
      [c for c, _ in other] == [2] * 5 and all(len(o.splitlines()) == 1 for _, o in other[:4]) and not err.getvalue()
      and [o.split(" exit=")[0] for _, o in other[:4]] == ["RESULT ringcentral_ccm:", "RESULT ringcentral_ccm:", "RESULT ringcentral_ccm list:", "RESULT ringcentral_ccm get:"]
      and len(lh) > 2 and lh[0].startswith("usage: ") and lh[-1] == "RESULT ringcentral_ccm fetch: exit=2; the usage was shown (--help) - nothing was done",
      (other, err.getvalue()))
typed = [run(a, FakeRC(), FakeStore()) for a in (["fetch", PATIENT], ["fetch", "--jwt", "invented-key-abcdefghijklmnopqrstuvwxyz"])]
check("argparse's reason is not repeated when it could quote a telephone number or a key typed by mistake",
      [c for c, _ in typed] == [2, 2] and all(o == "RESULT ringcentral_ccm fetch: exit=2; the command line is not one this helper reads (--help shows the usage)\n"
                                             for _, o in typed) and not any(PATIENT[2:] in o or "invented-key" in o for _, o in typed), typed)

# ---------------------------------------------------------------- night 1
store = fresh_store()
f1 = FakeRC(night=1)
code, out1 = run(["fetch"], f1, store)
check("night 1 ends 0 with one RESULT line and every item in Neon", code == 0 and out1.count("RESULT ringcentral_ccm fetch: exit=0") == 1
      and "into Neon: 17 item(s) (fax 6, call 5, voicemail 3, sms 3)" in out1, out1)
check("every item of every kind is one document", store.doc_ids("faxes") == {"11", "12", "13", "14", "15", "16"} and store.doc_ids("calls") == {"c-1", "c-2", "c-3", "c-4", "c-5"}
      and store.doc_ids("voicemails") == {"21", "22", "23"} and store.doc_ids("texts") == {"31", "32", "33"})
d = {k: store.doc("fax", k) for k in (11, 12, 13, 14, 15, 16)}
check("faxes received and sent are copied with their pages", d[11].get("state") == "complete" and d[11].get("file") == "11_a1.pdf" and d[11].get("pages") == 2
      and d[12].get("state") == "complete" and d[12].get("direction") == "Outbound", (d[11].get("state"), d[11].get("file")))
check("a fax that failed keeps RingCentral's status and error code; one deleted in the app is copied and says so",
      d[12].get("status") == "SendingFailed" and d[12].get("error_codes") == ["LineBusy"] and d[12].get("availability") == "Deleted")
check("a sent fax still queued and a fax under an hour old are pending", d[14].get("state") == "pending" and d[14].get("pending") == ["final status"]
      and d[16].get("state") == "pending" and d[16].get("pending") == ["settling"], (d[14].get("pending"), d[16].get("pending")))
check("a purged fax is recorded without files, given up at once and says why", d[15].get("state") == "final" and not d[15].get("files")
      and "erased by RingCentral" in json.dumps(d[15].get("missing")) and MEDIA % (15, 1) not in media(f1))
name13 = d[13].get("file") or ""
got = os.path.join(WS, "got13")
code, out = run(["get", "--kind", "fax", "--id", "13", "--out", got], None, store)
check("a TIFF fax larger than a piece is stored in 5 pieces and `get` puts it back together, SHA-256 checked",
      name13.endswith(".tif") and len(store.pieces("faxes", name13, 5)) == 5 and code == 0 and open(os.path.join(got, name13), "rb").read() == TIFF, (name13, out))
code, out = run(["get", "--kind", "fax", "--id", "99", "--out", got], None, store)
check("`get` of an item Neon does not hold says so", code == 2 and "Neon holds no such item" in out, out)
c = {k: store.doc("call", k) for k in ("c-1", "c-2", "c-3", "c-4", "c-5")}
check("every recording of a call is copied - each leg's - and each once", media(f1).count(RECORDING % "555") == 1 and media(f1).count(RECORDING % "556") == 1
      and c["c-1"].get("recording_files") == ["c-1_recording_555.mp3", "c-1_recording_556.mp3"] and c["c-1"].get("recorded") is True, c["c-1"].get("recording_files"))
check("RingSense notes are kept; none for an old recording (404 after 48 hours) is noted, not asked again",
      c["c-1"].get("ai_notes_files") == ["c-1_ai_notes_555.json"] and c["c-1"].get("ai_none") == ["556"] and c["c-1"].get("state") == "complete", c["c-1"].get("ai_notes_files"))
check("a new recording's notes not ready yet (404) leave the call pending", c["c-2"].get("state") == "pending" and c["c-2"].get("pending") == ["ai-notes"])
check("a call without a recording is complete with no file", c["c-3"].get("state") == "complete" and not c["c-3"].get("files") and c["c-3"].get("recorded") is False)
check("a recording that did not download (503, tried 4 times) leaves the call incomplete, counted once",
      c["c-4"].get("state") == "incomplete" and c["c-4"].get("tries") == 1 and "HTTP 503" in json.dumps(c["c-4"].get("missing"))
      and media(f1).count(RECORDING % "558") == 4 and c["c-5"].get("state") == "incomplete", c["c-4"].get("missing"))
v = {k: store.doc("voicemail", k) for k in (21, 22, 23)}
check("voicemail is copied with its audio, its length (from the audio) and RingCentral's transcription",
      v[21].get("state") == "complete" and v[21].get("duration") == 33 and "nurse at the facility" in (v[21].get("transcript") or "")
      and v[21].get("audio_file") == "21_a1.mp3" and v[21].get("transcription_status") == "Completed", (v[21].get("duration"), v[21].get("audio_file")))
check("a voicemail still being transcribed is pending", v[23].get("state") == "pending" and v[23].get("pending") == ["transcript"] and v[22].get("state") == "pending")
t = {k: store.doc("sms", k) for k in (31, 32, 33)}
check("a text keeps its words from the record - its 'Text' part is not fetched", t[31].get("state") == "complete" and t[31].get("text") == "Your appointment is tomorrow"
      and not t[31].get("files") and not any("/message-store/31/" in u or "/message-store/32/content/1" in u for u in media(f1)))
check("an MMS picture is kept; a file at an address that is not RingCentral's is never asked for (the key goes nowhere else)",
      roles(t[32]) == ["MmsAttachment"] and (t[32].get("files") or [{}])[0].get("name") == "32_a2.jpg" and not any("example.com" in u for _, u in f1.calls)
      and t[32].get("state") == "final" and "not a RingCentral address" in json.dumps(t[32].get("missing")), (t[32].get("files"), t[32].get("missing")))
check("a text that failed keeps its status and error code; its month is the Eastern one (9 PM October 31)",
      t[33].get("status") == "DeliveryFailed" and t[33].get("error_codes") == ["SMS-UP-410"] and t[33].get("month") == "2026-10" and t[33].get("at") == "2026-11-01T01:00:00Z")
check("a NUL character in a text (Postgres refuses it) is dropped, not left to block every run", t[33].get("text") == "Call us back please", repr(t[33].get("text")))
p = store.progress(); done = p.get("done") or {}
check("months with every item complete or final are marked copied, back to January 2023",
      all(m in done.get("fax", []) for m in ("2023-01", "2026-09", "2026-10")) and "2026-10" in done.get("sms", []) and "2026-09" in done.get("call", []), done.get("fax", [])[-3:])
check("a month with an item incomplete or pending is not marked; the current month never is",
      "2026-10" not in done.get("call", []) and "2026-10" not in done.get("voicemail", []) and not any("2026-11" in v_ for v_ in done.values()), {k: v_[-2:] for k, v_ in done.items()})
check("the recent pass is recorded in Neon for the next run", p.get("recent_until") == "2026-11-02T15:00:00Z" and (p.get("last_run") or {}).get("exit") == 0, p.get("recent_until"))
check("the result counts what is pending and incomplete and the history copied", "pending (something can still arrive" in out1
      and "2 incomplete, tried again by the next run: call c-4 (recording HTTP 503); call c-5 (recording HTTP 500)" in out1
      and "history (months fully copied back to 2023-01): fax complete" in out1, out1)

# ---------------------------------------------------------------- night 2
f2 = FakeRC(night=2)
code, out2 = run(["fetch"], f2, store, now=N2)
check("night 2 fetches only what is missing: the failed recordings and the transcription that came",
      code == 0 and sorted(set(media(f2))) == sorted({RECORDING % "558", RECORDING % "559", MEDIA % (23, 2)}), sorted(set(media(f2))))
check("night 2 asks RingSense only for the notes still pending", asked_ai(f2) == ["557"], asked_ai(f2))
d14, d16, c2, c4, c5 = store.doc("fax", 14), store.doc("fax", 16), store.doc("call", "c-2"), store.doc("call", "c-4"), store.doc("call", "c-5")
check("the pending items are finished: the fax sent, the notes ready, the recording copied",
      d14.get("state") == "complete" and d14.get("status") == "Sent" and d16.get("state") == "complete" and c2.get("state") == "complete"
      and c2.get("ai_notes_files") == ["c-2_ai_notes_557.json"] and c4.get("state") == "complete" and c4.get("recording_files") == ["c-4_recording_558.mp3"],
      (d14.get("state"), c2.get("state"), c4.get("state")))
check("a file that never comes is given up after the tries allowed, and the result names it",
      c5.get("state") == "final" and c5.get("tries") == 2 and "given up, copied without: call c-5 (recording HTTP 500)" in out2, (c5.get("state"), out2))
v22, v23 = store.doc("voicemail", 22), store.doc("voicemail", 23)
check("a voicemail's transcription that came later is fetched alone (the audio is not fetched again)",
      v23.get("state") == "complete" and "nurse" in (v23.get("transcript") or "") and MEDIA % (23, 1) not in media(f2))
check("an item RingCentral no longer has (404 by its id) is final, keeping what was copied",
      v22.get("state") == "final" and v22.get("files") and "no longer in RingCentral" in json.dumps(v22.get("missing")), v22.get("missing"))
done = store.progress().get("done") or {}
check("the months are marked once their items are complete or final - still never the current month",
      "2026-10" in done.get("call", []) and "2026-10" in done.get("voicemail", []) and not any("2026-11" in v_ for v_ in done.values()))
f3 = FakeRC(night=2); code, out3 = run(["fetch"], f3, store, now=N2)
check("a third run copies nothing again", code == 0 and not media(f3) and not asked_ai(f3) and "into Neon: 0 item(s)" in out3, out3)

# ---------------------------------------------------------------- stopped by --max-minutes, then resumed
store = fresh_store()
tick = [0.0]
def ticking(): tick[0] += 10.0; return tick[0]
fa = FakeRC(night=1); code_a, outa = run(["fetch", "--max-minutes", "1"], fa, store, clock=ticking)
n_a = total(store)
fb = FakeRC(night=1); code_b, outb = run(["fetch"], fb, store)
check("a run stopped by --max-minutes says so and keeps what it downloaded", code_a == 0 and "STOPPED at --max-minutes 1" in outa and 0 < n_a < 17, (n_a, outa))
check("the next run goes on and copies the rest - no file is downloaded twice", code_b == 0 and total(store) == 17
      and not set(fa.ok_media) & set(fb.ok_media) and fa.ok_media, (total(store), set(fa.ok_media) & set(fb.ok_media)))
la = outa.splitlines()
check("the lines after the passes of a run cut short say so; its RESULT line is still the last",
      len(la) == 5 and la[0].startswith("ringcentral_ccm fetch: started ") and "pass 3 of 3 (the history, month by month) cut short by --max-minutes" in la[3]
      and la[-1].startswith("RESULT ringcentral_ccm fetch: exit=0;"), la)

# ---------------------------------------------------------------- a piece that does not come back as sent
class Tamper:
    """spoils one piece on its way to Neon (as a broken transfer would)"""
    def __init__(self, inner): self.inner = inner; self.done = False
    def __getattr__(self, k): return getattr(self.inner, k)
    def load(self, source, folder):
        if source == rp.FILES and not self.done:
            for root, dirs, files in sorted(os.walk(folder)):
                for f in sorted(files):
                    pth = os.path.join(root, f); b = json.load(open(pth)); b["b64"] = base64.b64encode(b"not the fax").decode()
                    json.dump(b, open(pth, "w")); self.done = True; break
                if self.done: break
        return self.inner.load(source, folder)
store = fresh_store()
code, out = run(["fetch"], FakeRC(night=1), Tamper(store))
check("a piece Neon did not store as sent stops the run (exit 8) and its item is not marked copied",
      code == 8 and "did not come back as sent" in out and not store.doc("fax", 11), out)
code, out = run(["fetch"], FakeRC(night=1), store)
got = os.path.join(WS, "got11")
code_g, out_g = run(["get", "--kind", "fax", "--id", "11", "--out", got], None, store)
check("the next run copies it again and the file comes back whole", code == 0 and store.doc("fax", 11).get("state") == "complete"
      and code_g == 0 and open(os.path.join(got, "11_a1.pdf"), "rb").read() == b"%PDF-1.4 fax 11", (out, out_g))

# ---------------------------------------------------------------- RingSense refused, then asked again
store = fresh_store()
fr = FakeRC(night=1, ringsense="403"); code, out = run(["fetch"], fr, store)
check("RingSense refusing (403) three times in a row turns AI notes off - asked 3 times, named in the result",
      code == 0 and len(asked_ai(fr)) == 3 and "AI notes off (RingSense answered 403 3 times" in out and store.progress().get("ringsense_off") is True, (asked_ai(fr), out))
check("a call whose notes were not asked for says so", store.doc("call", "c-1").get("ai") == "skipped" and store.doc("call", "c-1").get("state") == "complete")
fr2 = FakeRC(night=1); code, out = run(["fetch"], fr2, store)
check("while AI notes are off, RingSense is not asked", not asked_ai(fr2) and "AI notes off" in out, asked_ai(fr2))
fr3 = FakeRC(night=1); code, out = run(["fetch", "--ringsense-retry"], fr3, store)
c1, c2 = store.doc("call", "c-1"), store.doc("call", "c-2")
check("--ringsense-retry asks again - for calls of earlier months and of the recent days",
      c1.get("ai") == "asked" and c1.get("ai_notes_files") == ["c-1_ai_notes_555.json"] and c2.get("ai") == "asked" and "557" in asked_ai(fr3)
      and "AI notes off" not in out and not store.progress().get("ringsense_off"), (c1.get("ai"), c2.get("ai"), asked_ai(fr3)))

# ---------------------------------------------------------------- what the log shows while a run goes on (12/11/2026)
class LogFile(io.StringIO):
    """stands in for the log file the daily feed reads while a run goes on: .flushed holds what had reached the file at each flush -
    anything printed after the last flush is still in the buffer, out of the feed's sight"""
    def __init__(self): super().__init__(); self.flushed = [""]
    def flush(self): super().flush(); self.flushed.append(self.getvalue())


class Watch:
    """the http stand-in, noting what the log showed when each request went out"""
    def __init__(self, inner, log): self.inner, self.log, self.seen = inner, log, []
    def __call__(self, method, url, headers=None, body=None):
        self.seen.append((method, self.log.flushed[-1])); return self.inner(method, url, headers, body)


log = LogFile(); fw = Watch(FakeRC(night=1), log)
code, outw = run(["fetch"], fw, fresh_store(), log=log)
lw = outw.splitlines()
first_get = next((shown for m, shown in fw.seen if m == "GET"), None)
check("a fetch that signed in starts its log with one line, flushed - the log shows it before the copy's first request, not before the sign-in",
      code == 0 and lw[:1] == ["ringcentral_ccm fetch: started 2026-11-02T15:00:00Z - the RESULT line comes at the end"] and fw.seen[:1] == [("POST", "")]
      and first_get == lw[0] + "\n", (lw[:1], fw.seen[:1], first_get))
m3 = re.search(r"in Neon so far: (\d+) item\(s\).*?; (\d+) more waiting to be sent", lw[3] if len(lw) > 3 else "")
check("after each of the three passes one line of counts so far, flushed at once (in Neon + still waiting = the 17 items); the RESULT line is the last",
      len(lw) == 5 and [l.split(" - ")[0] for l in lw[1:4]] == ["ringcentral_ccm fetch: pass 1 of 3 (the recent days) done",
                                                            "ringcentral_ccm fetch: pass 2 of 3 (items still pending or incomplete) done",
                                                            "ringcentral_ccm fetch: pass 3 of 3 (the history, month by month) done"]
      and all("\n".join(lw[:i + 1]) + "\n" in log.flushed for i in (1, 2, 3)) and bool(m3) and int(m3.group(1)) + int(m3.group(2)) == 17
      and lw[-1].startswith("RESULT ringcentral_ccm fetch: exit=0;") and "into Neon: 17 item(s)" in lw[-1], lw)

# ---------------------------------------------------------------- what is printed, what is asked
allout = "".join(OUTS)
check("nothing printed carries a telephone number, the key or the token",
      not any(n in allout for n in NUMBERS) and not any(x in allout for x in ("S3CRET", "TOKEN-xyz", "csecret")), [n for n in NUMBERS if n in allout])
check("every run printed exactly one RESULT line", all(o.count("RESULT ringcentral_ccm") == 1 for o in OUTS), [o for o in OUTS if o.count("RESULT ringcentral_ccm") != 1][:1])
check("every request but the sign-in is a GET - nothing in RingCentral is changed or deleted",
      all(m == "GET" for f in FAKES for m, u in f.calls if not u.endswith("/restapi/oauth/token")))
kept = json.dumps([store.doc("call", "c-1"), store.doc("fax", 13)])
check("the key and the token are in no document kept in Neon", "TOKEN-xyz" not in kept and "S3CRET" not in kept)

print("\ntest_ringcentral_ccm_pull: %d checks, %d failed%s" % (RAN[0], len(FAILS), " (Neon: a real Postgres via neon_db.py)" if REAL else ""))
sys.exit(1 if FAILS else 0)
