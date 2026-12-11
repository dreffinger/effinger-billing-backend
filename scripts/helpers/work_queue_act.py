#!/usr/bin/env python3
# PLAIN ENGLISH (the WORK QUEUE actor - William 11/26/2026: the runs do the next step on every denied and every unpaid claim WITHOUT
#   his click, by his standing rules; appeals, records and anything no rule covers come to him as ONE card per visit)
# Decides: nothing new - it carries out the next step the planner (work_queue.py -> registers/work_queue.json) wrote for each DUE visit.
#   DRY BY DEFAULT: without --live it reads AdvancedMD and prints what it would do, and writes nothing there. For each due row it first
#   re-reads the visit LIVE (gettxhistory) and SKIPS it when: nothing is left on it, a payment came since the row was planned, it was
#   acted on (or re-sent by any helper - registers/rebill_log.jsonl) in the last 30 days, it is on a watch list (FLO99 balances, the
#   timely-filing watch, a chart the board holds on William's turn). Then ONE action per visit per run, through the proven helpers only:
#     WRITE_OFF  - manual_post.post with the code the rule names (WOLATE, WONCS, WOINS, WOCLTREQ, WOCAID2ND only), the live insurance
#                  balance of each charge (manual_post never over-applies); a cost-share balance on the patient side goes back first
#                  (move_to_ins.move, no rebill)
#     WOINSBANK  - paid but never posted: ONLY when the claim-status check number matches a deposit on the Treasury ledger (--treasury,
#                  deposits_ledger.csv from Drive "treasury payments"; William 11/26/2026 decision 2) - otherwise a LIST line, nothing written
#     FIX_DX     - dx_primary_fix.fix_visit with the payer's claim number (frequency 7 - the claim was adjudicated); no number = his card
#     HOSPICE_GV - working_denials_act.act (fix kind hospice: GV + its own ONE frequency-1 rebill); a visit whose billable lines carry GV
#                  already (GV at entry since 12/5/2026) is never sent again unchanged - GV-ALREADY: his card OWNER-HOSPICE-GV-1205
#     REDATE     - CO-151 on CCM: the visit re-entered on the last day of its month (addvisit + updvisitwithnewcharges, the pattern of
#                  redate_recode_1119.py, all its lines in ONE new visit), then the old lines' postings and charges voided
#     SECONDARY  - move_to_ins.move(--no-rebill) only when a balance must move or the visit order lacks the secondary, then ONE
#                  freq1_visit.run to the secondary's sequence
#     RESEND     - ONE freq1_visit.run to the billed plan; a silent claim first passes the free checks (the ERA cache, AdvancedMD's free
#                  eligibility answer on the billed plan: inactive = the RULE C cascade instead)
#     CASCADE    - listed for the run's RULE C cascade; `--reroute <visit>=<order>` then does ONE re-route (freq1_visit.reroute, or
#                  move_to_ins --no-rebill + freq1_visit.run when a balance sits on the patient side); `--no-plan <visit>` = his card
#                  (12/5/2026, William's answer 4: a LOOKUP-SEC-VA-MA-1205 visit with no plan found gets a NOPLAN line instead - the planner then
#                  follows the usual cost-share rule; a --reroute whose order leaves out a plan that PAID on the visit is his card, nothing sent)
#     OWNER / FOLLOW_UP - one card per visit (outbox/work_queue_cards_<stamp>.json; with --live and --board-file the ops go into this
#                  run's board file through board_ops / facesheets_needed.handback_op) and, where an appeal fits, an APPEAL line with the
#                  facts the run needs to draft the letter (a Google Doc in Drive 'appeals' + a Gmail draft to William - never in git)
#                  12/10/2026: a row without a chart number has it read from its charge first, as every other step does - a card without it can never be grouped or handed back
#   --stale-cards (12/10/2026; William 12/9/2026: the queue takes back the cards it no longer needs him for) = the EVENING HAND-BACK. It does
#     not act on the plan. It reads the board as the run saved it and, in this run's board file, hands back every open work-queue card on
#     William's turn whose visit the CURRENT plan no longer gives to him: to Claude's turn with one sentence naming the back-end step, or to
#     done on PROOF that nothing is owed - the queue's own write-off, the denials list's written-off-with-no-balance, or (with --proofs) a
#     read of the visit in AdvancedMD that shows no balance. A list that is merely silent closes nothing. It never touches a card that is
#     not the queue's, a card he wrote on last, a card his ALL note is about to answer, a card this run's own file already handed to him
#     or replied on, a card newer than the plan, a card the actor itself made under the planned step, or a visit the plan holds or
#     gives to him. Each hand-back is a CARD-BACK line in the act register: it ends the open-card hold, so a rule
#     that needs him again makes the card again. Safe to start twice. Nothing is written in AdvancedMD (--proofs only reads).
#   Every rebill goes through amd.rebill_charge inside those helpers (the deceased guard, one per visit per run, rebill_log.jsonl).
# Rules it uses: no action without a rule id; no write-off outside the named codes; never two rebills of one visit inside 30 days;
#   at most --max actions a run (default 25: a live pass stays inside the Bash limit); safe to start twice the same day - its own register
#   registers/work_queue_act_<stamp>.jsonl (visit and chart ids, action, rule id, dollars at the action, result - ids and amounts only)
#   is read back first and a visit acted on in the last 30 days (or carded under the same rule) is skipped.
# Never touches: a visit the queue did not plan, a visit with a payment since the plan, FLO99 balances, watch visits, patient names in
#   any register (a new board card carries the chart's name and birth date only in the board file, which goes to Drive, never to git).
# 11/26/2026, the independent review's eleven fixes: WOINSBANK only on a MATCHED Treasury row and never when the check is already posted on the
#   visit; 'a payment since the plan' goes by when it was POSTED (createtime) and counts the basis day; no resend / re-route to a payer that
#   already paid on the visit; a secondary is billed only after the claim detail shows it does NOT hold the claim already (no X-marked
#   insurance bill, none to it, none on/after the primary's payment - rules.md 9/21/2026); FLO99 on ANY line holds the visit; every write-off
#   line is guarded before the first post and whatever was posted is recorded; the re-date records its new visit at once, never makes a
#   second one, voids what it wrote when a step does not finish and cards William; frequency 7 only with a well-formed claim number of THAT
#   payer; the action is the step its RULE names; each write-off code is the one its rule names; AdvancedMD's answers go only into
#   logs/work_queue_act_<stamp>.log (workspace), never into a register; a dry start buys no look-up and asks no eligibility; the deceased
#   guard is asked before any helper edits a visit it will send - not cleared = no edit, a HOLD-DEATH line, outbox/work_queue_death_<stamp>.json.
#   python3 work_queue_act.py [--stamp <run stamp>] [--queue registers/work_queue.json] [--max 25] [--max-cards 50] [--max-cards-day 15] [--max-cascade 10]
#       [--treasury work/deposits_ledger.csv[,availity_remit_recon_<stamp>.csv]] [--board-file outbox/board_updates_<stamp>.json
#        --items-dir <the board read>] [--reroute <visit>=<order> ...] [--no-plan <visit>[,...]] [--only <visit>[,...]] [--live]
#   python3 work_queue_act.py --stale-cards [--proofs] [--max-proof 40] [--live] --stamp <stamp> --board-file outbox/board_updates_<stamp>.json --items-dir <the board read> --asof <iso time the board was read>
import argparse, collections, datetime, glob, json, os, re, sys, time
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import work_queue as wq

ALLOWED_WO = wq.ALLOWED_WO
REBILL_STEPS = ("FIX_DX", "HOSPICE_GV", "REDATE", "SECONDARY", "RESEND", "REROUTE")
CCM = wq.CCM_CODES
COSTSHARE_CODES = ("WOCAID2ND", "WOCLTREQ")          # nothing stays on the patient (rules.md 9/11, 10/13) - a patient-side balance goes back first
# a payer's COVERAGE answer (CARC, any group): the member had no plan with it on the date - 27 coverage ended, 200 a lapse, 26 not yet begun,
# 31 not identified as its insured, 177 not eligible. True whenever it was given; a claim carrying Medicare's remit gets it again (12/5/2026)
COVERAGE_ENDED = ("27", "200")
COVERAGE_NOT_YET = ("26",)
COVERAGE_CARCS = COVERAGE_ENDED + COVERAGE_NOT_YET + ("31", "177")
# William 12/5/2026 (rule 3): the 'no coverage' answers that END-DATE the secondary the day before the first such date of service - 27 coverage
# ended, 200 a lapse, 31 not identified as its insured - then the visit goes to the insurance look-up. 26 (not yet begun) and 177 (not
# eligible) send the visit to the look-up with no end-date: an end-date the day before a 'not begun' date would also end the coverage that
# begins after it (the look-up sets the plan's dates)
END_DATE_CARCS = ("27", "200", "31")


class Refused(Exception):
    """A guard refused the action - nothing was sent."""


class Dead(str):
    """coverage_dead's answer: its words (a str like any guard's reason) that mark a COVERAGE answer of the secondary - William's rule 3
    (12/5/2026) sends such a visit to the insurance look-up, never a claim and never a silent skip."""


def _f(x):
    try: return float(x or 0)
    except (TypeError, ValueError): return 0.0
def _d(x): return wq._digits(x)
def _now(): return datetime.datetime.now(datetime.timezone.utc)
def _mdy(d): return d.strftime("%m/%d/%Y")
def _answer(fn, *a):
    """A void helper's answer (ok, message) -> ok; an exception is a 'no'."""
    try:
        r = fn(*a)
        return bool(r[0]) if isinstance(r, (tuple, list)) else bool(r)
    except Exception:
        return False
def cut(text):
    """A helper's answer as a register or report line may carry it: everything from VERIFY-FAILED / FAULT / FAILED on is AdvancedMD's own text
    (a fault can name the patient) and is dropped - the whole answer is in the workspace-only log (the independent review of 11/26/2026, finding 9)."""
    return re.sub(r"(VERIFY-FAILED|FAULT|FAILED).*", r"\1", str(text), flags=re.I | re.S)
def clean_result(text):
    """A register line's `result` as record() keeps it: cut(), the characters a register may carry, 160 at most. The stale-card sweep puts its
    sentence through this BEFORE it writes the card's note, so the note and the register line hold the same text (12/10/2026)."""
    return re.sub(r"[^\w .:;,=$/()+#-]", "", cut(text))[:160]


# the ONE code each standing write-off rule names (the independent review of 11/26/2026, finding 8); WO-OLD-1102 takes the code of the aging rule
# that decided the row (work_queue.code_for of its 'aging_rule' text, which the planner writes beside it)
RULE_CODE = {"WO-CCM-HOSPICE-1015": "WONCS", "WO-CCM-MEDICAID-0911": "WONCS", "WO-CROSSOVER-0911": "WOCAID2ND", "WO-PAID-NOT-POSTED-1102": "WOINSBANK",
             "WO-COSTSHARE-1205": "WOCLTREQ"}      # William 12/5/2026 (answer 4): no payer behind Medicare for VA / an Advantage plan - the usual cost-share rule
# William 12/9/2026: the evening hand-back (--stale-cards). The William cards the ACTOR itself makes while it works a row whose plan step is
# not OWNER (the self-test reads them out of this file's source) - such a card is never 'stale' just because the plan names a back-end step.
CASCADE_CARDS = frozenset({"OWNER-NO-RULE", "OWNER-LOOKUP-NONE-1205", "OWNER-PAID-LEFT-OUT-1205"})
ACTOR_CARDS = {"FIX_DX": frozenset({"OWNER-NO-ICN", "OWNER-CORRECT"}), "HOSPICE_GV": frozenset({"OWNER-HOSPICE-GV-1205"}) | CASCADE_CARDS,
               "REDATE": frozenset({"OWNER-REDATE-1004"}), "RESEND": CASCADE_CARDS, "SECONDARY": CASCADE_CARDS, "CASCADE": CASCADE_CARDS}
SWEEP_NEVER = frozenset({"OWNER-REDATE-1004", "OWNER-PAID-LEFT-OUT-1205"})      # he checks a chart the back end could not finish - never handed back
BACK_DEFAULT = "the back end has the next step on this visit"
BACK_WORDS = {      # one sentence per back-end rule, written so that record()'s cleaning leaves it as it is (no apostrophe, no quote, 160 at most)
    "WO-OLD-1102": "the run writes this balance off under the 12-month rule",
    "WO-CCM-HOSPICE-1015": "the run writes this care-management line off with WONCS (hospice denial)",
    "WO-CCM-MEDICAID-0911": "the run writes this care-management line off with WONCS (straight Medicaid never pays it)",
    "WO-CROSSOVER-0911": "the run writes the cost-share off with WOCAID2ND (the Medicaid plan answered $0 as secondary)",
    "WO-PAID-NOT-POSTED-1102": "the payer says paid: the run posts WOINSBANK once the check matches a Treasury deposit",
    "WO-COSTSHARE-1205": "no plan behind Medicare was found and the visit is a year old: the run writes the cost-share off with WOCLTREQ",
    "FIX-DX-0914": "the run corrects the primary diagnosis and sends the corrected claim",
    "FIX-HOSPICE-0920": "the run adds modifier GV and sends the claim to Medicare once",
    "FIX-REDATE-1004": "the run re-dates the care-management claim to the last day of its month",
    "COB-WRONG-PAYER": "the nightly insurance look-up finds the plan in force and the run re-routes the claim",
    "BILL-SECONDARY-1015": "the primary paid: the run bills the secondary once",
    "BILL-SECONDARY-NOTFOUND-1205": "the secondary has no record of the crossover: the run sends it one claim",
    "RESEND-NOT-ON-FILE-1110": "the payer has no record of the claim: the run sends it again once",
    "RESEND-NEVER-SENT": "the claim never went out: the run sends it",
    "RESEND-SILENT-NOROUTE-1015": "the payer stayed silent: the run does the free checks and sends the claim again once",
    "STATUS-BY-NEED-1110": "the Sunday claim status asks the payer and the run acts on its answer",
    "STATUS-CROSSOVER-1127": "the Sunday claim status asks the secondary about this held crossover",
    "STATUS-SECONDARY-1205": "the Sunday claim status asks the secondary itself about the held claim",
    "WAIT-PENDING-1110": "the payer says pending: the run waits and asks again",
    "WAIT-SILENT": "the claim is inside the payer normal answer time: the run waits",
    "HOLD-CROSSOVER-1127": "the secondary already holds this claim: the run waits for its answer",
    "WAIT-CROSSOVER-0921": "the secondary already holds the claim: its answer is awaited 61 days, never a second claim",
    "WAIT-COSTSHARE-12M": "the primary paid and no secondary is on the chart: the run writes the cost-share off with WOCLTREQ at 12 months",
    "WAIT-ACTED-30D": "a run acted on this visit after the card was made: the payer answer is awaited",
    "LOOKUP-DEAD-SECONDARY-1205": "the secondary said no coverage: the nightly insurance look-up finds the plan in force",
    "LOOKUP-TWO-SECONDARIES-1205": "the nightly insurance look-up checks which secondary was in force on the date of service and bills it",
    "LOOKUP-SEC-VA-MA-1205": "the nightly insurance look-up looks for a Medicaid or supplement plan behind Medicare",
    "ADJUDICATING": "the claim was sent again and is with the payer: the ageing list waits for its answer"}


CCM_HOSPICE_RULE = "CCM denied on a hospice patient"      # the ageing page's rule text of the hospice write-off (aging_refresh.py) - the planner reads the same words


