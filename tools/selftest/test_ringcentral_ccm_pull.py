#!/usr/bin/env python3
# PLAIN ENGLISH (offline self-test, 12/10/2026): copying the practice's RingCentral history for CCM (scripts/helpers/ringcentral_ccm_pull.py).
# Decides: nothing. Proves, on a stand-in RingCentral account with invented messages only:
#   - `list` counts what is there and downloads nothing;
#   - `fetch` copies faxes (both directions) with their PDFs, the whole call log with recordings (--recordings) and AI notes where the plan
#     has them (--ringsense; a 403 is counted, not an error), voicemail with audio and transcription, and texts - for every extension, an
#     extension without a message store (404) skipped;
#   - each item is copied once (a second fetch copies nothing new) and a run stopped by --max-minutes keeps what it copied;
#   - the register holds ids, files and SHA-256 only - no telephone number; nothing printed carries a number or the key;
#   - `docs` writes Neon documents per collection (faxes, calls, voicemails, texts); a call / voicemail / text is matched to a chart only by
#     a number of ONE chart, a number shared by two charts matches nobody, and a fax is never matched by its number;
#   - every request but the sign-in is a GET (nothing is changed or deleted in RingCentral).
# Never touches: RingCentral, Neon, Drive. The network is closed first; the workspace is a temporary folder.
# Run: python3 tools/selftest/test_ringcentral_ccm_pull.py   (exit 1 on any failure)
import os, sys, re, io, json, tempfile, contextlib, importlib, urllib.parse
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

WS = tempfile.mkdtemp(prefix="rc_ccm_test_")
os.environ["BILLING_WORKSPACE"] = WS
os.environ.update({"RINGCENTRAL_CLIENT_ID": "cid", "RINGCENTRAL_CLIENT_SECRET": "csecret", "RINGCENTRAL_JWT": "S3CRET-jwt"})
import ringcentral_api as rc; importlib.reload(rc)
import ringcentral_ccm_pull as rp; importlib.reload(rp)
PATIENT = "+18505550100"; SHARED = "+18505550177"; FACILITY_FAX = "+18505550111"; PRACTICE = "+18886982714"
MEDIA = "https://media.ringcentral.com/restapi/v1.0/account/1/extension/%s/message-store/%s/content/%d"


def msgs(ext, mtype):
    if ext == "102": return []
    if mtype == "Fax":
        return [{"id": 11, "type": "Fax", "direction": "Inbound", "creationTime": "2026-10-07T13:00:00Z", "faxPageCount": 2, "messageStatus": "Received",
                 "from": {"phoneNumber": FACILITY_FAX}, "to": [{"phoneNumber": PRACTICE}], "attachments": [{"uri": MEDIA % (ext, 11, 1), "contentType": "application/pdf"}]},
                {"id": 12, "type": "Fax", "direction": "Outbound", "creationTime": "2026-10-08T13:00:00Z", "faxPageCount": 3, "messageStatus": "Sent",
                 "from": {"phoneNumber": PRACTICE}, "to": [{"phoneNumber": "+18005550199"}], "attachments": [{"uri": MEDIA % (ext, 12, 1), "contentType": "application/pdf"}]}]
    if mtype == "VoiceMail":
        return [{"id": 21, "type": "VoiceMail", "direction": "Inbound", "creationTime": "2026-10-09T13:00:00Z", "vmDuration": 33, "from": {"phoneNumber": PATIENT},
                 "attachments": [{"uri": MEDIA % (ext, 21, 1), "contentType": "audio/mpeg"}, {"uri": MEDIA % (ext, 21, 2), "contentType": "text/plain"}]}]
    if mtype == "SMS":
        return [{"id": 31, "type": "SMS", "direction": "Outbound", "creationTime": "2026-10-10T13:00:00Z", "subject": "Your appointment is tomorrow",
                 "from": {"phoneNumber": PRACTICE}, "to": [{"phoneNumber": SHARED}]}]
    return []


