# PLAIN ENGLISH (facesheets_needed - the ONE source of the evening 'current face sheets needed' email and of the board cards behind it, 11/25/2026)
# Decides: nothing in AMD. William 11/25/2026: "insurance refresh boards are showing zero but the facesheets email is showing a
#   bunch that are needed ... they should be synced together and showing the same thing". What had happened: the email was
#   written each night from the previous night's list and a stale copy of the board, the board never received the run files, and
#   a reply that still needed something from him was posted as a note without handing the card back. From 11/25 on:
#     build    - takes the board as this run read it and the run's own board_updates file, works out what the board WILL show
#                once it applies the file (board_apply.py - the board page's own rules), and writes the email from exactly the
#                cards that will be on William's turn: face sheets / cards / numbers first, then decisions. The email's count
#                and dollars are the board's "Your turn" tile. It also lists what the run still has to settle before it sends:
#                answers of his that nobody replied to, charts the feed sweep says cannot be claimed that have no card on his
#                turn, and asks whose chart has nothing waiting any more (already billed - the 11/19 case, twelve of eighteen).
#     handback - writes the op that hands a card back to William: status 'william', the need rewritten, and the reply note, in
#                ONE op. A note alone leaves the card on Claude's turn where he never sees it.
#   The list is never typed from memory, from last night's email, or from a digest.
#   12/10/2026 (William 12/9/2026: "the insurance refresh email has to many numbers in it ... at least ten of them are the same
#   problem for the same patient that just need a batch fix to paste back to you"):
#     ITEMS  - the email numbers ITEMS, not cards. One item = the cards on his turn of one chart (or of one named cluster, or of
#              one patient under two charts: the same patient field and birth-date field) that carry the same problem - the work
#              queue's heading, payer, denial codes and ask; any other card by its first sentence. An appeal, a corrected claim's
#              number, an unfinished re-date and an insurance look-up are always one item per card - and so is a card the
#              queue made without a chart number (denial-x-<visit>): nothing ties it to a patient. The first line still gives
#              the tile's cards and dollars. A number stays with its item from evening to evening and is never used again
#              (numbers start at 201, above every number of the old lists).
#     groups - prints the items of a board read with their numbers and card ids (for the chat's multiple-choice questions).
#     answer - ONE answer for a whole item: his words go on every card of the item as HIS note - stamped with the time the board
#              was read, never the clock (a later time would hold back every later change to the card in the same file) - and
#              the cards go to Claude; never a note of Claude's. By item number (the cards the email listed that have not
#              changed since), by card (the card's item as it stands), or from his own note that begins with the word ALL on
#              one card of the item (his NEWEST note there; a reply after it does not cancel it, a later note of his does).
#              A card it does not answer is named with the reason. A run file the board has not loaded yet is named with
#              --waiting, so a card made the same evening can be answered.
#     Who spoke last on a card is read without the twin notes (last_note): a card added on the same chart puts one on every
#     other card of the chart, and it answers nothing. build keeps a batch answer and an ALL note under CHECK unanswered
#     until a note of Claude's follows.
# Rules it uses: the board page's apply rules (board_apply.py); board files pass through board_ops.clean_file; no name, birth
#   date or member number in the register it writes (chart numbers, kinds, dollars, item numbers, a short problem key and
#   the work queue's own card ids - digits only) - the email text and the board file hold patient data and stay in the
#   workspace / Drive / Gmail.
#   THE BOARD READ MUST BE THE WHOLE BOARD (11/25/2026, four defects an audit found before the first evening run used this helper):
#     - the tool that saves a board read writes <folder>/items/<card id>.json; --items-dir takes that folder OR its items/ folder;
#     - a read that found NO card writes no email text at all and ends "BOARD NOT READ" (exit 4) - 'none needed today' is only
#       ever said about a board that was read;
#     - the one-file form (--items) is {card id: card}; a card without an id is refused, never dropped (most cards carry no id
#       field of their own);
#     - a read far shorter than the run before it (a page of 100 out of 561) is named as CHECK short read - not to be sent.
#   The register is registers/board_turn_<stamp>.json (its first name, facesheets_needed_<stamp>.json, was one the privacy gate
#   deletes before every commit - Drive-only by name - so it never reached the repository).
# Never touches: AMD, the board, Drive, Gmail. The run uploads the file and sends the email text it wrote.
# Usage:
#   python3 facesheets_needed.py build --items-dir <the folder the board was saved to> | --items <items.json = {card id: card}> --file <board_updates_<stamp>.json>
#        --stamp <run stamp> [--asof <iso time the board was read>] [--sweep <feed_order_sweep_*.json>]
#        [--outstanding <outstanding_latest.json>] [--out-dir outbox] [--register-dir registers] [--repo <clone>] [--when "7:39 PM ET 11/25"]
#   python3 facesheets_needed.py handback --file <board_updates_<stamp>.json> --card <card id> --need "<what is needed now>"
#        --note "<the reply, in Claude's voice>" [--why "..."] [--amount 421] [--ask facesheet|decision] [--source "<run name>"]
#   python3 facesheets_needed.py groups --items-dir <board read> | --items <items.json> [--file <board file>] [--waiting <file>]... [--register-dir registers] [--repo <clone>] [--under <dollars>]
#   python3 facesheets_needed.py answer (--item <n>[,<n>...] [--run <stamp>] | --card <id>) (--text "<his words>" | --text-file <file> | --from-note)
#        --items-dir <board read> | --items <items.json> --file <board_updates_<stamp>.json> --asof <iso time of that board read>
#        [--waiting <file>]... [--register-dir registers] [--repo <clone>] [--charts-ok] [--source <text>] [--dry]
# ---
import argparse, collections, datetime, glob, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import board_apply as ba
try:
    import board_ops
except Exception:                                        # the gate is optional for a dry look; a run always has it
    board_ops = None

FACESHEETS_NEEDED_VERSION = "2026-12-10.1"
SUBJECT = "current face sheets needed"
# what makes an ask a face sheet / card / number ask (the first sentence of the card's need); everything else is a decision
ASK_FACESHEET = re.compile(r"face ?sheet|\bcard\b|member (id|number|#)|medicare number|\bmbi\b|authori[sz]ation|\bauth\b|"
                           r"does not match medicare|number needed|\bid needed", re.I)
ASK_DECISION = re.compile(r"^\s*(your call|confirm or void|add the carrier|which plan|two visits past)", re.I)
# 12/10/2026 - one numbered ITEM per patient and problem (the PLAIN ENGLISH header above says what an item is)
START_ITEM = 201
JOIN_NAME_WITHOUT_DOB = True     # the named cluster: the same patient field joins cards of different charts even with no birth date (question 1)
WQ_ID = re.compile(r"^denial-(\d+)-(\d+)$")     # the work queue's own card id: chart and visit, digits only
NO_CHART_ID = re.compile(r"^denial-x-(\d+)$")   # the queue's card for a visit whose chart number it could not read (work_queue_act.Actor.card: pid or "x")
STAND_IN = re.compile(r"^CHART(?: \d+)?$")      # work_queue_act.write_board_file's patient text when no name could be read - not a name, it joins nothing
NEED_RE = re.compile(r"^(?P<head>[A-Z][A-Z0-9 '/-]*?) \(\$(?P<amt>[\d.]+), v(?P<visit>\d+), DOS (?P<dos>[^,]+), (?P<cpts>[^,]+), "
                     r"(?P<payer>[^,)]+)(?:, (?P<codes>[^)]*))?\): (?P<ask>.*)$", re.S)     # work_queue_act.Actor.card(): head line + ": " + ask
_NUM = re.compile(r"(?<![A-Za-z0-9])\d+(?:[./-]\d+)*(?![A-Za-z0-9])")     # a number standing alone - never the digits of HUM01
SOLO_HEADS = ("APPEAL", "APPEAL FOLLOW-UP", "CORRECTED CLAIM", "RE-DATE NOT FINISHED", "PLAN IN FORCE", "INSURANCE LOOK-UP")
SWEEP_BACK = "Work queue: no longer waiting on you - "     # the two openings of the stale-card sweep's notes (work_queue_act.py imports them)
SWEEP_DONE = "Work queue: closed - "
TWIN_NOTE = re.compile(r"^Twin cards? ")     # board_ops.plan_new_row: a note on every other card of a chart when a card is added - it answers nothing
BATCH_TAG = re.compile(r"  \[(?:his answer to item |his one answer for the |copied from his ALL note of )[^\]]*\]$")   # the end of a note `answer` wrote for him
ONE_ANSWER = ("ONE ANSWER PER ITEM: a number above is one patient (or one named cluster) and one problem, however many cards it holds. Paste the number and your "
              "answer in the Claude chat (for example: 203 write off), or on the board open any ONE card of the item, begin your note with the word ALL "
              "(ALL write off) and press Post -> Claude - the next run puts your answer on every card of the item. A number stays with its item from one "
              "evening to the next.")