def guard_writeoff(code, rule, carrier, treasury_ok=False, aging_rule=None, codes=None):
    """The write-off code guard (William 11/26/2026): a rule id, a code the rulebook names AND the one code that rule names, WOINSBANK only
    on a Treasury match, never FLO99. 12/5/2026 (William's answer "GV + hospice-only write-off"): a care-management line is written off only
    on a hospice denial - WO-CCM-HOSPICE-1015, or the 11/2 rule over the ageing page's hospice rule, needs a B9 among the row's denial codes
    (codes = the row's codes; the actor always passes them, a plan written by an older planner included)."""
    if not rule or rule not in wq.RULES: raise Refused("no rule id - no write-off")
    if rule not in wq.WRITE_OFF_RULES: raise Refused("rule %s is not a write-off rule" % rule)
    if code not in ALLOWED_WO: raise Refused("code %s is not one the rulebook names (%s)" % (code, "/".join(ALLOWED_WO)))
    want = wq.code_for(aging_rule) if rule == "WO-OLD-1102" else RULE_CODE.get(rule)
    if code != want: raise Refused("code %s is not the code rule %s names (%s)" % (code, rule, want or "the row's aging rule names none"))
    if code == "WOINSBANK" and not treasury_ok: raise Refused("WOINSBANK only when the check number matches a Treasury ledger deposit")
    if code != "WOINSBANK" and rule == "WO-PAID-NOT-POSTED-1102": raise Refused("a paid-not-posted claim is written off WOINSBANK only")
    if str(carrier or "").strip() == "FLO99": raise Refused("FLO99 balances wait for the paper-check reconciliation (rules.md 9/22/2026)")
    if codes is not None and (rule == "WO-CCM-HOSPICE-1015" or (rule == "WO-OLD-1102" and str(aging_rule or "").startswith(CCM_HOSPICE_RULE))) \
            and not any(str(c_).strip().upper().endswith("B9") for c_ in codes):
        raise Refused("a care-management line is written off only on a hospice denial, CO-B9 (William 12/5/2026) - this row's denial codes: %s" % ("/".join(str(c_) for c_ in codes) or "none"))


def sweep_verdict(card_rule, card_at, row, planned, ev):
    """The stale-card verdict for ONE queue card on William's turn. -> ("keep", why) | ("claude", now, sentence) | ("done", "SETTLED", sentence).
    card_rule / card_at: the newest CARD line of the visit that still stands. row: the plan's row of the visit, or None. planned: the plan's time.
    ev: {"today": date, "later": [the visit's live ok lines written after that CARD line], "rebilled": the rebill log's last day or None,
         "proof": {"at", "insbal", "patbal", "charges"} of the newest PROOF read after the card, or None,
         "aging": {"ok": bool, "day": date or None, "row": the ageing row or None}, "denials": {"day": date or None, "status": str or None}}"""
    day = wq._date(card_at)
    wo = [e for e in ev["later"] if e.get("action") in ("WRITE_OFF", "WOINSBANK")]
    wrote_off = lambda: ("done", "SETTLED", "the run wrote this visit off on %s%s" % (wq._date(wo[-1].get("at")), (" (%s)" % wo[-1]["code"]) if wo[-1].get("code") else ""))
    if card_rule in SWEEP_NEVER: return ("keep", "NEVER")
    if row is not None:
        rule = row.get("rule")
        if rule not in wq.RULES: return ("keep", "UNKNOWN RULE")
        if card_at >= str(planned or ""): return ("keep", "CARD AFTER PLAN")
        if row.get("turn") in ("william", "hold") or row.get("step") in ("OWNER", "HOLD", "FOLLOW_UP", "LIST"): return ("keep", "STILL HIS")
        steps = {wq.RULES[r][0] for r in (rule, row.get("was")) if r in wq.RULES}      # the row's step, and the one it had before a wait wrapped it
        if any(card_rule in ACTOR_CARDS.get(s, ()) for s in steps): return ("keep", "ACTOR CARD")
        if rule == "WAIT-ACTED-30D":
            if wo: return wrote_off()
            acted = [e for e in ev["later"] if e.get("action") in wq.COUNTING or e.get("wrote")]
            if not acted and not (ev.get("rebilled") and day and ev["rebilled"] > day): return ("keep", "ACTED BEFORE CARD")
        return ("claude", rule, BACK_WORDS.get(rule, BACK_DEFAULT))
    if wo: return wrote_off()
    p = ev.get("proof")
    if p:
        if not p.get("charges"): return ("keep", "NOT FOUND")
        if abs(_f(p.get("insbal"))) >= 0.005: return ("keep", "OWED")
        if abs(_f(p.get("patbal"))) >= 0.005: return ("keep", "PATIENT BALANCE")
        return ("done", "SETTLED", "AdvancedMD shows no balance on this visit (read %s)" % wq._date(p.get("at")))
    ag, dn = ev["aging"], ev["denials"]
    if dn.get("status") == "WRITTEN-OFF" and dn.get("day") and day and dn["day"] > day and ag.get("ok") and ag.get("row") is None:
        return ("done", "SETTLED", "the denials list shows it written off with no balance (read %s)" % dn["day"])
    if ag.get("ok") and ag.get("row") is not None and ag.get("day") and day and ag["day"] > day and ag["row"].get("rec") == "WAIT" and dn.get("status") != "OPEN":
        return ("claude", "ADJUDICATING", BACK_WORDS["ADJUDICATING"])
    return ("keep", "NO PROOF")


# ------------------------------------------------------------------------------------------------------------------ the AdvancedMD door
class Port:
    """Every AdvancedMD read and write the actor makes, through the proven helpers (the self-test puts its stand-in AdvancedMD behind them)."""
    def login(self):
        import amd; amd.login_cached()
    def history(self, pid, vid):
        import txh; return txh.fetch_visit(pid, vid)
    def chart_history(self, pid):
        import txh; return txh.fetch(pid)
    def detail(self, cid):
        import resave; return resave.detail(cid)
    def visit_charges(self, cid):
        import resave; return resave.visit_charges(cid)
    def plans(self, pid):
        import elig_amd; return elig_amd.plans(pid)
    def eligibility(self, pid, insid):
        import elig_amd; return elig_amd.run_plan(pid, insid)
    def post_writeoff(self, cid, carrier, amount, code, check, depositdate, note, dry):
        import manual_post; return manual_post.post(cid, carrier, 0.0, amount, code, check, depositdate, note, dry=dry)
    def carriers(self):
        import manual_post; return manual_post.CAR
    def move(self, cid, order, dry):
        import move_to_ins; return move_to_ins.move(cid, order, dry, rebill=False)
    def freq1(self, vid, cid, seq):
        import freq1_visit; return freq1_visit.run(str(vid), str(cid), seq)
    def reroute(self, vid, cid, order, dry):
        import freq1_visit; return freq1_visit.reroute(str(vid), str(cid), order, dry=dry)
    def end_date(self, pid, insid, mdy, dry):
        """William 12/5/2026 (rule 3): the plan's end date (ins_update.update - an end-date edit blanks the patient's insurance order, and it
        puts the order back). A dry start makes no call."""
        if dry: return True, "DRY end-date %s -> %s" % (insid, mdy)
        import ins_update; return ins_update.update(str(pid), str(insid), enddate=mdy)
    def dx_fix(self, pid, vid, cid, seq, dry, icn):
        import dx_primary_fix; return dx_primary_fix.fix_visit(pid, vid, str(cid), seq, dry=dry, icn=icn)
    def hospice(self, item, dry):
        import working_denials_act; return working_denials_act.act(item, dry)
    def death_check(self, pid, dos, carrier, code, allow_lookup=True):
        import deceased_guard; return deceased_guard.check(pid, dos, carrier, code, allow_lookup=allow_lookup)
    def death_covered(self, pid, dos):
        import deceased_guard; return deceased_guard.covered(pid, dos)
    def carrier_names(self):
        """carrier code -> its name (carriers.json, the rich form carN -> [code, name]); {} for the simple form."""
        try: j = json.load(open("carriers.json"))
        except (OSError, ValueError): return {}
        return {v[0]: str(v[1] if len(v) > 1 else "") for v in j.values() if isinstance(v, (list, tuple)) and v}
    def post(self, body):
        import amd; return amd.post(body)
    def msg(self, *a, **k):
        import amd; return amd.msg(*a, **k)
    def void_state(self, cid):
        import void_tx; return void_tx.charge_state(cid)
    def void_writeoff(self, pid, cid, woid):
        import void_tx; return void_tx.void_writeoff(pid, cid, woid)
    def void_payment(self, pid, cid, payid):
        import void_tx; return void_tx.void_payment(pid, cid, payid)
    def void_charge(self, pid, cid):
        import void_tx; return void_tx.void_charge(pid, cid)


class Visit:
    """One visit as its live history shows it: the non-void charges of THIS visit, their balances, payments and bill dates."""
    def __init__(self, pid, vid, root):
        self.pid, self.vid, self.charges = str(pid), str(vid), []
        for c in root.iter("charge"):
            if c.get("void") == "1" or str(c.get("visit") or c.get("visitid") or vid) != str(vid): continue
            if str(c.get("fee") or "").startswith("-"): continue
            pays = []; zero = []
            for p in c.iter("payment"):
                if p.get("void") == "1": continue
                amt = abs(_f(p.get("amount")))
                # date = the check / deposit date; posted = when it was POSTED (createtime, else date) - 'a payment since the plan' goes by posted
                # (the independent review of 11/26/2026, finding 2: a remit posted today with a check dated before the plan was invisible)
                # reasons = the posting's CARC lines (<payreasonlist><payreason code="PR2" amount=".."/>): AdvancedMD builds the next payer's claim only
                # when |paid| + the reasons equal the charge fee (payreasons.balanced), and the PR lines are the cost-share the secondary owes
                (pays if amt > 0.005 else zero).append({"date": wq._date(p.get("date")), "posted": wq._date(p.get("createtime")) or wq._date(p.get("date")),
                                                        "amount": amt, "carrier": (p.get("carrier") or "").strip(), "check": wq.norm_check(p.get("checknumber")),
                                                        "reasons": [((r.get("code") or "").strip().upper(), abs(_f(r.get("amount")))) for r in p.iter("payreason")]})
            self.charges.append({"cid": _d(c.get("id")), "cpt": (c.get("proccode") or "").strip(), "carrier": (c.get("carrier") or "").strip(),
                                 "dos": wq._date(c.get("dos") or c.get("dateofservice")), "fee": _f(c.get("fee") or c.get("amount")),
                                 "insbal": round(_f(c.get("insbal") or c.get("insbalance")), 2), "patbal": round(_f(c.get("patbal") or c.get("patbalance")), 2),
                                 "billdate": wq._date(c.get("billdate")), "mods": (c.get("modcodes") or c.get("modifiers") or ""), "pays": pays, "zero": zero})
    @property
    def insbal(self): return round(sum(c["insbal"] for c in self.charges), 2)
    @property
    def patbal(self): return round(sum(c["patbal"] for c in self.charges), 2)
    @property
    def carrier(self): return next((c["carrier"] for c in self.charges if c["carrier"]), "")
    @property
    def last_billed(self): return max([c["billdate"] for c in self.charges if c["billdate"]] or [None], key=lambda d: d or datetime.date.min)
    def payments_since(self, day):
        return [p for c in self.charges for p in c["pays"] if day and p["posted"] and p["posted"] >= day]      # POSTED on or after the day of the evidence
    def checks_posted(self):
        """Every check number posted on the visit - money or $0 lines alike (the remit is posted either way)."""
        return {p["check"] for c in self.charges for p in c["pays"] + c["zero"] if p["check"]}
    def paid_by(self, carrier):
        """The live insurance payments (money) of this carrier code on the visit."""
        return [p for c in self.charges for p in c["pays"] if carrier and p["carrier"] == carrier]
    @property
    def dos(self): return next((c["dos"] for c in self.charges if c["dos"]), None)
    @property
    def lead_cpt(self):
        """The procedure the deceased guard is asked about: a care-management code when the visit has one (it decides the guard's look-up), else the first."""
        cpts = [c["cpt"] for c in self.charges if c["cpt"]]
        return next((x for x in cpts if x in CCM), cpts[0] if cpts else "")
    def first_cid(self): return self.charges[0]["cid"] if self.charges else ""


# ------------------------------------------------------------------------------------------------------------------ the actor
def faxing_on(repo):
    """12/10/2026 (the review of appeal faxing): the appeal card sends William to the fax button only once faxing works - appeal_fax.py writes
    'faxing_since' into the numbers file (its home is main) on its first RingCentral sign-in, and the run's fax step commits it; until then the
    card keeps its old words (send it yourself, then say 'sent')"""
    if not repo: return False
    j = wq._load(os.path.join(repo, "practices", "ehpa", "registers", "appeal_fax_numbers.json"), {}) or {}
    return bool(isinstance(j, dict) and j.get("faxing_since"))


APPEAL_ASK = "the appeal letter is drafted (Drive 'appeals' and a Gmail draft to you): sign it and send it by portal or fax, then say 'sent' on this card - the 30-day follow-up starts"
APPEAL_FAX_ASK = ("the appeal letter is drafted (Drive 'appeals' and a Gmail draft to you): sign it and save the signed PDF in Drive 'appeals' as %s, then press "
                  "'Fax the signed appeal' on the visit's row of the Working Denials board (or say 'fax it' on this card or in chat) - the next run faxes it through "
                  "RingCentral and the 30-day follow-up starts by itself; sent it yourself instead? say 'sent' on this card")


