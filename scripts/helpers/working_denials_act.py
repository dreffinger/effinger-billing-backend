# PLAIN ENGLISH (Working Denials - ACT: correct and resubmit the denials William approved 9/12/2026)
# Decides: For each planned fix (a JSON plan file, or tonight's built-in plan): void the write-offs that silently closed the
#   visit (WOINSBANK / WOINS), apply the correction on a FULL-visit resave (every live charge echoed - the void trap),
#   move any patient balance back to insurance, set the visit's payer order, reset to frequency 1 and rebill.
# Fix kinds: hospice -> GV modifier (mcode713) on every charge + bill Medicare; dx -> replace or reorder diagnosis codes
#   (nested <diagcodelist> child - the diagcodes attr is ignored on edits); order -> visit insorder only (wrong payer).
# Rules it uses: never touch a visit that has a real payment posted; one write-off void per write-off id; verify after save; a hospice
#   visit whose billable lines all carry GV already is not touched (GV-ALREADY, 12/5/2026: the re-send would go out unchanged).
# Never touches: charges outside the planned visits; carrier masters; anything with a payment.
"""Usage: python3 working_denials_act.py [--dry] [--plan plan.json]"""
import amd, resave, txh, void_tx, freq1_visit, era_post, json, re, sys, time, datetime, os
import xml.etree.ElementTree as ET
from working_denials import REPORTING_CODES      # the no-charge reporting lines (1123F / 1124F, M0004): the charge import never puts GV on them

GV = "mcode713"
LOG = open("working_denials_act.log", "a")
def L(m): print(m, flush=True); LOG.write("%s %s\n" % (datetime.datetime.utcnow().strftime("%H:%M:%S"), m)); LOG.flush()

def charge_state(pid, vid):
    """live charges of a visit from tx history: (cid, payments[], writeoffs[(woid, code, amt)], insbal, patbal, fee).
    12/5/2026 (the second review): the VISIT's own history (gettxhistory visitid=) - page 1 of the whole chart misses old visits on long
    charts (9/22/2026), and this list is now also the count a save is checked against."""
    out = []
    for c in txh.fetch_visit(pid, vid).iter("charge"):
        if c.get("visit") != str(vid) or c.get("void") == "1": continue
        pays = [p for p in c.iter("payment") if p.get("void") != "1" and float(p.get("amount") or 0) != 0]
        wos = [(w.get("id"), w.get("wocode"), w.get("amount")) for w in c.iter("writeoff") if w.get("void") != "1" and float(w.get("amount") or 0) != 0]
        out.append({"cid": c.get("id"), "pays": len(pays), "wos": wos, "insbal": float(c.get("insbal") or 0), "patbal": float(c.get("patbal") or 0), "cpt": c.get("proccode"),
                    "fee": c.get("fee") or ""})
    return out

def live_count(st):
    """How many live charges a full-visit save must echo: charge_state's lines less the reversal lines (a negative fee - a recode's), which
    resave.visit_charges leaves out as well."""
    return len([s for s in st if not str(s.get("fee") or "").strip().startswith("-")])

def landed(item, v2, c2, expect, note=""):
    """'' when the save landed whole; else what did not (12/5/2026, the second review - checked BEFORE the claim goes out): the visit read back
    whole (no READ_NOTE, every live charge of the tx history there - a save that leaves one out voids it), GV on every charge for a hospice fix,
    the diagnosis change on every charge for a dx fix, the insurance order asked for. A save's answer without 'Fault' is no proof it landed:
    amd.post returns the text of any HTTP status (a 502 page saved nothing)."""
    if note: return "the visit could not be read back whole (%s)" % note[:160]
    if not c2 or len(c2) != expect: return "%d live charge(s) after the save, %d live in the tx history before it" % (len(c2), expect)
    if item["fix"] == "hospice" and any(GV not in (x.get("modcodes") or "").split() for x in c2): return "GV is not on every live charge after the save"
    if item["fix"] == "dx":
        dxs = [(x.get("diagcodes") or "").split() for x in c2]
        left = sorted({k for d in dxs for k in (item.get("dx_map") or {}) if k in d})
        if left: return "the diagnosis %s is still on a live charge after the save" % " ".join(left)
        last = item.get("dx_last")
        if last and any(last in d and d[-1] != last for d in dxs): return "the diagnosis %s is not last on every charge that carries it" % last
    if item.get("insorder") and re.sub(r"\s", "", str(v2.get("insorder") or "")) != re.sub(r"\s", "", str(item["insorder"])):
        return "the visit's insurance order is %s after the save, %s was asked" % (v2.get("insorder") or "-", item["insorder"])
    return ""

