#!/usr/bin/env python3
# PLAIN ENGLISH (Census hospice gate - William 12/4/2026, email "Claude azalea census": four patients named on the census "are all
#          hospice now, so we aren't seeing them anymore"; asked that "the current dated census is available for all billing runs done
#          automatically", for "adding hospice codes or not to the visits").
# Decides: for one charge (chart id, date of service, codes), whether the newest dated facility census lets it go out:
#   BILL                      - the chart is not hospice / removed on any census, or the date is before anything the census says.
#   NO_CCM_HOSPICE            - a care-management line (CCM / PCM codes below) for a month that is on or after the hospice election
#                               month (or, with no election date known, the census month or later). William 10/4 + 10/15/2026:
#                               "CCM charges billed to hospice patients don't pay", "ccm isn't covered for hospice patients". The run
#                               does not create or release it; it lists it for William.
#   HOLD_CCM_ELECTION_DATE    - a care-management line for a month BEFORE the census month while no hospice election date is known:
#                               the month may fall inside hospice. Look the election date up (stedi.medicare: the hospice benefit, EB 45,
#                               and its dates) and put it in the census record's hospice_election_date, then ask again.
#   HOLD_HOSPICE_VISIT        - a visit (any other code) dated on or after the census date for a hospice chart. William is not seeing
#                               these patients any more, so a visit there is unexpected: hold it and list it for his GV/GW direction
#                               (the same standing flag as POYNOR). A visit dated BEFORE the census date bills as usual; if Medicare
#                               denies it as hospice (CO/PR-B9) the 9/20/2026 rule already applies (Medicare + GV + rebill).
#   HOLD_REMOVED              - the row is crossed off the census for a reason not confirmed (status removed_unconfirmed, e.g.
#                               handwriting that looks like "deceased"): anything dated on or after the census date, and CCM for the
#                               census month or later, waits for William. The deceased guard still blocks anything after a recorded
#                               date of death on its own.
# Source: the census records, one JSON file per facility and day ("<facility>_census_YYYY-MM-DD.json", schema census/1 with a `status`
#   per row: seen | hospice | removed_unconfirmed), kept in Drive "aa census imports files" (practices/ehpa/practice.json
#   drive.census_inbox) and downloaded by the run into CENSUS_DIR (default /home/claude/unbilled/census/). Only the NEWEST record of
#   each facility counts; a hospice status on an older census stays in force until a newer census of that facility shows the chart
#   as seen (a patient does not leave hospice without William saying so).
# Never touches: AdvancedMD, Stedi, Drive. Reads local JSON only, prints chart ids and codes - never a name, birth date or room - so its
#   output may go into registers and digests. Standard library only.
# ---
import datetime, glob, json, os, re, sys

CENSUS_DIR = os.environ.get("CENSUS_DIR", "/home/claude/unbilled/census")
CCM_CODES = {"99490", "99491", "99487", "99489", "99439", "99437", "G0506", "G0511",
             "99424", "99425", "99426", "99427"}
STALE_DAYS = 45
NAME_RE = re.compile(r"^(?P<fac>.+)_census_(?P<day>\d{4}-\d{2}-\d{2})\.json$")


def _day(s):
    if isinstance(s, datetime.date):
        return s
    return datetime.date.fromisoformat(str(s)[:10])


def load(census_dir=None):
    """All census records found, oldest first: list of (facility_key, date, record)."""
    out = []
    for p in glob.glob(os.path.join(census_dir or CENSUS_DIR, "*_census_*.json")):
        m = NAME_RE.match(os.path.basename(p))
        if not m:
            continue
        try:
            rec = json.load(open(p))
        except (OSError, ValueError):
            continue
        if rec.get("schema") != "census/1":
            continue
        out.append((m.group("fac").lower(), _day(rec.get("date") or m.group("day")), rec))
    out.sort(key=lambda t: (t[1], t[0]))
    return out


