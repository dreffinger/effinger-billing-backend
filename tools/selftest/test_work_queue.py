#!/usr/bin/env python3
# PLAIN ENGLISH (self-test, 11/26/2026 - the work queue: William's answers "Yes, act" on denials and unpaid claims)
# Proves offline, on invented charts and the stand-in AdvancedMD these self-tests use (amd.post answered BY ACTION - gettxhistory,
#   getchargedetaildataicd10, getdemographic read invented rows, addpayments is recorded; the rebill helpers are recorders; no network):
#   T. ONE denial-code table (TABLE in working_denials.py): the board and the aging engine read it; 27/26/200/31/49 are wrong payer, CO-151 the re-date;
#      every code in the repository's denial data has a rule; every old board row kept its meaning.
#   P. the planner's rules, its holds and guards, and no name / birth date / chart number in work_queue.json.
#   A. the actor: dry by default, its skips (paid since the plan, the 30-day wait, watch / FLO99), ONE action per visit, the run cap,
#      the idempotent second start (its own register).
#   W. the write-off code guard and WOINSBANK's Treasury match.
#   R. the recovered block.   X. columns.txt agrees with billing_button.txt: no second rebill after dx_primary_fix.
#   F. the independent review of 11/26/2026 - ONE named check per finding (F1-F11): MATCHED-only Treasury rows, payments by posting date, the
#      crossover secondary, FLO99 on any line, the re-date's partial writes, overlapping runs, the payer's own claim number, step / code tied to
#      the rule, AdvancedMD's fault text kept out of the register, a dry start that buys nothing, the deceased guard before any edit.
#   CB / G / CH / SW (12/10/2026; William 12/9/2026: the queue takes back the cards it no longer needs him for). CB: a hand-back (a CARD-BACK
#      register line) ends the open-card hold, and the card is made again when a rule needs him again. G: the e-mail's parser reads every card
#      text the actor writes; the cards the actor itself makes and the one sentence per back-end rule are read out of its source. CH: a new
#      card's chart number is read from its charge. SW1-SW24: the evening hand-back (work_queue_act.py --stale-cards), each in a folder of its own.
# Run: python3 tools/selftest/test_work_queue.py   Never touches: AMD, Drive, the board. Writes only to a temp directory.
import datetime, glob, json, os, re, sys, tempfile, types
import socket as _socket
def _no_network(*a, **k): raise RuntimeError("this self-test must not use the network")
_socket.socket.connect = _no_network; _socket.socket.connect_ex = _no_network; _socket.create_connection = _no_network
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP = tempfile.mkdtemp(prefix="selftest_wq_"); os.chdir(TMP); os.makedirs("registers"); os.makedirs("outbox")
os.environ["BILLING_WORKSPACE"] = TMP
os.environ["DECEASED_CACHE"] = os.path.join(TMP, "registers", "deceased_cache.json")      # the guard's cache in the temp directory, never the repository's
json.dump({"car1": ["FLO02", "Medicare"], "car2": ["BCBS", "Florida Blue"], "car3": ["FLO99", "FCC"], "car4": ["UNI20", "UHC"], "car5": ["VACCN", "VA CCN"],
           "car6": ["UHCMA", "UHC Dual Complete"], "car7": ["TRI05", "TRICARE For Life"], "car8": ["MCAD", "Florida Medicaid"]}, open("carriers.json", "w"))
sys.path.insert(0, os.path.join(ROOT, "scripts", "helpers")); sys.path.insert(1, os.path.join(ROOT, "core"))
FAILS = []
def check(name, cond, extra=""):
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)[:300]))
    if not cond: FAILS.append(name)

import working_denials, work_queue as wq, work_queue_act as act
TODAY = datetime.date.today(); D = lambda n: (TODAY - datetime.timedelta(days=n)).isoformat()
# the date of service of the CO-151 re-date cases (A16, F5, F10): 40 days back - or 41 on the few days a year when 40 days back IS the last day of
# its month. The re-date rightly refuses a claim "already dated the last day of its month", and these cases are about a re-date that is made:
# with D(40) they failed on those days (12/10/2026 was one: 40 days back was 10/31) and passed on every other day.
RD = D(41) if wq.last_day_of_month(TODAY - datetime.timedelta(days=40)) == TODAY - datetime.timedelta(days=40) else D(40)
WD = working_denials

# ------------------------------------------------------------------ T. the ONE table
_wds = [open(os.path.join(ROOT, d, "working_denials.py")).read() for d in ("boards", os.path.join("scripts", "helpers"))]
check("T1 ONE table: the board's DENIAL_RULES comes from its TABLE, and both copies of working_denials.py are the same file", _wds[0] == _wds[1]
      and WD.DENIAL_RULES == {k: (v[0], v[1]) for k, v in WD.TABLE.items()})
check("T2 27/26/200/31/49 are wrong payer on the board and in the aging family",
      all(WD.DENIAL_RULES[c][0] == "COB" for c in ("27", "26", "200", "31", "49")) and {"27", "26", "200", "31", "49"} <= WD.family("WRONG_PAYER"))
check("T3 CO-151 is the CCM re-date (FIX, family REDATE; aging keeps 151 in its non-covered set for a non-CCM line)",
      WD.DENIAL_RULES["151"][0] == "FIX" and "re-date" in WD.DENIAL_RULES["151"][1] and WD.family("REDATE") == {"151"})
for rel in ("tools/button/aging_refresh.py", "scripts/helpers/aging_refresh.py"):
    t_ = open(os.path.join(ROOT, rel)).read()
    m_ = re.search(r'^INFO_REASONS = \(([^)]*)\)', t_, re.M)
    check("T4 %s takes its code sets from the one table, and its INFO_REASONS (mirror.py's marker) is the table's" % rel,
          "from working_denials import family as _family" in t_ and '_family("WRONG_PAYER")' in t_ and m_ is not None
          and set(re.findall(r'"([0-9A-Z]+)"', m_.group(1))) == set(WD.INFO_REASONS))
old = {"16": "FIX", "B9": "FIX", "58": "REVIEW", "22": "COB", "29": "TIMELY", "204": "REVIEW", "242": "CRED", "1": "PATIENT", "18": "DUPLICATE", "45": "CONTRACTUAL", "246": "INFO"}
check("T5 old rows keep their disposition", all(WD.DENIAL_RULES[k][0] == v for k, v in old.items()))
seen = set()
w = json.load(open(os.path.join(ROOT, "reports", "button", "working_denials_latest.json")))
for v in w.get("visits", []):
    for c in v.get("codes") or []: seen.add(wq.norm(str(c).split("/")[-1]))
for l in wq.era_lines(glob.glob(os.path.join(ROOT, "practices", "ehpa", "registers", "era_denials_*.json"))):
    for ch in l["charges"]: seen |= {c for _, c in ch["carc"]}
missing = sorted(c for c in seen if c and working_denials.triage(c)[0] == "UNCLASSIFIED")
check("T6 every denial code in the repository's data has a rule or REVIEW (%d codes)" % len(seen), not missing, missing)

# ------------------------------------------------------------------ P. the planner
def ev_wd(vid, pid, carc, cpt="99309", carrier="BCBS", dos=D(60), bal=200.0, codes=None):
    return {"pid": pid, "visitid": vid, "carrier": carrier, "dos": dos, "cpt": cpt, "carc": carc, "codes": codes or ["CO/CO" + carc], "status": "OPEN", "open_balance": bal, "amt": bal, "rarc": []}
def ag(vid, pid, rec, rule, payer="FLO02", dos=D(100), bal=50.0, secondary="", sent=D(70), paid_by="", carcs=""):
    return {"visitid": vid, "pid": pid, "rec": rec, "rule": rule, "payer": payer, "dos": dos, "bal": bal, "secondary": secondary, "sent": sent, "paid_by": paid_by, "carcs": carcs, "cpts": "99309", "mods": ""}
inputs = {
 "wd": {"asof": TODAY.isoformat(), "visits": [ev_wd("1", "11", "27"), ev_wd("2", "12", "16"), ev_wd("3", "13", "B9", carrier="FLO02"), ev_wd("4", "14", "B9", cpt="99487", codes=["CO/COB9"]),
                                              ev_wd("5", "15", "29"), ev_wd("6", "16", "16", dos=D(400)), ev_wd("7", "17", "16"), ev_wd("8", "18", "226"), ev_wd("13", "23", "22", carrier="FLO99"), ev_wd("24", "34", "B9")]},
 "era": [{"visitid": "2", "pid": "", "carrier": "BCBS", "dos": D(60), "claimstatus": 1, "charges": [{"cpt": "99309", "charge": "70002", "carc": [("CO", "16")], "rarc": ["MA63"]}], "rarc": [], "when": D(5), "icn": "", "file": "x"},
         {"visitid": "6", "pid": "", "carrier": "BCBS", "dos": D(400), "claimstatus": 1, "charges": [{"cpt": "99309", "charge": "70006", "carc": [("CO", "16")], "rarc": ["MA63"]}], "rarc": [], "when": D(5), "icn": "", "file": "x"},
         {"visitid": "9", "pid": "", "carrier": "FLO02", "dos": D(40), "claimstatus": 1, "charges": [{"cpt": "99487", "charge": "70009", "carc": [("CO", "151")], "rarc": []}, {"cpt": "99489", "charge": "70010", "carc": [("CO", "234")], "rarc": []}], "rarc": [], "when": D(3), "icn": "", "file": "x"}],
 "aging": {"asof": TODAY.isoformat(), "rows": [ag("9", "19", "WAIT", "sent 0-30 days ago - inside normal adjudication"),
                                               ag("10", "20", "CORRECT & RESEND", "primary paid - cost-share belongs to the live secondary on the chart: move it there and bill", secondary="TRI05", paid_by="FLO02"),
                                               ag("11", "21", "CORRECT & RESEND", "primary paid - cost-share belongs to the live secondary on the chart: move it there and bill", secondary="HUM01 WEL04", paid_by="FLO02"),
                                               ag("12", "22", "WRITE OFF", "primary unpaid > 12 months from DOS, no adjudication -> WOINS untimely (dated note)", dos=D(400)),
                                               ag("14", "24", "WRITE OFF", "primary paid, no secondary on the chart -> WOCLTREQ cost-share (10/13 rule: nothing stays on the patient)", paid_by="FLO02"),
                                               ag("15", "25", "CORRECT & RESEND", "sent 91-120 days ago, no answer -> verify the plan, fix and resend as original", sent=D(100)),
                                               ag("16", "26", "CORRECT & RESEND", "sent 61-90 days ago, no answer -> claim-status check; no record at the payer = resend as original", payer="BCBS", sent=D(70)),
                                               ag("17", "27", "CORRECT & RESEND", "sent 61-90 days ago, no answer -> claim-status check; no record at the payer = resend as original", sent=D(70)),
                                               ag("18", "28", "CORRECT & RESEND", "sent 91-120 days ago, no answer -> verify the plan, fix and resend as original", sent=D(100)),
                                               ag("19", "29", "WRITE OFF", "primary unpaid > 12 months from DOS, no adjudication -> WOINS untimely (dated note)", dos=D(400)),
                                               ag("20", "30", "CORRECT & RESEND", "sent 91-120 days ago, no answer -> verify the plan, fix and resend as original", sent=D(100)),
                                               ag("21", "31", "WAIT", "sent 31-60 days ago - watch", payer="BCBS", sent=D(80)), ag("22", "32", "WAIT", "sent 31-60 days ago - watch", payer="BCBS")]},
 "ledger": {"21|BCBS": {"vid": "21", "pid": "31", "payer": "BCBS", "answer": "paid", "final": True, "sent": D(80), "dos": D(90)},
            "22|BCBS": {"vid": "22", "pid": "32", "payer": "BCBS", "answer": "not found", "final": False, "sent": D(70), "dos": D(80)}},
 "cs": {"21": {"checks": ["CHK777"], "paid_on": D(20), "paid": 88.0, "icn": "ICN21"}},
 "acted": {"18": {"acted": TODAY - datetime.timedelta(days=10), "card": {}, "tries": 1}}, "rebilled": {}, "watch": {"19"}, "board": {"30"}, "appeals": {}}
q = wq.build(inputs, TODAY); R = {r["visitid"]: r for r in q["rows"]}
expect = {"1": "COB-WRONG-PAYER", "2": "FIX-DX-0914", "3": "FIX-HOSPICE-0920", "4": "WO-CCM-HOSPICE-1015", "5": "OWNER-APPEAL", "6": "OWNER-PAST-12M-1120", "7": "OWNER-CORRECT",
          "8": "OWNER-RECORDS", "9": "FIX-REDATE-1004", "10": "BILL-SECONDARY-1015", "11": "LOOKUP-TWO-SECONDARIES-1205", "12": "WO-OLD-1102", "13": "HOLD-FLO99-0922",
          "14": "WAIT-COSTSHARE-12M", "15": "RESEND-SILENT-NOROUTE-1015", "16": "STATUS-BY-NEED-1110", "17": "WAIT-SILENT", "18": "WAIT-ACTED-30D", "19": "HOLD-TF-WATCH-1006",
          "20": "HOLD-BOARD", "21": "WO-PAID-NOT-POSTED-1102", "22": "RESEND-NOT-ON-FILE-1110", "24": "COB-WRONG-PAYER"}
for vid, rule in expect.items():
    check("P1 visit %s -> %s" % (vid, rule), (R.get(vid) or {}).get("rule") == rule, (R.get(vid) or {}).get("rule"))
check("P2 the 11/2 rule names its code (WOINS) and the CCM hospice rule WONCS", R["12"].get("code") == "WOINS" and R["4"].get("code") == "WONCS")
check("P4 (12/5/2026) a hospice denial from a plan that is not Original Medicare is planned as a wrong-payer row (CASCADE), never the GV fix",
      R["24"]["step"] == "CASCADE" and "not Original Medicare" in R["24"].get("why", "") and R["3"]["step"] == "HOSPICE_GV", (R["24"], R["3"]))
# 12/5/2026 (William's answer "GV + hospice-only write-off"): a care-management visit of a hospice chart goes in with GV, and ONLY a hospice denial (CO-B9) writes a
# care-management line off - a queue of its own, so the counts and the actor checks below see the inputs above unchanged
_ccm = lambda vid, pid, rule, carcs: dict(ag(vid, pid, "WRITE OFF", rule, carcs=carcs), cpts="99487 99489", mods="GV")
q8 = wq.build({"wd": {"asof": TODAY.isoformat(), "visits": [ev_wd("41", "51", "16", cpt="99487", codes=["CO/CO16"]), ev_wd("42", "52", "B9", cpt="99490", carrier="FLO02", codes=["CO/COB9"])]},
               "aging": {"asof": TODAY.isoformat(), "rows": [_ccm("43", "53", "CCM denied on a hospice patient (GV, 16) -> WONCS, no appeal (10/15 rule)", "16"),
                                                             _ccm("44", "54", "CCM denied on a hospice patient (CO-B9) -> WONCS, no appeal (10/4 and 10/15 rule, CO-B9 only since 12/5)", "B9"),
                                                             dict(_ccm("45", "55", "CCM denied on a hospice patient (GV, 16) -> WONCS, no appeal (10/15 rule)", "16"), dos=D(400)),
                                                             dict(_ccm("46", "56", "CCM denied on a hospice patient (CO-B9) -> WONCS, no appeal (10/4 and 10/15 rule, CO-B9 only since 12/5)", "B9"), dos=D(400)),
                                                             dict(_ccm("47", "57", "CCM denied on a hospice patient (GV, 16) -> WONCS, no appeal (10/15 rule)", ""), dos=D(400))]}}, TODAY)
R8 = {r["visitid"]: r for r in q8["rows"]}
check("P10 (12/5/2026) only a hospice denial writes a care-management line off: CCM denied CO-16 is corrected like any denial - also an ageing row that an older engine wrote off "
      "for GV alone; CCM denied CO-B9, with GV or without, is WONCS",
      R8["41"]["rule"] == R8["43"]["rule"] == "OWNER-CORRECT" and R8["42"]["rule"] == R8["44"]["rule"] == "WO-CCM-HOSPICE-1015" and R8["42"].get("code") == R8["44"].get("code") == "WONCS"
      and "CO-B9 only since 12/5/2026" in wq.RULES["WO-CCM-HOSPICE-1015"][3], {k: (R8[k].get("rule"), R8[k].get("code")) for k in sorted(R8)})
check("P11 (12/5/2026) past 12 months the 11/2 rule writes off only the hospice denial: an ageing row an older engine wrote off for GV alone (CO-16) is corrected "
      "like any denial, one with no denial code is not written off at all, and CO-B9 is WONCS by the 11/2 rule",
      R8["45"]["rule"] == "OWNER-CORRECT" and not R8["47"]["rule"].startswith("WO-") and R8["47"]["step"] != "WRITE_OFF"
      and R8["46"]["rule"] == "WO-OLD-1102" and R8["46"].get("code") == "WONCS" and R8["46"].get("codes") == ["B9"], {k: (R8[k].get("rule"), R8[k].get("code")) for k in ("45", "46", "47")})
check("P3 the re-date goes to the last day of the DOS month", R["9"].get("redate_to") == wq.last_day_of_month(datetime.date.fromisoformat(D(40))).isoformat())
check("P4 the paid-not-posted row carries the check number and ICN from the claim-status run file", R["21"].get("checks") == ["CHK777"] and R["21"].get("icn") == "ICN21")
check("P5 every row has a rule id, a step, a turn and a due date", all(r.get("rule") in wq.RULES and r.get("step") and r.get("turn") and r.get("due") for r in q["rows"]))
txt = json.dumps(q)
check("P6 no name / birth date / chart-number key in work_queue.json", not re.search(r'"(patient|name|dob|chart|member|subscribernum|mbi)"\s*:', txt))
check("P7 a remit's chart NUMBER is never copied", "HF0000000" not in json.dumps(wq.build({"era": [dict(inputs["era"][0], chart="HF0000000")], "aging": inputs["aging"], "wd": inputs["wd"]}, TODAY)))
check("P8 code_for: only named codes come back", wq.code_for("denied CO-29 timely filing -> WOLATE") == "WOLATE" and wq.code_for("bundled -> contractual write-off") is None)
fu = wq.build(dict(inputs, appeals={"5": D(31), "7": D(3)}), TODAY); F = {r["visitid"]: r for r in fu["rows"]}
check("P9 William's 'sent' starts the 30-day follow-up: due 30 days after the appeal went out", F["5"]["rule"] == "FOLLOWUP-APPEAL-1126" and F["5"]["due"] == TODAY.isoformat()
      and F["7"]["rule"] == "FOLLOWUP-APPEAL-1126" and F["7"]["due"] == (TODAY + datetime.timedelta(days=27)).isoformat(), (F["5"], F["7"]))
# P12 (12/5/2026): a hospice denial (CO-B9) is triaged with the visit's BILLABLE procedure - the no-charge reporting lines (1123F / 1124F, M0004) are
#   never the code a reason is read against (1123F sorts before 99xxx: every reason read INFO, and the 9/20/2026 GV re-send became an owner card)
HOSP_EM = "hospice CO-B9 on an E/M -> rebill Medicare with GV"
_hag = lambda vid, pid, rule=HOSP_EM, rec="CORRECT & RESEND", dos=D(100): dict(ag(vid, pid, rec, rule, dos=dos, carcs="B9"), cpts="1123F 99309 M0004")
q12 = wq.build({"wd": {"asof": TODAY.isoformat(), "visits": [ev_wd("61", "71", "B9", carrier="FLO02", dos=D(100), codes=["CO/COB9", "CO/CO246"])]},
                "era": [{"visitid": "63", "pid": "73", "carrier": "FLO02", "dos": D(100), "claimstatus": 1, "when": D(1), "icn": "", "file": "x", "rarc": [],
                         "charges": [{"cpt": "1124F", "charge": "70631", "carc": [("CO", "246")], "rarc": ["N620"]}, {"cpt": "99309", "charge": "70632", "carc": [("CO", "B9")], "rarc": []}]}],
                "aging": {"asof": D(2), "rows": [_hag("61", "71"), _hag("62", "72"), _hag("64", "74", rule="hospice CO-B9 and DOS > 12 months -> untimely write-off", rec="WRITE OFF", dos=D(400))]}}, TODAY)
R12 = {r["visitid"]: r for r in q12["rows"]}
check("P12 (12/5/2026) a hospice CO-B9 on a visit with a reporting line (1123F / 1124F / M0004) is read against its billable code: the GV re-send to Medicare "
      "(denials board and ageing page, the ageing page alone, a remit alone) and past 12 months William's hospice card - never OWNER-NO-RULE",
      [(R12.get(v_) or {}).get("rule") for v_ in ("61", "62", "63", "64")] == ["FIX-HOSPICE-0920"] * 3 + ["OWNER-HOSPICE-OLD"], {k: R12[k].get("rule") for k in sorted(R12)})
# P13 - and a remit's reporting line keeps its own reasons and remarks to itself (INFO whatever they are): read against the billable code they would make
#   a correction card of a no-charge line, the dx cascade of its remark, or take a hospice visit away from the GV re-send
_era13 = lambda vid, lines: {"visitid": vid, "pid": "8" + vid, "carrier": "FLO02", "dos": D(100), "claimstatus": 1, "when": D(1), "icn": "", "file": "x", "rarc": [],
                             "charges": [{"cpt": c_, "charge": "7%s%d" % (vid, i), "carc": [("CO", k_)], "rarc": r_} for i, (c_, k_, r_) in enumerate(lines)]}
q13 = wq.build({"era": [_era13("65", [("99309", "45", []), ("1123F", "16", ["N620"])]), _era13("66", [("99309", "B9", []), ("1123F", "16", [])]),
                        _era13("67", [("99309", "16", ["MA130"]), ("1123F", "16", ["M76"])])], "aging": {"asof": D(2), "rows": []}}, TODAY)
R13 = {r["visitid"]: r for r in q13["rows"]}
check("P13 (12/5/2026) a remit's reporting line drives nothing: its own CO-16 makes no card, it does not take a hospice CO-B9 from the GV re-send, and its dx "
      "remark (M76) does not start the dx cascade - the billable line's CO-16 MA130 is William's correction card",
      "65" not in R13 and (R13.get("66") or {}).get("rule") == "FIX-HOSPICE-0920" and (R13.get("67") or {}).get("rule") == "OWNER-CORRECT"
      and R13["67"].get("rarc") == ["MA130"] and "MA130" in R13["67"].get("kind", ""), {k: (R13[k].get("rule"), R13[k].get("rarc")) for k in sorted(R13)})

# ------------------------------------------------------------------ the stand-in AdvancedMD
import amd
CH = {}      # charge id -> dict(pid, vid, cpt, carrier, dos, insbal, patbal, billdate, pays=[(date, amt) or {date, amt, createtime, carrier, check, icn}], insbills, void)
POSTS = []; CALLS = []
PLANS = {}      # chart -> [(carN, sequence, begin date, end date)] (12/5/2026: the coverage-date guard)
RAISE = set(); FAULTPOST = set(); VOID_FAIL = set(); NEWV = [99000]; SA = {"newcharges_fault": False}      # stand-in switches of the F checks
CARNUM = {"FLO02": "1", "BCBS": "2", "FLO99": "3", "UNI20": "4", "VACCN": "5", "UHCMA": "6", "TRI05": "7", "MCAD": "8"}      # carriers.json above: carN -> the payment's carrierfid is N
def charge(cid, pid, vid, carrier="FLO02", cpt="99309", insbal=100.0, patbal=0.0, dos=D(400), billdate=D(200), pays=(), insbills=()):
    CH[cid] = dict(pid=pid, vid=vid, carrier=carrier, cpt=cpt, insbal=insbal, patbal=patbal, dos=dos, billdate=billdate, pays=list(pays), insbills=list(insbills), void="0")
def mdy(iso): y, m, d = iso.split("-"); return "%s/%s/%s" % (m, d, y)
def _pays(c):
    for p in c["pays"]:
        p = p if isinstance(p, dict) else {"date": p[0], "amt": p[1]}
        yield dict({"createtime": p["date"], "carrier": c["carrier"], "check": "", "icn": "", "reasons": []}, **p)
def stand_in(body, timeout=180, **k):
    act_ = re.match(r'<ppmdmsg action="([^"]*)"', body).group(1)
    if act_ == "gettxhistory":
        pid = re.search(r'patientid="(\d+)"', body).group(1); vid = re.search(r'visitid="(\d+)"', body).group(1)
        rows = "".join('<charge id="%s" visit="%s" proccode="%s" carrier="%s" dos="%s" insbal="%.2f" patbal="%.2f" billdate="%s" fee="100.00" void="%s">%s</charge>' % (
            cid, c["vid"], c["cpt"], c["carrier"], mdy(c["dos"]), c["insbal"], c["patbal"], mdy(c["billdate"]) if c["billdate"] else "", c["void"],
            "".join('<payment amount="%.2f" date="%s" createtime="%s 10:00:00 AM" carrier="%s" checknumber="%s" void="0"><payreasonlist>%s</payreasonlist></payment>' % (
                p["amt"], mdy(p["date"]), mdy(p["createtime"]), p["carrier"], p["check"],
                "".join('<payreason code="%s" amount="%.2f"/>' % (k, a) for k, a in p["reasons"])) for p in _pays(c)))
            for cid, c in CH.items() if c["pid"] == pid and (vid == "0" or c["vid"] == vid))
        return "<PPMDResults><Results>%s</Results></PPMDResults>" % rows
    if act_ == "getchargedetaildataicd10":
        cid = re.search(r'chargeid="(\d+)"', body).group(1); c = CH[cid]
        pays = "".join('<payment id="pay%s%d" paymentcode="PE" date="%s" amount="%.2f" checknumber="%s" carrierfid="%s" origrefnum="%s" void="0"/>' % (
            cid, i, mdy(p["date"]), p["amt"], p["check"], CARNUM.get(p["carrier"], ""), p["icn"]) for i, p in enumerate(_pays(c)))
        bills = "".join('<insbill carriername="%s" billeddate="%s" paperedi="%s" claimrun="%s"/>' % (b.get("carrier", ""), mdy(b["date"]), b.get("paperedi", "E"), b.get("run", "1"))
                        for b in c["insbills"])
        return ('<PPMDResults><Results><patient id="pat%s"/><visit id="vst%s" date="%s" profile="prof1" insorder="1,2"/><charge id="charge%s" insbalance="%.2f" insportion="%.2f" '
                'patportion="0.00" patbalance="0.00">%s</charge>%s</Results></PPMDResults>') % (c["pid"], c["vid"], mdy(c["dos"]), cid, c["insbal"], c["insbal"], pays, bills)
    if act_ == "getdemographic":
        m_ = re.search(r'patientid="(?:pat)?(\d+)"', body); pid = m_.group(1) if m_ else "1"
        plans = PLANS.get(pid) or [("car1", "1", "", ""), ("car2", "2", "", "")]
        return '<PPMDResults><Results><patient id="pat%s" name="chart one" dob=""/><respparty id="resp1"/>%s</Results></PPMDResults>' % (pid, "".join(
            '<insplan id="ins%d" carrier="%s" sequence="%s" begindate="%s" enddate="%s"/>' % (i + 1, car, seq, mdy(b) if b else "", mdy(e) if e else "") for i, (car, seq, b, e) in enumerate(plans)))
    if act_ == "addpayments":
        if any("charge%s" % x in body for x in RAISE): raise RuntimeError("the connection dropped")
        if any("charge%s" % x in body for x in FAULTPOST):
            return '<PPMDResults><Error><Fault><detail><description>Patient INVENTED, PERSON 19500101 is locked by another user</description></detail></Fault></Error></PPMDResults>'
        POSTS.append(body); return '<PPMDResults success="1"/>'
    if act_ == "addvisit":
        NEWV[0] += 1; return '<PPMDResults><Results><visit id="vst%d"/></Results></PPMDResults>' % NEWV[0]
    if act_ == "updvisitwithnewcharges":
        if SA["newcharges_fault"]: return '<PPMDResults><Error><Fault><detail><description>invalid diagnosis pointer</description></detail></Fault></Error></PPMDResults>'
        nv = re.search(r'<visit id="vst(\d+)"', body).group(1); pid = re.search(r'patientid="pat(\d+)"', body).group(1)
        for i, (d, pc) in enumerate(re.findall(r'<charge id=""[^>]*begindate="([^"]*)"[^>]*proccode="([^"]*)"', body)):
            m_, d_, y_ = d.split("/"); charge("6%s%d" % (nv, i), pid, nv, cpt=pc.replace("pcode", ""), dos="%s-%s-%s" % (y_, m_, d_), billdate="")
        return '<PPMDResults><Results success="1"/></PPMDResults>'
    raise AssertionError("the stand-in AdvancedMD has no answer for %s" % act_)
