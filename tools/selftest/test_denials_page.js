#!/usr/bin/env node
// PLAIN ENGLISH (self-test of the Working Denials board page, 12/11/2026)
// Decides: nothing. Builds the Working Denials page from boards/templates/working_denials_template.html the way
//   scripts/helpers/working_denials.py render_html() does (the board's data in place of /*__DATA__*/null - here three invented visits)
//   and opens it in a headless browser with a stand-in board store and a stand-in Google Drive (no network, no patient data - every
//   name, visit, payer code, file and id here is invented). No repository test covered this page until 12/11/2026. It proves:
//     1. the template holds the data slot exactly once and no board data; the page draws with no script error, in the Midnight
//        palette its search description names (a dark teal header with cyan and magenta glows - it said indigo until 12/11/2026);
//     2. "Fax the signed appeal" is offered for ONE visit, after that visit's Command button - never board-wide - and Send writes one
//        command for the billing run: command fax, by William, queued, the visit, its visit id and payer code, never the patient's
//        name; the queue calls it "fax appeal";
//     3. the Refresh pill at the top right re-runs the Drive check;
//     4. the queue shows the tick and the done green only on a done command - a still-queued fax whose run answered "waiting: ...",
//        or a command a run is still working on, carries a result too, and looked finished; such a line is muted;
//     5. a Drive sync with the applied-files registry (meta/drive_sync) ALREADY in the store records the files it applied, and a
//        second check applies nothing again. The store hands the page frozen data and the page wrote into a shallow copy of it, so
//        the live board recorded nothing after 9/13/2026: every check applied every inbox file again and the runs, which trash only
//        recorded files, never emptied the inbox (tracker.html's 11/25 fix, ported 12/11/2026). The registry forgets an entry only
//        once its file has left the inbox and 3 days have passed;
//     6. EVERY run file in the inbox is read - the listing is followed page by page (Drive answers 5 files and a "next page" token)
//        and the files are applied oldest first, a file named on two pages once; the folder's other files (the Insurance Refresh
//        Board's) are left alone;
//     7. a listing that fails part way, never ends, or comes back without a file list applies nothing and records nothing; a refused
//        ordered listing is asked once more without the order, an access problem is not;
//     8. the registry never forgets a file still waiting in the inbox, however many wait: past 300 the old trim pushed out the entries
//        of waiting files, which were then applied again on every check, an old file's word over the newest one's (tracker.html's 11/25
//        rule, ported 12/11/2026). The 900-entry cap kept for the store's 256 KB document limit cuts the entries of files no longer
//        listed first, and each error to 80 characters (the stand-in store refuses a document over 256,000 bytes).
// Never touches: AdvancedMD, Drive, GitHub, the real board. Run: node tools/selftest/test_denials_page.js   (needs the pre-installed Playwright)
//   DENIALS_PAGE=<another copy of the template> runs the same checks on that copy (main's copy of 12/10/2026 fails cases 1 and 3 to 8).
'use strict';
const fs = require('fs'), path = require('path'), os = require('os');
const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..', '..');
const PAGE = process.env.DENIALS_PAGE || path.join(ROOT, 'boards', 'templates', 'working_denials_template.html');
const SLOT = '/*__DATA__*/null';                                      // render_html() puts the board's data here (working_denials.py)

