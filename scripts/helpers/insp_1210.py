# PLAIN ENGLISH (Billing Button 2026-12-10T0745Z, step 3 Claim Inspector): the seven visits the inspector lists after this run's board work are
# advisories only - Pattern 23400 (source of payment not typical) and 20816 (99349 same day as the voided 99344 line it replaced) on the five
# re-dated 99349 visits, Pattern 11256 (unspecified laterality, C64.9) and 35790 (99489 add-on) on the two Rowantree visits rebilled to Florida Blue
# Medicare - bypassed per the billing-easy-task skill (11256 logged to laterality_flag_log.md; a rebill re-raises 35790: bypass again). The
# deceased guard runs before every bypass (a bypass sends the claim). Never bypasses a missing-DATA edit. Register registers/insp_<stamp>.json.
import sys, re, json, time, datetime, xml.etree.ElementTree as ET
import amd, txh, deceased_guard
STAMP = "2026-12-10T0745Z"; LIVE = "--live" in sys.argv
ADVISORY = {"23400", "20816", "11256", "35790", "7011", "3429", "33799", "35777", "4426", "4310", "4311", "20657", "4564", "28158", "68065080"}
MINE = {"19464062", "19464063", "19464064", "19464065", "19464066", "19445391", "19446155"}
def batches():
    r = amd.post(amd.msg("getclaiminspectorbatches", "chargeentry", {"nocookie": "1"}), timeout=120)
    return [b.get("id") for b in ET.fromstring(r.encode("latin-1", "ignore")).iter("batch")]
def listing(bid):
    r = amd.post(amd.msg("getclaiminspectorcharges", "chargeentry", {"batchid": bid, "nocookie": "1"}), timeout=180)
    out = {}
    for v in ET.fromstring(r.encode("latin-1", "ignore")).iter("visit"):
        vid = re.sub(r"\D", "", v.get("id") or "")
        if vid not in MINE: continue
        errs = [{"id": e.get("id"), "number": e.get("number") or "", "text": (e.get("name") or e.get("text") or "")[:220]} for e in v.iter("error")]
        out[vid] = {"pid": re.sub(r"\D", "", v.get("patientid") or ""), "errors": errs, "batch": bid}
    return out
def pattern(e):
    m = re.search(r"Pattern (\d+)", e["text"]); return m.group(1) if m else e["number"]
def bypass(vid, ids):
    r = amd.post(amd.msg("bypassclaimedits", "chargeentry", {"nocookie": "1"}, '<visitlist><visit id="%s"><claimeditlist>%s</claimeditlist></visit></visitlist>' % (vid, "".join('<claimedit id="%s"/>' % i for i in ids))))
    return "Fault" not in r, re.sub(r"\s+", " ", r[:160])
def main():
    out = {"stamp": STAMP, "live": LIVE, "visits": []}
    found = {}
    for b in batches(): found.update(listing(b))
    print("listed:", len(found), "of", len(MINE))
    for vid, c in sorted(found.items()):
        adv = [e for e in c["errors"] if pattern(e) in ADVISORY]; data = [e for e in c["errors"] if pattern(e) not in ADVISORY]
        row = {"visit": vid, "pid": c["pid"], "batch": c["batch"], "patterns": sorted({pattern(e) for e in c["errors"]}), "held": [e["text"][:160] for e in data]}
        if data:
            row["note"] = "HELD - a data edit remains, nothing bypassed"; out["visits"].append(row); print("HELD", vid, row["held"]); continue
        dead = deceased_guard.release_hold(c["pid"], vid, txh.fetch) if c["pid"] else ""
        if dead:
            row["note"] = "NOT bypassed - deceased guard: " + dead[:160]; out["visits"].append(row); print("DECEASED", vid, dead[:120]); continue
        for e in adv:
            if pattern(e) == "11256" and LIVE:
                open("laterality_flag_log.md", "a").write("- %s vst%s pat%s: %s (bypassed, Billing Button %s)\n" % (datetime.date.today(), vid, c["pid"], e["text"][:160], STAMP))
        if LIVE:
            ok, r = bypass(vid, [e["id"] for e in adv]); row["bypassed"] = ok; row["answer"] = r
        else: row["bypassed"] = "dry"
        out["visits"].append(row); print("BYPASS" if LIVE else "DRY", vid, row["patterns"], row.get("bypassed")); time.sleep(0.5)
    if LIVE:
        time.sleep(2); left = {}
        for b in batches(): left.update(listing(b))
        out["still_listed"] = {v: [pattern(e) for e in c["errors"]] for v, c in left.items()}; print("still listed:", out["still_listed"])
    json.dump(out, open("registers/insp_%s%s.json" % (STAMP, "" if LIVE else "_dry"), "w"), indent=1)
if __name__ == "__main__": main()
