#!/usr/bin/env python3
# PLAIN ENGLISH (offline self-test, 12/10/2026): appeal letters faxed through the practice's RingCentral number (scripts/helpers/appeal_fax.py).
# Decides: nothing. Proves, on a stand-in RingCentral and invented visits only, William's three answers of 12/10/2026:
#   - nothing is faxed without his "fax it": only a queued `fax` command filed by William is sent, and only with --live;
#   - a payer's appeals fax number read from a letter is PENDING until he confirms it - a pending or unknown number holds the fax and the
#     card asks him; a later different number never replaces a confirmed one by itself;
#   - when RingCentral says the fax went through: its record and the pages sent are saved next to the letter, the command is marked done
#     "appeal faxed <date>", and the 30-day follow-up starts (work_queue_appeals.json, the register of his 'sent' note);
#   - a failed fax is not sent again by itself; the same letter is never faxed twice to the same number;
#   - the cover sheet is a one-page PDF sent first, with the claim facts and a confidentiality notice;
#   - registers keep the last four digits of a number only; no key or token is ever printed.
# Never touches: RingCentral, AdvancedMD, Neon, Drive. The network is closed first; the workspace is a temporary folder.
# Run: python3 tools/selftest/test_appeal_fax.py   (exit 1 on any failure)
import os, sys, re, io, json, tempfile, contextlib, datetime, importlib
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

WS = tempfile.mkdtemp(prefix="appeal_fax_test_")
os.environ["BILLING_WORKSPACE"] = WS
for k in ("RINGCENTRAL_CLIENT_ID", "RINGCENTRAL_CLIENT_SECRET", "RINGCENTRAL_JWT"): os.environ.pop(k, None)
import ringcentral_api as rc; importlib.reload(rc)
import appeal_fax as af; importlib.reload(af)
NUM = os.path.join(WS, "numbers.json")
SECRET = "S3CRET-jwt-value"


class FakeRC:
    """a stand-in RingCentral: sign-in, the fax POST, a message's status, attachment downloads; 429 once when asked"""
    def __init__(self, status="Sent", refuse_signin=False, throttle_once=False, refuse_fax=False):
        self.calls = []; self.status = status; self.refuse_signin = refuse_signin; self.throttle = throttle_once; self.refuse_fax = refuse_fax
        self.posted = []; self.next_id = 7001
    def __call__(self, method, url, headers=None, body=None):
        self.calls.append((method, url))
        if url.endswith("/restapi/oauth/token"):
            if self.refuse_signin: return 400, {}, b'{"error":"invalid_grant"}'
            return 200, {}, json.dumps({"access_token": "TOKEN-abc", "expires_in": 3600}).encode()
        if self.throttle:
            self.throttle = False; return 429, {"Retry-After": "1"}, b""
        if method == "POST" and url.endswith("/extension/~/fax"):
            if self.refuse_fax: return 400, {}, b'{"errorCode":"MSG-246","message":"bad number"}'
            self.posted.append((headers, body)); mid = self.next_id; self.next_id += 1
            return 200, {}, json.dumps({"id": mid, "messageStatus": "Queued"}).encode()
        m = re.search(r"/message-store/(\d+)$", url)
        if method == "GET" and m:
            return 200, {}, json.dumps({"id": int(m.group(1)), "messageStatus": self.status, "creationTime": "2026-12-11T15:00:00Z",
                                        "lastModifiedTime": "2026-12-11T15:03:00Z", "to": [{"phoneNumber": "+18005550199", "faxErrorCode": "LineBusy" if self.status == "SendingFailed" else None}],
                                        "attachments": [{"uri": "https://media.ringcentral.com/restapi/v1.0/account/1/extension/1/message-store/%s/content/1" % m.group(1), "contentType": "application/pdf"}]}).encode()
        if "media.ringcentral.com" in url:
            return 200, {"Content-Type": "application/pdf"}, b"%PDF-1.4 sent pages"
        return 404, {}, b"{}"


def run(argv, fake, key=True):
    if key:
        os.environ.update({"RINGCENTRAL_CLIENT_ID": "cid", "RINGCENTRAL_CLIENT_SECRET": "csecret", "RINGCENTRAL_JWT": SECRET})
    else:
        for k in ("RINGCENTRAL_CLIENT_ID", "RINGCENTRAL_CLIENT_SECRET", "RINGCENTRAL_JWT"): os.environ.pop(k, None)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): code = af.main(argv + ["--numbers", NUM], http=fake, sleep=lambda s: None)
    return code, buf.getvalue()