class Actor:
    def __init__(self, a, port=None, out=print):
        self.a, self.port, self.say = a, port or Port(), out
        self.live = bool(a.live); self.stamp = a.stamp or _now().strftime("%Y-%m-%dT%H%MZ"); self.today = wq._date(a.today) or datetime.date.today()
        self.regs = a.registers
        q = wq._load(a.queue, {}) or {}
        self.queue = q; self.planned = wq._date(q.get("planned")) or self.today
        dirs = [d for d in (self.regs, os.path.join(a.repo, "practices", "ehpa", "registers") if a.repo else None) if d and os.path.isdir(d)]
        self.dirs = dirs
        self.faxing = faxing_on(a.repo)
        self.lines = wq.act_lines(dirs); self.acted = wq.last_actions(self.lines)      # 12/10/2026: the lines are read once and kept (the evening hand-back reads them too)
        # William 11/26/2026 (his answer): at most 15 NEW cards a day across all runs, biggest dollars first (the run's order puts the largest
        # first). A card counts once it went into a board file (the day's ok CARD lines), so the day's runs share the 15; --max-cards still caps one run.
        # 12/10/2026: a card handed back the same day still counts toward the 15
        self.cards_today = len({(str(e.get("visit")), e.get("rule")) for e in self.lines if e.get("action") == "CARD" and e.get("ok") and wq._date(e.get("at")) == self.today})
        self.card_room = max(0, min(a.max_cards, a.max_cards_day - self.cards_today))
        self.deaths = []      # this start's HOLD-DEATH visits: the date-of-death rule's list (outbox/work_queue_death_<stamp>.json, ids only)
        # AdvancedMD's own answers (fault texts can name a patient) go ONLY into this workspace log - never into a register (the independent review of
        # 11/26/2026, finding 9): logs/ is not copied to the repository by any step
        self.log_path = os.path.join(a.ws or ".", "logs", "work_queue_act_%s%s.log" % (self.stamp, "" if self.live else "_dry"))
        self.rebilled = wq.rebill_dates([os.path.join(d, "rebill_log.jsonl") for d in dirs])
        self.watch = set().union(*[wq.watch_visits(os.path.join(d, "tf_writeoff_watch.json")) for d in dirs]) if dirs else set()
        for d in dirs or []:                                  # 11/27/2026: visits waiting for a clinician's enrollment are never acted on
            self.watch |= {v for v, until in wq.enrollment_holds(os.path.join(d, "enrollment_holds.json")).items() if until is None or self.today <= until}
        self.board = wq.board_charts(dirs)[0] if dirs else set()
        self.treasury = wq.treasury_checks([p for p in (a.treasury or "").split(",") if p.strip()])
        self.reg_path = os.path.join(self.regs, "work_queue_act_%s%s.jsonl" % (self.stamp, "" if self.live else "_dry"))
        self.cards = []; self.counts = collections.Counter(); self.skips = collections.Counter(); self.done = set(); self.n_actions = 0
        self.chart_cache = {}                                          # pid -> page 1 of the chart's history (the secondary's coverage answers)
        self.ended = {}                                                # (pid, carrier code) -> the end date this start wrote (rule 3: once per chart)
        # chart -> the visit whose INSURANCE LOOK-UP card is up (William 12/5/2026: ONE card per chart - its other look-up visits wait on the same answer)
        _back = wq.card_backs(self.lines)      # 12/10/2026: a look-up card the evening hand-back took back no longer stands for its chart
        self.lookup_cards = {str(e.get("pid")): str(e.get("visit")) for e in self.lines if e.get("action") == "CARD" and e.get("rule") == "OWNER-LOOKUP-NONE-1205" and e.get("ok")
                             and (str(e.get("visit")), e.get("rule")) not in _back}
        self.reroute = dict(x.split("=", 1) for x in (a.reroute or []) if "=" in x)      # each --reroute is ONE visit=order (an order holds commas)
        self.reroute = {_d(k): v.strip() for k, v in self.reroute.items() if _d(k) and re.fullmatch(r"\d+(,\d+)*", v.strip())}
        self.no_plan = {_d(x) for x in (a.no_plan or "").split(",") if _d(x)}
        self.only = {_d(x) for x in (a.only or "").split(",") if _d(x)}

    # ---- the register: ids, codes and amounts only
    def full_log(self, row, action, text):
        """The helper's whole answer, into the workspace-only log (logs/work_queue_act_<stamp>.log) - never a register, never the repository."""
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.log_path)), exist_ok=True)
            with open(self.log_path, "a") as fh: fh.write("%s v%s %s %s: %s\n" % (_now().strftime("%Y-%m-%dT%H:%M:%SZ"), row.get("visitid"), action, row.get("rule"), text))
        except OSError: pass

    def record(self, row, action, dollars, result, ok, code=None, extra=None):
        self.full_log(row, action, result)
        e = {"at": _now().strftime("%Y-%m-%dT%H:%M:%SZ"), "stamp": self.stamp, "visit": str(row["visitid"]), "pid": str(row.get("pid") or ""),
             "action": action, "rule": row["rule"], "dollars": round(_f(dollars), 2), "result": clean_result(result),
             "ok": bool(ok), "live": self.live}
        if code: e["code"] = code
        if extra: e.update(extra)
        os.makedirs(os.path.dirname(os.path.abspath(self.reg_path)), exist_ok=True)
        with open(self.reg_path, "a") as fh: fh.write(json.dumps(e) + "\n")
        self.done.add(str(row["visitid"]))
        s = self.acted.setdefault(str(row["visitid"]), {"acted": None, "card": {}, "tries": 0})
        if action != "CARD" and ok and action in wq.COUNTING: s["acted"] = self.today
        if e.get("wrote"): s["acted"] = self.today
        if e.get("new_visit"): s["new_visit"] = str(e["new_visit"])
        if action == "HOLD-DEATH": s["death"] = self.today
        if action == "CARD": s["card"][row["rule"]] = self.today
        if action == "CARD-BACK": s["card"].pop(row["rule"], None)      # 12/10/2026: the evening hand-back ends the open-card hold
        return e

    def skip(self, row, why):
        self.skips[why.split(" (")[0].split(" - ")[0]] += 1
        self.say("SKIP v%s %s: %s" % (row["visitid"], row["rule"], why))
        return None

    def refuse(self, row, why):
        self.say("REFUSED v%s %s: %s - nothing sent" % (row["visitid"], row["rule"], why)); self.skips["refused by a guard"] += 1
        return None

    # ---- the deceased guard BEFORE any helper edits a visit it will send (the independent review of 11/26/2026, finding 11)
    def death_hold(self, row, v, dos=None, carrier=None, cpt=None):
        """True when the visit must not be touched. deceased_guard.check once - a look-up only in a live start (a dry start buys none and says
        'DRY - date of death not checked' when the cache does not cover the date). A block or a death on record whose day is not known (DayLost):
        nothing is edited or sent, a HOLD-DEATH line is recorded (later starts and the planner hold the visit) and the visit goes on the
        date-of-death rule's list. Any other error: nothing is edited this start, no line (the next start asks again)."""
        dos = dos or v.dos; carrier = v.carrier if carrier is None else carrier; cpt = cpt or v.lead_cpt
        diso = dos.isoformat() if hasattr(dos, "isoformat") else str(dos or "")
        try:
            blocked, _ = self.port.death_check(v.pid, diso, carrier, cpt, allow_lookup=self.live)      # (its words carry the day of death: never in a line)
            kind = "blocked"
        except Exception as e:
            if type(e).__name__ != "DayLost":
                self.skip(row, "the date-of-death check gave no answer (%s) - nothing edited; the next start asks again" % type(e).__name__)
                return True
            blocked, kind = True, "day not known"      # a date of death on record whose day cannot be read here: not cleared
        if not blocked:
            if not self.live:
                try: covered = self.port.death_covered(v.pid, diso)
                except Exception: covered = False
                if not covered: self.say("  DRY - date of death not checked v%s DOS %s (a dry start buys no look-up)" % (v.vid, diso))
            return False
        self.counts["HOLD-DEATH"] += 1
        self.deaths.append({"visit": str(row["visitid"]), "pid": v.pid, "charges": [c["cid"] for c in v.charges], "dos": diso, "kind": kind, "rule": row["rule"]})
        self.say("HOLD-DEATH v%s pat%s %s DOS %s: the deceased guard did not clear it (%s) - nothing edited or sent; the date-of-death rule decides (void)" % (
            row["visitid"], v.pid, row["rule"], diso, kind))
        self.record(row, "HOLD-DEATH", v.insbal, "deceased guard: %s - DOS %s; nothing edited or sent" % (kind, diso), True, extra={"death": kind})
        return True

    # ---- the live read and the skips every row passes
    def resolve_pid(self, row):
        if row.get("pid"): return row["pid"]
        cid = row.get("charge")
        if not cid: return ""
        try:
            m = re.search(r'<patient\s(?:[^>]*?\s)?id="(?:pat)?(\d+)"', self.port.detail(cid))
            return m.group(1) if m else ""
        except Exception:
            return ""

    def precheck(self, row):
        """-> Visit, or None after a SKIP line. The live re-read and the skips of the specification (B3)."""
        vid = str(row["visitid"])
        if vid in self.done: return self.skip(row, "already acted on in this run - one action per visit")
        if vid in self.watch: return self.skip(row, "on the timely-filing watch")
        pid = self.resolve_pid(row)
        if not pid: return self.skip(row, "chart unknown - the visit's charge detail could not be read")
        row["pid"] = pid
        if pid in self.board: return self.skip(row, "the chart waits on William's turn on the board")
        last = self.acted.get(vid) or {}
        if last.get("death"): return self.skip(row, "held: the deceased guard did not clear it on %s - the date-of-death rule decides" % last["death"].isoformat())
        for d in (last.get("acted"), self.rebilled.get(vid)):
            if d and (self.today - d).days < wq.WAIT_DAYS:
                return self.skip(row, "acted on %s - the 30-day wait" % d.isoformat())
        try: v = Visit(pid, vid, self.port.history(pid, vid))
        except Exception as e: return self.skip(row, "visit history unreadable (%s) - next run" % type(e).__name__)
        if not v.charges: return self.skip(row, "no live charge on the visit")
        if any(c["carrier"] == "FLO99" for c in v.charges): return self.skip(row, "FLO99 balance on a line of the visit - the paper-check hold")
        if v.insbal + v.patbal <= 0.005: return self.skip(row, "nothing left on the visit - settled")
        paid = v.payments_since(wq._date(row.get("basis")) or self.planned)
        if paid and row["step"] != "FOLLOW_UP": return self.skip(row, "a payment came since the plan (posted %s, $%.2f)" % (paid[0]["posted"], paid[0]["amount"]))
        lb = v.last_billed
        if lb and (self.today - lb).days < wq.WAIT_DAYS and row["step"] not in ("FOLLOW_UP",):
            return self.skip(row, "re-sent %s - the 30-day wait" % lb.isoformat())
        return v

    def cap(self, row):
        if self.n_actions >= self.a.max:
            self.skips["the run's action cap"] += 1
            self.say("LATER v%s %s: the run's cap of %d actions is reached - the next run" % (row["visitid"], row["rule"], self.a.max))
            return True
        return False

    # ---- the actions
    def act(self, row):
        step = row["step"]
        if step != wq.RULES[row["rule"]][0]:      # the action comes from the step the RULE names, never from a damaged row (the review of 11/26/2026, finding 8)
            return self.refuse(row, "step %s does not match its rule (the rule's step is %s)" % (step, wq.RULES[row["rule"]][0]))
        if step == "CASCADE": return self.cascade(row)
        if step in ("OWNER", "FOLLOW_UP"): return self.owner(row)
        if step in ("WAIT", "HOLD", "LIST"): self.counts[step] += 1; return None
        if step == "WOINSBANK" and not [c for c in (row.get("checks") or []) if wq.norm_check(c) in self.treasury]:
            return self.woinsbank(row, None)                       # no Treasury match: a LIST line - nothing is read or written, no cap used
        if self.cap(row): return None
        v = self.precheck(row)
        if v is None: return None
        fn = {"WRITE_OFF": self.write_off, "WOINSBANK": self.woinsbank, "FIX_DX": self.fix_dx, "HOSPICE_GV": self.hospice,
              "REDATE": self.redate, "SECONDARY": self.secondary, "RESEND": self.resend}.get(step)
        if not fn: return self.skip(row, "no action for step %s" % step)
        try:
            return fn(row, v)
        except Refused as e:
            return self.refuse(row, str(e))
        except Exception as e:
            self.say("ERROR v%s %s: %s (the whole text: %s)" % (row["visitid"], row["rule"], type(e).__name__, self.log_path)); self.skips["error"] += 1
            self.full_log(row, "ERROR", "%s %s" % (type(e).__name__, e))
            return None

    def finish(self, row, action, dollars, result, ok, code=None, extra=None):
        self.n_actions += 1
        self.counts[action + ("" if self.live else " (dry)")] += 1
        short = cut(result)
        self.say("ACT v%s pat%s %s %s $%.2f -> %s%s%s" % (row["visitid"], row["pid"], action + (" " + code if code else ""), row["rule"], _f(dollars), short,
                                                       (" (AdvancedMD's whole answer: %s)" % self.log_path) if short != str(result) else "", "" if self.live else " [DRY]"))
        return self.record(row, action, dollars, result, ok, code, extra)

    def wo_lines(self, row, v, code, cars, treasury_ok, with_patient=False):
        """[(charge, carrier code)] of every line a write-off would touch, EVERY one through the code guard and the carrier-code check before
        anything is posted (the independent review of 11/26/2026, finding 4: the guard ran line by line, after the first post)."""
        out = []
        for c in v.charges:
            if c["insbal"] <= 0.004 and not (with_patient and c["patbal"] > 0.004): continue
            car = c["carrier"] if c["carrier"] in cars else (row.get("payer") if row.get("payer") in cars else c["carrier"])
            guard_writeoff(code, row["rule"], car, treasury_ok=treasury_ok, aging_rule=row.get("aging_rule"), codes=row.get("codes") or [])
            if car not in cars: raise Refused("line c%s: no carrier code %s for the write-off" % (c["cid"], car))
            out.append((c, car))
        return out

    def write_off(self, row, v, code=None, check=None, depositdate=None, note=None, treasury_ok=False):
        code = code or row.get("code")
        guard_writeoff(code, row["rule"], v.carrier, treasury_ok=treasury_ok, aging_rule=row.get("aging_rule"), codes=row.get("codes") or [])
        cars = self.port.carriers()
        move = code in COSTSHARE_CODES and v.patbal > 0.005
        if not self.wo_lines(row, v, code, cars, treasury_ok, with_patient=move): return self.skip(row, "no open insurance balance to write off")
        if move:                                                       # nothing stays on the patient: the cost-share goes back to insurance first
            r = self.port.move(v.first_cid(), None, not self.live)
            self.say("  move_to_ins (no rebill) v%s: %s" % (v.vid, cut(r)))
            if self.live:
                v = Visit(v.pid, v.vid, self.port.history(v.pid, v.vid))
        lines = self.wo_lines(row, v, code, cars, treasury_ok)          # the lines as they stand now - every one guarded again, before the first post
        if not lines: return self.skip(row, "no open insurance balance to write off")
        total, res, ok = 0.0, [], True
        rule_words = wq.RULES[row["rule"]][2]
        note = re.sub(r'[<>&"]', "", note or ("Work queue %s - rule %s: %s (William 11/26/2026)" % (self.stamp, row["rule"], rule_words)))[:250]
        try:
            for c, car in lines:
                good, msg = self.port.post_writeoff(c["cid"], car, c["insbal"], code, check or ("WQ" + self.stamp[:10].replace("-", "")), depositdate, note, not self.live)
                res.append("c%s %s $%.2f %s" % (c["cid"], code, c["insbal"], "ok" if good else "FAILED " + re.sub(r"\s+", " ", str(msg))[:400]))      # (the register keeps only 'FAILED')
                if good: total += c["insbal"]
                else: ok = False
        except Exception as e:                                         # whatever was posted before it is recorded all the same (ok=False)
            ok = False; res.append("stopped at line %d of %d: %s" % (len(res) + 1, len(lines), type(e).__name__))
            self.full_log(row, "WRITE_OFF", "%s %s" % (type(e).__name__, e))
        return self.finish(row, "WOINSBANK" if code == "WOINSBANK" else "WRITE_OFF", total, "; ".join(res), ok and total > 0, code)

    def woinsbank(self, row, v):
        checks = [c for c in (row.get("checks") or []) if c]
        hit = [c for c in checks if wq.norm_check(c) in self.treasury]
        if not hit:
            self.counts["LIST"] += 1
            self.say("LIST v%s pat%s %s paid not posted $%.2f - %s: stays on William's list (decision 2)" % (
                row["visitid"], row.get("pid") or "?", row.get("payer"), v.insbal if v else _f(row.get("amount")),
                ("check %s not on the Treasury ledger" % ",".join(checks)) if checks else "no check number on file"))
            return None
        posted = {wq.norm_check(c) for c in checks} & v.checks_posted()
        if posted:                                                     # the remit IS posted on the visit: not 'paid, never posted' (review of 11/26/2026, finding 2)
            return self.skip(row, "check %s is already posted on the visit - not paid-never-posted; what is left waits for its own rule" % ",".join(sorted(posted)))
        d = wq._date(row.get("paid_on")) or self.today
        note = ("Paid not posted - payer %s, check %s, paid %s, $%.2f; Treasury deposit matched (rules.md 11/2/2026; William 11/26/2026) - work queue %s" % (
            row.get("payer"), hit[0], d.isoformat(), _f(row.get("paid") or v.insbal), self.stamp))[:250]
        return self.write_off(row, v, code="WOINSBANK", check=hit[0], depositdate=_mdy(d), note=note, treasury_ok=True)

    def seq_of(self, v):
        vis, pat, allc = self.port.visit_charges(v.first_cid())
        order = [x for x in str((vis.get("insorder") if vis is not None else "") or "").replace(" ", "").split(",") if x]
        return order

    @staticmethod
    def in_force(plan, dos):
        """The plan covers the date of service: its START date is not after it and its END date is not before it. 12/5/2026: only the end date
        was compared, and AdvancedMD refused every claim to a plan whose start date is after the visit (21 of 23 Unbilled rows on 12/5)."""
        begin, end = wq._date(plan.get("begindate")), wq._date(plan.get("enddate"))
        return not (dos and begin and begin > dos) and not (dos and end and end < dos)

    def seq_for(self, v, payer):
        """The chart sequence of the payer the row names (getdemographic plans, the carrier code -> carN of carriers.json); no payer named = the
        first plan of the visit's order. None when that payer has no plan in force on the date of service."""
        if not payer: return (self.seq_of(v) or [None])[0]
        car = self.port.carriers().get(payer)
        pa, plans = self.port.plans(v.pid)
        dos = v.charges[0]["dos"]
        live = [p for p in plans if car and p.get("carrier") == car and self.in_force(p, dos)]
        return str(live[0].get("sequence")) if len(live) == 1 else None

    def icn_live(self, v, payer):
        """The payer's claim number on the posted ERA payments of THAT payer on the visit (getchargedetaildataicd10: the <payment> carries
        origrefnum and carrierfid - the carrier's number without 'car'). Only when exactly ONE distinct number remains; else '' (never a guess -
        the independent review of 11/26/2026, finding 7: another payer's $0 denial gave Medicare's corrected claim BCBS's number)."""
        car = str(self.port.carriers().get(payer) or "") if payer else ""
        if not car: return ""
        found = set()
        for c in v.charges:
            try: root = ET.fromstring(self.port.detail(c["cid"]))
            except Exception: continue
            for p in root.iter("payment"):
                if p.get("void") == "1": continue
                fid = (p.get("carrierfid") or "").strip()
                mine = fid and (fid == car or fid.upper() == payer.upper() or (_d(fid) and _d(fid) == _d(car)))
                n = (p.get("origrefnum") or "").strip()
                if mine and n: found.add(n)
        return found.pop() if len(found) == 1 else ""

    def fix_dx(self, row, v):
        if self.death_hold(row, v): return None
        row_icn = str(row.get("icn") or "").strip()
        live = self.icn_live(v, row.get("payer"))
        icn = row_icn or live
        why = None
        if row_icn and live and row_icn != live: why = "the claim number on file is not the one on %s's remit" % row.get("payer")
        elif not re.fullmatch(r"[A-Za-z0-9-]{6,30}", icn or ""): why = "correction needs the payer's claim number" + (" (the one on file is not well-formed)" if icn else "")
        if why:
            row = dict(row, rule="OWNER-NO-ICN", step="OWNER", turn="william", kind=why)
            return self.owner(row, v=v)
        seq = self.seq_for(v, row.get("payer"))
        if not seq: return self.skip(row, "no single plan of %s on the chart - next plan" % row.get("payer"))
        r = self.port.dx_fix(v.pid, v.vid, v.first_cid(), seq, not self.live, icn)
        if str(r).startswith(("OK ", "SKIP")):                   # the cascade finds nothing to change: no rule makes the correction - his card
            return self.owner(dict(row, rule="OWNER-CORRECT", step="OWNER", turn="william", kind="the payer refuses the primary diagnosis; the dx cascade finds nothing to change (%s)" % str(r)[:60]), v=v)
        ok = (" -> 204" in str(r)) if self.live else str(r).startswith("DRY")
        return self.finish(row, "FIX_DX", v.insbal, r, ok)

    def hospice(self, row, v):
        # rules.md 9/20/2026: GV + ONE frequency-1 rebill TO MEDICARE. A hospice denial from any other plan (an Advantage plan) goes to the
        # insurance look-up: during a hospice election Original Medicare is the payer, and a GV re-send to the plan that denied is refused again
        # 12/5/2026 (the second review): a row with no payer is judged by the carrier the visit is billed to - before, it fell through to the
        # FIRST plan of the visit's order, whatever its carrier (an Advantage plan at seq 2 got the GV re-send)
        payer = str(row.get("payer") or v.carrier or "").strip()
        if not payer: return self.skip(row, "the hospice denial names no payer and the visit carries no carrier - a GV re-send goes to Original Medicare only; next plan")
        if payer not in wq.MEDICARE_CODES:
            return self.cascade(dict(row, payer=payer, rule="COB-WRONG-PAYER", step="CASCADE", turn="run",
                                     why="hospice denial from %s, not Original Medicare - the look-up finds Medicare's plan; a GV re-send goes to Medicare only" % payer))
        seq = self.seq_for(v, payer)
        if not seq: return self.skip(row, "no single plan of %s on the chart - next plan" % payer)
        if self.death_hold(row, v): return None
        item = {"who": "v%s" % v.vid, "pid": v.pid, "vid": v.vid, "cid": v.first_cid(), "seq": seq, "fix": "hospice", "note": row["rule"]}
        r = self.port.hospice(item, not self.live)
        if str(r).startswith("GV-ALREADY"):      # 12/5/2026: its billable lines went out with GV already (GV at entry) - never sent again unchanged: his card
            return self.owner(dict(row, rule="OWNER-HOSPICE-GV-1205", step="OWNER", turn="william",
                                   kind="hospice CO-B9 after the visit went out with GV - GV did not help"), v=v)
        ok = (" -> 204" in str(r)) if self.live else str(r).startswith("DRY")
        return self.finish(row, "HOSPICE_GV", v.insbal, r, ok)

    def holds_claim(self, v, sec):
        """Why the secondary `sec` already HOLDS the claim, read from the claim detail first (rules.md 9/21/2026; the independent review of
        11/26/2026, finding 3) - '' when nothing shows it: an insurance bill (<insbill>) marked paperedi="X" (the primary's remit forwarded it - the
        crossover), one that names the secondary's carrier, one billed on/after the primary's payment, the claim's own bill date on/after that
        payment, or a payment of the secondary itself. -> (True, why) when it holds the claim; (False, why) when the visit cannot be judged (no
        answer of the primary on it, a detail that cannot be read) - it waits as well; (False, '') when nothing stands in the way."""
        if v.paid_by(sec): return True, "%s already paid on the visit" % sec
        other = [p for c in v.charges for p in c["pays"] if p["carrier"] != sec] or [p for c in v.charges for p in c["zero"] if p["carrier"] != sec]
        days = [p["date"] for p in other if p["date"]]
        if not days: return False, "no answer of the primary on the visit - the secondary waits for it"
        paid_on = min(days)
        try: root = ET.fromstring(self.port.detail(v.first_cid()))
        except Exception as e: return False, "the claim detail could not be read (%s) - next run" % type(e).__name__
        car = str(self.port.carriers().get(sec) or ""); name = re.sub(r"[^A-Z0-9]", "", str(self.port.carrier_names().get(sec) or "").upper())
        for b in root.iter("insbill"):
            bd = wq._date(b.get("billeddate")); when = bd.isoformat() if bd else "no date"
            if (b.get("paperedi") or "").strip().upper() == "X": return True, "an insurance bill marked X - the crossover - %s" % when
            bname = re.sub(r"[^A-Z0-9]", "", str(b.get("carriername") or "").upper())
            ids = {str(b.get(k) or "").strip() for k in ("carrier", "carrierid", "carrierfid", "carriercode")} - {""}
            if (bname and bname in (name, re.sub(r"[^A-Z0-9]", "", sec.upper()))) or sec in ids or (car and (car in ids or (_d(car) and _d(car) in {_d(x) for x in ids}))):
                return True, "an insurance bill to %s %s" % (sec, when)
            if bd and bd >= paid_on: return True, "billed %s, on/after the primary's payment %s" % (when, paid_on.isoformat())
        if v.last_billed and v.last_billed >= paid_on: return True, "the claim was billed %s, on/after the primary's payment %s" % (v.last_billed.isoformat(), paid_on.isoformat())
        return False, ""

    def plan_at(self, v, seq):
        """The chart's plan at sequence `seq` -> (its carrier id carN, its carrier code by carriers.json); ('', '') when there is none."""
        try: pa, plans = self.port.plans(v.pid)
        except Exception: return "", ""
        rev = {car: code for code, car in self.port.carriers().items()}
        p = next((x for x in plans if str(x.get("sequence")) == str(seq)), None)
        return (p.get("carrier") or "", rev.get(p.get("carrier"), "")) if p else ("", "")

    def resend(self, row, v):
        seq = self.seq_for(v, row.get("payer"))
        if not seq: return self.skip(row, "no single plan of %s on the chart - next plan" % row.get("payer"))
        order = [seq]
        if row.get("payer") and v.carrier and row["payer"] != v.carrier:
            return self.skip(row, "billed to %s now, planned for %s - next plan" % (v.carrier, row["payer"]))
        target = row.get("payer") or v.carrier
        got = v.paid_by(target)
        if got: return self.skip(row, "%s already paid on this visit (posted %s, $%.2f) - a resend would be a second claim" % (target, got[0]["posted"], got[0]["amount"]))
        # William 12/5/2026 (rule 3): a resend to a SECONDARY (another plan adjudicated on the visit) whose plan said 'no coverage' - on this visit,
        # before or after the last bill, or on another visit of the chart - goes to the look-up (its end-date, then RULE C), never a resend
        cars0 = set(self.port.carriers() or {})
        if any(p["carrier"] in cars0 and p["carrier"] != target and (p["amount"] > 0.005 or any(k.startswith("PR") for k, _ in p["reasons"]))
               for c in v.charges for p in c["pays"] + c["zero"]):
            dead = self.coverage_dead(v, target)
            if dead: return self.lookup(row, v, target, dead) if isinstance(dead, Dead) else self.skip(row, dead)
        # 12/5/2026: a $0 posting of the payer after the last bill is its ANSWER (a PR-1 deductible, a denial), not silence - never a resend
        # The second review of 12/5/2026: by the CHECK's date, as aging_refresh dates a denial - an old remit posted after the rebill (an ERA
        # backlog, a restored check, a paper remit) is no answer to it, and the planner, still reading silence, re-planned the resend every run
        # for the actor to skip; and only a $0 posting WITH reasons is an answer (a code-less zero post or write-off line is not the payer's)
        lb = v.last_billed
        ans = sorted((p for c in v.charges for p in c["zero"] if p["carrier"] == target and p["reasons"] and lb and (p["date"] or p["posted"])
                      and (p["date"] or p["posted"]) >= lb), key=lambda p: p["date"] or p["posted"])
        if ans: return self.skip(row, "%s answered $0 after the last bill (check dated %s, reasons %s) - an answer, not silence: its reasons decide, never a resend" % (
            target, ans[-1]["date"] or ans[-1]["posted"], ",".join(k for k, _ in ans[-1]["reasons"])))
        # 12/5/2026 (the secondary sweep): a $0 answer that put the line to the deductible / coinsurance (PR-1/2/3) ADJUDICATED the claim - it is
        # on file and decided, whatever was billed after it. 10 Medicare resends of 11/27-12/4 went out behind such 5/28/2026 answers (the
        # ageing engine read 'PR-1 + CO-45' as silence); a resend only earns a duplicate denial, and the cost-share goes to the secondary or the write-off
        dec = sorted((p for c in v.charges for p in c["zero"] if p["carrier"] == target
                      and any(k[:2] == "PR" and k[2:] in ("1", "2", "3") for k, _ in p["reasons"])), key=lambda p: p["date"] or p["posted"] or datetime.date.min)
        if dec: return self.skip(row, "%s adjudicated the visit with a $0 cost-share answer (check dated %s, reasons %s) - the claim is on file and decided; "
                                 "a resend would be a duplicate - the cost-share goes to the secondary or the write-off" % (
            target, dec[-1]["date"] or dec[-1]["posted"], ",".join(k for k, _ in dec[-1]["reasons"])))
        # William 12/5/2026 (answer 3): the secondary's own claim status said it has NO record of the claim - ONE resend all the same (the
        # planner sends a second 'not found' to his card); any other resend to a secondary that holds the crossover is never a second claim
        if [p for c in v.charges for p in c["pays"] if p["carrier"] != target] and row["rule"] != "RESEND-NOT-ON-FILE-1110":
            holds, why = self.holds_claim(v, target)
            if holds and why.startswith("an insurance bill marked X"): return self.skip(row, "the secondary already holds the claim (%s) - claim status, never a second claim (rules.md 9/21/2026)" % why)
        # 12/5/2026 (the second review): a resend to a SECONDARY - another plan ADJUDICATED on the visit: paid, or a $0 answer with a cost-share
        # line - meets the guard of a secondary claim. 'Not found' or a long silence does not make a direct claim to VA, an Advantage plan or
        # Florida Blue behind Original Medicare stand (each refused), nor one outside the secondary's window, or on a line whose payment reasons
        # AdvancedMD cannot carry to the next payer. A wrong plan's $0 denial (CO / OA reasons only) does not make the re-routed plan a secondary.
        cars = set(self.port.carriers() or {})
        if any(p["carrier"] in cars and p["carrier"] != target and (p["amount"] > 0.005 or any(k.startswith("PR") for k, _ in p["reasons"]))
               for c in v.charges for p in c["pays"] + c["zero"]):
            why = self.secondary_guard(v, target, resend=True)
            if why: return self.skip(row, "a resend to %s, a secondary on this visit, would not stand: %s" % (target, why))
        if self.death_hold(row, v): return None
        if row["rule"] == "RESEND-SILENT-NOROUTE-1015":
            era = self.era_cache_hit(v.vid)
            if era: return self.skip(row, "the ERA cache holds a remit for the visit (%s) - the ERA step posts it" % era)
            if not self.live:                                          # a dry start makes no outside call that costs or records (review of 11/26/2026, finding 10)
                return self.finish(row, "RESEND", v.insbal, "DRY free checks (AdvancedMD eligibility on seq %s), then freq1 + rebill seq %s" % (order[0], order[0]), True)
            st = self.free_eligibility(v, order[0])
            if st == "INACTIVE":
                return self.cascade(dict(row, rule="COB-WRONG-PAYER", step="CASCADE", turn="run", why="AdvancedMD eligibility: the billed plan is not active"))
            if st != "ACTIVE": return self.skip(row, "AdvancedMD eligibility gave no answer (%s) - next run" % st)
        if not self.live:
            return self.finish(row, "RESEND", v.insbal, "DRY freq1 + rebill seq %s" % order[0], True)
        r = self.port.freq1(v.vid, v.first_cid(), order[0])
        return self.finish(row, "RESEND", v.insbal, r, " -> 204" in str(r))

    def era_cache_hit(self, vid):
        for p in glob.glob(os.path.join(self.a.ws, "era_details", "*.json")):
            try: j = json.load(open(p))
            except (OSError, ValueError): continue
            for x in (j.get("eracheckdetails") or []) if isinstance(j, dict) else []:
                if str(x.get("visitid")) == str(vid): return "check %s" % os.path.basename(p)[:-5]
        return ""

    def free_eligibility(self, v, seq):
        try:
            pa, plans = self.port.plans(v.pid)
            p = next((x for x in plans if str(x.get("sequence")) == str(seq)), None)
            if not p: return "no plan at sequence %s" % seq
            return str((self.port.eligibility(v.pid, str(p.get("id") or "").replace("ins", "")) or {}).get("status") or "UNKNOWN").split()[0]
        except Exception as e:
            return "error %s" % type(e).__name__

    def secondary_guard(self, v, code, resend=False):
        """'' when nothing stands in the way of ONE secondary claim to `code`; else why it must not go - each a claim the payer or AdvancedMD
        refuses, or one a standing rule forbids (the work-queue review of 12/5/2026: 33 of the 36 rows stuck in Unbilled / Exclusions were the
        queue's own secondary re-sends of 11/27 and 11/29, each logged ok on AdvancedMD's 204). Reads only the visit history already read.
        resend=True (the second review of 12/5/2026): the same guard for a RESEND to a secondary - only its own test of the secondary's $0
        answer is left out, since resend() already tests that answer against the last bill (a $0 before a corrected re-bill is not its answer)."""
        cars = set(self.port.carriers() or {})                         # insurance postings only (a patient payment carries no carrier code)
        # the primary's ANSWERS, a $0 one included: Medicare puts a whole line toward the deductible with a $0 payment (PR-1), and that
        # answer still crosses over and still leaves the Medigap's share - counting money postings only held such a line as 'inflated'
        # and let Florida Blue get a direct claim behind it
        prim = [p for c in v.charges for p in c["pays"] + c["zero"] if p["carrier"] in cars and p["carrier"] != code]
        if not prim:
            return "no answer from the primary is posted on the visit - a secondary claim needs the primary's remit first"
        # Original Medicare ADJUDICATED as the primary: it paid, or its $0 answer carries a cost-share line (PR - a deductible). A $0 with only
        # CO / OA reasons (CO-24: an Advantage plan is responsible) is Medicare saying it is NOT the payer - that plan is billed as the primary
        medicare = any(p["carrier"] in wq.MEDICARE_CODES and (p["amount"] > 0.005 or any(k.startswith("PR") for k, _ in p["reasons"])) for p in prim)
        if code in wq.VA_CODES and medicare:
            return "VA is never a secondary to Medicare (it pays only care it authorized) - no claim; the cost-share waits for William's answer"
        if code in wq.MA_SECONDARY and medicare:
            return "%s is a Medicare Advantage plan behind Original Medicare, which paid - an Advantage plan is never a secondary to Medicare; the look-up decides" % code
        if code in wq.CROSSOVER_ONLY and medicare:
            return "Florida Blue takes Medicare's crossover (William 9/13/2026) - never a direct secondary claim, on either frequency"
        if not resend:                                                 # resend() already reads every answer given after the last bill
            dead = self.coverage_dead(v, code)
            if dead: return dead
        # 12/5/2026 (the secondary sweep): the secondary's $0 answers it gave BEFORE the primary's latest posting were not answers to a claim
        # carrying the primary's remit (billed early, 'primary EOB needed'); only one posted on/after it decides. Humana paid 9 claims on a
        # chart this test, counting every $0, would have held
        prim_last = max([p["posted"] for p in prim if p["posted"]] or [None], key=lambda d: d or datetime.date.min)
        zero = sorted((p for c in v.charges for p in c["zero"] if p["carrier"] == code and (prim_last is None or (p["posted"] and p["posted"] >= prim_last))),
                      key=lambda p: p["posted"] or datetime.date.min)
        if zero and not resend:
            z = zero[-1]
            return "the secondary %s already answered $0 (posted %s, reasons %s) - its answer decides, never a second claim" % (
                code, z["posted"], ",".join(k for k, _ in z["reasons"]) or "none on file")
        days = [p["date"] for p in prim if p["date"]]
        if days:
            first = min(days)
            if (self.today - first).days > 365:
                return "the primary's remit %s is over 12 months old - the secondary's window is closed (10/15 rule: WOCLTREQ / WOCAID2ND)" % first
        for c in v.charges:                                            # AdvancedMD's own test before it builds the next payer's claim (payreasons.balanced)
            for p in c["pays"] + c["zero"]:
                if p["carrier"] in cars and (not p["reasons"] or abs(p["amount"] + sum(a for _, a in p["reasons"]) - c["fee"]) >= 0.011):
                    return "a posted payment on charge %s has reason codes missing or not balancing to the fee - AdvancedMD refuses the claim (Unbilled); the payment-reasons repair first" % c["cid"]
        # the cost-share, CHARGE BY CHARGE (the second review of 12/5/2026): a line's PR lines come from the primary's money posting on it, or
        # from its $0 answer when the line has none - Medicare can pay one line and put the next wholly to the deductible (PR-1), and counting
        # the money postings only for the whole visit dropped that deductible and held the visit as an 'inflated line' every run
        owed = 0.0; money = False
        for c in v.charges:
            cp = [p for p in c["pays"] + c["zero"] if p["carrier"] in cars and p["carrier"] != code]
            cm = [p for p in cp if p["amount"] > 0.005]
            money = money or bool(cm)
            owed += sum(a for p in (cm or cp) for k, a in p["reasons"] if k.startswith("PR"))
        owed = round(owed, 2)
        bal = round(v.insbal + v.patbal, 2)
        if not owed and not money:
            return "the primary paid nothing and left no patient share (reasons %s) - its denial decides; no secondary claim" % (
                ",".join(sorted({k for p in prim for k, _ in p["reasons"]})) or "none on file")
        if bal > owed + 1.0:
            return "the balance $%.2f is more than the primary's cost-share $%.2f (its PR lines) - the contractual write-off is missing (an inflated line); the payment-reasons repair first" % (bal, owed)
        return ""

    def coverage_dead(self, v, code):
        """'' unless the secondary `code` has said the member had NO COVERAGE with it on this visit's date. 12/5/2026, chart 44997: UNI20 (its
        old Advantage plan) answered PR-27 'coverage terminated' on 9/4/2026 for every date from 4/2024, five days before Medicare's remit, and
        the 12/5 sweep guard passed it as a pre-remit answer (CAP07's PR-200 the same). Such an answer stays true whenever it was given:
          - on THIS visit: a $0 from it with CARC 26 / 27 / 31 / 177 / 200, even when the visit was billed again after it (the old code's
            Medicare resends of 11/2026 came after such answers; a plan the look-up corrects is re-routed by the look-up, not billed here);
          - on ANOTHER visit of the chart (page 1 of its history: the recent visits): 27 / 200 (coverage ended or lapsed) for a DOS on or before
            this one, or 26 (not yet begun) for a DOS on or after it - unless the plan PAID a line on the far side of that date (coverage resumed).
        Never a claim then: the look-up decides (end-date the dead plan, find the plan in force)."""
        cov = lambda p, codes: [k for k, _ in p["reasons"] if k[2:] in codes]
        when = lambda p: p["date"] or p["posted"]
        own = [p for c in v.charges for p in c["zero"] if p["carrier"] == code and cov(p, COVERAGE_CARCS)]
        if own:
            p = max(own, key=lambda p: when(p) or datetime.date.min)
            return Dead("the secondary %s answered that the member had no coverage with it on this date (%s, dated %s) - the same answer whenever it came, "
                        "Medicare's remit or not; never a claim - the look-up decides (end-date the plan, find the one in force)" % (code, ",".join(cov(p, COVERAGE_CARCS)), when(p)))
        dos = v.dos
        if not dos: return ""
        try: others = self.other_visits(v)
        except Exception as e:
            return "the chart's history could not be read (%s) - %s's coverage answers on the other visits are unknown; next run" % (cut(str(e)), code)
        paid = [o.dos for o in others if o.paid_by(code)] + ([dos] if v.paid_by(code) else [])
        for o in sorted(others, key=lambda o: o.dos):
            for p in (p for c in o.charges for p in c["zero"] if p["carrier"] == code):
                ended, notyet = cov(p, COVERAGE_ENDED), cov(p, COVERAGE_NOT_YET)
                if ended and o.dos <= dos and not any(d >= o.dos for d in paid):
                    return Dead("the secondary %s answered that the member's coverage had ended (%s on visit %s, DOS %s) and has paid nothing dated since - this "
                                "DOS %s is later: never a claim - the look-up decides (end-date the plan, find the one in force)" % (code, ",".join(ended), o.vid, o.dos, dos))
                if notyet and o.dos >= dos and not any(d <= o.dos for d in paid):
                    return Dead("the secondary %s answered that the member's coverage had not begun (%s on visit %s, DOS %s) and has paid nothing dated before it - "
                                "this DOS %s is earlier: never a claim - the look-up decides (the plan's start date)" % (code, ",".join(notyet), o.vid, o.dos, dos))
        return ""

    def other_visits(self, v):
        """The chart's OTHER visits with a date of service, from page 1 of its history (the recent visits) - read once per chart per start."""
        if v.pid not in self.chart_cache: self.chart_cache[v.pid] = self.port.chart_history(v.pid)
        root = self.chart_cache[v.pid]; out = []
        for vid in dict.fromkeys(str(c.get("visit") or c.get("visitid") or "") for c in root.iter("charge")):
            if vid and vid != v.vid:
                o = Visit(v.pid, vid, root)
                if o.dos: out.append(o)
        return out

    def dead_since(self, v, code):
        """William 12/5/2026 (rule 3): the FIRST date of service on which the secondary `code` said the member had no coverage with it - a $0
        answer with CARC 27 / 200 / 31 (END_DATE_CARCS), on this visit or on page 1 of the chart's history - and after which it paid nothing
        (a payment for a later date means the coverage went on: that answer is not the end). None when there is no such date."""
        try: visits = [v] + self.other_visits(v)
        except Exception: visits = [v]
        days = sorted({o.dos for o in visits if o.dos for c in o.charges for p in c["zero"]
                       if p["carrier"] == code and any(k[2:] in END_DATE_CARCS for k, _ in p["reasons"])})
        paid = [o.dos for o in visits if o.dos and o.paid_by(code)]
        return next((d for d in days if not any(x >= d for x in paid)), None)

    def seq_codes(self, v):
        """sequence -> carrier code of the chart's plans (getdemographic; carriers.json carN -> code)."""
        try: pa, plans = self.port.plans(v.pid)
        except Exception: return {}
        rev = {car: code for code, car in self.port.carriers().items()}
        return {str(p.get("sequence")): rev.get(p.get("carrier"), "") for p in plans}

    def medicaid_last(self, v, seqs):
        """William 12/5/2026 (rule 4): Medicaid plans always go LAST in a visit's insurance order - the order kept as it is otherwise."""
        codes = self.seq_codes(v)
        return sorted(seqs, key=lambda s: codes.get(str(s), "") in wq.MEDICAID_LAST)

    def lookup(self, row, v, code, why):
        """William 12/5/2026 (rule 3): the secondary `code` answered 'no coverage' - its plan is END-DATED the day before the first such date
        of service (dead_since: 27 / 200 / 31, never followed by a payment), ONCE per chart, and the visit goes to the insurance look-up (RULE C,
        the run's CASCADE list), which finds the plan in force and bills it (--reroute) or puts William's card up (--no-plan). No end-date:
        a 26 / 177 answer, a plan that paid a later date, a plan that begins after that day or already ends on or before it, more than one plan
        of that carrier on the chart, the run's action cap - the look-up decides its dates. The end-date line (ENDDATE) is not a claim: it
        does not start the visit's 30-day wait, so the look-up's re-route can follow in the same run."""
        first = self.dead_since(v, code)
        note = ""
        if first and first <= (v.dos or first):
            end = first - datetime.timedelta(days=1)
            done = self.ended.get((v.pid, code))
            if done and done <= end: note = "end-dated %s earlier this run" % _mdy(done)
            else:
                car = self.port.carriers().get(code)
                try: pa, plans = self.port.plans(v.pid)
                except Exception as e: plans = None; note = "the chart's plans could not be read (%s) - not end-dated" % type(e).__name__
                mine = [p for p in plans or [] if car and p.get("carrier") == car]
                if plans is None: pass
                elif len(mine) != 1: note = "%d plans of %s on the chart - not end-dated; the look-up decides" % (len(mine), code)
                else:
                    p = mine[0]; begin, cur = wq._date(p.get("begindate")), wq._date(p.get("enddate"))
                    if begin and begin > end: note = "the plan begins %s, after the end date %s - not end-dated; the look-up decides its dates" % (_mdy(begin), _mdy(end))
                    elif cur and cur <= end: note = "the plan already ends %s" % _mdy(cur); self.ended[(v.pid, code)] = cur
                    elif self.n_actions >= self.a.max: note = "the run's action cap is reached - not end-dated this run (the next run, or the look-up)"
                    else:
                        mdy = _mdy(end)
                        try: good, msg = self.port.end_date(v.pid, p.get("id"), mdy, not self.live)
                        except Exception as e: good, msg = False, "%s %s" % (type(e).__name__, e)
                        if good and self.live:                         # read back: the plan's end date is the one written
                            try:
                                pa2, plans2 = self.port.plans(v.pid)
                                p2 = next((x for x in plans2 if x.get("id") == p.get("id")), {})
                                good = wq._date(p2.get("enddate")) == end
                                if not good: msg = "%s | read back: the plan's end date is %s, not %s" % (msg, p2.get("enddate") or "blank", mdy)
                            except Exception as e: good, msg = False, "%s | the read back failed (%s)" % (msg, type(e).__name__)
                        rec = dict(row, rule="LOOKUP-DEAD-SECONDARY-1205")
                        self.finish(rec, "ENDDATE", 0, "%s plan %s end %s (first no-coverage DOS %s): %s" % (code, p.get("id"), mdy, _mdy(first), cut(msg)), good,
                                    code=code, extra={"enddate": mdy, "first_dos": _mdy(first)})
                        if good: self.ended[(v.pid, code)] = end
                        note = ("end-dated %s" % mdy) if good else "the end-date did not go through - the look-up decides"
        elif first: note = "its first no-coverage date %s is after this DOS - not end-dated" % _mdy(first)
        else: note = "a 'not begun' / 'not eligible' answer, or the plan paid a later date - not end-dated; the look-up decides"
        return self.cascade(dict(row, rule="LOOKUP-DEAD-SECONDARY-1205", step="CASCADE", turn="run", was=row["rule"], secondary=code,
                                 why="%s; %s - the look-up finds the plan in force on the DOS and answers --reroute <visit>=<the primary's sequence>,<that plan's sequence>"
                                     % (why.split(" - the look-up decides")[0].split("; never a claim")[0], note)))

    def secondary(self, row, v, order=None):
        code = str(row.get("secondary") or "").strip()
        if not code or " " in code: return self.skip(row, "no single secondary on the plan")
        car = self.port.carriers().get(code)
        pa, plans = self.port.plans(v.pid)
        dos = v.charges[0]["dos"]
        mine = [p for p in plans if car and p.get("carrier") == car]
        live = [p for p in mine if self.in_force(p, dos)]
        if mine and not live:
            why = "secondary %s: its plan is not in force on the DOS %s (begins %s, ends %s) - AdvancedMD refuses the claim" % (
                code, dos, mine[0].get("begindate") or "-", mine[0].get("enddate") or "-")
            if order is None:      # William 12/5/2026 (rule 3): the insurance look-up finds the plan in force on the DOS - never a silent skip
                return self.cascade(dict(row, rule="LOOKUP-DEAD-SECONDARY-1205", step="CASCADE", turn="run", was=row["rule"], secondary=code,
                                         why=why + " - the look-up finds the plan in force on the DOS and answers --reroute <visit>=<the primary's sequence>,<that plan's sequence>"))
            return self.skip(row, why + " - the look-up's order names it; next plan")
        if len(live) != 1: return self.skip(row, "secondary %s: %d live plan(s) of that carrier on the chart - next plan" % (code, len(live)))
        holds, why = self.holds_claim(v, code)                         # the claim detail FIRST - before any move or rebill
        # William 12/5/2026 (answer 3): the secondary's claim status says it has NO record of the crossover - ONE claim to it all the same
        # (BILL-SECONDARY-NOTFOUND-1205), unless it has paid on the visit since; every guard below still stands
        if holds and (row["rule"] != "BILL-SECONDARY-NOTFOUND-1205" or v.paid_by(code)):
            return self.skip(row, "the secondary already holds the claim (%s) - claim status, never a second claim (rules.md 9/21/2026)" % why)
        if why and not holds: return self.skip(row, why)
        why = self.secondary_guard(v, code)
        if why:
            if isinstance(why, Dead) and order is None: return self.lookup(row, v, code, why)      # William 12/5/2026 (rule 3)
            return self.skip(row, why)
        if self.death_hold(row, v): return None
        sseq = str(live[0].get("sequence"))
        cur = self.seq_of(v)
        if order:                                                      # the look-up's order (--reroute): exactly that order, Medicaid last
            want = self.medicaid_last(v, [x for x in order.split(",") if x])
            if sseq not in want: return self.skip(row, "the look-up's order %s does not name %s's sequence %s - next plan" % (order, code, sseq))
        else:                                                          # the secondary joins the visit's order - before a Medicaid plan (rule 4)
            want = cur if sseq in cur else self.medicaid_last(v, cur + [sseq])
        new_order = None if want == cur else ",".join(want)
        if v.patbal > 0.005 or new_order:
            r = self.port.move(v.first_cid(), new_order, not self.live)
            self.say("  move_to_ins --no-rebill v%s order %s: %s" % (v.vid, new_order or "unchanged", cut(r)))
            if self.live and str(r).startswith("FAULT"): return self.finish(row, "SECONDARY", v.insbal + v.patbal, "move did not go through: %s" % r, False)
        if not self.live:
            return self.finish(row, "SECONDARY", v.insbal + v.patbal, "DRY freq1 + rebill seq %s (%s)" % (sseq, code), True)
        r = self.port.freq1(v.vid, v.first_cid(), sseq)
        return self.finish(row, "SECONDARY", v.insbal + v.patbal, "%s (%s)" % (r, code), " -> 204" in str(r))

    def redate(self, row, v):
        """CO-151 on CCM: ONE new visit on the last day of the month with all the visit's lines (redate_recode_1119.py's two-step create),
        read back, then the old lines' write-offs, $0 postings and charges voided. Refused: real money on the visit, a lead code that is not
        CCM, another CCM claim of the chart in that month (the duplicate rule: void, never rebill - William), a date-of-death answer.
        11/26/2026 (the independent review, finding 5): the moment addvisit returns the new visit a register line says so (wrote, new_visit) -
        it counts as acted at once (the 30-day wait), and no second re-date of the claim is made while that new visit exists (it goes to William's
        card). When the charge step or the read-back fails, the new visit's lines are voided and William gets a card; every void's answer is
        read, and an old line that could not be voided is never reported ok (two CCM claims in the month - his card)."""
        prior = (self.acted.get(str(row["visitid"])) or {}).get("new_visit")
        if prior:
            return self.owner(dict(row, rule="OWNER-REDATE-1004", step="OWNER", turn="william",
                                   kind="re-date: new visit %s was already made for this claim - no second re-date while it exists" % prior), v=v)
        if any(c["pays"] for c in v.charges): raise Refused("real money is posted on the visit")
        if not set(c["cpt"] for c in v.charges) & CCM: raise Refused("not a CCM claim")
        dos = v.charges[0]["dos"]; new = wq.last_day_of_month(dos)
        if new == dos: raise Refused("already dated the last day of its month")
        month = [c for c in self.port.chart_history(v.pid).iter("charge") if c.get("void") != "1" and str(c.get("visit")) != v.vid
                 and (c.get("proccode") or "").strip() in CCM and wq._date(c.get("dos")) and wq._date(c.get("dos")).replace(day=1) == dos.replace(day=1)]
        if month: raise Refused("the chart holds another CCM claim in that month (visit %s) - the duplicate rule is William's" % month[0].get("visit"))
        if self.death_hold(row, v, dos=new): return None              # the NEW date, before anything is written
        vis, pat, allc = self.port.visit_charges(v.first_cid())
        lines = [c for c in allc if c.get("void") != "1"]
        if len(lines) != len(v.charges): raise Refused("the visit's charges could not all be read")
        if not self.live:
            return self.finish(row, "REDATE", v.insbal, "DRY would re-enter %d line(s) on %s and void the old lines" % (len(lines), _mdy(new)), True)
        d = self.port.post(self.port.msg("getdemographic", "demographics", {"patientid": v.pid, "nocookie": "1"}))
        m = re.search(r'<respparty id="(resp\d+)"', d)
        if not m: raise Refused("no responsible party on the chart")
        nd = _mdy(new); chg = ""
        for c in lines:
            dc = (c.get("diagcodes") or "").split(); fee = c.get("fee") or "0"
            chg += ('<charge id="" respparty="%s" begindate="%s" enddate="%s" diagcodes="%s" modcodes="%s" aging="%s" billins="1" proccode="%s" cobcode="" '
                    'pos="%s" tos="%s" units="%s" netfee="0" fee="%s" allowed="%s" patportion="0.00" insportion="%s" patbalance="0.00" insbalance="%s" '
                    'finclasscode="CC" lineitemnote=""><diagcodelist>%s</diagcodelist></charge>') % (
                m.group(1), nd, nd, c.get("diagcodes") or "", c.get("modcodes") or "", nd, c.get("proccode"), c.get("pos") or "", c.get("tos") or "01",
                c.get("units") or "1", fee, fee, fee, fee, "".join('<diagcode id="%s"/>' % re.sub(r"\D", "", x) for x in dc))
        ctx = {k: vis.get(k) for k in ("episode", "profile", "facility", "refplan", "insorder", "onhcfa")}
        hdr = {"patientid": "pat" + v.pid, "episodeid": ctx["episode"], "approval": "1", "inspectorenabled": "1", "getfinancials": "-1", "customclaimfieldsavailable": "1", "nocookie": "1"}
        appt = ('<appt id="" patient="pat%s" episode="%s" date="%s" profile="%s" facility="%s" refplan="%s" insorder="%s" onhcfa="%s" acceptassign="1" forcepaper="0" '
                'isappt="0" note="" billingnote="" referenceid=""/>') % (v.pid, ctx["episode"], nd, ctx["profile"], ctx["facility"], ctx["refplan"], ctx["insorder"], ctx["onhcfa"] or "0")
        r0 = self.port.post(self.port.msg("addvisit", "chargeentry", hdr, appt))
        mv = re.search(r'id="(vst\d+)"', r0 or "")
        if "Fault" in (r0 or ""): return self.finish(row, "REDATE", v.insbal, "addvisit refused - nothing written, nothing voided", False)
        if not mv:                                                     # no fault and no visit id: a visit may have been made - held as one, William's card
            self.record(row, "REDATE", v.insbal, "addvisit gave no visit id - a new visit may exist", False, extra={"wrote": True, "new_visit": "unknown"})
            self.finish(row, "REDATE", v.insbal, "addvisit gave no visit id - nothing else written; card for William", False)
            return self.owner(dict(row, rule="OWNER-REDATE-1004", step="OWNER", turn="william", kind="re-date: addvisit gave no visit id - look for a new empty visit on %s" % nd), v=v)
        newv = mv.group(1); nid = _d(newv)
        self.record(row, "REDATE", v.insbal, "new visit %s made on %s - its lines next" % (nid, nd), False, extra={"wrote": True, "new_visit": nid})      # at once: counts as acted
        visx = ('<visit id="%s" date="%s" profile="%s" facility="%s" refplan="%s" insorder="%s" onhcfa="%s" acceptassign="1" forcepaper="0" force="1"><chargelist>%s</chargelist></visit>') % (
            newv, nd, ctx["profile"], ctx["facility"], ctx["refplan"], ctx["insorder"], ctx["onhcfa"] or "0", chg)
        try: r1 = self.port.post(self.port.msg("updvisitwithnewcharges", "chargeentry", hdr, visx))
        except Exception as e: r1 = "Fault %s" % type(e).__name__
        if "Fault" in (r1 or ""):
            undone = self.void_new(v, nid)
            self.finish(row, "REDATE", v.insbal, "new visit %s made, its lines not added; %s; old lines kept; card for William" % (nid, undone), False)
            return self.owner(dict(row, rule="OWNER-REDATE-1004", step="OWNER", turn="william", kind="re-date: new visit %s made, its lines not added (%s)" % (nid, undone)), v=v)
        newc = [c for c in self.port.chart_history(v.pid).iter("charge") if c.get("void") != "1" and str(c.get("visit")) == nid]
        if len(newc) != len(lines):
            undone = self.void_new(v, nid, newc)
            self.finish(row, "REDATE", v.insbal, "new visit %s read back %d of %d lines; %s; old lines kept; card for William" % (nid, len(newc), len(lines), undone), False)
            return self.owner(dict(row, rule="OWNER-REDATE-1004", step="OWNER", turn="william", kind="re-date: new visit %s read back %d of %d lines (%s)" % (nid, len(newc), len(lines), undone)), v=v)
        voids, fails = 0, []
        for c in v.charges:
            try: ch, wos, pays = self.port.void_state(c["cid"])
            except Exception as e: fails.append("c%s state unreadable" % c["cid"]); continue
            for kind, items, fn in (("write-off", wos, self.port.void_writeoff), ("posting", pays, self.port.void_payment)):
                for x in items:
                    if x.get("void") == "1": continue
                    ok_ = _answer(fn, v.pid, c["cid"], x.get("id"))
                    if ok_: voids += 1
                    else: fails.append("%s %s of c%s" % (kind, x.get("id"), c["cid"]))
            if _answer(self.port.void_charge, v.pid, c["cid"]): voids += 1
            else: fails.append("charge c%s" % c["cid"])
        if fails:
            self.finish(row, "REDATE", v.insbal, "new visit %s on %s with %d line(s); old line NOT voided (%s) - two CCM claims in the month; card for William" % (nid, nd, len(newc), "; ".join(fails)), False)
            return self.owner(dict(row, rule="OWNER-REDATE-1004", step="OWNER", turn="william",
                                   kind="re-date: old line not voided - two CCM claims in the month (new visit %s; %s)" % (nid, "; ".join(fails))), v=v)
        return self.finish(row, "REDATE", v.insbal, "new visit %s on %s with %d line(s); %d void(s) on the old visit" % (nid, nd, len(newc), voids), True)

    def void_new(self, v, nid, newc=None):
        """The new visit's lines voided after a re-date step that did not finish (an empty new visit has none) -> what was done, in words."""
        if newc is None:
            try: newc = [c for c in self.port.chart_history(v.pid).iter("charge") if c.get("void") != "1" and str(c.get("visit")) == nid]
            except Exception as e: return "the new visit could not be read (%s) - its lines not voided" % type(e).__name__
        if not newc: return "the new visit holds no line"
        done = sum(1 for c in newc if _answer(self.port.void_charge, v.pid, _d(c.get("id"))))
        return "the new visit's lines voided %d of %d" % (done, len(newc))

    # ---- wrong payer: the run's RULE C, then ONE re-route here
    def cascade(self, row):
        vid = str(row["visitid"])
        if vid in self.no_plan:
            if row["rule"] == "LOOKUP-SEC-VA-MA-1205":
                # William 12/5/2026 (answer 4): no Medicaid or supplement plan behind Medicare for VA / an Advantage plan - "anything with no payer
                # follows your usual cost-share rule (WOCLTREQ once the visit is a year old)": a NOPLAN line, no card; the planner reads it
                self.counts["NOPLAN"] += 1
                self.say("NOPLAN v%s pat%s %s $%.2f: the look-up found no Medicaid or supplement plan in force on DOS %s - the usual cost-share rule (WOCLTREQ once the visit is a year old)" % (
                    vid, row.get("pid") or "?", row.get("secondary") or row.get("payer") or "-", _f(row.get("amount")), row.get("dos") or "?"))
                self.record(row, "NOPLAN", row.get("amount"), "look-up: no Medicaid or supplement plan in force on DOS %s - the usual cost-share rule (WOCLTREQ at 12 months)" % (row.get("dos") or "?"), True)
                return None
            if row["rule"] in wq.LOOKUP_RULES:                         # William 12/5/2026: the look-up found no plan for the cost-share - ONE card per chart says what it needs
                pid = str(row.get("pid") or "")
                if pid and pid in self.lookup_cards:
                    return self.skip(row, "the chart's INSURANCE LOOK-UP card is already on William's turn (visit %s) - one card per chart" % self.lookup_cards[pid])
                card = self.owner(dict(row, rule="OWNER-LOOKUP-NONE-1205", step="OWNER", turn="william", was=row["rule"],
                                       kind="insurance look-up: no plan found in force on the DOS for the cost-share"))
                if card and pid: self.lookup_cards[pid] = str(row["visitid"])
                return card
            return self.owner(dict(row, rule="OWNER-NO-RULE", step="OWNER", turn="william", kind="insurance: the RULE C cascade found no live plan - face sheet needed"))
        if vid in self.reroute:
            if self.cap(row): return None
            v = self.precheck(row)
            if v is None: return None
            order = self.reroute[vid]
            seqs = [x for x in order.split(",") if x]
            fixed = self.medicaid_last(v, seqs)
            if fixed != seqs:                                          # William 12/5/2026 (rule 4): Medicaid plans always go last
                self.say("  v%s: the look-up's order %s puts a Medicaid plan ahead of another plan - sent as %s (Medicaid last, William 12/5/2026)" % (vid, order, ",".join(fixed)))
                seqs = fixed; order = ",".join(fixed)
            at = []
            for x in seqs:
                car_id, code = self.plan_at(v, x)
                if not car_id: return self.skip(row, "no plan at sequence %s on the chart - next plan" % x)
                if not code: return self.skip(row, "the plan at sequence %s (%s) has no carrier code in carriers.json - next plan" % (x, car_id))
                at.append((x, code, bool(v.paid_by(code))))
            # William 12/5/2026 (answer 4): an order that leaves out a plan which PAID on the visit (an Advantage plan in force where Medicare
            # paid) would bill a second payer while the first one's money stays posted - William says which plan was live; nothing is sent
            cars_ = set(self.port.carriers() or {}); named_ = {code for _, code, _ in at}
            left = sorted({p["carrier"] for c in v.charges for p in c["pays"] if p["carrier"] in cars_ and p["carrier"] not in named_})
            if left:
                return self.owner(dict(row, rule="OWNER-PAID-LEFT-OUT-1205", step="OWNER", turn="william", was=row["rule"], order=order, left_out=" ".join(left),
                                       in_force="/".join(code for _, code, _ in at), kind="the look-up's order %s leaves out %s, which paid on the visit" % (order, "/".join(left))), v)
            seq0, target, lead_paid = at[0]
            if lead_paid:
                # William 12/5/2026 (rules 3 and 4): the lead plan - the primary - already paid, so the look-up's order is for the COST-SHARE: the first
                # plan of the order that has not paid is billed as the secondary, in exactly that order and through every guard of a secondary claim
                nxt = next((code for x, code, paid in at[1:] if not paid), None)
                if nxt: return self.secondary(dict(row, secondary=nxt), v, order=order)
                got = v.paid_by(target)
                return self.skip(row, "%s already paid on this visit (posted %s, $%.2f) - a re-route to it would be a second claim" % (target, got[0]["posted"], got[0]["amount"]))
            if any(paid for x, code, paid in at[1:]):
                return self.refuse(row, "the order %s puts %s, which has not paid, ahead of a plan that paid on the visit - the cost-share goes after the payer that paid" % (order, target))
            if self.death_hold(row, v): return None
            if v.patbal > 0.005:                                   # never the patient balance: it goes back with the order, then ONE rebill
                r = self.port.move(v.first_cid(), order, not self.live)
                if not self.live: return self.finish(dict(row), "REROUTE", v.insbal + v.patbal, "%s | DRY freq1 + rebill seq %s" % (r, seq0), True)
                if str(r).startswith("FAULT"): return self.finish(row, "REROUTE", v.insbal + v.patbal, "move failed: %s" % r, False)
                r2 = self.port.freq1(v.vid, v.first_cid(), seq0)
                return self.finish(row, "REROUTE", v.insbal + v.patbal, "%s | %s" % (r, r2), " -> 204" in str(r2))
            r = self.port.reroute(v.vid, v.first_cid(), order, not self.live)
            ok = (" -> 204" in str(r)) if self.live else "DRY" in str(r)
            return self.finish(row, "REROUTE", v.insbal, r, ok)
        if len(self.cascade_charts) >= self.a.max_cascade and row.get("pid") not in self.cascade_charts:
            self.skips["the run's cascade cap"] += 1; return None
        self.cascade_charts.add(row.get("pid"))
        self.counts["CASCADE"] += 1
        self.say("CASCADE v%s pat%s %s charge %s %s %s $%.2f%s: RULE C decides the live plan, then `python3 work_queue_act.py --live --stamp %s --reroute %s=<order>` (nothing found: --no-plan %s)" % (
            vid, row.get("pid"), row["rule"], row.get("charge") or "-", row.get("payer"), ",".join(row.get("codes") or []) or "-", _f(row.get("amount")),
            (" (" + row["why"] + ")") if row.get("why") else "", self.stamp, vid, vid))
        return None

    # ---- William's turn: one card per visit, an appeal letter's facts where one fits
    def owner(self, row, v=None):
        vid = str(row["visitid"])
        if row["rule"] in ((self.acted.get(vid) or {}).get("card") or {}):
            return self.skip(row, "the card is already on William's turn")
        if len(self.cards) >= self.card_room:
            self.skips["the day's card cap (William 11/26/2026: 15 a day, biggest first)"] += 1; return None
        if not row.get("pid"): row["pid"] = self.resolve_pid(row)      # 12/10/2026: a card made without its chart number (denial-x-<visit>) can never be grouped, twinned or handed back
        if row["step"] == "FOLLOW_UP":
            v = v or self.precheck_soft(row)
            if v is not None and v.payments_since(wq._date(row.get("appeal_sent"))):
                self.counts["FOLLOW_UP paid"] += 1; self.say("FOLLOW-UP v%s: paid since the appeal - nothing to do" % vid); return None
            if wq._date(row.get("due")) and wq._date(row["due"]) > self.today: self.counts["WAIT"] += 1; return None
        card = self.card(row)
        self.cards.append(card)
        self.counts["CARD"] += 1
        self.say("CARD v%s pat%s %s %s $%.2f: %s" % (vid, row.get("pid"), row["rule"], row.get("payer"), _f(row.get("amount")), card["need"][:150]))
        if card.get("appeal"):
            ap = card["appeal"]
            self.say("APPEAL v%s pat%s %s DOS %s %s codes %s $%.2f ICN %s - proof: %s" % (vid, row.get("pid"), ap["payer"], ap["dos"], ap["cpts"], ",".join(ap["codes"]) or "-", ap["amount"], ap["icn"] or "-", ap["proof"]))
        self.record(row, "CARD", row.get("amount"), card["kind"], bool(self.live and self.a.board_file))      # ok = it goes into this run's board file
        return card

    def precheck_soft(self, row):
        try: return Visit(row["pid"], row["visitid"], self.port.history(row["pid"], row["visitid"])) if row.get("pid") else None
        except Exception: return None

    def card(self, row):
        rule = row["rule"]; words = wq.RULES[rule][2]; amt = _f(row.get("amount"))
        head = "%s ($%s, v%s, DOS %s, %s, %s%s)" % (
            {"OWNER-HOSPICE-GV-1205": "HOSPICE AFTER GV",
             "OWNER-APPEAL": "APPEAL", "OWNER-RECORDS": "RECORDS", "OWNER-AUTH": "AUTHORIZATION", "OWNER-CRED": "CREDENTIALING", "OWNER-POS-1110": "PLACE OF SERVICE",
             "OWNER-PAST-12M-1120": "PAST 12 MONTHS", "OWNER-HANDOFF-1110": "ASK THE PAYER", "OWNER-TWO-SECONDARIES": "WHICH SECONDARY",
             "OWNER-NO-ICN": "CORRECTED CLAIM", "FOLLOWUP-APPEAL-1126": "APPEAL FOLLOW-UP", "OWNER-CROSSOVER-SILENT-0921": "ASK THE SECONDARY",
             "OWNER-REDATE-1004": "RE-DATE NOT FINISHED", "OWNER-LOOKUP-NONE-1205": "INSURANCE LOOK-UP", "OWNER-PAID-LEFT-OUT-1205": "PLAN IN FORCE"}.get(rule, "DENIAL"),
            ("%.2f" % amt).rstrip("0").rstrip("."), row["visitid"], row.get("dos") or "?", row.get("cpts") or "-", row.get("payer") or "-",
            (", " + ",".join(row.get("codes") or [])) if row.get("codes") else "")
        ask = {"OWNER-HOSPICE-GV-1205": "the visit already went out with GV and Medicare denied it CO-B9 again - GV did not help (for example the visit is related to the terminal illness): say what to do (bill the hospice, GW if the visit is not related to the terminal illness, an appeal, or write off with the code) - it is never sent again unchanged",
               "OWNER-APPEAL": (APPEAL_FAX_ASK % ("appeal_%s_%s_signed.pdf" % (row["visitid"], re.sub(r"[^A-Z0-9]", "", str(row.get("payer") or "").upper()) or "<payer code>"))
                                if getattr(self, "faxing", False) else APPEAL_ASK),      # card() is also called unbound (self None)
               "OWNER-RECORDS": "the payer asks for records: send them, or say 'write off' with the code",
               "OWNER-AUTH": "paste the authorization / referral (face sheet or VA authorization), or say 'write off' with the code",
               "OWNER-CRED": "an enrollment gap - say what to do (fix the enrollment, re-render, or write off with the code)",
               "OWNER-POS-1110": "say whether this claim is corrected to 31 and sent again as a new claim (never again at 32)",
               "OWNER-PAST-12M-1120": "past the 12-month window: say 'send' (it goes once, on the timely-filing watch) or 'write off' with the code",
               "OWNER-HANDOFF-1110": "claim status gives no usable answer: ask the payer by portal or phone and say what they answered",
               "OWNER-TWO-SECONDARIES": "two live secondaries (%s): say which one is billed (the other is ended or billed after)" % (row.get("secondary") or "?"),
               "OWNER-NO-ICN": "the payer adjudicated this claim; the correction goes out as frequency 7 with the payer's claim number - paste the number from the remit or the portal",
               "FOLLOWUP-APPEAL-1126": "the appeal you sent on %s has no answer in 30 days: ask the payer by portal or phone (claim status is not bought for a claim with a denial on file)" % row.get("appeal_sent"),
               "OWNER-CROSSOVER-SILENT-0921": "the secondary %s has held this claim since it crossed over (%s days; %s): ask it by portal or phone and say what it answered - never a second claim (rules.md 9/21/2026)" % (
                   row.get("secondary") or row.get("payer") or "?", row.get("days_silent", "?"), row.get("cs_note") or "no answer"),
               "OWNER-PAID-LEFT-OUT-1205": "the insurance look-up found %s in force on this DOS (order %s), but %s already paid on the visit and the order leaves it out: say which plan was live - the other plan's payment is taken back first (a refund or a recoupment); nothing is billed until you answer" % (
                   row.get("in_force") or "a plan", row.get("order") or "?", row.get("left_out") or "another plan"),
               "OWNER-REDATE-1004": "the CO-151 re-date did not finish (%s): look at the chart in AdvancedMD - one CCM claim in the month goes out, never two; say what to keep" % (row.get("kind") or "see the register"),
               "OWNER-LOOKUP-NONE-1205": (("the insurance look-up could not tell which of %s was in force on this DOS: say which one is billed (Medicaid goes last), or paste the face sheet" % (row.get("secondary") or "the plans"))
                                          if row.get("was") == "LOOKUP-TWO-SECONDARIES-1205" else
                                          ("the insurance look-up found no plan in force on this DOS for the cost-share%s: paste the plan's member id or the face sheet (the look-up then bills it), or say 'write off' with the code - one card for the chart: its other visits waiting on the look-up follow your answer"
                                           % ((" (%s said no coverage%s)" % (row["secondary"], (", end-dated %s" % row["ended"]) if row.get("ended") else "")) if row.get("secondary") else "")))}.get(
                   rule, "say what to do (correct and send, appeal, or write off with the code)")
        need = "%s: %s" % (head, ask)
        appeal = None
        if rule == "OWNER-APPEAL":
            lead = next((c for c in row.get("codes") or []), "")
            from working_denials import DENIAL_RULES
            proof = row.get("ask") or {"29": "proof of timely submission (the clearinghouse acceptance report dated inside the filing window)", "50": "the visit note showing medical necessity",
                                       "39": "the authorization request and the facility's notice", "167": "a corrected diagnosis or the note that supports the one billed",
                                       "96": "the note and the benefit the remark names", "272": "the note against the payer's coverage guideline"}.get(wq.norm(lead), "the visit note and the remit")
            appeal = {"visit": str(row["visitid"]), "pid": str(row.get("pid") or ""), "payer": row.get("payer") or "", "dos": row.get("dos") or "", "cpts": row.get("cpts") or "",
                      "codes": row.get("codes") or [], "rarc": row.get("rarc") or [], "amount": amt, "icn": row.get("icn") or "",
                      "reason": (DENIAL_RULES.get(wq.norm(lead)) or ("", ""))[1][:200], "proof": proof}
        return {"card": "denial-%s-%s" % (row.get("pid") or "x", row["visitid"]), "visit": str(row["visitid"]), "pid": str(row.get("pid") or ""), "rule": rule,
                "kind": row.get("kind") or words[:60], "need": need, "why": "%s - %s (rule %s; %s)" % (words, wq.RULES[rule][3], rule, ",".join(row.get("source") or [])),
                "amount": amt, "appeal": appeal}

    # ---- the board file (live only): one card per visit through board_ops / facesheets_needed.handback_op
    def write_board_file(self):
        if not (self.live and self.a.board_file and self.cards): return 0
        import board_ops
        from facesheets_needed import handback_op
        items = load_items(self.a.items_dir, self.a.items)
        by_id = {r.get("id"): r for r in items}
        now = _now().strftime("%Y-%m-%dT%H:%M:%SZ")
        doc = wq._load(self.a.board_file) if os.path.exists(self.a.board_file) else None
        doc = doc or {"schema": "irb-board-updates/1", "source": "work queue %s" % self.stamp, "created": now, "ops": []}
        if self.a.asof and not doc.get("asof"): doc["asof"] = self.a.asof
        names = {}
        for c in self.cards:
            note = [{"who": "Claude", "text": "Work queue %s: %s" % (self.stamp, c["why"]), "at": now}]
            if c["card"] in by_id:
                doc["ops"].append(handback_op(c["card"], c["need"], note[0]["text"], why=c["why"], amount=c["amount"], ask="decision", at=now)); continue
            twin = next((r for r in items if c["pid"] and c["pid"] in board_ops.chart_numbers(r)), None)
            if twin: who = {k: twin.get(k, "") for k in ("patient", "dob", "facility", "mbi")}
            else:
                if c["pid"] not in names:
                    try:
                        pa, _ = self.port.plans(c["pid"]); names[c["pid"]] = {"patient": pa.get("name", ""), "dob": pa.get("dob", ""), "facility": "", "mbi": ""}
                    except Exception:
                        names[c["pid"]] = {"patient": "chart %s" % c["pid"], "dob": "", "facility": "", "mbi": ""}
                who = names[c["pid"]]
            row = dict(who, id=c["card"], amdid=c["pid"], need=c["need"], why=c["why"], amount=c["amount"], status="william", ask="decision", notes=note)
            doc["ops"] += board_ops.plan_new_row(items, row, same_item=False, now=now)
            items.append(row); by_id[row["id"]] = row
        board_ops.clean_file(doc)
        os.makedirs(os.path.dirname(os.path.abspath(self.a.board_file)), exist_ok=True)
        json.dump(doc, open(self.a.board_file, "w"), indent=1)
        return len(self.cards)

    def run(self):
        rows = [r for r in self.queue.get("rows") or [] if isinstance(r, dict) and r.get("rule") in wq.RULES]
        if self.only: rows = [r for r in rows if str(r.get("visitid")) in self.only]
        if self.reroute or self.no_plan:
            # the follow-up pass of the RULE C look-up: the visits it names. Two steps the actor itself lists for the look-up keep their own step
            # in the plan - a hospice denial of a plan other than Original Medicare (hospice()) and a resend whose plan AdvancedMD reads INACTIVE
            # (resend()) - so they are taken as the wrong-payer row they were listed as (the second review of 12/5/2026: the pass dropped them,
            # and they were listed again every run, never re-routed or carded)
            # 12/5/2026 (William, rule 3): a SECONDARY row the actor listed for the look-up (its plan said 'no coverage', or is not in force on the
            # DOS) is taken as the dead-secondary row it was listed as
            named = set(self.reroute) | self.no_plan
            rows = [r if r.get("step") == "CASCADE" else dict(r, rule="LOOKUP-DEAD-SECONDARY-1205" if r.get("step") == "SECONDARY" else "COB-WRONG-PAYER",
                                                              step="CASCADE", turn="run", was=r.get("rule"))
                    for r in rows if str(r.get("visitid")) in named and r.get("step") in ("CASCADE", "HOSPICE_GV", "RESEND", "SECONDARY")]
        self.cascade_charts = set()
        due = [r for r in rows if (wq._date(r.get("due")) or self.today) <= self.today or r.get("step") == "FOLLOW_UP"]
        if any(r["step"] not in ("WAIT", "HOLD", "LIST") for r in due): self.port.login()
        order = {"FIX_DX": 0, "HOSPICE_GV": 0, "REDATE": 0, "SECONDARY": 1, "RESEND": 2, "WOINSBANK": 3, "WRITE_OFF": 4, "CASCADE": 5, "OWNER": 6, "FOLLOW_UP": 6}      # money first: corrections and bills, then write-offs
        for r in sorted(due, key=lambda r: (order.get(r["step"], 9), -_f(r.get("amount")))):
            self.act(r)
        if self.cards:
            os.makedirs(self.a.outbox, exist_ok=True)
            p = os.path.join(self.a.outbox, "work_queue_cards_%s%s.json" % (self.stamp, "" if self.live else "_dry"))
            json.dump({"stamp": self.stamp, "live": self.live, "cards": self.cards}, open(p, "w"), indent=1)
            self.say("cards -> %s" % p)
        n = self.write_board_file()
        if self.deaths:                                                # the date-of-death rule's list (ids only; the outbox stays in the workspace)
            os.makedirs(self.a.outbox, exist_ok=True)
            p = os.path.join(self.a.outbox, "work_queue_death_%s%s.json" % (self.stamp, "" if self.live else "_dry"))
            json.dump({"stamp": self.stamp, "live": self.live, "about": "visits the work queue's deceased guard did not clear - nothing was edited or sent; "
                       "the date-of-death rule decides (a charge dated after a known death is VOIDED)", "visits": self.deaths}, open(p, "w"), indent=1)
            self.say("date-of-death list -> %s" % p)
        acts = {k: v for k, v in self.counts.items() if k not in ("WAIT", "HOLD", "LIST", "CARD", "CASCADE", "HOLD-DEATH", "NOPLAN")}
        self.say("RESULT work_queue_act %s %s: %d due of %d rows; acted %d (%s); cards %d%s; cascade %d%s; listed %d; held for the date of death %d; skipped %d (%s) -> %s" % (
            self.stamp, "LIVE" if self.live else "DRY (nothing written in AdvancedMD)", len(due), len(rows), sum(acts.values()),
            ", ".join("%s %d" % kv for kv in sorted(acts.items())) or "none", self.counts.get("CARD", 0), (" (%d into %s)" % (n, self.a.board_file)) if n else "",
            self.counts.get("CASCADE", 0), (", no plan found %d" % self.counts["NOPLAN"]) if self.counts.get("NOPLAN") else "", self.counts.get("LIST", 0),
            self.counts.get("HOLD-DEATH", 0), sum(self.skips.values()), ", ".join("%s %d" % kv for kv in self.skips.most_common()) or "none",
            self.reg_path if (acts or self.cards or self.deaths or self.counts.get("NOPLAN")) else "no register lines"))
        return 0

    # ---- the evening hand-back (William 12/9/2026): --stale-cards. It does not act on the plan and writes nothing in AdvancedMD.
    def stale_cards(self):
        """The EVENING HAND-BACK (the PLAIN ENGLISH header's --stale-cards paragraph): each open work-queue card on William's turn whose visit the
        current plan no longer gives to him goes to Claude's turn, or to done on proof that nothing is owed - ONE op per card in this run's board
        file, then one CARD-BACK line per open rule in the act register. -> 0, or 4 when a guard stopped the start (nothing written)."""
        import board_apply as ba, board_ops
        from facesheets_needed import parse_need, WQ_ID, SWEEP_BACK, SWEEP_DONE, TWIN_NOTE, last_note, all_note, all_targets
        a = self.a; now = _now().strftime("%Y-%m-%dT%H:%M:%SZ")
        def nothing(why):
            self.say("RESULT stale_cards %s: NOTHING DONE - %s" % (self.stamp, why)); return 4
        # the guards: each ends the start with one line, nothing written
        if self.live and not a.board_file: return nothing("--live without --board-file")
        items = load_items(a.items_dir, a.items)
        if not items: return nothing("BOARD NOT READ")
        doc = wq._load(a.board_file) if (a.board_file and os.path.exists(a.board_file)) else None      # as write_board_file reads it
        doc = doc or {"schema": "irb-board-updates/1", "source": "work queue %s" % self.stamp, "created": now, "ops": []}
        if a.asof: doc["asof"] = a.asof
        asof = doc.get("asof")
        if ba.tms(asof) == 0: return nothing("no --asof")
        planned = self.queue.get("planned")
        if not planned or abs(ba.tms(planned) - ba.tms(asof)) > 6 * 3600 * 1000: return nothing("PLAN TOO OLD - run work_queue.py first")
        # the board as it will be once this run's file is applied, and the plan by visit
        before = {str(x["id"]): x for x in items}
        after = json.loads(json.dumps(before)); ba.apply_file(after, doc, now)
        plan = {str(r["visitid"]): r for r in self.queue.get("rows") or [] if isinstance(r, dict)}
        # the evidence: the two list snapshots exactly as work_queue.gather loads them, and the register's own lines
        ws = a.ws or "."
        _, ag = wq._newest([os.path.join(ws, "aging_latest.json"), os.path.join(a.repo, "reports", "button", "aging_latest.json") if a.repo else None])
        _, wd = wq._newest([os.path.join(ws, "working_denials_latest.json"), os.path.join(a.repo, "reports", "button", "working_denials_latest.json") if a.repo else None])
        ag = ag or {}; wd = wd or {}
        ag_day = wq._date(ag.get("asof")); wd_day = wq._date(wd.get("asof"))
        ag_ok = bool(ag.get("rows")) and not ag.get("errors") and ag_day is not None and (self.today - ag_day).days <= 10
        ag_rows = {}      # a visit can stand twice in the ageing list: the first row whose rec is not WAIT, so that WAIT means every row of the visit waits
        for r in ag.get("rows") or []:
            if not isinstance(r, dict): continue
            k = str(r.get("visitid"))
            if k not in ag_rows or (ag_rows[k].get("rec") == "WAIT" and r.get("rec") != "WAIT"): ag_rows[k] = r
        wd_status = {str(v.get("visitid")): v.get("status") for v in wd.get("visits") or [] if isinstance(v, dict)}
        mine = {}      # visit -> [(at, place in self.lines, line)]
        for i, e in enumerate(self.lines): mine.setdefault(str(e.get("visit") or ""), []).append((str(e.get("at") or ""), i, e))
        own = {}       # visit -> this start's own proof read (below)
        def evidence(visit, at, place):
            later = [(t, i, e) for t, i, e in mine.get(visit, []) if e.get("ok") and (t, i) > (at, place)]
            later.sort(key=lambda x: x[:2])
            proof = own.get(visit)
            if proof is None:
                pr = [e for t, i, e in later if e.get("action") == "PROOF"]
                d = wq._date(pr[-1].get("at")) if pr else None
                if d and (self.today - d).days <= 7:      # a read of the last 7 days stands; an older one is read again
                    proof = {"at": pr[-1].get("at"), "insbal": pr[-1].get("insbal"), "patbal": pr[-1].get("patbal"), "charges": pr[-1].get("charges")}
            return {"today": self.today, "later": [e for t, i, e in later], "rebilled": self.rebilled.get(visit), "proof": proof,
                    "aging": {"ok": ag_ok, "day": ag_day, "row": ag_rows.get(visit)}, "denials": {"day": wd_day, "status": wd_status.get(visit)}}
        # two sets from the board, before any card is judged
        pending = {}      # card id -> the card whose ALL note of his is about to answer it (facesheets_needed.py answer --from-note)
        for rid, c in after.items():
            if all_note(c):
                for tid, _c in all_targets(after, rid, asof)[1]: pending.setdefault(tid, rid)
        written = set()   # the cards this run's own file, as it stood when this start loaded it, already handed to him or replied on
        for op in doc.get("ops") or []:
            if not isinstance(op, dict) or str(op.get("collection") or "items") != "items": continue
            st = op.get("set") if isinstance(op.get("set"), dict) else (op.get("data") if isinstance(op.get("data"), dict) else {})
            app = op.get("append") if isinstance(op.get("append"), dict) else {}
            notes = [n for src in (st.get("notes"), app.get("notes")) for n in (src if isinstance(src, list) else [src]) if isinstance(n, dict)]
            if st.get("status") == "william" or any(n.get("who") != "William" and not TWIN_NOTE.match(str(n.get("text") or ""))
                                                    and not str(n.get("text") or "").startswith((SWEEP_BACK, SWEEP_DONE)) for n in notes):
                written.add(str(op.get("id") or ""))
        # the queue's cards: per visit its ok CARD lines by rule (the newest of each), what still stands and the hand-backs that stand -
        # all taken BEFORE anything is recorded (record() changes self.acted as it writes)
        cards = {}
        for i, e in enumerate(self.lines):
            if e.get("action") == "CARD" and e.get("ok") and str(e.get("visit") or ""):
                by = cards.setdefault(str(e["visit"]), {}); t = (str(e.get("at") or ""), i)
                if e.get("rule") not in by or t > by[e.get("rule")][:2]: by[e.get("rule")] = t + (e,)
        open_all = {v: dict((self.acted.get(v) or {}).get("card") or {}) for v in cards}
        backs = wq.card_backs(self.lines)
        place_of = {(str(e.get("visit") or ""), e.get("rule"), e.get("at")): i for i, e in enumerate(self.lines) if e.get("action") == "CARD-BACK" and e.get("ok")}
        stand = {}
        for (v, rule), e in backs.items(): stand.setdefault(v, []).append((str(e.get("at") or ""), place_of.get((v, rule, e.get("at")), -1), e))
        back_notes = {(str(e.get("visit") or ""), e.get("note_at")) for e in self.lines if e.get("action") == "CARD-BACK" and e.get("ok")}
        # the op and its texts: the note and the register line hold the same sentence, so AGAIN rebuilds the op byte for byte from the line
        def sweep_note(to, sentence, now_rule):
            return (SWEEP_DONE + "%s. Press Reopen if that is wrong." % sentence) if to == "done" else \
                   (SWEEP_BACK + "%s (%s). The card comes back only if a rule needs your answer again." % (sentence, now_rule))
        def back_op(cid, to, sentence, now_rule, note_at):
            return {"op": "update", "collection": "items", "id": cid, "set": {"status": "done" if to == "done" else "claude"},
                    "append": {"notes": [{"who": "Claude", "text": sweep_note(to, sentence, now_rule), "at": note_at}]}}
        W = "" if self.live else "WOULD "
        ops, recs = [], []      # the ops for the board file; the register lines (row, dollars, sentence, extra) - written after the file
        n = collections.Counter(); kept = collections.Counter(); dollars = collections.Counter()
        def hand_back(job, verdict, parked=False):
            to, now_rule, sentence = verdict[0], verdict[1], clean_result(verdict[2])
            ops.append(back_op(job["cid"], to, sentence, now_rule, asof))
            for rule in job["rules"]:
                recs.append(({"visitid": job["visit"], "pid": job["pid"], "rule": rule}, job["amount"], sentence, {"to": to, "now": now_rule, "note_at": asof}))
            if parked: n["parked cards closed"] += 1
            else: n["back " + to] += 1; dollars[to] += job["amount"]
            self.say("%sBACK v%s pat%s %s $%.2f -> %s: %s%s" % (W, job["visit"], job["pid"], job["rule"], job["amount"], "done" if to == "done" else "Claude", sentence,
                                                            "" if to == "done" else " (%s)" % now_rule))
        cand_his, cand_parked = [], []      # the cards no list can close: the candidates of a proof read
        for visit, by in cards.items():
            if self.only and visit not in self.only: continue
            open_rules = sorted((r for r in open_all[visit] if r in by), key=str)
            if open_rules:
                rule0 = max(open_rules, key=lambda r: by[r][:2]); at0, place0, line0 = by[rule0]      # the newest open rule's CARD line
            elif stand.get(visit):
                at_b, place_b, back = max(stand[visit], key=lambda x: x[:2])                          # the newest of the visit's standing hand-backs
                line0 = max(by.values(), key=lambda x: x[:2])[2]
            else: continue
            pid = str(line0.get("pid") or "")
            if not pid:      # the queue could not read the chart (its card is denial-x-<visit>): a card that cannot be tied to a chart is never judged
                n["no chart number"] += 1; continue
            cid = "denial-%s-%s" % (pid, visit); card = after.get(cid)
            if open_rules:      # the open-card hold stands
                if not WQ_ID.match(cid) or card is None: n["no card on the read"] += 1; continue
                amount = ba.amount_of(card.get("amount"))
                if ba.turn_of(card) == "william":
                    n["on his turn"] += 1
                    p = parse_need(card.get("need"))
                    if p is None or p["visit"] != visit: kept["ask rewritten"] += 1; continue
                    if last_note(card).get("who") == "William":      # he wrote on it last - a twin note after his does not hide that
                        self.say("HIS NOTE %s: his own note is the newest - read it" % cid); kept["HIS NOTE"] += 1; continue
                    if cid in pending:
                        self.say("ALL PENDING %s: card %s carries his ALL note - run facesheets_needed.py answer --card %s --from-note first" % (cid, pending[cid], pending[cid]))
                        kept["ALL PENDING"] += 1; continue
                    if cid in written: kept["written this run"] += 1; continue
                    job = {"visit": visit, "pid": pid, "cid": cid, "rule": rule0, "at": at0, "place": place0, "rules": open_rules, "amount": amount, "row": plan.get(visit)}
                    v = sweep_verdict(rule0, at0, job["row"], planned, evidence(visit, at0, place0))
                    if v[0] != "keep": hand_back(job, v)
                    else:
                        kept[v[1]] += 1
                        if v[1] == "NO PROOF": cand_his.append(job)
                else:
                    note = last_note(card)
                    if note and note.get("who") != "William" and str(note.get("text") or "").startswith((SWEEP_BACK, SWEEP_DONE)) and (visit, note.get("at")) not in back_notes:
                        # REPAIR: the sweep moved the card and its register line was lost (the file is written first) - the line, no op
                        to = "done" if ba.turn_of(card) == "done" else "claude"; sentence = "the card was already handed back: register line repaired"
                        for rule in open_rules:
                            recs.append(({"visitid": visit, "pid": pid, "rule": rule}, amount, sentence, {"to": to, "now": "REPAIR", "note_at": note.get("at")}))
                        n["repaired"] += 1
                        self.say("%sREPAIR v%s pat%s %s $%.2f: %s" % (W, visit, pid, rule0, amount, sentence))
                    else: n["frozen behind an answered or closed card"] += 1      # also a card made AGAIN whose file has not reached the board: its new hold stands
                continue
            # no open rule, and a hand-back that stands
            if not WQ_ID.match(cid) or card is None: continue
            amount = ba.amount_of(card.get("amount")); turn = ba.turn_of(card)
            if turn == "william":
                if back.get("note_at") and any(isinstance(x, dict) and x.get("at") == back.get("note_at") and str(x.get("text") or "").startswith((SWEEP_BACK, SWEEP_DONE))
                                               for x in card.get("notes") or []):
                    n["reopened by him"] += 1      # REOPENED: he pressed Reopen, or his later word held the status back - never fought
                elif last_note(card).get("who") != "William" and back.get("now") != "REPAIR" and back.get("note_at") and cid not in written:
                    # AGAIN: the earlier file has not reached the board - the same op once more, rebuilt from the line; no new line
                    to = "done" if back.get("to") == "done" else "claude"; sentence = clean_result(back.get("result") or "")
                    ops.append(back_op(cid, to, sentence, back.get("now"), back["note_at"])); n["sent again"] += 1
                    self.say("%sAGAIN v%s pat%s %s $%.2f -> %s: %s%s" % (W, visit, pid, back.get("rule"), amount, "done" if to == "done" else "Claude", sentence,
                                                                     "" if to == "done" else " (%s)" % back.get("now")))
            elif turn == "claude" and str(last_note(card).get("text") or "").startswith(SWEEP_BACK) and visit not in plan:
                # PARKED: the sweep handed the card to Claude and the plan has no row for the visit any more - closed on proof only
                job = {"visit": visit, "pid": pid, "cid": cid, "rule": back.get("rule"), "at": at_b, "place": place_b, "rules": [back.get("rule")], "amount": amount, "row": None,
                       "parked": True}
                v = sweep_verdict(job["rule"], at_b, None, planned, evidence(visit, at_b, place_b))
                if v[0] == "done": hand_back(job, v, parked=True)
                elif v == ("keep", "NO PROOF"): cand_parked.append(job)
        # the proof reads - only with --proofs (reads only): the cards on his turn first, then the parked ones, the largest dollars first
        reads = 0
        todo = (sorted(cand_his, key=lambda j: -j["amount"]) + sorted(cand_parked, key=lambda j: -j["amount"]))[:max(0, a.max_proof)] if a.proofs else []
        for k, job in enumerate(todo):
            try:
                if k == 0: self.port.login()
                root = self.port.history(job["pid"], job["visit"])
                charges = sum(1 for c in root.iter("charge") if str(c.get("visit") or c.get("visitid") or job["visit"]) == str(job["visit"]))      # void lines count: an empty answer is not a settled visit
                v = Visit(job["pid"], job["visit"], root); insbal, patbal = v.insbal, v.patbal
            except Exception as ex:      # never the exception's text in a line - it can name a patient (the workspace-only log holds it)
                self.say("PROOF reads skipped after %d: %s" % (reads, type(ex).__name__))
                self.full_log({"visitid": job["visit"], "rule": job["rule"]}, "PROOF", "%s: %s" % (type(ex).__name__, ex)); break
            reads += 1; own[job["visit"]] = {"at": now, "insbal": insbal, "patbal": patbal, "charges": charges}
            self.say("PROOF v%s pat%s: insurance %.2f patient %.2f charges %d" % (job["visit"], job["pid"], insbal, patbal, charges))
            if self.live:
                self.record({"visitid": job["visit"], "pid": job["pid"], "rule": job["rule"]}, "PROOF", insbal, "insbal %.2f patbal %.2f charges %d" % (insbal, patbal, charges), True,
                            extra={"insbal": insbal, "patbal": patbal, "charges": charges})
            v = sweep_verdict(job["rule"], job["at"], job["row"], planned, evidence(job["visit"], job["at"], job["place"]))      # the verdict again, with the proof
            if job.get("parked"):
                if v[0] == "done": hand_back(job, v, parked=True)
                continue
            kept["NO PROOF"] -= 1
            if v[0] == "keep": kept[v[1]] += 1
            else: hand_back(job, v)
        # writing, live only: the board file FIRST, then the register lines (a crash between the two leaves cards moved without lines - the next start repairs them)
        if self.live:
            if ops:
                doc["ops"] = list(doc.get("ops") or []) + ops; board_ops.clean_file(doc)
                os.makedirs(os.path.dirname(os.path.abspath(a.board_file)), exist_ok=True)
                with open(a.board_file, "w") as fh: json.dump(doc, fh, indent=1)
            for row, amount, sentence, extra in recs: self.record(row, "CARD-BACK", amount, sentence, True, extra=extra)
        kept = collections.Counter({k: c for k, c in kept.items() if c})
        back_n = n["back claude"] + n["back done"]
        self.say("RESULT stale_cards %s %s: %d queue cards on his turn; handed back %d (%d to Claude $%s, %d closed $%s); kept %d%s; sent again %d; reopened by him %d; "
                 "repaired %d; parked cards closed %d; proof reads %d; no card on the read %d; no chart number %d; frozen behind an answered or closed card %d -> %s" % (
                     self.stamp, "LIVE" if self.live else "DRY (nothing written)", n["on his turn"], back_n, n["back claude"], format(dollars["claude"], ",.2f"),
                     n["back done"], format(dollars["done"], ",.2f"), sum(kept.values()), (" (%s)" % ", ".join("%s %d" % kv for kv in kept.most_common())) if kept else "",
                     n["sent again"], n["reopened by him"], n["repaired"], n["parked cards closed"], reads, n["no card on the read"], n["no chart number"],
                     n["frozen behind an answered or closed card"],
                     ("%s | %s" % (a.board_file if ops else "no board file", self.reg_path if (recs or reads) else "no register lines")) if self.live else "nothing written"))
        return 0


