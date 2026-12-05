# PLAIN ENGLISH (Exclusions column - the shared pieces every exclusions pass uses; no decisions of its own)
# relist()          every open rejected claim right now: getclaimexclusionclaimruns, then getclaimexclusioncharges per run with
#                   clearinghouse="1" payer="1" (BOTH flags, or AdvancedMD returns nothing). William 10/14/2026: re-list right
#                   before acting - other routines complete rows while a pass is reading them.
# complete(row, live)  the Complete button for one rejected claim (hideexclusions hide="-1", the visit and its claim id).
# WRONG_MEMBER      the rejection texts that mean "the payer cannot find this member" (wrong plan or wrong member number).
# SKIP_KINDS        rejections that are never the claim's fault and never a member problem (the carrier record, the VA veteran
#                   number, duplicates) - every pass leaves these to their own rule.
# Never touches: anything else; no login of its own (the caller logs in once with amd.login_cached).
import amd, re, time

WRONG_MEMBER = re.compile(r"ENTITY NOT FOUND|INVALID MBR|MBR NOT VALID|MEMBER NOT VALID|ELIGIBILITY NOT FOUND|"
                          r"SUBSCRIBER AND SUBSCRIBER ID NOT FOUND|NOT ELIGIBLE FOR BENEFITS", re.I)
SKIP_KINDS = re.compile(r"PREF0288|INVALID PAYER ID|MISSING PAYER CITY|MISSING STATE CODE|NPV074|SUBSCRIBER ICN|DUPLICATE", re.I)


def relist():
    """[{run, visit, claimid, pid, carrier, dos, amount, errors}] - one row per open rejected claim (no names are read)."""
    x = amd.post(amd.msg("getclaimexclusionclaimruns", "claimsreports", {"nocookie": "1"}), timeout=150)
    runs = [dict(re.findall(r'(\w+)="([^"]*)"', m)) for m in re.findall(r"<claimrun [^>]*/?>", x)]
    if runs and ("claimcount" in runs[0] or "exclusioncount" in runs[0]):
        runs = [r for r in runs if int(r.get("claimcount") or r.get("exclusioncount") or 0) > 0]
    rows = []
    for r in runs:
        rid = r.get("id")
        y = amd.post(amd.msg("getclaimexclusioncharges", "claimsreports",
                             {"claimrunid": rid, "clearinghouse": "1", "payer": "1", "nocookie": "1"}), timeout=150)
        for m in re.finditer(r"<visit [^>]*>(.*?)</visit>", y, re.S):
            a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(0).split(">")[0] + ">"))
            errs = [dict(re.findall(r'(\w+)="([^"]*)"', e)) for e in re.findall(r"<error [^>]*/?>", m.group(1))]
            chg = [dict(re.findall(r'(\w+)="([^"]*)"', c)) for c in re.findall(r"<charge [^>]*/?>", m.group(1))]
            rows.append({"run": rid, "visit": a.get("id"), "claimid": a.get("claimid"), "pid": a.get("patientid"),
                         "carrier": a.get("carriercodeshort") or (a.get("carriercode") or "").split(" ")[0],
                         "dos": (chg[0].get("dos") or "").strip() if chg else "",
                         "amount": round(sum(float(c.get("totalfee") or c.get("fee") or 0) for c in chg), 2),
                         "errors": [e.get("name") or e.get("text") or e.get("description") or "" for e in errs]})
        time.sleep(0.3)
    return rows


def complete(row, live):
    """hideexclusions for one rejected claim. Returns (ok, message)."""
    if not live:
        return True, "dry"
    lst = '<visit id="%s" claimid="%s"/>' % (row["visit"], row["claimid"])
    x = amd.post(amd.msg("hideexclusions", "claimsreports", {"claimrunid": row["run"], "hide": "-1", "nocookie": "1"},
                         "<visitlist>%s</visitlist>" % lst), timeout=120)
    return ('success="1"' in x and "Fault" not in x), re.sub(r"\s+", " ", x[:160])