// ---- the stand-in runtime injected before the page's own script: window.claude.use('db' | 'mcp' | 'downloads')
const MOCK = `(() => {
  const cfg = window.__cfg || {};
  const clone = o => JSON.parse(JSON.stringify(o));
  const deepFreeze = o => { if (o && typeof o === 'object' && !Object.isFrozen(o)) { Object.freeze(o); for (const k of Object.keys(o)) deepFreeze(o[k]); } return o; };
  const store = new Map(Object.entries(cfg.docs || {}).map(([k, v]) => [k, clone(v)]));
  const listeners = []; const log = window.__log = { drive: [], answers: [], writes: [], refused: [] };
  let pending = false;
  // the page database's document limit - "256 KB" (docs/SHARED_LESSONS.md), "256 KiB" (scripts/helpers/ccm_build.py): a write past the
  // smaller reading, 256,000 bytes, is refused here
  const fits = (p, d) => { if (new TextEncoder().encode(JSON.stringify(d)).length > 256000) { log.refused.push(p); throw { code: 'invalid_argument', message: 'document over 256 KB' }; } return d; };
  const notify = () => { if (pending) return; pending = true; Promise.resolve().then(() => { pending = false; for (const l of listeners.slice()) l(); }); };
  // the store's contract: delivered snapshots and their data() are FROZEN, all the way down
  const snap = p => { const has = store.has(p); const data = has ? deepFreeze(clone(store.get(p))) : undefined; return { id: p.split('/').pop(), exists: has, data: () => data, metadata: { fromCache: false, hasPendingWrites: false } }; };
  const merge = (dst, src) => { for (const [k, v] of Object.entries(src)) { if (v && typeof v === 'object' && !Array.isArray(v) && dst[k] && typeof dst[k] === 'object' && !Array.isArray(dst[k])) merge(dst[k], v); else dst[k] = clone(v); } };
  const body = d => { if (!d || typeof d !== 'object' || Array.isArray(d)) throw { code: 'invalid_argument', message: 'body must be an object' }; return clone(d); };
  const docRef = p => ({ id: p.split('/').pop(), path: p,
    get: async () => snap(p),
    set: async d => { store.set(p, fits(p, body(d))); log.writes.push(['set', p]); notify(); },
    update: async d => { if (!store.has(p)) throw { code: 'invalid_argument', message: 'update needs the document' }; const next = clone(store.get(p)); merge(next, body(d)); store.set(p, fits(p, next)); log.writes.push(['update', p]); notify(); },
    delete: async () => { store.delete(p); log.writes.push(['delete', p]); notify(); },
    acquire: async () => ({ acquired: true }) });
  const colRef = c => ({ path: c, doc: id => docRef(c + '/' + id),
    onSnapshot: next => { const f = () => { const docs = [...store.keys()].filter(k => k.startsWith(c + '/') && k.slice(c.length + 1).indexOf('/') < 0).sort().map(snap); next({ docs, size: docs.length, empty: !docs.length, docChanges: () => [], metadata: { fromCache: false, hasPendingWrites: false } }); }; listeners.push(f); Promise.resolve().then(f); return () => {}; } });
  const db = Object.freeze({ doc: docRef, collection: colRef });
  const b64 = s => btoa(unescape(encodeURIComponent(s)));
  let lists = 0;
  const mcp = Object.freeze({ callTool: async (server, tool, input) => {
    input = input || {}; log.drive.push([tool, clone(input)]);
    if (server !== 'Google Drive') throw { code: 'server_not_connected', message: server };
    if (tool === 'search_files') {
      lists++;
      if (cfg.failListAt === lists) throw { code: 'server_unavailable', message: 'test outage' };      // cfg.failListAt: that listing call fails
      if (cfg.refuseOrderBy && input.orderBy) throw { code: cfg.refuseOrderBy, message: 'the ordered listing is refused in this test' };
      if (cfg.badListing) return { content: [], payload: { note: 'an answer with no file list' } };
      // as the real connector answered on 11/25/2026: newest first, SHORT pages whatever pageSize asks for, a token for the next page
      let list = (cfg.files || []).slice().sort((a, b) => String(b.createdTime).localeCompare(String(a.createdTime)));
      if (String(input.query || '').indexOf("parentId = '" + cfg.inbox + "'") < 0) list = [];          // the run files are in the board inbox folder only
      const m = String(input.query || '').match(/title contains '([^']+)'/); if (m) list = list.filter(f => f.title.includes(m[1]));
      const size = Math.min(Number(input.pageSize) || 100, cfg.pageSize || 5);
      const start = input.pageToken ? Number(String(input.pageToken).replace('tok-', '')) : 0;
      const page = list.slice(start, start + size);
      if (cfg.repeatLast && start > 0) page.unshift(list[start - 1]);   // cfg.repeatLast: the pages shift while listing - a page's last file comes again at the head of the next
      const out = { files: page.map(f => ({ id: f.id, title: f.title, createdTime: f.createdTime, modifiedTime: f.createdTime, mimeType: f.mimeType || 'application/json' })) };
      if (start + size < list.length || cfg.endless) out.nextPageToken = 'tok-' + (start + size);   // cfg.endless: a listing that never ends
      log.answers.push(out.files.map(f => f.id));
      return { content: [], payload: out };
    }
    if (tool === 'download_file_content') { const f = (cfg.files || []).find(x => x.id === input.fileId); if (!f) throw { code: 'tool_error', message: 'no such file' }; return { content: [], payload: { content: b64(JSON.stringify(f.body)) } }; }
    throw { code: 'not_in_manifest', message: tool };
  } });
  window.claude = Object.freeze({ use: async n => n === 'db' ? db : n === 'mcp' ? mcp : n === 'downloads' ? { save: async () => {} } : null });
  window.__store = { get: p => store.has(p) ? clone(store.get(p)) : null, keys: () => [...store.keys()] };
})();`;

const FAILS = []; let N = 0;
const check = (name, ok, detail) => { N++; console.log((ok ? 'ok   ' : 'FAIL ') + name + (ok || detail === undefined ? '' : '  -> ' + JSON.stringify(detail))); if (!ok) FAILS.push(name); };
const iso = msAgo => new Date(Date.now() - msAgo).toISOString();
const stamp = msAgo => iso(msAgo).replace(/[-:]/g, '').slice(0, 13) + 'Z';    // a run file's name stamp, e.g. 20261211T0400Z
const H = 3600e3, DAY = 24 * H;
// three invented visits in the shape render_html() hands the page; each sits in an open group (fix / wrong payer / timely) with its Command button
const visit = o => Object.assign({ patient: 'TEST,PATIENT', pid: '100', visitid: '900000', carrier: 'TST00', dos: '2026-03-02', cpt: '99223', billed: 100, dispo: 'FIX', action: 'invented', carc: '16', reason: 'Invented reason for this test', check: '', amt: 100, codes: ['CO/CO16'], rarc: [], age: 284, timely: true, status: 'OPEN', resubmitted: null }, o);
const DATA = { asof: '2026-12-11 06:00 UTC', total_lines: 4, total_visits: 3, actionable_visits: 3, actionable_amt: 700, timely_visits: 3, timely_amt: 700,
  bystatus: { OPEN: 3 }, resub_amt: 0, resolved_amt: 0, capped: {},
  summary: { FIX: { visits: 1, amt: 200, patients: 1 }, COB: { visits: 1, amt: 200, patients: 1 }, TIMELY: { visits: 1, amt: 300, patients: 1 } },
  visits: [
    visit({ patient: 'TEST,ALPHA', pid: '111', visitid: '900001', carrier: 'TST01', dispo: 'TIMELY', carc: '29', codes: ['CO/CO29'], billed: 300, amt: 300 }),
    visit({ patient: 'TEST,BRAVO', pid: '222', visitid: '900002', carrier: 'TST02', dispo: 'FIX', cpt: '99232', billed: 200, amt: 200 }),
    visit({ patient: 'TEST,CHARLIE', pid: '333', visitid: '900003', carrier: 'TST03', dispo: 'COB', carc: '22', codes: ['CO/CO22'], cpt: '99309', billed: 200, amt: 200 })] };
