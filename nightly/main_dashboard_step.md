# MAIN DASHBOARD STEP - the documents the ehpa Main Dashboard page reads (12/7/2026; not wired yet: the texts in nightly/live/ will point here)

The dashboard page reads only its own page database. Near the END of a run - its registers written, its digest still open - ONE plain
command builds the page's small documents (counts, dollars, dates and fixed sentences; never patient data) from the clone and the
workspace. It logs in nowhere, edits no register and writes only under /home/claude/unbilled/outbox/main_dashboard/<stamp>/.
Its place: the Billing Button after its REPORT FILE paragraph, the nightly cascade after STEP 5c, the columns run and feed daily last.

1. With this run's stamp as the run writes it: `cd <the attached clone's own path> && python3 tools/db/main_dashboard.py build --run <stamp> --routine <columns | button | cascade | feed>`
   - the nightly cascade adds `--cred-rows /home/claude/unbilled/cred_board_rows.json` (the Billing Button never does: its card list of that name carries no turn);
   - ONLY a run that already saved the whole board for the face-sheets e-mail (the evening columns run, a live Billing Button run) adds `--board-items <that board_items folder, or its items.json> --board-file /home/claude/unbilled/outbox/board_updates_<stamp>.json`. Never read or save the board for this step.
   - `--calendar <a folder or a file>` hands over a run's own saved read of the Enrollment and Contracts Calendar's entries (a folder of <entry id>.json, or one JSON file of them), so that a hard cutoff inside 14 days comes first in the credentialing box. Which run passes it is decided later: until then no run does. A run that does not pass it loses nothing: the hard cutoffs of the last read are carried along for 3 days (through the Neon copy of step 3); after that the box goes by the cards alone and a note says the calendar was not read.
2. It prints ONE line that starts "main_dashboard:". A line that says "nothing written" or ends "page url not set": no call, no Neon copy. Otherwise it names a writes file and ends "page <link>": ONE ArtifactData call, action batch, url = that link, writes = the file's JSON array verbatim. (This page is NOT one of the boards of the BOARD ACCESS RULE: this write to its own database is allowed and expected.)
3. Only after that call answered without an error, the Neon copy (the helper compares with it to decide what the next run sends):
   `cd <the attached clone's own path> && NEON_CONNECT_TIMEOUT=5 NEON_HTTP_TIMEOUT=12 python3 tools/db/neon_db.py load-docs --src <the folder of the writes file the line named>/docs --source main_dashboard`
4. The rule: one try. Any error, refusal or request for an approval: no retry, no second call - put the helper's line and the first line of the refusal in the digest and go on - never retry, never debug, never let this step delay billing.
Before this is wired: the page's link goes into DASHBOARD_URL in the helper, and the FIRST batch write to the page is made in an attended session.