amd.post = stand_in; amd.login_cached = lambda psw=None: ("https://web", "tok")
sys.modules.setdefault("era_post", types.ModuleType("era_post"))      # the real one opens a log beside itself in the repository at import
import freq1_visit, move_to_ins, dx_primary_fix, working_denials_act, resave
freq1_visit.run = lambda vid, cid, seq: CALLS.append(("freq1", str(vid), str(seq))) or "freq1 + rebill seq %s -> 204" % seq
freq1_visit.reroute = lambda vid, cid, order, seq=None, dry=False: CALLS.append(("reroute", str(vid), order, dry)) or ("DRY reroute" if dry else "order set | freq1 + rebill seq 1 -> 204")
move_to_ins.move = lambda cid, seq=None, dry=False, rebill_seq=None, rebill=True: CALLS.append(("move", str(cid), seq, dry, rebill)) or ("DRY move" if dry else "moved 0.00")
dx_primary_fix.fix_visit = lambda pid, vid, cid, seq="1", dry=False, bad=None, icn=None: CALLS.append(("dx", str(vid), icn, dry)) or ("DRY v%s move" % vid if dry else "MOVE v%s -> freq7 icn %s + rebill seq 1 -> 204" % (vid, icn))
_WDA_ACT = working_denials_act.act      # the real one, for WD1 (its read-back before the claim goes out)
working_denials_act.act = lambda item, dry: CALLS.append(("hospice", str(item["vid"]), dry)) or ("DRY save" if dry else "freq1 + rebill seq 1 -> 204")
import xml.etree.ElementTree as ET, deceased_guard
def visit_charges(cid):      # the visit of a charge as resave.visit_charges answers: visit (its insurance order), patient, every live charge's detail
    c0 = CH[str(cid)]
    lines = [ET.fromstring('<charge id="charge%s" proccode="pcode%s" diagcodes="dcode1 dcode2" pos="31" tos="01" units="1" fee="%.2f" modcodes="%s"/>' % (k, c["cpt"], c["insbal"], c.get("mods", "")))
             for k, c in CH.items() if c["vid"] == c0["vid"] and c["void"] != "1"]
    return ET.fromstring('<visit id="vst%s" insorder="1" episode="ep1" profile="prof1" facility="fac1"/>' % c0["vid"]), ET.fromstring('<patient id="pat%s"/>' % c0["pid"]), lines
resave.visit_charges = visit_charges
import ins_update
def _end_date(pid, insid, **ch):      # William 12/5/2026 (rule 3): the end-date is recorded and the stand-in plan ends that day
    CALLS.append(("enddate", str(pid), str(insid), ch.get("enddate")))
    pl = list(PLANS.get(str(pid)) or [("car1", "1", "", ""), ("car2", "2", "", "")]); i = int(str(insid).replace("ins", "")) - 1
    m_, d_, y_ = ch["enddate"].split("/"); pl[i] = pl[i][:3] + ("%s-%s-%s" % (y_, m_, d_),); PLANS[str(pid)] = pl
    return True, "updated"
ins_update.update = _end_date
deceased_guard.check = lambda pid, dos, carrier=None, proc=None, allow_lookup=True: (False, "no death on record")
import void_tx
def _void_charge(pid, cid):
    if str(cid) in VOID_FAIL: return False, "the charge has activity"
    CH[str(cid)]["void"] = "1"; return True, "voided"
void_tx.charge_state = lambda cid: (None, [], []); void_tx.void_charge = _void_charge
AGING_TXT = {"WOINS": "primary unpaid > 12 months from DOS, no adjudication -> WOINS untimely (dated note)",
             "WOCLTREQ": "primary paid > 12 months ago, the secondary's window is closed -> WOCLTREQ"}

def run(rows, *flags):
    json.dump({"planned": D(1) + "T00:00:00Z", "rows": rows}, open("registers/work_queue.json", "w"))
    out = []
    a = act.parse(["--registers", "registers", "--repo", "/nonexistent", "--stamp", "2026-11-26T0900Z"] + list(flags))
    act.Actor(a, out=out.append).run()
    return out
def qrow(vid, pid, rule, **kw):
    r = {"visitid": vid, "pid": pid, "payer": kw.pop("payer", "FLO02"), "dos": D(400), "amount": 100.0, "step": wq.RULES[rule][0], "rule": rule, "turn": wq.RULES[rule][1], "due": TODAY.isoformat()}
    r.update(kw)
    if rule == "WO-OLD-1102" and "aging_rule" not in r and r.get("code") in AGING_TXT: r["aging_rule"] = AGING_TXT[r["code"]]      # as the planner writes it
    return r
def sweep(rows, board, *flags, port=None, asof=None, planned=None):      # 12/10/2026: the evening hand-back (work_queue_act.py --stale-cards) - the SW checks
    json.dump({"planned": planned or D(0) + "T09:00:00Z", "today": TODAY.isoformat(), "rows": rows}, open("registers/work_queue.json", "w"))
    json.dump(board, open("board_items.json", "w")); out = []
    a = act.parse(["--registers", "registers", "--repo", "/nonexistent", "--stamp", "2026-11-26T0930Z", "--stale-cards", "--items", "board_items.json",
                   "--asof", asof or D(0) + "T09:30:00Z"] + list(flags))
    return act.Actor(a, port=port, out=out.append).stale_cards(), out

# ------------------------------------------------------------------ A. the actor
charge("70101", "101", "801"); charge("70102", "102", "802", pays=[(D(0), 25.0)]); charge("70103", "103", "803")
charge("70104", "104", "804", carrier="FLO99"); charge("70105", "105", "805"); charge("70106", "106", "806", billdate=D(10))
open("registers/rebill_log.jsonl", "w").write(json.dumps({"at": D(5) + "T01:00:00Z", "visit": "805", "charge": "70105", "seq": 1, "status": 204, "by": "x"}) + "\n")
json.dump({"items": [{"id": "w", "visits": [{"vid": "803"}]}]}, open("registers/tf_writeoff_watch.json", "w"))
rows = [qrow("801", "101", "WO-OLD-1102", code="WOINS"), qrow("802", "102", "WO-OLD-1102", code="WOINS"), qrow("803", "103", "WO-OLD-1102", code="WOINS"),
        qrow("804", "104", "WO-OLD-1102", code="WOINS"), qrow("805", "105", "RESEND-NOT-ON-FILE-1110"), qrow("806", "106", "RESEND-NOT-ON-FILE-1110")]
out = run(rows)
check("A1 dry by default: nothing posted, nothing rebilled, the register is the _dry file", not POSTS and not [c for c in CALLS if c[0] == "freq1"] and os.path.exists("registers/work_queue_act_2026-11-26T0900Z_dry.jsonl")
      and not os.path.exists("registers/work_queue_act_2026-11-26T0900Z.jsonl"), (POSTS, CALLS))
out = run(rows, "--live")
check("A2 live: the 11/2 write-off posts WOINS for the live insurance balance", len(POSTS) == 1 and 'code="WOINS"' in POSTS[0] and 'amount="100.00"' in POSTS[0] and "charge70101" in POSTS[0], POSTS)
J = "\n".join(out)
check("A3 skip: a payment came since the plan", "SKIP v802" in J and "payment came since the plan" in J)
check("A4 skip: on the timely-filing watch", "SKIP v803" in J and "timely-filing watch" in J)
check("A5 skip: FLO99 balance", "SKIP v804" in J and "FLO99" in J)
check("A6 skip: re-sent by any helper in the last 30 days (rebill_log) and a recent bill date", "SKIP v805" in J and "SKIP v806" in J and "30-day wait" in J)
reg = [json.loads(l) for l in open("registers/work_queue_act_2026-11-26T0900Z.jsonl")]
check("A7 the register: ids, action, rule id, dollars, result only", len(reg) == 1 and set(reg[0]) <= {"at", "stamp", "visit", "pid", "action", "rule", "dollars", "result", "ok", "live", "code"}
      and reg[0]["rule"] == "WO-OLD-1102" and reg[0]["dollars"] == 100.0, reg)
n_posts = len(POSTS); out = run(rows, "--live")
check("A8 idempotent: a second start the same day acts on nothing (its own register)", len(POSTS) == n_posts and "SKIP v801" in "\n".join(out) and "acted on" in "\n".join(out), out[-1:])
charge("70111", "111", "811", insbal=60.0); charge("70112", "112", "812", insbal=70.0)
POSTS.clear(); CALLS.clear()
out = run([qrow("811", "111", "WO-OLD-1102", code="WOINS"), qrow("811", "111", "RESEND-NOT-ON-FILE-1110")], "--live")
check("A9 one action per visit per run (two rows for one visit -> one action)", len(POSTS) + len([c for c in CALLS if c[0] == "freq1"]) == 1 and "one action per visit" in "\n".join(out), (POSTS, CALLS))
charge("70113", "113", "813"); charge("70114", "114", "814")
POSTS.clear()
out = run([qrow("813", "113", "WO-OLD-1102", code="WOINS"), qrow("814", "114", "WO-OLD-1102", code="WOINS")], "--live", "--max", "1")
check("A10 the run's cap: --max 1 acts once, the rest waits for the next run", len(POSTS) == 1 and "LATER" in "\n".join(out))
charge("70115", "115", "815"); CALLS.clear()
out = run([qrow("815", "115", "COB-WRONG-PAYER")], "--live")
check("A11 wrong payer is listed for the run's RULE C cascade - nothing sent", not CALLS and "CASCADE v815" in "\n".join(out))
out = run([qrow("815", "115", "COB-WRONG-PAYER")], "--live", "--reroute", "815=2,1")
check("A12 --reroute does ONE re-route with the cascade's order", CALLS == [("reroute", "815", "2,1", False)], CALLS)
charge("70116", "116", "816", dos=D(100)); CALLS.clear()
out = run([qrow("816", "116", "FIX-DX-0914", dos=D(100))], "--live")
check("A13 a dx correction with no payer claim number is William's card, never a guess", not CALLS and "CARD v816" in "\n".join(out) and "OWNER-NO-ICN" in "\n".join(out), out)
charge("70117", "117", "817", dos=D(100)); CALLS.clear()
out = run([qrow("817", "117", "FIX-DX-0914", dos=D(100), icn="ICN817")], "--live")
check("A14 with the claim number the dx cascade resends as frequency 7", CALLS == [("dx", "817", "ICN817", False)], CALLS)
charge("70118", "118", "818", dos=D(100), billdate=D(90), insbal=20.0, pays=[{"date": D(60), "amt": 50.0, "reasons": [("CO45", 30.0), ("PR2", 20.0)]}]); CALLS.clear()      # Medicare paid 60 days ago, nothing billed since
PLANS["118"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
out = run([qrow("818", "118", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20")], "--live")
check("A15 the secondary: the visit order gains its sequence (move_to_ins, no rebill), then ONE frequency-1 rebill to it",
      CALLS == [("move", "70118", "1,2", False, False), ("freq1", "818", "2")], CALLS)
charge("70119", "119", "819", cpt="99487", dos=RD, billdate=D(35)); charge("70120", "119", "819", cpt="99489", dos=RD, billdate=D(35))
out = run([qrow("819", "119", "FIX-REDATE-1004", dos=RD)])
check("A16 CO-151 on CCM (dry): ONE new visit on the month's last day with both lines, the old lines voided",
      "DRY would re-enter 2 line(s) on %s" % wq.last_day_of_month(datetime.date.fromisoformat(RD)).strftime("%m/%d/%Y") in "\n".join(out), out)
charge("70131", "131", "831", dos=D(100), billdate=D(90))
os.makedirs("board/items", exist_ok=True); json.dump({"id": "other-131", "amdid": "131", "patient": "chart 131 twin", "dob": "", "status": "done"}, open("board/items/other-131.json", "w"))
out = run([qrow("831", "131", "OWNER-APPEAL", dos=D(100), codes=["CO50"], kind="appeal: CO-50")], "--live", "--board-file", "outbox/board_updates_t.json", "--items-dir", "board")
bf = json.load(open("outbox/board_updates_t.json")); ops = [o for o in bf["ops"] if o["id"] == "denial-131-831"]
check("A17 William's turn: ONE card per visit in the run's board file (status william, twinned by chart, no `updated`), and the APPEAL line",
      len(ops) == 1 and ops[0]["set"]["status"] == "william" and ops[0]["set"].get("twins") == ["other-131"] and "updated" not in json.dumps(bf) and "APPEAL v831" in "\n".join(out), (ops, out[-3:]))
out = run([qrow("831", "131", "OWNER-APPEAL", dos=D(100), codes=["CO50"])], "--live", "--board-file", "outbox/board_updates_t2.json", "--items-dir", "board")
check("A18 the card is not made twice", not os.path.exists("outbox/board_updates_t2.json") and "already on William's turn" in "\n".join(out))
# 12/10/2026 (the review of appeal faxing): the card sends William to the fax button only once faxing works (appeal_fax.py's first sign-in
# writes 'faxing_since' into the numbers file on main); until then it keeps the old words
need0 = ops[0]["set"].get("need") or ""
charge("70133", "133", "833", dos=D(100), billdate=D(90))
os.makedirs("repo19/practices/ehpa/registers", exist_ok=True)
json.dump({"faxing_since": "2026-12-11T09:00:00Z", "payers": {}}, open("repo19/practices/ehpa/registers/appeal_fax_numbers.json", "w"))
out = run([qrow("833", "133", "OWNER-APPEAL", dos=D(100), codes=["CO50"])], "--live", "--board-file", "outbox/board_updates_t3.json", "--items-dir", "board", "--repo", "repo19")
need1 = ([o for o in json.load(open("outbox/board_updates_t3.json"))["ops"] if o["id"] == "denial-133-833"] or [{"set": {}}])[0]["set"].get("need") or ""
check("A19 the appeal card keeps 'send it yourself, then say sent' until faxing works; then it names the signed file and the fax button",
      "send it by portal or fax, then say 'sent'" in need0 and "Fax the signed appeal" not in need0
      and "appeal_833_FLO02_signed.pdf" in need1 and "'Fax the signed appeal'" in need1 and "say 'sent' on this card" in need1, (need0, need1))

# ------------------------------------------------------------------ W. the write-off guard, WOINSBANK
def refused(*a, **k):
    try: act.guard_writeoff(*a, **k); return False
    except act.Refused: return True
check("W1 a code the rulebook does not name is refused (WOBAD, WOCOUR)", refused("WOBAD", "WO-OLD-1102", "FLO02") and refused("WOCOUR", "WO-OLD-1102", "FLO02"))
check("W2 no rule id, no write-off", refused("WOINS", None, "FLO02") and refused("WOINS", "COB-WRONG-PAYER", "FLO02"))
check("W3 FLO99 is never written off", refused("WOINS", "WO-OLD-1102", "FLO99"))
check("W4 WOINSBANK only with a Treasury match, and a paid-not-posted claim only WOINSBANK", refused("WOINSBANK", "WO-PAID-NOT-POSTED-1102", "BCBS") and refused("WOINS", "WO-PAID-NOT-POSTED-1102", "BCBS", treasury_ok=True)
      and not refused("WOINSBANK", "WO-PAID-NOT-POSTED-1102", "BCBS", treasury_ok=True))
open("deposits_ledger.csv", "w").write("date,amount,descriptor,family,era_check,status\n%s,88.00,Bcbsf,BCBS,0CHK777,matched\n" % D(18))
charge("70121", "121", "821", carrier="BCBS", insbal=88.0, dos=D(90), billdate=D(80)); charge("70122", "122", "822", carrier="BCBS", insbal=40.0, dos=D(90), billdate=D(80))
POSTS.clear()
out = run([qrow("821", "121", "WO-PAID-NOT-POSTED-1102", payer="BCBS", code="WOINSBANK", checks=["CHK777"], paid_on=D(20)),
           qrow("822", "122", "WO-PAID-NOT-POSTED-1102", payer="BCBS", code="WOINSBANK", checks=["CHK999"], paid_on=D(20))], "--live", "--treasury", "deposits_ledger.csv")
check("W5 the check matches a Treasury deposit -> WOINSBANK with that check number", len(POSTS) == 1 and 'code="WOINSBANK"' in POSTS[0] and 'checknumber="CHK777"' in POSTS[0] and "charge70121" in POSTS[0], POSTS)
check("W6 no match -> a LIST line, nothing written", "LIST v822" in "\n".join(out) and not any("charge70122" in p for p in POSTS))
# W8 (12/5/2026, William's answer "GV + hospice-only write-off"): the actor writes a care-management line off only on a hospice denial (CO-B9), whatever
# the plan says - a plan written before 12/5/2026 included (its CCM rows carry the codes they were planned on)
CCM_OLD = "CCM denied on a hospice patient (GV, 16) -> WONCS, no appeal (10/15 rule)"
CCM_NEW = "CCM denied on a hospice patient (CO-B9) -> WONCS, no appeal (10/4 and 10/15 rule, CO-B9 only since 12/5)"
for _n in ("8841", "8842", "8843", "8844"): charge("7" + _n, _n, _n, cpt="99487")
POSTS.clear(); CALLS.clear()
out = run([qrow("8841", "8841", "WO-CCM-HOSPICE-1015", code="WONCS", codes=["CO16"]), qrow("8842", "8842", "WO-OLD-1102", code="WONCS", aging_rule=CCM_OLD, codes=["16"]),
           qrow("8843", "8843", "WO-CCM-HOSPICE-1015", code="WONCS", codes=["COB9"]), qrow("8844", "8844", "WO-OLD-1102", code="WONCS", aging_rule=CCM_NEW, codes=["B9"])], "--live")
J8 = "\n".join(out)
check("W8 (12/5/2026) the actor writes a care-management line off only on a hospice denial (CO-B9), a plan from an older planner included: CO-16 is refused (the CCM "
      "rule, and the 11/2 rule over an ageing row written off for GV alone) with nothing posted; CO-B9 posts WONCS; other 11/2 write-offs are unchanged",
      "REFUSED v8841" in J8 and "REFUSED v8842" in J8 and J8.count("only on a hospice denial") >= 2 and len(POSTS) == 2 and all('code="WONCS"' in p for p in POSTS)
      and any("charge78843" in p for p in POSTS) and any("charge78844" in p for p in POSTS) and not any("charge78841" in p or "charge78842" in p for p in POSTS)
      and refused("WONCS", "WO-CCM-HOSPICE-1015", "FLO02", codes=[]) and not refused("WONCS", "WO-CCM-HOSPICE-1015", "FLO02", codes=["PRB9"])
      and not refused("WOINS", "WO-OLD-1102", "FLO02", aging_rule=AGING_TXT["WOINS"], codes=["CO16"]), (out, POSTS))
check("W7 Treasury ledger: check numbers compare without leading zeros or punctuation", wq.norm_check("0CHK-777") == wq.norm_check("CHK777"))

# ------------------------------------------------------------------ F. the independent review of 11/26/2026: ONE named check per finding
def lines_of(vid): return [e for e in (json.loads(l) for l in open("registers/work_queue_act_2026-11-26T0900Z.jsonl") if l.strip()) if e["visit"] == vid]
# F1 - the Treasury ledger's status column: only MATCHED counts, in every file
open("ledger_f1.csv", "w").write("date,amount,descriptor,family,era_check,status\n%s,88.00,Bcbsf,BCBS,CHK911,POSSIBLE\n%s,88.00,Bcbsf,BCBS,CHK912,PROBABLE\n" % (D(18), D(18)))
open("ledger_f1b.csv", "w").write("date,amount,descriptor,family,era_check\n%s,88.00,Bcbsf,BCBS,CHK913\n" % D(18))
for i in (1, 2, 3): charge("7910%d" % i, "910%d" % i, "910%d" % i, carrier="BCBS", insbal=88.0, dos=D(90), billdate=D(80))
POSTS.clear()
out = run([qrow("910%d" % i, "910%d" % i, "WO-PAID-NOT-POSTED-1102", payer="BCBS", code="WOINSBANK", checks=["CHK91%d" % i], paid_on=D(20)) for i in (1, 2, 3)],
          "--live", "--treasury", "ledger_f1.csv,ledger_f1b.csv")
J = "\n".join(out)
check("F1 (finding 1) WOINSBANK only on a Treasury row whose status is exactly MATCHED: POSSIBLE, PROBABLE and a row with no status -> LIST, nothing posted",
      not POSTS and all("LIST v910%d" % i in J for i in (1, 2, 3)) and wq.treasury_checks(["ledger_f1.csv", "ledger_f1b.csv"]) == {}, (POSTS, out[-1:]))
# F2 - payments by when they were POSTED (createtime), on the basis day too; the check already posted; the payer that already paid
late = {"date": D(15), "amt": 60.0, "createtime": TODAY.isoformat()}      # a remit POSTED today whose check is dated 15 days ago (before the plan's basis)
charge("79201", "9201", "9201", insbal=40.0, pays=[late])
charge("79202", "9202", "9202", insbal=40.0, dos=D(120), billdate=D(100), pays=[late])
charge("79203", "9203", "9203", carrier="BCBS", insbal=40.0, dos=D(90), billdate=D(80), pays=[{"date": D(20), "amt": 48.0, "createtime": D(12), "check": "CHK920"}])
charge("79204", "9204", "9204", insbal=40.0, dos=D(120), billdate=D(100), pays=[(D(100), 60.0)])      # the payer paid long before the plan
open("ledger_f2.csv", "w").write("date,amount,descriptor,family,era_check,status\n%s,48.00,Bcbsf,BCBS,CHK920,MATCHED\n" % D(19))
POSTS.clear(); CALLS.clear()
out = run([qrow("9201", "9201", "WO-OLD-1102", code="WOINS", basis=D(10)), qrow("9202", "9202", "RESEND-NOT-ON-FILE-1110", dos=D(120), basis=D(10)),
           qrow("9203", "9203", "WO-PAID-NOT-POSTED-1102", payer="BCBS", code="WOINSBANK", checks=["CHK920"], paid_on=D(20), dos=D(90), basis=D(10)),
           qrow("9204", "9204", "RESEND-NOT-ON-FILE-1110", dos=D(120), basis=D(10))], "--live", "--treasury", "ledger_f2.csv")
J = "\n".join(out)
check("F2 (finding 2) 'a payment since the plan' goes by when it was POSTED (posted today, check dated before the plan): WRITE_OFF and RESEND skip; a check already posted "
      "on the visit is never WOINSBANK; no resend to a payer that already paid on the visit",
      not POSTS and not [c for c in CALLS if c[0] == "freq1"] and "SKIP v9201 WO-OLD-1102: a payment came since the plan" in J and "SKIP v9202 RESEND-NOT-ON-FILE-1110: a payment came since the plan" in J
      and "SKIP v9203 WO-PAID-NOT-POSTED-1102: check CHK920 is already posted on the visit" in J and "SKIP v9204 RESEND-NOT-ON-FILE-1110: FLO02 already paid on this visit" in J, (POSTS, CALLS, out))
# F3 - the crossover: the actor reads the claim detail first; the planner sends 'billed on/after the primary paid' to claim status
def ag3(vid, sec, sent, paid):
    return {"visitid": vid, "pid": vid, "rec": "CORRECT & RESEND", "rule": "primary paid - cost-share belongs to the live secondary on the chart: move it there and bill",
            "payer": "FLO02", "dos": D(90), "bal": 40.0, "secondary": sec, "sent": sent, "paid_on": paid, "paid_by": "FLO02", "carcs": "", "cpts": "99309", "mods": ""}
q3 = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [ag3("9311", "BCBS", D(40), D(45)), ag3("9312", "AAR01", D(65), D(70)), ag3("9313", "BCBS", D(67), D(70)), ag3("9314", "TRI05", D(75), D(70))]}}, TODAY)
R3 = {r["visitid"]: (r["rule"], r.get("payer")) for r in q3["rows"]}
charge("79301", "9301", "9301", insbal=40.0, dos=D(80), billdate=D(70), pays=[(D(45), 110.0)],
       insbills=[{"carrier": "FLORIDA MEDICARE", "date": D(70)}, {"carrier": "FLORIDA BLUE", "date": D(45), "paperedi": "X", "run": "N/A"}])
CALLS.clear()
out = run([qrow("9301", "9301", "BILL-SECONDARY-1015", dos=D(80), secondary="BCBS", amount=40.0)], "--live")
check("F3 (finding 3) a secondary that already holds the claim (an X-marked crossover bill) is never moved or rebilled; the planner never bills a secondary again when the claim "
      "was billed on/after the primary's payment: its answer is awaited 61 days, then the Sunday claim status asks the secondary itself where it can be asked "
      "(William 12/5/2026, answer 3 - Florida Blue here), else William's card (AARP) - never a second claim",
      not CALLS and "SKIP v9301 BILL-SECONDARY-1015: the secondary already holds the claim" in "\n".join(out)
      and R3 == {"9311": ("WAIT-CROSSOVER-0921", "BCBS"), "9312": ("OWNER-CROSSOVER-SILENT-0921", "AAR01"), "9313": ("STATUS-SECONDARY-1205", "BCBS"), "9314": ("BILL-SECONDARY-1015", "FLO02")},
      (CALLS, out, R3))
# F4 - FLO99 on any line; every write-off line guarded before the first post; a post that breaks off is still recorded
charge("79401", "9401", "9401", insbal=70.0); charge("79402", "9401", "9401", carrier="FLO99", insbal=30.0)
charge("79403", "9403", "9403", insbal=70.0); charge("79404", "9403", "9403", carrier="ZZZ01", insbal=30.0)      # the second line has no carrier code
charge("79405", "9405", "9405", insbal=60.0); charge("79406", "9405", "9405", insbal=40.0); RAISE.add("79406")    # the second post breaks off
POSTS.clear()
out = run([qrow("9401", "9401", "WO-OLD-1102", code="WOINS"), qrow("9403", "9403", "WO-OLD-1102", code="WOINS", payer="ZZZ01"), qrow("9405", "9405", "WO-OLD-1102", code="WOINS")], "--live")
RAISE.clear(); J = "\n".join(out); l4 = lines_of("9405")
check("F4 (finding 4) FLO99 on ANY line holds the visit; every write-off line is guarded before the first post (nothing posted when one line fails); a post that breaks "
      "off midway is still recorded (ok=False)",
      "SKIP v9401 WO-OLD-1102: FLO99 balance on a line" in J and "REFUSED v9403" in J and not any("charge79401" in p or "charge79403" in p for p in POSTS)
      and len(l4) == 1 and l4[0]["ok"] is False and "c79405 WOINS $60.00 ok" in l4[0]["result"] and any("charge79405" in p for p in POSTS), (out, l4))
# F5 - the CO-151 re-date: a partial write is recorded at once and counts as acted; failures void what was written and card William
charge("79501", "9501", "9501", cpt="99487", dos=RD, billdate=D(35)); SA["newcharges_fault"] = True; n0 = NEWV[0]
out = run([qrow("9501", "9501", "FIX-REDATE-1004", dos=RD)], "--live"); out2 = run([qrow("9501", "9501", "FIX-REDATE-1004", dos=RD)], "--live")
SA["newcharges_fault"] = False
charge("79502", "9502", "9502", cpt="99487", dos=RD, billdate=D(35)); VOID_FAIL.add("79502")
out3 = run([qrow("9502", "9502", "FIX-REDATE-1004", dos=RD)], "--live")
VOID_FAIL.clear(); l1, l2 = lines_of("9501"), lines_of("9502")
check("F5 (finding 5) the CO-151 re-date records its new visit at once (wrote) and counts it as acted - a second start makes no second new visit; a failed charge step and "
      "an old line that cannot be voided end ok=False with William's card",
      NEWV[0] - n0 == 2 and any(e.get("wrote") and e.get("new_visit") for e in l1) and "SKIP v9501" in "\n".join(out2)
      and [e["ok"] for e in l1 if e["action"] == "REDATE"] == [False, False] and any(e["action"] == "CARD" and e["rule"] == "OWNER-REDATE-1004" for e in l1)
      and [e["ok"] for e in l2 if e["action"] == "REDATE"] == [False, False] and any(e["action"] == "CARD" and e["rule"] == "OWNER-REDATE-1004" and "not voided" in e["result"] for e in l2),
      (out, out2, out3, l1, l2))
# F6 - overlapping runs: the repository's registers merged in right before the live pass; the prompts' lock
os.makedirs("repo_regs", exist_ok=True)
open("repo_regs/work_queue_act_2026-11-26T0215Z.jsonl", "w").write(json.dumps({"at": TODAY.isoformat() + "T02:20:00Z", "stamp": "2026-11-26T0215Z", "visit": "9601", "pid": "9601",
    "action": "RESEND", "rule": "RESEND-NOT-ON-FILE-1110", "dollars": 100.0, "result": "freq1 + rebill seq 1 -> 204", "ok": True, "live": True}) + "\n")
open("repo_regs/rebill_log.jsonl", "w").write(json.dumps({"at": TODAY.isoformat() + "T02:20:00Z", "visit": "9601", "charge": "79601", "seq": 1, "status": 204, "by": "freq1_visit.py"}) + "\n")
m1 = wq.merge_registers("repo_regs", "registers"); m2 = wq.merge_registers("repo_regs", "registers")
charge("79601", "9601", "9601", dos=D(120), billdate=D(100)); CALLS.clear()
out = run([qrow("9601", "9601", "RESEND-NOT-ON-FILE-1110", dos=D(120))], "--live")
prompts = [open(os.path.join(ROOT, "nightly", "live", f)).read() for f in ("billing_button.txt", "columns.txt", "cascade.txt")]
check("F6 (finding 6) overlapping runs: `work_queue.py merge` adds the repository's act-register and rebill_log lines to the workspace (once, nothing removed) so this workspace "
      "skips a visit another run rebilled; the three prompts take the Drive 'work queue RUNNING' lock and pull + merge right before the live pass",
      m1 == (2, 1, 1) and m2 == (0, 0, 0) and not [c for c in CALLS if c[0] == "freq1"] and "SKIP v9601" in "\n".join(out)
      and all("work queue RUNNING" in t and "pull --ff-only" in t and "work_queue.py merge" in t for t in prompts), (m1, m2, out))
# F7 - frequency 7 only with THAT payer's well-formed claim number
charge("79701", "9701", "9701", dos=D(100), billdate=D(90))
charge("79702", "9702", "9702", dos=D(100), billdate=D(90), pays=[{"date": D(70), "amt": 0.0, "carrier": "BCBS", "check": "B77", "icn": "BCBSICN0001"}])
CALLS.clear()
out = run([qrow("9701", "9701", "FIX-DX-0914", dos=D(100), icn="   "), qrow("9702", "9702", "FIX-DX-0914", dos=D(100))], "--live")
import freq7_visit
J = "\n".join(out)
check("F7 (finding 7) frequency 7 only with THAT payer's well-formed claim number: a blank ICN and another payer's ICN -> William's OWNER-NO-ICN card, nothing sent; "
      "freq7_visit.run refuses a blank claim number",
      not [c for c in CALLS if c[0] == "dx"] and "CARD v9701 pat9701 OWNER-NO-ICN" in J and "CARD v9702 pat9702 OWNER-NO-ICN" in J
      and freq7_visit.run("9702", "79702", "1", "   ") == "REFUSED freq7: no payer claim number", (CALLS, out))
# F8 - the step its rule names; the code its rule names
charge("79801", "9801", "9801", dos=D(120), billdate=D(100)); CALLS.clear()
bad = qrow("9801", "9801", "HOLD-AET12-0921", dos=D(120)); bad["step"] = "RESEND"      # a damaged row: the AET12 hold with a RESEND step
out = run([bad], "--live")
check("F8 (finding 8) the action is the step its RULE names (a HOLD row whose step says RESEND is refused) and each write-off code is the one its rule names "
      "(WO-CCM-MEDICAID-0911 is WONCS; WO-OLD-1102 takes the code of its aging rule)",
      not CALLS and "REFUSED v9801 HOLD-AET12-0921: step RESEND does not match its rule" in "\n".join(out)
      and refused("WOINS", "WO-CCM-MEDICAID-0911", "MCAD") and not refused("WONCS", "WO-CCM-MEDICAID-0911", "MCAD")
      and refused("WOCLTREQ", "WO-OLD-1102", "FLO02", aging_rule=AGING_TXT["WOINS"]) and not refused("WOINS", "WO-OLD-1102", "FLO02", aging_rule=AGING_TXT["WOINS"]), (CALLS, out))
# F9 - AdvancedMD's fault text stays out of the register
charge("79901", "9901", "9901"); FAULTPOST.add("79901")
out = run([qrow("9901", "9901", "WO-OLD-1102", code="WOINS")], "--live")
FAULTPOST.clear(); l9 = lines_of("9901"); lp = os.path.join("logs", "work_queue_act_2026-11-26T0900Z.log")
log9 = open(lp).read() if os.path.exists(lp) else ""
check("F9 (finding 9) AdvancedMD's fault text never reaches the register or the report line (cut at FAILED / FAULT); the whole answer is only in the workspace log",
      len(l9) == 1 and l9[0]["result"].endswith("FAILED") and not re.search(r"INVENTED|19500101", json.dumps(l9) + "\n".join(out)) and "INVENTED" in log9, (l9, out[-2:]))
# F10 - a dry start buys nothing outside: no date-of-death look-up, no eligibility
LOOK, ELIG = [], []
deceased_guard.check = lambda pid, dos, carrier=None, proc=None, allow_lookup=True: (LOOK.append(allow_lookup), (False, ""))[1]
import elig_amd
_run_plan = elig_amd.run_plan; elig_amd.run_plan = lambda pid, insid, force=False: ELIG.append(pid) or {"status": "ACTIVE"}
charge("79951", "9951", "9951", dos=D(130), billdate=D(110)); charge("79952", "9952", "9952", cpt="99487", dos=RD, billdate=D(35))
out = run([qrow("9951", "9951", "RESEND-SILENT-NOROUTE-1015", dos=D(130)), qrow("9952", "9952", "FIX-REDATE-1004", dos=RD)])      # no --live
elig_amd.run_plan = _run_plan; deceased_guard.check = lambda pid, dos, carrier=None, proc=None, allow_lookup=True: (False, "no death on record")
J = "\n".join(out)
check("F10 (finding 10) a dry start buys no date-of-death look-up (the guard is asked with allow_lookup=False and says 'date of death not checked') and asks no eligibility "
      "(RESEND-SILENT-NOROUTE prints its DRY line before the free checks)",
      LOOK and not any(LOOK) and not ELIG and "DRY free checks" in J and "DRY - date of death not checked" in J, (LOOK, ELIG, out))
# F11 - the deceased guard before any helper edits a visit it will send
deceased_guard.check = lambda pid, dos, carrier=None, proc=None, allow_lookup=True: (str(pid) == "9971", "blocked")
charge("79971", "9971", "9971", dos=D(100), billdate=D(90)); CALLS.clear()
r11 = qrow("9971", "9971", "FIX-HOSPICE-0920", dos=D(100))
out = run([r11], "--live"); out2 = run([r11], "--live")
deceased_guard.check = lambda pid, dos, carrier=None, proc=None, allow_lookup=True: (False, "no death on record")
l11 = lines_of("9971")
q11 = wq.build({"wd": {"asof": TODAY.isoformat(), "visits": [ev_wd("9971", "9971", "B9", carrier="FLO02", dos=D(100))]}, "acted": wq.last_actions(wq.act_lines(["registers"]))}, TODAY)
check("F11 (finding 11) the deceased guard is asked before any helper edits a visit it will send: a block = no edit, a HOLD-DEATH line, the visit on the date-of-death list; "
      "the next start and the planner hold it",
      not CALLS and [e["action"] for e in l11] == ["HOLD-DEATH"] and os.path.exists("outbox/work_queue_death_2026-11-26T0900Z.json")
      and "SKIP v9971 FIX-HOSPICE-0920: held" in "\n".join(out2) and [r["rule"] for r in q11["rows"]] == ["HOLD-DEATH"], (CALLS, l11, out, out2, q11["rows"]))

# ------------------------------------------------------------------ R. the recovered block
mon, sun = wq.week_of(TODAY)
lines = [{"at": (mon - datetime.timedelta(days=3)).isoformat() + "T01:00:00Z", "visit": "1", "pid": "9", "action": "RESEND", "rule": "RESEND-NOT-ON-FILE-1110", "dollars": 150.0, "ok": True, "live": True},
         {"at": mon.isoformat() + "T01:00:00Z", "visit": "2", "pid": "9", "action": "SECONDARY", "rule": "BILL-SECONDARY-1015", "dollars": 40.0, "ok": True, "live": True},
         {"at": mon.isoformat() + "T02:00:00Z", "visit": "3", "pid": "9", "action": "WRITE_OFF", "rule": "WO-OLD-1102", "dollars": 75.5, "ok": True, "live": True, "code": "WOINS"}]
worked = wq.worked_visits(lines)
pays = {"1": [((mon - datetime.timedelta(days=5)).isoformat(), 99.0), (mon.isoformat(), 120.0)], "2": [(mon.isoformat(), 30.0)], "3": [(mon.isoformat(), 10.0)]}
b = wq.recovered_block(worked, pays, lines, TODAY, {"rebills": 507, "visits": 486, "paid_visits": 10, "paid_after": 1234.5})
check("R1 recovered: insurance money posted this week AFTER the queue's action on the claims it worked (a payment before the action and a written-off claim do not count)",
      b["recovered"] == 120.0 and b["claims"] == 1, b)
check("R2 re-sent this week and written off by code", b["resent"] == 40.0 and b["written_off"] == {"WOINS": 75.5}, b)
check("R3 paid_since per worked visit and the baseline in the line", wq.paid_since(pays["1"], worked["1"]["at"]) == 120.0 and "507 rebills" in b["line"] and b["line"].startswith("Recovered this week"), b["line"])
dr = open(os.path.join(ROOT, "tools", "button", "denials_refresh.py")).read()
check("R4 denials_refresh writes paid_since and the recovered block", 'v["paid_since"]' in dr and 'out["recovered"] = _wq.recovered_block' in dr and open(os.path.join(ROOT, "scripts", "helpers", "denials_refresh.py")).read() == dr)

# ------------------------------------------------------------------ X. the prompts agree
cl = open(os.path.join(ROOT, "nightly", "live", "columns.txt")).read().splitlines()[16]
check("X1 columns.txt agrees with billing_button.txt: no freq1_visit.run after dx_primary_fix", "never follow them with freq1_visit.run" in cl and "when the denial is a primary-position diagnosis, then freq1_visit.run" not in cl, cl[:200])
for f in ("billing_button.txt", "columns.txt"):
    t = open(os.path.join(ROOT, "nightly", "live", f)).read()
    check("X2 %s runs the planner, then the actor live" % f, "python3 work_queue.py" in t and "work_queue_act.py --live" in t)
# X3 (12/10/2026; William 12/9/2026: one answer for a whole item, and the queue takes its stale cards back every evening). The evening step (c) of columns.txt
#   starts the hand-back BEFORE it builds the e-mail, inside the text a Billing Button run prints (`grep -o '(c) FACE SHEETS NEEDED.*(d) Also'`); part (5) of
#   the BOARD ACCESS RULE stands in the three prompts in the same words; step 10b of billing_button.txt, as step 5b of columns.txt prints it, names CARD-BACK.
_x3t = {f_: open(os.path.join(ROOT, "nightly", "live", f_), encoding="utf-8").read() for f_ in ("columns.txt", "billing_button.txt", "cascade.txt")}
_x3c = _x3t["columns.txt"].splitlines(); _x3s = re.search(r"\(c\) FACE SHEETS NEEDED.*\(d\) Also", _x3c[33] if len(_x3c) > 33 else ""); _x3s = _x3s.group(0) if _x3s else ""
_x3p = {f_: [l_[l_.find("(5) ONE ANSWER FOR A WHOLE ITEM"):] for l_ in t_.splitlines() if "ONE ANSWER FOR A WHOLE ITEM" in l_] for f_, t_ in _x3t.items()}
_x3b = re.search(r"10b\. WORK QUEUE.*A dry run: \(1\) and \(2\) only\.", _x3t["billing_button.txt"]); _x3b = _x3b.group(0) if _x3b else ""
check("X3 the prompts: columns.txt has 50 lines (48 plus the two of the Main Dashboard step); its line 34 starts work_queue_act.py --stale-cards before facesheets_needed.py build --repo, both between "
      "'(c) FACE SHEETS NEEDED' and '(d) Also'; part (5) ONE ANSWER FOR A WHOLE ITEM stands once in each of the three prompts and the three copies are equal; "
      "step 10b of billing_button.txt (from '10b. WORK QUEUE' to 'A dry run: (1) and (2) only.') names CARD-BACK",
      len(_x3c) == 50 and 0 <= _x3s.find("work_queue_act.py --stale-cards") < _x3s.find("facesheets_needed.py build --repo")
      and all(t_.count("ONE ANSWER FOR A WHOLE ITEM") == 1 for t_ in _x3t.values()) and all(len(p_) == 1 and p_[0].startswith("(5) ONE ANSWER FOR A WHOLE ITEM") for p_ in _x3p.values())
      and _x3p["columns.txt"] == _x3p["billing_button.txt"] == _x3p["cascade.txt"] and "CARD-BACK" in _x3b,
      (len(_x3c), len(_x3s), _x3s.find("work_queue_act.py --stale-cards"), _x3s.find("facesheets_needed.py build --repo"), {f_: [len(p_) for p_ in v_] for f_, v_ in _x3p.items()}, "CARD-BACK" in _x3b))

# ------------------------------------------------------------------ C. William 11/26/2026: at most 15 new cards a day across all runs, biggest dollars first
_cwd_c = os.getcwd(); os.chdir(tempfile.mkdtemp(dir=os.environ.get("TMPDIR") or None))      # registers of their own: the cards of the checks above do not count today
os.makedirs("registers", exist_ok=True); os.makedirs("outbox", exist_ok=True)
cap_rows = [qrow(str(9900 + i), str(9900 + i), "OWNER-NO-RULE", amount=float(100 + 10 * i)) for i in range(20)]
o1 = run(cap_rows, "--live", "--board-file", "outbox/board_cap1.json")
c1 = "\n".join(l for l in o1 if l.startswith("CARD v99"))
o2 = run(cap_rows, "--live", "--board-file", "outbox/board_cap2.json")
c2 = [l for l in o2 if l.startswith("CARD v99")]
os.chdir(_cwd_c)
check("C1 at most 15 new cards a day across all runs, the largest dollars first (William 11/26/2026); a second run the same day adds none",
      c1.count("CARD v99") == 15 and all(("CARD v%d " % (9900 + i)) in c1 for i in range(5, 20)) and not any(("CARD v%d " % (9900 + i)) in c1 for i in range(5)) and not c2,
      (c1.count("CARD v99"), len(c2), o2[-1:]))

# 11/27/2026: a secondary balance the unpaid list hid (aging_refresh's Mass Write-off source) that the secondary already holds - billed
#   on/after the primary's payment, the crossover - is HELD (no resend, no card per visit); one billed before the primary paid keeps its rule.
_x = lambda vid, sent, paid_on: dict(ag(vid, vid, "CORRECT & RESEND", "secondary unanswered > 60 days -> check status, resend as original (verify the plan first)",
                                       payer="TRI05", sent=sent, paid_by="FLO02"), paid_on=paid_on)
_xb = lambda vid, sent, paid_on: dict(_x(vid, sent, paid_on), payer="BCBS")
qx = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [_x("9601", D(80), D(80)), _x("9602", D(150), D(120)), _xb("9603", D(80), D(80))]},
               "wd": {"asof": TODAY.isoformat(), "visits": []}, "era": []}, TODAY)