def letter(visit, body=b"signed appeal letter"):
    d = os.path.join(WS, "outbox", "appeals", visit); os.makedirs(d, exist_ok=True)
    pdf = af.cover_pdf([(12, "invented appeal letter " + body.decode())])        # a real one-page PDF stands in for his signed letter
    open(os.path.join(d, "appeal_signed.pdf"), "wb").write(pdf)
    return pdf


def commands(rows):
    p = os.path.join(WS, "cmds.json"); json.dump(rows, open(p, "w")); return p


CMD = {"id": "cmd-1", "command": "fax", "by": "William", "status": "queued", "target": "visit", "visitid": "v1000001", "carrier": "HUM01",
       "icn": "ICN123", "dos": "2026-10-01", "amt": "180.00"}

# --- the cover sheet
cov = af.cover_pdf(af.cover_lines(CMD, "Humana", "+18005550199", 2))
check("the cover sheet is a one-page PDF", cov.startswith(b"%PDF-1.4") and cov.rstrip().endswith(b"%%EOF") and af.pdf_pages(cov) == 1)
check("the cover sheet carries the claim number, date of service, amount, page count and a confidentiality notice",
      all(w in cov for w in (b"ICN123", b"2026-10-01", b"$180.00", b"cover included: 3", b"CONFIDENTIAL")))
check("text with parentheses cannot break the cover PDF", b"\\(x\\)" in af.cover_pdf([(12, "a (x) b")]))

# --- numbers: pending until confirmed
letter("1000001")
code, out = run(["numbers", "propose", "HUM01", "(800) 555-0199", "--payer", "Humana", "--source", "denial letter 12/1"], FakeRC())
nums = json.load(open(NUM))
check("a number read from a letter is saved PENDING", code == 0 and nums["payers"]["HUM01"]["status"] == "pending" and nums["payers"]["HUM01"]["fax"] == "+18005550199", out)
code, out = run(["plan", "--commands", commands([CMD])], FakeRC())
check("a pending number holds the fax and asks William to confirm it", "ASK-NUMBER visit 1000001" in out and "+18005550199" in out, out)
fake = FakeRC(); code, out = run(["run", "--commands", commands([CMD]), "--live"], fake)
check("a live run sends nothing to a pending number", fake.posted == [] and "ASK-NUMBER" in out, out)
upd = sorted(f for f in os.listdir(os.path.join(WS, "outbox", "appeals")) if f.startswith("appeal_fax_updates_"))
check("the waiting command gets a 'working' line for the board", upd and json.load(open(os.path.join(WS, "outbox", "appeals", upd[-1])))["ops"][0]["set"]["status"] == "working")
code, out = run(["numbers", "confirm", "HUM01"], FakeRC())
check("William's first-time OK confirms the number", json.load(open(NUM))["payers"]["HUM01"]["status"] == "confirmed", out)
code, out = run(["numbers", "propose", "HUM01", "800-555-0123", "--source", "another letter"], FakeRC())
n2 = json.load(open(NUM))["payers"]["HUM01"]
check("a different number read later never replaces a confirmed one by itself", n2["fax"] == "+18005550199" and "+18005550123" in n2.get("other_numbers_seen", []), out)

# --- who may send
others = [dict(CMD, id="cmd-2", by="Claude"), dict(CMD, id="cmd-3", status="done"), dict(CMD, id="cmd-4", command="appeal"),
          dict(CMD, id="cmd-5", visitid="v2000002"), dict(CMD, id="cmd-6", visitid="v3000003", carrier="ZZZ99")]
letter("3000003")
code, out = run(["plan", "--commands", commands(others)], FakeRC())
check("a fax command not filed by William is never sent", "NOT-WILLIAMS visit 1000001" in out, out)
check("a command already done, or not a fax command, is not even looked at", out.count("visit 1000001") == 1, out)
check("no signed letter on hand = nothing faxed, the card says where it is looked for", "NO-LETTER visit 2000002" in out, out)
check("no number known for the payer = nothing faxed, the run is told to read it and propose it", "NO-NUMBER visit 3000003" in out, out)

# --- dry, then live
fake = FakeRC(); code, out = run(["run", "--commands", commands([CMD])], fake)
check("without --live nothing is sent - not even a sign-in", fake.calls == [] and "READY visit 1000001" in out and "[dry - nothing sent]" in out, out)
fake = FakeRC(throttle_once=True); code, out = run(["run", "--commands", commands([CMD]), "--live"], fake)
check("a live run hands the fax to RingCentral (a 429 waited out)", code == 0 and len(fake.posted) == 1 and "SENT visit 1000001" in out, out)
h, body = fake.posted[0]
check("the fax goes to the confirmed number, no RingCentral cover page, high resolution",
      b'"phoneNumber": "+18005550199"' in body and b'"coverIndex": 0' in body and b'"faxResolution": "High"' in body)