def gv_already(item, st):
    """12/5/2026 (the work queue): the visit's billable charges when EVERY one of them carries GV (mcode713) already, else []. The no-charge
    reporting lines (1123F / 1124F, M0004) are left aside - the charge import puts GV on a hospice chart's visit lines at entry since 12/5/2026,
    never on them. Such a visit went out with GV and was denied CO-B9 all the same (GV did not help - for example the visit is related to the
    terminal illness): the save would put GV on no billable line and the frequency-1 rebill would send the same claim again. Each charge's
    procedure comes from the tx history (st, charge_state), its modifiers from the charge detail (as landed() reads them). A read that does
    not hold every live charge is [] - the save's own guard refuses it."""
    resave.READ_NOTE = ""
    v0, p0, c0 = resave.visit_charges(item["cid"])
    if getattr(resave, "READ_NOTE", "") or not c0 or len(c0) != live_count(st): return []
    cpt = {re.sub(r"\D", "", str(s.get("cid") or "")): str(s.get("cpt") or "").strip().upper() for s in st}
    bill = [x for x in c0 if cpt.get(re.sub(r"\D", "", x.get("id") or "")) not in REPORTING_CODES]
    return bill if bill and all(GV in (x.get("modcodes") or "").split() for x in bill) else []

def save_visit(cid, dx_map=None, dx_reorder_last=None, add_mod=None, insorder=None, dry=False, expect=None):
    """Full-visit resave. dx_map: {old_dcode: new_dcode}; dx_reorder_last: dcode to move to the end;
    add_mod: mcode id appended to every charge's modcodes; insorder: visit payer order string like '2,1'.
    Balances: patient balance moved back to insurance on every charge (a voided write-off can land on the patient).
    expect: the visit's live charges in the tx history (live_count). 12/5/2026 (the second review): nothing is saved unless the read holds
    every one of them - visit_charges answers a SHORT list without raising (a history page Fault, a history past 700 rows, a charge whose
    detail did not come back: READ_NOTE), and the save would void every charge it leaves out (core/resave.py's own resave refuses the same)."""
    resave.READ_NOTE = ""                                  # whoever reads the note sets it first (core/resave.py: a stand-in never touches it)
    vis, pat, allc = resave.visit_charges(cid)
    note = getattr(resave, "READ_NOTE", "")
    if note or not allc or (expect is not None and len(allc) != expect):
        return "REFUSED %s - nothing saved (a full-visit save voids every charge it leaves out)" % (
            ("the visit's charges were not all read: %s" % note[:160]) if note else "%d live charge(s) read, %s live in the tx history" % (len(allc), expect))
    chg = ""; edited = 0
    for c in allc:
        a = {"id": c.get("id")}
        for f in resave.CHG_FIELDS:
            if c.get(f) is not None: a[f] = c.get(f)
        pb = float(c.get("patbalance") or 0)
        if pb > 0:
            a["insbalance"] = "%.2f" % (float(c.get("insbalance") or 0) + pb); a["patbalance"] = "0.00"
            a["insportion"] = "%.2f" % (float(c.get("insportion") or 0) + float(c.get("patportion") or 0)); a["patportion"] = "0.00"
        if add_mod:
            mods = (a.get("modcodes") or "").split()
            if add_mod not in mods: mods.append(add_mod); a["modcodes"] = " ".join(mods); edited += 1
        child = ""
        dx = (c.get("diagcodes") or "").split()
        if dx_map or dx_reorder_last:
            new = [dx_map.get(x, x) for x in dx] if dx_map else list(dx)
            if dx_reorder_last and dx_reorder_last in new: new = [x for x in new if x != dx_reorder_last] + [dx_reorder_last]
            if new != dx:
                a["diagcodes"] = " ".join(new); edited += 1
                child = "<diagcodelist>%s</diagcodelist>" % "".join('<diagcode id="%s"/>' % re.sub(r"\D", "", x) for x in new)
        chg += "<charge %s>%s</charge>" % (" ".join('%s="%s"' % (k, v) for k, v in a.items()), child)
    va = dict(vis.attrib); va["force"] = "1"
    if insorder: va["insorder"] = str(insorder)
    vs = " ".join('%s="%s"' % (k, v) for k, v in va.items())
    if dry: return "DRY save: %d charges, %d edits, insorder=%s" % (len(allc), edited, va.get("insorder"))
    body = amd.msg("updvisitwithcharges", "chargeentry",
        {"patientid": pat.get("id"), "episodeid": vis.get("episode"), "approval": "1", "inspectorenabled": "1",
         "batchid": str(era_post.batch()), "getfinancials": "-1", "customclaimfieldsavailable": "1", "nocookie": "1"},
        "<visit %s><chargelist>%s</chargelist></visit>" % (vs, chg))
    r = amd.post(body); time.sleep(0.8)
    if "Fault" in r: return "FAULT " + re.sub(r"\s+", " ", r[:220])
    v2, p2, c2 = resave.visit_charges(cid)
    det = [(x.get("proccode"), x.get("diagcodes"), x.get("modcodes"), x.get("insbalance"), x.get("patbalance")) for x in c2]
    return "saved: %d live charges (was %d), insorder=%s, charges=%s" % (len(c2), len(allc), v2.get("insorder"), det)

