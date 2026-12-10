#!/usr/bin/env python3
# PLAIN ENGLISH (the WORK QUEUE planner - William 11/26/2026, his answers to the denials / unpaid questions: "Yes, act")
# Decides: for every denied claim and every claim unpaid past 30 days, the NEXT STEP by William's standing rules, the rule id that
#   decided it, whose turn it is (claude = the actor does it; run = the run's RULE C cascade; william = one card on the Insurance Refresh
#   Board; wait / hold = nothing now), the due date, the tries so far and the payer's claim number (ICN) when the data has one.
#   It READS ONLY: the OPEN rows of working_denials_latest.json, the era_denials_*.json lines not yet worked (denials of checks era_clear
#   dismissed - until 11/26/2026 no helper read them), the CORRECT & RESEND and WRITE OFF rows of aging_latest.json, and the claim-status
#   ledger's answers (paid / finalized at $0 / denied / not found / not eligible / handed off) with the check numbers and payer claim
#   numbers of the claimstatus_*.json run files. It writes registers/work_queue.json - one row per visit: visit, chart and charge ids,
#   payer and procedure codes, denial and remark codes, dates, dollars, the step, the rule id, the turn, tries - NEVER a name, a birth
#   date or a member number (the repository is public; the chart NUMBER some remits carry is not copied either).
# Rules it uses (the RULES table below cites each one): a write-off only with a code the rulebook names (WOLATE, WONCS, WOINS, WOCLTREQ,
#   WOCAID2ND, WOINSBANK) and only where a rule says so - the 11/2 rule (aging WRITE OFF rows past 12 months, by the rule that decided
#   them), CCM to straight Medicaid and CCM denied for hospice - CO-B9 only since 12/5/2026 (WONCS), a Medicaid-family plan's $0 secondary answer (WOCAID2ND), paid
#   but never posted (WOINSBANK, only after a Treasury deposit matches the check - the actor checks); a primary claim past 12 months is
#   never sent again (rules.md 11/20/2026: listed for William); a rebill only on a denial, a final answer, 'not on file' or a claim
#   silent past the aging limits of a payer that has no claim-status route; nothing on FLO99 balances, the timely-filing watch, a chart
#   held on William's turn, the AET12 hold, a date-of-death case or a visit the queue acted on in the last 30 days.
# Never touches: AMD, Stedi, Drive, the board. The actor (work_queue_act.py) acts, dry unless --live.
#   python3 work_queue.py [--repo /home/claude/effinger-billing-backend] [--registers registers] [--out registers/work_queue.json]
#   python3 work_queue.py sent <visit id> [--date YYYY-MM-DD]     # William's 'sent' note on an appeal card: the 30-day follow-up starts
#   python3 work_queue.py merge [--repo <clone>] [--registers registers]   # right before a live pass (after git pull --ff-only): the repository's
#       work_queue_act_*.jsonl and rebill_log.jsonl lines this workspace lacks are appended to its registers (overlapping runs)
# 11/26/2026, the independent review's fixes: WOINSBANK only on a Treasury row whose status is exactly MATCHED; a 'primary paid - bill the
#   secondary' row whose claim was billed on/after the primary's payment is never billed again (the secondary already holds it - rules.md
#   9/21/2026): its answer is awaited 61 days, then its claim status goes to William (one card: ask the payer); a visit the actor's deceased
#   guard did not clear (a HOLD-DEATH register line) is held for good; a line
#   that wrote in AdvancedMD (the re-date's new visit) counts as acted at once.
# 12/5/2026, William's answers 3 and 4: a crossover secondary that answers claim status electronically is asked by the Sunday sweep
#   itself (crossover_status_rows; the row waits as STATUS-SECONDARY-1205; its answer: paid -> WOINSBANK after a Treasury match, not
#   found -> ONE secondary claim BILL-SECONDARY-NOTFOUND-1205, a denial -> its rule) - the 61-day card above stays only where the
#   secondary cannot answer (TRICARE For Life, AARP, the VA); VA or an Advantage plan behind Original Medicare goes to the insurance
#   look-up (LOOKUP-SEC-VA-MA-1205), and a visit it finds no plan for follows the cost-share rule (WOCLTREQ at 12 months, WO-COSTSHARE-1205).
# 12/10/2026 (William 12/9/2026: the queue takes back the cards it no longer needs him for): the actor's evening start --stale-cards
#   writes two more kinds of register line. CARD-BACK: a card the plan no longer gives to William went to Claude's turn or was closed;
#   while it is newer than the visit's last CARD line of that rule the open-card hold is over (card_backs, last_actions), so a rule
#   that needs him again makes the card again. PROOF: one read of a visit's balances in AdvancedMD. Neither counts as work on the
#   claim (worked_visits) and neither starts the 30-day wait.
import argparse, collections, csv, datetime, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
for _p in (os.path.join(os.path.dirname(os.path.dirname(HERE)), "boards"),):
    if os.path.isdir(_p) and _p not in sys.path: sys.path.append(_p)
from working_denials import triage_line, norm, DISPO_ORDER, CCM_CODES, REPORTING_CODES      # the ONE table (TABLE in working_denials.py) through the board's own triage

WORK_QUEUE_VERSION = "2026-12-10.1"
ALLOWED_WO = ("WOLATE", "WONCS", "WOINS", "WOCLTREQ", "WOCAID2ND", "WOINSBANK")      # the codes the rulebook names (rules.md 9/11, 11/2/2026)
MEDICAID_FAMILY = {"MCAD", "SUN01", "FLO99", "SIM01", "WEL04", "UHCMA", "HUM07"}      # as aging_refresh.py
NO_CS_ROUTE = {"FLO02", "RET01", "VACCN", "TRI00", "TRI05", "AAR01"}                # cs_rules.py CS_NO_ROUTE + CS_OFF: claim status cannot be asked
# William 12/5/2026 (answer 3): the SECONDARIES whose claim status the Sunday sweep can ask electronically - the codes of precheck.CAR2STEDI
# that have a vendor payer id, less cs_rules.CS_OFF and CS_NO_ROUTE, plus cs_rules.CS_ROUTE_EXTRA (BCBS1). The self-test keeps this list in
# step with those tables. A crossover secondary outside it (TRICARE For Life, AARP, VA) stays William's card: ask it by portal or phone.
CS_SECONDARY_ROUTE = frozenset({"UNI20", "UHCMA", "UMR", "CIPSC", "HUM01", "AET07", "CIG09", "CIG13", "BCBS", "BCBS1", "SUN01", "WEL04", "AMB03",
                                "SIM01", "CAP07", "MCAD"})
DX_REMARKS = {"MA63", "M76", "M64"}                                                # 'diagnosis cannot be primary' (billing_button.txt step 4 / 5(d))
RECORDS_CODES = {"226", "252", "163", "251"}
AUTH_CODES = {"197", "288"}
APPEAL_CODES = {"29", "50", "39", "167", "96", "272", "216", "119", "198", "286"}
RESEND_AFTER = {"primary": 91, "secondary": 61}      # a silent claim of a payer with no claim-status route (rules.md 10/15/2026 aging bands)
# 12/5/2026 (the work-queue review): secondary claims AdvancedMD or the payer refuses are never sent
MEDICARE_CODES = {"FLO02", "RET01", "GEO04"}          # Original Medicare (Florida Medicare, Railroad Medicare, Georgia Medicare)
# Medicare Advantage plans by their own names in carriers.json (UHC Dual Complete - a D-SNP, Humana Gold Plus HMO MA, Care Improvement Plus):
# never a secondary to Original Medicare. FLORIDABLUE MEDICARE (BCBS1) and FREEDOM BLUE MEDICARE (WES14) may be Advantage plans too - not
# listed until William says which they are.
MA_SECONDARY = {"UHCMA", "HUMMA1", "CIPSC"}
VA_CODES = {"VACCN", "VET01", "VAP04"}                # the VA and its community care (Optum VA CCN, Veterans Administration, VA PCCC): never a secondary
                                                      # to Medicare. CHAMPVA (CHA03) and TRICARE For Life (TRI05) ARE secondary to Medicare - not here
CROSSOVER_ONLY = {"BCBS"}                             # Florida Blue takes Medicare's crossover - never a direct secondary claim, on either frequency (William 9/13/2026)
# William 12/5/2026 (rule 4): Medicaid plans always go LAST in a visit's insurance order - Florida Medicaid, its SMMC plans (Sunshine, FCC,
# Simply, Staywell, Molina) and Georgia Medicaid. A code whose kind the chart does not show (HUM01, WEL04, WEL07, UHCMA, CAP07, UNI20 can be an
# Advantage, Medicaid or supplement plan) is not sorted: the look-up reads the plan's kind from its eligibility answer
MEDICAID_LAST = {"MCAD", "SUN01", "FLO99", "SIM01", "STA03", "MOL10", "GEO05"}
# the insurance look-up's own rows (RULE C, the run's CASCADE list): a dead secondary (rule 3), two secondaries (rule 4) and VA / an Advantage
# plan behind Original Medicare (answer 4) - William 12/5/2026
LOOKUP_RULES = ("LOOKUP-DEAD-SECONDARY-1205", "LOOKUP-TWO-SECONDARIES-1205", "LOOKUP-SEC-VA-MA-1205")
CROSSOVER_RULES = ("primary paid - cost-share belongs to the live secondary", "secondary never sent")      # the ageing rules of a cost-share the secondary owes
WAIT_DAYS = 30                                        # never two rebills of one visit inside 30 days (OA-18); an action waits 30 days
# the ageing rules that come from a DENIAL with nothing sent since (their 'carcs' are the visit's live denial); every other row lists old codes too
DENIAL_AGING_RULES = ("denied CO-29", "hospice CO-B9", "wrong-payer denial", "CO-18 duplicate", "CO-151", "bundled", "correctable denial",
                      "credentialing", "non-covered", "denied, nothing sent since", "CCM denied on a hospice")
COUNTING = ("RESEND", "SECONDARY", "REROUTE", "FIX_DX", "HOSPICE_GV", "REDATE", "WRITE_OFF", "WOINSBANK")   # what counts as acting on a visit