// a command as the page's Send writes it - ids and claim facts, never the patient's name (the page shows the name from its own data)
const cmd = (id, o) => Object.assign({ id, command: 'note', note: '', by: 'William', at: iso(3 * H), status: 'queued', target: 'visit', visitid: '900001', pid: '111', carrier: 'TST01', cpt: '99223', dos: '2026-03-02', carc: '29', amt: 300 }, o || {});
// a billing run's answer in the Drive inbox: denials_updates_<stamp>.json, schema wd-board-updates/1
const runFile = (n, msAgo, ops) => ({ id: 'file-' + n, title: 'denials_updates_' + stamp(msAgo) + '_' + n + '.json', createdTime: iso(msAgo), body: { schema: 'wd-board-updates/1', source: 'test ' + n, created: iso(msAgo), ops } });
const note = (id, i) => ({ op: 'upsert', collection: 'commands', id, set: { command: 'note', by: 'Claude', target: 'board', status: 'done', result: 'invented run note ' + i } });
const seven = tag => { const f = []; for (let i = 1; i <= 7; i++) f.push(runFile(tag + i, (8 - i) * H, [note('cmd-claude-test-' + tag + i, i)])); return f; };
// a run file applied 4 days ago that is still in the inbox (the runs have not trashed it yet): recorded, so it is never applied again
const KEPT = runFile('kept', 4 * DAY + H, [{ op: 'update', collection: 'commands', id: 'cmd-test-fax', set: { status: 'queued', result: 'waiting: an old word from a file applied 4 days ago' } }]);
// the registry as the live board holds it - one entry of September (its file has left the inbox), a last check of October - plus the
// entry of KEPT and one of a file applied a day ago that has left the inbox since: the tidying forgets the first and keeps the other two
const REG0 = { applied: {
  'file-gone': { title: 'denials_updates_20260913T0051Z_gone.json', at: '2026-09-13T00:51:12.600Z', ops: 1, failed: 0 },
  [KEPT.id]: { title: KEPT.title, at: iso(4 * DAY), ops: 1, failed: 0 },
  'file-recent': { title: 'denials_updates_' + stamp(DAY + H) + '_recent.json', at: iso(DAY), ops: 1, failed: 0 } }, lastCheck: '2026-10-23T04:33:13.754Z' };

let browser, built, INBOX = '';
const ERRORS = [];                                                    // every script error of every case, with its case
async function open(label, cfg) {
  const ctx = await browser.newContext();
  const left = [];                                                    // what the page asked of the network: every such request is aborted
  await ctx.route(/.*/, r => { const u = r.request().url(); if (/^(file|data|blob):/i.test(u)) return r.continue(); left.push(u); return r.abort(); });
  const page = await ctx.newPage();
  const errors = []; page.on('pageerror', e => { errors.push(String(e)); ERRORS.push(label + ': ' + String(e)); });
  await page.addInitScript(c => { window.__cfg = c; }, Object.assign({ inbox: INBOX }, cfg || {}));
  await page.addInitScript({ content: MOCK });
  await page.goto('file://' + built);
  // a Drive check has ended when its status line says ok or err and "Check Drive now" can be pressed again
  const ended = () => page.waitForFunction(() => { const b = document.querySelector('#sync-go'), el = document.querySelector('#sync-st'); return !!el && /(^|\s)(ok|err)(\s|$)/.test(el.className) && !!b && !b.disabled; }, null, { timeout: 20000 }).then(() => true, () => false);
  const settled = await ended();
  const drive = () => page.evaluate(() => window.__log.drive);
  return { page, errors, left, settled,
    get: p => page.evaluate(q => window.__store.get(q), p),
    cmds: () => page.evaluate(() => window.__store.keys().filter(k => k.startsWith('commands/'))),
    writes: () => page.evaluate(() => window.__log.writes.filter(w => w[1].startsWith('commands/')).length),     // command writes so far
    lists: async () => (await drive()).filter(x => x[0] === 'search_files').map(x => x[1]),                       // the listing calls' inputs
    reads: async () => (await drive()).filter(x => x[0] === 'download_file_content').map(x => x[1].fileId),      // the files read, in order
    text: sel => page.evaluate(s => { const e = document.querySelector(s); return e ? e.textContent : ''; }, sel),
    click: sel => page.evaluate(s => { const b = document.querySelector(s); if (b) b.click(); return !!b; }, sel),     // false when the page has no such button
    picks: () => page.evaluate(() => [...document.querySelectorAll('#qbtns [data-pick]')].map(b => b.dataset.pick)),
    rows: () => page.evaluate(() => [...document.querySelectorAll('#queue .qc')].map(r => { const t = s => { const e = r.querySelector(s); return e ? e.textContent : null; }; return { st: t('.st'), name: t('.cmdname'), who: t('.who'), res: t('.res') }; })),
    marker: vid => page.evaluate(v => { const b = document.querySelector('[data-cmd-visit="' + v + '"]'); const q = b && b.closest('tr').querySelector('.qd'); return q ? q.textContent : null; }, vid),
    status: () => page.evaluate(() => (document.querySelector('#sync-st') || {}).textContent || ''),
    failed: () => page.evaluate(() => /(^|\s)err(\s|$)/.test((document.querySelector('#sync-st') || {}).className || '')),
    syncNow: async () => { await page.evaluate(() => { const b = document.querySelector('#sync-go'); if (b) b.click(); }); return ended(); },
    wait: fn => page.waitForFunction(fn, null, { timeout: 5000 }).then(() => true, () => false),
    close: () => ctx.close() };
}