Rx = {r["visitid"]: r["rule"] for r in qx["rows"]}
check("XC1 money first (William 11/27/2026): a crossover the secondary holds is never re-sent - no claim-status route (TRICARE For Life) = HOLD-CROSSOVER-1127, "
      "a route (Florida Blue) = STATUS-CROSSOVER-1127; billed before the primary paid keeps its resend rule",
      Rx.get("9601") == "HOLD-CROSSOVER-1127" and Rx.get("9603") == "STATUS-CROSSOVER-1127" and Rx.get("9602") == "RESEND-SILENT-NOROUTE-1015", Rx)

# 11/27/2026: a visit on the enrollment-hold list (Pam's Humana enrollment) is held until its date - no resend, write-off or card
qh = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [_x("9701", D(80), D(80)), _x("9702", D(80), D(80))]}, "wd": {"asof": TODAY.isoformat(), "visits": []}, "era": [],
               "enroll_hold": {"9701": TODAY + datetime.timedelta(days=90), "9702": TODAY - datetime.timedelta(days=1)}}, TODAY)
Rh = {r["visitid"]: r["rule"] for r in qh["rows"]}
check("EH1 the enrollment-hold list holds a visit until its date (HOLD-ENROLLMENT-1127); past the date the visit's own rule applies again",
      Rh.get("9701") == "HOLD-ENROLLMENT-1127" and Rh.get("9702") == "HOLD-CROSSOVER-1127", Rh)
check("EH2 enrollment_holds reads the register shape", wq.enrollment_holds(os.devnull) == {})

# ------------------------------------------------------------------ SG. 12/5/2026: never a secondary claim the payer or AdvancedMD refuses
def ag_s(vid, sec, sent, paid, dos=D(90), payer="FLO02"):
    return dict(ag3(vid, sec, sent, paid), dos=dos, payer=payer, paid_by=payer)
qs = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [
    ag_s("9801", "VACCN", D(75), D(70)), ag_s("9802", "UHCMA", D(75), D(70)), ag_s("9803", "TRI05", D(75), D(30), dos=D(600)),
    ag_s("9804", "TRI05", D(420), D(400), dos=D(430)), ag_s("9805", "BCBS", D(40), D(20)), ag_s("9806", "BCBS", D(75), D(70)),
    ag_s("9807", "TRI05", D(75), D(70)), ag_s("9808", "VACCN", D(75), D(70), payer="UNI20")]}}, TODAY)
RS = {r["visitid"]: r for r in qs["rows"]}
check("SG1 the planner: VA or UHC Dual Complete behind Medicare -> the insurance look-up first (LOOKUP-SEC-VA-MA-1205, William 12/5/2026, answer 4); a primary payment over 12 months old -> "
      "HOLD-SEC-WINDOW-1205, but one dated 13+ months after the DOS (a re-posted remit) is billed (12/5 sweep: Humana paid such claims); Florida Blue behind Medicare "
      "waits for the crossover (61 days from Medicare's payment, then the Sunday claim status asks Florida Blue itself - never a direct claim); a Medigap without such a rule, and VA behind a plan that "
      "is not Medicare, are still billed",
      {k: (v["rule"], v.get("payer")) for k, v in RS.items()} == {
          "9801": ("LOOKUP-SEC-VA-MA-1205", "FLO02"), "9802": ("LOOKUP-SEC-VA-MA-1205", "FLO02"), "9803": ("BILL-SECONDARY-1015", "FLO02"), "9804": ("HOLD-SEC-WINDOW-1205", "FLO02"),
          "9805": ("WAIT-CROSSOVER-0921", "BCBS"), "9806": ("STATUS-SECONDARY-1205", "BCBS"), "9807": ("BILL-SECONDARY-1015", "FLO02"), "9808": ("BILL-SECONDARY-1015", "UNI20")}
      and "over 12 months" in RS["9804"].get("why", "") and "crossover" in RS["9805"].get("why", ""),
      {k: (v["rule"], v.get("payer"), v.get("why")) for k, v in RS.items()})
GOOD = {"date": D(60), "amt": 50.0, "reasons": [("CO45", 30.0), ("PR2", 20.0)]}      # Medicare: paid 50 + CO45 30 + PR2 20 = the fee 100; the cost-share is 20
def sec_case(vid, sec, carn, pays=(GOOD,), insbal=20.0, dos=D(100), billdate=D(90), begin="", end=""):
    charge("7" + vid, vid, vid, dos=dos, billdate=billdate, insbal=insbal, pays=list(pays))
    PLANS[vid] = [("car1", "1", "", ""), (carn, "2", begin, end)]
    return qrow(vid, vid, "BILL-SECONDARY-1015", dos=dos, secondary=sec)
rows_s = [sec_case("9821", "UNI20", "car4", begin=D(50)), sec_case("9822", "VACCN", "car5"), sec_case("9823", "UHCMA", "car6"),
          sec_case("9824", "UNI20", "car4", pays=(GOOD, {"date": D(30), "amt": 0.0, "carrier": "UNI20", "reasons": [("PR27", 100.0)]})),
          sec_case("9825", "UNI20", "car4", pays=({"date": D(100), "amt": 50.0, "reasons": [("CO45", 30.0), ("PR2", 20.0)]},), dos=D(600), billdate=D(590)),
          sec_case("9826", "UNI20", "car4", pays=({"date": D(400), "amt": 50.0, "reasons": [("CO45", 30.0), ("PR2", 20.0)]},), dos=D(430), billdate=D(425)),
          sec_case("9827", "UNI20", "car4", pays=({"date": D(60), "amt": 50.0},)), sec_case("9828", "UNI20", "car4", insbal=50.0), sec_case("9829", "BCBS", "car2")]
CALLS.clear()
out = run(rows_s, "--live"); J = "\n".join(out)
want = {"9822": "VA is never a secondary to Medicare", "9823": "Medicare Advantage plan behind Original Medicare",
        "9826": "over 12 months old", "9827": "reason codes missing or not balancing",
        "9828": "the contractual write-off is missing", "9829": "Florida Blue takes Medicare's crossover"}
miss = [v for v, w in want.items() if not any(l.startswith("SKIP v%s BILL-SECONDARY-1015:" % v) and w in l for l in out)]
miss += [v for v, w in {"9821": "its plan is not in force on the DOS", "9824": "no coverage with it on this date (PR27"}.items()
         if not any(l.startswith("CASCADE v%s pat%s LOOKUP-DEAD-SECONDARY-1205 " % (v, v)) and w in l for l in out)]
check("SG2 the actor: no move and no rebill when the secondary's plan does not cover the DOS (start date), VA or an Advantage plan sits behind Medicare, the secondary "
      "already answered $0, the primary's payment is over 12 months old, a posting's reason codes do not balance (AdvancedMD refuses the claim), the balance "
      "is more than the primary's PR cost-share (an inflated line), or the secondary is Florida Blue behind Medicare (the crossover); a primary payment dated long "
      "after the DOS (a re-posted remit, 12/5 sweep) is billed; (12/5/2026, William's rule 3) the plan not in force and the PR-27 answer go to the insurance "
      "look-up - the PR-27 plan end-dated the day before its first no-coverage DOS",
      CALLS == [("enddate", "9824", "ins2", mdy(D(101))), ("move", "79825", "1,2", False, False), ("freq1", "9825", "2")] and not miss, (CALLS, miss, out))
DEDUCT = {"date": D(60), "amt": 0.0, "reasons": [("CO45", 30.0), ("PR1", 70.0)]}      # Medicare: $0 paid, the whole allowed 70 to the deductible
rows_d = [sec_case("9861", "UNI20", "car4", pays=(DEDUCT,), insbal=70.0), sec_case("9862", "BCBS", "car2", pays=(DEDUCT,), insbal=70.0),
          sec_case("9863", "UNI20", "car4", pays=({"date": D(60), "amt": 0.0, "reasons": [("CO50", 100.0)]},), insbal=100.0)]
CALLS.clear()
out = run(rows_d, "--live"); J = "\n".join(out)
check("SG3 a $0 Medicare answer is an answer: all to the deductible (PR-1) -> the Medigap is billed (its share is the PR line, not an 'inflated line'); Florida Blue "
      "behind it still waits for the crossover; a $0 denial with no patient share (CO only) -> no secondary claim",
      CALLS == [("move", "79861", "1,2", False, False), ("freq1", "9861", "2")]
      and any(l.startswith("SKIP v9862 BILL-SECONDARY-1015:") and "Florida Blue takes Medicare's crossover" in l for l in out)
      and any(l.startswith("SKIP v9863 BILL-SECONDARY-1015:") and "paid nothing and left no patient share" in l for l in out), (CALLS, out))
# RS - a $0 answer of the payer after the last bill is an answer, not silence; one before the last bill does not stop the resend
charge("79831", "9831", "9831", dos=D(130), billdate=D(100), pays=[{"date": D(50), "amt": 0.0, "reasons": [("PR1", 100.0)]}])
charge("79832", "9832", "9832", dos=D(130), billdate=D(40), pays=[{"date": D(60), "amt": 0.0, "reasons": [("CO16", 100.0)]}])
CALLS.clear()
out = run([qrow("9831", "9831", "RESEND-NOT-ON-FILE-1110", dos=D(130)), qrow("9832", "9832", "RESEND-NOT-ON-FILE-1110", dos=D(130))], "--live"); J = "\n".join(out)
check("RS1 a resend never goes when the payer posted a $0 answer after the last bill (a PR-1 deductible is an answer); an answer before the last bill does not stop it",
      "SKIP v9831 RESEND-NOT-ON-FILE-1110: FLO02 answered $0 after the last bill" in J and CALLS == [("freq1", "9832", "1")], (CALLS, out))
# RS2 - 12/5/2026 (the second review): an old remit - its check dated before the rebill - posted after it is no answer to the rebill (the ageing
#   engine dates a denial by the check); a $0 posting with no reasons (a zero post, a write-off line) is no answer either
charge("79833", "9833", "9833", dos=D(130), billdate=D(40), pays=[{"date": D(60), "createtime": D(20), "amt": 0.0, "reasons": [("CO16", 100.0)]}])
charge("79834", "9834", "9834", dos=D(130), billdate=D(40), pays=[{"date": D(20), "amt": 0.0, "reasons": []}])
CALLS.clear()
out = run([qrow("9833", "9833", "RESEND-NOT-ON-FILE-1110", dos=D(130)), qrow("9834", "9834", "RESEND-NOT-ON-FILE-1110", dos=D(130))], "--live"); J = "\n".join(out)
check("RS2 a remit dated before the last bill but posted after it, and a code-less $0 posting, do not stop the resend (the planner reads silence for both)",
      CALLS == [("freq1", "9833", "1"), ("freq1", "9834", "1")], (CALLS, out))
