# Pending: a hardening of the copy tool `tools/db/neon_db.py` (a proposal, NOT applied)

This folder holds ONE file: `neon_db_T1-T7.patch`. It is not applied. No program reads it. `tools/db/neon_db.py` is
the tool every scheduled run copies with, so adopting any part of this is William's decision and its own change.

## Where it comes from

On 12/7/2026 the copy command of the Main Dashboard step was run, with made-up data, against a throw-away local
PostgreSQL 16 over all three routes the tool has (psycopg, pg8000, HTTPS). The command works for the dashboard's
documents as it stands - nothing here is needed for that step. The proof also pressed the tool with documents it
was never meant for, and seven weak spots showed. The patch closes them; it was tried on a scratch copy only.

    patch -p1 --dry-run < docs/pending/copy-tool-hardening/neon_db_T1-T7.patch      (in the clone's root)

It was made against the tool as it is on this branch (68 lines added, 14 removed).

## The seven changes

- T1 - with the pg8000 driver every statement without values fails (`params or None`). Today a run reaches the
  database over HTTPS only because port 5432 is refused from its machine; if that port ever opens, every call of
  the tool would fail and every load would say REFUSED. One line.
- T2 - a load that cannot ASK for the HIPAA marker (a missing right, a failed statement) says so, in place of
  "REFUSED ... not marked HIPAA-ready". The REFUSED sentence stays for a marker that really is missing.
- T3 - over HTTPS a statement the database refuses (HTTP 400 with a JSON message) carries the database's code;
  every other HTTP answer is passed on word for word (`tools/db/practice_db.py` reads those words).
- T4 - a document the database refuses as data (SQLSTATE class 22: a value it cannot store) is counted and named
  in `ops.load_log.note`, the copy goes on, and the answer says INCOMPLETE and ends non-zero. Today one such
  document ends the whole copy with a traceback: the documents after it are not copied and no log row is written.
- T5 - `written_at` is stored only when the database reads the text as a time; a number is read as milliseconds
  only in a sane range. Today a text that starts like a date and is none, or an id shaped like a run stamp of a
  day that does not exist, ends the copy. Needs PostgreSQL 16 or newer.
- T6 - files that are not readable as JSON are counted and named, no longer skipped without a word.
- T7 - an error nobody caught is ONE line that starts "neon_db:", with the database's code and the tool's line
  numbers, not a traceback - and never the database's own sentence, which can quote a value.

## Before adopting, know this

1. T3 rests on the HTTPS endpoint's 400 answer having "message" and "code", as the stand-in of the proof sent
   them. The real endpoint was never called with a refused statement. Without a "code" nothing gets worse than
   today.
2. T4 and T6 change how a load ENDS when it left something out - for load-writes and load-files too. Readers:
   `nightly/main_dashboard_step.md` step 3 (fits: an answer that does not start "neon load-docs" is the digest's
   one line); `nightly/live/cascade.txt` (an INCOMPLETE load-writes would read "partial"); `tools/db/main_dashboard.py`
   takes the newest `ops.load_log` row of a board copy as its "as of" - an INCOMPLETE copy writes its row too.
   Read one night's real answers first.
3. `tools/db/practice_db.py` files the answer of `neon_db.py health --json` by its WORDS ("HTTP Error 401",
   "no path to the database", "no connection string"): any change of the tool's error words must keep them.
4. load-files has the same silent skip of unreadable files; the patch does not touch it.
5. With T7 a person at a terminal gets a code and line numbers where a traceback stood.
6. On two scratch copies, with and without the patch, `tools/selftest/test_neon_schema_split.py` and
   `tools/selftest/test_main_dashboard.py` gave the same output. The other self-tests were not run with it.

Remove this folder when the patch is adopted or turned down.