CALLS = [{"id": "c-1", "startTime": "2026-10-21T14:00:00Z", "duration": 312, "direction": "Inbound", "type": "Voice", "result": "Accepted",
          "from": {"phoneNumber": PATIENT}, "to": {"phoneNumber": PRACTICE},
          "recording": {"id": "555", "contentUri": "https://media.ringcentral.com/restapi/v1.0/account/1/recording/555/content"}},
         {"id": "c-2", "startTime": "2026-10-22T14:00:00Z", "duration": 60, "direction": "Outbound", "type": "Voice", "result": "Call connected",
          "from": {"phoneNumber": PRACTICE}, "to": {"phoneNumber": SHARED}}]


class FakeRC:
    def __init__(self): self.calls = []
    def __call__(self, method, url, headers=None, body=None):
        self.calls.append((method, url))
        u = urllib.parse.urlparse(url); q = dict(urllib.parse.parse_qsl(u.query))
        if u.path == "/restapi/oauth/token": return 200, {}, b'{"access_token":"TOKEN-xyz"}'
        if u.path == "/restapi/v1.0/account/~/extension":
            return 200, {}, json.dumps({"records": [{"id": 101, "type": "User"}, {"id": 102, "type": "User"}, {"id": 103, "type": "ParkLocation"}], "navigation": {}}).encode()
        m = re.match(r"/restapi/v1.0/account/~/extension/(\d+)/message-store$", u.path)
        if m:
            if m.group(1) == "103": return 404, {}, b'{"errorCode":"CMN-102"}'
            return 200, {}, json.dumps({"records": msgs(m.group(1), q.get("messageType")), "navigation": {}}).encode()
        if u.path == "/restapi/v1.0/account/~/call-log":
            page = int(q.get("page", 1))
            return 200, {}, json.dumps({"records": [CALLS[page - 1]], "navigation": {"nextPage": {"uri": "x"}} if page == 1 else {}}).encode()
        if "/ai/ringsense/" in u.path: return 403, {}, b'{"errorCode":"FeatureNotAvailable"}'
        if u.netloc == "media.ringcentral.com":
            if u.path.endswith("/content/2"): return 200, {"Content-Type": "text/plain"}, b"Hi this is the nurse at the facility about medications"
            if "/recording/" in u.path: return 200, {"Content-Type": "audio/mpeg"}, b"ID3 recording"
            if "/message-store/21/" in u.path: return 200, {"Content-Type": "audio/mpeg"}, b"ID3 voicemail"
            return 200, {"Content-Type": "application/pdf"}, b"%PDF-1.4 fax"
        return 404, {}, b"{}"


def run(argv, fake, clock=None):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): code = rp.main(argv + ["--pause", "0"], http=fake, sleep=lambda s: None, clock=clock)
    return code, buf.getvalue()


fake = FakeRC(); code, out = run(["list", "--since", "2026-10-01", "--until", "2026-10-31"], fake)
check("list counts what is there and downloads nothing", code == 0 and not any("media.ringcentral.com" in u for _, u in fake.calls)
      and "fax in window 2, not yet copied 2" in out and "call in window 2" in out and "[list - nothing downloaded]" in out, out)
check("list writes nothing to the workspace store", not os.path.exists(os.path.join(WS, "ccm", "ringcentral")))

# stopped by --max-minutes after the first item
t = [0.0]
def clock(): t[0] += 40.0; return t[0]
fake = FakeRC(); code, out = run(["fetch", "--since", "2026-10-01", "--until", "2026-10-31", "--max-minutes", "1"], fake, clock=clock)
reg = json.load(open(os.path.join(WS, "registers", "ringcentral_ccm.json")))
n_first = sum(len(v) for v in reg["items"].values())
check("a run stopped by --max-minutes says so and keeps what it copied", "STOPPED at --max-minutes" in out and n_first >= 1, out)