# SG4 - the cost-share charge by charge: Medicare paid one line and put the other wholly to the deductible - the Medigap is billed, not held as inflated
charge("79891", "9891", "9891", dos=D(100), billdate=D(90), insbal=20.0, pays=[GOOD])
charge("79892", "9891", "9891", dos=D(100), billdate=D(90), insbal=70.0, pays=[DEDUCT])
PLANS["9891"] = [("car1", "1", "", ""), ("car4", "2", "", "")]; CALLS.clear()
out = run([qrow("9891", "9891", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20")], "--live"); J = "\n".join(out)
check("SG4 a two-line visit - one line paid with a PR-2 coinsurance, the other all to the PR-1 deductible - owes both PR lines: the Medigap gets ONE claim",
      CALLS == [("move", "79891", "1,2", False, False), ("freq1", "9891", "2")], (CALLS, out))
# HS - a hospice GV re-send goes to Original Medicare only; a hospice denial from another plan goes to the insurance look-up
charge("79841", "9841", "9841", carrier="HUM01", dos=D(100), billdate=D(90)); CALLS.clear()
out = run([qrow("9841", "9841", "FIX-HOSPICE-0920", payer="HUM01", dos=D(100))], "--live"); J = "\n".join(out)
check("HS1 a hospice denial from a plan that is not Original Medicare is listed for the RULE C look-up - no GV re-send to it", not CALLS and "CASCADE v9841" in J and "not Original Medicare" in J, (CALLS, out))
charge("79842", "9842", "9842", carrier="UHCMA", dos=D(100), billdate=D(90)); PLANS["9842"] = [("car6", "1", "", ""), ("car1", "2", "", "")]; CALLS.clear()
out = run([qrow("9842", "9842", "FIX-HOSPICE-0920", payer="", dos=D(100))], "--live"); J = "\n".join(out)
check("HS2 (12/5/2026) a hospice row with no payer is judged by the carrier the visit is billed to: an Advantage plan -> the look-up, never a GV re-send to the first plan of the order",
      not CALLS and "CASCADE v9842" in J and "hospice denial from UHCMA" in J, (CALLS, out))
CALLS.clear()
out = run([qrow("9842", "9842", "FIX-HOSPICE-0920", payer="", dos=D(100))], "--live", "--reroute", "9842=2,1"); J = "\n".join(out)
check("HS3 --reroute finds a hospice row the actor lists for the look-up (its step stays HOSPICE_GV in the plan): ONE re-route with the given order",
      CALLS == [("reroute", "9842", "2,1", False)], (CALLS, out))
charge("79843", "9843", "9843", carrier="UNI20", dos=D(130), billdate=D(100)); CALLS.clear()
out = run([qrow("9843", "9843", "RESEND-SILENT-NOROUTE-1015", payer="UNI20", dos=D(130))], "--live", "--reroute", "9843=2,1"); J = "\n".join(out)
check("HS4 --reroute finds a resend the actor listed for the look-up (its plan read INACTIVE): ONE re-route with the given order, no resend",
      CALLS == [("reroute", "9843", "2,1", False)], (CALLS, out))
# HS5 - 12/5/2026: a hospice denial of a visit whose billable lines already went out with GV (the charge import puts GV on a hospice chart's visit lines at
#   entry since 12/5/2026, never on its reporting lines) is never sent again unchanged: William's card OWNER-HOSPICE-GV-1205, ONE card (a second start
#   makes none); a visit that went out without GV still gets GV and ONE frequency-1 rebill. The real working_denials_act.act, the save a stand-in
charge("79981", "9981", "9981", dos=D(100), billdate=D(90)); CH["79981"]["mods"] = "mcode713"
charge("79982", "9981", "9981", cpt="1123F", dos=D(100), billdate=D(90), insbal=0.0)
charge("79983", "9983", "9983", dos=D(100), billdate=D(90)); charge("79984", "9983", "9983", cpt="1123F", dos=D(100), billdate=D(90), insbal=0.0)
def _hs5_save(cid, insorder=None, dry=False, expect=None, **kw):      # the save lands the modifier on every live charge of the visit
    for c_ in CH.values():
        if c_["vid"] == CH[str(cid)]["vid"]: c_["mods"] = kw["add_mod"]
    return "saved"
_hs5 = (working_denials_act.act, working_denials_act.save_visit); working_denials_act.act = _WDA_ACT; working_denials_act.save_visit = _hs5_save; CALLS.clear()
out = run([qrow("9981", "9981", "FIX-HOSPICE-0920", dos=D(100)), qrow("9983", "9983", "FIX-HOSPICE-0920", dos=D(100))], "--live", "--board-file", "outbox/board_hs5.json", "--items-dir", "board")
out2 = run([qrow("9981", "9981", "FIX-HOSPICE-0920", dos=D(100))], "--live", "--board-file", "outbox/board_hs5b.json", "--items-dir", "board")
working_denials_act.act, working_denials_act.save_visit = _hs5; J = "\n".join(out)
ops5 = [o for o in json.load(open("outbox/board_hs5.json"))["ops"] if o["id"] in ("denial-9981-9981", "denial-9983-9983")] if os.path.exists("outbox/board_hs5.json") else []
check("HS5 (12/5/2026) a hospice denial of a visit that already went out with GV on its billable lines (not on its 1123F line) is William's card "
      "OWNER-HOSPICE-GV-1205 - nothing sent, ONE card, none on a second start; a visit without GV gets GV and ONE frequency-1 rebill",
      CALLS == [("freq1", "9983", "1")] and "CARD v9981" in J and "OWNER-HOSPICE-GV-1205" in J and "CARD v9983" not in J
      and [o["id"] for o in ops5] == ["denial-9981-9981"] and "already on William's turn" in "\n".join(out2) and not os.path.exists("outbox/board_hs5b.json"), (CALLS, out, out2))
# RV - 12/5/2026 (the second review): a resend to a SECONDARY meets the secondary guard - no direct claim to Florida Blue, VA or an Advantage plan
#   behind Original Medicare, whether Medicare paid money or put the line to the deductible; a Medigap behind Medicare is still re-sent, and a
#   wrong plan's $0 denial (CO only) does not make the re-routed plan a secondary
MPAID = dict(GOOD, carrier="FLO02"); MDED = dict(DEDUCT, carrier="FLO02")
def rv(vid, code, carn, pays=(MPAID,), insbal=20.0, rule="RESEND-NOT-ON-FILE-1110", plans=None):
    charge("7" + vid, vid, vid, carrier=code, dos=D(100), billdate=D(90), insbal=insbal, pays=list(pays))
    PLANS[vid] = plans or [("car1", "1", "", ""), (carn, "2", "", "")]
    return qrow(vid, vid, rule, payer=code, dos=D(100))
rows_v = [rv("9871", "BCBS", "car2"), rv("9872", "VACCN", "car5", rule="RESEND-SILENT-NOROUTE-1015"), rv("9873", "UHCMA", "car6"),
          rv("9874", "BCBS", "car2", pays=(MDED,), insbal=70.0), rv("9875", "TRI05", "car7"),
          rv("9876", "UNI20", "car4", pays=({"date": D(60), "amt": 0.0, "carrier": "BCBS", "reasons": [("CO109", 100.0)]},), insbal=100.0,
             plans=[("car4", "1", "", ""), ("car2", "2", "", "")])]
CALLS.clear()
out = run(rows_v, "--live"); J = "\n".join(out)
want = {"9871": "Florida Blue takes Medicare's crossover", "9872": "VA is never a secondary to Medicare", "9873": "Medicare Advantage plan behind Original Medicare",
        "9874": "Florida Blue takes Medicare's crossover"}
miss = [v for v, w in want.items() if not any(l.startswith("SKIP v%s RESEND-" % v) and "a secondary on this visit, would not stand" in l and w in l for l in out)]
check("RV1 a resend to a secondary behind Original Medicare that a payer refuses never goes (Florida Blue - also behind a deductible-only answer -, VA, an Advantage "
      "plan); a Medigap behind Medicare is re-sent to its own sequence; a plan re-routed after a wrong plan's CO-only $0 denial is re-sent as the primary",
      not miss and CALLS == [("freq1", "9875", "2"), ("freq1", "9876", "1")], (miss, CALLS, out))
# RP - the planner: a RESEND whose payer is the secondary meets the holds of BILL-SECONDARY ('not found', or silent past 61 days)
_rp = lambda vid, payer, sent=D(150), paid=D(120), dos=D(160): dict(ag(vid, vid, "CORRECT & RESEND", "secondary unanswered > 60 days -> check status, resend as original (verify the plan first)",
                                                                       payer=payer, sent=sent, paid_by="FLO02", dos=dos), paid_on=paid)
_nf = lambda vid, payer: ("%s|%s" % (vid, payer), {"vid": vid, "pid": vid, "payer": payer, "answer": "not found", "final": False, "sent": D(150), "dos": D(160)})
qv = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [_rp("9881", "BCBS"), _rp("9882", "UHCMA"), _rp("9883", "HUMMA1"), _rp("9884", "VET01"), _rp("9885", "VACCN"),
                                                             _rp("9886", "HUM01"), _rp("9887", "TRI05", sent=D(420), paid=D(400), dos=D(430)), _rp("9888", "TRI05"),
                                                             _rp("9889", "UHCMA", paid=D(120)), dict(_rp("9890", "VACCN"), paid_by="GEO04")]},
               "ledger": dict([_nf("9881", "BCBS"), _nf("9882", "UHCMA"), _nf("9883", "HUMMA1"), _nf("9884", "VET01"), _nf("9886", "HUM01")])}, TODAY)
RV = {r["visitid"]: (r["rule"], r.get("was", "")) for r in qv["rows"]}
check("RP1 the planner: 'not found' or a long silence does not make a direct claim to Florida Blue (the crossover card), an Advantage plan (UHC Dual Complete, Humana "
      "Gold Plus) or VA (VET01, VACCN - also behind Georgia Medicare) behind Original Medicare stand - VA / an Advantage plan goes to the insurance look-up (William "
      "12/5/2026, answer 4) -, nor one past the secondary's window; a Medigap is still re-sent",
      RV == {"9881": ("OWNER-CROSSOVER-SILENT-0921", ""), "9882": ("LOOKUP-SEC-VA-MA-1205", "RESEND-NOT-ON-FILE-1110"), "9883": ("LOOKUP-SEC-VA-MA-1205", "RESEND-NOT-ON-FILE-1110"),
             "9884": ("LOOKUP-SEC-VA-MA-1205", "RESEND-NOT-ON-FILE-1110"), "9885": ("LOOKUP-SEC-VA-MA-1205", "RESEND-SILENT-NOROUTE-1015"), "9886": ("RESEND-NOT-ON-FILE-1110", ""),
             "9887": ("HOLD-SEC-WINDOW-1205", "RESEND-SILENT-NOROUTE-1015"), "9888": ("RESEND-SILENT-NOROUTE-1015", ""),
             "9889": ("STATUS-BY-NEED-1110", ""), "9890": ("LOOKUP-SEC-VA-MA-1205", "RESEND-SILENT-NOROUTE-1015")}, RV)
# ------------------------------------------------------------------ SW. 12/5/2026: the secondary sweep (what the old sends showed)
# AG - the ageing engine (both copies, loaded offline from sandbox copies): a $0 answer that puts the line to the deductible WITH its contractual
#   line (PR-1 + CO-45) settles the primary like a PR-only $0 - it fell to 'sent > 120, no adjudication' and the queue re-sent it to Medicare
import importlib.util as _iu
_agd = tempfile.mkdtemp(prefix="wq_ag_", dir=TMP)
def _ag_case(reasons, plans=("FLO02", "AET12"), amount="0.00"):
    r_ = {"carriercode": "FLO02", "insbalance": "70.00", "dateofservice": D(200), "visitid": "990001", "patientid": "9901", "totalvisitamount": "100.00"}
    ch_ = [{"visit": "990001", "void": "0", "proccode": "99309", "modcodes": "", "billdate": mdy(D(190)),
            "payments": [{"void": "0", "amount": amount, "carrier": "FLO02", "date": mdy(D(150)), "reasons": list(reasons)}]}]
    return r_, ch_, [{"code": c, "seq": str(i + 1), "begin": None, "end": None} for i, c in enumerate(plans)]
_agres = {}
for _agp in (os.path.join(ROOT, "tools", "button", "aging_refresh.py"), os.path.join(ROOT, "scripts", "helpers", "aging_refresh.py")):
    _src = open(_agp).read().replace("/home/claude/unbilled", _agd).replace("/home/claude/practices", os.path.join(_agd, "practices"))
    _cp = os.path.join(_agd, "ag_%d.py" % len(_agres)); open(_cp, "w").write(_src)
    _old_mods = {k_: sys.modules.get(k_) for k_ in ("amd", "txh", "era_post", "requests")}; _argv0 = sys.argv
    try:
        for k_ in _old_mods: sys.modules[k_] = types.ModuleType(k_)      # never used offline
        sys.argv = ["aging_refresh.py", "--offline", "none.json", "x", "--today", TODAY.isoformat()]
        _sp = _iu.spec_from_file_location("wq_ag_%d" % len(_agres), _cp); _ag = _iu.module_from_spec(_sp); _sp.loader.exec_module(_ag)
    finally:
        sys.argv = _argv0
        for k_, v_ in _old_mods.items():
            if v_ is None: sys.modules.pop(k_, None)
            else: sys.modules[k_] = v_
    _agres[os.path.relpath(_agp, ROOT)] = [_ag.decide(*_ag_case(rs, **kw), None) for rs, kw in (
        ([("PR1", "70.00"), ("CO45", "30.00")], {}),                          # a: the deductible remit, a Medigap on the chart
        ([("PR1", "70.00"), ("CO45", "30.00")], {"plans": ("FLO02",)}),      # b: the same, no secondary
        ([("CO50", "100.00")], {}),                                           # c: a non-covered denial
        ([("PR1", "70.00"), ("CO45", "20.00"), ("CO97", "10.00")], {}),      # d: a deductible line beside a bundling denial
        ([("CO45", "100.00")], {}))]                                          # e: contractual only (no patient share)
for _rel, (a_, b_, c_, d_, e_) in _agres.items():
    check("AG1 %s: a $0 'PR-1 + CO-45' answer settles the primary - the cost-share goes to the chart's secondary (or the write-off when there is none), dated by the "
          "answer; a CO-50 $0 stays a denial, a deductible line beside a CO-97 stays the CO-97 denial, a contractual-only $0 is not settled" % _rel,
          a_["rule"].startswith("primary paid - cost-share belongs to the live secondary") and a_["secondary"] == "AET12" and abs(a_["pr"] - 70.0) < 0.01 and a_["denied"] == D(150)
          and b_["rule"].startswith("primary paid, no secondary on the chart") and c_["carcs"] == "50" and not c_["rule"].startswith("primary paid")
          and d_["carcs"] == "97" and d_["rule"].startswith("bundled") and not e_["rule"].startswith("primary paid") and e_["carcs"] == "",
          [(x["rule"][:60], x["carcs"], x["pr"], x["secondary"]) for x in (a_, b_, c_, d_, e_)])
# RS3 - the actor: a payer that ADJUDICATED the visit with a $0 cost-share answer (PR-1/2/3) gets no resend, even when the visit was billed again
#   after that answer (the 10 Medicare resends behind 5/28/2026 deductible answers); a $0 PR-27 before the last bill is no such answer
charge("79835", "9835", "9835", dos=D(130), billdate=D(40), pays=[{"date": D(110), "amt": 0.0, "reasons": [("CO45", 30.0), ("PR1", 70.0)]}])
charge("79836", "9836", "9836", dos=D(130), billdate=D(40), pays=[{"date": D(110), "amt": 0.0, "reasons": [("PR27", 100.0)]}])
CALLS.clear()
out = run([qrow("9835", "9835", "RESEND-NOT-ON-FILE-1110", dos=D(130)), qrow("9836", "9836", "RESEND-NOT-ON-FILE-1110", dos=D(130))], "--live"); J = "\n".join(out)
check("RS3 no resend to a payer whose $0 answer put the line to the deductible (PR-1 + CO-45), even dated before the last bill - the claim is on file and decided; "
      "a $0 PR-27 before the last bill does not stop the resend",
      "SKIP v9835 RESEND-NOT-ON-FILE-1110: FLO02 adjudicated the visit with a $0 cost-share answer" in J and CALLS == [("freq1", "9836", "1")], (CALLS, out))
# SG5 - the actor: the secondary's own $0 posted BEFORE the primary's latest posting (billed early: a CO-185 when it was billed as the primary)
#   does not stop the secondary claim - Humana paid 9 such claims on one chart; a $0 the secondary posted after the primary's remit still does
OLDSEC = {"date": D(120), "amt": 0.0, "carrier": "UNI20", "reasons": [("CO185", 100.0)]}
NEWSEC = {"date": D(30), "amt": 0.0, "carrier": "UNI20", "reasons": [("CO185", 100.0)]}
rows_5 = [sec_case("9896", "UNI20", "car4", pays=(OLDSEC, GOOD)), sec_case("9897", "UNI20", "car4", pays=(GOOD, NEWSEC))]
CALLS.clear()
out = run(rows_5, "--live"); J = "\n".join(out)
check("SG5 a secondary's $0 answer older than the primary's remit is no answer to the secondary claim (it is billed: ONE move + ONE claim); a $0 posted after "
      "the primary's remit still decides (no claim)",
      CALLS == [("move", "79896", "1,2", False, False), ("freq1", "9896", "2")]
      and any(l.startswith("SKIP v9897 BILL-SECONDARY-1015:") and "already answered $0" in l for l in out), (CALLS, out))
# SG6 - the actor: a COVERAGE answer from the secondary (PR-27 'coverage terminated') stops the claim even when it came BEFORE the primary's
#   remit (chart 44997, 12/5/2026: UNI20 said PR-27 on 9/4, Medicare paid 9/9), and even when the visit was billed again after it (a resend to
#   Medicare); a non-coverage $0 of that age (CO-185, SG5) does not
OLD27 = {"date": D(120), "amt": 0.0, "carrier": "UNI20", "reasons": [("PR27", 100.0)]}
OLD185 = {"date": D(120), "amt": 0.0, "carrier": "UNI20", "reasons": [("CO185", 100.0)]}
rows_6 = [sec_case("9898", "UNI20", "car4", pays=(OLD27, GOOD), billdate=D(130)), sec_case("9899", "UNI20", "car4", pays=(OLD27, GOOD), billdate=D(100)),
          sec_case("9895", "UNI20", "car4", pays=(OLD185, GOOD), billdate=D(100))]
CALLS.clear()
out = run(rows_6, "--live"); J = "\n".join(out)
check("SG6 a secondary's PR-27 answer older than the primary's remit still stops the secondary claim (the member had no coverage with it on the DOS), also when "
      "the visit was billed again after that answer - the plan is end-dated and the visit goes to the look-up (rule 3); an old CO-185 of the same date does not (ONE move + ONE claim)",
      CALLS == [("enddate", "9898", "ins2", mdy(D(101))), ("enddate", "9899", "ins2", mdy(D(101))), ("move", "79895", "1,2", False, False), ("freq1", "9895", "2")]
      and all(any(l.startswith("CASCADE v%s pat%s LOOKUP-DEAD-SECONDARY-1205 " % (x, x)) and "no coverage with it on this date (PR27" in l for l in out) for x in ("9898", "9899")),
      (CALLS, [l[:160] for l in out if "v989" in l]))
# SG7 - the actor: the secondary's coverage answer on ANOTHER visit of the chart - PR-27 / PR-200 for an earlier DOS (coverage ended), PR-26
#   for a later one (not begun) - stops the claim, unless the plan paid a line dated past that answer's DOS (coverage resumed)
def sec_on(vid, pid, dos, pays=(GOOD,)):
    charge("7" + vid, pid, vid, dos=dos, billdate=D(90), insbal=20.0, pays=list(pays))
    PLANS[pid] = [("car1", "1", "", ""), ("car4", "2", "", "")]
    return qrow(vid, pid, "BILL-SECONDARY-1015", dos=dos, secondary="UNI20")
def other(vid, pid, dos, reasons, amt=0.0):
    charge("7" + vid, pid, vid, dos=dos, billdate=D(290), insbal=0.0, pays=[{"date": D(150), "amt": amt, "carrier": "UNI20", "reasons": list(reasons)}])
other("9901", "9900", D(300), [("PR27", 100.0)]);  rows_7 = [sec_on("9902", "9900", D(200))]                 # ended before this DOS -> held
other("9904", "9903", D(100), [("PR27", 100.0)]);  rows_7 += [sec_on("9905", "9903", D(200))]                # ended AFTER this DOS -> billed
other("9907", "9906", D(300), [("PR200", 100.0)]); other("9908", "9906", D(250), [("CO45", 30.0)], amt=70.0)
rows_7 += [sec_on("9909", "9906", D(200))]                                                                       # lapse, then paid since -> billed
other("9911", "9910", D(100), [("PR26", 100.0)]);  rows_7 += [sec_on("9912", "9910", D(200))]                # not begun by a later DOS -> held
CALLS.clear()
out = run(rows_7, "--live"); J = "\n".join(out)
check("SG7 the secondary's coverage answer on another visit of the chart stops the claim - coverage ended (PR-27) on an earlier DOS, or not begun (PR-26) on a "
      "later one; an ending dated after this DOS, or a lapse (PR-200) the plan has paid past, does not",
      CALLS == [("enddate", "9900", "ins2", mdy(D(301))), ("move", "79905", "1,2", False, False), ("freq1", "9905", "2"), ("move", "79909", "1,2", False, False), ("freq1", "9909", "2")]
      and any(l.startswith("CASCADE v9902 pat9900 LOOKUP-DEAD-SECONDARY-1205 ") and "coverage had ended (PR27 on visit 9901" in l and "end-dated" in l for l in out)
      and any(l.startswith("CASCADE v9912 pat9910 LOOKUP-DEAD-SECONDARY-1205 ") and "coverage had not begun (PR26 on visit 9911" in l and "not end-dated" in l for l in out), (CALLS, out))
# TS - the planner: VA and an Advantage plan are not a second live secondary behind Original Medicare; VA / an Advantage plan billed after
#   Medicare's payment is HELD, never a 'silent crossover' card
qt = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [
    ag3("9911", "TRI05 VACCN", D(75), D(70)), ag3("9912", "AAR01 UHCMA", D(75), D(70)), ag3("9913", "UHCMA VACCN", D(75), D(70)),
    ag3("9914", "AAR01 TRI05", D(75), D(70)), dict(ag3("9915", "TRI05 VACCN", D(75), D(70)), payer="UNI20", paid_by="UNI20"),
    ag3("9916", "VACCN", D(65), D(70)), ag3("9917", "UHCMA", D(65), D(70)), ag3("9918", "BCBS", D(65), D(70))]}}, TODAY)
RT = {r["visitid"]: (r["rule"], r.get("secondary")) for r in qt["rows"]}
check("TS1 two secondaries behind Medicare: VA / an Advantage plan is dropped and the other is billed (TRI05, AAR01); both VA and Advantage -> the insurance look-up (answer 4); two real "
      "secondaries -> the insurance look-up (William 12/5/2026, rule 4); behind a commercial primary VA is not dropped",
      RT.get("9911") == ("BILL-SECONDARY-1015", "TRI05") and RT.get("9912") == ("BILL-SECONDARY-1015", "AAR01") and RT.get("9913") == ("LOOKUP-SEC-VA-MA-1205", "UHCMA")
      and RT.get("9914") == ("LOOKUP-TWO-SECONDARIES-1205", "AAR01 TRI05") and RT.get("9915") == ("LOOKUP-TWO-SECONDARIES-1205", "TRI05 VACCN"), RT)
check("TS2 VA / an Advantage plan billed on/after Medicare's payment goes to the insurance look-up (no crossover reaches it - William 12/5/2026, answer 4), never "
      "OWNER-CROSSOVER-SILENT; Florida Blue silent 65 days since it got the claim is asked by the Sunday claim status (STATUS-SECONDARY-1205, answer 3)",
      RT.get("9916") == ("LOOKUP-SEC-VA-MA-1205", "VACCN") and RT.get("9917") == ("LOOKUP-SEC-VA-MA-1205", "UHCMA") and RT.get("9918") == ("STATUS-SECONDARY-1205", "BCBS"), RT)
check("TS3 the planner's version is 2026-12-10.1 and the re-post constant is gone", wq.WORK_QUEUE_VERSION == "2026-12-10.1" and not hasattr(wq, "REPOST_DAYS"))
# LK - William 12/5/2026, rules 3 and 4: a dead secondary is END-DATED and its visits go to the insurance look-up; two secondaries -> the look-up
#   picks, Medicaid plans always last. The planner reads the ENDDATE marker so a visit after the end date never reaches a cost-share write-off
dd = lambda n: TODAY - datetime.timedelta(days=n)
MK = [{"at": D(1) + "T00:00:00Z", "stamp": "x", "visit": "9951", "pid": "9951", "action": "ENDDATE", "rule": "LOOKUP-DEAD-SECONDARY-1205", "code": "UNI20",
       "enddate": mdy(D(400)), "first_dos": mdy(D(399)), "dollars": 0, "result": "end-dated", "ok": True, "live": True},
      {"at": D(1) + "T00:00:00Z", "stamp": "x", "visit": "9960", "pid": "9960", "action": "ENDDATE", "rule": "LOOKUP-DEAD-SECONDARY-1205", "code": "UNI20",
       "enddate": mdy(D(400)), "first_dos": mdy(D(399)), "dollars": 0, "result": "did not go through", "ok": False, "live": True}]
EM = wq.ended_markers(MK); LA = wq.last_actions(MK)
check("LK1 the ENDDATE marker: only a line that went through counts; it is not an action on the visit (no 30-day wait) and recovers nothing",
      set(EM) == {"9951"} and EM["9951"][0]["end"] == dd(400) and EM["9951"][0]["code"] == "UNI20" and LA["9951"]["acted"] is None and not wq.worked_visits(MK), (EM, LA))
NOSEC = "primary paid, no secondary on the chart -> WOCLTREQ cost-share (10/13 rule: nothing stays on the patient)"
LIVESEC = "primary paid - cost-share belongs to the live secondary on the chart: move it there and bill"
def ag_paid(vid, rec, rule, dos, paid_on, secondary="", sent=D(90)):
    return dict(ag(vid, "9951", rec, rule, dos=dos, secondary=secondary, sent=sent, paid_by="FLO02"), paid_on=paid_on)
ql = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [
    ag_paid("9951", "WRITE OFF", NOSEC, D(380), D(80)), ag_paid("9952", "WRITE OFF", NOSEC, D(200), D(80)),
    ag_paid("9953", "WRITE OFF", "primary paid > 12 months ago, the secondary's window is closed -> WOCLTREQ", D(600), D(500)),
    ag_paid("9954", "WRITE OFF", NOSEC, D(450), D(80)), ag_paid("9955", "CORRECT & RESEND", LIVESEC, D(200), D(80), secondary="TRI05"),
    ag_paid("9956", "CORRECT & RESEND", LIVESEC, D(200), D(80), secondary="UNI20"),
    dict(ag("9957", "9957", "CORRECT & RESEND", LIVESEC, dos=D(200), secondary="AAR01 TRI05", sent=D(90), paid_by="FLO02"), paid_on=D(80)),
    dict(ag("9958", "9958", "CORRECT & RESEND", LIVESEC, dos=D(200), secondary="AAR01 TRI05", sent=D(90), paid_by="FLO02"), paid_on=D(80))]},
    "ended": EM, "acted": dict(LA, **{"9958": {"acted": None, "card": {"OWNER-LOOKUP-NONE-1205": TODAY}, "tries": 0},
                                      "9957": {"acted": None, "card": {"OWNER-TWO-SECONDARIES": dd(3)}, "tries": 0}})}, TODAY)
RL = {r["visitid"]: r for r in ql["rows"]}
got = {k: RL.get(k, {}).get("rule") for k in ("9951", "9952", "9953", "9954", "9955", "9956", "9957", "9958")}
check("LK2 the planner: a visit after a marked end date whose primary paid under 12 months ago goes to the look-up - past 12 months from the DOS "
      "(never WO-OLD-1102 or OWNER-PAST-12M) and inside them (never WAIT-COSTSHARE-12M), also when the ageing file still names the dead plan; the "
      "secondary's window closed, a DOS before the end date, or another live secondary -> the old rules",
      got == {"9951": "LOOKUP-DEAD-SECONDARY-1205", "9952": "LOOKUP-DEAD-SECONDARY-1205", "9953": "WO-OLD-1102", "9954": "WO-OLD-1102", "9955": "BILL-SECONDARY-1015",
              "9956": "LOOKUP-DEAD-SECONDARY-1205", "9957": "LOOKUP-TWO-SECONDARIES-1205", "9958": "HOLD-OPEN-CARD"}
      and RL["9951"]["step"] == "CASCADE" and RL["9951"]["turn"] == "run" and RL["9951"].get("secondary") == "UNI20" and "--reroute" in RL["9951"].get("why", ""), got)