# rule id -> (step, turn, what it means, where the rule is written). The step is what the actor does; the turn whose move it is.
RULES = {
 "WO-OLD-1102":         ("WRITE_OFF", "claude", "aging WRITE OFF past 12 months from the DOS - written off by the code of the rule that decided it", "rules.md 11/2/2026 OLD CLAIMS OVER A YEAR"),
 "WO-CCM-HOSPICE-1015": ("WRITE_OFF", "claude", "CCM denied on a hospice patient (CO-B9) - WONCS, no appeal, no rebill", "rules.md 10/4 and 10/15/2026; CO-B9 only since 12/5/2026"),
 "WO-CCM-MEDICAID-0911":("WRITE_OFF", "claude", "CCM billed to straight Medicaid is never paid - WONCS", "rules.md 9/11/2026; aging 10/13 rule"),
 "WO-CROSSOVER-0911":   ("WRITE_OFF", "claude", "a Medicaid-family plan answered the cost-share $0 as secondary - WOCAID2ND (contractual, never the patient)", "rules.md lines 6 and 9/11/2026, 10/4/2026"),
 "WO-PAID-NOT-POSTED-1102": ("WOINSBANK", "claude", "the payer says paid, never posted - WOINSBANK once the check matches a Treasury deposit; no match = his list", "rules.md 11/2/2026; William 11/26/2026 decision 2"),
 "FIX-DX-0914":         ("FIX_DX", "claude", "the payer refuses the primary diagnosis on an adjudicated claim - the dx cascade (dx_primary_fix) and a frequency-7 resend with the payer's claim number; no number = William's turn", "rules.md 9/14/2026; billing_button.txt step 5(d)"),
 "FIX-HOSPICE-0920":    ("HOSPICE_GV", "claude", "hospice CO-B9 on an E/M inside 12 months - modifier GV and ONE frequency-1 rebill to Medicare (working_denials_act hospice)", "rules.md 9/20/2026"),
 "FIX-REDATE-1004":     ("REDATE", "claude", "CO-151 on a CCM claim - re-date it to the last day of its month as a new visit, void the old lines (sent as an original)", "rules.md 10/4/2026 and 11/19/2026"),
 "COB-WRONG-PAYER":     ("CASCADE", "run", "wrong payer / coverage - the RULE C cascade decides the live plan, then ONE re-route through the actor (never the patient balance)", "rules.md line 6; 10/14/2026 RULE C"),
 "BILL-SECONDARY-1015": ("SECONDARY", "claude", "the primary paid - the cost-share belongs to the live secondary: move_to_ins --no-rebill, then ONE frequency-1 rebill to the secondary (only when the claim detail shows it does not hold the claim already - rules.md 9/21/2026)", "rules.md 10/15/2026 aging; billing_button.txt STANDING FLAGS"),
 "RESEND-NOT-ON-FILE-1110": ("RESEND", "claude", "claim status: the payer has no record of the claim - ONE frequency-1 resend", "rules.md 11/10/2026; cascade.txt STEP 2"),
 "RESEND-NEVER-SENT":   ("RESEND", "claude", "no bill date on the charges - the claim never went out: send it", "aging 10/15/2026"),
 "RESEND-SILENT-NOROUTE-1015": ("RESEND", "claude", "silent past the aging limit at a payer with no claim-status route - the free checks (ERA cache, AdvancedMD eligibility), then ONE frequency-1 resend", "rules.md 10/15/2026 aging bands; William 11/26/2026 decision 3"),
 "STATUS-BY-NEED-1110": ("WAIT", "payer", "silent - the Sunday claim-status step asks it by need (cs_rules.py, caps unchanged)", "rules.md 11/10/2026"),
 "WAIT-PENDING-1110":   ("WAIT", "payer", "the payer says pending - wait", "rules.md 11/10/2026"),
 "WAIT-SILENT":         ("WAIT", "payer", "silent, not yet at the aging limit for a resend", "rules.md 10/15/2026"),
 "HOLD-CROSSOVER-1127": ("WAIT", "claude", "a secondary balance the unpaid list hid (aging_refresh's Mass Write-off source) that the secondary already holds - crossed over or billed on/after the primary's payment - at a payer with no electronic claim status (TRICARE For Life, AARP): MONEY FIRST - matched against the remits, ERA files and deposits, then the payer's portal; never a resend or a second claim until the payer says it does not have it, and no card per visit", "rules.md 9/21/2026; William 11/27/2026: '1 money first'"),
 "STATUS-CROSSOVER-1127": ("WAIT", "payer", "the same held crossover at a payer that answers claim status electronically: the Sunday claim status asks the SECONDARY - 'paid' goes to the paid-not-posted path, 'not found' to ONE resend (the payer does not have it), a denial to its rule", "rules.md 9/21/2026; William 11/27/2026: '1 money first'"),
 "WAIT-CROSSOVER-0921": ("WAIT", "payer", "the secondary already holds the claim (crossed over / billed after the primary paid) - its answer is awaited 61 days from that bill; never a second claim", "rules.md 9/21/2026; 10/15/2026 aging"),
 "WAIT-COSTSHARE-12M":  ("WAIT", "wait", "primary paid, no secondary on the chart, inside 12 months - written off WOCLTREQ by the 11/2 rule at 12 months (rules.md 9/11: cost-share inside the year is not a write-off)", "rules.md 9/11 and 11/2/2026"),
 "WAIT-ACTED-30D":      ("WAIT", "wait", "the queue (or another helper) acted on this visit in the last 30 days - the claim's answer is awaited", "William 11/26/2026; OA-18 duplicate trap"),
 "FOLLOWUP-APPEAL-1126":("FOLLOW_UP", "claude", "an appeal William sent 30 days ago - free checks, then claim status (his card again when nothing came)", "William 11/26/2026 decision 3"),
 "OWNER-APPEAL":        ("OWNER", "william", "an appeal fits - the run drafts the letter (Drive 'appeals' + a Gmail draft to William); he signs and sends", "William 11/26/2026 decisions 1 and 3"),
 "OWNER-RECORDS":       ("OWNER", "william", "records / attachments requested - William sends them", "boards/working_denials.py 226; William 11/26/2026"),
 "OWNER-AUTH":          ("OWNER", "william", "an authorization or referral is needed - face sheet / VA authorization", "boards/working_denials.py 197 / 288"),
 "OWNER-CORRECT":       ("OWNER", "william", "a correction no rule makes by itself - William says what to change (CO-16: dig deeper before any rebill, William 9/12)", "boards/working_denials.py"),
 "OWNER-REVIEW":        ("OWNER", "william", "a REVIEW code - William's judgment", "boards/working_denials.py REVIEW"),
 "OWNER-CRED":          ("OWNER", "william", "credentialing / enrollment denial - fix the enrollment (Credentialing Board) or William's word", "boards/working_denials.py CRED"),
 "OWNER-POS-1110":      ("OWNER", "william", "place of service (Part A stay) - William says for that claim whether it goes again at 31", "rules.md 11/10/2026 part 7"),
 "OWNER-PAST-12M-1120": ("OWNER", "william", "a primary claim past 12 months from the DOS - listed for William, not sent and not written off", "rules.md 11/20/2026"),
 "OWNER-HOSPICE-OLD":   ("OWNER", "william", "hospice CO-B9 past 12 months - the 9/20 rule says never write it off, the 12-month rule says never send it: William decides", "rules.md 9/7 and 9/20/2026"),
 "OWNER-HOSPICE-GV-1205": ("OWNER", "william", "hospice CO-B9 on a visit whose billable lines already went out with GV (the charge import puts GV on a hospice chart's visit at entry since 12/5/2026) - GV did not help (for example the visit is related to the terminal illness): never sent again unchanged, William decides (the actor's card: working_denials_act answers GV-ALREADY)", "rules.md 9/20/2026 (GV and ONE rebill); the work queue 12/5/2026"),
 "OWNER-NO-ICN":        ("OWNER", "william", "a correction to a claim the payer adjudicated needs its claim number (ICN) - none on file, never a guess", "rules.md line 8; billing_button.txt step 5(d)"),
 "OWNER-REDATE-1004":   ("OWNER", "william", "a CO-151 re-date did not finish (a new visit was made, then a later step did not) - William checks the chart: never two CCM claims in one month", "rules.md 10/4/2026 and 11/19/2026"),
 "OWNER-HANDOFF-1110":  ("OWNER", "william", "claim status handed off (no usable answer) - ask the payer by portal or phone", "rules.md 11/10/2026 HAND-OFF LIST"),
 "OWNER-TWO-SECONDARIES": ("OWNER", "william", "two live secondaries on the chart - William says which is billed (since 12/5/2026 the look-up picks first: LOOKUP-TWO-SECONDARIES-1205)", "rules.md 10/15/2026 aging"),
 "LOOKUP-DEAD-SECONDARY-1205": ("CASCADE", "run", "the secondary said 'no coverage' (CARC 27 / 200 / 31; 26 / 177 too, with no end-date) and its plan is end-dated the day before the first such date of service - the insurance look-up finds the plan in force for the cost-share and bills it (--reroute <visit>=<primary seq>,<that plan's seq>), else William's card; never a cost-share write-off while the secondary's window is open", "William 12/5/2026 (rule 3); rules.md 12/5/2026"),
 "LOOKUP-TWO-SECONDARIES-1205": ("CASCADE", "run", "two live secondaries behind the primary that paid - the insurance look-up checks which plan was in force on the date of service and bills it, Medicaid plans always last (--reroute <visit>=<primary seq>,<plan seq>[,<Medicaid seq>]), else William's card", "William 12/5/2026 (rule 4); rules.md 12/5/2026"),
 "OWNER-LOOKUP-NONE-1205": ("OWNER", "william", "the insurance look-up found no plan in force on the date of service for the cost-share (or could not tell which of two) - William gives the member id / face sheet or which plan, or says 'write off'", "William 12/5/2026 (rules 3 and 4)"),
 "OWNER-CROSSOVER-SILENT-0921": ("OWNER", "william", "the secondary has held the claim 61 days or more since it crossed over and the Sunday claim status cannot settle it - its claim status cannot be asked electronically (TRICARE For Life, AARP, no route), the claim is over a year old, Florida Blue behind Medicare has no record of the crossover, or the secondary said 'not found' again after the one secondary claim: ask it by portal or phone; never a second claim", "rules.md 9/21/2026; 10/15/2026 aging; William 12/5/2026 (answer 3)"),
 "STATUS-SECONDARY-1205": ("WAIT", "payer", "the secondary has held the claim 61 days or more since it crossed over (or was billed on/after the primary's payment), with no answer, and its claim status can be asked - the Sunday claim status asks the SECONDARY itself: 'paid' goes to the paid-not-posted path, 'not found' to ONE secondary claim, a denial to its rule; never a second claim before it answers", "William 12/5/2026 (answer 3); rules.md 9/21/2026"),
 "BILL-SECONDARY-NOTFOUND-1205": ("SECONDARY", "claude", "the secondary's claim status says it has no record of the claim it got by crossover - ONE claim to the secondary through every guard of BILL-SECONDARY (move_to_ins --no-rebill, then ONE frequency-1 rebill to it); never to Florida Blue behind Medicare (Medicare's crossover only - William 9/13/2026); a second 'not found' goes to William's card", "William 12/5/2026 (answer 3)"),
 "LOOKUP-SEC-VA-MA-1205": ("CASCADE", "run", "Medicare paid and the plan behind it on the chart is VA (VACCN / VET01 / VAP04) or a Medicare Advantage plan (UHC Dual Complete, Humana Gold Plus, Care Improvement Plus) - neither is ever a secondary to Medicare: the insurance look-up checks the DOS for a Medicaid or supplement plan and bills it (--reroute <visit>=<Medicare's seq>,<that plan's seq>); an Advantage plan in force on the DOS: --reroute <visit>=<its seq> puts up William's card (Medicare paid - which plan was live); nothing found: --no-plan <visit> - the usual cost-share rule (WOCLTREQ once the visit is a year old)", "William 12/5/2026 (answer 4)"),
 "WO-COSTSHARE-1205":   ("WRITE_OFF", "claude", "VA / an Advantage plan behind Medicare, the look-up found no Medicaid or supplement plan for the cost-share (--no-plan), and the visit is a year old - the usual cost-share rule: WOCLTREQ", "William 12/5/2026 (answer 4); rules.md 9/11 and 11/2/2026"),
 "OWNER-PAID-LEFT-OUT-1205": ("OWNER", "william", "the look-up's insurance order leaves out a plan that already PAID on the visit (an Advantage plan in force where Medicare paid) - William says which plan was live; the other plan's payment is taken back first, and nothing is billed until he answers", "William 12/5/2026 (answer 4)"),
 "OWNER-NO-RULE":       ("OWNER", "william", "no standing rule covers it - William's turn", "William 11/26/2026 decision 1"),
 "LIST-PAID-NO-MATCH":  ("LIST", "william", "paid but never posted, no Treasury deposit matches the check yet - stays on his list", "William 11/26/2026 decision 2"),
 "HOLD-FLO99-0922":     ("HOLD", "hold", "FCC (FLO99) pays by paper check - every FLO99 write-off and re-route waits for the reconciliation", "rules.md 9/22/2026"),
 "HOLD-ENROLLMENT-1127": ("HOLD", "hold", "waiting for the rendering clinician's enrollment with this payer (registers/enrollment_holds.json): resent under her once the enrollment is effective - never written off, re-rendered or carded meanwhile", "William 11/27/2026: enroll Pam with Humana with a backdated start, then resend the secondary claims under her"),
 "HOLD-TF-WATCH-1006":  ("HOLD", "hold", "on the timely-filing watch - the watch rule settles it, never re-sent on our own", "billing_button.txt TIMELY-FILING WATCH"),
 "HOLD-BOARD":          ("HOLD", "hold", "the chart waits on William's turn on the Insurance Refresh Board", "BOARD ACCESS RULE"),
 "HOLD-AET12-0921":     ("HOLD", "hold", "AET12 hold - do not rebill", "rules.md 9/21/2026"),
 "HOLD-DEATH":          ("HOLD", "hold", "date of death - the date-of-death rule of the runs decides (void), never the queue", "rules.md 10/4 and 11/25/2026"),
 "HOLD-OPEN-CARD":      ("HOLD", "hold", "the queue's card for this visit is already on William's turn", "William 11/26/2026: one card per visit"),
 # (since William's answer 4 of 12/5/2026 the planner sends these visits to the look-up first - LOOKUP-SEC-VA-MA-1205; the two holds stay for plans written before)
 "HOLD-SEC-VA-1205":    ("HOLD", "hold", "VA (VACCN / VET01 / VAP04) is on the chart behind Medicare, and Medicare paid - VA is never a secondary to Medicare (it pays only care it authorized): no secondary claim; the cost-share waits for William's answer (since 12/5/2026: LOOKUP-SEC-VA-MA-1205)", "VA rule (no VA authorization = do not bill); work queue review 12/5/2026"),
 "HOLD-SEC-MA-1205":    ("HOLD", "hold", "a Medicare Advantage plan (UHC Dual Complete, Humana Gold Plus, Care Improvement Plus) is on the chart behind Original Medicare, and Medicare paid - an Advantage plan is never a secondary to Medicare: no secondary claim; the insurance cascade or William says which plan was live (since 12/5/2026: LOOKUP-SEC-VA-MA-1205)", "work queue review 12/5/2026"),
 "HOLD-SEC-WINDOW-1205": ("HOLD", "hold", "the primary's payment is over 12 months old - the secondary's window is closed: no secondary claim; William decides the cost-share (WOCLTREQ / WOCAID2ND under the 10/15 rule). A payment dated long after the DOS (a re-posted remit) is NOT held: the 12/5 sweep found Humana paying such claims", "rules.md 10/15/2026; work queue review 12/5/2026; secondary sweep 12/5/2026"),
}
WRITE_OFF_RULES = {r for r, v in RULES.items() if v[0] in ("WRITE_OFF", "WOINSBANK")}


