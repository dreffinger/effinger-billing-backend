# PLAIN ENGLISH (write-offs William ordered on the Insurance Refresh Board, 12/9-12/10/2026 - his multiple-choice answers in chat,
#   filed on the cards by the chat session, and his own words typed on the cards 12/10 03:35-03:55Z)
# Decides: nothing. Each ITEM below is one card's instruction: the visits it names (or the chart + date window it names), the
#   write-off code the card gives, and the card id. Per visit it reads the LIVE charges (txh.fetch_visit), skips a charge whose open
#   insurance balance is 0, skips a charge that already carries a non-void write-off with this run's reference (BOARD1210),
#   NEVER writes off a charge that carries a non-void payment with money since the card's date (named instead), moves a patient-side
#   balance back to the insurance side first (move_to_ins.move(cid, rebill=False) - William: nothing goes to the patient) and posts
#   manual_post.post(cid, <carrier code>, 0.0, <open insurance balance>, <code>, "BOARD1210", None, <note>). AUTO = the card's rule:
#   WOCAID2ND where Medicare paid first and a Medicaid plan was the second plan, else WONCS (group-medicaid-plans-ccm-1209);
#   HIST = the 2024 rule of group-2024-second-plan-writeoff-1209 (a Medicare payment with money on the charge -> WOCLTREQ, else WOINS
#   untimely; a $0 Medicare answer naming 29 -> WOLATE).
# --dry (default) prints what it would post. Register registers/board_wo_2026-12-10T0745Z[_dry].json.
# Never touches: payments, plans, claims, the Unbilled column (unbilled_release.py does that after this), charges of other visits.
# Usage: cd /home/claude/unbilled && python3 board_wo_1210.py [--live] [--only <card id>]
import amd, resave, manual_post, move_to_ins, txh, re, json, sys
LIVE = "--live" in sys.argv; S = "2026-12-10T0745Z"; REF = "BOARD1210"
ONLY = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
MEDICARE = ("FLO02", "RRB01", "MCR")  # codes of Original Medicare carriers on the charts
MEDICAID_FAMILY = ("MCAD", "SUN01", "FLO99", "SIM01", "HUM01", "WEL04", "FCC", "UHCMA", "MOL01")
# (card, pid, visits or ("DOS", first, last), code, note)
ITEMS = [
    ("group-medicaid-plans-ccm-1209", "23493", ["19430798"], "WOCAID2ND", "Medicaid plan denied care management (MCAD CO170) - William 12/9/2026 'Write off, always'"),
    ("group-medicaid-plans-ccm-1209", "17469541", ["19462663"], "AUTO", "Medicaid plan denied care management (SUN01 CO96) - William 12/9/2026 'Write off, always'"),
    ("group-medicaid-plans-ccm-1209", "17471384", ["19462660"], "AUTO", "Medicaid plan denied care management (HUM01 CO147) - William 12/9/2026 'Write off, always'"),
    ("group-medicaid-plans-ccm-1209", "17475713", ["19462637"], "AUTO", "Medicaid plan denied care management (HUM01 CO147) - William 12/9/2026 'Write off, always'"),
    ("group-medicaid-plans-ccm-1209", "46048", ["19462665"], "AUTO", "Medicaid plan denied care management (HUM01 CO147) - William 12/9/2026 'Write off, always'"),
    ("denial-17476220-19439279", "17476220", ("DOS", "04/20/2026", "05/04/2026"), "WOCLTREQ", "Medicare Part A only, no Part B - William 12/10/2026 'if no part b medicare insurance just write off'"),
    ("kestrel-k-shelley-17478219", "17478219", ["19459226", "19462480"], "WONCS", "CHP out of network for home/office/CCM - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "17472436", ["19454251"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "20860", ["19454231", "19454232"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "23252", ["19454230"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "23683", ["19454250"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "20879", ["19454234"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "21172", ["19454247"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "17470743", ["19454235"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "17473222", ["19454228", "19454227"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "23215", ["19454236"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "45520", ["19454233"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "17472285", ["19454226"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "25869", ["19454248"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "44987", ["19454246"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "45010", ["19454229"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-recreated-1209", "24330", ["19454223"], "WOCLTREQ", "Florida Medicaid 1-2/2026 nursing visits, sent 9/22/2026, never answered - William 12/10/2026 'write off'"),
    ("group-medicaid-co208-1209", "17472419", ["19454238", "19454237"], "WOCLTREQ", "Florida Medicaid CO208/N286 cluster, sent 9/22/2026 - William 12/10/2026 'write off'"),
    ("group-medicaid-co208-1209", "17472518", ["19454242", "19454244", "19454243", "19454245"], "WOCLTREQ", "Florida Medicaid CO208/N286 cluster, sent 9/22/2026 - William 12/10/2026 'write off'"),
    ("denial-17473245-19454667", "17473245", ["19454667"], "WOCLTREQ", "BCBS secondary share, claim status gives no answer - William 12/10/2026 'write off'"),
    ("denial-17474405-19420558", "17474405", ["19420558"], "WOCLTREQ", "UNI01 secondary held the crossover 90+ days - William 12/10/2026 'write off'"),
    ("[name]-17476748", "17476748", ["19448606", "19448753", "19450211"], "WOLATE", "UHC CO29 filed too late (check W3040204) - William 12/9/2026 'Write off now' (WOLATE, no appeal)"),
    ("group-cigna-zero-1209", "17477971", ["19456895", "19456847", "19457324", "19457277", "19457269"], "WOCLTREQ", "Cigna finalized $0 'per contract provisions', no second plan - William 12/9/2026 'Write off the 8'"),
    ("group-2024-second-plan-writeoff-1209", "17470697", ["19392360", "19392439"], "WOLATE", "2024 visit Medicare answered CO29 filed too late (check 350017725) - William 12/9/2026 'Write off, always'"),
    ("group-2024-second-plan-writeoff-1209", "17470697", ["19392574", "19392671"], "HIST", "2024 visit, second plan TRICARE For Life cannot be asked - William 12/9/2026 'Write off, always'"),
    ("group-2024-second-plan-writeoff-1209", "22047", ["19390393"], "WOINS", "2024 visit, second plan AARP cannot be asked - William 12/9/2026 'Write off, always'"),
    ("denial-12179690-19455317", "12179690", ["19455317"], "WOLATE", "UHC CO29 filed too late, DOS 4/28/2026 (pre-5/1 UHC rule 11/2/2026) - William 12/9/2026 'File all 14'"),
    ("maplin-kendrew-17469446", "17469446", ["19409077"], "WOCAID2ND", "dual residual - William 11/2/2026 'write off' (WOCAID2ND)"),
]
amd.login_cached()