def act(item, dry):
    """item: {who, pid, vid, cid, seq, fix: hospice|dx|order, dx_map, dx_last, insorder, note}"""
    st = charge_state(item["pid"], item["vid"])
    if not st: L("  SKIP %s v%s: no live charges" % (item["who"], item["vid"])); return "skip"
    if any(s["pays"] for s in st): L("  SKIP %s v%s: a payment is posted - never rebill a paid visit" % (item["who"], item["vid"])); return "skip-paid"
    # 0) 12/5/2026: a hospice re-send whose billable lines all carry GV already would go out unchanged - nothing is voided, saved or rebilled;
    #    the work queue puts the visit on William's turn (OWNER-HOSPICE-GV-1205)
    if item["fix"] == "hospice":
        gv = gv_already(item, st)
        if gv:
            L("  GV-ALREADY %s v%s: GV is on every billable line (%d) already - nothing voided, saved or rebilled" % (item["who"], item["vid"], len(gv)))
            return "GV-ALREADY: every billable line (%d) went out with GV and was denied all the same - never sent again unchanged" % len(gv)
    # 1) void write-offs
    for s in st:
        for woid, code, amt in s["wos"]:
            if dry: L("  DRY void write-off %s %s %s on charge %s" % (woid, code, amt, s["cid"])); continue
            ok, msg = void_tx.void_writeoff(item["pid"], s["cid"], woid); L("  void wo %s %s %s -> %s %s" % (woid, code, amt, ok, msg[:80])); time.sleep(0.4)
    # 2) fix + resave (also moves patient balance back to insurance, sets payer order)
    kw = {}
    if item["fix"] == "hospice": kw["add_mod"] = GV
    if item["fix"] == "dx": kw["dx_map"] = item.get("dx_map"); kw["dx_reorder_last"] = item.get("dx_last")
    expect = live_count(st)                                # the save is checked against the tx history's live charges, never against its own read
    r = save_visit(item["cid"], insorder=item.get("insorder"), dry=dry, expect=expect, **kw); L("  %s" % r)
    if dry or r.startswith(("FAULT", "REFUSED")): return r
    # 2b) read back BEFORE the claim goes out (12/5/2026, as gv_visit.py does): a save that leaves out a charge voids it (core/resave.py), a
    #     hospice re-send without GV on every line is denied CO-B9 again, and a dx / order fix that did not land is denied for the same reason
    resave.READ_NOTE = ""
    v2, p2, c2 = resave.visit_charges(item["cid"])
    bad = landed(item, v2, c2, expect, getattr(resave, "READ_NOTE", ""))
    if bad:
        L("  VERIFY-FAILED v%s: %s - NOT rebilled" % (item["vid"], bad))
        return "VERIFY-FAILED: %s - not rebilled" % bad
    # 3) freq-1 + rebill the target sequence
    r2 = freq1_visit.run(str(item["vid"]), str(item["cid"]).replace("charge", ""), item["seq"]); L("  %s" % r2); time.sleep(0.4)
    return r2

if __name__ == "__main__":
    dry = "--dry" in sys.argv
    plan = json.load(open(sys.argv[sys.argv.index("--plan") + 1])) if "--plan" in sys.argv else json.load(open("wd_plan.json"))
    amd.login_cached()
    L("=== WORKING DENIALS ACT %s dry=%s items=%d ===" % (datetime.date.today(), dry, len(plan)))
    res = {}
    for it in plan:
        L("%s v%s %s %s: %s" % (it["who"], it["vid"], it["fix"], it.get("note", ""), "..."))
        try: res[it["vid"]] = act(it, dry)
        except Exception as e: res[it["vid"]] = "ERROR %s" % str(e)[:160]; L("  ERROR %s" % str(e)[:160])
    L("=== done: %s ===" % json.dumps({k: str(v)[:60] for k, v in res.items()}))
    ok = {str(k): datetime.date.today().strftime("%-m/%-d") for k, v in res.items() if "-> 204" in str(v)}
    if ok and not dry:
        prev = json.load(open("wd_resubmitted.json")) if os.path.exists("wd_resubmitted.json") else {}
        prev.update(ok); json.dump(prev, open("wd_resubmitted.json", "w"), indent=1); L("marked %d visits RESUBMITTED" % len(ok))
