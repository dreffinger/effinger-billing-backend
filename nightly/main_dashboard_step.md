# MAIN DASHBOARD STEP - the documents the ehpa Main Dashboard page reads (12/7/2026; not wired yet: the texts in nightly/live/ will point here)

The dashboard page reads only its own page database. Near the END of a run - its registers written, its digest still open - ONE plain
command builds the page's small documents (counts, dollars, dates and fixed sentences; never patient data) from the clone and the
workspace. It logs in nowhere, edits no register and writes only under /home/claude/unbilled/outbox/main_dashboard/<stamp>/.

1. From /home/claude/effinger-billing-backend, with this run's stamp, the one line of the routine that is running:
   - columns run:     `python3 tools/db/main_dashboard.py build --run <stamp> --routine columns --board-items <the board_items folder this run saved the board in>`
   - Billing Button:  `python3 tools/db/main_dashboard.py build --run <stamp> --routine button --board-items <the board_items folder this run saved the board in>`
   - nightly cascade: `python3 tools/db/main_dashboard.py build --run <stamp> --routine cascade --cred-rows /home/claude/unbilled/cred_board_rows.json`
   - feed daily:      `python3 tools/db/main_dashboard.py build --run <stamp> --routine feed`
   A run that saved no board leaves --board-items out. While DASHBOARD_URL in the helper is still empty, add `--url <the dashboard page>`.
2. It prints ONE line that starts "main_dashboard:". If the line names a writes file: ONE ArtifactData call, action batch, url <the dashboard
   page>, writes = the file's JSON array verbatim. A line that says "nothing written" means no call.
3. Only after that call answered without an error, the Neon copy (the helper compares with it to decide what the next run sends):
   `python3 tools/db/neon_db.py load-docs --src /home/claude/unbilled/outbox/main_dashboard/<stamp>/docs --source main_dashboard`
4. The rule: one try; any error or refusal: put the one line in the digest and go on - never retry, never debug, never let this step delay billing.