def statuses(census_dir=None):
    """chart id -> {'status', 'since' (census date it was first seen in that status, newest run), 'election', 'facility', 'census'}.
    Walks the censuses oldest first, so a later census of the same facility that shows a chart as seen clears it."""
    st = {}
    for fac, day, rec in load(census_dir):
        election = rec.get("hospice_election_date")
        for row in rec.get("rows", []):
            ids = [row.get("chart_id")] + re.findall(r"pat\d+", str(row.get("possible_duplicate_chart") or ""))
            for cid in [i for i in ids if i]:
                s = row.get("status") or "seen"
                if s == "seen":
                    if cid in st and st[cid]["facility"] == fac:
                        del st[cid]
                    continue
                prev = st.get(cid)
                since = prev["since"] if prev and prev["status"] == s else day
                el = row.get("hospice_election_date") or election
                st[cid] = {"status": s, "since": since, "election": _day(el) if el else (prev or {}).get("election"),
                           "facility": fac, "census": day}
    return st


def gate(chart_id, dos, cpts, st=None):
    """(verdict, reason) for one charge. cpts: a code or a list of codes."""
    st = statuses() if st is None else st
    info = st.get(chart_id)
    if not info:
        return "BILL", "not hospice or removed on any census"
    d = _day(dos)
    codes = {str(c).upper() for c in ([cpts] if isinstance(cpts, str) else cpts or [])}
    ccm = bool(codes & CCM_CODES)
    month = d.replace(day=1)
    since = info["since"]
    if info["status"] == "hospice":
        if ccm:
            start = info["election"] or since
            if month >= start.replace(day=1):
                return "NO_CCM_HOSPICE", "hospice from %s (%s); CCM is not billed for hospice patients" % (
                    start, "election date" if info["election"] else "census")
            if not info["election"]:
                return "HOLD_CCM_ELECTION_DATE", "hospice on the %s census, election date unknown" % since
            return "BILL", "CCM month before the hospice election %s" % info["election"]
        if d >= since:
            return "HOLD_HOSPICE_VISIT", "hospice since the %s census, not being seen; needs William's GV/GW direction" % since
        return "BILL", "visit before the %s census (hospice denial -> 9/20 GV rebill rule)" % since
    if info["status"] == "removed_unconfirmed":
        if (ccm and month >= since.replace(day=1)) or (not ccm and d >= since):
            return "HOLD_REMOVED", "crossed off the %s census, reason not confirmed" % since
        return "BILL", "before the %s census" % since
    return "BILL", "status %s" % info["status"]


def main(argv):
    if not argv or argv[0] not in ("list", "check", "freshness"):
        print("usage: census_gate.py list | freshness | check <chart_id> <YYYY-MM-DD> <code>[,<code>...]")
        return 1
    st = statuses()
    if argv[0] == "freshness":
        newest = {}
        for fac, day, _ in load():
            newest[fac] = day
        if not newest:
            print("census gate: no census records in %s" % CENSUS_DIR)
            return 3
        today = datetime.date.today()
        for fac, day in sorted(newest.items()):
            age = (today - day).days
            print("census %s %s (%d days old)%s" % (fac, day, age, " - STALE, ask William for a new one" if age > STALE_DAYS else ""))
        return 0
    if argv[0] == "list":
        for cid, i in sorted(st.items()):
            print("%s %s since %s (election %s) %s" % (cid, i["status"], i["since"], i["election"] or "unknown", i["facility"]))
        for fac, day, rec in load():
            for row in rec.get("rows", []):
                if (row.get("status") or "seen") != "seen" and not row.get("chart_id"):
                    print("GAP %s census %s row %s: %s with no chart id - match it in AdvancedMD by the name and birth date on that row" % (
                        fac, day, row.get("n"), row.get("status")))
        print("census gate: %d chart(s) not plain seen" % len(st))
        return 0
    if len(argv) < 4:
        print("usage: census_gate.py check <chart_id> <YYYY-MM-DD> <code>[,<code>...]")
        return 1
    v, why = gate(argv[1], argv[2], argv[3].split(","), st)
    print("census gate %s %s %s: %s - %s" % (argv[1], argv[2], argv[3], v, why))
    return 0 if v == "BILL" else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
