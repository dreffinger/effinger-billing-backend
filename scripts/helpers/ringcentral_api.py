# PLAIN ENGLISH (the practice's RingCentral account, one door for every helper that talks to it - William 12/10/2026: "i want you to be
#   able to send faxes with the appeals that we do for insurance denials" and "collect all the data on that account for ccm").
# Decides: nothing. Signs in to the practice's own RingCentral account and makes the requests the other helpers ask for:
#   appeal_fax.py (send a signed appeal by fax, read its status) and ringcentral_ccm_pull.py (read the account's history for CCM).
# How it signs in (RingCentral's JWT flow, developers.ringcentral.com/guide/authentication/jwt-flow): a private server-side REST API app
#   of the practice's account gives a client id, a client secret and a JWT. ONE POST to /restapi/oauth/token (id and secret as Basic, the
#   JWT as the assertion of a jwt-bearer grant) answers with a token that lasts about an hour. The three values come from the environment
#   (RINGCENTRAL_CLIENT_ID, RINGCENTRAL_CLIENT_SECRET, RINGCENTRAL_JWT) or from secrets/ringcentral.json in the workspace - never from the
#   repository, and none of them, nor the token, is ever printed or written anywhere. Same names as ringcentral_fax.py (census-inputs PR).
# Requests (12/10/2026, after the review): the token is renewed before it runs out and once more on a 401; a 'too many requests' (429)
#   answer is waited out (Retry-After, three times at most); a GET that meets a gateway error (502 / 503 / 504) is tried again after 2,
#   4 and 8 seconds - a POST NEVER is (a fax whose answer was lost may still have gone: appeal_fax.py records it as 'unknown' and looks
#   for it in RingCentral's sent faxes, it never sends it again by itself); when RingCentral says a rate group is spent
#   (X-Rate-Limit-Remaining 0 or 1) the next request waits out the group's window (X-Rate-Limit-Window). Pages are followed through
#   navigation.nextPage; a fax is a POST in multipart/form-data whose file names are cut to letters, digits, '.', '_' and '-' (RingCentral
#   refuses names with & @ # $ % and the like, and a quote or a line break would break the header). Every helper passes a stand-in for
#   _http (and the clock) in its self-test, so nothing here needs the network to be proven.
# Never prints a key, a token, a telephone number or a patient's name; never deletes or changes a message in RingCentral.
# NOT YET RUN AGAINST THE LIVE ACCOUNT (12/10/2026): API access is waiting on RingCentral support (Developer Portal access turned off
#   since 11/11/2026; William emailed devsupport 12/10/2026). Written from RingCentral's API reference and proven on a stand-in.
import os, re, json, time, base64, uuid
import urllib.request, urllib.parse, urllib.error

SERVER = os.environ.get("RINGCENTRAL_SERVER", "https://platform.ringcentral.com").rstrip("/")
TOKEN_PATH = "/restapi/oauth/token"


class RCError(Exception):
    """a RingCentral step that did not work; .code is the helper's exit code (3 network, 4 no key, 5 sign-in refused, 6 an error answer),
    .status the HTTP status when there was an answer, .err RingCentral's errorCode (letters, digits and '-' only)"""
    def __init__(self, code, line, status=None, err=""):
        super().__init__(line); self.code = code; self.line = line; self.status = status; self.err = err or ""


def _http(method, url, headers=None, body=None):
    """one request -> (status, headers, body bytes); the self-tests give a stand-in for this"""
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=180) as r: return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e: return e.code, dict(e.headers or {}), e.read()


def workspace():
    return os.environ.get("BILLING_WORKSPACE", "/home/claude/unbilled")


def keys():
    """(client id, client secret, JWT) from the environment, else from secrets/ringcentral.json in the workspace; None when one is missing"""
    env = [os.environ.get(k, "").strip() for k in ("RINGCENTRAL_CLIENT_ID", "RINGCENTRAL_CLIENT_SECRET", "RINGCENTRAL_JWT")]
    if all(env): return tuple(env)
    try:
        with open(os.path.join(workspace(), "secrets", "ringcentral.json")) as f: j = json.load(f)
    except Exception: return None
    got = [str(j.get(k) or "").strip() for k in ("client_id", "client_secret", "jwt")]
    return tuple(got) if all(got) else None


def _safe(s, n=60):
    return re.sub(r"[^A-Za-z0-9_\- .]", "", str(s or ""))[:n]


def _err_text(body):
    try: j = json.loads(body.decode("utf-8", "replace"))
    except Exception: return ""
    return _safe(j.get("errorCode") or j.get("error") or (j.get("errors") or [{}])[0].get("errorCode") or "")


def safe_filename(name, default="file.pdf"):
    """a file name RingCentral accepts and a multipart header cannot be broken by: letters, digits, '.', '_' and '-' only"""
    n = re.sub(r"[^A-Za-z0-9._-]+", "_", str(name or "")).strip("._")[:80]
    return n or default


def _hdr(hd, name):
    for k, v in (hd or {}).items():
        if k.lower() == name.lower(): return v
    return None


def _int(v):
    try: return int(re.sub(r"[^0-9]", "", str(v)) or "x")
    except ValueError: return None


