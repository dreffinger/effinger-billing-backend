# PLAIN ENGLISH (Billing Button 2026-12-10T0745Z, the press brief of 07:46Z - second board file 2026-12-10T0925Z): chart 48449 settled by the
# rules (Florida Blue first - William 11/2; care management a plan answers PR204 is written off - William 12/9): the hand-back of the earlier file
# is overtaken - the card closes with the result. Two 'repair, then one claim to Humana' cards get the precise blocker.
import json, sys, datetime, os
sys.path.insert(0, "/home/claude/effinger-billing-backend/scripts/helpers")
import board_ops
NOW = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"); ASOF = "2026-12-10T09:08:00Z"
def note(t): return {"who": "Claude", "text": t, "at": NOW}
R = "Billing Button press 07:46Z (run 2026-12-10T0745Z, 4:25 AM ET): "
ops = [
 {"op": "upsert", "collection": "items", "id": "rowley-corinne-48449", "set": {"status": "done", "need": "None - settled 12/10 by your 11/2 answer (Florida Blue first; Medicare is Part A only) and your 12/9 rule (care management a plan answers PR204 'not covered' is written off without a card): v19452567 $206 and v19458947 $315 moved off the patient side and written off WONCS; v19448810 $315 (the Unbilled MSP row) written off WONCS and released from Unbilled; v19462421 (11/24/2026 $206, never adjudicated by Florida Blue - clearinghouse PREF0283) re-sent once to Florida Blue as an original claim (204) and its exclusion row completed; Florida Blue's PR204 on it follows the same rule next run. Nothing is left open on this chart; the question of the earlier file today is withdrawn."},
  "append": {"notes": [note(R + "settled by the rules - the one question of the earlier file today is withdrawn: WONCS $836 on v19452567 / v19458947 / v19448810 (Florida Blue answered PR204 on this chart's care management; Medicare Part A only answers PR27), v19448810 released from Unbilled, v19462421 re-sent to Florida Blue once (204) and its exclusion completed. Card closed.")]}},
 {"op": "upsert", "collection": "items", "id": "group-17469446-humana-second-1209", "set": {}, "append": {"notes": [note(R + "the repair is blocked in a run: the Medicare payments of 09/19 and 10/16/2026 on the 3 visits carry NO reason codes (check 819814877(0) / 819988060 - hand-posted) and neither remit is in the workspace's remit cache, so the contractual cannot be computed here; a chat session with AdvancedMD's ERA Center archive (payreasons.py repost from the dismissed check) does the repair, then the one claim to Humana. Left on Claude's turn.")]}},
 {"op": "upsert", "collection": "items", "id": "group-17476583-humana-second-1209", "set": {}, "append": {"notes": [note(R + "the repair is blocked in a run: the Medicare payments of 10/02/2026 (check 819900020) on the 2 visits carry NO reason codes and the remit is not in the workspace's remit cache - a chat session with the ERA Center archive does the repair, then the one claim to Humana. Left on Claude's turn.")]}},
 {"op": "upsert", "collection": "items", "id": "group-17471333-humana-share-1209", "set": {}, "append": {"notes": [note(R + "read again: the card's own date rule holds - the two claims to Humana go not before 12/19/2026 (one bill of a visit per 30 days; the Medicare re-send was 11/19). Nothing sent today; the queue sends them then.")]}},
]
doc = {"schema": "irb-board-updates/1", "source": "ehpa Billing Button run 2026-12-10T0745Z - press brief 07:46Z (Claude)", "created": NOW, "asof": ASOF, "ops": ops}
board_ops.clean_file(doc); json.dump(doc, open("outbox/board_updates_2026-12-10T0925Z.json", "w"), indent=1); print("ops", len(ops))