fake = FakeRC(); code, out = run(["fetch", "--since", "2026-10-01", "--until", "2026-10-31", "--recordings", "--ringsense"], fake)
reg = json.load(open(os.path.join(WS, "registers", "ringcentral_ccm.json")))
st = os.path.join(WS, "ccm", "ringcentral")
check("fetch copies faxes in both directions with their PDFs", set(reg["items"]["fax"]) == {"11", "12"} and os.path.exists(os.path.join(st, "fax", "11_1.pdf")) and os.path.exists(os.path.join(st, "fax", "12_1.pdf")), reg["items"]["fax"])
check("the whole call log is copied, page by page, with the recording", set(reg["items"]["call"]) == {"c-1", "c-2"} and os.path.exists(os.path.join(st, "call", "c-1_recording.mp3")))
check("AI notes the plan does not have are counted, not an error", code == 0 and "AI notes not available (HTTP 403) 1" in out, out)
check("voicemail is copied with its audio and RingCentral's transcription", os.path.exists(os.path.join(st, "voicemail", "21_1.mp3")) and os.path.exists(os.path.join(st, "voicemail", "21_2.txt")))
check("texts are copied", "31" in reg["items"]["sms"] and os.path.exists(os.path.join(st, "sms", "31.json")))
check("an extension without a message store (404) is skipped, the others are read", code == 0 and "3 extension(s)" in out, out)
check("the register holds ids, files and SHA-256 only - no telephone number", not re.search(r"\d{10}", json.dumps(reg).replace("2026", "")) and "8505550100" not in json.dumps(reg))
check("nothing printed carries a number, the key or the token", not any(x in out for x in ("8505550100", "8886982714", "S3CRET", "TOKEN-xyz")), out)
check("every request but the sign-in is a GET", all(m == "GET" for m, u in fake.calls if not u.endswith("/oauth/token")))
fake = FakeRC(); code, out = run(["fetch", "--since", "2026-10-01", "--until", "2026-10-31", "--recordings"], fake)
check("a second fetch copies nothing new (each item once)", "copied 0" in out and not any("media.ringcentral.com" in u for _, u in fake.calls), out)

# docs
phones = os.path.join(WS, "phones.json")
json.dump([{"chart": "900001", "phone": "(850) 555-0100"}, {"chart": "900002", "phone": "850-555-0177"}, {"chart": "900003", "phone": "8505550177"},
           {"chart": "900004", "phone": "850-555-0111"}], open(phones, "w"))
out_dir = os.path.join(WS, "neon_out")
code, out = run(["docs", "--out", out_dir, "--phones", phones], FakeRC())
def doc(c, i): return json.load(open(os.path.join(out_dir, c, "%s.json" % i)))
check("docs writes one Neon document per item in its collection", code == 0 and all(os.path.exists(os.path.join(out_dir, c, "%s.json" % i)) for c, i in (("faxes", "11"), ("faxes", "12"), ("calls", "c-1"), ("calls", "c-2"), ("voicemails", "21"), ("texts", "31"))), out)
check("a call and a voicemail from a number of ONE chart are matched to it, with the month", doc("calls", "c-1")["chart"] == "900001" and doc("voicemails", "21")["chart"] == "900001" and doc("calls", "c-1")["month"] == "2026-10")
check("a number shared by two charts matches nobody", doc("texts", "31")["chart"] is None and doc("calls", "c-2")["chart"] is None)
check("a fax is never matched by its number, even when the number is in the map", doc("faxes", "11")["chart"] is None)
check("the fax documents keep the fields of the ccm.faxes view, plus the direction", doc("faxes", "12")["direction"] == "Outbound" and doc("faxes", "11")["pages"] == 2 and doc("faxes", "11")["sha256"])
check("the voicemail document carries RingCentral's transcription", "nurse at the facility" in (doc("voicemails", "21")["transcript"] or ""))
check("the recorded call points at its recording file", doc("calls", "c-1")["recorded"] is True and doc("calls", "c-1")["recording_file"].endswith("c-1_recording.mp3"))
check("docs tells the run how to load them into Neon", "neon_db.py load-docs --src" in out and "--source ccm" in out, out)
code, out = run(["fetch", "--kinds", "fax,email"], FakeRC())
check("an unknown kind is a usage error", code == 2, out)

print("\ntest_ringcentral_ccm_pull: %d checks, %d failed" % (RAN[0], len(FAILS)))
sys.exit(1 if FAILS else 0)