# ---------------------------------------------------------------- small helpers
def _date(s):
    s = str(s or "").strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m: return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
    if m: return datetime.date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
    m = re.match(r"(\d{4})(\d{2})(\d{2})", s)
    if m: return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None
def _money(x):
    try: return round(float(x or 0), 2)
    except (TypeError, ValueError): return 0.0
def _digits(x): return re.sub(r"\D", "", str(x or ""))
def _load(path, default=None):
    try:
        with open(path) as fh: return json.load(fh)
    except (OSError, ValueError): return default
def norm_check(c):
    """A check / EFT number for matching: letters and digits only, upper case, leading zeros dropped."""
    s = re.sub(r"[^0-9A-Za-z]", "", str(c or "")).upper().lstrip("0")
    return s
def last_day_of_month(d):
    nxt = (d.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
    return nxt - datetime.timedelta(days=1)
def lead_cpt(cpts):
    """The procedure a visit's denial reasons are read against (12/5/2026): its first BILLABLE code - never a no-charge reporting line
    (1123F / 1124F, M0004 - working_denials.REPORTING_CODES), which reads every reason INFO: 1123F sorts before 99xxx, and a hospice CO-B9
    on such a visit became an owner card instead of the 9/20/2026 GV re-send. A visit with reporting lines only keeps one (INFO, as before)."""
    cs = sorted(c for c in (cpts or []) if c)
    return next((c for c in cs if str(c).strip().upper() not in REPORTING_CODES), cs[0] if cs else "")
def code_for(rule):
    """The write-off code a standing aging rule names (generalized from aging_writeoff_1102.py, 11/2/2026) - None when the rule names none.
    Only the codes the rulebook names can come back."""
    r = str(rule or "").lower()
    if "wocaid2nd" in r: return "WOCAID2ND"
    if "wolate" in r or "co-29" in r: return "WOLATE"
    if "woncs" in r: return "WONCS"
    if "wocltreq" in r: return "WOCLTREQ"
    if "woinsbank" in r: return "WOINSBANK"
    if "woins" in r: return "WOINS"
    return None
def _newest(paths):
    """The newest readable JSON snapshot among paths, by its 'asof' (then the file time)."""
    best = None
    for p in paths:
        if not p or not os.path.exists(p): continue
        j = _load(p)
        if not isinstance(j, dict): continue
        key = (str(j.get("asof") or ""), os.path.getmtime(p))
        if best is None or key > best[0]: best = (key, p, j)
    return (best[1], best[2]) if best else (None, None)


# ---------------------------------------------------------------- registers the actor writes (also read by denials_refresh.py)
def act_lines(dirs):
    """Every LIVE line of the actor's registers (work_queue_act_<stamp>.jsonl) in the given folders, each line once."""
    out, seen = [], set()
    for d in dirs:
        for p in sorted(glob.glob(os.path.join(d, "work_queue_act_*.jsonl"))):
            if p.endswith("_dry.jsonl"): continue
            try: lines = open(p).read().splitlines()
            except OSError: continue
            for l in lines:
                try: e = json.loads(l)
                except ValueError: continue
                if not isinstance(e, dict) or not e.get("live"): continue
                k = (e.get("at"), str(e.get("visit")), e.get("action"), e.get("stamp"), e.get("rule"), bool(e.get("ok")), bool(e.get("wrote")))      # the same line in two copies of one register once; the re-date's two lines of one second both
                if k in seen: continue
                seen.add(k); out.append(e)
    return out
_AT = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
def card_backs(lines):
    """(visit, rule) -> the CARD-BACK line that STANDS (William 12/9/2026: the evening sweep hands a card back when the plan no longer gives its
    visit to him - work_queue_act.py --stale-cards). A hand-back stands while it is newer than the pair's newest CARD line that went into a
    board file: by the line's `at`, and for one second by its place in `lines`. A card made again after it is not in the answer - its hold
    stands again. Lines that did not go through (ok false) and dry lines (act_lines drops them) count for nothing."""
    card, back = {}, {}
    for i, e in enumerate(lines):
        if not e.get("ok") or e.get("action") not in ("CARD", "CARD-BACK") or not _AT.match(str(e.get("at") or "")): continue
        k = (str(e.get("visit") or ""), e.get("rule")); t = (e["at"], i)
        if e["action"] == "CARD":
            if k not in card or t > card[k]: card[k] = t
        elif k not in back or t > back[k][0]: back[k] = (t, e)
    return {k: dict(e) for k, (t, e) in back.items() if k not in card or t > card[k]}
def last_actions(lines):
    """visit -> {'acted': last date it was acted on (COUNTING actions that succeeded, or any line that WROTE in AdvancedMD - the re-date's new
    visit), 'card': {rule: date} of the cards that are still out (a card the sweep handed back is not in it), 'card_back': {rule: the day it was
    handed back}, 'tries': n, 'death': day the deceased guard held it (a HOLD-DEATH line), 'new_visit': a re-date's new visit,
    'rules': {rule: last date a COUNTING action of that rule went through} (William 12/5/2026: ONE secondary claim after 'not found'),
    'noplan': the day the insurance look-up found no plan for the cost-share (a NOPLAN line - answer 4)}."""
    out = {}
    for e in lines:
        v = str(e.get("visit") or ""); d = _date(e.get("at"))
        if not v or not d: continue
        s = out.setdefault(v, {"acted": None, "card": {}, "tries": 0, "rules": {}})
        if e.get("action") == "CARD":      # a card counts once it went into a board file (ok) - a card only in the outbox is proposed again
            if e.get("ok"): s["card"][e.get("rule")] = max(d, s["card"].get(e.get("rule")) or d)
        elif e.get("action") == "HOLD-DEATH":      # the deceased guard did not clear the visit: held for good - the date-of-death rule decides (void)
            s["death"] = max(d, s.get("death") or d)
        elif e.get("action") == "NOPLAN":          # the look-up found no Medicaid or supplement plan behind Medicare: the usual cost-share rule
            if e.get("ok"): s["noplan"] = max(d, s.get("noplan") or d)
        elif e.get("action") in COUNTING and e.get("ok"):
            s["tries"] += 1; s["acted"] = max(d, s["acted"] or d)
            if e.get("rule"): s["rules"][e["rule"]] = max(d, s["rules"].get(e["rule"]) or d)
        if e.get("wrote"):                 # a partial write counts as acted at once (the independent review of 11/26/2026: a re-date whose charge step
            s["acted"] = max(d, s["acted"] or d)      # faulted was 'not acted on', and every start made another new visit)
        if e.get("new_visit"): s["new_visit"] = str(e.get("new_visit"))
    for (v, rule), e in card_backs(lines).items():      # a hand-back that stands ends the open-card hold: the rule may card the visit again
        s = out.get(v)
        if s is None: continue
        s["card"].pop(rule, None); s.setdefault("card_back", {})[rule] = _date(e.get("at"))
    return out
def ended_markers(lines):
    """William 12/5/2026 (rule 3): chart -> [{'code', 'end', 'first', 'at'}] - the secondaries the actor (or a chat pass) END-DATED after their
    'no coverage' answers (the act register's ENDDATE lines that went through). The planner sends the visits after such an end date to the
    insurance look-up while the secondary's window is open, never to a cost-share write-off: with the dead plan gone, the ageing engine reads
    'primary paid, no secondary on the chart' (WOCLTREQ) before the look-up has looked."""
    out = {}
    for e in lines:
        if e.get("action") != "ENDDATE" or not e.get("ok"): continue
        pid = _digits(e.get("pid")); end = _date(e.get("enddate"))
        if not pid or not end or not str(e.get("code") or "").strip(): continue
        out.setdefault(pid, []).append({"code": str(e["code"]).strip(), "end": end, "first": _date(e.get("first_dos")), "at": _date(e.get("at"))})
    return out
def lookup_card_charts(lines):
    """chart -> the day William's INSURANCE LOOK-UP card (OWNER-LOOKUP-NONE-1205) went into a board file: ONE card stands for every visit of
    the chart that waits on the look-up (William 12/5/2026) - the chart's look-up rows are held while it is up, no look-up bought again."""
    back = card_backs(lines)      # 12/10/2026: a look-up card that was handed back no longer holds its chart
    out = {}
    for e in lines:
        if e.get("action") == "CARD" and e.get("rule") == "OWNER-LOOKUP-NONE-1205" and e.get("ok") and _digits(e.get("pid")) \
                and (str(e.get("visit") or ""), e.get("rule")) not in back:
            d = _date(e.get("at")); pid = _digits(e.get("pid"))
            if d: out[pid] = max(d, out.get(pid) or d)
    return out
def merge_registers(src, dst):
    """Overlapping runs (the independent review of 11/26/2026, finding 6): right before a live pass, after `git pull --ff-only`, the repository's
    act registers and rebill log are merged INTO this workspace's registers folder - every line of practices/ehpa/registers/work_queue_act_*.jsonl
    (not the _dry files) and rebill_log.jsonl that the workspace copy lacks is appended; nothing is removed or rewritten. So a run that started
    before another run's end-of-run mirror still sees that run's actions and rebills, and the mirror's overwrite of rebill_log.jsonl keeps them.
    -> (files touched, new act lines, new rebill lines)."""
    if not (src and dst and os.path.isdir(src)) or os.path.realpath(src) == os.path.realpath(dst): return 0, 0, 0
    os.makedirs(dst, exist_ok=True)
    files = n_act = n_rb = 0
    names = sorted(os.path.basename(p) for p in glob.glob(os.path.join(src, "work_queue_act_*.jsonl")) if not p.endswith("_dry.jsonl")) + ["rebill_log.jsonl"]
    for name in names:
        sp, dp = os.path.join(src, name), os.path.join(dst, name)
        try: lines = [l for l in open(sp).read().splitlines() if l.strip()]
        except OSError: continue
        try: old = open(dp).read()
        except OSError: old = ""
        have = set(old.splitlines())
        new = [l for l in lines if l not in have]
        if not new: continue
        with open(dp, "a") as fh: fh.write(("\n" if old and not old.endswith("\n") else "") + "\n".join(new) + "\n")
        files += 1
        if name == "rebill_log.jsonl": n_rb += len(new)
        else: n_act += len(new)
    return files, n_act, n_rb
def rebill_dates(paths):
    """visit -> the last day a rebill went out (registers/rebill_log.jsonl, written by amd.rebill_charge for every helper)."""
    out = {}
    for p in paths:
        try: lines = open(p).read().splitlines()
        except OSError: continue
        for l in lines:
            try: e = json.loads(l)
            except ValueError: continue
            v = _digits(e.get("visit")); d = _date(e.get("at"))
            if v and d and (v not in out or d > out[v]): out[v] = d
    return out
def worked_visits(lines):
    """visit -> {'pid', 'at' (first day the queue worked it - a resend, re-route, fix or card), 'actions'} - the claims whose payments count
    as recovered (write-offs close a balance; they recover nothing)."""
    out = {}
    for e in sorted(lines, key=lambda x: str(x.get("at"))):
        if e.get("action") in ("WRITE_OFF", "WOINSBANK", "HOLD-DEATH", "ENDDATE", "NOPLAN", "CARD-BACK", "PROOF") or not e.get("ok"): continue      # a card counts once it went into a board file; a death hold, an end-date and a look-up's 'no plan' sent nothing; a hand-back and a proof read sent nothing either
        v = str(e.get("visit") or ""); d = _date(e.get("at"))
        if not v or not d: continue
        w = out.setdefault(v, {"pid": str(e.get("pid") or ""), "at": d.isoformat(), "actions": []})
        w["actions"].append(e.get("action"))
        if not w["pid"] and e.get("pid"): w["pid"] = str(e.get("pid"))
    return out
def paid_since(payments, at):
    """Insurance payments dated after the action day: payments = [(date, amount)]; at = the action day (date or ISO text)."""
    a = _date(at)
    return round(sum(_money(amt) for d, amt in payments if a and _date(d) and _date(d) > a), 2)
def week_of(today):
    mon = today - datetime.timedelta(days=today.weekday()); return mon, mon + datetime.timedelta(days=6)
def recovered_block(worked, payments_by_visit, lines, today, baseline=None):
    """The 'recovered' block of working_denials_latest.json and the button report (William 11/26/2026, B4).
    worked = worked_visits(); payments_by_visit = visit -> [(date, amount)] insurance payments read live; lines = act_lines()."""
    mon, sun = week_of(today); lmon, lsun = mon - datetime.timedelta(days=7), mon - datetime.timedelta(days=1)
    def window(a, b):
        amt, n = 0.0, 0
        for v, w in worked.items():
            got = sum(_money(x) for d, x in payments_by_visit.get(v, []) if _date(d) and a <= _date(d) <= b and _date(d) > _date(w["at"]))
            if got > 0: amt += got; n += 1
        return round(amt, 2), n
    rec, n = window(mon, sun); lrec, ln = window(lmon, lsun)
    resent = [e for e in lines if e.get("ok") and e.get("action") in ("RESEND", "SECONDARY", "REROUTE", "FIX_DX", "HOSPICE_GV", "REDATE") and _date(e.get("at")) and mon <= _date(e.get("at")) <= sun]
    wo = collections.defaultdict(float)
    for e in lines:
        if e.get("ok") and e.get("action") in ("WRITE_OFF", "WOINSBANK") and _date(e.get("at")) and mon <= _date(e.get("at")) <= sun:
            wo[e.get("code") or "?"] += _money(e.get("dollars"))
    total = {v: paid_since(payments_by_visit.get(v, []), w["at"]) for v, w in worked.items()}
    block = {"week": "%s..%s" % (mon.isoformat(), sun.isoformat()), "recovered": rec, "claims": n,
             "resent": round(sum(_money(e.get("dollars")) for e in resent), 2), "resent_claims": len({str(e.get("visit")) for e in resent}),
             "written_off": {k: round(v, 2) for k, v in sorted(wo.items())}, "written_off_total": round(sum(wo.values()), 2),
             "last_week": {"week": "%s..%s" % (lmon.isoformat(), lsun.isoformat()), "recovered": lrec, "claims": ln},
             "since_start": {"recovered": round(sum(total.values()), 2), "claims": sum(1 for x in total.values() if x > 0), "worked": len(worked)}}
    if baseline: block["baseline"] = baseline
    wtxt = ", ".join("%s $%.2f" % (k, v) for k, v in block["written_off"].items()) or "none"
    block["line"] = ("Recovered this week (%s - %s): $%.2f on %d claims (insurance payments posted Mon-Sun on claims the queue worked, after the action); "
                     "re-sent $%.2f; written off $%.2f by code (%s)" % (mon.strftime("%m/%d"), sun.strftime("%m/%d"), rec, n, block["resent"], block["written_off_total"], wtxt))
    if baseline:
        block["line"] += "; baseline before the queue: %s rebills on %s visits, $%.2f paid after them on %s visits" % (
            baseline.get("rebills"), baseline.get("visits"), _money(baseline.get("paid_after")), baseline.get("paid_visits"))
    return block


# ---------------------------------------------------------------- Treasury (decision 2: WOINSBANK only on a matched deposit)
def treasury_checks(paths):
    """Check / EFT numbers that match a deposit on the Treasury ledger -> {normalized check number: deposit date}. ONLY rows whose status is
    exactly MATCHED count - in every file, deposits_ledger.csv (date, amount, descriptor, family, era_check, status) and availity_remit_recon_*.csv
    alike. A row with any other status (PROBABLE / POSSIBLE: a guess by amount and lag; NO-ERA, UNKNOWN, NO-DEPOSIT ...) or with no status at
    all never counts: the ledger's era_check is a lag-based guess until a MATCHED row confirms check and amount (the independent review of
    11/26/2026, finding 1 - the filter used to run only on files that also had a deposit_date column, so on the real ledger it never ran)."""
    out = {}
    for p in [x for x in (paths or []) if x]:
        try: rows = list(csv.DictReader(open(p, newline="", encoding="utf-8-sig")))
        except OSError: continue
        for r in rows:
            low = {str(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
            if low.get("status", "").strip().upper() != "MATCHED": continue      # every file: only a MATCHED row is a deposit matching the check
            for k in ("era_check", "check", "check_number", "checknumber", "check/eft #", "trace"):
                c = norm_check(low.get(k))
                if c: out.setdefault(c, low.get("deposit_date") or low.get("date") or "")
    return out


# ---------------------------------------------------------------- the inputs
def era_lines(paths):
    """The denial lines of dismissed checks (era_clear.py, three shapes since 9/20/2026) -> [{visitid, pid, charges, carrier, dos, when, ...}].
    The chart NUMBER the newer files carry is not copied (some charts are numbered with a member id)."""
    out = []
    for p in paths:
        j = _load(p)
        if j is None: continue
        stamp = os.path.basename(p)
        if isinstance(j, list):                                     # 11/7/2026 era_clear.save_denials
            for v in j:
                if not isinstance(v, dict) or not v.get("visitid"): continue
                ch = [{"cpt": str(c.get("cpt") or "").strip(), "charge": _digits(c.get("chargedetailid")),
                       "carc": [(str(a.get("grp") or "")[:2].upper(), norm(a.get("code"))) for a in (c.get("carc") or []) if a.get("code")],
                       "rarc": [r for r in (c.get("rarc") or []) if r and not str(r).startswith("#")]} for c in (v.get("charges") or [])]
                out.append({"visitid": _digits(v.get("visitid")), "pid": "", "carrier": str(v.get("carrier") or "").strip(), "dos": str(v.get("dos") or "")[:10],
                            "claimstatus": v.get("claimstatus"), "charges": ch, "rarc": [r for r in (v.get("rarc") or []) if r and not str(r).startswith("#")],
                            "when": str(v.get("when") or v.get("deposit") or ""), "icn": "", "file": stamp})
        elif isinstance(j, dict) and isinstance(j.get("lines"), list):  # 10/2026 per-check files
            for l in j["lines"]:
                if not isinstance(l, dict) or not l.get("visitid"): continue
                carc = [(str(c[0])[:2].upper(), norm(c[0])) for c in (l.get("carc") or []) if isinstance(c, (list, tuple)) and c]
                out.append({"visitid": _digits(l.get("visitid")), "pid": _digits(l.get("pid")), "carrier": "", "dos": str(l.get("dos") or "")[:10], "claimstatus": None,
                            "charges": [{"cpt": str(l.get("cpt") or "").strip(), "charge": _digits(l.get("chargeid")), "carc": carc, "rarc": [r for r in (l.get("rarc") or []) if r and not str(r).startswith("#")]}],
                            "rarc": [], "when": str(j.get("stamp") or j.get("checkdate") or ""), "icn": str(l.get("icn") or ""), "file": stamp})
        elif isinstance(j, dict) and isinstance(j.get("by_code"), dict):  # 10/11/2026 by-code file
            for code, rows in j["by_code"].items():
                parts = [x.strip() for x in str(code).split("+") if x.strip()]      # a key may join two reasons: '45+PR1', '197+CO45'
                carc = [(x[:2].upper() if x[:2].upper() in ("CO", "PR", "OA", "PI", "CR") else "", norm(x)) for x in parts]
                for l in rows or []:
                    if not isinstance(l, dict) or not (l.get("vid") or l.get("visitid")): continue
                    out.append({"visitid": _digits(l.get("vid") or l.get("visitid")), "pid": _digits(l.get("pid")), "carrier": "", "dos": str(l.get("dos") or "")[:10],
                                "claimstatus": l.get("claimstatus"), "charges": [{"cpt": str(l.get("cpt") or "").strip(), "charge": _digits(l.get("cdid")), "carc": carc, "rarc": []}],
                                "rarc": [], "when": str(j.get("stamp") or ""), "icn": "", "file": stamp})
    return out
def claimstatus_rows(paths):
    """vid -> {'checks': [...], 'paid_on', 'paid', 'icn', 'by': {carrier asked: the same four of that carrier's answers alone}} from the
    claim-status run files (payments: check, date, amount, payerClaim). Since William's answer 3 of 12/5/2026 a visit can be asked of its
    secondary as well as its primary: a paid-not-posted row takes the checks of the payer that said 'paid' only ('by')."""
    out = {}
    for p in paths:
        j = _load(p)
        rows = j if isinstance(j, list) else (list(j.values()) if isinstance(j, dict) else [])
        for r in rows:
            if not isinstance(r, dict): continue
            v = _digits(r.get("visitid") or r.get("vid"))
            if not v: continue
            car = str(r.get("carrier") or "").strip()
            s = out.setdefault(v, {"checks": [], "paid_on": "", "paid": 0.0, "icn": "", "carrier": car, "by": {}})
            b = s["by"].setdefault(car, {"checks": [], "paid_on": "", "paid": 0.0, "icn": ""})
            for pay in r.get("payments") or []:
                c = str(pay.get("check") or "").strip()
                for t in (s, b):
                    if c and c not in t["checks"]: t["checks"].append(c); t["paid"] = round(t["paid"] + _money(pay.get("amount")), 2)
                    t["paid_on"] = max(t["paid_on"], str(pay.get("date") or "")[:10])
                    t["icn"] = t["icn"] or str(pay.get("payerClaim") or "")
            for l in (r.get("status") if isinstance(r.get("status"), list) else []) or []:
                if isinstance(l, dict):
                    for t in (s, b): t["icn"] = t["icn"] or str(l.get("payerClaim") or "")
    return out
def watch_visits(path):
    w = _load(path, {}) or {}
    items = w if isinstance(w, list) else w.get("items", [])
    return {_digits(v.get("visitid") or v.get("visit") or v.get("vid")) for it in items if isinstance(it, dict) for v in it.get("visits", []) if isinstance(v, dict)}
def enrollment_holds(path):
    """registers/enrollment_holds.json: {"items": [{"clinician", "payer", "reason", "until": "YYYY-MM-DD", "card", "visits": [{"visitid"}]}]}
    -> {visit id: until date} for the items still in force (11/27/2026, Pam's Humana enrollment)."""
    w = _load(path, {}) or {}
    out = {}
    for it in (w if isinstance(w, list) else w.get("items", [])):
        if not isinstance(it, dict): continue
        until = _date(it.get("until"))
        for v in it.get("visits", []):
            vid = _digits((v or {}).get("visitid") or (v or {}).get("vid")) if isinstance(v, dict) else _digits(v)
            if vid: out[vid] = until
    return out
def board_charts(dirs):
    """The charts waiting on William's turn for a FACE SHEET, a card or a number in the newest board_turn_<stamp>.json (facesheets_needed.py): their
    insurance is in question, so the board holds every visit of them. A 'decision' card holds only its own visit (the queue's own cards are
    decisions, one per visit - the actor tracks them by visit in its register)."""
    # newest by the stamp's DIGITS: the file names mix two spellings (board_turn_20261203T0040Z and board_turn_2026-12-05T0039Z), and a plain name
    # sort put the 12/03 file after the 12/05 one ('0' > '-'), so the queue held visits on a two-day-old board (the review of 12/5/2026)
    files = sorted({p for d in dirs for p in glob.glob(os.path.join(d, "board_turn_*.json"))}, key=lambda p: (_digits(os.path.basename(p)), os.path.basename(p)))
    if not files: return set(), None
    j = _load(files[-1], {}) or {}
    return {_digits(c) for r in j.get("rows", []) if isinstance(r, dict) and r.get("kind") != "decision" for c in (r.get("charts") or []) if _digits(c)}, os.path.basename(files[-1])


# ---------------------------------------------------------------- the decision for one visit
def _row(ev, rule, today, due=None, **kw):
    step, turn = RULES[rule][0], RULES[rule][1]
    r = {"visitid": ev["visitid"], "pid": ev.get("pid") or "", "charge": ev.get("charge") or "", "payer": ev.get("payer") or "", "dos": ev.get("dos") or "",
         "cpts": " ".join(sorted(ev.get("cpts") or [])), "codes": sorted(ev.get("codes_g") or []), "rarc": sorted(ev.get("rarc") or []),
         "amount": _money(ev.get("amount")), "step": step, "rule": rule, "turn": turn, "due": (due or today).isoformat(), "tries": ev.get("tries", 0),
         "icn": ev.get("icn") or "", "sent": ev.get("sent") or "", "source": sorted(ev.get("source") or []),
         "basis": min(ev.get("basis") or [today]).isoformat()}      # the day of the oldest evidence read: a payment after it = a payment since the plan
    r.update({k: v for k, v in kw.items() if v not in (None, "", [])})
    return r

def decide(ev, ctx):
    """One visit's evidence -> its queue row (or None when nothing is to be done). ev: visitid, pid, payer, dos, cpts, mods, amount, codes
    (CARC set), codes_g ('CO16' style), rarc, aging (the aging row), cs (ledger row), cs_pay (claimstatus payments), secondary, sent."""
    today = ctx["today"]; vid = ev["visitid"]; a = ev.get("aging") or {}; cs = ev.get("cs") or {}
    dos = _date(ev.get("dos")); age = (today - dos).days if dos else None
    payer = ev.get("payer") or ""; secs = [s for s in str(ev.get("secondary") or a.get("secondary") or "").split() if s]
    rule_txt = str(a.get("rule") or ""); rec = str(a.get("rec") or "")
    is_secondary = bool(str(a.get("paid_by") or "").strip()) and payer not in str(a.get("paid_by") or "").split()
    is_ccm = bool(set(ev.get("cpts") or []) & CCM_CODES)
    # 0. an appeal William sent: the 30-day follow-up
    sent = ctx["appeals"].get(vid)
    if sent and _date(sent):
        due = _date(sent) + datetime.timedelta(days=WAIT_DAYS)
        return _row(ev, "FOLLOWUP-APPEAL-1126", today, due=max(due, today), appeal_sent=sent)
    # 1. holds
    if payer == "FLO99" or "FLO99" in secs: return _row(ev, "HOLD-FLO99-0922", today)
    if vid in ctx["watch"]: return _row(ev, "HOLD-TF-WATCH-1006", today)
    hold_until = (ctx.get("enroll_hold") or {}).get(vid, False)
    if hold_until is not False and (hold_until is None or today <= hold_until):
        return _row(ev, "HOLD-ENROLLMENT-1127", today, due=hold_until or today + datetime.timedelta(days=30))
    if ev.get("pid") and ev["pid"] in ctx["board"]: return _row(ev, "HOLD-BOARD", today)
    if rule_txt.startswith("DOS after the Medicare date of death") or "13" in (ev.get("codes") or set()): return _row(ev, "HOLD-DEATH", today)
    held = (ctx["acted"].get(vid) or {}).get("death")      # the actor's deceased guard did not clear this visit (a HOLD-DEATH register line): held for good
    if held: return _row(ev, "HOLD-DEATH", today, held_since=held.isoformat())
    if payer == "AET12" or "AET12" in secs: return _row(ev, "HOLD-AET12-0921", today)
    row = _decide_step(ev, ctx, age, payer, secs, rule_txt, rec, is_secondary, is_ccm, cs)
    if row is None: return None
    last = ctx["acted"].get(vid) or {}
    # 12/5/2026 (the second review): a RESEND whose payer is the secondary (another plan paid on the visit) meets the holds of BILL-SECONDARY -
    # a 'not found' claim-status answer or a silence past 61 days does not make a direct claim to VA, an Advantage plan or Florida Blue behind
    # Original Medicare stand, nor one outside the secondary's window (9 Florida Blue rows behind Medicare were one 'not found' from such a send)
    if row["step"] == "RESEND" and is_secondary:
        held = _secondary_hold(ev, a, payer, bool(MEDICARE_CODES & set(str(a.get("paid_by") or "").split())), today,
                               {"secondary": payer, "paid_on": str(a.get("paid_on") or "")[:10], "was": row["rule"]}, last=last)
        if held: row = held
    # William 12/5/2026 (answer 3): a secondary that has no record of the claim gets ONE claim - a 'not found' again after it (a second
    # 'not found' in its claim-status history, or the one claim already sent since the primary's payment) is William's card, never a loop
    if row["rule"] == "RESEND-NOT-ON-FILE-1110" and is_secondary:
        ppaid = _date(a.get("paid_on")) or _date(a.get("denied")); rules = last.get("rules") or {}; nf_day = rules.get("RESEND-NOT-ON-FILE-1110")
        one = bool(rules.get("BILL-SECONDARY-NOTFOUND-1205")) or bool(nf_day and (not ppaid or nf_day >= ppaid))
        if _not_found(cs) >= 2 or one:
            row = _row(ev, "OWNER-CROSSOVER-SILENT-0921", today, payer=payer, secondary=payer, was=row["rule"],
                       kind="secondary %s: 'not found' again after the one secondary claim" % payer, cs_note="'not found' again after the one secondary claim")
    # 2. guards on every row: past 12 months, acted on in the last 30 days, a card already on his turn
    # (a secondary is timely from the primary's remit - rules.md 9/7/2026 - so billing the secondary, and a secondary balance, are never held here)
    # (the look-up's rows are a SECONDARY's cost-share behind a primary that paid inside 12 months - timely from that remit, never held here)
    if row["step"] in ("FIX_DX", "HOSPICE_GV", "REDATE", "RESEND", "CASCADE") and row["rule"] not in LOOKUP_RULES and not is_secondary and age is not None and age > 365:
        row = _row(ev, "OWNER-PAST-12M-1120", today, was=row["rule"])
    acted = max([d for d in (last.get("acted"), ctx["rebilled"].get(vid)) if d] or [None], key=lambda d: d or datetime.date.min)
    if acted and (today - acted).days < WAIT_DAYS and row["turn"] in ("claude", "run") and row["step"] != "FOLLOW_UP":
        return _row(ev, "WAIT-ACTED-30D", today, due=acted + datetime.timedelta(days=WAIT_DAYS), was=row["rule"], last_action=acted.isoformat())
    sec_ = str(row.get("secondary") or row.get("payer") or "").strip()
    asked_ = _date(((ev.get("cs_sec") or {}).get(sec_) or {}).get("asked")) or _date(cs.get("asked"))
    if acted and row["rule"] in ("OWNER-CROSSOVER-SILENT-0921", "STATUS-SECONDARY-1205", "BILL-SECONDARY-NOTFOUND-1205") and (today - acted).days < RESEND_AFTER["secondary"] \
            and not (asked_ and asked_ > acted):
        # re-sent since the snapshot: its answer is awaited first (a claim-status answer asked AFTER that action is already its answer)
        return _row(ev, "WAIT-CROSSOVER-0921", today, due=acted + datetime.timedelta(days=RESEND_AFTER["secondary"]), payer=row["payer"], secondary=row.get("secondary"),
                    why=row.get("why"), was=row["rule"], last_action=acted.isoformat())
    if row["turn"] == "william" and row["rule"] in (last.get("card") or {}):
        return _row(ev, "HOLD-OPEN-CARD", today, was=row["rule"], card_made=last["card"][row["rule"]].isoformat())
    lc = (last.get("card") or {}).get("OWNER-LOOKUP-NONE-1205") or (ctx.get("lookup_cards") or {}).get(ev.get("pid") or "")
    if row["rule"] in LOOKUP_RULES and lc:      # the look-up found nothing: his card for the chart is up - no look-up bought again
        return _row(ev, "HOLD-OPEN-CARD", today, was=row["rule"], card_made=lc.isoformat())
    po = (last.get("card") or {}).get("OWNER-PAID-LEFT-OUT-1205")
    if row["rule"] in LOOKUP_RULES and po:      # answer 4: the look-up's plan leaves out the plan that paid - his card says which was live
        return _row(ev, "HOLD-OPEN-CARD", today, was=row["rule"], card_made=po.isoformat())
    return row

def _not_found(L):
    """How many 'not found' answers the claim-status ledger row holds in its history (kept across a fresh start - cs_rules.record)."""
    return sum(1 for h in ((L or {}).get("history") or []) if isinstance(h, (list, tuple)) and len(h) > 1 and h[1] == "not found")

def _silent_secondary(ev, today, sec, sent, paid, why=None, medicare=False, last=None):
    """'Primary paid - the cost-share belongs to the live secondary', but the claim was billed ON/AFTER the primary's payment: the crossover
    signature of rules.md 9/21/2026 (billed date = the primary's posting date, claim run N/A) or the secondary AdvancedMD sent itself - the
    secondary already HOLDS the claim. Never a second claim before it answers (the independent review of 11/26/2026, finding 3): its answer is
    awaited 61 days from that bill (the aging band of a secondary). William 12/5/2026 (answer 3): then the Sunday claim status asks the
    SECONDARY itself (crossover_status_rows adds the row with the secondary as its payer - until then it asked only the primary that paid,
    'payment posted for this payer') wherever the secondary answers electronically (CS_SECONDARY_ROUTE), and its answer decides here:
    'paid' -> the paid-not-posted path (WOINSBANK on a Treasury match), 'not found' -> ONE secondary claim (BILL-SECONDARY-NOTFOUND-1205; never
    to Florida Blue behind Medicare, never a second time), 'not eligible' or a coverage status (88 / 97) -> the insurance look-up, a
    Medicaid-family $0 -> WOCAID2ND, any other $0 or denial -> William, a hand-off -> William. A secondary whose claim status cannot be asked
    (TRICARE For Life, AARP), or a claim over a year old, stays William's card: ask it by portal or phone. `sent` is the day the secondary got
    the claim, `last` the visit's register summary (last_actions)."""
    why = why or "the secondary %s already holds the claim: billed %s, on/after the primary's payment %s - claim status, never a second claim (rules.md 9/21/2026)" % (sec, sent.isoformat(), paid.isoformat())
    a = ev.get("aging") or {}
    L = (ev.get("cs_sec") or {}).get(sec) or (ev.get("cs") or {} if str(ev.get("payer") or "").strip() == sec else {})
    ans, final = str(L.get("answer") or ""), bool(L.get("final"))
    ppaid = _date(a.get("paid_on")) or _date(a.get("denied")) or paid       # the primary's own payment: the secondary's 12-month window runs from it
    closed = bool(ppaid and (today - ppaid).days > 365)
    days = (today - sent).days; limit = RESEND_AFTER["secondary"]
    asked = " (claim status of %s asked %s)" % (sec, L.get("asked") or "?")
    window = lambda what: _row(ev, "HOLD-SEC-WINDOW-1205", today, payer=sec, secondary=sec, paid_on=ppaid.isoformat(),
                               why="the secondary %s %s, and the primary's payment %s is over 12 months old (10/15 rule)" % (sec, what, ppaid.isoformat()))
    card = lambda note: _row(ev, "OWNER-CROSSOVER-SILENT-0921", today, payer=sec, secondary=sec, why=why, days_silent=days, cs_note=note,
                             kind="secondary %s silent %d days since it got the claim" % (sec, days))
    if ans == "paid" and final:
        pay = ((ev.get("cs_pay") or {}).get("by") or {}).get(sec) or {}
        return _row(ev, "WO-PAID-NOT-POSTED-1102", today, code="WOINSBANK", payer=sec, secondary=sec, checks=pay.get("checks") or [], paid=pay.get("paid") or None,
                    paid_on=pay.get("paid_on") or "", why="the secondary %s says paid%s - never posted" % (sec, asked))
    st = str(L.get("status") or "").split("/")[-1]
    if ans == "not eligible" or (ans in ("finalized at $0", "denied") and final and st in ("88", "97")):
        what = "said %s on the DOS%s" % ("not eligible" if ans == "not eligible" else "claim status %s" % L.get("status"), asked)
        if closed: return window(what)
        return _row(ev, "LOOKUP-DEAD-SECONDARY-1205", today, payer=sec, secondary=sec, paid_on=ppaid.isoformat() if ppaid else "",
                    why="the secondary %s %s - the insurance look-up finds the plan in force on DOS %s for the cost-share and answers --reroute <visit>=<the primary's "
                        "sequence>,<that plan's sequence> or --no-plan <visit>" % (sec, what, ev.get("dos") or "?"))
    if ans == "not found":
        if closed: return window("has no record of the claim%s" % asked)
        if sec in CROSSOVER_ONLY and medicare:
            return card("Florida Blue has no record of Medicare's crossover - no direct claim can go to it (William 9/13/2026)")
        if _not_found(L) >= 2 or ((last or {}).get("rules") or {}).get("BILL-SECONDARY-NOTFOUND-1205"):
            return card("'not found' again after the one secondary claim")
        return _row(ev, "BILL-SECONDARY-NOTFOUND-1205", today, payer=sec, secondary=sec, paid_on=ppaid.isoformat() if ppaid else "",
                    why="the secondary %s has no record of the claim it got %s%s - ONE claim to it (William 12/5/2026, answer 3)" % (sec, sent.isoformat(), asked))
    if ans in ("finalized at $0", "denied") and final:
        if ans == "finalized at $0" and sec in MEDICAID_FAMILY:
            return _row(ev, "WO-CROSSOVER-0911", today, code="WOCAID2ND", payer=sec, secondary=sec,
                        why="the Medicaid-family secondary %s finalized the cost-share at $0%s - contractual" % (sec, asked))
        return _row(ev, "OWNER-NO-RULE", today, payer=sec, secondary=sec, status=L.get("status"),
                    kind="claim status %s from the secondary %s with no denial reason on file" % (ans, sec))
    if L.get("stopped"):
        return _row(ev, "OWNER-HANDOFF-1110", today, payer=sec, secondary=sec, kind="claim status of the secondary %s handed off (%s)" % (sec, ans or "no usable answer"))
    if days < limit:
        return _row(ev, "WAIT-CROSSOVER-0921", today, due=sent + datetime.timedelta(days=limit), payer=sec, secondary=sec, why=why, days_silent=days)
    if sec in CS_SECONDARY_ROUTE and days < 365:
        return _row(ev, "STATUS-SECONDARY-1205", today, due=today + datetime.timedelta(days=(6 - today.weekday()) % 7), payer=sec, secondary=sec, why=why, days_silent=days)
    return card("over a year since the secondary got the claim - the Sunday claim status asks no claim that old (rules.md 11/10/2026)" if sec in CS_SECONDARY_ROUTE
                else "its claim status cannot be asked electronically")

def _secondary_hold(ev, a, sec, medicare, today, kw, last=None):
    """The secondary claims the payer or AdvancedMD refuses, or a standing rule forbids (the work-queue review of 12/5/2026) -> the row that
    holds the claim instead, or None when nothing stands in the way. `sec` is the secondary's carrier code, `medicare` whether Original Medicare
    paid on the visit, `a` the ageing row (paid_on / denied / sent), `last` the visit's register summary. Used for BILL-SECONDARY and, since the
    second review of 12/5/2026, for a RESEND whose payer is the secondary: a 'not found' claim-status answer or a silence does not make the
    same claim stand. William 12/5/2026 (answer 4): VA and an Advantage plan behind Original Medicare go to the insurance look-up first
    (LOOKUP-SEC-VA-MA-1205: a Medicaid or supplement plan in force on the DOS is billed); once the look-up found none (a NOPLAN line), the
    usual cost-share rule - WAIT-COSTSHARE-12M, then WOCLTREQ once the visit is a year old (WO-COSTSHARE-1205)."""
    paid = _date(a.get("paid_on")) or _date(a.get("denied")); sent = _date(a.get("sent"))
    vama = bool(medicare) and (sec in VA_CODES or sec in MA_SECONDARY)
    noplan = (last or {}).get("noplan")
    if vama and noplan:          # before the window test: a closed window later must not strand a visit the look-up already answered
        dos = _date(ev.get("dos"))
        why = ("the look-up found no Medicaid or supplement plan behind Medicare on DOS %s (%s on the chart; --no-plan %s) - the usual cost-share rule: "
               "WOCLTREQ once the visit is a year old (William 12/5/2026, answer 4)" % (ev.get("dos") or "?", sec, noplan.isoformat()))
        if dos and (today - dos).days > 365: return _row(ev, "WO-COSTSHARE-1205", today, code="WOCLTREQ", why=why, **kw)
        return _row(ev, "WAIT-COSTSHARE-12M", today, due=(dos + datetime.timedelta(days=366)) if dos else today, code="WOCLTREQ", why=why, **kw)
    if paid and (today - paid).days > 365:
        return _row(ev, "HOLD-SEC-WINDOW-1205", today, why="the primary's payment %s is over 12 months old (10/15 rule)" % paid.isoformat(), **kw)
    if vama:
        return _row(ev, "LOOKUP-SEC-VA-MA-1205", today, why="%s %s is on the chart behind Medicare, which paid %s - never a secondary to Medicare: the look-up checks DOS %s for a "
                    "Medicaid or supplement plan and answers --reroute <visit>=<Medicare's sequence>,<that plan's sequence>; an Advantage plan in force: "
                    "--reroute <visit>=<its sequence> (William's card); nothing found: --no-plan <visit>" % (
                        "VA" if sec in VA_CODES else "the Advantage plan", sec, paid.isoformat() if paid else "(date not on file)", ev.get("dos") or "?"), **kw)
    # (12/5/2026, the secondary sweep: the 'payment dated 13+ months after the DOS = a re-posted remit' hold is gone - Humana paid 9 such claims)
    if sec in CROSSOVER_ONLY and medicare:            # Florida Blue: Medicare's crossover carries the claim - wait for its answer, then claim status
        anchor = paid or sent or today
        return _silent_secondary(ev, today, sec, anchor, anchor, why="Florida Blue takes Medicare's crossover (William 9/13/2026, board row bcbs-secondary-dcn-0910): never a "
                                 "direct secondary claim, on either frequency - its answer is awaited 61 days from Medicare's payment (%s), then claim status" % (
                                     paid.isoformat() if paid else "date not on file"), medicare=True, last=last)
    return None

def crossover_claim(a, today):
    """William 12/5/2026 (answer 3): the ageing row of a cost-share the SECONDARY already holds -> (secondary, anchor date, medicare) or None.
    The row is 'primary paid - the cost-share belongs to the live secondary' or 'secondary never sent' (CORRECT & RESEND), ONE secondary is left
    once VA and Advantage plans behind Original Medicare are set aside (never a secondary to it - LOOKUP-SEC-VA-MA-1205), and either the claim
    was billed on/after the primary's payment (anchor = that bill) or the secondary is Florida Blue behind Medicare, whose crossover carries the
    claim (anchor = Medicare's payment), inside its 12-month window. The planner and the Sunday claim status (crossover_status_rows) read it alike."""
    if str(a.get("rec") or "") != "CORRECT & RESEND" or not str(a.get("rule") or "").startswith(CROSSOVER_RULES): return None
    payer = str(a.get("payer") or "").strip()
    medicare = payer in MEDICARE_CODES or bool(MEDICARE_CODES & set(str(a.get("paid_by") or "").split()))
    secs = [s for s in str(a.get("secondary") or "").split() if s]
    vama = lambda s: medicare and (s in VA_CODES or s in MA_SECONDARY)
    if medicare and len(secs) > 1: secs = [s for s in secs if not vama(s)] or secs[:1]
    if len(secs) != 1 or vama(secs[0]): return None
    sec = secs[0]; paid = _date(a.get("paid_on")) or _date(a.get("denied")); sent = _date(a.get("sent"))
    if sent and paid and sent >= paid: return sec, sent, medicare
    if sec in CROSSOVER_ONLY and medicare and (paid or sent) and not (paid and (today - paid).days > 365): return sec, paid or sent, medicare
    return None

def crossover_status_rows(rows, today):
    """William 12/5/2026 (answer 3): the rows the Sunday claim status (claim_status_sweep.py) adds to tonight's ageing rows - one per visit
    whose cost-share the secondary already holds (crossover_claim), at a secondary whose claim status can be asked (CS_SECONDARY_ROUTE), under
    a year from the day it got the claim. Each is the ageing row with the SECONDARY as its payer (ledger key visit|secondary); sent and paid_on
    are that day, so cs_rules counts the secondary's 60 days and its year from it; 'crossover' names the primary that paid; the rule no longer
    reads 'primary paid' (cs_rules.posted would take that as an answer already posted); the denial codes stay only when the denial is dated
    after that day (then it is the secondary's own answer)."""
    out = []
    for r in rows or []:
        if not isinstance(r, dict): continue
        cx = crossover_claim(r, today)
        if not cx: continue
        sec, anchor, _ = cx
        if sec not in CS_SECONDARY_ROUTE or (today - anchor).days >= 365: continue
        primary_code = str(r.get("payer") or "").strip()
        d = dict(r, payer=sec, sent=anchor.isoformat(), paid_on=anchor.isoformat(), crossover=primary_code, paid_by=str(r.get("paid_by") or "").strip() or primary_code,
                 rule="secondary %s holds the claim (crossed over / billed on/after the primary's payment) - the claim status asks it (William 12/5/2026)" % sec)
        den = _date(r.get("denied"))
        if not (den and den > anchor): d["carcs"] = ""; d["denied"] = ""
        out.append(d)
    return out

def _ended_lookup(ev, ctx, a, secs, rule_txt, today):
    """William 12/5/2026 (rule 3) -> the LOOKUP-DEAD-SECONDARY-1205 row, or None. The chart carries an ENDDATE marker (ended_markers) for a
    secondary whose end date is before this DOS; the primary paid (the ageing rule reads 'primary paid ...') under 12 months ago - the secondary's
    window is open; and no OTHER live secondary is on the ageing row (once the look-up adds the plan in force, BILL-SECONDARY bills it)."""
    marks = (ctx.get("ended") or {}).get(ev.get("pid") or "") or []
    dos = _date(ev.get("dos"))
    if not marks or not dos or not rule_txt.startswith("primary paid"): return None
    paid = _date(a.get("paid_on"))
    if not paid or (today - paid).days > 365: return None         # the secondary's window is closed: the 10/15 rule decides
    dead = [m for m in marks if m["end"] < dos]
    if not dead or [x for x in secs if x not in {m["code"] for m in dead}]: return None
    m = max(dead, key=lambda m: m["end"])
    return _row(ev, "LOOKUP-DEAD-SECONDARY-1205", today, secondary=m["code"], ended=m["end"].isoformat(), paid_on=paid.isoformat(),
                why="the secondary %s said 'no coverage' and was end-dated %s - the insurance look-up finds the plan in force on DOS %s for the cost-share "
                    "(the primary paid %s), and answers --reroute <visit>=<the primary's sequence>,<that plan's sequence> or --no-plan <visit>" % (
                        m["code"], m["end"].isoformat(), dos.isoformat(), paid.isoformat()))

def _decide_step(ev, ctx, age, payer, secs, rule_txt, rec, is_secondary, is_ccm, cs):
    today = ctx["today"]; codes = set(ev.get("codes") or set()); rarc = set(ev.get("rarc") or set()); a = ev.get("aging") or {}
    ans = str(cs.get("answer") or ""); final = bool(cs.get("final"))
    # paid but never posted (a FINAL 'paid' claim-status answer) - WOINSBANK after a Treasury match (decision 2)
    if ans == "paid" and final:
        pay = ev.get("cs_pay") or {}
        pay = (pay.get("by") or {}).get(str(cs.get("payer") or payer).strip()) or pay      # the checks of the payer that said 'paid' (a visit can be asked of two)
        return _row(ev, "WO-PAID-NOT-POSTED-1102", today, code="WOINSBANK", checks=pay.get("checks") or [], paid=pay.get("paid") or None, paid_on=pay.get("paid_on") or "")
    # William 12/5/2026 (rule 3): a secondary END-DATED after its 'no coverage' answers - the visits after its end date go to the insurance look-up
    # while the secondary's window is open, BEFORE the cost-share write-offs below (WO-OLD-1102, WO-CROSSOVER, WAIT-COSTSHARE)
    row = _ended_lookup(ev, ctx, a, secs, rule_txt, today)
    if row: return row
    # the 11/2 rule: an aging WRITE OFF row past 12 months, by the code of the rule that decided it - never an ageing row that an older engine wrote off
    # for a care-management claim's GV alone (12/5/2026, William's answer "GV + hospice-only write-off": CO-B9 only - that row is worked as a denial below)
    code = code_for(rule_txt)
    ccm_hospice = rule_txt.startswith("CCM denied on a hospice patient"); ccm_b9 = "B9" in str(a.get("carcs") or "").replace(",", " ").split()
    if rec == "WRITE OFF" and code and code != "WOINSBANK" and age is not None and age > 365 and not (ccm_hospice and not ccm_b9):
        return _row(ev, "WO-OLD-1102", today, code=code, aging_rule=rule_txt)      # the actor ties the code to this rule text (code_for)
    # standing write-offs at any age (the aging engine's own rules)
    if rec == "WRITE OFF" and rule_txt.startswith("CCM to straight Medicaid"): return _row(ev, "WO-CCM-MEDICAID-0911", today, code="WONCS")
    if rec == "WRITE OFF" and ccm_hospice and ccm_b9:      # 12/5/2026: CO-B9 only - an ageing row an older engine wrote off for GV alone is worked as a denial (below)
        return _row(ev, "WO-CCM-HOSPICE-1015", today, code="WONCS")
    if rec == "WRITE OFF" and rule_txt.startswith("primary paid, no secondary") and code == "WOCAID2ND": return _row(ev, "WO-CROSSOVER-0911", today, code="WOCAID2ND")
    # a Medicaid-family plan's $0 answer as SECONDARY with only informational / cost-share reasons (OA-23): contractual
    for l in ev.get("era") or []:
        cods = {c for ch in l["charges"] for _, c in ch["carc"]}
        if l.get("claimstatus") == 2 and (l.get("carrier") or payer) in MEDICAID_FAMILY and cods and cods <= {"23", "45", "253", "1", "2", "3", "94"}:
            return _row(ev, "WO-CROSSOVER-0911", today, code="WOCAID2ND", era_file=l.get("file"))
    # denials: the most actionable code decides (the board's own order)
    best = None; lead = lead_cpt(ev.get("cpts"))      # 12/5/2026: read against the visit's billable code, never a reporting line's
    for c in codes:
        dispo, _ = triage_line(c, lead, " ".join(ev.get("mods") or []))
        if is_ccm and c == "B9": dispo = "WRITEOFF"
        if dispo in ("PATIENT", "DUPLICATE", "CONTRACTUAL", "INFO"): continue
        rank = DISPO_ORDER.index(dispo) if dispo in DISPO_ORDER else len(DISPO_ORDER)
        if c == "58" and dispo == "REVIEW": rank = -1
        if best is None or rank < best[0]: best = (rank, dispo, c)
    if best:
        _, dispo, c = best
        if dispo == "WRITEOFF": return _row(ev, "WO-CCM-HOSPICE-1015", today, code="WONCS")
        if dispo == "COB": return _row(ev, "COB-WRONG-PAYER", today)
        if dispo == "TIMELY":
            return _row(ev, "OWNER-APPEAL", today, kind="appeal: timely filing", ask="proof of timely submission" + (" - a secondary's CO-29 is appealed with the primary's remit date" if is_secondary else ""))
        if dispo == "CRED": return _row(ev, "OWNER-CRED", today, kind="credentialing")
        if dispo == "FIX":
            if c == "B9":
                if age is None or age > 365: return _row(ev, "OWNER-HOSPICE-OLD", today)
                # 12/5/2026 (the second review): GV and ONE frequency-1 rebill go to Original Medicare only - during a hospice election Medicare is
                # the payer, so a hospice denial from any other plan is a wrong-payer row (the RULE C look-up, then ONE re-route). Planned as such
                # here, its row is CASCADE, so `--reroute` / `--no-plan` find it (the actor's own check turned it into a listing they never matched)
                if payer and payer not in MEDICARE_CODES:
                    return _row(ev, "COB-WRONG-PAYER", today, why="hospice denial from %s, not Original Medicare - the look-up finds Medicare's plan; a GV re-send goes to Medicare only" % payer)
                return _row(ev, "FIX-HOSPICE-0920", today)
            if c == "151": return _row(ev, "FIX-REDATE-1004", today, redate_to=last_day_of_month(_date(ev["dos"])).isoformat()) if is_ccm and _date(ev.get("dos")) else _row(ev, "OWNER-REVIEW", today, kind="review: CO-151 on a non-CCM line")
            if c in ("16", "11", "146") and rarc & DX_REMARKS: return _row(ev, "FIX-DX-0914", today)
            if c in RECORDS_CODES: return _row(ev, "OWNER-RECORDS", today, kind="records")
            if c in AUTH_CODES: return _row(ev, "OWNER-AUTH", today, kind="authorization")
            return _row(ev, "OWNER-CORRECT", today, kind="correction: CO-%s%s" % (c, (" remark " + ",".join(sorted(rarc))) if rarc else " (remark not on file)"))
        if dispo == "REVIEW":
            if c == "58": return _row(ev, "OWNER-POS-1110", today, kind="place of service")
            if c in APPEAL_CODES: return _row(ev, "OWNER-APPEAL", today, kind="appeal: CO-%s" % c)
            return _row(ev, "OWNER-REVIEW", today, kind="review: CO-%s" % c)
        return _row(ev, "OWNER-NO-RULE", today, kind="no rule for CO-%s" % c)
    # claim-status answers without a denial on file
    if ans == "not found": return _row(ev, "RESEND-NOT-ON-FILE-1110", today)
    if ans == "not eligible": return _row(ev, "COB-WRONG-PAYER", today, why="claim status: not eligible on the date of service")
    if ans in ("finalized at $0", "denied") and final:
        st = str(cs.get("status") or "").split("/")[-1]
        if st in ("88", "97"): return _row(ev, "COB-WRONG-PAYER", today, why="claim status %s" % cs.get("status"))
        if rec not in ("CORRECT & RESEND", "WRITE OFF"):          # with an ageing row its rule reads the posted answer (a $0 to the deductible = cost-share)
            return _row(ev, "OWNER-NO-RULE", today, kind="claim status %s with no denial reason on file" % ans, status=cs.get("status"))
    if cs.get("stopped"): return _row(ev, "OWNER-HANDOFF-1110", today, kind="claim status handed off (%s)" % (cs.get("answer") or "no usable answer"))
    # the aging rules (no denial, no answer)
    if rec == "CORRECT & RESEND":
        if rule_txt.startswith("primary paid - cost-share belongs to the live secondary") or rule_txt.startswith("secondary never sent"):
            medicare = payer in MEDICARE_CODES or bool(MEDICARE_CODES & set(str(a.get("paid_by") or "").split()))
            # 12/5/2026 (the secondary sweep): VA and an Advantage plan never stand behind Original Medicare, so they are not a second live
            # secondary - 27 'two secondaries' cards were a Medigap or Medicaid plus a VA / Advantage plan. The one plan left is judged alone;
            # when every plan is VA / Advantage, the first is (and is held below)
            if medicare and len(secs) > 1:
                secs = [s for s in secs if s not in VA_CODES and s not in MA_SECONDARY] or secs[:1]
            if len(secs) > 1:      # William 12/5/2026 (rule 4): the insurance look-up checks which plan was in force on the DOS - Medicaid plans last
                return _row(ev, "LOOKUP-TWO-SECONDARIES-1205", today, secondary=" ".join(secs), paid_on=str(a.get("paid_on") or "")[:10],
                            why="two live secondaries (%s) behind the primary that paid - the look-up checks which was in force on DOS %s and answers "
                                "--reroute <visit>=<the primary's sequence>,<that plan's sequence>[,<a Medicaid plan's sequence>] (Medicaid last) or --no-plan <visit>" % (
                                    " ".join(secs), ev.get("dos") or "?"))
            sent, paid = _date(a.get("sent")), _date(a.get("paid_on")) or _date(a.get("denied"))
            sec = secs[0] if secs else ""
            kw = {"secondary": " ".join(secs), "paid_on": paid.isoformat() if paid else ""}
            last = ctx["acted"].get(ev["visitid"]) or {}
            # 12/5/2026 (the secondary sweep): VA / an Advantage plan behind Original Medicare never gets a claim even when billed on/after
            # Medicare's payment - no crossover reaches it, so 'silent since the crossover' (36 VA cards) only ever asked William about a claim that
            # cannot stand. William 12/5/2026 (answer 4): the insurance look-up first (LOOKUP-SEC-VA-MA-1205), then the usual cost-share rule
            if medicare and (sec in VA_CODES or sec in MA_SECONDARY):
                return _secondary_hold(ev, a, sec, medicare, today, kw, last=last)
            if secs and sent and paid and sent >= paid:      # billed on/after the primary's payment: the secondary already holds the claim
                return _silent_secondary(ev, today, secs[0], sent, paid, medicare=medicare, last=last)
            # 12/5/2026 (the work-queue review: 33 of the 36 rows stuck in Unbilled / Exclusions were the queue's own secondary re-sends of 11/27
            # and 11/29) - never a secondary claim the payer or AdvancedMD refuses
            return _secondary_hold(ev, a, sec, medicare, today, kw, last=last) or _row(ev, "BILL-SECONDARY-1015", today, **kw)
        if rule_txt.startswith("no bill date on the charges"): return _row(ev, "RESEND-NEVER-SENT", today)
        if rule_txt.startswith("wrong-payer denial"): return _row(ev, "COB-WRONG-PAYER", today)
        if rule_txt.startswith(("sent 61-90", "sent 91-120", "sent > 120", "secondary unanswered")):
            if rule_txt.startswith("secondary unanswered") and is_secondary:       # 11/27/2026: the secondary holds the claim (crossover)
                sent_, paid_ = _date(a.get("sent")), _date(a.get("paid_on"))
                if sent_ and paid_ and sent_ >= paid_ and ans not in ("not found", "paid", "denied", "finalized at $0", "not eligible"):
                    why = "billed %s, on/after the primary's payment %s - the secondary holds the claim" % (sent_.isoformat(), paid_.isoformat())
                    if payer in NO_CS_ROUTE:
                        return _row(ev, "HOLD-CROSSOVER-1127", today, due=today + datetime.timedelta(days=7), payer=payer, secondary=payer, why=why)
                    return _row(ev, "STATUS-CROSSOVER-1127", today, due=today + datetime.timedelta(days=(6 - today.weekday()) % 7), payer=payer, secondary=payer, why=why)
            if ans == "pending":
                return _row(ev, "WAIT-PENDING-1110", today, due=(_date(cs.get("asked")) or today) + datetime.timedelta(days=14))
            sent = _date(a.get("sent")); days = (today - sent).days if sent else None
            limit = RESEND_AFTER["secondary" if is_secondary else "primary"]
            if payer in NO_CS_ROUTE:
                if days is not None and days >= limit: return _row(ev, "RESEND-SILENT-NOROUTE-1015", today, days_silent=days)
                return _row(ev, "WAIT-SILENT", today, due=(sent + datetime.timedelta(days=limit)) if sent else today)
            return _row(ev, "STATUS-BY-NEED-1110", today, due=today + datetime.timedelta(days=(6 - today.weekday()) % 7))
        return _row(ev, "OWNER-NO-RULE", today, kind="aging: %s" % rule_txt[:60])
    if rec == "WRITE OFF":
        if rule_txt.startswith("primary paid, no secondary"):
            return _row(ev, "WAIT-COSTSHARE-12M", today, due=(_date(ev["dos"]) + datetime.timedelta(days=366)) if _date(ev.get("dos")) else today, code=code)
        return _row(ev, "OWNER-NO-RULE", today, kind="aging write-off without a named code: %s" % rule_txt[:60])
    return None


# ---------------------------------------------------------------- the plan
def build(inputs, today):
    """inputs: wd (working denials snapshot), era (era_lines), aging (snapshot), ledger (rows), cs (claimstatus_rows), acted (last_actions),
    rebilled (rebill_dates), watch, board (charts), appeals -> {schema, rows, counts, ...}."""
    ev = {}
    def get(vid):
        return ev.setdefault(vid, {"visitid": vid, "pid": "", "payer": "", "dos": "", "cpts": set(), "mods": set(), "amount": 0.0, "codes": set(), "codes_g": set(),
                                   "rarc": set(), "source": set(), "era": [], "aging": None, "cs": None, "charge": ""})
    wd = inputs.get("wd") or {}
    wd_status = {}
    for v in wd.get("visits") or []:
        vid = _digits(v.get("visitid")); wd_status[vid] = v.get("status")
        if v.get("status") != "OPEN" or not vid: continue
        e = get(vid); e["source"].add("denials"); e.setdefault("basis", []).append(_date(wd.get("asof")) or today)
        e["pid"] = e["pid"] or _digits(v.get("pid")); e["payer"] = e["payer"] or str(v.get("carrier") or "").strip(); e["dos"] = e["dos"] or str(v.get("dos") or "")[:10]
        if v.get("cpt"): e["cpts"].add(str(v["cpt"]).strip())
        e["amount"] = max(e["amount"], _money(v.get("open_balance") or v.get("amt")))
        for c in v.get("codes") or [v.get("carc")]:
            g = str(c).split("/")[0] if "/" in str(c) else ""; k = norm(str(c).split("/")[-1])
            if k: e["codes"].add(k); e["codes_g"].add((g if g not in ("??", "") else "") + k)
        e["rarc"] |= {r for r in (v.get("rarc") or []) if r}
    wd_asof = str(wd.get("asof") or "")[:10]
    acted = inputs.get("acted") or {}
    ag = inputs.get("aging") or {}
    unpaid = {_digits(r.get("visitid")) for r in ag.get("rows") or []}               # every open insurance balance (the ageing file, all three kinds)
    ag_asof = _date(ag.get("asof") or ag.get("today"))
    for l in inputs.get("era") or []:
        vid = l["visitid"]
        last = (acted.get(vid) or {}).get("acted")
        when = _date(l.get("when"))
        if last and when and last >= when: continue                                   # the queue acted after this line: worked
        if vid not in unpaid and wd_status.get(vid) != "OPEN" and not (when and ag_asof and when > ag_asof): continue   # settled: no open balance on the last ageing read
        if wd_status.get(vid) in ("RESOLVED", "WRITTEN-OFF", "RESUBMITTED") and when and wd_asof and wd_asof >= when.isoformat(): continue
        cods = {c for ch in l["charges"] for _, c in ch["carc"]}
        if not cods: continue
        e = get(vid); e["source"].add("era"); e["era"].append(l); e.setdefault("basis", []).append(when or today)
        e["pid"] = e["pid"] or l.get("pid") or ""; e["payer"] = e["payer"] or l.get("carrier") or ""; e["dos"] = e["dos"] or l.get("dos") or ""
        e["icn"] = e.get("icn") or l.get("icn") or ""
        for ch in l["charges"]:
            if ch.get("cpt"): e["cpts"].add(ch["cpt"])
            if ch.get("charge") and not e["charge"]: e["charge"] = ch["charge"]
            if str(ch.get("cpt") or "").strip().upper() in REPORTING_CODES: continue      # 12/5/2026: a reporting line's reasons and remarks are its own (INFO)
            for g, c in ch["carc"]:
                if c not in ("23", "45", "253", "94", "1", "2", "3") or l.get("claimstatus") != 2:
                    e["codes"].add(c); e["codes_g"].add(g + c)
            e["rarc"] |= set(ch.get("rarc") or [])
        e["rarc"] |= set(l.get("rarc") or [])
    aging_any = {_digits(r.get("visitid")): r for r in ag.get("rows") or [] if _digits(r.get("visitid"))}
    for vid, r in aging_any.items():
        if r.get("rec") not in ("CORRECT & RESEND", "WRITE OFF"): continue
        e = get(vid); e["source"].add("aging"); e["aging"] = r; e.setdefault("basis", []).append(ag_asof or today)
        # the ageing row's denial codes are evidence only when ITS rule is a denial rule (a settled or silent row lists old denials too)
        if str(r.get("rule") or "").startswith(DENIAL_AGING_RULES):
            for c in str(r.get("carcs") or "").split():
                e["codes"].add(norm(c)); e["codes_g"].add(norm(c))
    for vid, e in ev.items():                       # the ageing row (any kind) fills what the other sources lack: chart, payer, balance, last send
        r = aging_any.get(vid)
        if not r: continue
        e["pid"] = e["pid"] or _digits(r.get("pid")); e["payer"] = str(r.get("payer") or "").strip() or e["payer"]; e["dos"] = e["dos"] or str(r.get("dos") or "")[:10]
        e["cpts"] |= set(str(r.get("cpts") or "").split()); e["mods"] |= set(str(r.get("mods") or "").split())
        e["amount"] = max(e["amount"], _money(r.get("bal"))); e["secondary"] = str(r.get("secondary") or ""); e["sent"] = str(r.get("sent") or "")
    aging_sent = {v: str(r.get("sent") or "") for v, r in aging_any.items()}
    aging_pid = {v: _digits(r.get("pid")) for v, r in aging_any.items()}
    for key, L in (inputs.get("ledger") or {}).items():
        vid = _digits(L.get("vid") or str(key).split("|")[0]); ans = L.get("answer")
        if not vid or ans not in ("paid", "finalized at $0", "denied", "not found", "not eligible") and not L.get("stopped"): continue
        if ans in ("paid", "finalized at $0", "denied") and not L.get("final"): continue
        r = aging_any.get(vid) or {}
        lpayer = str(L.get("payer") or (str(key).split("|") + [""])[1]).strip(); apayer = str(r.get("payer") or "").strip()
        if r and lpayer and apayer and lpayer != apayer:
            # William 12/5/2026 (answer 3): the Sunday claim status asked the SECONDARY of a crossover (the ageing row's payer is the primary that
            # paid) - its answer is the secondary's, kept apart (_silent_secondary reads it); it is never the visit's own claim-status answer
            cx = crossover_claim(r, today)
            if not cx or cx[0] != lpayer: continue                                         # not (or no longer) that secondary's crossover
            if str(L.get("sent") or "") and cx[1].isoformat() > str(L.get("sent")): continue   # billed to it again since that answer: stale
            if L.get("stopped") and not L.get("final") and (today - cx[1]).days > 365: continue  # listed while under a year old (rules.md 11/10/2026)
            e = get(vid); e["source"].add("claim status"); e.setdefault("cs_sec", {})[lpayer] = L; e.setdefault("basis", []).append(_date(L.get("asked")) or today)
            e["amount"] = max(e["amount"], _money(r.get("bal"))); e["pid"] = e["pid"] or _digits(L.get("pid")) or aging_pid.get(vid, "")
            e["cs_pay"] = (inputs.get("cs") or {}).get(vid) or {}
            continue
        s_now = aging_sent.get(vid, "")
        if s_now and str(L.get("sent") or "") and s_now > str(L.get("sent")): continue      # sent again since that answer: the answer is stale
        if vid not in aging_sent and ans != "paid": continue                             # no longer on the unpaid list
        if L.get("stopped") and not L.get("final") and _date(L.get("dos")) and (today - _date(L.get("dos"))).days > 365: continue   # listed while under a year old (rules.md 11/10/2026)
        e = get(vid); e["source"].add("claim status"); e["cs"] = L; e.setdefault("basis", []).append(_date(L.get("asked")) or today)
        e["amount"] = max(e["amount"], _money(r.get("bal"))); e["sent"] = e.get("sent") or str(r.get("sent") or ""); e["cpts"] |= set(str(r.get("cpts") or "").split())
        e["pid"] = e["pid"] or _digits(L.get("pid")) or aging_pid.get(vid, ""); e["payer"] = e["payer"] or str(L.get("payer") or ""); e["dos"] = e["dos"] or str(L.get("dos") or "")[:10]
        e["cs_pay"] = (inputs.get("cs") or {}).get(vid) or {}
        e["icn"] = e.get("icn") or e["cs_pay"].get("icn") or ""
    rows = []
    for vid, e in ev.items():
        e["pid"] = e["pid"] or aging_pid.get(vid, "")
        e["tries"] = ((acted.get(vid) or {}).get("tries")) or 0
        r = decide(e, {"today": today, "watch": inputs.get("watch") or set(), "enroll_hold": inputs.get("enroll_hold") or {}, "board": inputs.get("board") or set(), "acted": acted,
                       "rebilled": inputs.get("rebilled") or {}, "appeals": inputs.get("appeals") or {}, "ended": inputs.get("ended") or {},
                       "lookup_cards": inputs.get("lookup_cards") or {}})
        if r: rows.append(r)
    rows.sort(key=lambda r: ({"claude": 0, "run": 1, "william": 2}.get(r["turn"], 3), r["due"], -r["amount"]))
    counts = collections.Counter(r["rule"] for r in rows); dollars = collections.defaultdict(float)
    for r in rows: dollars[r["rule"]] += r["amount"]
    by_step = collections.Counter(r["step"] for r in rows)
    return {"schema": "work-queue/1", "version": WORK_QUEUE_VERSION, "planned": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "today": today.isoformat(), "rows": rows, "counts": dict(counts), "dollars": {k: round(v, 2) for k, v in dollars.items()}, "by_step": dict(by_step),
            "by_turn": dict(collections.Counter(r["turn"] for r in rows))}


def gather(repo, regs, ws, today):
    """Read every input from the workspace (preferred when newer) and the repository clone."""
    rr = os.path.join(repo, "practices", "ehpa", "registers") if repo else None
    dirs = [d for d in (regs, rr) if d and os.path.isdir(d)]
    srcs = {}
    wd_path, wd = _newest([os.path.join(ws, "working_denials_latest.json"), os.path.join(repo, "reports", "button", "working_denials_latest.json") if repo else None])
    ag_path, ag = _newest([os.path.join(ws, "aging_latest.json"), os.path.join(repo, "reports", "button", "aging_latest.json") if repo else None])
    srcs["denials"] = {"file": wd_path, "asof": (wd or {}).get("asof")}; srcs["aging"] = {"file": ag_path, "asof": (ag or {}).get("asof")}
    era_files = {}
    for d in dirs:
        for p in glob.glob(os.path.join(d, "era_denials_*.json")):
            if not p.endswith("_dry.json"): era_files.setdefault(os.path.basename(p), p)
    era = era_lines(sorted(era_files.values()))
    led = None
    for d in dirs:
        led = _load(os.path.join(d, "claim_status_ledger.json"))
        if isinstance(led, dict): break
    cs_files = sorted(set(glob.glob(os.path.join(ws, "claimstatus_*.json"))) | {p for d in dirs for p in glob.glob(os.path.join(d, "claimstatus_2*.json"))})
    lines = act_lines(dirs)
    appeals = {}
    for d in reversed(dirs):
        appeals.update({str(k): (v.get("sent") if isinstance(v, dict) else v) for k, v in ((_load(os.path.join(d, "work_queue_appeals.json"), {}) or {}).get("sent", {}) or {}).items()})
    board, bfile = board_charts(dirs)
    watch = set(); enroll_hold = {}
    for d in dirs:
        watch |= watch_visits(os.path.join(d, "tf_writeoff_watch.json"))
        enroll_hold.update(enrollment_holds(os.path.join(d, "enrollment_holds.json")))
    srcs.update({"era_denials": {"files": len(era_files), "lines": len(era)}, "ledger": {"rows": len((led or {}).get("rows") or {})}, "claimstatus_files": len(cs_files),
                 "act_lines": len(lines), "board_turn": bfile, "watch_visits": len(watch), "appeals_sent": len(appeals)})
    ended = ended_markers(lines)
    srcs["ended_markers"] = sum(len(x) for x in ended.values())
    inputs = {"wd": wd, "era": era, "aging": ag, "ledger": (led or {}).get("rows") or {}, "cs": claimstatus_rows(cs_files), "acted": last_actions(lines), "ended": ended,
              "lookup_cards": lookup_card_charts(lines),
              "rebilled": rebill_dates([os.path.join(d, "rebill_log.jsonl") for d in dirs]), "watch": watch, "enroll_hold": enroll_hold, "board": board, "appeals": appeals}
    return inputs, srcs


def main(argv=None):
    ap = argparse.ArgumentParser(description="the work-queue planner (reads only; writes registers/work_queue.json)")
    ap.add_argument("cmd", nargs="?", default="plan", choices=["plan", "sent", "merge"])
    ap.add_argument("visit", nargs="?")
    ap.add_argument("--repo", default="/home/claude/effinger-billing-backend")
    ap.add_argument("--registers", default="registers")
    ap.add_argument("--ws", default=".")
    ap.add_argument("--out", default=None)
    ap.add_argument("--today", default=None)
    ap.add_argument("--date", default=None, help="sent: the day William's 'sent' note was posted (default today)")
    a = ap.parse_args(argv)
    today = _date(a.today) or datetime.date.today()
    if a.cmd == "merge":
        src = os.path.join(a.repo, "practices", "ehpa", "registers") if a.repo else ""
        if not os.path.isdir(src): print("RESULT work_queue merge: no repository registers at %s - nothing merged (no live pass without them)" % (src or "-")); return 1
        files, n_act, n_rb = merge_registers(src, a.registers)
        print("RESULT work_queue merge: %d file(s) - %d act line(s) and %d rebill line(s) of %s added to %s" % (files, n_act, n_rb, src, a.registers))
        return 0
    if a.cmd == "sent":
        vid = _digits(a.visit)
        if not vid: ap.error("sent needs the visit id")
        os.makedirs(a.registers, exist_ok=True); p = os.path.join(a.registers, "work_queue_appeals.json")
        j = _load(p, {}) or {}; j.setdefault("about", "Appeals William marked 'sent' on their board cards (visit ids and dates only) - each starts a 30-day follow-up (work_queue.py, William 11/26/2026)")
        j.setdefault("sent", {})[vid] = {"sent": (_date(a.date) or today).isoformat()}
        json.dump(j, open(p, "w"), indent=1, sort_keys=True)
        print("RESULT work_queue sent: visit %s appeal sent %s - follow-up due %s -> %s" % (vid, j["sent"][vid]["sent"], ((_date(a.date) or today) + datetime.timedelta(days=WAIT_DAYS)).isoformat(), p))
        return 0
    inputs, srcs = gather(a.repo if a.repo and os.path.isdir(a.repo) else None, a.registers, a.ws, today)
    q = build(inputs, today); q["sources"] = srcs
    out = a.out or os.path.join(a.registers, "work_queue.json")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    json.dump(q, open(out, "w"), indent=1)
    turn = q["by_turn"]
    print("RESULT work_queue %s: %d visits - claude %d, run (RULE C) %d, william %d, wait %d, hold %d -> %s" % (
        today.isoformat(), len(q["rows"]), turn.get("claude", 0), turn.get("run", 0), turn.get("william", 0), turn.get("payer", 0) + turn.get("wait", 0), turn.get("hold", 0), out))
    for rule, n in sorted(q["counts"].items(), key=lambda kv: (RULES[kv[0]][1], -kv[1])):
        print("  %-28s %-10s %4d  $%10.2f  %s" % (rule, RULES[rule][0], n, q["dollars"].get(rule, 0), RULES[rule][2][:90]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