(async () => {
  const tpl = fs.readFileSync(PAGE, 'utf8');
  const slots = tpl.split(SLOT).length - 1;
  check('1. the template holds the data slot ' + SLOT + ' exactly once', slots === 1, slots);
  // the live page is the template plus its data line: a copy taken from it must never bring that line along (the repository is public)
  const keyed = (tpl.match(/"(visitid|patient)"\s*:/g) || []).length;     // counted, never printed
  check('1. the template carries no board data: no "visitid" or "patient" key', keyed === 0, keyed + ' found');
  INBOX = (tpl.match(/INBOX_ID='([^']+)'/) || [])[1] || '';
  check('1. the page names its Drive inbox folder (INBOX_ID)', !!INBOX);
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wd-page-'));
  try {
    built = path.join(dir, 'working_denials.html');
    fs.writeFileSync(built, tpl.split(SLOT).join(JSON.stringify(DATA)));    // as render_html() does: every slot replaced by the data
    browser = await chromium.launch();
    try {
      // ---------- 1 + 2 + 3: the page draws; the fax goes for one visit only; Send writes one command and no name; the Refresh pill
      {
        const t = await open('1', { docs: {}, files: [] });
        const drawn = await t.page.evaluate(() => [...document.querySelectorAll('[data-cmd-visit]')].map(b => b.dataset.cmdVisit).sort().join(' '));
        check('1. the page draws with no script error: each invented visit has its Command button, and the Drive check settles', t.settled && t.errors.length === 0 && drawn === '900001 900002 900003', { settled: t.settled, errors: t.errors, drawn });
        check('1. the "as of" line carries the data\'s own time and counts', /^As of 2026-12-11 06:00 UTC · 3 denied visits · 4 CARC\/RARC lines/.test(await t.text('#asof')), await t.text('#asof'));
        const look = await t.page.evaluate(() => ({ palette: document.documentElement.getAttribute('data-palette'), desc: (document.querySelector('meta[name="claude:search"]') || { content: '' }).content }));
        check('1. the page opens in the Midnight palette, and its search description says so: a dark teal header with cyan and magenta glows (not indigo)', look.palette === 'midnight' && look.desc.includes('Dark teal header with cyan and magenta glows') && !/indigo/i.test(look.desc), look);
        const p0 = await t.picks();
        check('2. board-wide (no visit chosen) the fax is not offered; the board-wide commands are', !p0.includes('fax') && ['work-timely', 'writeoff-aged', 'rerun'].every(k => p0.includes(k)), p0);
        const row = await t.click('[data-cmd-visit="900001"]');
        const p1 = await t.picks(), lbl = await t.page.evaluate(() => { const b = document.querySelector('#qbtns [data-pick="fax"]'); return b ? b.textContent.trim() : null; });
        check('2. after a visit\'s Command button "Fax the signed appeal" is offered, and no board-wide command', row && p1.includes('fax') && lbl === 'Fax the signed appeal' && !p1.some(k => ['work-timely', 'writeoff-aged', 'rerun'].includes(k)), { row, p1, lbl });
        check('2. ... and the target line is that visit: its payer code, procedure and CARC', /TST01 99223 · DOS 2026-03-02 · CARC 29/.test(await t.text('#target')), await t.text('#target'));
        await t.click('#qbtns [data-pick="fax"]'); await t.click('#clearsel'); await t.click('#send');
        const pc = await t.picks(), hint = await t.text('#sendhint');
        check('2. "clear" after picking the fax takes the fax away again, and Send then writes nothing', !pc.includes('fax') && /Pick an action first/.test(hint) && !(await t.cmds()).length, { pc, hint });
        await t.click('[data-cmd-visit="900001"]'); await t.click('#qbtns [data-pick="fax"]');
        await t.page.fill('#cmdnote', 'invented note: the signed letter is ready');
        await t.click('#send');
        const sent = await t.wait(() => /Queued/.test((document.querySelector('#sendhint') || {}).textContent || ''));
        const ks = await t.cmds(), doc = ks.length === 1 ? await t.get(ks[0]) : null;
        check('2. Send writes exactly one command, a fax', sent && ks.length === 1 && !!doc && doc.command === 'fax', { sent, ks });
        check('2. ... with what the billing run needs: by William, queued, for the visit, its visit id and payer code, chart, procedure, CARC, amount and the note',
          !!doc && doc.by === 'William' && doc.status === 'queued' && doc.target === 'visit' && doc.visitid === '900001' && doc.carrier === 'TST01' && doc.pid === '111' && doc.cpt === '99223' && doc.carc === '29' && doc.amt === 300
            && doc.note === 'invented note: the signed letter is ready' && ks[0] === 'commands/' + doc.id && !isNaN(Date.parse(doc.at)), doc);
        check('2. ... and never the patient: no patient field, the name nowhere in it', !!doc && !('patient' in doc) && !JSON.stringify(doc).includes('TEST,ALPHA'), doc);
        const listed = await t.wait(() => [...document.querySelectorAll('#queue .qc .cmdname')].some(e => e.textContent === 'fax appeal'));
        const rows = await t.rows(), mark = await t.marker('900001');
        check('2. the command queue calls it "fax appeal" (queued, named from the page\'s own data), and the visit\'s row carries the queued marker',
          listed && rows.some(r => r.name === 'fax appeal' && r.st === 'queued' && /TEST,ALPHA/.test(r.who || '')) && mark === '⟳ fax', { rows, mark });
        const p2 = await t.picks();
        check('2. after sending, the console is back to the whole board and offers no fax', !p2.includes('fax') && p2.includes('rerun') && /the whole board/.test(await t.text('#target')), p2);
        const n0 = (await t.lists()).length;
        const pill = await t.click('#ehpa-rf-btn');
        const stamped = pill && await t.wait(() => /refreshed|could not|reloading/.test((document.querySelector('#ehpa-rf-stamp') || {}).textContent || ''));
        const n1 = (await t.lists()).length, stamp = await t.text('#ehpa-rf-stamp');
        check('3. the Refresh pill at the top right re-runs the Drive check and says when', pill && stamped && /^refreshed/.test(stamp) && n1 > n0, { pill, stamp, n0, n1 });
        check('the page asks the network for nothing but its fonts stylesheet (and every request is aborted)', t.left.every(u => /^https:\/\/fonts\.(googleapis|gstatic)\.com\//.test(u)), t.left);
        await t.close();
      }
      // ---------- 4: the queue's tick is for a done command only
      {
        const docs = {
          'commands/cmd-test-wait': cmd('cmd-test-wait', { command: 'fax', result: 'waiting: the appeals fax number for TST01 is not confirmed yet' }),
          'commands/cmd-test-done': cmd('cmd-test-done', { command: 'appeal', status: 'done', visitid: '900002', pid: '222', carrier: 'TST02', at: iso(5 * H), result: 'appeal sent to TST02 by fax, 3 pages', doneAt: iso(1 * H) }),
          'commands/cmd-test-none': cmd('cmd-test-none', { command: 'rebill', visitid: '900003', pid: '333', carrier: 'TST03', at: iso(4 * H) }),
          // a command that needs more than one run: the run writes status "working" with a result line (nightly/live/columns.txt)
          'commands/cmd-test-work': cmd('cmd-test-work', { command: 'find', status: 'working', visitid: '900003', pid: '333', carrier: 'TST03', at: iso(2 * H), result: 'checked 2 of 4 payers - the next run finishes the search' }) };
        const t = await open('4', { docs, files: [] });
        await t.wait(() => document.querySelectorAll('#queue .qc').length === 4);
        const rows = await t.rows(), by = n => rows.find(r => r.name === n) || null;
        check('4. a still-queued fax whose run answered "waiting: ..." shows that line with no tick', !!by('fax appeal') && by('fax appeal').st === 'queued' && by('fax appeal').res === 'waiting: the appeals fax number for TST01 is not confirmed yet', rows);
        check('4. a command a run is still working on shows its result line with no tick', !!by('find insurance') && by('find insurance').st === 'working' && by('find insurance').res === 'checked 2 of 4 payers - the next run finishes the search', rows);
        check('4. a done command shows its result with the tick', !!by('appeal') && by('appeal').st === 'done' && by('appeal').res === '✓ appeal sent to TST02 by fax, 3 pages', rows);
        check('4. a queued command with no result shows no result line', !!by('rebill') && by('rebill').st === 'queued' && by('rebill').res === null, rows);
        // the colours as drawn: a result line that is not done is in the muted colour of the line above it, a done one in the done green
        const ink = await t.page.evaluate(() => { const s = document.createElement('span'); s.style.color = 'var(--fix)'; document.body.appendChild(s); const fix = getComputedStyle(s).color; s.remove();
          const out = { fix }; for (const r of document.querySelectorAll('#queue .qc')) { const c = q => { const e = r.querySelector(q); return e ? getComputedStyle(e).color : null; }; out[r.querySelector('.cmdname').textContent] = { res: c('.res'), who: c('.who') }; } return out; });
        const muted = n => !!ink[n] && !!ink[n].res && ink[n].res === ink[n].who && ink[n].res !== ink.fix;
        check('4. the waiting fax\'s line and the working command\'s line are muted, not the done green; the done command\'s line is green', muted('fax appeal') && muted('find insurance') && !!ink.appeal && ink.appeal.res === ink.fix && ink.appeal.res !== ink.appeal.who, ink);
        const m1 = await t.marker('900001'), m2 = await t.marker('900002');
        check('4. ... the waiting fax still marks its visit as queued; the done appeal no longer marks its own', m1 === '⟳ fax' && m2 === null, { m1, m2 });
        await t.close();
      }
      // ---------- 5: the registry already in the store (frozen, as the store hands it out) records what is applied; nothing is applied twice
      {
        const files = [
          runFile('c1', 3 * H, [{ op: 'update', collection: 'commands', id: 'cmd-test-fax', set: { result: 'waiting: the fax line was busy - the next run tries again' } }]),
          runFile('c2', 1 * H, [{ op: 'update', collection: 'commands', id: 'cmd-test-fax', set: { status: 'done', result: 'appeal faxed to TST01, 3 pages', doneAt: iso(1 * H) } }, note('cmd-claude-test-c2', 2)]),
          // the folder's other files: the Insurance Refresh Board's run file, and a file with this page's prefix that is not a .json
          { id: 'file-irb', title: 'board_updates_20261211T0400Z_test.json', createdTime: iso(2 * H), body: { schema: 'irb-board-updates/1', ops: [] } },
          { id: 'file-txt', title: 'denials_updates_readme.txt', createdTime: iso(2.5 * H), mimeType: 'text/plain', body: { schema: 'wd-board-updates/1', ops: [{ op: 'delete', collection: 'commands', id: 'cmd-test-fax' }] } },
          KEPT];                                                      // already recorded in REG0, still waiting in the inbox
        const t = await open('5', { docs: { 'meta/drive_sync': REG0, 'commands/cmd-test-fax': cmd('cmd-test-fax', { command: 'fax' }) }, files });
        const frozen = await t.page.evaluate(async () => { const db = await window.claude.use('db'); const d = (await db.doc('meta/drive_sync').get()).data(); try { d.applied.probe = 1; } catch (e) {} return Object.isFrozen(d) && Object.isFrozen(d.applied) && !('probe' in d.applied); });
        check('5. (the stand-in store hands out deep-frozen data, as the runtime does)', frozen);
        const reg = await t.get('meta/drive_sync') || {}, ap = reg.applied || {};
        check('5. with the registry already in the store, both run files are recorded as applied (1 and 2 changes), the check time moved',
          !!ap['file-c1'] && !!ap['file-c2'] && ap['file-c1'].ops === 1 && ap['file-c2'].ops === 2 && !ap['file-c1'].failed && !ap['file-c2'].failed && reg.lastCheck !== REG0.lastCheck, reg);
        check('5. ... and the registry is tidied as tracker.html does: the September entry of a file that has left the inbox is forgotten; the entry of a file still waiting (applied 4 days ago) and one applied a day ago are kept',
          !ap['file-gone'] && !!ap[KEPT.id] && !!ap['file-recent'], Object.keys(ap));
        const fax = await t.get('commands/cmd-test-fax') || {};
        check('5. the files are applied oldest first: the fax carries the newer file\'s word (done, faxed)', fax.status === 'done' && fax.result === 'appeal faxed to TST01, 3 pages' && !!(await t.get('commands/cmd-claude-test-c2')), fax);
        const read0 = await t.reads();
        check('5. only the two new run files are read: not the waiting file already recorded, nor the folder\'s other files - the Insurance Refresh Board\'s, a .txt - which are not recorded either',
          read0.join(' ') === 'file-c1 file-c2' && !ap['file-irb'] && !ap['file-txt'], { read0, applied: Object.keys(ap) });
        const logged = await t.page.evaluate(() => [...document.querySelectorAll('#sync-log li b')].map(b => b.textContent));
        check('5. the "Applied files" list names both files', files.slice(0, 2).every(f => logged.includes(f.title)), logged);
        const w0 = await t.writes();
        const again = await t.syncNow();
        const w1 = await t.writes(), read1 = await t.reads(), reg1 = await t.get('meta/drive_sync') || {};
        check('5. a second check applies nothing again: no file read, no command written', again && w1 === w0 && read1.length === read0.length, { again, w0, w1, reads: read1.length });
        check('5. ... it says it is up to date, and the registry still holds both files and the waiting one', /up to date/i.test(await t.status()) && ['file-c1', 'file-c2', KEPT.id].every(k => !!(reg1.applied || {})[k]), await t.status());
        await t.close();
      }
      // ---------- 6: seven run files, Drive answering 5 a page (newest first) - all seven, oldest first
      {
        const files = seven('p'); files.forEach((f, i) => f.body.ops.push({ op: 'update', collection: 'commands', id: 'cmd-test-shared', set: { result: 'from file p' + (i + 1) } }));
        const t = await open('6', { docs: { 'commands/cmd-test-shared': cmd('cmd-test-shared', { target: 'board', visitid: '', pid: '', carrier: '', cpt: '', dos: '', carc: '', amt: 0 }) }, files, pageSize: 5 });
        const ls = await t.lists();
        check('6. Drive answers 5 files a page: the page asks for the next page with the token Drive gave (the same ordered listing) and stops when there is none',
          ls.length === 2 && !ls[0].pageToken && ls[1].pageToken === 'tok-5' && ls.every(l => l.orderBy === 'modifiedTime desc'), ls);
        const ks = await t.cmds(), ap = ((await t.get('meta/drive_sync')) || {}).applied || {}, st = await t.status();
        check('6. all 7 run files are applied and recorded, not only the first page\'s 5', files.every(f => ks.includes('commands/cmd-claude-test-' + f.id.slice(5)) && !!ap[f.id]) && /^Applied 7 files/.test(st), { commands: ks.length, applied: Object.keys(ap), st });
        const read = await t.reads(), shared = (await t.get('commands/cmd-test-shared')) || {};
        check('6. ... oldest first, so the newest file\'s word is the last one on a command', read.join(' ') === files.map(f => f.id).join(' ') && shared.result === 'from file p7', { read, result: shared.result });
        await t.close();
      }
      {
        // the pages shift while the folder is listed (a file added mid-listing, the listing ordered by modified time): page 2 names
        // page 1's last file again. That file is read, applied and recorded once - not twice in one check
        const files = seven('d');
        const t = await open('6b', { docs: {}, files, pageSize: 5, repeatLast: true });
        const ls = await t.lists(), read = await t.reads(), w = await t.writes(), ap = ((await t.get('meta/drive_sync')) || {}).applied || {}, st = await t.status();
        const named = (await t.page.evaluate(() => window.__log.answers)).flat();                     // every file id the two pages named
        check('6. (the stand-in Drive named one file on both pages: 8 names, 7 files)', ls.length === 2 && named.length === 8 && new Set(named).size === 7, named);
        check('6. a file the listing names on two pages is read, applied and recorded once: 7 files read (oldest first), 7 command writes, 7 entries, and the status line says "Applied 7 files"',
          read.length === 7 && new Set(read).size === 7 && read.join(' ') === files.map(f => f.id).join(' ') && w === 7 && Object.keys(ap).length === 7 && /^Applied 7 files /.test(st), { read, writes: w, entries: Object.keys(ap).length, st });
        await t.close();
      }
      // ---------- 7: a listing that fails, never ends or has no file list applies nothing; a refused ordered listing is asked once more
      {
        const t = await open('7a', { docs: { 'meta/drive_sync': REG0 }, files: seven('o'), pageSize: 5, failListAt: 2 });
        const ls = await t.lists(), read = await t.reads(), ks = await t.cmds(), reg = await t.get('meta/drive_sync'), st = await t.status();
        check('7. a listing that fails on its second page applies nothing: no file read, no command written', ls.length === 2 && read.length === 0 && ks.length === 0, { lists: ls.length, read, ks });
        check('7. ... the registry keeps exactly what it had', JSON.stringify(reg) === JSON.stringify(REG0), reg);
        check('7. ... and the status line says Drive did not answer, not "up to date"', /did not answer/.test(st) && !/up to date/i.test(st) && await t.failed(), st);
        await t.close();
      }
      {
        const t = await open('7b', { docs: {}, files: seven('u'), pageSize: 5, refuseOrderBy: 'tool_error' });
        const ls = await t.lists(), ks = await t.cmds();
        check('7. a connector that refuses the ordered listing is asked again without the order, and all 7 files still arrive',
          ls.length === 3 && ls[0].orderBy === 'modifiedTime desc' && !ls[1].orderBy && !ls[2].orderBy && ls[2].pageToken === 'tok-5' && ks.length === 7, { ls, commands: ks.length, st: await t.status() });
        await t.close();
      }
      {
        const t = await open('7c', { docs: {}, files: seven('r'), pageSize: 5, refuseOrderBy: 'needs_reauth' });
        const ls = await t.lists(), ks = await t.cmds(), st = await t.status();
        check('7. an access problem is not asked again: one listing call, nothing applied, and the page says to reconnect Google Drive', ls.length === 1 && ks.length === 0 && /reconnected/.test(st), { lists: ls.length, commands: ks.length, st });
        await t.close();
      }
      {
        const t = await open('7d', { docs: {}, files: seven('e').slice(0, 2), pageSize: 5, endless: true });
        const ls = await t.lists(), ks = await t.cmds(), st = await t.status();
        check('7. a listing that never ends is stopped with an error (a page cap) and applies nothing', t.settled && ls.length > 2 && ls.length <= 100 && ks.length === 0 && await t.failed() && !/up to date/i.test(st), { lists: ls.length, commands: ks.length, st });
        await t.close();
      }
      {
        const t = await open('7e', { docs: {}, files: seven('b').slice(0, 2), badListing: true });
        const ks = await t.cmds(), st = await t.status();
        check('7. an answer with no file list is not read as an empty inbox: nothing applied, no "up to date"', ks.length === 0 && await t.failed() && !/up to date/i.test(st), st);
        await t.close();
      }
      // ---------- 8: the registry forgets an entry only once its file has LEFT the inbox - however many files wait
      {
        // 300 run files applied 5 days ago and still waiting (the runs have not trashed them), each an older word on one fax; 2 new files,
        // the newest saying the fax went. The old rule kept the newest 300 entries: it pushed out the 2 oldest, still waiting, and the next
        // check applied them again - putting the done fax back to "waiting" with an old file's word
        const roll = set => [{ op: 'update', collection: 'commands', id: 'cmd-test-roll', set }];
        const files = [], applied = {};
        for (let i = 1; i <= 300; i++) { const f = runFile('w' + String(i).padStart(3, '0'), 5 * DAY + (301 - i) * 60e3, roll({ status: 'queued', result: 'waiting: an old word from file w' + i })); files.push(f); applied[f.id] = { title: f.title, at: iso(5 * DAY - i * 60e3), ops: 1, failed: 0 }; }
        files.push(runFile('n1', 2 * H, [note('cmd-claude-test-n1', 1)]), runFile('n2', 1 * H, roll({ status: 'done', result: 'appeal faxed to TST01, 3 pages (the newest word)', doneAt: iso(1 * H) })));
        const t = await open('8a', { docs: { 'meta/drive_sync': { applied, lastCheck: iso(5 * DAY) }, 'commands/cmd-test-roll': cmd('cmd-test-roll', { command: 'fax' }) }, files, pageSize: 100 });
        const ap = (((await t.get('meta/drive_sync')) || {}).applied) || {}, st = await t.status(), read0 = await t.reads();
        check('8. with 300 recorded run files still waiting and 2 new ones, the check applies the 2 new files and the registry keeps all 302 entries',
          t.settled && /^Applied 2 files /.test(st) && read0.join(' ') === 'file-n1 file-n2' && Object.keys(ap).length === 302 && files.every(f => !!ap[f.id]), { st, read0, entries: Object.keys(ap).length });
        const w0 = await t.writes(), again = await t.syncNow(), w1 = await t.writes(), read1 = await t.reads(), fax = (await t.get('commands/cmd-test-roll')) || {};
        check('8. ... and the next check applies nothing again: no file read, no command written, the fax keeps the newest word',
          again && read1.length === read0.length && w1 === w0 && fax.status === 'done' && fax.result === 'appeal faxed to TST01, 3 pages (the newest word)' && /up to date/i.test(await t.status()), { again, readAgain: read1.slice(read0.length), w0, w1, fax: { status: fax.status, result: fax.result } });
        await t.close();
      }
      {
        // past the 900-entry cap (kept for the store's 256 KB document limit): 905 entries of files that left the inbox in the last 3
        // days (kept by the 3-day rule), each with the longest error an entry gets (5 failed ops, 100 characters each), and the 3 OLDEST
        // entries of all - files applied 6 days ago and still waiting. Ids as long as Drive's (33 characters), so the size is a real one
        const err = Array(5).fill('no such command: cmd-test-' + 'q'.repeat(74)).join('; ');
        const left = i => '1TestLeftTheInbox' + String(i).padStart(16, '0'), applied = {}, last = iso(DAY);
        for (let i = 1; i <= 905; i++) applied[left(i)] = { title: 'denials_updates_' + stamp(2 * DAY - i * 60e3) + '_left' + i + '.json', at: iso(2 * DAY - i * 60e3), ops: 0, failed: 5, error: err };
        const files = [1, 2, 3].map(i => runFile('k' + i, 6 * DAY + i * H, [note('cmd-claude-test-k' + i, i)]));
        for (const f of files) applied[f.id] = { title: f.title, at: iso(6 * DAY), ops: 1, failed: 0 };
        const t = await open('8b', { docs: { 'meta/drive_sync': { applied, lastCheck: last } }, files, pageSize: 100 });
        const reg = (await t.get('meta/drive_sync')) || {}, ap = reg.applied || {}, ks = Object.keys(ap);
        const refused = await t.page.evaluate(() => window.__log.refused.length), size = Buffer.byteLength(JSON.stringify(reg));
        check('8. a registry past the 900-entry cap is cut to 900 - the entries cut are those of files no longer in the inbox, oldest first, never the older entries of files still waiting',
          t.settled && ks.length === 900 && files.every(f => !!ap[f.id]) && [1, 2, 3, 4, 5, 6, 7, 8].every(i => !ap[left(i)]) && !!ap[left(9)] && !!ap[left(905)], { entries: ks.length, waitingKept: files.map(f => !!ap[f.id]), left1to8: [1, 2, 3, 4, 5, 6, 7, 8].map(i => !!ap[left(i)]) });
        check('8. ... each error is cut to 80 characters, so the saved registry stays under 256 KB: the store refused nothing',
          refused === 0 && reg.lastCheck !== last && ks.every(k => String((ap[k] || {}).error || '').length <= 80) && size < 256000, { refused, size, lastCheck: reg.lastCheck });
        const again = await t.syncNow(), read = await t.reads();
        check('8. ... and no waiting file is read again on the next check', again && read.length === 0 && /up to date/i.test(await t.status()), { again, read });
        await t.close();
      }
      check('no script error on the page in any case', ERRORS.length === 0, ERRORS);
    } finally { await browser.close(); }
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
  console.log(FAILS.length ? '\n' + FAILS.length + ' of ' + N + ' checks FAILED' : '\nall ' + N + ' checks passed');
  process.exit(FAILS.length ? 1 : 0);
})().catch(e => { console.error('test harness error:', e); process.exit(2); });