def load_items(items_dir=None, items=None):
    """The board as the run saved it: <folder>/items/<card id>.json (or the folder itself), or one file {card id: card}."""
    out = []
    if items_dir:
        d = os.path.join(items_dir, "items") if os.path.isdir(os.path.join(items_dir, "items")) else items_dir
        for p in glob.glob(os.path.join(d, "*.json")):
            o = wq._load(p, {}) or {}; x = dict(o.get("data", o)); x.setdefault("id", os.path.basename(p)[:-5]); out.append(x)
    if items:
        j = wq._load(items, {}) or {}
        out += [dict(v, id=v.get("id") or k) for k, v in j.items() if isinstance(v, dict)]
    return out


def parse(argv=None):
    ap = argparse.ArgumentParser(description="the work-queue actor - dry unless --live")
    ap.add_argument("--live", action="store_true", help="write in AdvancedMD (without it: read and print only)")
    ap.add_argument("--stamp", default=None)
    ap.add_argument("--queue", default=os.path.join("registers", "work_queue.json"))
    ap.add_argument("--registers", default="registers")
    ap.add_argument("--repo", default="/home/claude/effinger-billing-backend")
    ap.add_argument("--ws", default=".")
    ap.add_argument("--outbox", default="outbox")
    ap.add_argument("--today", default=None)
    ap.add_argument("--max", type=int, default=25, help="at most N AdvancedMD actions this run (default 25)")
    ap.add_argument("--max-cards", type=int, default=50, help="at most N cards this run")
    ap.add_argument("--max-cards-day", type=int, default=15, help="at most N new cards a day across all runs (William 11/26/2026: 15 a day, biggest first)")
    ap.add_argument("--max-cascade", type=int, default=10, help="charts listed for the RULE C cascade this run (each costs look-ups)")
    ap.add_argument("--treasury", default="", help="the Treasury ledger (deposits_ledger.csv) and/or availity_remit_recon_*.csv, comma separated")
    ap.add_argument("--board-file", default=None, help="this run's board_updates_<stamp>.json (live only)")
    ap.add_argument("--items-dir", default=None); ap.add_argument("--items", default=None); ap.add_argument("--asof", default=None)
    ap.add_argument("--reroute", action="append", default=[], help="<visit>=<order> (repeat it per visit) - the RULE C cascade's answer for a CASCADE row")
    ap.add_argument("--no-plan", default="", help="<visit>[,...] - the RULE C cascade found no live plan: William's card")
    ap.add_argument("--only", default="")
    ap.add_argument("--stale-cards", action="store_true", help="the evening hand-back of the queue's stale cards - no action on the plan")
    ap.add_argument("--proofs", action="store_true", help="read in AdvancedMD the visits whose cards cannot be closed without proof - reads only")
    ap.add_argument("--max-proof", type=int, default=40)
    a = ap.parse_args(argv)
    if a.repo and not os.path.isdir(a.repo): a.repo = None
    return a


if __name__ == "__main__":
    _a = parse(); _actor = Actor(_a)
    sys.exit(_actor.stale_cards() if _a.stale_cards else _actor.run())