ALL_RE = re.compile(r"^\s*all\b[\s:,.\-]*(?=\S)", re.I)                    # his note BEGINS WITH THE WORD ALL
ALL_NOT = re.compile(r"^\s*all\s+(set|good|done|fine|ok|okay|clear|right|i|we|that)\b", re.I)      # "All set, thanks" is not a batch answer
CHOICES = {"DENIAL": "write off / appeal / correct and send (say what to change) / leave for now",
           "ASK THE PAYER": "payer says paid (check, date) / payer says denied (reason) / write off / leave for now",
           "ASK THE SECONDARY": "payer says paid (check, date) / payer says denied (reason) / write off / leave for now",
           "AUTHORIZATION": "I will paste the authorization / write off / leave for now",
           "CREDENTIALING": "fix the enrollment / write off / leave for now", "PAST 12 MONTHS": "send once / write off",
           "RECORDS": "records sent / write off", "PLACE OF SERVICE": "yes, correct to 31 and send / no / leave for now",
           "WHICH SECONDARY": "name the plan / leave for now", "APPEAL": "sent / not sending - write off"}
CHOICES_OTHER = "write off / leave for now"
WAITING_HINT = "if a run's board file has not been loaded by the board yet, name it with --waiting <file> and run this again"


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def money(n):
    n = float(n or 0)
    return ("$%s" % format(int(round(n)), ",")) if abs(n - round(n)) < 0.005 else ("$%s" % format(round(n, 2), ",.2f"))


def headline(need):
    """The one thing needed now - the board's own rule: the need's first sentence, its 'WILLIAM:' style prefix dropped."""
    s = re.sub(r"^\s*(?:WILLIAM(?: FLAG)?|CLAUDE|DONE[^:]{0,40}|RESOLVED[^:]{0,40}|CLOSED[^:]{0,40}|Rebilled[^:]{0,40})\s*:\s*", "",
               str(need or ""), flags=re.I).strip()
    if not s:
        return ""
    m = re.match(r"^([\s\S]{15,230}?[.!?])(?=\s|$)", s)
    h = m.group(1) if m else s
    if len(h) > 230:
        cut = h.rfind(" ", 0, 215)
        h = h[: cut if cut > 80 else 215] + "…"
    return h


def kind_of(row):
    k = str(row.get("ask") or "").lower()
    if k in ("facesheet", "decision"):
        return k
    h = headline(row.get("need"))
    if ASK_DECISION.search(h):
        return "decision"
    return "facesheet" if ASK_FACESHEET.search(h) else "decision"


def charts_of(row):
    return [n for n in re.findall(r"\d+", str(row.get("amdid") or "")) if 4 <= len(n) <= 9]


# ---- 12/10/2026: the items (one patient, one problem), their numbers and their lines
def stamp_key(text):
    """The order of run stamps whichever way they are spelled (20261203T0040Z, 2026-12-05T0039Z): by their digits."""
    return (re.sub(r"\D", "", str(text or "")), str(text or ""))

def norm_ask(s):
    return re.sub(r"\s+", " ", _NUM.sub("#", str(s or "").lower())).strip()

def parse_need(need):                                                       # tested
    """The work queue's own card text -> its parts; any other text -> None."""
    m = NEED_RE.match(str(need or "").strip())
    if not m: return None
    d = m.groupdict()
    try: amt = float(d["amt"])
    except ValueError: return None
    return {"head": d["head"], "amount": amt, "visit": d["visit"], "dos": d["dos"].strip(), "cpts": [c for c in d["cpts"].split() if c != "-"],
            "payer": d["payer"].strip(), "codes": [c.strip() for c in (d["codes"] or "").split(",") if c.strip()], "ask": d["ask"].strip()}

def problem_of(rid, row):                                                   # tested
    """What makes two cards one problem. 'pk' (a letter and 7 hex digits - it can never read as a number) only for the queue's own cards."""
    k = kind_of(row); p = parse_need(row.get("need")); m = WQ_ID.match(str(rid))
    if p and m and p["visit"] == m.group(2):
        label = "|".join([k, p["head"], p["payer"].upper(), ",".join(sorted(set(p["codes"]))), norm_ask(p["ask"])])
        return {"kind": k, "wq": True, "p": p, "pk": "k" + hashlib.sha1(label.encode("utf-8")).hexdigest()[:7], "key": ("q", label), "solo": p["head"] in SOLO_HEADS}
    text = re.sub(r"\s+", " ", re.sub(r"\$[\d,]+(?:\.\d+)?", "$#", headline(row.get("need")).lower())).strip()
    return {"kind": k, "wq": False, "p": None, "pk": None, "key": ("t", k, text), "solo": not text or bool(NO_CHART_ID.match(str(rid)))}

def who_tokens(row):                                                        # tested
    t = {"c:" + c for c in charts_of(row)}
    name = re.sub(r"\s+", " ", str(row.get("patient") or "")).strip().upper(); dob = re.sub(r"\s+", "", str(row.get("dob") or ""))
    if name and not STAND_IN.match(name) and (dob or JOIN_NAME_WITHOUT_DOB): t.add("n:%s|%s" % (name, dob))
    return t

def group_cards(mine):                                                      # tested
    """mine = [(card id, card)] in the order they are listed -> [{'prob', 'cards': [(id, card)]}]; a group stands where its first card stands."""
    probs = [problem_of(rid, r) for rid, r in mine]; parent = list(range(len(mine)))
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    seen = {}
    for i, (rid, r) in enumerate(mine):
        if probs[i]["solo"]: continue
        for tok in who_tokens(r):
            j = seen.setdefault((probs[i]["key"], tok), i)
            if j != i: parent[find(i)] = find(j)
    groups, at = [], {}
    for i, (rid, r) in enumerate(mine):
        root = find(i)
        if root not in at: at[root] = len(groups); groups.append({"prob": probs[i], "cards": []})
        groups[at[root]]["cards"].append((rid, r))
    return groups

def row_key(rid, row, prob):                                                # tested
    """What an item number sticks to - no name in it. A queue card: its id, kind and problem key (no key for the queue's card without a
    chart number). Any other card: charts, kind, dollars (None when it has no chart number - such a card gets a new number every evening)."""
    if prob["wq"] or NO_CHART_ID.match(str(rid)): return "%s|%s|%s" % (rid, prob["kind"], prob["pk"] or "-")
    cs = charts_of(row)
    return "%s|%s|%.2f" % (",".join(cs), prob["kind"], ba.amount_of(row.get("amount"))) if cs else None

def last_note(row):                                                         # tested
    """The newest note that says something to someone - twin notes skipped; of two notes with one time, the later in the list. {} when none.
    'Who spoke last' is read through this wherever a batch answer, an ALL note or the stale-card sweep is concerned: a card added on the
    same chart puts a clock-stamped twin note on every other card of the chart, and board_apply.last_other_at takes it for a reply."""
    best, bt = {}, -1
    for n in (row or {}).get("notes") or []:
        if isinstance(n, dict) and not TWIN_NOTE.match(str(n.get("text") or "")) and ba.tms(n.get("at")) >= bt: best, bt = n, ba.tms(n.get("at"))
    return best

def reg_dirs(register_dir, repo=None):
    """The folders the board_turn registers are read from: the run's own and - when the clone is named - the repository's. Never guessed from
    this file's own place: a self-test starts the helper from the repository and must not read its real registers."""
    dirs = [register_dir]
    more = os.path.join(repo, "practices", "ehpa", "registers") if repo else ""
    if more and os.path.isdir(more): dirs.append(more)
    return dirs

def read_registers(dirs):
    """Every board_turn_<stamp>.json of the folders (one folder or a list), oldest first by its stamp's digits. A file NAME found in two
    folders is read once (the first folder wins); a folder that is not there and a file that cannot be read are skipped."""
    out, seen = [], set()
    for d in ([dirs] if isinstance(dirs, str) or dirs is None else list(dirs)):
        for p in sorted(glob.glob(os.path.join(d or "", "board_turn_*.json"))):
            if os.path.basename(p) in seen: continue
            try: reg = json.load(open(p))
            except Exception: continue
            if isinstance(reg, dict): seen.add(os.path.basename(p)); out.append(reg)
    out.sort(key=lambda reg: stamp_key(reg.get("stamp")))
    return out

def _is_item(v):
    return isinstance(v, int) and not isinstance(v, bool)

