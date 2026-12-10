# PLAIN ENGLISH (the practice's RingCentral account, one door for every helper that talks to it - William 12/10/2026: "i want you to be
#   able to send faxes with the appeals that we do for insurance denials" and "collect all the data on that account for ccm").
# Decides: nothing. Signs in to the practice's own RingCentral account and makes the requests the other helpers ask for:
#   appeal_fax.py (send a signed appeal by fax, read its status) and ringcentral_ccm_pull.py (read the account's history for CCM).
# How it signs in (RingCentral's JWT flow, developers.ringcentral.com/guide/authentication/jwt-flow): a private server-side REST API app
#   of the practice's account gives a client id, a client secret and a JWT. ONE POST to /restapi/oauth/token (id and secret as Basic, the
#   JWT as the assertion of a jwt-bearer grant) answers with a token that lasts about an hour. The three values come from the environment
#   (RINGCENTRAL_CLIENT_ID, RINGCENTRAL_CLIENT_SECRET, RINGCENTRAL_JWT) or from secrets/ringcentral.json in the workspace - never from the
#   repository, and none of them, nor the token, is ever printed or written anywhere. Same names as ringcentral_fax.py (census-inputs PR).
# Requests: GET with the token, a 'too many requests' (429) answer waited out (Retry-After, three times at most); pages followed through
#   navigation.nextPage; a POST in multipart/form-data for a fax. Every helper passes a stand-in for _http in its self-test, so nothing
#   here needs the network to be proven.
# Never prints a key, a token, a telephone number or a patient's name; never deletes or changes a message in RingCentral.
# NOT YET RUN AGAINST THE LIVE ACCOUNT (12/10/2026): API access is waiting on RingCentral support (Developer Portal access turned off
#   since 11/11/2026; William emailed devsupport 12/10/2026). Written from RingCentral's API reference and proven on a stand-in.
import os, re, json, time, base64, uuid
import urllib.request, urllib.parse, urllib.error

SERVER = os.environ.get("RINGCENTRAL_SERVER", "https://platform.ringcentral.com").rstrip("/")
TOKEN_PATH = "/restapi/oauth/token"


class RCError(Exception):
    """a RingCentral step that did not work; .code is the helper's exit code (3 network, 4 no key, 5 sign-in refused, 6 an error answer)"""
    def __init__(self, code, line):
        super().__init__(line); self.code = code; self.line = line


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


class Client:
    """one signed-in session; http and sleep are stand-ins in the self-tests"""
    def __init__(self, http=None, sleep=None, key=None):
        self.http = http or _http; self.sleep = sleep or time.sleep; self.token = None; self.requests = 0
        self.key = key if key is not None else keys()

    def sign_in(self):
        if not self.key:
            raise RCError(4, "ringcentral: no RingCentral key here (RINGCENTRAL_CLIENT_ID / RINGCENTRAL_CLIENT_SECRET / RINGCENTRAL_JWT, or secrets/ringcentral.json in the workspace)")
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
            raise RCError(5, "ringcentral: sign-in refused (HTTP %s %s) - the app's id, secret or JWT is not accepted" % (st, _safe(ans.get("error") or ans.get("errorCode"), 40)))
        return self

    def _url(self, path_or_url, params=None):
        u = path_or_url if path_or_url.startswith("http") else SERVER + path_or_url
        if params: u += ("&" if "?" in u else "?") + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None}, doseq=True)
        return u

    def request(self, method, path_or_url, params=None, headers=None, body=None, accept="application/json"):
        """one request with the token; 429 waited out three times at most -> (status, headers, body)"""
        if not self.token: self.sign_in()
        h = {"Authorization": "Bearer " + self.token, "Accept": accept}; h.update(headers or {})
        url = self._url(path_or_url, params)
        for _try in range(4):
            try: st, hd, data = self.http(method, url, h, body)
            except Exception as e:
                raise RCError(3, "ringcentral: the network stopped a request (%s)" % type(e).__name__)
            self.requests += 1
            if st != 429: return st, hd, data
            self.sleep(min(120, int(re.sub(r"\D", "", str((hd or {}).get("Retry-After") or "")) or 60)))
        return st, hd, data

    def get_json(self, path_or_url, params=None, what="a list"):
        st, hd, data = self.request("GET", path_or_url, params)
        if st != 200: raise RCError(6, "ringcentral: %s answered HTTP %s %s" % (what, st, _err_text(data)))
        try: return json.loads(data.decode("utf-8", "replace"))
        except Exception: raise RCError(6, "ringcentral: %s answered something that is not JSON" % what)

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
        ct = ""
        for k, v in (hd or {}).items():
            if k.lower() == "content-type": ct = v
        return st, ct, data

    def post_multipart(self, path, parts):
        """parts = [(name, filename or None, content type, bytes)] -> (status, json answer or {})"""
        boundary = "rc-" + uuid.uuid4().hex
        out = b""
        for name, filename, ctype, data in parts:
            disp = 'form-data; name="%s"' % name + ('; filename="%s"' % filename if filename else "")
            out += ("--%s\r\nContent-Disposition: %s\r\nContent-Type: %s\r\n\r\n" % (boundary, disp, ctype)).encode() + data + b"\r\n"
        out += ("--%s--\r\n" % boundary).encode()
        st, hd, data = self.request("POST", path, headers={"Content-Type": "multipart/form-data; boundary=" + boundary}, body=out)
        try: ans = json.loads(data.decode("utf-8", "replace"))
        except Exception: ans = {}
        return st, ans


def e164(number):
    """a US fax / phone number as RingCentral wants it (+1 and ten digits); None when it is not one"""
    d = re.sub(r"\D", "", str(number or ""))
    if len(d) == 11 and d.startswith("1"): d = d[1:]
    return "+1" + d if len(d) == 10 and d[0] not in "01" else None


def last4(number):
    """what a register or a report may show of a telephone number"""
    d = re.sub(r"\D", "", str(number or ""))
    return ("..." + d[-4:]) if len(d) >= 4 else ""