class Client:
    """one signed-in session; http, sleep and clock are stand-ins in the self-tests"""
    GATEWAY = (502, 503, 504)

    def __init__(self, http=None, sleep=None, key=None, clock=None):
        self.http = http or _http; self.sleep = sleep or time.sleep; self.clock = clock or time.time
        self.token = None; self.expires = 0.0; self.requests = 0; self.waited = 0.0; self._hold = 0.0
        self.key = key if key is not None else keys()

    def sign_in(self):
        if not self.key:
            raise RCError(4, "ringcentral: no RingCentral key in this run's environment (RINGCENTRAL_CLIENT_ID / RINGCENTRAL_CLIENT_SECRET / "
                             "RINGCENTRAL_JWT - environment values of the cloud environment; secrets/ringcentral.json lasts one container only)")
        cid, secret, jwt = self.key
        try:
            st, hd, body = self.http("POST", SERVER + TOKEN_PATH,
                                     {"Authorization": "Basic " + base64.b64encode(("%s:%s" % (cid, secret)).encode()).decode(),
                                      "Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"},
                                     urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": jwt}).encode())
        except RCError: raise
        except Exception as e:
            raise RCError(3, "ringcentral: the network did not let the sign-in through (%s) - platform.ringcentral.com and media.ringcentral.com must be allowed for this environment" % type(e).__name__)
        try: ans = json.loads(body.decode("utf-8", "replace"))
        except Exception: ans = {}
        self.token = ans.get("access_token") if st == 200 else None
        if not self.token:
            raise RCError(5, "ringcentral: sign-in refused (HTTP %s %s) - the app's id, secret or JWT is not accepted" % (st, _safe(ans.get("error") or ans.get("errorCode"), 40)),
                          status=st, err=_safe(ans.get("error") or ans.get("errorCode"), 40))
        try: life = float(ans.get("expires_in") or 3600)
        except (TypeError, ValueError): life = 3600.0
        self.expires = self.clock() + max(60.0, life - 300.0)          # renewed five minutes before RingCentral would refuse it
        return self

    def _url(self, path_or_url, params=None):
        u = path_or_url if path_or_url.startswith("http") else SERVER + path_or_url
        if params: u += ("&" if "?" in u else "?") + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None}, doseq=True)
        return u

    def _wait(self, s):
        self.waited += s; self.sleep(s)

    def request(self, method, path_or_url, params=None, headers=None, body=None, accept="application/json"):
        """one request with a live token -> (status, headers, body). 429: waited out three times at most (any method - RingCentral did
        not take the request). 401: signed in again once. 502/503/504: a GET is tried again three times; a POST never is."""
        url = self._url(path_or_url, params)
        signed_again = False; gateway = 0; throttled = 0
        while True:
            if not self.token or self.clock() >= self.expires: self.sign_in()
            if self._hold > 0: self._wait(self._hold); self._hold = 0.0
            h = {"Authorization": "Bearer " + self.token, "Accept": accept}; h.update(headers or {})
            try: st, hd, data = self.http(method, url, h, body)
            except Exception as e:
                raise RCError(3, "ringcentral: the network stopped a request (%s)" % type(e).__name__)
            self.requests += 1
            left = _int(_hdr(hd, "X-Rate-Limit-Remaining"))
            if left is not None and left <= 1:
                self._hold = float(min(120, _int(_hdr(hd, "X-Rate-Limit-Window")) or 60))
            if st == 401 and not signed_again:
                signed_again = True; self.token = None; continue
            if st == 429 and throttled < 3:
                throttled += 1; self._wait(min(120, _int(_hdr(hd, "Retry-After")) or 60)); continue
            if st in self.GATEWAY and method == "GET" and gateway < 3:
                gateway += 1; self._wait(2 ** gateway); continue
            return st, hd, data

    def get_json(self, path_or_url, params=None, what="a list"):
        st, hd, data = self.request("GET", path_or_url, params)
        if st != 200:
            code = _err_text(data)
            raise RCError(6, "ringcentral: %s answered HTTP %s %s" % (what, st, code), status=st, err=code)
        try: return json.loads(data.decode("utf-8", "replace"))
        except Exception: raise RCError(6, "ringcentral: %s answered something that is not JSON" % what, status=st)

    def pages(self, path, params=None, what="a list", max_pages=500):
        """every record of a paged list, page by page (navigation.nextPage)"""
        p = dict(params or {}); p.setdefault("perPage", 100); page = 1
        while True:
            p["page"] = page
            j = self.get_json(path, p, what)
            for r in j.get("records") or []:
                if isinstance(r, dict): yield r
            if not (j.get("navigation") or {}).get("nextPage") or page >= max_pages: return
            page += 1

    def download(self, uri, accept="*/*"):
        """the bytes of a message attachment or a recording (media.ringcentral.com) -> (status, content type, bytes)"""
        st, hd, data = self.request("GET", uri, accept=accept)
        return st, (_hdr(hd, "Content-Type") or ""), data

    def post_multipart(self, path, parts):
        """parts = [(name, filename or None, content type, bytes)] -> (status, json answer or {}); file names made safe first"""
        boundary = "rc-" + uuid.uuid4().hex
        out = b""
        for name, filename, ctype, data in parts:
            disp = 'form-data; name="%s"' % name + ('; filename="%s"' % safe_filename(filename) if filename else "")
            out += ("--%s\r\nContent-Disposition: %s\r\nContent-Type: %s\r\n\r\n" % (boundary, disp, ctype)).encode() + data + b"\r\n"
        out += ("--%s--\r\n" % boundary).encode()
        st, hd, data = self.request("POST", path, headers={"Content-Type": "multipart/form-data; boundary=" + boundary}, body=out)
        try: ans = json.loads(data.decode("utf-8", "replace"))
        except Exception: ans = {}
        return st, ans if isinstance(ans, dict) else {}


def e164(number):
    """a US fax / phone number as RingCentral wants it (+1 and ten digits); None when it is not one"""
    d = re.sub(r"\D", "", str(number or ""))
    if len(d) == 11 and d.startswith("1"): d = d[1:]
    return "+1" + d if len(d) == 10 and d[0] not in "01" else None


def last4(number):
    """what a register or a report may show of a telephone number"""
    d = re.sub(r"\D", "", str(number or ""))
    return ("..." + d[-4:]) if len(d) >= 4 else ""