check("LK3 two secondaries: the look-up picks even where an old 'which secondary' card is up; once the look-up found nothing (its card), the look-up is not bought again",
      got["9957"] == "LOOKUP-TWO-SECONDARIES-1205" and got["9958"] == "HOLD-OPEN-CARD" and RL["9958"].get("was") == "LOOKUP-TWO-SECONDARIES-1205", (RL.get("9957"), RL.get("9958")))
# the actor: the end-date once per chart, never when the plan paid a later date or on a 177, never in a dry start
PR27 = lambda n: {"date": D(n), "amt": 0.0, "carrier": "UNI20", "reasons": [("PR27", 100.0)]}
charge("79931", "9931", "9931", dos=D(100), billdate=D(90), insbal=20.0, pays=[GOOD, PR27(30)])
charge("79932", "9931", "9932", dos=D(150), billdate=D(90), insbal=20.0, pays=[GOOD, PR27(30)])
PLANS["9931"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
CALLS.clear()
out = run([qrow("9931", "9931", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20"), qrow("9932", "9931", "BILL-SECONDARY-1015", dos=D(150), secondary="UNI20")], "--live"); J = "\n".join(out)
regl = [json.loads(l) for l in open("registers/work_queue_act_2026-11-26T0900Z.jsonl") if '"ENDDATE"' in l and '"9931"' in l]
check("LK4 the actor: a secondary's PR-27 answers end-date its plan ONCE per chart - the day before the first no-coverage DOS - and each visit goes to the look-up; "
      "the ENDDATE line carries the carrier, the end date and the first DOS",
      CALLS == [("enddate", "9931", "ins2", mdy(D(151)))] and "CASCADE v9931 pat9931 LOOKUP-DEAD-SECONDARY-1205" in J and "CASCADE v9932 pat9931 LOOKUP-DEAD-SECONDARY-1205" in J
      and len(regl) == 1 and regl[0]["code"] == "UNI20" and regl[0]["enddate"] == mdy(D(151)) and regl[0]["first_dos"] == mdy(D(150)) and regl[0]["ok"], (CALLS, regl, out))
charge("79941", "9941", "9941", dos=D(200), billdate=D(90), insbal=20.0, pays=[GOOD, PR27(30)])
charge("79942", "9941", "9942", dos=D(100), billdate=D(90), insbal=0.0, pays=[{"date": D(70), "amt": 40.0, "carrier": "UNI20", "reasons": [("CO45", 60.0)]}])
PLANS["9941"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
charge("79943", "9943", "9943", dos=D(100), billdate=D(90), insbal=20.0, pays=[GOOD, {"date": D(30), "amt": 0.0, "carrier": "UNI20", "reasons": [("CO177", 100.0)]}])
PLANS["9943"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
CALLS.clear()
out = run([qrow("9941", "9941", "BILL-SECONDARY-1015", dos=D(200), secondary="UNI20"), qrow("9943", "9943", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20")], "--live"); J = "\n".join(out)
check("LK5 no end-date when the plan paid a later DOS (the coverage went on) or the answer is 177 'not eligible' - the visit still goes to the look-up",
      not CALLS and all(any(l.startswith("CASCADE v%s " % x) and "not end-dated" in l for l in out) for x in ("9941", "9943")), (CALLS, out))
charge("79944", "9944", "9944", dos=D(100), billdate=D(90), insbal=20.0, pays=[GOOD, PR27(30)])
PLANS["9944"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
CALLS.clear()
out = run([qrow("9944", "9944", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20")]); J = "\n".join(out)
check("LK6 a dry start writes no end-date (no AdvancedMD call; the line goes to the dry register only)",
      not CALLS and "ENDDATE UNI20" in J and "[DRY]" in J and PLANS["9944"][1][3] == ""
      and any('"ENDDATE"' in l and '"9944"' in l for l in open("registers/work_queue_act_2026-11-26T0900Z_dry.jsonl"))
      and not any('"ENDDATE"' in l and '"9944"' in l for l in open("registers/work_queue_act_2026-11-26T0900Z.jsonl")), (CALLS, out))
# --reroute behind a paid Medicare: the look-up's plan is billed as the secondary through every guard, in exactly the order given, Medicaid last
def rr_case(vid, plans):
    charge("7" + vid, vid, vid, dos=D(100), billdate=D(90), insbal=20.0, pays=[GOOD]); PLANS[vid] = plans
DEADU = ("car4", "2", "", D(200))
rr_case("9961", [("car1", "1", "", ""), DEADU, ("car7", "3", "", "")]); rr_case("9962", [("car1", "1", "", ""), DEADU, ("car2", "3", "", "")])
rr_case("9963", [("car1", "1", "", ""), DEADU, ("car7", "3", "", "")]); rr_case("9964", [("car1", "1", "", ""), ("car8", "2", "", ""), ("car7", "3", "", "")])
CALLS.clear()
out = run([qrow("9961", "9961", "LOOKUP-DEAD-SECONDARY-1205", dos=D(100), secondary="UNI20"), qrow("9962", "9962", "LOOKUP-DEAD-SECONDARY-1205", dos=D(100), secondary="UNI20"),
           qrow("9963", "9963", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20"), qrow("9964", "9964", "LOOKUP-TWO-SECONDARIES-1205", dos=D(100), secondary="MCAD TRI05")],
          "--live", "--reroute", "9961=1,3", "--reroute", "9962=1,3", "--reroute", "9963=3,1", "--reroute", "9964=1,2,3"); J = "\n".join(out)
check("LK7 --reroute <visit>=1,3 behind a paid Medicare bills seq 3 as the secondary (the order set to 1,3 with no rebill, then ONE frequency-1 claim) through "
      "every guard of a secondary claim (Florida Blue at seq 3: refused - the crossover); an order with an unpaid plan ahead of the payer that paid is refused; "
      "a SECONDARY row the actor listed is taken by the --reroute pass; a Medicaid plan ahead of another plan goes last (1,3,2)",
      CALLS == [("move", "79961", "1,3", False, False), ("freq1", "9961", "3"), ("move", "79964", "1,3,2", False, False), ("freq1", "9964", "3")]
      and any(l.startswith("SKIP v9962 ") and "Florida Blue takes Medicare's crossover" in l for l in out)
      and any(l.startswith("REFUSED v9963 ") and "ahead of a plan that paid" in l for l in out) and "sent as 1,3,2" in J, (CALLS, out))
CALLS.clear()
out = run([qrow("9965", "9965", "LOOKUP-DEAD-SECONDARY-1205", dos=D(100), secondary="UNI20", ended=D(200)), qrow("9966", "9966", "BILL-SECONDARY-1015", dos=D(100), secondary="UNI20")],
          "--live", "--no-plan", "9965,9966"); J = "\n".join(out)
NEED = {c["visit"]: c["need"] for c in json.load(open("outbox/work_queue_cards_2026-11-26T0900Z.json"))["cards"]}
check("LK8 --no-plan on a look-up row (and on a SECONDARY row the actor listed) is William's INSURANCE LOOK-UP card asking for the member id or the face sheet - "
      "nothing sent", not CALLS and "CARD v9965 pat9965 OWNER-LOOKUP-NONE-1205" in J and "CARD v9966 pat9966 OWNER-LOOKUP-NONE-1205" in J
      and all("member id or the face sheet" in NEED.get(x, "") for x in ("9965", "9966")) and "UNI20 said no coverage, end-dated" in NEED.get("9965", ""), (CALLS, NEED, out))
charge("79971", "9971", "9971", dos=D(100), billdate=D(90), insbal=20.0, pays=[GOOD]); charge("79972", "9971", "9972", dos=D(110), billdate=D(90), insbal=20.0, pays=[GOOD])
CALLS.clear()
out = run([qrow("9971", "9971", "LOOKUP-DEAD-SECONDARY-1205", dos=D(100), secondary="UNI20"), qrow("9972", "9971", "LOOKUP-DEAD-SECONDARY-1205", dos=D(110), secondary="UNI20")],
          "--live", "--no-plan", "9971,9972"); J = "\n".join(out)
CL = [{"at": D(0) + "T01:00:00Z", "visit": "9971", "pid": "9971", "action": "CARD", "rule": "OWNER-LOOKUP-NONE-1205", "ok": True, "live": True}]
qc = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [dict(ag("9973", "9971", "WRITE OFF", NOSEC, dos=D(120), paid_by="FLO02"), paid_on=D(80))]},
               "ended": {"9971": [{"code": "UNI20", "end": dd(400), "first": dd(399), "at": TODAY}]}, "lookup_cards": wq.lookup_card_charts(CL)}, TODAY)
check("LK9 ONE insurance look-up card per chart: a second visit of the chart named in --no-plan waits on the same card, and the planner holds the chart's "
      "look-up rows while the card is up (no look-up bought again)",
      not CALLS and "CARD v9971 pat9971 OWNER-LOOKUP-NONE-1205" in J and any(l.startswith("SKIP v9972 ") and "one card per chart" in l for l in out)
      and [r["rule"] for r in qc["rows"]] == ["HOLD-OPEN-CARD"], (out, qc["rows"]))
# BC - the newest board file by its stamp's digits, whichever spelling the name uses
bdir = tempfile.mkdtemp(prefix="bc_", dir=TMP)
json.dump({"rows": [{"charts": ["111"]}]}, open(os.path.join(bdir, "board_turn_20261203T0040Z.json"), "w"))
json.dump({"rows": [{"charts": ["222"]}]}, open(os.path.join(bdir, "board_turn_2026-12-05T0039Z.json"), "w"))
check("BC1 board_charts reads the newest board file by its stamp (12/05 over 12/03, whichever spelling)", wq.board_charts([bdir]) == ({"222"}, "board_turn_2026-12-05T0039Z.json"), wq.board_charts([bdir]))
# WD - working_denials_act reads the visit back before the claim goes out: GV on every live charge, no charge dropped
_saved = (working_denials_act.charge_state, working_denials_act.save_visit, resave.visit_charges)
_mods = {"m": "", "after": ""}      # the charge's modifiers before the save, and what the save leaves on it
working_denials_act.charge_state = lambda pid, vid: [{"cid": "charge1", "pays": 0, "wos": [], "insbal": 100.0, "patbal": 0.0, "cpt": "99309"}]
working_denials_act.save_visit = lambda cid, insorder=None, dry=False, **kw: (_mods.update(m=_mods["after"]), "saved: 1 live charges (was 1)")[1]
resave.visit_charges = lambda cid: (ET.fromstring('<visit id="vst1"/>'), ET.fromstring('<patient id="pat1"/>'), [ET.fromstring('<charge id="charge1" modcodes="%s"/>' % _mods["m"])])
CALLS.clear()
item = {"who": "t", "pid": "1", "vid": "9851", "cid": "1", "seq": "1", "fix": "hospice"}
_mods.update(m="", after=""); r_bad = _WDA_ACT(item, False); n_bad = len(CALLS)      # the save did not put GV on
_mods.update(m="", after="mcode713"); r_good = _WDA_ACT(item, False)                    # it did
working_denials_act.charge_state, working_denials_act.save_visit, resave.visit_charges = _saved
check("WD1 the hospice re-send is read back before it goes: GV missing on a live charge -> VERIFY-FAILED and no rebill; GV on every charge -> ONE frequency-1 rebill",
      str(r_bad).startswith("VERIFY-FAILED") and n_bad == 0 and CALLS == [("freq1", "9851", "1")] and str(r_good).endswith("-> 204"), (r_bad, r_good, CALLS))
# WD2-WD5 - 12/5/2026 (the second review): nothing is saved unless the read holds every live charge of the tx history, and nothing is rebilled
#   unless the save landed whole (charge count, the dx change, the insurance order)
_saved = (working_denials_act.charge_state, working_denials_act.save_visit, resave.visit_charges)
_vc = {"n": 1, "note": "", "dx": "dcode1 dcode2", "order": "1"}
def _vc_read(cid):
    resave.READ_NOTE = _vc["note"]
    return (ET.fromstring('<visit id="vst1" insorder="%s"/>' % _vc["order"]), ET.fromstring('<patient id="pat1"/>'),
            [ET.fromstring('<charge id="charge%d" modcodes="" diagcodes="%s"/>' % (i, _vc["dx"])) for i in range(_vc["n"])])
_st2 = [{"cid": "charge0", "pays": 0, "wos": [], "insbal": 100.0, "patbal": 0.0, "cpt": "99309", "fee": "100.00"},
        {"cid": "charge1", "pays": 0, "wos": [], "insbal": 100.0, "patbal": 0.0, "cpt": "99489", "fee": "50.00"},
        {"cid": "charge9", "pays": 0, "wos": [], "insbal": 0.0, "patbal": 0.0, "cpt": "99309", "fee": "-100.00"}]      # a reversal line: not a live charge to echo
working_denials_act.charge_state = lambda pid, vid: list(_st2)
resave.visit_charges = _vc_read
item2 = {"who": "t", "pid": "1", "vid": "9852", "cid": "1", "seq": "1", "fix": "order", "insorder": "2,1"}
CALLS.clear(); res2 = []
for n, note in ((1, ""), (0, ""), (2, "gettxhistory page 2 for visit vst1 of chart pat1 answered a Fault")):      # short, empty, a READ_NOTE
    _vc.update(n=n, note=note); res2.append(_WDA_ACT(item2, False))
_vc.update(n=2, note="")
check("WD2 a short read is refused BEFORE the save (one of two live charges, none, or a READ_NOTE) - nothing saved, nothing rebilled; a reversal line is not counted",
      all(str(r).startswith("REFUSED") for r in res2) and not CALLS and "1 live charge(s) read, 2 live in the tx history" in res2[0] and "not all read" in res2[2], (res2, CALLS))
working_denials_act.save_visit = lambda cid, insorder=None, dry=False, **kw: "saved"
_vc.update(n=1); r3 = _WDA_ACT(item2, False)
check("WD3 a save that leaves a charge out (1 live after, 2 in the tx history) is not rebilled", str(r3).startswith("VERIFY-FAILED") and "1 live charge(s) after the save, 2" in r3 and not CALLS, (r3, CALLS))
_vc.update(n=2, order="1,2"); r4 = _WDA_ACT(item2, False); n4 = len(CALLS)
_vc.update(order="2, 1"); r4b = _WDA_ACT(item2, False)
check("WD4 an order fix whose insurance order did not land is not rebilled; once it reads back (spacing aside) ONE frequency-1 rebill",
      str(r4).startswith("VERIFY-FAILED") and "insurance order is 1,2" in r4 and n4 == 0 and CALLS == [("freq1", "9852", "1")], (r4, r4b, CALLS))
item5 = {"who": "t", "pid": "1", "vid": "9853", "cid": "1", "seq": "1", "fix": "dx", "dx_map": {"dcode1": "dcode7"}, "dx_last": "dcode2"}
CALLS.clear(); _vc.update(order="1", dx="dcode1 dcode2"); r5 = _WDA_ACT(item5, False)
_vc.update(dx="dcode2 dcode7"); r5b = _WDA_ACT(item5, False); n5 = len(CALLS)
_vc.update(dx="dcode7 dcode2"); r5c = _WDA_ACT(item5, False)
working_denials_act.charge_state, working_denials_act.save_visit, resave.visit_charges = _saved; resave.READ_NOTE = ""
check("WD5 a dx fix that did not land (the old code still there, or the code to move last not last) is not rebilled; the corrected claim gets ONE rebill",
      "dcode1 is still on a live charge" in str(r5) and "dcode2 is not last" in str(r5b) and n5 == 0 and CALLS == [("freq1", "9853", "1")], (r5, r5b, r5c, CALLS))
# WD6 - 12/5/2026: a hospice re-send whose BILLABLE lines all carry GV already (GV at entry since 12/5/2026 leaves 1123F / M0004 without it) would go out
#   unchanged: GV-ALREADY - no write-off voided, nothing saved, nothing rebilled. GV only on a reporting line, or on no line: GV and ONE rebill as before
_saved = (working_denials_act.charge_state, working_denials_act.save_visit, resave.visit_charges, void_tx.void_writeoff)
_g6 = {}; DONE6 = []
working_denials_act.charge_state = lambda pid, vid: [{"cid": "charge1", "pays": 0, "wos": [("wo1", "WOINS", "100.00")], "insbal": 0.0, "patbal": 0.0, "cpt": "99309", "fee": "100.00"},
                                                     {"cid": "charge2", "pays": 0, "wos": [], "insbal": 0.0, "patbal": 0.0, "cpt": "1123F", "fee": "0.00"},
                                                     {"cid": "charge3", "pays": 0, "wos": [], "insbal": 0.0, "patbal": 0.0, "cpt": "M0004", "fee": "0.01"}]
def _g6_read(cid):
    resave.READ_NOTE = ""
    return (ET.fromstring('<visit id="vst1" insorder="1"/>'), ET.fromstring('<patient id="pat1"/>'),
            [ET.fromstring('<charge id="charge%d" modcodes="%s"/>' % (i, _g6.get(i, ""))) for i in (1, 2, 3)])
resave.visit_charges = _g6_read
working_denials_act.save_visit = lambda cid, insorder=None, dry=False, **kw: (DONE6.append(("save", kw.get("add_mod"))), _g6.update({1: GV_, 2: GV_, 3: GV_}), "saved")[2]
void_tx.void_writeoff = lambda pid, cid, woid: (DONE6.append(("void", cid, woid)), (True, "voided"))[1]
GV_ = "mcode713"; item6 = {"who": "t", "pid": "1", "vid": "9856", "cid": "1", "seq": "1", "fix": "hospice"}; res6 = []
for m6 in ({1: GV_}, {1: "mcode25 " + GV_}, {1: GV_, 2: GV_, 3: GV_}, {2: GV_, 3: GV_}, {}):      # billable only, among others, every line; reporting lines only; none
    _g6.clear(); _g6.update(m6); del DONE6[:]; CALLS.clear()
    res6.append((str(_WDA_ACT(item6, False)), list(DONE6), list(CALLS)))
working_denials_act.charge_state, working_denials_act.save_visit, resave.visit_charges, void_tx.void_writeoff = _saved; resave.READ_NOTE = ""
_sent6 = ([("void", "charge1", "wo1"), ("save", GV_)], [("freq1", "9856", "1")])
check("WD6 (12/5/2026) GV already on every billable line (alone, among other modifiers, or on every line) -> GV-ALREADY: no write-off voided, nothing saved or "
      "rebilled; GV only on the reporting lines, or nowhere -> GV on, ONE frequency-1 rebill",
      all(r_.startswith("GV-ALREADY") and not d_ and not c_ for r_, d_, c_ in res6[:3]) and all(r_.endswith("-> 204") and (d_, c_) == _sent6 for r_, d_, c_ in res6[3:]), res6)

# ------------------------------------------------------------------ XS. William 12/5/2026 (answer 3): the Sunday claim status asks the SECONDARY of a crossover
import ast as _ast, cs_rules as _csr
_c2s = next(_ast.literal_eval(n.value) for n in _ast.parse(open(os.path.join(ROOT, "scripts", "helpers", "precheck.py")).read()).body
            if isinstance(n, _ast.Assign) and any(getattr(t, "id", "") == "CAR2STEDI" for t in n.targets))
_routable = {c for c in set(_c2s) | set(_csr.CS_ROUTE_EXTRA) if _csr.route(c, _c2s)[0]}
check("XS1 the secondaries the planner sends to the Sunday claim status (CS_SECONDARY_ROUTE) are exactly the payers cs_rules.route can ask (precheck.CAR2STEDI "
      "less CS_OFF / CS_NO_ROUTE, plus CS_ROUTE_EXTRA); NO_CS_ROUTE is CS_NO_ROUTE + CS_OFF",
      set(wq.CS_SECONDARY_ROUTE) == _routable and wq.NO_CS_ROUTE == set(_csr.CS_NO_ROUTE) | set(_csr.CS_OFF), (sorted(set(wq.CS_SECONDARY_ROUTE) ^ _routable), wq.NO_CS_ROUTE))
xr = [ag3("9511", "UNI20", D(70), D(75)), dict(ag3("9512", "BCBS", D(80), D(70)), carcs="CO45", denied=D(70)), ag3("9513", "AAR01", D(70), D(75)),
      ag3("9514", "TRI05", D(70), D(75)), ag3("9515", "VACCN", D(70), D(75)), ag3("9516", "UHCMA", D(70), D(75)), ag3("9517", "UNI20", D(80), D(75)),
      ag3("9518", "UNI20", D(380), D(390)), dict(ag3("9519", "UNI20", D(70), D(75)), carcs="CO22", denied=D(20)), ag3("9520", "UNI20", D(40), D(45))]
XR = {r["visitid"]: r for r in wq.crossover_status_rows(xr, TODAY)}
x1 = XR.get("9511") or {}
check("XS2 the claim status's crossover rows: billed on/after Medicare's payment (UNI20) or Florida Blue behind Medicare (its crossover, from Medicare's payment) - "
      "the SECONDARY as the payer, sent and paid_on the day it got the claim, 'crossover' the primary, no 'primary paid' rule, old denial codes blanked; never "
      "a payer with no claim-status route (AARP, TRICARE For Life), VA / an Advantage plan behind Medicare, a claim billed before the primary paid, or one a "
      "year old; cs_rules asks it at 60 days (70 days silent: due; 40 days: not yet) under the key visit|secondary",
      set(XR) == {"9511", "9512", "9519", "9520"} and x1.get("payer") == "UNI20" and x1.get("sent") == D(70) and x1.get("paid_on") == D(70) and x1.get("crossover") == "FLO02"
      and x1.get("paid_by") == "FLO02" and not str(x1.get("rule")).startswith("primary paid") and XR["9512"]["sent"] == D(70) and XR["9512"]["carcs"] == "" and XR["9519"]["carcs"] == "CO22"
      and _csr.key(x1) == "9511|UNI20" and _csr.posted(x1) == ("", None) and _csr.need(x1, TODAY)[0] and not _csr.need(XR["9520"], TODAY)[0]
      and not _csr.need(XR["9519"], TODAY)[0], (sorted(XR), x1, _csr.need(x1, TODAY), _csr.need(XR["9520"], TODAY)))
def _xl(vid, sec, ans, final=False, sent=D(70), **kw):
    return ("%s|%s" % (vid, sec), dict({"vid": vid, "pid": vid, "payer": sec, "answer": ans, "final": final, "sent": sent, "dos": D(90), "asked": D(3)}, **kw))
xa = [ag3(v, s, D(70), D(75)) for v, s in (("9521", "UNI20"), ("9522", "UNI20"), ("9523", "UNI20"), ("9524", "BCBS"), ("9525", "UNI20"), ("9526", "UNI20"),
                                           ("9528", "MCAD"), ("9529", "UNI20"), ("9530", "UNI20"), ("9531", "UNI20"), ("9532", "UNI20"))]
xa += [dict(ag3("9527", "UNI20", D(380), D(400)), dos=D(410)), ag3("9533", "UNI20", D(40), D(45)),
       ag("9534", "9534", "CORRECT & RESEND", "sent 61-90 days ago, no answer -> claim-status check; no record at the payer = resend as original", sent=D(70))]
xled = dict([_xl("9521", "UNI20", "paid", True), _xl("9522", "UNI20", "not eligible"), _xl("9523", "UNI20", "not found"), _xl("9524", "BCBS", "not found"),
             _xl("9525", "UNI20", "not found", history=[[D(80), "not found"], [D(3), "not found"]]), _xl("9526", "UNI20", "not found"),
             _xl("9527", "UNI20", "not found", sent=D(380)), _xl("9528", "MCAD", "finalized at $0", True, status="F1/65"), _xl("9529", "UNI20", "denied", True, status="F2/96"),
             _xl("9530", "UNI20", "no usable answer", stopped=D(3)), _xl("9531", "UNI20", "not found", sent=D(100)), _xl("9532", "AET07", "not found"),
             _xl("9533", "UNI20", "denied", True, sent=D(40), status="F2/88"), _xl("9534", "UNI20", "not found")])
xcs = {"9521": {"checks": ["CHKM", "CHKS"], "paid_on": D(10), "paid": 100.0, "icn": "", "carrier": "FLO02",
                "by": {"FLO02": {"checks": ["CHKM"], "paid_on": D(40), "paid": 80.0, "icn": ""}, "UNI20": {"checks": ["CHKS"], "paid_on": D(10), "paid": 20.0, "icn": ""}}}}
qa = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": xa}, "ledger": xled, "cs": xcs,
               "acted": {"9526": {"acted": dd(70), "card": {}, "tries": 1, "rules": {"BILL-SECONDARY-NOTFOUND-1205": dd(70)}}}}, TODAY)
XA = {r["visitid"]: r for r in qa["rows"]}
got = {k: (v["rule"], v.get("payer")) for k, v in XA.items()}
check("XS3 the planner reads the SECONDARY's own answer (ledger key visit|secondary): paid -> WOINSBANK with the secondary's checks only; not eligible or a coverage "
      "status (88) -> the insurance look-up; not found -> ONE secondary claim (BILL-SECONDARY-NOTFOUND-1205), but Florida Blue behind Medicare, a second 'not "
      "found' (history) or one after that claim -> William's card; the window closed -> HOLD-SEC-WINDOW; Medicaid's $0 -> WOCAID2ND; another final $0 / denial -> "
      "William; a hand-off -> William; an answer from before the secondary got this claim, or another payer's, is not this crossover's (claim status next); "
      "a ledger row of another payer on a visit that is no crossover is never the visit's answer (the primary is not re-sent)",
      got == {"9521": ("WO-PAID-NOT-POSTED-1102", "UNI20"), "9522": ("LOOKUP-DEAD-SECONDARY-1205", "UNI20"), "9523": ("BILL-SECONDARY-NOTFOUND-1205", "UNI20"),
              "9524": ("OWNER-CROSSOVER-SILENT-0921", "BCBS"), "9525": ("OWNER-CROSSOVER-SILENT-0921", "UNI20"), "9526": ("OWNER-CROSSOVER-SILENT-0921", "UNI20"),
              "9527": ("HOLD-SEC-WINDOW-1205", "UNI20"), "9528": ("WO-CROSSOVER-0911", "MCAD"), "9529": ("OWNER-NO-RULE", "UNI20"), "9530": ("OWNER-HANDOFF-1110", "UNI20"),
              "9531": ("STATUS-SECONDARY-1205", "UNI20"), "9532": ("STATUS-SECONDARY-1205", "UNI20"), "9533": ("LOOKUP-DEAD-SECONDARY-1205", "UNI20"),
              "9534": ("WAIT-SILENT", "FLO02")}
      and XA["9521"].get("code") == "WOINSBANK" and XA["9521"].get("checks") == ["CHKS"] and XA["9528"].get("code") == "WOCAID2ND"
      and str(XA["9524"].get("cs_note")).startswith("Florida Blue has no record") and XA["9525"].get("cs_note") == XA["9526"].get("cs_note") == "'not found' again after the one secondary claim"
      and XA["9523"]["step"] == "SECONDARY" and XA["9523"].get("secondary") == "UNI20", got)
qg = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [ag3("9541", "UNI20", D(70), D(75)), ag3("9542", "UNI20", D(20), D(75))]},
               "ledger": dict([_xl("9542", "UNI20", "not found", sent=D(20), asked=D(1), history=[[D(40), "not found"], [D(1), "not found"]])]),
               "acted": {"9541": {"acted": dd(20), "card": {}, "tries": 1, "rules": {"BILL-SECONDARY-1015": dd(20)}},
                         "9542": {"acted": dd(25), "card": {}, "tries": 1, "rules": {"BILL-SECONDARY-NOTFOUND-1205": dd(25)}}}}, TODAY)
XG = {r["visitid"]: r for r in qg["rows"]}
check("XS4 a claim sent since the snapshot waits for its answer (WAIT-CROSSOVER-0921, 61 days from that send) before the claim status is bought; an answer asked "
      "AFTER that send is its answer - a second 'not found' goes to William at once",
      XG["9541"]["rule"] == "WAIT-CROSSOVER-0921" and XG["9541"].get("was") == "STATUS-SECONDARY-1205" and XG["9541"].get("last_action") == D(20)
      and XG["9542"]["rule"] == "OWNER-CROSSOVER-SILENT-0921", {k: (v["rule"], v.get("was")) for k, v in XG.items()})
_rs = lambda vid, sent: dict(ag(vid, vid, "CORRECT & RESEND", "secondary unanswered > 60 days -> check status, resend as original (verify the plan first)",
                                payer="UNI20", sent=sent, paid_by="FLO02", dos=D(160)), paid_on=D(120))
qr = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [_rs("9551", D(100)), _rs("9552", D(50)), _rs("9553", D(100))]},
               "ledger": dict([_xl("9551", "UNI20", "not found", sent=D(100), history=[[D(60), "not found"], [D(5), "not found"]]),
                               _xl("9552", "UNI20", "not found", sent=D(50), asked=D(5)), _xl("9553", "UNI20", "not found", sent=D(100), asked=D(5))]),
               "acted": {"9552": {"acted": dd(50), "card": {}, "tries": 1, "rules": {"RESEND-NOT-ON-FILE-1110": dd(50)}},
                         "9553": {"acted": dd(130), "card": {}, "tries": 1, "rules": {"RESEND-NOT-ON-FILE-1110": dd(130)}}}}, TODAY)
XQ = {r["visitid"]: r["rule"] for r in qr["rows"]}
check("XS5 a secondary that has no record of the claim gets ONE resend: a second 'not found' (its history) or one after a resend sent since the primary's payment "
      "-> William's card; a resend from before the primary's payment does not count",
      XQ == {"9551": "OWNER-CROSSOVER-SILENT-0921", "9552": "OWNER-CROSSOVER-SILENT-0921", "9553": "RESEND-NOT-ON-FILE-1110"}, XQ)
XBILL = [{"carrier": "FLORIDA MEDICARE", "date": D(80)}, {"carrier": "UNITED HEALTHCARE", "date": D(75), "paperedi": "X", "run": "N/A"}]
MP75 = {"date": D(75), "amt": 50.0, "carrier": "FLO02", "reasons": [("CO45", 30.0), ("PR2", 20.0)]}
charge("79561", "9561", "9561", insbal=20.0, dos=D(90), billdate=D(80), pays=[MP75], insbills=XBILL); PLANS["9561"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
charge("79562", "9562", "9562", insbal=10.0, dos=D(90), billdate=D(80), pays=[MP75, {"date": D(40), "amt": 10.0, "carrier": "UNI20", "reasons": [("CO45", 0.0)]}], insbills=XBILL)
PLANS["9562"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
charge("79563", "9563", "9563", carrier="UNI20", insbal=20.0, dos=D(90), billdate=D(70), pays=[MP75], insbills=XBILL); PLANS["9563"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
charge("79564", "9564", "9564", carrier="UNI20", insbal=20.0, dos=D(90), billdate=D(70), pays=[MP75], insbills=XBILL); PLANS["9564"] = [("car1", "1", "", ""), ("car4", "2", "", "")]
CALLS.clear()
out = run([qrow("9561", "9561", "BILL-SECONDARY-NOTFOUND-1205", dos=D(90), secondary="UNI20", payer="UNI20"),
           qrow("9562", "9562", "BILL-SECONDARY-NOTFOUND-1205", dos=D(90), secondary="UNI20", payer="UNI20"),
           qrow("9563", "9563", "RESEND-NOT-ON-FILE-1110", dos=D(90), payer="UNI20"), qrow("9564", "9564", "RESEND-SILENT-NOROUTE-1015", dos=D(90), payer="UNI20")], "--live"); J = "\n".join(out)
check("XS6 the actor: the secondary's 'not found' sends ONE claim to it even though an X-marked crossover bill is on the visit (move_to_ins, then ONE frequency-1 "
      "claim) - not once it has paid on the visit; a RESEND-NOT-ON-FILE to a secondary that holds the crossover goes, any other resend of it does not",
      CALLS == [("move", "79561", "1,2", False, False), ("freq1", "9561", "2"), ("freq1", "9563", "2")]
      and any(l.startswith("SKIP v9562 BILL-SECONDARY-NOTFOUND-1205: the secondary already holds the claim (UNI20 already paid") for l in out)
      and any(l.startswith("SKIP v9564 RESEND-SILENT-NOROUTE-1015: the secondary already holds the claim (an insurance bill marked X") for l in out), (CALLS, [l[:170] for l in out if "v956" in l]))
json.dump([{"visitid": "9571", "carrier": "FLO02", "payments": [{"check": "CHKM", "date": D(40), "amount": 80.0, "payerClaim": "ICNM"}]},
           {"visitid": "9571", "carrier": "UNI20", "payments": [{"check": "CHKS", "date": D(10), "amount": 20.0, "payerClaim": "ICNS"}]}], open("cs_by_1205.json", "w"))
CB = wq.claimstatus_rows(["cs_by_1205.json"]).get("9571") or {}
check("XS7 the claim-status payments are kept by the payer asked as well ('by'): a visit asked of Medicare's crossover secondary keeps each payer's checks apart",
      CB.get("checks") == ["CHKM", "CHKS"] and (CB.get("by") or {}).get("UNI20") == {"checks": ["CHKS"], "paid_on": D(10), "paid": 20.0, "icn": "ICNS"}
      and CB["by"]["FLO02"]["checks"] == ["CHKM"], CB)
# ------------------------------------------------------------------ VM. William 12/5/2026 (answer 4): VA / an Advantage plan behind Medicare - the look-up first
CALLS.clear()
out = run([qrow("9581", "9581", "LOOKUP-SEC-VA-MA-1205", dos=D(200), secondary="VACCN")], "--live", "--no-plan", "9581"); J = "\n".join(out)
regn = lines_of("9581"); LAn = wq.last_actions(regn)
check("VM1 --no-plan on a VA / Advantage look-up row: a NOPLAN line (no card, nothing sent) - the planner reads it; it is not an action on the visit (no 30-day "
      "wait, nothing recovered)", not CALLS and "NOPLAN v9581 pat9581 VACCN" in J and "CARD v9581" not in J and "no plan found 1" in J
      and [(e["action"], e["rule"], e["ok"]) for e in regn] == [("NOPLAN", "LOOKUP-SEC-VA-MA-1205", True)] and LAn["9581"].get("noplan") == TODAY
      and LAn["9581"]["acted"] is None and not wq.worked_visits(regn), (CALLS, out[-3:], regn))
NP = {"acted": None, "card": {}, "tries": 0, "rules": {}, "noplan": TODAY}
qn = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [
    dict(ag3("9582", "VACCN", D(75), D(70)), dos=D(200)), dict(ag3("9583", "UHCMA", D(75), D(70)), dos=D(400)), dict(ag3("9584", "VACCN", D(420), D(400)), dos=D(500)),
    dict(ag3("9585", "VACCN", D(420), D(400)), dos=D(500)), dict(ag3("9586", "VACCN", D(75), D(70)), dos=D(200))]},
    "acted": {"9582": NP, "9583": NP, "9584": NP}}, TODAY)
RN = {r["visitid"]: r for r in qn["rows"]}
check("VM2 the planner: VA / an Advantage plan behind a paid Medicare -> the look-up (LOOKUP-SEC-VA-MA-1205, CASCADE); once it found no plan (NOPLAN) -> the usual "
      "cost-share rule: WAIT-COSTSHARE-12M until the visit is a year old, then WO-COSTSHARE-1205 (WOCLTREQ) - also when the secondary's window has closed since; "
      "with no look-up answer a closed window is HOLD-SEC-WINDOW",
      {k: v["rule"] for k, v in RN.items()} == {"9582": "WAIT-COSTSHARE-12M", "9583": "WO-COSTSHARE-1205", "9584": "WO-COSTSHARE-1205", "9585": "HOLD-SEC-WINDOW-1205",
                                                "9586": "LOOKUP-SEC-VA-MA-1205"}
      and RN["9582"].get("code") == "WOCLTREQ" and RN["9582"]["due"] == (dd(200) + datetime.timedelta(days=366)).isoformat() and RN["9583"].get("code") == "WOCLTREQ"
      and RN["9583"]["step"] == "WRITE_OFF" and RN["9586"]["step"] == "CASCADE" and RN["9586"]["turn"] == "run" and "--no-plan" in RN["9586"].get("why", ""),
      {k: (v["rule"], v.get("code"), v.get("due")) for k, v in RN.items()})
charge("79587", "9587", "9587", insbal=20.0, dos=D(400), billdate=D(380), pays=[MPAID]); POSTS.clear(); CALLS.clear()
out = run([qrow("9587", "9587", "WO-COSTSHARE-1205", code="WOCLTREQ", dos=D(400), secondary="VACCN")], "--live")
check("VM3 WO-COSTSHARE-1205 names WOCLTREQ and no other code; the actor posts it on the insurance balance",
      not refused("WOCLTREQ", "WO-COSTSHARE-1205", "FLO02") and refused("WOINS", "WO-COSTSHARE-1205", "FLO02") and refused("WOCAID2ND", "WO-COSTSHARE-1205", "FLO02")
      and len(POSTS) == 1 and 'code="WOCLTREQ"' in POSTS[0] and "charge79587" in POSTS[0] and 'amount="20.00"' in POSTS[0], (POSTS, out[-2:]))
charge("79588", "9588", "9588", insbal=20.0, dos=D(100), billdate=D(90), pays=[MPAID]); PLANS["9588"] = [("car1", "1", "", ""), ("car6", "2", "", ""), ("car8", "3", "", "")]
charge("79589", "9589", "9589", insbal=20.0, dos=D(100), billdate=D(90), pays=[MPAID]); PLANS["9589"] = [("car1", "1", "", ""), ("car6", "2", "", ""), ("car8", "3", "", "")]
CALLS.clear()
out = run([qrow("9588", "9588", "LOOKUP-SEC-VA-MA-1205", dos=D(100), secondary="UHCMA"), qrow("9589", "9589", "LOOKUP-SEC-VA-MA-1205", dos=D(100), secondary="UHCMA")],
          "--live", "--reroute", "9588=2,3", "--reroute", "9589=1,3"); J = "\n".join(out)
NEED2 = {c["visit"]: c["need"] for c in json.load(open("outbox/work_queue_cards_2026-11-26T0900Z.json"))["cards"]}
qo = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [dict(ag3("9588", "UHCMA", D(75), D(70)), dos=D(100))]},
               "acted": {"9588": {"acted": None, "card": {"OWNER-PAID-LEFT-OUT-1205": TODAY}, "tries": 0, "rules": {}}}}, TODAY)
check("VM4 --reroute that leaves out the plan which paid (the Advantage plan in force where Medicare paid) is William's PLAN IN FORCE card - nothing sent, and "
      "the planner holds the visit's look-up while it is up; the look-up's Medicaid plan behind Medicare is billed as the secondary (1,3)",
      CALLS == [("move", "79589", "1,3", False, False), ("freq1", "9589", "3")] and "CARD v9588 pat9588 OWNER-PAID-LEFT-OUT-1205" in J
      and "PLAN IN FORCE" in NEED2.get("9588", "") and "FLO02 already paid" in NEED2.get("9588", "") and "say which plan was live" in NEED2.get("9588", "")
      and [(r["rule"], r.get("was")) for r in qo["rows"]] == [("HOLD-OPEN-CARD", "LOOKUP-SEC-VA-MA-1205")], (CALLS, NEED2.get("9588"), qo["rows"], [l[:170] for l in out if "v958" in l]))

# ------------------------------------------------------------------ CB. William 12/9/2026: a hand-back (a CARD-BACK register line) ends the open-card hold
# The actor's evening start --stale-cards writes a CARD-BACK line when it takes a card off William's turn, and a PROOF line for one read of a visit's
# balances. Here: the PLANNER's reading of those lines (work_queue.card_backs / last_actions / lookup_card_charts / worked_visits), on invented lines.
# The ACTOR's half of CB4 and CB6 stands at the end of this section; CB7 (end to end) and the sweep itself (G, CH, SW) follow it.
def cbl(action, at, visit="9701", rule="OWNER-AUTH", ok=True, pid=None, **kw):      # one live line of the act register
    return dict({"at": at, "stamp": "x", "visit": visit, "pid": pid or visit, "action": action, "rule": rule, "dollars": 100.0, "result": "x", "ok": ok, "live": True}, **kw)
def cb_plan(lines):      # the planner's row for visit 9701 - a denial that needs an authorization (CARC 197: OWNER-AUTH) - with these register lines
    q_ = wq.build({"wd": {"asof": TODAY.isoformat(), "visits": [ev_wd("9701", "9701", "197")]}, "acted": wq.last_actions(lines)}, TODAY)
    return [(r["rule"], r.get("was")) for r in q_["rows"]]
PAIR = ("9701", "OWNER-AUTH")
cb1 = [cbl("CARD", D(3) + "T01:00:00Z"), cbl("CARD-BACK", D(1) + "T02:00:00Z", to="claude", now="STATUS-SECONDARY-1205", note_at=D(1) + "T01:30:00Z")]
b1 = wq.card_backs(cb1); a0 = wq.last_actions(cb1[:1])["9701"]; a1 = wq.last_actions(cb1)["9701"]
check("CB1 a CARD line and a later CARD-BACK that went through: card_backs holds the pair (a copy of the line), last_actions no longer has the rule under "
      "'card' and has the day under 'card_back' (a key only such a visit carries) - the planner's open-card hold is over: the visit has its own rule again",
      set(b1) == {PAIR} and b1[PAIR] == cb1[1] and b1[PAIR] is not cb1[1] and a0["card"] == {"OWNER-AUTH": dd(3)} and "card_back" not in a0
      and a1["card"] == {} and a1["card_back"] == {"OWNER-AUTH": dd(1)}
      and cb_plan(cb1[:1]) == [("HOLD-OPEN-CARD", "OWNER-AUTH")] and cb_plan(cb1) == [("OWNER-AUTH", None)], (b1, a0, a1, cb_plan(cb1[:1]), cb_plan(cb1)))
cb2 = cb1 + [cbl("CARD", D(1) + "T03:00:00Z")]; a2 = wq.last_actions(cb2)["9701"]      # made again an hour after the hand-back, the same day
SEC = D(1) + "T02:00:00Z"; cb2a = [cbl("CARD", SEC), cbl("CARD-BACK", SEC)]; cb2b = [cbl("CARD-BACK", SEC), cbl("CARD", SEC)]      # one second: the place in the list decides
check("CB2 a card made AGAIN after the hand-back (the same day, later): the hold stands again - card_backs is empty, 'card' has the rule, no 'card_back', the "
      "planner holds the visit; in the same second the place in the line list decides, both ways",
      wq.card_backs(cb2) == {} and a2["card"] == {"OWNER-AUTH": dd(1)} and "card_back" not in a2 and cb_plan(cb2) == [("HOLD-OPEN-CARD", "OWNER-AUTH")]
      and set(wq.card_backs(cb2a)) == {PAIR} and wq.last_actions(cb2a)["9701"]["card"] == {} and wq.last_actions(cb2a)["9701"]["card_back"] == {"OWNER-AUTH": dd(1)}
      and wq.card_backs(cb2b) == {} and wq.last_actions(cb2b)["9701"]["card"] == {"OWNER-AUTH": dd(1)} and "card_back" not in wq.last_actions(cb2b)["9701"],
      (wq.card_backs(cb2), a2, wq.card_backs(cb2a), wq.card_backs(cb2b)))
cb3 = [cbl("CARD", D(3) + "T01:00:00Z"), cbl("CARD-BACK", D(1) + "T02:00:00Z", ok=False), cbl("CARD-BACK", D(1))]      # did not go through; a time not in the register's form
cb3b = [cbl("CARD", D(3) + "T01:00:00Z"), cbl("CARD", D(3) + "T01:00:05Z", rule="OWNER-NO-RULE"), cbl("CARD-BACK", D(1) + "T02:00:00Z")]
a3 = wq.last_actions(cb3)["9701"]; a3b = wq.last_actions(cb3b)["9701"]
check("CB3 a CARD-BACK that did not go through (ok false), or whose time is not in the register's form, releases nothing; a visit with two card rules of "
      "which ONE was handed back still holds under the other",
      wq.card_backs(cb3) == {} and a3["card"] == {"OWNER-AUTH": dd(3)} and "card_back" not in a3 and cb_plan(cb3) == [("HOLD-OPEN-CARD", "OWNER-AUTH")]
      and set(wq.card_backs(cb3b)) == {PAIR} and a3b["card"] == {"OWNER-NO-RULE": dd(3)} and a3b["card_back"] == {"OWNER-AUTH": dd(1)}, (wq.card_backs(cb3), a3, a3b))
LKR = "OWNER-LOOKUP-NONE-1205"
cb4 = [cbl("CARD", D(3) + "T01:00:00Z", visit="9711", pid="9710", rule=LKR), cbl("CARD", D(3) + "T01:00:00Z", visit="9721", pid="9720", rule=LKR),
       cbl("CARD-BACK", D(1) + "T02:00:00Z", visit="9711", pid="9710", rule=LKR)]
cb4b = cb4 + [cbl("CARD", D(2) + "T01:00:00Z", visit="9712", pid="9710", rule=LKR)]      # another visit of chart 9710 whose look-up card is still out
cb4c = cb4 + [cbl("CARD", D(0) + "T01:00:00Z", visit="9711", pid="9710", rule=LKR)]      # the card that was handed back, made again
def cb_lookup(lines):      # the planner's rule for a visit of chart 9710 that waits on the insurance look-up (the row of LK9)
    q_ = wq.build({"aging": {"asof": TODAY.isoformat(), "rows": [dict(ag("9713", "9710", "WRITE OFF", NOSEC, dos=D(120), paid_by="FLO02"), paid_on=D(80))]},
                   "ended": {"9710": [{"code": "UNI20", "end": dd(400), "first": dd(399), "at": TODAY}]}, "lookup_cards": wq.lookup_card_charts(lines)}, TODAY)
    return [r["rule"] for r in q_["rows"]]
check("CB4 (the planner's half) lookup_card_charts drops a chart whose INSURANCE LOOK-UP card was handed back - its look-up rows are no longer held; the chart "
      "is still held by another visit's look-up card, and again once the card is made again",
      wq.lookup_card_charts(cb4[:2]) == {"9710": dd(3), "9720": dd(3)} and wq.lookup_card_charts(cb4) == {"9720": dd(3)}
      and wq.lookup_card_charts(cb4b) == {"9710": dd(2), "9720": dd(3)} and wq.lookup_card_charts(cb4c) == {"9710": dd(0), "9720": dd(3)}
      and cb_lookup(cb4[:2]) == ["HOLD-OPEN-CARD"] and cb_lookup(cb4) == ["LOOKUP-DEAD-SECONDARY-1205"],
      (wq.lookup_card_charts(cb4), wq.lookup_card_charts(cb4b), wq.lookup_card_charts(cb4c), cb_lookup(cb4[:2]), cb_lookup(cb4)))
_proof = dict(insbal=0.0, patbal=0.0, charges=1)
cb5 = [cbl("CARD-BACK", D(1) + "T02:00:00Z", visit="9731"), cbl("PROOF", D(1) + "T02:00:01Z", visit="9731", **_proof),
       cbl("CARD", D(2) + "T01:00:00Z", visit="9732"), cbl("CARD-BACK", D(1) + "T02:00:00Z", visit="9732"), cbl("PROOF", D(1) + "T02:00:01Z", visit="9732", **_proof)]
a5 = wq.last_actions(cb5)
check("CB5 worked_visits ignores CARD-BACK and PROOF lines (a hand-back and a proof read sent nothing: neither makes a visit 'worked', and a worked visit "
      "keeps its first day and its own actions); neither is an action on the visit (no 30-day wait, no try)",
      wq.worked_visits(cb5[:2]) == {} and wq.worked_visits(cb5) == {"9732": {"pid": "9732", "at": D(2), "actions": ["CARD"]}}
      and all(a5[v_]["acted"] is None and a5[v_]["tries"] == 0 for v_ in ("9731", "9732")), (wq.worked_visits(cb5), a5))
_cwd_cb = os.getcwd(); os.chdir(tempfile.mkdtemp(prefix="cb_", dir=TMP)); os.makedirs("registers"); os.makedirs("outbox")      # registers of their own, as C1
T0 = TODAY.isoformat()
cb6 = [cbl("CARD", T0 + "T01:00:00Z", visit="9741", rule="OWNER-NO-RULE"),
       cbl("CARD-BACK", T0 + "T02:00:00Z", visit="9741", rule="OWNER-NO-RULE", to="claude", now="STATUS-BY-NEED-1110", note_at=T0 + "T01:30:00Z")]
open("registers/work_queue_act_2026-11-26T0800Z.jsonl", "w").write("".join(json.dumps(e_) + "\n" for e_ in cb4 + cb6))      # the look-up lines of CB4 too (older days)
cbr = wq.act_lines(["registers"]); a6 = wq.last_actions(cbr)["9741"]
made_today = {(str(e_.get("visit")), e_.get("rule")) for e_ in cbr if e_.get("action") == "CARD" and e_.get("ok") and wq._date(e_.get("at")) == TODAY}
check("CB6 (the planner's half) a card made today and handed back today: the register read keeps both lines and the hold is over the same day ('card' "
      "empty, 'card_back' today) - while the day's CARD lines still say ONE card was made today (what the actor's 15-a-day count is taken from)",
      len(cbr) == len(cb4) + 2 and a6["card"] == {} and a6["card_back"] == {"OWNER-NO-RULE": TODAY} and made_today == {("9741", "OWNER-NO-RULE")}, (len(cbr), a6, made_today))
# The ACTOR's half of CB4 and CB6 (switched on with the stale-card sweep, as the planner's builder wrote them out): the actor's start reads the hand-backs -
# Actor.__init__ keeps the lines once, counts `cards_today` from the day's ok CARD lines and leaves the pairs of wq.card_backs out of `lookup_cards`.
# This folder's register holds the lines they need (cb4 + cb6 above).
a_cb = act.Actor(act.parse(["--registers", "registers", "--repo", "/nonexistent", "--stamp", "2026-11-26T0930Z"]), out=lambda *x_: None)
check("CB4 (the actor's half) Actor.lookup_cards drops the chart whose INSURANCE LOOK-UP card was handed back", a_cb.lookup_cards == {"9720": "9721"}, a_cb.lookup_cards)
o_cb = run([qrow("9742", "9742", "OWNER-NO-RULE")], "--live", "--board-file", "outbox/board_cb6.json", "--max-cards-day", "1")
check("CB6 (the actor's half) a card made today and handed back today still counts toward the day's cards: Actor.cards_today == 1, and with "
      "--max-cards-day 1 a second visit gets no card",
      a_cb.cards_today == 1 and not any(l_.startswith("CARD v9742") for l_ in o_cb) and "the day's card cap" in o_cb[-1]
      and not os.path.exists("outbox/board_cb6.json"), (a_cb.cards_today, o_cb))
os.chdir(_cwd_cb)

# ------------------------------------------------------------------ CB7, G, CH, SW. William 12/9/2026: the evening hand-back (work_queue_act.py --stale-cards)
# The queue takes back the cards it no longer needs him for. Invented charts (9000001...) and visits (8290001...); every queue card's text is made by
# the actor itself (Actor.card), so a fixture cannot drift from the actor's wording; no patient name anywhere (the patient field is the stand-in text).
import contextlib, inspect, io
import facesheets_needed as fn, board_apply as ba
sys.path.append(os.path.join(ROOT, "tools", "mirror")); import phi_gate
_cwd_sw = os.getcwd()
def own_folder(prefix):      # registers and an outbox of their own, as C1: the cards of the checks above do not count
    os.chdir(tempfile.mkdtemp(prefix=prefix, dir=TMP)); os.makedirs("registers"); os.makedirs("outbox")

# CB7 - the hold, the hand-back and the card made again, end to end through the actor's ordinary start
own_folder("cb7_")
cb7_row = qrow("9751", "9751", "OWNER-AUTH", codes=["CO197"], dos=D(100), payer="BCBS"); c7 = act.Actor.card(None, cb7_row)
json.dump({c7["card"]: {"patient": "chart 9751", "dob": "", "amdid": "9751", "status": "claude", "need": c7["need"], "amount": 100.0, "notes": []}}, open("cb7_items.json", "w"))
open("registers/work_queue_act_2026-11-20T0100Z.jsonl", "w").write("".join(json.dumps(e_) + "\n" for e_ in (
    cbl("CARD", D(3) + "T01:00:00Z", visit="9751"), cbl("CARD-BACK", D(1) + "T02:00:00Z", visit="9751", to="claude", now="STATUS-BY-NEED-1110", note_at=D(1) + "T01:30:00Z"))))
o71 = run([dict(cb7_row)], "--live", "--board-file", "outbox/board_cb7.json", "--items", "cb7_items.json"); l71 = lines_of("9751"); f71 = json.load(open("outbox/board_cb7.json"))
o72 = run([dict(cb7_row)], "--live", "--board-file", "outbox/board_cb7.json", "--items", "cb7_items.json")
check("CB7 end to end: a visit whose card was handed back (CARD + CARD-BACK) and whose plan row is OWNER-AUTH again - the actor makes the card AGAIN: a new CARD "
      "line that went into the board file and a hand-back op for the same card id; started again, the card is already on William's turn",
      "CARD v9751 pat9751 OWNER-AUTH" in "\n".join(o71) and [(e_["action"], e_["rule"], e_["ok"]) for e_ in l71] == [("CARD", "OWNER-AUTH", True)]
      and [(o_["id"], o_["set"].get("status")) for o_ in f71["ops"]] == [(c7["card"], "william")] and c7["card"] == "denial-9751-9751"
      and "already on William's turn" in "\n".join(o72) and len(lines_of("9751")) == 1 and len(json.load(open("outbox/board_cb7.json"))["ops"]) == 1, (o71, l71, f71, o72))

# G1 - the e-mail's parser reads every card text the actor can write
OWN_RULES = sorted(r_ for r_, v_ in wq.RULES.items() if v_[0] in ("OWNER", "FOLLOW_UP"))
G1_OWN = dict(secondary="UNI20", days_silent=75, cs_note="pending since the crossover", appeal_sent=D(31), in_force="UHCMA", order="2,1", left_out="FLO02",
              kind="the new charges did not save", ended=D(200), was="LOOKUP-TWO-SECONDARIES-1205")
G1_SHAPES = [dict(amount=161.25, dos=D(100), cpts="99308", payer="BCBS", codes=["PR204"]), dict(amount=161.25, dos=D(100), cpts="99308", payer="BCBS", codes=[]),
             dict(amount=161.25, dos=D(100), cpts="99308 99309", payer="BCBS", codes=["CO45", "PR204"]), dict(amount=161.25, dos=D(100), cpts="", payer="", codes=["PR204"]),
             dict(G1_OWN, amount=161.0, dos="", cpts="99308", payer="BCBS", codes=["PR204"])]
g1_bad = []
for rule_ in OWN_RULES:
    for i_, shape_ in enumerate(G1_SHAPES):
        row_ = qrow("8290100", "9000001", rule_, **shape_); c_ = act.Actor.card(None, row_); p_ = fn.parse_need(c_["need"]); m_ = fn.WQ_ID.match(c_["card"])
        if not (p_ and p_["visit"] == "8290100" and p_["payer"] == (row_["payer"] or "-") and p_["codes"] == row_["codes"] and p_["cpts"] == row_["cpts"].split()
                and p_["dos"] == (row_["dos"] or "?") and p_["amount"] == row_["amount"] and m_ and m_.groups() == ("9000001", "8290100")
                and fn.problem_of(c_["card"], {"need": c_["need"]})["wq"] is True):
            g1_bad.append((rule_, i_ + 1, c_["card"], c_["need"][:110], p_))
c0_ = act.Actor.card(None, qrow("8290100", "", "OWNER-AUTH", **G1_SHAPES[0])); pr0_ = fn.problem_of(c0_["card"], {"need": c0_["need"]})
pk_ = [fn.problem_of(c_["card"], {"need": c_["need"]})["pk"]
       for c_ in (act.Actor.card(None, qrow("8290100", "9000001", "OWNER-CROSSOVER-SILENT-0921", **dict(G1_SHAPES[4], days_silent=n_))) for n_ in (75, 140))]
check("G1 the parser reads the actor: for each of the %d rules of step OWNER / FOLLOW_UP and five row shapes (all filled; no denial code; two procedure and two denial "
      "codes; no procedure code and no payer; no date, whole dollars and the rules' own fields) facesheets_needed.parse_need gives the row's visit, payer, denial "
      "codes, procedure codes, date and dollars back, WQ_ID its chart and visit, problem_of says it is the queue's; a row without a chart number makes "
      "denial-x-<visit> (NO_CHART_ID, not WQ_ID; alone, not the queue's); two ASK THE SECONDARY rows that differ only in the days of silence have one problem key" % len(OWN_RULES),
      len(OWN_RULES) >= 19 and not g1_bad and c0_["card"] == "denial-x-8290100" and bool(fn.NO_CHART_ID.match(c0_["card"])) and not fn.WQ_ID.match(c0_["card"])
      and pr0_["wq"] is False and pr0_["solo"] is True and bool(pk_[0]) and pk_[0] == pk_[1], (g1_bad[:3], c0_["card"], pr0_, pk_))

# G2 - the William cards the actor itself makes are read out of its source: a new one that is not in ACTOR_CARDS fails here
OWN_LIT = r'rule="(OWNER-[A-Z0-9-]+)"'
lits_ = {f_: set(re.findall(OWN_LIT, inspect.getsource(getattr(act.Actor, f_)))) for f_ in ("fix_dx", "hospice", "redate", "cascade", "resend", "secondary")}
check("G2 the actor's own cards: every rule=\"OWNER-...\" literal in work_queue_act.py is in ACTOR_CARDS and nothing else is; the literals inside fix_dx, hospice, "
      "redate and cascade stand under FIX_DX, HOSPICE_GV, REDATE and CASCADE; resend, secondary and hospice call self.cascade( and their entries hold CASCADE_CARDS",
      set(re.findall(OWN_LIT, inspect.getsource(act))) == set().union(*act.ACTOR_CARDS.values())
      and all(lits_[f_] and lits_[f_] <= act.ACTOR_CARDS[s_] for f_, s_ in (("fix_dx", "FIX_DX"), ("hospice", "HOSPICE_GV"), ("redate", "REDATE"), ("cascade", "CASCADE")))
      and lits_["cascade"] == act.CASCADE_CARDS and all("self.cascade(" in inspect.getsource(getattr(act.Actor, f_)) for f_ in ("resend", "secondary", "hospice"))
      and all(act.CASCADE_CARDS <= act.ACTOR_CARDS[s_] for s_ in ("RESEND", "SECONDARY", "HOSPICE_GV")) and act.SWEEP_NEVER <= set().union(*act.ACTOR_CARDS.values()),
      (lits_, sorted(set(re.findall(OWN_LIT, inspect.getsource(act))) ^ set().union(*act.ACTOR_CARDS.values()))))

# G3 - one sentence per back-end rule, and each is the same in the card's note and in the register line
need_s = sorted(r_ for r_, v_ in wq.RULES.items() if v_[1] in ("claude", "run", "payer", "wait") and v_[0] != "FOLLOW_UP")
sent_ = [act.BACK_WORDS.get(r_) for r_ in need_s] + [act.BACK_WORDS.get("ADJUDICATING"), act.BACK_DEFAULT]
check("G3 the sentences: each of the %d rules whose turn is claude / run / payer / wait (not a follow-up) has its BACK_WORDS sentence; every sentence (ADJUDICATING "
      "and BACK_DEFAULT too) is what clean_result leaves of it, is at most 160 long and passes the privacy gate unchanged (redact; no name hint)" % len(need_s),
      all(sent_) and all(s_ == act.clean_result(s_) and len(s_) <= 160 and phi_gate.redact(s_, {}) == s_ and not phi_gate.NAME_HINT.search(s_) for s_ in sent_ if s_)
      and set(act.BACK_WORDS) == set(need_s) | {"ADJUDICATING"},
      ([r_ for r_ in need_s if r_ not in act.BACK_WORDS], [s_ for s_ in sent_ if s_ and (s_ != act.clean_result(s_) or len(s_) > 160 or phi_gate.redact(s_, {}) != s_)]))

# CH1 - step CH: a new card's chart number is read from the row's charge before the card is made
class ChPort(act.Port):      # the stand-in door of CH1: the charge detail answers what the check says (or raises it), and every question is counted
    def __init__(self, answer): self.answer = answer; self.asked = []
    def login(self): pass
    def detail(self, cid):
        self.asked.append(str(cid))
        if isinstance(self.answer, Exception): raise self.answer
        return self.answer
def ch_run(rows, port, *flags):      # a dry start of the actor behind that door -> (what it printed, the cards it made as (card id, chart), its CARD lines' charts)
    json.dump({"planned": D(1) + "T00:00:00Z", "rows": rows}, open("registers/work_queue.json", "w")); out = []
    for p_ in glob.glob("outbox/work_queue_cards_*") + glob.glob("registers/work_queue_act_*_dry.jsonl"): os.remove(p_)
    act.Actor(act.parse(["--registers", "registers", "--repo", "/nonexistent", "--stamp", "2026-11-26T0900Z"] + list(flags)), port=port, out=out.append).run()
    cards = [(c_["card"], c_["pid"]) for p_ in glob.glob("outbox/work_queue_cards_*") for c_ in json.load(open(p_))["cards"]]
    return out, cards, [json.loads(l_)["pid"] for p_ in glob.glob("registers/work_queue_act_*_dry.jsonl") for l_ in open(p_) if json.loads(l_)["action"] == "CARD"]
own_folder("ch1_")
PAT7 = '<patient id="pat9000007"/>'
open("registers/work_queue_act_2026-11-20T0100Z.jsonl", "w").write(json.dumps(dict(cbl("CARD", D(3) + "T01:00:00Z", visit="8291006", rule="OWNER-NO-RULE"), pid="")) + "\n")
ch_a = ChPort(PAT7); r_a = ch_run([qrow("8291001", "", "OWNER-NO-RULE", charge="7829101")], ch_a)
ch_b = ChPort(RuntimeError("no answer")); r_b = ch_run([qrow("8291002", "", "OWNER-NO-RULE", charge="7829102")], ch_b)
ch_c = ChPort("<PPMDResults><Results/></PPMDResults>"); r_c = ch_run([qrow("8291003", "", "OWNER-NO-RULE", charge="7829103")], ch_c)
ch_d = ChPort(PAT7); r_d = ch_run([qrow("8291004", "", "OWNER-NO-RULE")], ch_d)
ch_e = ChPort(PAT7); r_e = ch_run([qrow("8291005", "9000008", "OWNER-NO-RULE", charge="7829105")], ch_e)
ch_f = ChPort(PAT7); r_f = ch_run([qrow("8291006", "", "OWNER-NO-RULE", charge="7829106")], ch_f)                           # its card is already out
ch_g = ChPort(PAT7); r_g = ch_run([qrow("8291007", "", "OWNER-NO-RULE", charge="7829107")], ch_g, "--max-cards-day", "0")   # the day's cards are used up
check("CH1 the chart number of a new card (step CH): an OWNER row without a chart number and with a charge has it read from the charge detail - the card is "
      "denial-<chart>-<visit> and the CARD line carries the chart; the read raises, or names no patient, or the row has no charge: denial-x-<visit> as before; "
      "a row that has its chart number, and a row that gets no card (already out, the day's cards used up), ask nothing",
      r_a[1:] == ([("denial-9000007-8291001", "9000007")], ["9000007"]) and ch_a.asked == ["7829101"] and any(l_.startswith("CARD v8291001 pat9000007 ") for l_ in r_a[0])
      and r_b[1:] == ([("denial-x-8291002", "")], [""]) and ch_b.asked == ["7829102"] and r_c[1:] == ([("denial-x-8291003", "")], [""]) and ch_c.asked == ["7829103"]
      and r_d[1:] == ([("denial-x-8291004", "")], [""]) and ch_d.asked == [] and r_e[1:] == ([("denial-9000008-8291005", "9000008")], ["9000008"]) and ch_e.asked == []
      and r_f[1:] == ([], []) and ch_f.asked == [] and "already on William's turn" in "\n".join(r_f[0]) and r_g[1:] == ([], []) and ch_g.asked == [] and "the day's card cap" in r_g[0][-1],
      (r_a, ch_a.asked, r_b, r_c, r_d, ch_d.asked, r_e, ch_e.asked, r_f, ch_f.asked, r_g, ch_g.asked))

# SW - the sweep. Each check in a folder of its own; sweep() (beside run) writes the plan (planned today 09:00Z) and the board read (09:30Z) and starts it.
SWREG = "registers/work_queue_act_2026-11-26T0930Z.jsonl"; ASOF = D(0) + "T09:30:00Z"; MADE = D(3) + "T01:00:00Z"; BACK_END = "RESEND-NOT-ON-FILE-1110"
TAIL_BACK = "The card comes back only if a rule needs your answer again."; TAIL_DONE = ". Press Reopen if that is wrong."
REPAIRED = "the card was already handed back: register line repaired"
def sw_put(*lines): open("registers/work_queue_act_2026-11-20T0100Z.jsonl", "a").write("".join(json.dumps(e_) + "\n" for e_ in lines))      # act lines with their own `at`
def sw_reg(): return [json.loads(l_) for l_ in open(SWREG)] if os.path.exists(SWREG) else []      # what the sweep itself wrote into the register
def sw_ops(path): return json.load(open(path))["ops"] if os.path.exists(path) else None
def sw_card(visit, pid, rule="OWNER-AUTH", status="william", amount=161.0, line=True):
    """ONE queue card as the actor makes it and its CARD line (made three days ago) -> (card id, the card as the board read holds it)."""
    c_ = act.Actor.card(None, qrow(visit, pid, rule, payer="BCBS", dos=D(100), cpts="99308", codes=["PR204"], amount=amount))
    if line: sw_put(cbl("CARD", MADE, visit=visit, pid=pid, rule=rule, dollars=amount))
    return c_["card"], {"patient": "chart %s" % pid, "dob": "", "amdid": pid, "status": status, "ask": "decision", "need": c_["need"], "why": c_["why"], "amount": amount,
                        "created": MADE, "stateAt": MADE, "notes": [{"who": "Claude", "text": "Work queue 2026-11-20T0100Z: " + c_["why"], "at": MADE}]}
def back_note(rule): return fn.SWEEP_BACK + act.BACK_WORDS[rule] + " (%s). " % rule + TAIL_BACK
def backs_of(o_): return [l_ for l_ in o_ if l_.startswith(("BACK ", "WOULD BACK "))]
class SwPort(act.Port):      # the real door (the stand-in AdvancedMD behind it) that counts its log-ins and reads; `fail`: the visits whose read raises
    def __init__(self, fail=()): self.logins = 0; self.reads = []; self.fail = set(fail)
    def login(self): self.logins += 1
    def history(self, pid, vid):
        self.reads.append(str(vid))
        if str(vid) in self.fail: raise RuntimeError("Patient %s is locked by another user" % ", ".join(("INVENTED", "PERSON")))      # a fault text that names someone (invented)
        return act.Port.history(self, pid, vid)
class NoPort:                # a door that must stay shut: whatever is asked of it raises
    def __getattr__(self, name): raise AssertionError("the sweep touched AdvancedMD: " + name)
REG_TEXTS = []               # the register files the sweep wrote in these checks (SW21 reads them all)

own_folder("sw1_")
c1, k1 = sw_card("8290001", "9000003", "OWNER-CROSSOVER-SILENT-0921")
k1["notes"] += [{"who": "William", "text": "I asked them on the portal last week", "at": D(2) + "T15:00:00Z"}, {"who": "Claude", "text": "Noted on the claim - thank you.", "at": D(2) + "T23:00:00Z"}]
rc1, o1 = sweep([qrow("8290001", "9000003", "STATUS-SECONDARY-1205")], {c1: k1}, "--live", "--board-file", "outbox/board_sw1.json")
f1 = json.load(open("outbox/board_sw1.json")) if os.path.exists("outbox/board_sw1.json") else {}; r1 = sw_reg(); REG_TEXTS.append(open(SWREG).read() if r1 else "")
a1 = {c1: json.loads(json.dumps(k1))}; ba.apply_file(a1, f1, ASOF); b1 = fn.build({c1: k1}, f1); h1 = wq.last_actions(wq.act_lines(["registers"])).get("8290001") or {}
check("SW1 to Claude: a queue card on his turn whose visit the plan gives to the Sunday claim status - the board file holds ONE update op (status claude, one note of "
      "Claude's: the opening, the rule's sentence, the rule id, 'The card comes back only if ...', stamped with the board read) and the register ONE CARD-BACK line "
      "(to claude, now the rule, note_at); with the file applied the card is on Claude's turn and not named 'unanswered'; the open-card hold is over",
      rc1 == 0 and f1.get("asof") == ASOF and f1.get("ops") == [{"op": "update", "collection": "items", "id": c1, "set": {"status": "claude"},
                                                                 "append": {"notes": [{"who": "Claude", "text": back_note("STATUS-SECONDARY-1205"), "at": ASOF}]}}]
      and len(r1) == 1 and {k_: r1[0].get(k_) for k_ in ("stamp", "visit", "pid", "action", "rule", "dollars", "result", "ok", "live", "to", "now", "note_at")}
      == {"stamp": "2026-11-26T0930Z", "visit": "8290001", "pid": "9000003", "action": "CARD-BACK", "rule": "OWNER-CROSSOVER-SILENT-0921", "dollars": 161.0,
          "result": act.BACK_WORDS["STATUS-SECONDARY-1205"], "ok": True, "live": True, "to": "claude", "now": "STATUS-SECONDARY-1205", "note_at": ASOF}
      and ba.turn_of(a1[c1]) == "claude" and c1 not in [x_["card"] for x_ in b1["checks"]["unanswered"]] and h1.get("card") == {} and "OWNER-CROSSOVER-SILENT-0921" in (h1.get("card_back") or {})
      and backs_of(o1) == ["BACK v8290001 pat9000003 OWNER-CROSSOVER-SILENT-0921 $161.00 -> Claude: %s (STATUS-SECONDARY-1205)" % act.BACK_WORDS["STATUS-SECONDARY-1205"]]
      and o1[-1].startswith("RESULT stale_cards 2026-11-26T0930Z LIVE: 1 queue cards on his turn; handed back 1 (1 to Claude $161.00, 0 closed $0.00); kept 0; sent again 0; ")
      and o1[-1].endswith("-> outbox/board_sw1.json | " + SWREG), (o1, f1, r1, h1))

own_folder("sw2_"); b2 = {}; rows2 = []
for i_, (card_rule_, plan_) in enumerate([("OWNER-AUTH", dict(rule="OWNER-AUTH")), ("OWNER-AUTH", dict(rule="OWNER-RECORDS")), ("OWNER-AUTH", dict(rule="HOLD-OPEN-CARD", was="OWNER-AUTH")),
                                          ("OWNER-AUTH", dict(rule="HOLD-FLO99-0922")), ("OWNER-APPEAL", dict(rule="FOLLOWUP-APPEAL-1126", appeal_sent=D(31))),
                                          ("OWNER-AUTH", dict(rule="LIST-PAID-NO-MATCH")), ("OWNER-AUTH", None)]):
    v_ = str(8290021 + i_); cid_, card_ = sw_card(v_, "9000004", card_rule_); b2[cid_] = card_
    rows2.append(qrow(v_, "9000004", **plan_) if plan_ else dict(qrow(v_, "9000004", BACK_END), rule="NEW-RULE-9999"))      # the last: a rule id the table does not know
rc2, o2 = sweep(rows2, b2, "--live", "--board-file", "outbox/board_sw2.json")
check("SW2 kept by the plan: the plan's row is his (OWNER - the card's own rule or another), HOLD-OPEN-CARD, another hold, a follow-up, a LIST row, or carries a rule "
      "id the table does not know - no op, no board file, no register line",
      rc2 == 0 and not backs_of(o2) and not os.path.exists("outbox/board_sw2.json") and sw_reg() == []
      and "7 queue cards on his turn; handed back 0 (0 to Claude $0.00, 0 closed $0.00); kept 7 (STILL HIS 6, UNKNOWN RULE 1);" in o2[-1]
      and o2[-1].endswith("-> no board file | no register lines"), o2)

own_folder("sw3_"); b3 = {}
for v_, at_ in (("8290041", D(0) + "T09:00:00Z"), ("8290042", D(0) + "T09:10:00Z"), ("8290043", D(0) + "T08:59:59Z")):      # made at the plan's second, after it, one second before it
    cid_, card_ = sw_card(v_, "9000005", line=False); b3[cid_] = card_; sw_put(cbl("CARD", at_, visit=v_, pid="9000005"))
rc3, o3 = sweep([qrow(v_, "9000005", BACK_END) for v_ in ("8290041", "8290042", "8290043")], b3)
check("SW3 kept - newer than the plan: a card whose CARD line was written at or after the plan's time is not judged by that plan (one second before it: handed back)",
      rc3 == 0 and [l_.split()[2] for l_ in backs_of(o3)] == ["v8290043"] and "kept 2 (CARD AFTER PLAN 2);" in o3[-1], o3)

own_folder("sw4_"); b4 = {}; rows4 = []
for v_, card_rule_, plan_ in (("8290051", "OWNER-NO-RULE", dict(rule="COB-WRONG-PAYER")), ("8290052", "OWNER-NO-ICN", dict(rule="FIX-DX-0914")),
                              ("8290053", "OWNER-NO-ICN", dict(rule="WAIT-ACTED-30D", was="FIX-DX-0914")), ("8290054", "OWNER-AUTH", dict(rule="FIX-DX-0914"))):
    cid_, card_ = sw_card(v_, "9000006", card_rule_); b4[cid_] = card_; rows4.append(qrow(v_, "9000006", **plan_))
rc4, o4 = sweep(rows4, b4)
check("SW4 kept - the actor's own card: OWNER-NO-RULE under a look-up row, OWNER-NO-ICN under the diagnosis fix, and OWNER-NO-ICN under a 30-day wait that wraps "
      "the diagnosis fix stay (the actor made them WHILE it worked that step); another card under the diagnosis fix goes back",
      rc4 == 0 and [l_.split()[2] for l_ in backs_of(o4)] == ["v8290054"] and "kept 3 (ACTOR CARD 3);" in o4[-1], o4)

own_folder("sw5_"); b5 = {}; rows5 = []
for v_, card_rule_, plan_ in (("8290061", "OWNER-REDATE-1004", BACK_END), ("8290062", "OWNER-PAID-LEFT-OUT-1205", "BILL-SECONDARY-1015"),
                              ("8290063", "OWNER-REDATE-1004", None), ("8290064", "OWNER-PAID-LEFT-OUT-1205", None)):
    cid_, card_ = sw_card(v_, "9000007", card_rule_); b5[cid_] = card_
    if plan_: rows5.append(qrow(v_, "9000007", plan_))
sw_put(cbl("WRITE_OFF", D(2) + "T03:00:00Z", visit="8290063", pid="9000007", rule="WO-OLD-1102", code="WOINS"))      # not even the queue's own write-off closes such a card
rc5, o5 = sweep(rows5, b5, "--live", "--board-file", "outbox/board_sw5.json")
check("SW5 never: the RE-DATE NOT FINISHED and PLAN IN FORCE cards (he checks a chart the back end could not finish) are never handed back - under a back-end row "
      "and with no row at all", rc5 == 0 and not backs_of(o5) and "kept 4 (NEVER 4);" in o5[-1] and not os.path.exists("outbox/board_sw5.json") and sw_reg() == [], o5)

own_folder("sw6_")
c61, k61 = sw_card("8290071", "9000008"); k61["notes"].append({"who": "William", "text": "please look at the remit again", "at": D(1) + "T15:00:00Z"})
c62, k62 = sw_card("8290072", "9000008"); k62["notes"] += [{"who": "William", "text": "please look at the remit again", "at": D(1) + "T15:00:00Z"},
                                                           {"who": "Claude", "text": "Twin card %s added on the same AMD chart (a different work item)." % c61, "at": D(1) + "T23:00:00Z"}]
rc6, o6 = sweep([qrow(v_, "9000008", BACK_END) for v_ in ("8290071", "8290072")], {c61: k61, c62: k62}, "--live", "--board-file", "outbox/board_sw6.json")
check("SW6 his note: a card whose newest note is William's own is not handed back - a line names it - and a twin note that is newer than his note does not hide that",
      rc6 == 0 and all(("HIS NOTE %s: his own note is the newest - read it" % c_) in o6 for c_ in (c61, c62)) and not backs_of(o6) and "kept 2 (HIS NOTE 2);" in o6[-1]
      and not os.path.exists("outbox/board_sw6.json") and sw_reg() == [], o6)

own_folder("sw7_")
c71, k71 = sw_card("8290031", "9000009", line=False)                                                               # a queue-shaped id with no CARD line
c72, k72 = sw_card("8290032", "9000009"); k72["need"] = "Please call the payer about this claim and say what they answered."      # the ask was rewritten by hand
c73, k73 = sw_card("8290033", "", line=False); sw_put(dict(cbl("CARD", MADE, visit="8290033"), pid=""))               # the queue could not read the chart: denial-x-<visit>
c74, k74 = sw_card("8290034", "90x09", line=False); sw_put(cbl("CARD", MADE, visit="8290034", pid="90x09"))           # a chart 'number' that is none: an id of another shape
b7 = {"alpha-1": {"patient": "chart 9000009", "dob": "", "amdid": "9000009", "status": "william", "need": "Paste the face sheet.", "amount": 80.0, "notes": []},
      c71: k71, c72: k72, c73: k73, c74: k74}
rc7, o7 = sweep([qrow(v_, "9000009", BACK_END) for v_ in ("8290031", "8290032", "8290033", "8290034")], b7, "--live", "--board-file", "outbox/board_sw7.json")
check("SW7 not the queue's: a hand-written card, a denial-... id with no CARD line, a card whose id has another shape and a queue card whose ask was rewritten are "
      "left alone; a CARD line without a chart number (its card is denial-x-<visit>, on his turn, the visit planned for the back end) is counted 'no chart number'",
      rc7 == 0 and c73 == "denial-x-8290033" and not backs_of(o7) and not os.path.exists("outbox/board_sw7.json") and sw_reg() == []
      and "1 queue cards on his turn; handed back 0 (0 to Claude $0.00, 0 closed $0.00); kept 1 (ask rewritten 1);" in o7[-1]
      and "no card on the read 1; no chart number 1; frozen behind an answered or closed card 0 ->" in o7[-1], o7)

own_folder("sw8_")
c8, k8 = sw_card("8290081", "9000010"); sw_put(cbl("WRITE_OFF", D(2) + "T03:00:00Z", visit="8290081", pid="9000010", rule="WO-OLD-1102", code="WOINS"))
rc8, o8 = sweep([], {c8: k8}, "--live", "--board-file", "outbox/board_sw8.json"); f8 = sw_ops("outbox/board_sw8.json"); r8 = sw_reg(); REG_TEXTS.append(open(SWREG).read() if r8 else "")
s8 = "the run wrote this visit off on %s (WOINS)" % D(2)
check("SW8 written off: the plan has no row for the visit and the queue's own write-off line follows the card - status done, the note says which day and code and "
      "'Press Reopen if that is wrong', the CARD-BACK line says to done (SETTLED)",
      rc8 == 0 and f8 == [{"op": "update", "collection": "items", "id": c8, "set": {"status": "done"}, "append": {"notes": [{"who": "Claude", "text": fn.SWEEP_DONE + s8 + TAIL_DONE, "at": ASOF}]}}]
      and [(e_["action"], e_["rule"], e_["to"], e_["now"], e_["result"], e_["note_at"]) for e_ in r8] == [("CARD-BACK", "OWNER-AUTH", "done", "SETTLED", s8, ASOF)]
      and backs_of(o8) == ["BACK v8290081 pat9000010 OWNER-AUTH $161.00 -> done: " + s8] and "handed back 1 (0 to Claude $0.00, 1 closed $161.00); kept 0;" in o8[-1], (o8, f8, r8))

own_folder("sw9_"); b9 = {}
charge("7829201", "9000011", "8290201", insbal=0.0, patbal=0.0); charge("7829202", "9000012", "8290202", insbal=40.0); charge("7829203", "9000013", "8290203", insbal=0.0, patbal=15.0)
for v_, p_, amt_ in (("8290201", "9000011", 50.0), ("8290202", "9000012", 60.0), ("8290203", "9000013", 70.0), ("8290204", "9000014", 80.0)):      # 8290204: AdvancedMD answers no charge
    cid_, card_ = sw_card(v_, p_, amount=amt_); b9[cid_] = card_
rc9a, o9a = sweep([], b9, port=NoPort())                                                     # nothing known, no --proofs
p9b = SwPort(); rc9b, o9b = sweep([], b9, "--proofs", "--max-proof", "1", port=p9b)          # one read: the largest
p9c = SwPort(); rc9c, o9c = sweep([], b9, "--proofs", "--live", "--board-file", "outbox/board_sw9.json", port=p9c); f9 = sw_ops("outbox/board_sw9.json"); r9 = sw_reg()
REG_TEXTS.append(open(SWREG).read() if r9 else ""); pr9 = {e_["visit"]: e_ for e_ in r9 if e_["action"] == "PROOF"}; bk9 = [e_ for e_ in r9 if e_["action"] == "CARD-BACK"]
s9 = "AdvancedMD shows no balance on this visit (read %s)" % wq._date((pr9.get("8290201") or {}).get("at"))
own_folder("sw9b_")
charge("7829205", "9000015", "8290205", insbal=0.0, patbal=0.0)
c95, k95 = sw_card("8290205", "9000015", amount=90.0); c96, k96 = sw_card("8290206", "9000016", amount=40.0)
p9d = SwPort(fail={"8290206"}); rc9d, o9d = sweep([], {c95: k95, c96: k96}, "--proofs", port=p9d)      # the second read raises
class NoLogin(SwPort):
    def login(self): raise OSError("no session for INVENTED")
p9e = NoLogin(); rc9e, o9e = sweep([], {c95: k95, c96: k96}, "--proofs", port=p9e)
check("SW9 proof: no plan row and nothing known - kept NO PROOF. With --proofs the visit is read in AdvancedMD: both balances 0 and one charge = a PROOF line and "
      "done; an insurance balance = kept OWED; only a patient balance = kept PATIENT BALANCE; no charge in the answer = kept NOT FOUND; a read (or the log-in) that "
      "raises = 'PROOF reads skipped', the cards stay and no word of the error's text is printed; --max-proof 1 reads one visit, the largest",
      rc9a == 0 and not backs_of(o9a) and "kept 4 (NO PROOF 4);" in o9a[-1] and "proof reads 0;" in o9a[-1]
      and rc9b == 0 and p9b.reads == ["8290204"] and p9b.logins == 1 and "PROOF v8290204 pat9000014: insurance 0.00 patient 0.00 charges 0" in o9b and "proof reads 1;" in o9b[-1]
      and "kept 4 (NO PROOF 3, NOT FOUND 1);" in o9b[-1] and not backs_of(o9b)
      and rc9c == 0 and p9c.reads == ["8290204", "8290203", "8290202", "8290201"] and p9c.logins == 1 and [e_["action"] for e_ in r9] == ["PROOF"] * 4 + ["CARD-BACK"]
      and [(pr9[v_]["insbal"], pr9[v_]["patbal"], pr9[v_]["charges"], pr9[v_]["dollars"], pr9[v_]["result"]) for v_ in ("8290201", "8290202", "8290203", "8290204")]
      == [(0.0, 0.0, 1, 0.0, "insbal 0.00 patbal 0.00 charges 1"), (40.0, 0.0, 1, 40.0, "insbal 40.00 patbal 0.00 charges 1"), (0.0, 15.0, 1, 0.0, "insbal 0.00 patbal 15.00 charges 1"),
          (0.0, 0.0, 0, 0.0, "insbal 0.00 patbal 0.00 charges 0")]
      and [(e_["visit"], e_["to"], e_["now"], e_["result"]) for e_ in bk9] == [("8290201", "done", "SETTLED", s9)]
      and f9 == [{"op": "update", "collection": "items", "id": "denial-9000011-8290201", "set": {"status": "done"}, "append": {"notes": [{"who": "Claude", "text": fn.SWEEP_DONE + s9 + TAIL_DONE, "at": ASOF}]}}]
      and "kept 3 (" in o9c[-1] and all(x_ in o9c[-1] for x_ in ("OWED 1", "PATIENT BALANCE 1", "NOT FOUND 1", "handed back 1 (0 to Claude $0.00, 1 closed $50.00)", "proof reads 4;"))
      and rc9d == 0 and p9d.reads == ["8290205", "8290206"] and "PROOF reads skipped after 1: RuntimeError" in o9d and [l_.split()[2] for l_ in backs_of(o9d)] == ["v8290205"]
      and "kept 1 (NO PROOF 1);" in o9d[-1] and "proof reads 1;" in o9d[-1]
      and rc9e == 0 and p9e.reads == [] and "PROOF reads skipped after 0: OSError" in o9e and "kept 2 (NO PROOF 2);" in o9e[-1] and not backs_of(o9e)
      and not any("INVENTED" in l_ or "locked" in l_ or "session" in l_ for l_ in o9d + o9e), (o9a[-1:], p9b.reads, o9b, p9c.reads, o9c, r9, f9, o9d, o9e))

own_folder("sw10_")
c10, k10 = sw_card("8290101", "9000030"); rc10, o10 = sweep([qrow("8290101", "9000030", BACK_END)], {c10: k10}, "--live", "--board-file", "outbox/board_sw10.json", port=NoPort())
check("SW10 no read unasked: without --proofs the sweep never goes through the AdvancedMD door - with a door whose every method raises it still returns 0, "
      "keeps the cards no list can close and hands back the one the plan takes", rc9a == 0 and rc10 == 0 and len(sw_ops("outbox/board_sw10.json") or []) == 1 and len(sw_reg()) == 1, (o9a, o10))

def sw_lists(ag_asof=None, ag_rows=None, ag_errors=None, wd_asof=None, wd=None):      # the two list snapshots of the workspace, as the sweep reads them
    json.dump({"asof": ag_asof or D(1), "rows": [ag("8299999", "9000099", "WAIT", "sent 0-30 days ago - inside normal adjudication")] if ag_rows is None else ag_rows,
               "errors": ag_errors or []}, open("aging_latest.json", "w"))
    json.dump({"asof": wd_asof or D(1), "visits": [{"visitid": v_, "status": s_} for v_, s_ in (wd or {}).items()]}, open("working_denials_latest.json", "w"))
own_folder("sw11_")
c111, k111 = sw_card("8290111", "9000017"); c112, k112 = sw_card("8290112", "9000017")
def sw11(**kw): sw_lists(wd={"8290111": "WRITTEN-OFF", "8290112": "RESOLVED"}, **kw); return sweep([], {c111: k111, c112: k112})[1]
kept11 = lambda o_: not backs_of(o_) and "kept 2 (NO PROOF 2);" in o_[-1]
o11 = sw11(); s11 = "the denials list shows it written off with no balance (read %s)" % D(1)
check("SW11 the denials list: status WRITTEN-OFF, the list read after the card's day and the visit not in a usable ageing read = done; RESOLVED alone closes nothing; "
      "the ageing read with errors, or 11 days old (10 still counts), or empty, or holding the visit, or the denials list read on the card's day = kept",
      backs_of(o11) == ["WOULD BACK v8290111 pat9000017 OWNER-AUTH $161.00 -> done: " + s11] and "kept 1 (NO PROOF 1);" in o11[-1]
      and kept11(sw11(ag_errors=["chart 9000098: no answer"])) and kept11(sw11(ag_asof=D(11))) and len(backs_of(sw11(ag_asof=D(10)))) == 1 and kept11(sw11(ag_rows=[]))
      and kept11(sw11(ag_rows=[ag("8290111", "9000017", "CORRECT & RESEND", "sent 61-90 days ago, no answer")])) and kept11(sw11(wd_asof=D(3))), o11)

own_folder("sw12_"); b12 = {}
for v_ in ("8290121", "8290122", "8290123"):
    cid_, card_ = sw_card(v_, "9000018"); b12[cid_] = card_
WAITS = "sent 0-30 days ago - inside normal adjudication"
sw_lists(ag_rows=[ag("8290121", "9000018", "WAIT", WAITS), ag("8290122", "9000018", "WAIT", WAITS), ag("8290123", "9000018", "WAIT", WAITS),
                  ag("8290123", "9000018", "CORRECT & RESEND", "sent 61-90 days ago, no answer")],      # 8290123 stands twice: one of its rows does not wait
         wd={"8290121": "RESUBMITTED", "8290122": "OPEN", "8290123": "RESUBMITTED"})
rc12, o12 = sweep([], b12, "--live", "--board-file", "outbox/board_sw12.json"); f12 = sw_ops("outbox/board_sw12.json") or []; r12 = sw_reg(); REG_TEXTS.append(open(SWREG).read() if r12 else "")
check("SW12 back with the payer: no plan row, the ageing list (read after the card) says WAIT for every row of the visit and the denials list RESUBMITTED = to "
      "Claude, now ADJUDICATING; the denials list OPEN, or one ageing row of the visit that does not wait = kept",
      rc12 == 0 and [(o_["id"], o_["set"], o_["append"]["notes"][0]["text"]) for o_ in f12] == [("denial-9000018-8290121", {"status": "claude"}, back_note("ADJUDICATING"))]
      and [(e_["visit"], e_["to"], e_["now"]) for e_ in r12] == [("8290121", "claude", "ADJUDICATING")] and "kept 2 (NO PROOF 2);" in o12[-1], (o12, f12, r12))

own_folder("sw13_"); b13 = {}; V13 = ("8290131", "8290132", "8290133", "8290134")
sw_put(cbl("RESEND", D(5) + "T01:00:00Z", visit="8290133", pid="9000019", rule=BACK_END))                       # acted on BEFORE its card was made
for v_ in V13:
    cid_, card_ = sw_card(v_, "9000019"); b13[cid_] = card_
sw_put(cbl("WRITE_OFF", D(2) + "T03:00:00Z", visit="8290131", pid="9000019", rule="WO-OLD-1102", code="WOINS"), cbl("RESEND", D(2) + "T03:00:00Z", visit="8290132", pid="9000019", rule=BACK_END))
open("registers/rebill_log.jsonl", "w").write(json.dumps({"at": D(1) + "T01:00:00Z", "visit": "8290134", "charge": "7829134", "seq": 1, "status": 204, "by": "x"}) + "\n")
rc13, o13 = sweep([qrow(v_, "9000019", "WAIT-ACTED-30D", was=BACK_END) for v_ in V13], b13); w13 = {l_.split()[2]: l_.split(" -> ")[1] for l_ in backs_of(o13)}
check("SW13 the 30-day wait: a write-off after the card = done; a resend after the card (the act register's line, or the rebill log's day) = to Claude; only an "
      "action from before the card was made = kept (that wait is not about this card)",
      rc13 == 0 and w13 == {"v8290131": "done: the run wrote this visit off on %s (WOINS)" % D(2), "v8290132": "Claude: %s (WAIT-ACTED-30D)" % act.BACK_WORDS["WAIT-ACTED-30D"],
                            "v8290134": "Claude: %s (WAIT-ACTED-30D)" % act.BACK_WORDS["WAIT-ACTED-30D"]} and "kept 1 (ACTED BEFORE CARD 1);" in o13[-1], o13)

own_folder("sw14_")
c14, k14 = sw_card("8290141", "9000020"); rows14 = [qrow("8290141", "9000020", BACK_END)]
sweep(rows14, {c14: k14}, "--live", "--board-file", "outbox/board_sw14.json"); t14 = open("outbox/board_sw14.json").read() if os.path.exists("outbox/board_sw14.json") else ""; n14 = len(sw_reg())
rc14, o14 = sweep(rows14, {c14: k14}, "--live", "--board-file", "outbox/board_sw14.json")
check("SW14 twice: the same start again with the file of the first writes no new op and no new line",
      n14 == 1 and len(json.loads(t14 or "{}").get("ops") or []) == 1 and rc14 == 0 and open("outbox/board_sw14.json").read() == t14 and len(sw_reg()) == 1 and not backs_of(o14)
      and "0 queue cards on his turn; handed back 0 (0 to Claude $0.00, 0 closed $0.00); kept 0; sent again 0; reopened by him 0; repaired 0; parked cards closed 0;" in o14[-1], o14)

own_folder("sw15_")
c15, k15 = sw_card("8290151", "9000021"); rows15 = [qrow("8290151", "9000021", BACK_END)]; T15 = D(1) + "T09:30:00Z"
sweep(rows15, {c15: k15}, "--live", "--board-file", "outbox/board_sw15a.json", asof=T15, planned=D(1) + "T09:00:00Z"); op15 = sw_ops("outbox/board_sw15a.json") or []      # yesterday evening
rc15b, o15b = sweep(rows15, {c15: k15}, "--live", "--board-file", "outbox/board_sw15b.json")      # this evening the board still shows the card on his turn, without the note
k15r = dict(k15, notes=k15["notes"] + [n_ for o_ in op15 for n_ in o_["append"]["notes"]])        # ... or WITH the note and on his turn: he pressed Reopen
rc15c, o15c = sweep(rows15, {c15: k15r}, "--live", "--board-file", "outbox/board_sw15c.json")
check("SW15 again / reopened: the register has the CARD-BACK and the card is still on his turn without the note (that file never reached the board) - the SAME op "
      "once more, text and time identical, and no new line; the note is on the card and it is on his turn (he pressed Reopen) - nothing, never fought",
      len(op15) == 1 and op15[0]["append"]["notes"][0]["at"] == T15 and rc15b == 0 and sw_ops("outbox/board_sw15b.json") == op15 and len(sw_reg()) == 1
      and "0 queue cards on his turn; handed back 0" in o15b[-1] and "sent again 1; reopened by him 0;" in o15b[-1] and [l_.split()[:3] for l_ in o15b[:-1]] == [["AGAIN", "v8290151", "pat9000021"]]
      and rc15c == 0 and not os.path.exists("outbox/board_sw15c.json") and len(sw_reg()) == 1 and "sent again 0; reopened by him 1;" in o15c[-1] and len(o15c) == 1, (op15, o15b, o15c))

own_folder("sw16_"); T16 = D(1) + "T09:30:00Z"
c161, k161 = sw_card("8290161", "9000022", status="claude"); k161["notes"].append({"who": "Claude", "text": back_note(BACK_END), "at": T16})      # moved by the sweep, its register line lost
c162, k162 = sw_card("8290162", "9000022", status="claude"); k162["notes"].append({"who": "Claude", "text": back_note(BACK_END), "at": T16})      # handed back, then made AGAIN:
sw_put(cbl("CARD-BACK", D(1) + "T09:31:00Z", visit="8290162", pid="9000022", to="claude", now=BACK_END, note_at=T16), cbl("CARD", D(1) + "T12:00:00Z", visit="8290162", pid="9000022"))      # its new file has not reached the board
c163, k163 = sw_card("8290163", "9000022", status="done"); k163["notes"].append({"who": "Claude", "text": fn.SWEEP_DONE + "the run wrote this visit off on %s (WOINS)" % D(2) + TAIL_DONE, "at": T16})
b16 = {c161: k161, c162: k162, c163: k163}; rows16 = [qrow(v_, "9000022", BACK_END) for v_ in ("8290161", "8290162")]
rc16, o16 = sweep(rows16, b16, "--live", "--board-file", "outbox/board_sw16.json"); r16 = sw_reg(); REG_TEXTS.append(open(SWREG).read() if r16 else "")
rc16b, o16b = sweep(rows16, b16, "--live", "--board-file", "outbox/board_sw16.json")
check("SW16 repair: the card is off his turn with the sweep's note the newest and the register has no CARD-BACK for it - the line is written (now REPAIR, note_at the "
      "note's time, to claude - or done for a closed card), no op; a second start writes nothing more. NOT repaired: CARD, a CARD-BACK with that note_at, then a "
      "newer CARD (the card was made again and its file has not reached the board) - no line, the new hold stands",
      rc16 == 0 and [(e_["visit"], e_["action"], e_["rule"], e_["to"], e_["now"], e_["note_at"], e_["result"]) for e_ in r16]
      == [("8290161", "CARD-BACK", "OWNER-AUTH", "claude", "REPAIR", T16, REPAIRED), ("8290163", "CARD-BACK", "OWNER-AUTH", "done", "REPAIR", T16, REPAIRED)]
      and not os.path.exists("outbox/board_sw16.json") and "repaired 2;" in o16[-1] and "frozen behind an answered or closed card 1 ->" in o16[-1]
      and rc16b == 0 and len(sw_reg()) == 2 and "repaired 0;" in o16b[-1] and "frozen behind an answered or closed card 1 ->" in o16b[-1]
      and wq.last_actions(wq.act_lines(["registers"]))["8290162"]["card"] == {"OWNER-AUTH": dd(1)}, (o16, r16, o16b))

own_folder("sw17_"); T17 = D(2) + "T09:30:00Z"; b17 = {}
charge("7829172", "9000023", "8290172", insbal=0.0, patbal=0.0)
for v_ in ("8290171", "8290172", "8290173"):      # three cards the sweep handed to Claude two evenings ago
    cid_, card_ = sw_card(v_, "9000023", status="claude"); card_["notes"].append({"who": "Claude", "text": back_note("STATUS-SECONDARY-1205"), "at": T17}); b17[cid_] = card_
    sw_put(cbl("CARD-BACK", D(2) + "T09:31:00Z", visit=v_, pid="9000023", to="claude", now="STATUS-SECONDARY-1205", note_at=T17, result=act.BACK_WORDS["STATUS-SECONDARY-1205"], dollars=161.0))
sw_put(cbl("WRITE_OFF", D(1) + "T03:00:00Z", visit="8290171", pid="9000023", rule="WO-CROSSOVER-0911", code="WOCAID2ND"))
p17 = SwPort(); rc17, o17 = sweep([qrow("8290173", "9000023", "STATUS-SECONDARY-1205")], b17, "--live", "--proofs", "--board-file", "outbox/board_sw17.json", port=p17)
f17 = sw_ops("outbox/board_sw17.json") or []; r17 = sw_reg(); REG_TEXTS.append(open(SWREG).read() if r17 else ""); s17 = "the run wrote this visit off on %s (WOCAID2ND)" % D(1)
h17 = wq.card_backs(wq.act_lines(["registers"]))
check("SW17 parked: a card the sweep handed to Claude whose visit the plan no longer has - the queue's write-off since then closes it (status done, a second "
      "CARD-BACK to done); with --proofs one that no list can close is read (after the cards on his turn) and closed on a zero balance; one the plan still has is left",
      rc17 == 0 and [(o_["id"], o_["set"]) for o_ in f17] == [("denial-9000023-8290171", {"status": "done"}), ("denial-9000023-8290172", {"status": "done"})]
      and f17[0]["append"]["notes"] == [{"who": "Claude", "text": fn.SWEEP_DONE + s17 + TAIL_DONE, "at": ASOF}] and p17.reads == ["8290172"]
      and [(e_["action"], e_["visit"], e_.get("to"), e_.get("now")) for e_ in r17] == [("PROOF", "8290172", None, None), ("CARD-BACK", "8290171", "done", "SETTLED"), ("CARD-BACK", "8290172", "done", "SETTLED")]
      and [h17[(v_, "OWNER-AUTH")]["to"] for v_ in ("8290171", "8290172", "8290173")] == ["done", "done", "claude"]
      and "0 queue cards on his turn; handed back 0 (0 to Claude $0.00, 0 closed $0.00); kept 0;" in o17[-1] and "parked cards closed 2; proof reads 1;" in o17[-1], (o17, f17, r17))

own_folder("sw18_"); F18 = "outbox/board_sw18.json"
c18, k18 = sw_card("8290181", "9000024"); rows18 = [qrow("8290181", "9000024", BACK_END)]
g18 = [sweep(rows18, {}, "--live", "--board-file", F18), sweep(rows18, {c18: k18}, "--live"), sweep(rows18, {c18: k18}, "--live", "--board-file", F18, planned=D(0) + "T02:30:00Z"),
       sweep(rows18, {c18: k18}, "--live", "--board-file", F18, asof="this evening")]
o18 = []; g18.append((act.Actor(act.parse(["--registers", "registers", "--repo", "/nonexistent", "--stamp", "2026-11-26T0930Z", "--stale-cards", "--items", "board_items.json", "--live",
                                           "--board-file", F18]), out=o18.append).stale_cards(), o18))
json.dump({"rows": rows18}, open("registers/work_queue.json", "w")); o18p = []      # a plan that carries no time at all
g18.append((act.Actor(act.parse(["--registers", "registers", "--repo", "/nonexistent", "--stamp", "2026-11-26T0930Z", "--stale-cards", "--items", "board_items.json", "--live",
                                 "--board-file", F18, "--asof", ASOF]), out=o18p.append).stale_cards(), o18p))
rc18ok, o18ok = sweep(rows18, {c18: k18}, planned=D(0) + "T03:30:00Z")      # six hours: the plan still counts (a dry start)
check("SW18 guards: no card read; --live without --board-file; a plan seven hours from the board read (six still counts), or with no time; a board time that cannot "
      "be read, or none - each returns 4 with ONE line 'RESULT stale_cards <stamp>: NOTHING DONE - <why>' and writes no file and no register line",
      [rc_ for rc_, _ in g18] == [4] * 6 and all(len(o_) == 1 and o_[0].startswith("RESULT stale_cards 2026-11-26T0930Z: NOTHING DONE - ") for _, o_ in g18)
      and [o_[0].split("NOTHING DONE - ")[1] for _, o_ in g18] == ["BOARD NOT READ", "--live without --board-file", "PLAN TOO OLD - run work_queue.py first", "no --asof", "no --asof",
                                                                    "PLAN TOO OLD - run work_queue.py first"]
      and not os.path.exists(F18) and not glob.glob("registers/work_queue_act_2026-11-26T0930Z*") and rc18ok == 0 and len(backs_of(o18ok)) == 1, (g18, o18ok))

own_folder("sw19_")
c19, k19 = sw_card("8290191", "9000025"); rc19, o19 = sweep([qrow("8290191", "9000025", BACK_END)], {c19: k19}, "--board-file", "outbox/board_sw19.json")
check("SW19 dry: without --live the lines read WOULD BACK, and no board file and no register file is written",
      rc19 == 0 and o19[:-1] == ["WOULD BACK v8290191 pat9000025 OWNER-AUTH $161.00 -> Claude: %s (%s)" % (act.BACK_WORDS[BACK_END], BACK_END)]
      and o19[-1].startswith("RESULT stale_cards 2026-11-26T0930Z DRY (nothing written): 1 queue cards on his turn; handed back 1 (1 to Claude $161.00, 0 closed $0.00); kept 0;")
      and o19[-1].endswith("-> nothing written") and not os.path.exists("outbox/board_sw19.json") and not glob.glob("registers/work_queue_act_2026-11-26T0930Z*"), o19)

own_folder("sw20_")
c20, k20 = sw_card("8290207", "9000026"); rows20 = [qrow("8290207", "9000026", BACK_END)]; sweep(rows20, {c20: k20}, "--live", "--board-file", "outbox/board_sw20.json")
f20 = json.load(open("outbox/board_sw20.json")) if os.path.exists("outbox/board_sw20.json") else {}; late = {c20: json.loads(json.dumps(k20))}
late[c20]["notes"].append({"who": "William", "text": "wait - I am sending the records tomorrow", "at": D(0) + "T10:00:00Z"})      # he wrote after the board was read
res20 = ba.apply_file(late, f20, D(0) + "T11:00:00Z"); rc20, o20 = sweep(rows20, late, "--live", "--board-file", "outbox/board_sw20b.json")
check("SW20 his later word: the op applied to a board on which his own note is newer than the board read does not change the status - the card stays on his turn "
      "and his note is still the newest; the next start sees its own note on a card on his turn and does not fight it",
      res20.get("stale") == 1 and ba.turn_of(late[c20]) == "william" and fn.last_note(late[c20]).get("who") == "William" and len(late[c20]["notes"]) == 3
      and rc20 == 0 and not os.path.exists("outbox/board_sw20b.json") and len(sw_reg()) == 1 and "sent again 0; reopened by him 1;" in o20[-1], (res20, late, o20))

BACK_KEYS = {"at", "stamp", "visit", "pid", "action", "rule", "dollars", "result", "ok", "live", "to", "now", "note_at"}
PROOF_KEYS = {"at", "stamp", "visit", "pid", "action", "rule", "dollars", "result", "ok", "live", "insbal", "patbal", "charges"}
txt21 = "".join(REG_TEXTS); all21 = [json.loads(l_) for l_ in txt21.splitlines()]
check("SW21 the lines: a CARD-BACK line carries at, stamp, visit, pid, action, rule, dollars, result, ok, live, to, now, note_at and nothing else; a PROOF line the "
      "first ten and insbal, patbal, charges; every line is live and ok; the privacy gate finds nothing in the register text and changes nothing (%d lines of SW1, "
      "SW8, SW9, SW12, SW16, SW17)" % len(all21),
      len(REG_TEXTS) == 6 and all(REG_TEXTS) and {e_["action"] for e_ in all21} == {"CARD-BACK", "PROOF"}
      and all(set(e_) == (BACK_KEYS if e_["action"] == "CARD-BACK" else PROOF_KEYS) and e_["ok"] is True and e_["live"] is True for e_ in all21)
      and {e_["to"] for e_ in all21 if e_["action"] == "CARD-BACK"} == {"claude", "done"}
      and {e_["now"] for e_ in all21 if e_["action"] == "CARD-BACK"} == {"STATUS-SECONDARY-1205", "SETTLED", "ADJUDICATING", "REPAIR"}
      and phi_gate.check(txt21) == [] and phi_gate.redact(txt21, {}) == txt21,
      (len(REG_TEXTS), [(e_["action"], sorted(set(e_) ^ (BACK_KEYS if e_["action"] == "CARD-BACK" else PROOF_KEYS))) for e_ in all21][:6], phi_gate.check(txt21)))

own_folder("sw22_")
c22, k22 = sw_card("8290221", "9000027"); rows22 = [qrow("8290221", "9000027", BACK_END)]; record_ = act.Actor.record
def no_record(self, *a_, **k_): raise OSError("the register cannot be written")
act.Actor.record = no_record
try: sweep(rows22, {c22: k22}, "--live", "--board-file", "outbox/board_sw22.json"); crashed22 = False
except OSError: crashed22 = True
finally: act.Actor.record = record_
f22 = sw_ops("outbox/board_sw22.json") or []; n22 = len(sw_reg()); rc22, o22 = sweep(rows22, {c22: k22}, "--live", "--board-file", "outbox/board_sw22.json"); r22 = sw_reg()
check("SW22 file first: when the register cannot be written the board file already holds the op (the card moves, its line is missing) - and the next start writes "
      "the line (REPAIR) without a second op",
      crashed22 and [(o_["id"], o_["set"]) for o_ in f22] == [(c22, {"status": "claude"})] and n22 == 0 and rc22 == 0 and sw_ops("outbox/board_sw22.json") == f22
      and [(e_["action"], e_["visit"], e_["to"], e_["now"], e_["note_at"]) for e_ in r22] == [("CARD-BACK", "8290221", "claude", "REPAIR", ASOF)] and "repaired 1;" in o22[-1], (crashed22, f22, o22, r22))

own_folder("sw23_"); b23 = {}; F23 = "outbox/board_sw23.json"; V23 = ("8290231", "8290232", "8290233", "8290234")
for v_ in V23:      # four cards of ONE item: one chart, one problem
    cid_, card_ = sw_card(v_, "9000028"); b23[cid_] = card_
all23 = "denial-9000028-8290234"; three23 = [c_ for c_ in b23 if c_ != all23]
b23[all23]["status"] = "claude"; b23[all23]["notes"].append({"who": "William", "text": "ALL write off", "at": D(1) + "T12:00:00Z"})      # he answered the item on one card, Post -> Claude
rows23 = [qrow(v_, "9000028", BACK_END) for v_ in V23]
rc23, o23 = sweep(rows23, b23, "--live", "--board-file", F23); made23 = os.path.exists(F23)
with contextlib.redirect_stdout(io.StringIO()):
    rc23a = fn.main(["answer", "--card", all23, "--from-note", "--items", "board_items.json", "--file", F23, "--asof", ASOF])
ops23 = sw_ops(F23) or []; rc23b, o23b = sweep(rows23, b23, "--live", "--board-file", F23); a23 = json.loads(json.dumps(b23)); ba.apply_file(a23, json.load(open(F23)), ASOF)
check("SW23 ALL pending: three stale queue cards of one item on his turn and a fourth card of the item that carries his note 'ALL write off' - none of the three is "
      "handed back (his answer is about to land on them): each line says ALL PENDING and names the fourth card and the command; once facesheets_needed.py answer "
      "--card <the fourth> --from-note wrote his words into the file the three are on Claude's turn and the sweep leaves them (frozen behind an answered card)",
      rc23 == 0 and not made23 and not backs_of(o23) and "kept 3 (ALL PENDING 3);" in o23[-1] and "frozen behind an answered or closed card 1 ->" in o23[-1]
      and all(("ALL PENDING %s: card %s carries his ALL note - run facesheets_needed.py answer --card %s --from-note first" % (c_, all23, all23)) in o23 for c_ in three23)
      and rc23a == 0 and sorted(o_["id"] for o_ in ops23) == sorted(three23) and all(o_["append"]["notes"][0]["who"] == "William" for o_ in ops23)
      and rc23b == 0 and sw_ops(F23) == ops23 and sw_reg() == [] and not backs_of(o23b) and "0 queue cards on his turn;" in o23b[-1]
      and "frozen behind an answered or closed card 4 ->" in o23b[-1] and all(ba.turn_of(a23[c_]) == "claude" for c_ in three23), (o23, rc23a, ops23, o23b))

own_folder("sw24_"); F24 = "outbox/board_sw24.json"
c241, k241 = sw_card("8290241", "9000029"); c242, k242 = sw_card("8290242", "9000029")
json.dump({"schema": "irb-board-updates/1", "source": "billing run", "created": ASOF, "asof": ASOF, "ops": [
    fn.handback_op(c241, k241["need"], "The remit names no authorization number - please paste it.", at=ASOF),      # this run itself handed the card to him
    {"op": "update", "collection": "items", "id": c242, "append": {"notes": [{"who": "Claude", "text": "Twin card %s added on the same AMD chart (a different work item)." % c241, "at": ASOF}]}}]},
          open(F24, "w"))
rc24, o24 = sweep([qrow(v_, "9000029", BACK_END) for v_ in ("8290241", "8290242")], {c241: k241, c242: k242}, "--live", "--board-file", F24); f24 = sw_ops(F24) or []; r24 = sw_reg()
check("SW24 written this run: a card this run's own board file already hands to William (status william, a note of Claude's) is kept and counted 'written this "
      "run' although the plan gives its visit to the back end; an op of the file that only adds a twin note keeps nothing - that card goes back",
      rc24 == 0 and "2 queue cards on his turn; handed back 1 (1 to Claude $161.00, 0 closed $0.00); kept 1 (written this run 1);" in o24[-1] and [l_.split()[1] for l_ in backs_of(o24)] == ["v8290242"]
      and len(f24) == 3 and (f24[0]["id"], f24[0]["set"]["status"]) == (c241, "william") and (f24[2]["id"], f24[2]["set"]) == (c242, {"status": "claude"})
      and [(e_["visit"], e_["action"]) for e_ in r24] == [("8290242", "CARD-BACK")], (o24, f24, r24))
os.chdir(_cwd_sw)

print("\n%d check(s) failed" % len(FAILS) if FAILS else "\nall checks passed")
sys.exit(1 if FAILS else 0)
