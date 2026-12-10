# PLAIN ENGLISH (Exclusions column - read-only re-list of every open rejected claim; the first stage of every exclusions pass)
# What it does: getclaimexclusionclaimruns (every claim run that holds rejections, William's own EFFINGER-user runs included), then
#   getclaimexclusioncharges per run (clearinghouse="1" payer="1" - BOTH flags, or AdvancedMD returns nothing) -> one row per
#   rejected claim: run id, visit id, claim id, chart id, carrier code, date of service, amount, and every error text.
# Why a standing lister: William 10/14/2026 - re-list right before acting, other routines complete rows while a pass is reading them.
#   Until 12/5/2026 every pass wrote a new dated excl_list_<date>.py with its stamp typed in; this one takes the clock.
# Writes: registers/excl_list_<stamp>.json (ids, dates, dollars, error texts with digit runs of 9+ masked to their last 3 digits).
# Never touches: AdvancedMD writes of any kind; no login of its own (amd.login_cached re-uses the run's token). Sends no claim.
#   python3 excl_relist.py
import re, json, time, datetime, amd

amd.login_cached()
stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H%MZ")
mask = lambda s: re.sub(r"\d{9,}", lambda m: "#" * (len(m.group(0)) - 3) + m.group(0)[-3:], s or "")
# visit attributes kept (patientname / patientchart / provname are never read into the register); charge attributes kept
# (the diagnosis list is left out - the error text names any diagnosis problem)
KEEP = ("claimrunid", "id", "claimid", "errorcount", "patientid", "provcode", "carrierid", "carriercode", "carriercodeshort",
        "carriercpid", "isinstitutional", "partnerid")
CKEEP = ("id", "chgcode", "dos", "billingdos", "fee", "totalfee", "units", "modifiers", "finclassdescrip", "billinsurance", "insportion", "patportion")

def post(msg, tries=2):
    for i in range(tries):
        try: return amd.post(msg, timeout=150)
        except Exception as e:
            print("  read error", repr(e)[:120], "- one more read" if i + 1 < tries else "- giving up", flush=True); time.sleep(20)
    return ""

x = post(amd.msg("getclaimexclusionclaimruns", "claimsreports", {"nocookie": "1"}))
res = re.search(r"<Results[^>]*>", x)
print("Results:", (res.group(0) if res else x[:200])[:240])
runs = [dict(re.findall(r'(\w+)="([^"]*)"', m)) for m in re.findall(r"<claimrun [^>]*/?>", x)]
if runs and ("claimcount" in runs[0] or "exclusioncount" in runs[0]):
    runs = [r for r in runs if int(r.get("claimcount") or r.get("exclusioncount") or 0) > 0]
print("runs with rejections:", [(r.get("id"), r.get("claimcount") or r.get("exclusioncount"), r.get("rundate") or r.get("date", "")) for r in runs][:40])
out = {"stamp": stamp, "runs": [{k: r.get(k) for k in ("id", "claimcount", "exclusioncount", "rundate", "date", "totalamount") if r.get(k)} for r in runs], "rows": []}
for r in runs:
    rid = r.get("id")
    y = post(amd.msg("getclaimexclusioncharges", "claimsreports", {"claimrunid": rid, "clearinghouse": "1", "payer": "1", "nocookie": "1"}))
    n0 = len(out["rows"])
    for m in re.finditer(r"<visit [^>]*>(.*?)</visit>", y, re.S):
        a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(0).split(">")[0] + ">"))
        # the rejection text sits in <error id= isexclusion= name="..."> (12/5/2026 shape); older shapes used text= / description=
        errs = [dict(re.findall(r'(\w+)="([^"]*)"', e)) for e in re.findall(r"<error [^>]*/?>", m.group(1))]
        etext = [e.get("name") or e.get("text") or e.get("description") or "" for e in errs]
        chg = [dict(re.findall(r'(\w+)="([^"]*)"', c)) for c in re.findall(r"<charge [^>]*/?>", m.group(1))]
        chg = [{k: (c.get(k) or "").strip() for k in CKEEP if (c.get(k) or "").strip()} for c in chg]
        row = {"run": rid, "visit": a.get("id"), "claimid": a.get("claimid"), "pid": a.get("patientid"), "carrier": a.get("carriercodeshort") or a.get("carriercode"),
               "dos": (chg[0].get("dos") if chg else "") or "", "amount": round(sum(float(c.get("totalfee") or c.get("fee") or 0) for c in chg), 2),
               "attrs": {k: a[k] for k in KEEP if k in a}, "errors": [mask(t) for t in etext if t],
               "exclusion_flags": [e.get("isexclusion", "") for e in errs], "charges": chg[:12]}
        out["rows"].append(row)
        print(" ", rid, row["visit"], row["claimid"], "pat" + str(row["pid"]), row["carrier"], row["dos"], row["amount"], "|", " || ".join(row["errors"])[:300], flush=True)
    if len(out["rows"]) == n0: print("  run", rid, ": no rows listed (len %d)" % len(y))
    time.sleep(0.3)
fn = "registers/excl_list_%s.json" % stamp
json.dump(out, open(fn, "w"), indent=1)
print("rows total:", len(out["rows"]), "->", fn)
