#!/usr/bin/env python3
# PLAIN ENGLISH (self-test for core/census_gate.py): invented censuses only - no real name, chart or date of birth. No network.
import json, os, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import census_gate as g

fails = 0
def check(label, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(("ok   " if ok else "FAIL ") + label + ("" if ok else "  got %r want %r" % (got, want)))

with tempfile.TemporaryDirectory() as d:
    def write(fac, day, rows, election=None):
        rec = {"schema": "census/1", "date": day, "rows": rows}
        if election:
            rec["hospice_election_date"] = election
        json.dump(rec, open(os.path.join(d, "%s_census_%s.json" % (fac, day)), "w"))
    write("oakfield", "2026-12-04", [
        {"n": 1, "name": "ASHBY, A", "status": "hospice", "chart_id": "pat1", "possible_duplicate_chart": "pat9 (same name)"},
        {"n": 2, "name": "BEXLEY, B", "status": "seen", "chart_id": "pat2"},
        {"n": 3, "name": "CALDER, C", "status": "removed_unconfirmed", "chart_id": "pat3"},
        {"n": 4, "name": "ELLERY, E", "status": "hospice", "chart_id": "pat4", "hospice_election_date": "2026-11-10"},
    ])
    st = g.statuses(d)
    check("visit after census on hospice chart held", g.gate("pat1", "2026-12-05", ["99349"], st)[0], "HOLD_HOSPICE_VISIT")
    check("visit before census bills", g.gate("pat1", "2026-11-20", ["99349"], st)[0], "BILL")
    check("CCM in census month not billed", g.gate("pat1", "2026-12-01", ["99487", "99489"], st)[0], "NO_CCM_HOSPICE")
    check("CCM month before census, no election date -> hold", g.gate("pat1", "2026-11-15", ["99487"], st)[0], "HOLD_CCM_ELECTION_DATE")
    check("duplicate chart follows the row", g.gate("pat9", "2026-12-10", ["99487"], st)[0], "NO_CCM_HOSPICE")
    check("seen chart bills", g.gate("pat2", "2026-12-05", ["99487"], st)[0], "BILL")
    check("unknown chart bills", g.gate("pat77", "2026-12-05", ["99349"], st)[0], "BILL")
    check("removed row held after census", g.gate("pat3", "2026-12-05", ["99349"], st)[0], "HOLD_REMOVED")
    check("removed row CCM census month held", g.gate("pat3", "2026-12-02", ["99490"], st)[0], "HOLD_REMOVED")
    check("removed row earlier visit bills", g.gate("pat3", "2026-11-02", ["99349"], st)[0], "BILL")
    check("election date: CCM in election month not billed", g.gate("pat4", "2026-11-20", ["99487"], st)[0], "NO_CCM_HOSPICE")
    check("election date: CCM month before election bills", g.gate("pat4", "2026-10-20", ["99487"], st)[0], "BILL")
    # a newer census of the same facility that shows the chart as seen clears it
    write("oakfield", "2027-01-08", [{"n": 1, "name": "ASHBY, A", "status": "seen", "chart_id": "pat1"}])
    st = g.statuses(d)
    check("newer census seen clears hospice", g.gate("pat1", "2027-01-09", ["99349"], st)[0], "BILL")
    check("hospice on older census stays when newer census omits chart", g.gate("pat4", "2027-01-09", ["99349"], st)[0], "HOLD_HOSPICE_VISIT")
    # output carries no names
    os.environ["CENSUS_DIR"] = d
    import io, contextlib
    g.CENSUS_DIR = d
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        g.main(["list"])
    check("list prints no names", any(n in buf.getvalue() for n in ("ASHBY", "CALDER", "ELLERY")), False)

print("census_gate self-test: %s" % ("all passed" if not fails else "%d FAILED" % fails))
sys.exit(1 if fails else 0)