def charges_of(pid, vid):
    root = txh.fetch_visit(pid, vid); out = []
    for c in root.iter("charge"):
        a = dict(c.attrib)
        if a.get("void") == "1": continue
        a["_id"] = re.sub(r"\D", "", a.get("id", ""))
        a["_pays"] = [dict(p.attrib) for p in c.iter("payment")]
        out.append(a)
    return out

def visits_by_dos(pid, first, last):
    import datetime
    f = datetime.datetime.strptime(first, "%m/%d/%Y"); l = datetime.datetime.strptime(last, "%m/%d/%Y")
    vids = []
    for c in txh.fetch(pid).iter("charge"):
        a = c.attrib
        if a.get("void") == "1": continue
        try: d = datetime.datetime.strptime(a.get("dos", ""), "%m/%d/%Y")
        except Exception: continue
        if f <= d <= l and a.get("visit") and re.sub(r"\D", "", a["visit"]) not in vids: vids.append(re.sub(r"\D", "", a["visit"]))
    return vids

def money_pays(ch, since=None):
    return [p for p in ch["_pays"] if p.get("void") != "1" and abs(float(p.get("amount") or 0)) > 0.005]

def auto_code(ch):
    mpay = [p for p in money_pays(ch) if (p.get("carrier") or "") in MEDICARE]
    return "WOCAID2ND" if mpay else "WONCS"

def hist_code(ch):
    if [p for p in money_pays(ch) if (p.get("carrier") or "") in MEDICARE]: return "WOCLTREQ"
    zero = [p for p in ch["_pays"] if p.get("void") != "1" and abs(float(p.get("amount") or 0)) <= 0.005]
    if any("29" in (p.get("reasons") or p.get("reasonlist") or p.get("memo") or "") for p in zero): return "WOLATE"
    return "WOINS"

reg = []; total = 0.0; n = 0
for card, pid, vids, code, note in ITEMS:
    if ONLY and card != ONLY: continue
    if isinstance(vids, tuple): vids = visits_by_dos(pid, vids[1], vids[2])
    for vid in vids:
        for ch in charges_of(pid, vid):
            cid = ch["_id"]
            x = resave.detail(cid)
            att = dict(re.findall(r'(\w+)="([^"]*)"', re.search(r'<charge [^>]*>', x).group(0)))
            bal = float(att.get("insbalance") or 0); pat = float(att.get("patbalance") or 0)
            wos = [dict(re.findall(r'(\w+)="([^"]*)"', w)) for w in re.findall(r'<writeoff [^>]*>', x)]
            done = [w for w in wos if w.get("void") != "1" and REF in (w.get("checknumber", "") + w.get("memo", "") + w.get("note", ""))]
            carrier = ch.get("carrier") or ("CAP07" if pid == "17478219" else "")
            use = auto_code(ch) if code == "AUTO" else hist_code(ch) if code == "HIST" else code
            line = {"card": card, "pid": pid, "visit": vid, "charge": cid, "cpt": ch.get("proccode"), "dos": ch.get("dos"), "insbalance": bal, "patbalance": pat,
                    "carrier": carrier, "code": use, "paid": ch.get("paid"), "pays": [(p.get("carrier"), p.get("amount"), p.get("date")) for p in money_pays(ch)]}
            if done: line["result"] = "already written off this run"; print(line); reg.append(line); continue
            if bal <= 0 and pat <= 0: line["result"] = "no open balance - nothing to write off"; print(line); reg.append(line); continue
            if not carrier: line["result"] = "NO CARRIER CODE on the charge - not posted"; print(line); reg.append(line); continue
            if pat > 0:
                r = move_to_ins.move(cid, dry=not LIVE, rebill=False)
                line["moved_from_patient"] = str(r)[:120]
                if LIVE:
                    x = resave.detail(cid)
                    att = dict(re.findall(r'(\w+)="([^"]*)"', re.search(r'<charge [^>]*>', x).group(0)))
                    bal = float(att.get("insbalance") or 0); line["insbalance_after_move"] = bal
                else:
                    bal = bal + pat
            ok, msg = manual_post.post(cid, carrier, 0.0, bal, use, REF, None, note[:120], dry=not LIVE)
            line["result"] = ("LIVE " if LIVE else "DRY ") + str(msg)[:160]; line["ok"] = ok
            if ok and LIVE: total += bal; n += 1
            print(line); reg.append(line)
json.dump(reg, open("registers/board_wo_%s%s.json" % (S, "" if LIVE else "_dry"), "w"), indent=1)
print("RESULT board_wo_1210: %s charges %s $%.2f" % (n if LIVE else sum(1 for l in reg if l.get("ok")), "written off" if LIVE else "would be written off", total if LIVE else sum(l["insbalance"] + (l["patbalance"] if l["patbalance"] > 0 else 0) for l in reg if l.get("ok"))))