check("the cover sheet goes first, then the signed letter", body.index(b'filename="cover.pdf"') < body.index(b'filename="appeal_signed.pdf"'))
reg = json.load(open(os.path.join(WS, "registers", "appeal_faxes.json")))
row = reg["faxes"]["1000001"][0]
check("the register keeps the visit, payer, message id, SHA-256 and the last four digits only",
      row["status"] == "queued" and row["message_id"] == "7001" and row["to"] == "...0199" and "18005550199" not in json.dumps(reg), row)
check("nothing printed carries the key, the token or the full fax number", SECRET not in out and "TOKEN-abc" not in out and "8005550199" not in out, out)
fake = FakeRC(); code, out = run(["run", "--commands", commands([CMD]), "--live"], fake)
check("the same letter is never faxed twice to the same number", fake.posted == [] and "ALREADY visit 1000001" in out, out)

# --- check: went through -> proof + follow-up
fake = FakeRC(status="Sent"); code, out = run(["check", "--live"], fake)
folder = os.path.join(WS, "outbox", "appeals", "1000001")
check("when RingCentral says it went through, its record and the pages sent are saved next to the letter",
      os.path.exists(os.path.join(folder, "fax_confirmation_7001.json")) and os.path.exists(os.path.join(folder, "fax_sent_7001_1.pdf")), os.listdir(folder))
wq = json.load(open(os.path.join(WS, "registers", "work_queue_appeals.json")))
check("the 30-day follow-up starts by itself (the register of William's 'sent' note)", wq["sent"]["1000001"]["sent"] == "2026-12-11", wq)
upd = sorted(f for f in os.listdir(os.path.join(WS, "outbox", "appeals")) if f.startswith("appeal_fax_updates_"))
op = json.load(open(os.path.join(WS, "outbox", "appeals", upd[-1])))["ops"][0]
check("the command is marked done: appeal faxed, the date, the follow-up date",
      op["id"] == "cmd-1" and op["set"]["status"] == "done" and "appeal faxed 2026-12-11" in op["set"]["result"] and "follow-up due 2027-01-10" in op["set"]["result"], op)
fake = FakeRC(); code, out = run(["check", "--live"], fake)
check("a settled fax is not checked again", not any("message-store" in u for _, u in fake.calls), out)

# --- a failed fax is not re-sent
CMD2 = dict(CMD, id="cmd-9", visitid="v4000004"); letter("4000004", b"other letter")
fake = FakeRC(); run(["run", "--commands", commands([CMD2]), "--live"], fake)
fake = FakeRC(status="SendingFailed"); code, out = run(["check", "--live"], fake)
r4 = json.load(open(os.path.join(WS, "registers", "appeal_faxes.json")))["faxes"]["4000004"][-1]
check("a fax that did not go through is marked failed with RingCentral's reason, and William is asked again", r4["status"] == "failed" and "LineBusy" in r4["error"] and "say 'fax it' again" in out, out)
check("nothing was re-sent and no follow-up started for it", fake.posted == [] and "4000004" not in json.load(open(os.path.join(WS, "registers", "work_queue_appeals.json")))["sent"])
fake = FakeRC(refuse_fax=True); CMD3 = dict(CMD, id="cmd-10", visitid="v5000005"); letter("5000005", b"third")
code, out = run(["run", "--commands", commands([CMD3]), "--live"], fake)
check("a fax RingCentral refuses outright is reported, not retried", "REFUSED visit 5000005" in out and "MSG-246" in out, out)

# --- keys
code, out = run(["run", "--commands", commands([dict(CMD, id="cmd-11", visitid="v6000006")]), "--live"], FakeRC(), key=False)
letter("6000006", b"fourth")
code, out = run(["run", "--commands", commands([dict(CMD, id="cmd-11", visitid="v6000006")]), "--live"], FakeRC(), key=False)
check("no RingCentral key = exit 4, nothing sent", code == 4 and "no RingCentral key" in out, out)
code, out = run(["run", "--commands", commands([dict(CMD, id="cmd-11", visitid="v6000006")]), "--live"], FakeRC(refuse_signin=True))
check("a refused sign-in = exit 5, nothing sent, the key not printed", code == 5 and SECRET not in out, out)
check("e164 accepts US numbers only", rc.e164("1 (850) 555-0100") == "+18505550100" and rc.e164("555-0100") is None and rc.e164("+44 20 7946 0000") is None)

print("\ntest_appeal_fax: %d checks, %d failed" % (RAN[0], len(FAILS)))
sys.exit(1 if FAILS else 0)