def prev_items(dirs, stamp):
    """What the earlier e-mails numbered -> {'next_item': the next free number, 'keys': {row key: ([item, ...], that register's 'at')},
    'registers': how many were read, 'with_items': how many of them carry item numbers}. A register of this run's own stamp is not read; a
    newer register replaces an older one's entry for a key. The first number ever given stands above every number of the OLD lists (the
    registers without item numbers, whose lines ran 1..n): 201 while none of them listed more than 199 cards - so a number out of an old
    e-mail can never resolve - and because only the old registers count it never moves once the grouped e-mail has started."""
    regs = [g for g in read_registers(dirs) if stamp is None or str(g.get("stamp") or "") != str(stamp)]
    keys, top, old_most, with_items = {}, 0, 0, 0
    for reg in regs:
        rows = [x for x in reg["rows"] if isinstance(x, dict)] if isinstance(reg.get("rows"), list) else []
        numbered = [x for x in rows if _is_item(x.get("item"))]
        if _is_item(reg.get("next_item")): top = max(top, reg["next_item"])
        if not numbered:
            old_most = max(old_most, reg["your_turn"] if _is_item(reg.get("your_turn")) else 0); continue
        with_items += 1; own = {}
        for x in numbered:
            top = max(top, x["item"] + 1)
            charts = [str(c) for c in (x.get("charts") or [])] if isinstance(x.get("charts"), list) else []
            if x.get("wq"): key = "%s|%s|%s" % (x["wq"], x.get("kind"), x.get("pk") or "-")
            elif charts: key = "%s|%s|%.2f" % (",".join(charts), x.get("kind"), ba.amount_of(x.get("amount")))
            else: continue
            own.setdefault(key, set()).add(x["item"])
        for key, items in own.items(): keys[key] = (sorted(items), str(reg.get("at") or ""))
    first = max(START_ITEM, 100 * (old_most // 100 + 1) + 1)
    return {"next_item": max(first, top), "keys": keys, "registers": len(regs), "with_items": with_items}

def assign_items(groups, prev, new_numbers=True):
    """Gives every group (in the order they are printed) its 'item' number and returns the next free one. A group keeps the smallest number
    an earlier e-mail gave one of its cards - the largest group chooses first, so of a split item the larger part keeps the number and a
    merged item keeps the smaller one (the other retires). A card whose key holds no problem key (a hand-written card, the queue's card
    without a chart number) counts only when its ask and status have not changed since that e-mail. new_numbers False: a group no e-mail
    numbered stays None."""
    nxt = prev["next_item"]; taken = set()
    for g in groups: g["item"] = None
    for g in sorted(groups, key=lambda g: (-sum(ba.amount_of(r.get("amount")) for _, r in g["cards"]), str(g["cards"][0][0]))):
        cand = set()
        for rid, r in g["cards"]:
            hit = prev["keys"].get(row_key(rid, r, g["prob"]) or "")
            if hit and (g["prob"]["wq"] or ba.tms(ba.row_state_at(r)) <= ba.tms(hit[1])): cand.update(hit[0])
        cand -= taken
        if cand: g["item"] = min(cand); taken.add(g["item"])
    for g in groups:
        if g["item"] is None and new_numbers: g["item"] = nxt; nxt += 1
    return nxt

def card_line(rid, r):
    """One card's line of the e-mail - the line it has had since 11/25/2026."""
    amt = ba.amount_of(r.get("amount"))
    bits = [str(r.get("patient") or rid)]
    if r.get("dob"):
        bits.append("DOB " + str(r.get("dob")))
    if charts_of(r):
        bits.append("chart " + ", ".join(charts_of(r)))
    fac = str(r.get("facility") or r.get("lastfac") or "").strip()
    if fac:
        bits.append(fac)
    bits.append(headline(r.get("need")) or "(nothing written on the card)")
    if amt > 0:
        bits.append(money(amt))
    return " - ".join(bits)

def item_line(g):
    cards = g["cards"]; lead_id, lead = cards[0]
    if len(cards) == 1: return card_line(lead_id, lead)
    total = sum(ba.amount_of(r.get("amount")) for _, r in cards)
    charts = sorted({c for _, r in cards for c in charts_of(r)}, key=lambda c: (len(c), c))
    bits = [str(lead.get("patient") or lead_id)]
    if lead.get("dob"): bits.append("DOB " + str(lead.get("dob")))
    if charts: bits.append("chart " + ", ".join(charts))
    fac = str(lead.get("facility") or lead.get("lastfac") or "").strip()
    if fac: bits.append(fac)
    if g["prob"]["wq"]:
        ps = [parse_need(r.get("need")) for _, r in cards]; p = g["prob"]["p"]
        codes = sorted({c for x in ps for c in x["codes"]}); cpts = sorted({c for x in ps for c in x["cpts"]})
        dates = sorted({x["dos"] for x in ps if re.match(r"^\d{4}-\d\d-\d\d$", x["dos"])})
        when = ", ".join(dates) if 0 < len(dates) <= 4 else ("%s to %s" % (dates[0], dates[-1]) if dates else "?")
        bits.append("%s (%s%s)" % (p["head"], p["payer"], (", " + ",".join(codes)) if codes else ""))
        bits.append("%d visits%s, DOS %s%s" % (len(cards), (" on %d charts" % len(charts)) if len(charts) > 1 else "", when, (", " + " ".join(cpts)) if cpts else ""))
        bits.append(headline(p["ask"]) or p["ask"])
    else:
        bits.append(headline(lead.get("need")) or "(nothing written on the card)")
        bits.append("%d cards" % len(cards))
    if total > 0: bits.append(money(total))
    return " - ".join(bits)

def item_facts(cards, prob):
    """What may be kept or printed about an item without a name: kind, cards, dollars, charts and - for the queue's own cards - the problem
    key, heading, payer, denial codes and the first and last date of service."""
    f = {"kind": prob["kind"], "cards": len(cards), "dollars": round(sum(ba.amount_of(r.get("amount")) for _, r in cards), 2),
         "charts": sorted({c for _, r in cards for c in charts_of(r)}, key=lambda c: (len(c), c))}
    if prob["wq"]:
        ps = [x for x in (parse_need(r.get("need")) for _, r in cards) if x]
        dates = sorted({x["dos"] for x in ps if re.match(r"^\d{4}-\d\d-\d\d$", x["dos"])})
        f.update({"pk": prob["pk"], "head": prob["p"]["head"], "payer": prob["p"]["payer"], "codes": sorted({c for x in ps for c in x["codes"]}),
                  "dos": [dates[0], dates[-1]] if dates else []})
    return f

def build_items(mine, before, prev, new_numbers=True):
    """mine = the cards on his turn in the order they are listed -> (the items in the order they are printed, the next free number, bad).
    Every card must stand in exactly one item: when the grouping does not hold that (bad is then not empty) the e-mail lists one item per
    card - a grouping fault must never drop or double a card."""
    bad = []
    try:
        groups = group_cards(mine)
        found = sorted(str(rid) for g in groups for rid, _ in g["cards"])
    except Exception:
        groups, found = None, []
    if groups is None or found != sorted(str(rid) for rid, _ in mine):
        bad = [{"cards": len(mine), "in_items": len(found)}]
        groups = [{"prob": {"kind": kind_of(r), "wq": False, "p": None, "pk": None, "key": None, "solo": True}, "cards": [(rid, r)]} for rid, r in mine]
    for g in groups:
        g["kind"] = g["prob"]["kind"]
        g["amount"] = sum(ba.amount_of(r.get("amount")) for _, r in g["cards"])
        g["new"] = [rid for rid, _ in g["cards"] if before.get(rid) is None or ba.turn_of(before[rid]) != "william"]
    ordered = [g for g in groups if g["kind"] == "facesheet"] + [g for g in groups if g["kind"] != "facesheet"]
    return ordered, assign_items(ordered, prev, new_numbers), bad


# ---- 12/10/2026: one answer for a whole item - his ALL note, and what `groups` and `answer` read
def all_note(row):                                                          # tested
    """William's NEWEST note on the card, when it begins with the word ALL ('ALL write off') - else None. A reply of Claude's after it does
    not cancel it; a later note of his own does. A note `answer` wrote for him is never one (his chat words may begin with 'all')."""
    best, bt = None, -1
    for n in (row or {}).get("notes") or []:
        if isinstance(n, dict) and n.get("who") == "William" and ba.tms(n.get("at")) >= bt: best, bt = n, ba.tms(n.get("at"))
    t = str((best or {}).get("text") or "")
    return best if best and bt > 0 and ALL_RE.match(t) and not ALL_NOT.match(t) and not BATCH_TAG.search(t) else None

def reply_after(row, asof):
    """True when a note that is neither William's nor a twin note is stamped at or after the board read: a note written for him at `asof`
    would not be the last word on the card, and no run would take the card for answered."""
    return any(isinstance(n, dict) and n.get("who") != "William" and not TWIN_NOTE.match(str(n.get("text") or "")) and ba.tms(n.get("at")) >= ba.tms(asof)
               for n in (row or {}).get("notes") or [])

def all_targets(rows, anchor_id, asof):
    """What ONE ALL note covers. rows = the board as it will be ({card id: card}). -> (the note or None, [(id, card)] to answer, [(id, reason)] named).
    The cards: the others of the anchor's item that are on William's turn - grouped as the e-mail groups them - and that he can have meant:
    made before his note, not changed and not written on by him since, and with no reply at or after this board read."""
    a = rows.get(anchor_id); n = all_note(a)
    if not n: return None, [], []
    t0 = ba.tms(n.get("at"))
    cards = [(anchor_id, a)] + [(rid, r) for rid, r in rows.items() if rid != anchor_id and ba.turn_of(r) == "william"]
    cards.sort(key=lambda x: (str(x[1].get("patient") or "").upper(), -ba.amount_of(x[1].get("amount"))))       # build()'s order
    grp = next(g for g in group_cards(cards) if any(rid == anchor_id for rid, _ in g["cards"]))
    answer, named = [], []
    for rid, r in grp["cards"]:
        if rid == anchor_id: continue
        why = "AFTER HIS NOTE" if (ba.tms(r.get("created")) > t0 or ba.tms(ba.row_state_at(r)) > t0) else ("REPLY AT OR AFTER THE READ" if reply_after(r, asof) else None)
        if why: named.append((rid, why))
        else: answer.append((rid, r))
    return n, answer, named

class NoAnswer(Exception):
    """`groups` / `answer` cannot go on: nothing is written (exit 5). lines = what is printed before the reason."""
    def __init__(self, why, lines=()):
        Exception.__init__(self, why); self.lines = list(lines)

def his_turn(rows):
    """The cards on William's turn in the order build lists them: A-Z by the patient field, the largest first."""
    mine = [(rid, r) for rid, r in rows.items() if ba.turn_of(r) == "william"]
    mine.sort(key=lambda x: (str(x[1].get("patient") or "").upper(), -ba.amount_of(x[1].get("amount"))))
    return mine

def queue_card(rid, row):
    """True for the two cards whose register row carries the card id itself (`wq`): the queue's own card and its card without a chart number."""
    return bool(problem_of(rid, row)["wq"] or NO_CHART_ID.match(str(rid)))

def why_not(card, asof):
    """Why a card on his turn cannot take a note written for William at the board read - None when it can. A reply at or after the read:
    his note, stamped with the read, would not be the last word and no run would take the card for answered. His own note the last word
    (twin notes aside): he wrote on that card himself and nobody replied - read what he wrote there first."""
    if reply_after(card, asof): return "REPLY AT OR AFTER THE READ"
    return "HIS NOTE" if last_note(card).get("who") == "William" else None

def apply_waiting(rows, paths, body=None, now=None):
    """Brings a board read (rows, changed in place) to what the board WILL show: the board files of earlier runs it has not loaded yet
    (--waiting), oldest first by the moment each speaks for, and then this file - the order the board page itself uses. A file the board
    has already loaded changes nothing when it is applied again. Nothing is written to any of them."""
    now = now or now_iso(); bodies = []
    for p in paths or []:
        try: w = json.load(open(p))
        except Exception as e: raise NoAnswer("the waiting file %s cannot be read (%s)" % (p, str(e)[:80]))
        if not isinstance(w, dict): raise NoAnswer("the waiting file %s is not a board file" % p)
        bodies.append(w)
    for w in sorted(bodies, key=lambda w: ba.tms(ba.file_time(w))): ba.apply_file(rows, w, now)
    if body is not None: ba.apply_file(rows, body, now)
    return rows

def find_item(dirs, n, run=None):
    """The e-mail an item number is read from -> (its register, the rows of n in it): with `run` the register of that stamp, else the newest
    by its stamp that holds n. Raises NoAnswer when no register holds n, and - without `run` - when the registers that hold n do not agree
    on what it is. They agree while they hang together: each carries the problem key of another (or none, as that one does) and shares a
    queue card id or a chart number with it. The problem key holds no patient - two builds at once can give one number to the same
    problem of two patients, and he may have read either e-mail."""
    holders = []
    for reg in read_registers(dirs):
        rows = [x for x in reg["rows"] if isinstance(x, dict) and _is_item(x.get("item")) and x["item"] == n] if isinstance(reg.get("rows"), list) else []
        if rows and (run is None or str(reg.get("stamp") or "") == str(run)):
            entry = next((i for i in reg["items"] if isinstance(i, dict) and i.get("item") == n), {}) if isinstance(reg.get("items"), list) else {}
            holders.append({"reg": reg, "rows": rows, "pk": entry.get("pk") or next((x["pk"] for x in rows if x.get("pk")), None),
                            "wq": {str(x["wq"]) for x in rows if x.get("wq")}, "charts": {str(c) for x in rows if isinstance(x.get("charts"), list) for c in x["charts"]}})
    if not holders:
        raise NoAnswer("item %d is not a number of a grouped e-mail - say the patient, the chart or the card" % n)
    if run is None:
        linked, grew = {len(holders) - 1}, True                # from the newest e-mail outwards
        while grew:
            grew = False
            for i, h in enumerate(holders):
                if i not in linked and any(h["pk"] == holders[j]["pk"] and (h["wq"] & holders[j]["wq"] or h["charts"] & holders[j]["charts"]) for j in linked):
                    linked.add(i); grew = True
        apart = [h for i, h in enumerate(holders) if i not in linked]
        if apart:
            raise NoAnswer("item %d stood for two different things (runs %s, %s) - say which e-mail (--run) or the card"
                           % (n, apart[-1]["reg"].get("stamp"), holders[-1]["reg"].get("stamp")))
    return holders[-1]["reg"], holders[-1]["rows"]

def problem_text(f):
    """An item's problem as it is printed where no name may stand: the queue's heading, payer and denial codes ('' for any other card)."""
    return " ".join([str(f["head"]), str(f.get("payer") or "")] + ([",".join(str(c) for c in f["codes"])] if f.get("codes") else [])).strip() if f.get("head") else ""

def facts_line(f):
    """An item's facts (item_facts, or an entry of a register's `items`) as one line: kind - problem - charts - cards, dollars."""
    n = f.get("cards") or 0
    return " - ".join([str(f.get("kind") or "?")] + ([problem_text(f)] if problem_text(f) else [])
                      + ["chart " + (", ".join(str(c) for c in f.get("charts") or []) or "-"), "%d card%s, %s" % (n, "" if n == 1 else "s", money(f.get("dollars")))])

def plan_item(n, run, dirs, after, asof, mine, now_groups, done):
    """What `answer --item n` does about ONE number -> {'head', 'stamp', 'answer': [(id, card)], 'named': [(id, reason)], 'off': [text],
    'new': [(id, card)]}. The cards are those the e-mail listed under n: a queue card is found by its id and must still carry the e-mail's
    problem key; any other card by its charts, kind and dollars among the cards on his turn that are not the queue's - and never when
    another item of that e-mail lists a card with the same three (a twin: it cannot be told which of the two is still there).
    mine / now_groups = the cards on his turn now and their items; done = the cards an earlier number of this command answered.
    Raises NoAnswer when the number cannot be read at all."""
    reg, rows_n = find_item(dirs, n, run)
    stamp, at = str(reg.get("stamp") or ""), ba.tms(reg.get("at"))
    if ba.tms(asof) < at:
        raise NoAnswer("item %d: this board read (%s) is older than the e-mail of run %s (built %s) - read the board again and answer from that read"
                       % (n, asof, stamp, reg.get("at")))
    live = {rid: c for rid, c in mine if rid not in done}
    p = {"stamp": stamp, "answer": [], "named": [], "off": [], "new": []}
    known, seeds = set(), set()                                # the cards this number accounts for; those on his turn that still are the e-mail's problem

    def judge(rid, c, same=True):                              # CHANGED: another problem than the e-mail's, or its ask / status changed or he wrote on it since
        why = why_not(c, asof) or (None if same and ba.tms(ba.row_state_at(c)) <= at else "CHANGED")
        (p["named"].append((rid, why)) if why else p["answer"].append((rid, c)))

    def key(charts, kind, amount):
        return (tuple(str(c) for c in (charts if isinstance(charts, list) else [])), str(kind), round(ba.amount_of(amount), 2))
    for x in rows_n:
        if not x.get("wq"): continue
        rid = str(x["wq"]); known.add(rid)
        if rid not in after: p["named"].append((rid, "NOT IN THIS READ"))
        elif rid not in live: p["off"].append(rid)
        else:
            same = problem_of(rid, live[rid])["pk"] == (x.get("pk") or None)
            if same: seeds.add(rid)
            judge(rid, live[rid], same)
    want = collections.Counter(key(x.get("charts"), x.get("kind"), x.get("amount")) for x in rows_n if not x.get("wq"))
    twins = {key(x.get("charts"), x.get("kind"), x.get("amount")) for x in reg["rows"] if isinstance(x, dict) and not x.get("wq") and x.get("item") != n}
    for k, rows_k in want.items():
        fit = [(rid, c) for rid, c in mine if rid in live and not queue_card(rid, c) and key(charts_of(c), kind_of(c), c.get("amount")) == k]
        known.update(rid for rid, _ in fit)
        if len(fit) > rows_k or (fit and k in twins):
            p["named"] += [(rid, "AMBIGUOUS") for rid, _ in fit]; continue
        p["off"] += ["a card written by hand (chart %s, %s, %s)" % (", ".join(k[0]) or "-", k[1], money(k[2]))] * (rows_k - len(fit))
        for rid, c in fit:
            seeds.add(rid); judge(rid, c)
    p["new"] = [(rid, c) for g in now_groups if any(rid in seeds for rid, _ in g["cards"]) for rid, c in g["cards"] if rid not in known and rid in live]
    entry = next((i for i in reg["items"] if isinstance(i, dict) and i.get("item") == n), None) if isinstance(reg.get("items"), list) else None
    facts = entry or {"kind": rows_n[0].get("kind"), "cards": len(rows_n), "dollars": round(sum(ba.amount_of(x.get("amount")) for x in rows_n), 2),
                      "charts": sorted({c for x in rows_n for c in key(x.get("charts"), "", 0)[0]}, key=lambda c: (len(c), c))}
    p["head"] = "ITEM %d (e-mail of run %s): %s" % (n, stamp, facts_line(facts))
    return p


class BoardNotRead(Exception):
    """The board as handed over cannot stand for the board: nothing in it, or a card nobody can name."""


def load_items(items_dir=None, items_file=None):
    """The board as this run read it -> {card id: card}. Raises BoardNotRead rather than return a board with cards missing."""
    rows = {}
    if items_dir:
        d = items_dir
        # 11/25/2026: a saved board read is <the folder the run named>/items/<card id>.json. The first command line named the folder,
        # this function looked for the cards in it, found none and the run would have mailed 'none needed today' beside 38 on his turn.
        # An items/ folder with cards in it IS the board, whatever else lies beside it (another collection's read, a sweep file).
        if glob.glob(os.path.join(d, "items", "*.json")):
            d = os.path.join(d, "items")
        for p in sorted(glob.glob(os.path.join(d, "*.json"))):
            r = json.load(open(p))
            if isinstance(r, dict):
                rows[os.path.basename(p)[:-5]] = r
    if items_file:
        data = json.load(open(items_file))
        if isinstance(data, dict) and isinstance(data.get("items"), (dict, list)):
            data = data["items"]
        # {card id: card} is the form to write: most cards carry no id field of their own (465 of 561 on 11/25/2026), and the
        # first version read only cards that did - it dropped the rest without a word
        pairs = list(data.items()) if isinstance(data, dict) else [((r.get("id") if isinstance(r, dict) else None), r) for r in data]
        bad = sum(1 for k, r in pairs if not (isinstance(r, dict) and str(k or "").strip()))
        if bad:
            raise BoardNotRead("%d of the %d cards in %s have no id - write the file as {\"<card id>\": {card}, ...} (the id is the document's name on the board)"
                               % (bad, len(pairs), items_file))
        for k, r in pairs:
            rows[str(k)] = r
    return rows


def last_read(register_dirs, stamp):
    """(stamp, cards read) of the newest earlier run's register, or None - what this run's read is measured against. One folder or a list.
    Newest by the stamp's DIGITS (12/10/2026): the registers mix two spellings, and as plain text 20261203T0040Z sorted above 2026-12-05T0039Z."""
    best = None
    for d in read_registers(register_dirs):
        st = str(d.get("stamp") or "")
        if isinstance(d.get("cards_read"), int) and st and st != str(stamp) and (best is None or stamp_key(st) > stamp_key(best[0])):
            best = (st, d["cards_read"])
    return best


def sweep_blocked(sweep):
    """chart -> [visit ids] the feed order sweep lists as waiting on William (an empty insurance order it could not settle)."""
    out = {}
    for v in (sweep or {}).get("visits") or []:
        text = " ".join(str(v.get(k) or "") for k in ("next", "save"))
        if "EMPTY" in str(v.get("state") or "") and re.search(r"for William", text):
            chart = re.sub(r"\D", "", str(v.get("chart") or ""))
            if chart:
                out.setdefault(chart, []).append(re.sub(r"\D", "", str(v.get("visit") or "")))
    return out


def outstanding_by_chart(outstanding):
    out = {}
    for r in (outstanding or {}).get("rows") or []:
        c = str(r.get("patientid") or "")
        e = out.setdefault(c, {"n": 0, "dollars": 0.0})
        e["n"] += 1; e["dollars"] += float(r.get("insbalance") or 0)
    return out


def build(rows_before, body, asof=None, sweep=None, outstanding=None, stamp="", when="", now=None, prev_read=None, prev=None):
    """Returns {'email': text, 'subject': SUBJECT, 'rows': [...], 'items': [...], 'checks': {...}, 'register': {...}}. Changes nothing.
    prev = prev_items(...) of the earlier registers: the numbers the items already carry (none given: they start at START_ITEM)."""
    now = now or now_iso()
    before = {k: dict(v) for k, v in rows_before.items()}
    after = json.loads(json.dumps(rows_before))
    body = dict(body or {})
    if asof:
        body["asof"] = asof
    res = ba.apply_file(after, body, now)
    mine = [(rid, r) for rid, r in after.items() if ba.turn_of(r) == "william"]
    mine.sort(key=lambda x: (str(x[1].get("patient") or "").upper(), -ba.amount_of(x[1].get("amount"))))
    prev = prev or {"next_item": START_ITEM, "keys": {}, "registers": 0, "with_items": 0}
    # 12/10/2026: the cards on his turn as numbered ITEMS - one line per item in the email, still ONE ROW PER CARD in the register
    groups, next_item, bad = build_items(mine, before, prev)
    lines = {"facesheet": [], "decision": []}
    reg_rows = []
    for g in groups:
        k = g["kind"]; fresh = len(g["new"])
        marker = "  [new on your turn]" if fresh == len(g["cards"]) else (("  [%d new]" % fresh) if fresh else "")
        lines[k].append((g["item"], item_line(g) + marker))
        for rid, r in g["cards"]:
            row = {"charts": charts_of(r), "kind": k, "amount": round(ba.amount_of(r.get("amount")), 2), "new": rid in g["new"], "item": g["item"]}
            if g["prob"]["wq"] or NO_CHART_ID.match(str(rid)):
                row["wq"] = rid                            # only the queue's two id shapes (digits only) - any other card id may hold a name
            if g["prob"]["wq"]:
                row["pk"] = g["prob"]["pk"]
            reg_rows.append(row)
    total = sum(x["amount"] for x in reg_rows)
    fs_total = sum(x["amount"] for x in reg_rows if x["kind"] == "facesheet")
    dc_total = sum(x["amount"] for x in reg_rows if x["kind"] == "decision")
    fs_cards = sum(1 for x in reg_rows if x["kind"] == "facesheet"); dc_cards = sum(1 for x in reg_rows if x["kind"] == "decision")
    # the cards the stale-card sweep (work_queue_act.py --stale-cards) took off his turn in this run's file: one line of the email says so
    left = {"n": 0, "dollars": 0.0, "claude": 0, "done": 0}
    for rid, was in before.items():
        if ba.turn_of(was) != "william" or ba.turn_of(after.get(rid)) == "william":
            continue
        text = str(last_note(after.get(rid)).get("text") or "")
        to = "claude" if text.startswith(SWEEP_BACK) else ("done" if text.startswith(SWEEP_DONE) else None)
        if to:
            left[to] += 1; left["n"] += 1; left["dollars"] += ba.amount_of(was.get("amount"))
    left["dollars"] = round(left["dollars"], 2)
    # ---- what the run still has to settle before the email goes out
    checks = {"unanswered": [], "sweep_missing": [], "nothing_waiting": [], "short_read": [], "grouping": bad, "all_note": []}
    # the board only grows (a card is closed, not removed): a read well under the run before it is a page, not the board
    if prev_read and len(rows_before) < 0.8 * prev_read[1]:
        checks["short_read"].append({"read": len(rows_before), "last": prev_read[1], "last_stamp": prev_read[0]})
    for rid, r in after.items():
        if ba.turn_of(r) != "claude": continue
        n = last_note(r)
        plain = ba.tms(ba.last_william_at(r)) > ba.tms(ba.last_other_at(r))                                   # as since 11/25/2026
        # 12/10/2026: a note `answer` wrote for him and his own ALL note stay named whatever a twin note's time (a card added on the same chart
        # brings one, stamped with the clock, and last_other_at takes it for a reply) - until a note of Claude's follows
        batch = n.get("who") == "William" and bool(BATCH_TAG.search(str(n.get("text") or "")) or all_note(r) is n)
        if plain or batch: checks["unanswered"].append({"card": rid, "charts": charts_of(r), "answered": ba.last_william_at(r)})
    # 12/10/2026: an ALL note that was not carried out - other cards of its item are still on his turn (answer --card <id> --from-note)
    for rid, r in after.items():
        if not all_note(r): continue
        note, answer, named = all_targets(after, rid, body.get("asof") or now)       # a file without asof is measured against the clock, never against nothing
        if answer: checks["all_note"].append({"card": rid, "charts": charts_of(r), "noted": note["at"], "others": len(answer)})
    blocked = sweep_blocked(sweep)
    open_by_chart = {}
    for rid, r in after.items():
        if ba.turn_of(r) != "done":
            for c in charts_of(r):
                open_by_chart.setdefault(c, []).append((rid, r))
    for chart, visits in sorted(blocked.items()):
        cards = open_by_chart.get(chart) or []
        ok = any(ba.turn_of(r) == "william" or ba.tms(ba.last_william_at(r)) > ba.tms(ba.last_other_at(r)) for _, r in cards)
        if not ok:
            checks["sweep_missing"].append({"chart": chart, "visits": visits, "cards": [rid for rid, _ in cards]})
    if outstanding is not None:
        owing = outstanding_by_chart(outstanding)
        for rid, r in mine:
            cs = charts_of(r)
            if kind_of(r) != "facesheet" or not cs:
                continue
            if not any(c in blocked or owing.get(c, {}).get("n") for c in cs):
                checks["nothing_waiting"].append({"card": rid, "charts": cs})
    # ---- the email: its count and dollars are still the CARDS on his turn (the board's tile); the numbered lines are the items
    n = len(mine); m = len(groups)
    s = lambda x: "" if x == 1 else "s"
    head = "Current face sheets needed - %s%s: " % (when or "evening run", (" (run %s)" % stamp) if stamp else "")
    left_line = ("Not listed any more: %d card%s (%s) the work queue took off your turn - %d closed, %d now with Claude (the back end has the next step). "
                 "Press Reopen on a card if that is wrong." % (left["n"], s(left["n"]), money(left["dollars"]), left["done"], left["claude"])) if left["n"] else ""
    if not n:
        email = head + "none needed today. Nothing is on your turn on the Insurance Refresh Board." + (("\n" + left_line) if left_line else "")
    else:
        out = [head + "%d card%s on your turn, %s waiting - %d numbered item%s below. This is the Insurance Refresh Board's \"Your turn\" list - the tile there reads %d and %s once the board has loaded this run's file."
               % (n, s(n), money(total), m, s(m), n, money(total))]
        if left_line:
            out.append(left_line)
        out.append("")
        for kind, title, cards, dollars in (("facesheet", "FACE SHEET / CARD / NUMBER NEEDED", fs_cards, fs_total), ("decision", "DECISIONS WAITING ON YOU", dc_cards, dc_total)):
            if not lines[kind]:
                continue
            k = len(lines[kind])
            # a section in which every item is one card keeps the heading it has had since 11/25/2026
            out.append(("%s (%d, %s):" % (title, k, money(dollars))) if k == cards else ("%s (%d item%s - %d cards, %s):" % (title, k, s(k), cards, money(dollars))))
            out += ["%d. %s" % (item, text) for item, text in lines[kind]]
            out.append("")
        out.append(ONE_ANSWER)
        out.append("Drop the facesheet or card in Drive (bht hca / tmh / PCC facesheets) or paste it on the board card and press Post -> Claude; "
                   "the next run adds the plan and sends the claims.")
        email = "\n".join(out)
    register = {"what": "face sheets needed (facesheets_needed.py %s) - chart numbers, kinds, dollars, item numbers, problem keys and the work queue's own card ids only" % FACESHEETS_NEEDED_VERSION,
                "stamp": stamp, "at": now, "asof": body.get("asof") or "", "cards_read": len(rows_before), "your_turn": n, "dollars": round(total, 2),
                "items_n": m, "next_item": next_item,
                "facesheet": {"n": fs_cards, "dollars": round(fs_total, 2), "items": len(lines["facesheet"])},
                "decision": {"n": dc_cards, "dollars": round(dc_total, 2), "items": len(lines["decision"])},
                "left": left,
                "rows": reg_rows,
                "items": [dict({"item": g["item"]}, **item_facts(g["cards"], g["prob"])) for g in groups],
                "file": {k: res[k] for k in ("ops", "kept", "stale", "new", "failed")},
                "checks": {"unanswered": [{"charts": x["charts"], "answered": x["answered"]} for x in checks["unanswered"]],
                           "sweep_missing": [{"chart": x["chart"], "visits": x["visits"]} for x in checks["sweep_missing"]],
                           "nothing_waiting": [{"charts": x["charts"]} for x in checks["nothing_waiting"]],
                           "short_read": [dict(x) for x in checks["short_read"]],
                           "grouping": [dict(x) for x in bad],
                           "all_note": [{"charts": x["charts"], "noted": x["noted"], "others": x["others"]} for x in checks["all_note"]]}}
    return {"subject": SUBJECT, "email": email, "rows": reg_rows, "checks": checks, "register": register, "after": after, "file": res,
            "items": [{"item": g["item"], "kind": g["kind"], "cards": [rid for rid, _ in g["cards"]], "amount": round(g["amount"], 2)} for g in groups]}


def handback_op(card, need, note, why=None, amount=None, ask=None, at=None):
    """ONE op: the card goes back to William with the need rewritten and the reply note."""
    if not (card and str(need or "").strip() and str(note or "").strip()):
        raise ValueError("a hand-back needs the card, the need and the reply note")
    setv = {"status": "william", "need": str(need).strip()}
    if why:
        setv["why"] = str(why)
    if amount is not None:
        setv["amount"] = amount
    if ask:
        setv["ask"] = ask
    return {"op": "upsert", "collection": "items", "id": card, "set": setv,
            "append": {"notes": [{"who": "Claude", "text": str(note).strip(), "at": at or now_iso()}]}}


def _load_file(path, source=None, asof=None):
    if os.path.exists(path):
        return json.load(open(path))
    t = now_iso()
    doc = {"schema": "irb-board-updates/1", "source": source or "billing run", "created": t, "ops": []}
    if asof:
        doc["asof"] = asof
    return doc


def _save_file(path, doc):
    if board_ops is not None:
        board_ops.clean_file(doc)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    json.dump(doc, open(path, "w"), indent=1)


def read_board(a, what):
    """The board read of `groups` / `answer` - or None once BOARD NOT READ has been printed (exit 4, as build)."""
    src = a.items_dir or a.items
    try:
        rows = load_items(a.items_dir, a.items)
        if not rows:
            raise BoardNotRead("0 cards in %s (a saved board read is <folder>/items/<card id>.json - name that folder; the one-file form is {card id: card})" % src)
    except BoardNotRead as e:
        print("RESULT %s: BOARD NOT READ - %s. Nothing was written - read the whole board again (ArtifactData list, collection items, query.limit 1000, "
              "every page) and run this again." % (what, e))
        return None
    return rows


def cmd_groups(a):
    """The items of a board read with their numbers and card ids - for the chat's multiple-choice questions. Writes nothing; prints chart
    numbers, card ids, codes and dollars - never a patient name, never a note text."""
    rows = read_board(a, "groups")
    if rows is None:
        return 4
    after = json.loads(json.dumps(rows))
    try:
        apply_waiting(after, a.waiting, _load_file(a.file) if a.file else None)
    except NoAnswer as e:
        print("RESULT groups: nothing listed - %s" % e)
        return 5
    mine = his_turn(after)
    groups, _, bad = build_items(mine, rows, prev_items(reg_dirs(a.register_dir, a.repo), None), new_numbers=False)
    s = lambda x: "" if x == 1 else "s"
    for x in bad:
        print("CHECK grouping: the items did not hold every card exactly once (%d cards, %d in items) - one item per card is listed" % (x["cards"], x["in_items"]))
    shown = [g for g in groups if a.under is None or (g["kind"] == "decision" and g["amount"] < a.under)]
    for g in shown:
        f = item_facts(g["cards"], g["prob"])
        bits = ["ITEM %s" % ("new" if g["item"] is None else g["item"]), f["kind"], "%d card%s %s" % (f["cards"], s(f["cards"]), money(f["dollars"])),
                "chart " + (", ".join(f["charts"]) or "-")]
        if f.get("head"):
            bits.append(problem_text(f))
            if f.get("dos"):
                bits.append("DOS " + (f["dos"][0] if f["dos"][0] == f["dos"][1] else "%s..%s" % (f["dos"][0], f["dos"][1])))
        bits += ["cards: " + " ".join(str(rid) for rid, _ in g["cards"]), "choices: " + CHOICES.get(f.get("head"), CHOICES_OTHER)]
        print(" | ".join(bits))
    if a.under is not None:
        nums = [str(g["item"]) for g in shown if g["item"] is not None]
        k, c = len(shown), sum(len(g["cards"]) for g in shown)
        print("UNDER %s: %d item%s, %d card%s, %s - numbers: %s%s" % (money(a.under), k, s(k), c, s(c), money(sum(g["amount"] for g in shown)), ",".join(nums) or "-",
                                                                     (" (and %d new: answer those with --card)" % (k - len(nums))) if k - len(nums) else ""))
    numbered = sum(1 for g in groups if g["item"] is not None)
    print("RESULT groups: %d card%s on his turn in %d item%s, %s - %d carry a number of an e-mail, %d are new (answer those with --card)"
          % (len(mine), s(len(mine)), len(groups), s(len(groups)), money(sum(g["amount"] for g in groups)), numbered, len(groups) - numbered))
    return 3 if bad else 0


def cmd_answer(a):
    """ONE answer for a whole item: his words on every card of the item as HIS note - stamped with the time the board was read, never the
    clock - and the cards to Claude. Never a note of Claude's. Prints ids, codes and dollars - never his words. 0 = every card of the target
    was answered or is already off his turn; 3 = some answered, at least one named NOT ANSWERED; 5 = nothing answered, nothing written."""
    rows = read_board(a, "answer")
    if rows is None:
        return 4
    doc = _load_file(a.file, a.source or "chat answer", a.asof)
    if a.asof:
        doc["asof"] = a.asof
    if not ba.tms(doc.get("asof")):
        print("RESULT answer: nothing answered, nothing written - pass --asof <iso time of the board read>")
        return 5
    asof = doc["asof"]; had = list(doc.get("ops") or [])
    plans = []
    try:
        words = None
        if not a.from_note:
            try:
                words = (a.text if a.text is not None else open(a.text_file).read()).strip()
            except OSError as e:
                raise NoAnswer("the text file %s cannot be read (%s)" % (a.text_file, str(e)[:80]))
            if not words:
                raise NoAnswer("the answer has no words - pass --text \"<his words>\" or --text-file <file>")
        after = json.loads(json.dumps(rows))
        apply_waiting(after, a.waiting, doc)                  # the board as it will stand: the waiting files, then this file as it is now
        mine = his_turn(after); now_groups = group_cards(mine)

        def one_chart(p):                                     # his words go to ONE chart unless he was asked about all of them
            charts = sorted({c for _, card in p["answer"] for c in charts_of(card)}, key=lambda c: (len(c), c))
            if len(charts) > 1 and not a.charts_ok:
                raise NoAnswer("this answer would cover %d charts (%s): repeat with --charts-ok when his words are meant for all of them"
                               % (len(charts), ", ".join(charts)), [p["head"]])
        if a.item is not None:
            numbers = []
            for tok in (t.strip() for t in str(a.item).split(",")):
                if not re.fullmatch(r"\d+", tok):
                    raise NoAnswer("item %s is not a number of a grouped e-mail - say the patient, the chart or the card" % (tok or "''"))
                numbers.append(int(tok))
            dirs = reg_dirs(a.register_dir, a.repo); done = set()
            for n in numbers:                                 # each number on its own: its own e-mail, its own cards, its own note
                p = plan_item(n, a.run, dirs, after, asof, mine, now_groups, done)
                one_chart(p)
                p["text"] = "%s  [his answer to item %d of the e-mail of run %s - one answer for %d card(s)]" % (words, n, p["stamp"], len(p["answer"]))
                done.update(rid for rid, _ in p["answer"]); plans.append(p)
        else:
            cid = str(a.card); c = after.get(cid)
            p = {"head": "CARD %s" % cid, "answer": [], "named": [], "off": [], "new": []}
            if c is None:
                p["named"].append((cid, "NOT IN THIS READ"))
            elif a.from_note:                                 # the ALL convention: the card may be on anyone's turn, even done
                note, p["answer"], p["named"] = all_targets(after, cid, asof)
                if not note:
                    raise NoAnswer("card %s carries no ALL note of his" % cid)
                t0 = str(note.get("at") or "")
                cards = [(cid, c)] + p["answer"] + [(rid, after[rid]) for rid, _ in p["named"]]
                p["head"] = "CARD %s (his ALL note of %s): %s" % (cid, t0, facts_line(item_facts(cards, problem_of(cid, c))))
                p["text"] = "%s  [copied from his ALL note of %s on card %s - one answer for %d cards]" % (
                    ALL_RE.sub("", str(note.get("text") or ""), count=1).strip(), t0, cid, len(p["answer"]) + 1)
                if p["answer"] and ba.turn_of(c) == "william" and last_note(c) is note:      # he pressed plain Post and nobody has replied
                    p["more"] = [{"op": "update", "collection": "items", "id": cid, "set": {"status": "claude"}}]
                    p["also"] = ["ALSO %s -> Claude's turn, no note added (his own ALL note is the last word on it)" % cid]
            elif ba.turn_of(c) != "william":
                p["off"].append(cid)
            else:                                             # the card's item as it stands now
                g = next(g for g in now_groups if any(rid == cid for rid, _ in g["cards"]))
                p["head"] = "CARD %s (its item as it stands): %s" % (cid, facts_line(item_facts(g["cards"], g["prob"])))
                for rid, card in g["cards"]:
                    why = why_not(card, asof)
                    (p["named"].append((rid, why)) if why else p["answer"].append((rid, card)))
                one_chart(p)
                p["text"] = "%s  [his one answer for the %d card(s) of this patient and problem]" % (words, len(p["answer"]))
            plans.append(p)
    except NoAnswer as e:
        for line in e.lines:
            print(line)
        print("RESULT answer: nothing answered, nothing written - %s" % e)
        return 5
    ops, lines, cards, dollars, whys, off, new = [], [], 0, 0.0, collections.Counter(), 0, 0
    for p in plans:
        lines.append(p["head"])
        for rid, c in p["answer"]:                            # only HIS note, at the file's asof - never the clock, never the time of his own note
            ops.append({"op": "update", "collection": "items", "id": rid, "set": {"status": "claude"},
                        "append": {"notes": [{"who": "William", "text": p["text"], "at": asof}]}})
            lines.append("ANSWER %s %s -> Claude's turn, his words on the card" % (rid, money(ba.amount_of(c.get("amount")))))
            cards += 1; dollars += ba.amount_of(c.get("amount"))
        if p["answer"]:
            ops += p.get("more") or []; lines += p.get("also") or []
        for rid, why in p["named"]:
            lines.append("NOT ANSWERED %s: %s" % (rid, why)); whys[why] += 1
        lines += ["OFF HIS TURN %s" % x for x in p["off"]]; off += len(p["off"])
        lines += ["NEW SINCE %s %s" % (rid, money(ba.amount_of(c.get("amount")))) for rid, c in p["new"]]; new += len(p["new"])
    if whys["NOT IN THIS READ"]:
        lines.append(WAITING_HINT)
    print("\n".join(lines))
    tail = ((("; not answered %d (%s)" % (sum(whys.values()), ", ".join("%s %d" % kv for kv in whys.items()))) if whys else "")
            + (("; off his turn %d" % off) if off else "") + (("; new since the e-mail %d" % new) if new else ""))
    if not cards:
        print("RESULT answer: nothing answered, nothing written%s." % tail)
        return 5
    if not a.dry:
        fresh = {ba.canon(o) for o in ops}
        doc["ops"] = [o for o in had if ba.canon(o) not in fresh] + ops      # an earlier op of this file that is identical is dropped, not doubled
        _save_file(a.file, doc)
    print("RESULT answer%s: %d card(s), %s %s to Claude with William's words in %s (%d ops)%s. Act on EACH answered card (one visit each) and reply on each; "
          "add no note of your own before you have acted."
          % (" (--dry: nothing written)" if a.dry else "", cards, money(dollars), "would be handed" if a.dry else "handed", a.file, len(ops), tail))
    return 3 if whys else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="the one source of the 'current face sheets needed' email and its board cards")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--items-dir"); b.add_argument("--items"); b.add_argument("--file", required=True); b.add_argument("--stamp", required=True)
    b.add_argument("--asof"); b.add_argument("--sweep"); b.add_argument("--outstanding"); b.add_argument("--out-dir", default="outbox")
    b.add_argument("--register-dir", default="registers"); b.add_argument("--when", default=""); b.add_argument("--source")
    b.add_argument("--repo")                              # the clone: its practices/ehpa/registers hold the earlier board_turn registers too (the item numbers)
    h = sub.add_parser("handback")
    h.add_argument("--file", required=True); h.add_argument("--card", required=True); h.add_argument("--need", required=True)
    h.add_argument("--note", required=True); h.add_argument("--why"); h.add_argument("--amount", type=float); h.add_argument("--ask", choices=["facesheet", "decision"])
    h.add_argument("--source"); h.add_argument("--asof")
    g = sub.add_parser("groups", allow_abbrev=False)
    g.add_argument("--items-dir"); g.add_argument("--items"); g.add_argument("--file"); g.add_argument("--waiting", action="append", default=[])
    g.add_argument("--register-dir", default="registers"); g.add_argument("--repo"); g.add_argument("--under", type=float)
    w = sub.add_parser("answer", allow_abbrev=False)      # --item is not a short form of --items
    which = w.add_mutually_exclusive_group(required=True); which.add_argument("--item"); which.add_argument("--card")
    said = w.add_mutually_exclusive_group(required=True); said.add_argument("--text"); said.add_argument("--text-file"); said.add_argument("--from-note", action="store_true")
    w.add_argument("--run"); w.add_argument("--items-dir"); w.add_argument("--items"); w.add_argument("--file", required=True); w.add_argument("--asof")
    w.add_argument("--waiting", action="append", default=[]); w.add_argument("--register-dir", default="registers"); w.add_argument("--repo")
    w.add_argument("--charts-ok", action="store_true"); w.add_argument("--source"); w.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "handback":
        doc = _load_file(a.file, a.source, a.asof)
        if a.asof and not doc.get("asof"):                # 11/25/2026: also on a file an earlier step of the run already began
            doc["asof"] = a.asof
        op = handback_op(a.card, a.need, a.note, a.why, a.amount, a.ask)
        doc["ops"] = [o for o in doc.get("ops") or [] if not (o.get("id") == a.card and (o.get("set") or {}).get("status") == "william")] + [op]
        _save_file(a.file, doc)
        print("RESULT handback: card %s back on William's turn in %s (%d ops in the file)" % (a.card, a.file, len(doc["ops"])))
        return 0
    if not (a.items_dir or a.items):
        ap.error("%s needs --items-dir or --items (the board as this run read it)" % a.cmd)
    if a.cmd == "groups":
        return cmd_groups(a)
    if a.cmd == "answer":
        if a.from_note and a.item is not None:
            ap.error("--from-note goes with --card: the card that carries his ALL note")
        if a.run and a.item is None:
            ap.error("--run goes with --item: the e-mail the number is read from")
        return cmd_answer(a)
    src = a.items_dir or a.items
    try:
        rows = load_items(a.items_dir, a.items)
        if not rows:
            raise BoardNotRead("0 cards in %s (a saved board read is <folder>/items/<card id>.json - name that folder; the one-file form is {card id: card})" % src)
    except BoardNotRead as e:
        # no email text, no register: 'none needed today' may only be said about a board that was read
        print("RESULT facesheets_needed %s: BOARD NOT READ - %s. No email text was written - do NOT send 'none needed today' or any list from this; "
              "read the whole board again (ArtifactData list, collection items, query.limit 1000, every page) and run build again. If it cannot be read, "
              "send no email this run and put BOARD NOT READ at the TOP of the report." % (a.stamp, e))
        return 4
    doc = _load_file(a.file, a.source, a.asof)
    if a.asof:
        doc["asof"] = a.asof
    if not doc.get("asof"):
        print("NOTE: the file has no asof (the time the board was read) - pass --asof; without it the board measures this file by its upload time")
    sweep = json.load(open(a.sweep)) if a.sweep else None
    outstanding = json.load(open(a.outstanding)) if a.outstanding else None
    dirs = reg_dirs(a.register_dir, a.repo)
    prev = prev_items(dirs, a.stamp)
    r = build(rows, doc, sweep=sweep, outstanding=outstanding, stamp=a.stamp, when=a.when, prev_read=last_read(dirs, a.stamp), prev=prev)
    _save_file(a.file, doc)                               # the file as it will be uploaded: asof on it, through the gate
    os.makedirs(a.out_dir, exist_ok=True); os.makedirs(a.register_dir, exist_ok=True)
    ep = os.path.join(a.out_dir, "facesheets_email_%s.txt" % a.stamp)
    open(ep, "w").write(r["email"] + "\n")
    rp = os.path.join(a.register_dir, "board_turn_%s.json" % a.stamp)   # not facesheets_needed_*: the privacy gate deletes that name (Drive-only)
    json.dump(r["register"], open(rp, "w"), indent=1)
    reg = r["register"]; ck = r["checks"]
    print("board read: %d cards | file: %d ops (%d change, %d already there, %d held back for his newer word, %d new cards, %d failed)"
          % (len(rows), len(doc.get("ops") or []), r["file"]["ops"], r["file"]["kept"], r["file"]["stale"], r["file"]["new"], r["file"]["failed"]))
    if not prev["registers"]:
        print("NOTE no earlier board_turn register was found - item numbers start at %d" % prev["next_item"])
    for x in ck["short_read"]:
        print("CHECK short read: this run read %d cards, the run before it (%s) read %d - that is a page, not the board. Do not send this email text: read every page "
              "(next_cursor) into the same folder and run build again" % (x["read"], x["last_stamp"], x["last"]))
    for x in ck["grouping"]:
        print("CHECK grouping: the items did not hold every card exactly once (%d cards, %d in items) - this e-mail lists one item per card; say so at the TOP of the report"
              % (x["cards"], x["in_items"]))
    for x in ck["all_note"]:                              # before the unanswered lines, which name the same card: the answer is spread first
        print("CHECK ALL not applied: card %s - William's note of %s begins with ALL and %d other card(s) of the same item are still on his turn: BEFORE you reply "
              "on that card run `python3 %s answer --card %s --from-note %s --file %s --asof %s`, then act on every card it lists and build again"
              % (x["card"], x["noted"], x["others"], os.path.abspath(__file__), x["card"],
                 ("--items-dir %s" % a.items_dir) if a.items_dir else ("--items %s" % a.items), a.file, doc.get("asof") or "<iso time of that board read>"))
    for x in ck["unanswered"]:
        print("CHECK unanswered: card %s - William answered %s and nothing replied; act on it, then reply (and hand it back if something is still needed)" % (x["card"], x["answered"]))
    for x in ck["sweep_missing"]:
        print("CHECK not on his turn: chart %s (visits %s) cannot be claimed - the feed sweep waits for William - but no open card for it is on his turn%s"
              % (x["chart"], ", ".join(x["visits"]), (" (cards: %s)" % ", ".join(x["cards"])) if x["cards"] else " (no card at all)"))
    for x in ck["nothing_waiting"]:
        print("CHECK nothing waiting: card %s asks for a face sheet / number but chart %s has no open insurance balance and no visit without a plan - read the chart; if it was billed, reply and close the ask"
              % (x["card"], ", ".join(x["charts"])))
    nck = sum(len(v) for v in ck.values())
    print("RESULT facesheets_needed %s: %d on William's turn in %d item%s, %s (face sheets %d %s; decisions %d %s) | email -> %s | register -> %s | %s"
          % (a.stamp, reg["your_turn"], reg["items_n"], "" if reg["items_n"] == 1 else "s", money(reg["dollars"]), reg["facesheet"]["n"], money(reg["facesheet"]["dollars"]),
             reg["decision"]["n"], money(reg["decision"]["dollars"]), ep, rp,
             "SYNC OK - send the email text as written" if not nck else "%d CHECK line(s) above - settle them (ops in the file), run build again, then send" % nck))
    return 0 if not nck else 3


if __name__ == "__main__":
    sys.exit(main())
