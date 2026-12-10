#!/usr/bin/env node
// PLAIN ENGLISH (self-test of the Insurance Refresh Board page, 11/25/2026)
// Decides: nothing. Opens boards/templates/tracker.html in a headless browser with a stand-in board store and a stand-in Google
//   Drive (no network, no patient data - every card, file and id here is invented) and proves the page's "Run updates from Drive"
//   sync does what the billing runs rely on:
//     1. EVERY run file in the Drive inbox is read - the listing is followed page by page (Drive answered 5 files and a
//        "next page" token on 11/25/2026; the page stopped at the first page, so most run files never reached the board);
//     2. a file the page applied is RECORDED in the registry (meta/drive_sync) and never applied twice - the store hands the page
//        frozen data, and writing into it was silently dropped, so nothing had been recorded since September;
//     3. when several waiting files touch one card, the NEWEST file's status / need / why win (the old page kept the oldest:
//        its own stamp from the first file made every later one look out of date);
//     4. William's own action on a card still wins over a file written before it - measured against the time the run READ the
//        board (`asof`) when the file carries it;
//     5. a run file can never wipe what is on a card: notes / checks / api are added to, never replaced - even when a file sends
//        the whole card again (that is how William's 11/19 answers on two cards were erased);
//     6. a file too old to speak for a card is recorded as skipped, and stays recorded;
//     7. the "$ waiting" tile adds up even when a card's amount was typed as text ("$315.00") - one such card made the tile read $0.
//   12/7/2026 (William: "the board is cluttered with more than just the insurances that i need to add"): ONE board, THREE lists as
//   tabs - Insurance / Denials / Billing Questions, then All. Cases 10 to 19 prove what the page SHOWS, and that nothing else moved:
//    10. which list a card is filed under, rule by rule, read from boards/templates/irb_categories.json itself (LIST-RULE 2,
//        12/7/2026): the card's own cat field; then the face-sheet test - a card the evening e-mail counts as a face sheet is under
//        Insurance, and this test's reading of that test is checked against the e-mail's own helper, card by card; then EVERY ask
//        of by_ask, EVERY label of by_label, a denial card id (denial-<chart>-<visit>, or one that ends -denials), the default
//        list - and an ask or a need that is not text answers no rule and cannot stop the page drawing;
//    11. the number on each tab is the cards on William's turn in that list with their dollars; the chips work inside the chosen
//        tab; the four tiles count the whole board whatever tab is open (the evening e-mail quotes the same Your turn figures);
//    12. the links #insurance / #denials / #questions / #all choose the tab when the page opens and while it is open, any other
//        hash changes nothing, and choosing a tab writes its name into the link - or skips that quietly where the browser refuses;
//        such a link also brings the tab row to the top of the window (once, when the cards have arrived) - a plain open, a click
//        on a tab and the arrow keys never move the page;
//    13. the row is a real tab row for the keyboard and for screen readers, tall enough to tap, never wider than a phone, and one
//        row of four between a phone and a desktop;
//    14. an empty list says so plainly and names the other lists that do hold cards, as links to their tabs;
//    15. a card typed into "Add a patient" is filed under Insurance (it says cat 'insurance' itself), every other field as before;
//    16. the copy of the category file inside the page equals the file: `python3 boards/embed_categories.py --check` is run here,
//        and is shown to fail on a difference, to repair it, and to refuse a file the page - or the dashboard - could not use
//        (a rule_order that is not the four steps, a face_sheet part that is missing or that its readers would not read alike,
//        a denial_id that is not a plain pattern from its ^ to its $, a label_pattern other than the one fixed text, a list name
//        that is not a name to its last character); a copy with no rule_order at all is asked in the page's built-in order, the
//        one the dashboard falls back to as well; the page fits the denial_id pattern to the WHOLE id and looks for a label in
//        the first 300 characters of a card's words (one capital before 200,000 blanks costs it no time);
//    17. what William is typing survives the tabs: an unsent note, the caret in it and an opened Details fold are still there after
//        a store change, a tab click, a link, a chip and the arrow keys; and inside a tab Post / Post -> Claude / Mark done /
//        Reopen each write what they wrote before the tabs - one update of the card: notes, status, updated;
//    18. before the board store has answered a list says "Loading the board…", not that it is empty; where the view has no store
//        it says so;
//    19. the default list says what else it keeps (on its tab and in one line under the row), and a long list ends with a button
//        back up to the tab row.
//   Case 2 also pins the page's sync revision (CODE_REV): the three lists changed no sync rule.
// Never touches: AdvancedMD, Drive, the real board. Run: node tools/selftest/test_board_page.js   (needs the pre-installed Playwright)
'use strict';
const fs = require('fs'), path = require('path'), os = require('os');
const { spawnSync } = require('child_process');
const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..', '..');
const PAGE = process.env.BOARD_PAGE || path.join(ROOT, 'boards', 'templates', 'tracker.html');
const CAT_FILE = path.join(ROOT, 'boards', 'templates', 'irb_categories.json');     // the ONE place the list rule is written
const EMBED = path.join(ROOT, 'boards', 'embed_categories.py');                     // copies that file into the page, or checks the copy

// ---- the stand-in runtime injected before the page's own script: window.claude.use('db' | 'mcp' | 'downloads')
const MOCK = `(() => {
  const cfg = window.__cfg || {};
  // a sandboxed frame that will not let a page rewrite its own link (it counts how often the page asked)
  if (cfg.refuseReplaceState) history.replaceState = () => { window.__refused = (window.__refused || 0) + 1; throw new DOMException('refused in this frame', 'SecurityError'); };
  const clone = o => JSON.parse(JSON.stringify(o));
  const deepFreeze = o => { if (o && typeof o === 'object' && !Object.isFrozen(o)) { Object.freeze(o); for (const k of Object.keys(o)) deepFreeze(o[k]); } return o; };
  const store = new Map(Object.entries(cfg.docs || {}).map(([k, v]) => [k, clone(v)]));
  const listeners = []; const log = window.__log = { drive: [], writes: [] };
  const seen = window.__seen = {};   // collection -> how many docs the page was last handed (and has drawn: its listener draws before it returns)
  let pending = false;
  const notify = () => { if (pending) return; pending = true; Promise.resolve().then(() => { pending = false; for (const l of listeners.slice()) l(); }); };
  // cfg.holdItems: a store that has not answered yet - what a collection listener is to be told waits until the test lets it go
  let held = !!cfg.holdItems; const waiting = [];
  window.__release = () => { held = false; for (const f of waiting.splice(0)) f(); };
  // the store's contract: delivered snapshots and their data() are FROZEN
  const snap = p => { const has = store.has(p); const data = has ? deepFreeze(clone(store.get(p))) : undefined; return { id: p.split('/').pop(), exists: has, data: () => data, metadata: { fromCache: false, hasPendingWrites: false } }; };
  const merge = (dst, src) => { for (const [k, v] of Object.entries(src)) { if (v && typeof v === 'object' && !Array.isArray(v) && dst[k] && typeof dst[k] === 'object' && !Array.isArray(dst[k])) merge(dst[k], v); else dst[k] = clone(v); } };
  const body = d => { if (!d || typeof d !== 'object' || Array.isArray(d)) throw { code: 'invalid_argument', message: 'body must be an object' }; return clone(d); };
  const docRef = p => ({ id: p.split('/').pop(), path: p,
    get: async () => snap(p),
    set: async d => { store.set(p, body(d)); log.writes.push(['set', p]); notify(); },
    update: async d => { if (!store.has(p)) throw { code: 'invalid_argument', message: 'update needs the document' }; merge(store.get(p), body(d)); log.writes.push(['update', p, Object.keys(d)]); notify(); },
    delete: async () => { store.delete(p); log.writes.push(['delete', p]); notify(); },
    acquire: async () => ({ acquired: true }),
    onSnapshot: next => { const f = () => next(snap(p)); listeners.push(f); Promise.resolve().then(f); return () => {}; },
    collection: c => colRef(p + '/' + c) });
  const colRef = c => {
    const docsOf = () => [...store.keys()].filter(k => k.startsWith(c + '/') && k.slice(c.length + 1).indexOf('/') < 0).sort().map(snap);
    const qs = () => { const docs = docsOf(); return { docs, size: docs.length, empty: !docs.length, docChanges: () => [], metadata: { fromCache: false, hasPendingWrites: false } }; };
    const q = { path: c, get: async () => qs(), onSnapshot: next => { const f = () => { if (held) { if (!waiting.includes(f)) waiting.push(f); return; } const s = qs(); try { next(s); } finally { seen[c] = s.size; } }; listeners.push(f); Promise.resolve().then(f); return () => {}; }, doc: id => docRef(c + '/' + id), where: () => q, orderBy: () => q, limit: () => q };
    return q; };
  const db = Object.freeze({ doc: docRef, collection: colRef });
  const b64 = s => btoa(unescape(encodeURIComponent(s)));
  const mcp = Object.freeze({ callTool: async (server, tool, input) => {
    input = input || {}; log.drive.push([tool, clone(input)]);
    if (server !== 'Google Drive') throw { code: 'server_not_connected', message: server };
    if (cfg.failDriveAtCall && log.drive.length === cfg.failDriveAtCall) throw { code: 'server_unavailable', message: 'test outage' };
    if (cfg.refuseOrderBy && tool === 'search_files' && input.orderBy) throw { code: 'tool_error', message: 'orderBy is not supported' };
    if (tool === 'search_files') {
      // as the real connector answered on 11/25/2026: newest first, SHORT pages whatever pageSize asks for, a token for the next page
      let list = (cfg.files || []).slice().sort((a, b) => String(b.createdTime).localeCompare(String(a.createdTime)));
      const m = String(input.query || '').match(/title contains '([^']+)'/); if (m) list = list.filter(f => f.title.includes(m[1]));
      const size = Math.min(Number(input.pageSize) || 100, cfg.pageSize || 5);
      const start = input.pageToken ? Number(String(input.pageToken).replace('tok-', '')) : 0;
      const out = { files: list.slice(start, start + size).map(f => ({ id: f.id, title: f.title, createdTime: f.createdTime, modifiedTime: f.createdTime, mimeType: 'application/json' })) };
      if (start + size < list.length) out.nextPageToken = 'tok-' + (start + size);
      return { content: [], payload: out };
    }
    if (tool === 'download_file_content') { const f = (cfg.files || []).find(x => x.id === input.fileId); if (!f) throw { code: 'tool_error', message: 'no such file' }; return { content: [], payload: { content: b64(JSON.stringify(f.body)) } }; }
    throw { code: 'not_in_manifest', message: tool };
  } });
  // cfg.noDb: a view that has no board store at all (the page then shows itself read-only)
  window.claude = Object.freeze({ use: async n => n === 'db' ? (cfg.noDb ? null : db) : n === 'mcp' ? mcp : n === 'downloads' ? { save: async () => {} } : null });
  window.__store = { get: p => store.has(p) ? clone(store.get(p)) : null, keys: () => [...store.keys()], put: (p, v) => { store.set(p, clone(v)); notify(); } };
})();`;

const FAILS = []; let N = 0;
const check = (name, ok, detail) => { N++; console.log((ok ? 'ok   ' : 'FAIL ') + name + (ok || detail === undefined ? '' : '  -> ' + JSON.stringify(detail))); if (!ok) FAILS.push(name); };
const iso = msAgo => new Date(Date.now() - msAgo).toISOString();
const H = 3600e3, D = 24 * H;
const file = (n, msAgo, ops, extra) => ({ id: 'file-' + n, title: 'board_updates_' + n + '.json', createdTime: iso(msAgo), body: Object.assign({ schema: 'irb-board-updates/1', source: 'test ' + n, created: iso(msAgo), ops }, extra || {}) });
const card = (o) => Object.assign({ patient: 'TEST,CARD', dob: '', facility: '', amdid: '', mbi: '', need: 'old need', why: '', amount: 0, status: 'claude', notes: [], created: iso(30 * D), updated: iso(30 * D) }, o || {});
const REG0 = { applied: { 'gone-1': { title: 'board_updates_gone.json', at: iso(60 * D), ops: 1, failed: 0, error: 'x'.repeat(170) } }, lastCheck: iso(1 * D), codeRev: 20261112, note: 'test registry' };

let browser, wrapped;
async function open(cfg) {
  const ctx = await browser.newContext(cfg.viewport ? { viewport: cfg.viewport } : {});       // cfg.viewport: a window of another size than 1280 x 720
  const page = await ctx.newPage();
  await page.route(/^https?:/, r => r.abort());                       // fonts / pdf.js: not needed here
  const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.addInitScript(c => { window.__cfg = c; }, cfg);
  await page.addInitScript({ content: MOCK });
  await page.goto('file://' + (cfg.wrapped || wrapped) + (cfg.hash || ''));       // cfg.hash: a link that names a tab; cfg.wrapped: another copy of the page (case 16)
  const settle = async () => page.waitForFunction(() => { const el = document.querySelector('#sync-st'); return !!el && /(^|\s)(ok|err)(\s|$)/.test(el.className); }, null, { timeout: 20000 });
  if (!cfg.noSettle) await settle();                                    // cfg.noSettle: a view with no store never gets as far as the Drive check
  return {
    page, errors,
    // the three lists (12/7): choose a tab or a chip the way a click does, and read what the page then shows. None of these
    // throws when the page lacks the piece it asks for: the check that follows fails by name instead of the harness stopping.
    tab: name => page.evaluate(n => { const b = document.querySelector('#tab-' + n); if (b) b.click(); return !!b; }, name),
    chip: f => page.evaluate(n => { const b = document.querySelector('.chip[data-f="' + n + '"]'); if (b) b.click(); return !!b; }, f),
    sel: () => page.evaluate(() => [...document.querySelectorAll('#tabs [role=tab][aria-selected=true]')].map(b => b.dataset.tab).join('+')),
    shown: () => page.evaluate(() => [...document.querySelectorAll('#list article.item')].map(a => a.id.slice(3)).sort()),     // the ids of the cards in the list, sorted
    num: name => page.evaluate(n => (document.querySelector('#tab-' + n + ' .tn') || {}).textContent, name),                   // the number a tab carries
    tiles: () => page.evaluate(() => ['#n-william', '#n-william-l', '#n-claude', '#n-amount', '#n-done'].map(s => (document.querySelector(s) || {}).textContent)),
    // wait until the page has been handed n cards and has drawn them (the stand-in store keeps the count); false when that never came
    ready: n => page.waitForFunction(v => (window.__seen || {}).items === v, n, { timeout: 10000 }).then(() => true, () => false),
    hash: () => page.evaluate(() => location.hash),
    tick: () => page.evaluate(() => new Promise(r => setTimeout(r, 0))),      // let the page finish what a store change or a click set going
    // where the tab row is on the screen: its top and bottom edge, the window's height, how far the page is scrolled - and whether the
    // selected tab can be seen and pressed: `hit` (the point in its middle is the tab's own) and `clear` (neither the Refresh pill
    // fixed at the top right nor the floating chat bar at the bottom lies over any part of it)
    row: () => page.evaluate(() => { const r = document.querySelector('#tabs'), b = document.querySelector('#tabs [role=tab][aria-selected=true]'); if (!r || !b) return null;
      const q = r.getBoundingClientRect(), t = b.getBoundingClientRect(), at = document.elementFromPoint(t.left + t.width / 2, t.top + t.height / 2);
      const over = [...document.querySelectorAll('#ehpa-refresh-top > *, #fab')].filter(e => { const x = e.getBoundingClientRect(); return x.width > 0 && x.height > 0 && x.left < t.right && x.right > t.left && x.top < t.bottom && x.bottom > t.top; }).map(e => e.id || e.className);
      return { top: Math.round(q.top), bottom: Math.round(q.bottom), window: innerHeight, scrolled: Math.round(scrollY), hit: !!at && b.contains(at), clear: over.length === 0, over }; }),
    scrolled: () => page.evaluate(() => Math.round(scrollY)),
    // follow a link that differs only in its hash, and come back once the page has heard of it (or after 2 seconds at the latest)
    go: h => page.evaluate(x => new Promise(r => { window.addEventListener('hashchange', () => setTimeout(r, 0), { once: true }); setTimeout(r, 2000); location.hash = x; }), h),
    get: p => page.evaluate(q => window.__store.get(q), p),
    put: (p, v) => page.evaluate(([q, w]) => window.__store.put(q, w), [p, v]),
    keys: () => page.evaluate(() => window.__store.keys()),
    drive: () => page.evaluate(() => window.__log.drive),
    writes: () => page.evaluate(() => window.__log.writes),
    status: () => page.evaluate(() => document.querySelector('#sync-st').textContent),
    text: sel => page.evaluate(s => (document.querySelector(s) || {}).textContent, sel),
    resync: async () => { await page.evaluate(() => window.__ehpaRefresh()); await settle(); },
    close: () => ctx.close(),
  };
}

(async () => {
  const tpl = fs.readFileSync(PAGE, 'utf8');
  wrapped = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'irb-page-')), 'board.html');
  fs.writeFileSync(wrapped, '<!doctype html><html><head><meta charset=utf8></head><body>' + tpl + '</body></html>');
  browser = await chromium.launch();
  try {
    // ---------- 1 + 2: every page of the listing, each file recorded, nothing applied twice
    {
      const files = []; for (let i = 1; i <= 12; i++) files.push(file('n' + String(i).padStart(2, '0'), (13 - i) * H, [{ op: 'upsert', collection: 'items', id: 'new-' + i, set: { patient: 'NEW,' + i, status: 'william', need: 'ask ' + i, amount: 10 } }]));
      const t = await open({ docs: { 'meta/drive_sync': REG0 }, files, pageSize: 5 });
      const keys = await t.keys();
      check('1. all 12 run files reach the board although Drive lists 5 at a time', keys.filter(k => k.startsWith('items/new-')).length === 12, keys.filter(k => k.startsWith('items/new-')).length);
      const reg = await t.get('meta/drive_sync');
      check('2. every applied file is recorded in the registry', files.every(f => reg.applied[f.id]), Object.keys(reg.applied).length);
      check('2. a registry entry written by hand is trimmed to 80 characters (the save really carries the applied map)', !reg.applied['gone-1'] || String(reg.applied['gone-1'].error || '').length <= 80, reg.applied['gone-1']);
      // 12/7: the page stamps the registry with its sync revision, and a tab that finds a later one is asked to reload. The three lists
      // changed nothing in the sync, so the revision is the one of 11/25 - whoever changes the sync changes this number with it.
      check('2. the registry is stamped with the page\'s sync revision, still 20261125: the three lists changed no sync rule', reg.codeRev === 20261125, reg.codeRev);
      const before = await t.get('items/new-3'); const w0 = (await t.writes()).filter(w => w[1].startsWith('items/')).length;
      await t.resync();
      const after = await t.get('items/new-3'); const w1 = (await t.writes()).filter(w => w[1].startsWith('items/')).length;
      check('2. a second check applies nothing: no card is written again', w1 === w0, { w0, w1 });
      check('2. a second check leaves the card stamp alone', !!before && !!after && before.updated === after.updated, [before && before.updated, after && after.updated]);
      check('2. the status line says it is up to date', /up to date/i.test(await t.status()), await t.status());
      check('no script error on the page', t.errors.length === 0, t.errors);
      await t.close();
    }
    // ---------- 3: several waiting files on one card - the newest file's state wins
    {
      const files = [
        file('a', 3 * D, [{ op: 'upsert', collection: 'items', id: 'x', set: {}, append: { checks: [{ ok: 'no', src: 'run a', result: 'nothing yet', when: '1/1' }] } }]),
        file('b', 2 * D, [{ op: 'upsert', collection: 'items', id: 'x', set: { status: 'william', need: 'N2 - the card is back with you' }, append: { notes: [{ who: 'Claude', text: 'still needed', at: iso(2 * D) }] } }]),
        file('c', 1 * D, [{ op: 'upsert', collection: 'items', id: 'x', set: { why: 'because c' }, append: { checks: [{ ok: 'no', src: 'run c', result: 'still nothing', when: '1/3' }] } }]),
      ];
      const x = card({ notes: [{ who: 'William', text: 'my answer', at: iso(5 * D) }], updated: iso(5 * D) });
      const t = await open({ docs: { 'meta/drive_sync': REG0, 'items/x': x }, files, pageSize: 5 });
      const r = await t.get('items/x');
      check('3. the later file hands the card back: status william', r.status === 'william', r.status);
      check('3. the later file\'s need is on the card', r.need === 'N2 - the card is back with you', r.need);
      check('3. the newest file\'s why is on the card', r.why === 'because c', r.why);
      check('3. every file\'s checks and notes landed', (r.checks || []).length === 2 && (r.notes || []).length === 2, [(r.checks || []).length, (r.notes || []).length]);
      await t.close();
    }
    // ---------- 4: William's action after the file was written wins; `asof` is the time the run read the board
    {
      const files = [
        file('old', 2 * H, [{ op: 'upsert', collection: 'items', id: 'y', set: { status: 'william', need: 'old ask' }, append: { notes: [{ who: 'Claude', text: 'note from the old file', at: iso(2 * H) }] } }]),
        file('lateupload', 0.5 * H, [{ op: 'upsert', collection: 'items', id: 'z', set: { status: 'william', need: 'asked before he answered' } }], { asof: iso(2 * H) }),
        file('nominal', 0.25 * H, [{ op: 'upsert', collection: 'items', id: 'v', set: { status: 'william', need: 'body time is later than the upload' } }]),
      ];
      files[2].body.created = iso(-3 * H);                              // a body that claims a time AFTER its real upload (seen 11/19/2026)
      const answered = id => card({ status: 'claude', need: 'his answer is here', notes: [{ who: 'William', text: 'answer ' + id, at: iso(1 * H) }], updated: iso(1 * H) });
      const v = card({ status: 'claude', need: 'his answer is here', notes: [{ who: 'William', text: 'answer v', at: iso(0.1 * H) }], updated: iso(0.1 * H) });
      const t = await open({ docs: { 'meta/drive_sync': REG0, 'items/y': answered('y'), 'items/z': answered('z'), 'items/v': v }, files, pageSize: 5 });
      const y = await t.get('items/y'), z = await t.get('items/z'), vv = await t.get('items/v');
      check('4. a file written before his answer does not take the card back', y.status === 'claude' && y.need === 'his answer is here', [y.status, y.need]);
      check('4. ... but its note still lands', y.notes.some(n => n.text === 'note from the old file'), y.notes.length);
      check('4. a file uploaded after his answer but READ before it (asof) does not take the card back', z.status === 'claude' && z.need === 'his answer is here', [z.status, z.need]);
      check('4. a body time later than the real upload is not trusted over the upload time', vv.status === 'claude', vv.status);
      await t.close();
    }
    // ---------- 5: a file can never wipe a card's notes / checks / api
    {
      const t6 = iso(6 * H);                                             // one timestamp, shared by the file and the card it created
      const full = { patient: 'WHOLE,CARD', amdid: '1234567', status: 'william', need: 'CHP number needed', notes: [{ who: 'Claude', text: 'created by the run', at: t6 }], checks: [{ ok: 'human', src: 'William', result: 'number', when: '1/1' }], api: [{ src: 'api', at: t6, text: 'block' }] };
      const files = [
        file('whole', 6 * H, [{ op: 'upsert', collection: 'items', id: 'w', set: full }]),
        file('again', 5.75 * H, [{ op: 'upsert', collection: 'items', id: 'w', set: full }]),                 // the same whole card, sent again - still before his answer
        file('repl', 4 * H, [{ op: 'replace', collection: 'items', id: 'r', data: { patient: 'REPLACED,CARD', status: 'claude', need: 'rewritten by its run', notes: [{ who: 'Claude', text: 'new text', at: iso(4 * H) }] } }]),
      ];
      const w = card({ patient: 'WHOLE,CARD', amdid: '1234567', status: 'claude', need: 'CHP number needed', updated: iso(5.5 * H),
        notes: [{ who: 'Claude', text: 'created by the run', at: t6 }, { who: 'William', text: 'HIS ANSWER - must survive', at: iso(5.5 * H) }],
        checks: [{ ok: 'human', src: 'William', result: 'number', when: '1/1' }, { ok: 'ok', src: 'a later run', result: 'kept', when: '1/2' }], api: [{ src: 'api', at: t6, text: 'block' }] });
      const r0 = card({ patient: 'REPLACED,CARD', updated: iso(10 * D), notes: [{ who: 'Claude', text: 'old text', at: iso(11 * D) }, { who: 'William', text: 'HIS OLD WORD', at: iso(10 * D) }] });
      const t = await open({ docs: { 'meta/drive_sync': REG0, 'items/w': w, 'items/r': r0 }, files, pageSize: 5 });
      const a = await t.get('items/w'), r = await t.get('items/r');
      check('5. his answer is still on the card after the run file is applied again', a.notes.some(n => n.text === 'HIS ANSWER - must survive'), a.notes.map(n => n.text));
      check('5. the card is still on Claude\'s turn (he answered after both files)', a.status === 'claude', a.status);
      check('5. a check added by a later run is still there, and nothing is doubled', a.checks.length === 2 && a.notes.length === 2 && a.api.length === 1, [a.checks.length, a.notes.length, a.api.length]);
      check('5. a replace keeps William\'s own notes', r.need === 'rewritten by its run' && r.notes.some(n => n.text === 'HIS OLD WORD') && r.notes.some(n => n.text === 'new text'), r.notes.map(n => n.text));
      await t.close();
    }
    // ---------- 6: a file too old to speak for a card is recorded as skipped (and stays recorded); a direct write is respected
    {
      const files = [
        file('ancient', 15 * D, [{ op: 'upsert', collection: 'items', id: 'q', set: { status: 'william', need: 'two weeks old' } }]),
        file('recent', 2 * H, [{ op: 'upsert', collection: 'items', id: 'd', set: { status: 'william', need: 'written before the chat closed it' } }]),
        file('fresh', 0.2 * H, [{ op: 'upsert', collection: 'items', id: 'd2', set: { status: 'william', need: 'newer than the chat write' } }]),
      ];
      const q = card({ status: 'claude', need: 'current' });
      // a chat session wrote these two cards directly: it sets `updated`, and knows nothing of the page's own bookkeeping
      const d = card({ status: 'done', need: 'closed by a chat', stateAt: iso(5 * D), syncAt: iso(5 * D), updated: iso(1 * H) });
      const d2 = card({ status: 'claude', need: 'chat note', stateAt: iso(5 * D), syncAt: iso(5 * D), updated: iso(1 * H) });
      const t = await open({ docs: { 'meta/drive_sync': REG0, 'items/q': q, 'items/d': d, 'items/d2': d2 }, files, pageSize: 5 });
      const reg = await t.get('meta/drive_sync');
      check('6. a file older than 10 days is not applied', (await t.get('items/q')).need === 'current');
      check('6. ... and is recorded as skipped', !!reg.applied['file-ancient'] && /skipped/.test(String(reg.applied['file-ancient'].error || '')), reg.applied['file-ancient']);
      check('6. a card a chat closed after the file was written stays closed', (await t.get('items/d')).status === 'done', (await t.get('items/d')).status);
      check('6. a file newer than the chat\'s write does apply', (await t.get('items/d2')).status === 'william', (await t.get('items/d2')).status);
      await t.resync();
      const reg2 = await t.get('meta/drive_sync');
      check('6. the skipped file is still recorded after another check', !!reg2.applied['file-ancient'], Object.keys(reg2.applied));
      check('6. an entry whose file left the inbox long ago is forgotten, entries of files still listed are kept', !reg2.applied['gone-1'] && !!reg2.applied['file-recent'] && !!reg2.applied['file-fresh'], Object.keys(reg2.applied));
      await t.close();
    }
    // ---------- 7: the tiles
    {
      const docs = { 'meta/drive_sync': REG0,
        'items/t1': card({ status: 'william', amount: 100 }), 'items/t2': card({ status: 'william', amount: '$315.00' }),
        'items/t3': card({ status: 'claude', amount: '$0 open (visit 19456964 settled)' }), 'items/t4': card({ status: 'claude', amount: '' }),
        'items/t5': card({ status: 'claude', amount: '1,250.50' }), 'items/t6': card({ status: 'done', amount: 999 }) };
      const t = await open({ docs, files: [], pageSize: 5 });
      await t.page.waitForFunction(() => document.querySelector('#n-william').textContent !== '–');
      check('7. Your turn counts the two cards', (await t.text('#n-william')) === '2', await t.text('#n-william'));
      check('7. "$ waiting" adds text amounts instead of reading $0', (await t.text('#n-amount')) === '$1,666', await t.text('#n-amount'));
      check('7. the Your turn tile carries its own dollars', /\$415/.test(await t.text('#n-william-l')), await t.text('#n-william-l'));
      await t.close();
    }
    // ---------- 8: an outage half way through the listing applies nothing and records nothing
    {
      const files = []; for (let i = 1; i <= 8; i++) files.push(file('o' + i, (9 - i) * H, [{ op: 'upsert', collection: 'items', id: 'out-' + i, set: { patient: 'OUT,' + i, status: 'william' } }]));
      const t = await open({ docs: { 'meta/drive_sync': REG0 }, files, pageSize: 5, failDriveAtCall: 2 });
      const keys = await t.keys(); const reg = await t.get('meta/drive_sync');
      check('8. a listing that failed part way applies no file', keys.filter(k => k.startsWith('items/out-')).length === 0, keys);
      check('8. ... and says so instead of "up to date"', !/up to date/i.test(await t.status()), await t.status());
      check('8. ... and the registry keeps what it had', !!reg.applied['gone-1'], Object.keys(reg.applied));
      await t.close();
    }
    // ---------- 9: a connector that refuses the ordered listing is asked again without the order
    {
      const files = []; for (let i = 1; i <= 7; i++) files.push(file('u' + i, (8 - i) * H, [{ op: 'upsert', collection: 'items', id: 'un-' + i, set: { patient: 'UN,' + i, status: 'william' } }]));
      const t = await open({ docs: { 'meta/drive_sync': REG0 }, files, pageSize: 5, refuseOrderBy: true });
      const keys = await t.keys();
      check('9. the listing still works when the ordered form is refused', keys.filter(k => k.startsWith('items/un-')).length === 7, [keys.length, await t.status()]);
      await t.close();
    }

    // ======================================================================================================================
    // 12/7/2026 - ONE board, THREE lists as tabs. From here on the category file on disk is the reference: the page carries a
    // copy of it (case 16 proves the copy IS the file), so what a card should be filed under is read from the file, not written twice.
    const cats = JSON.parse(fs.readFileSync(CAT_FILE, 'utf8'));
    const LISTS = cats.order, TABS = LISTS.concat(['all']), DEFAULT = cats['default'], TITLE = cats.titles;
    const STEPS = ['face_sheet', 'by_ask', 'by_label', 'denial_id'];
    const RULE = Array.isArray(cats.rule_order) && cats.rule_order.length === STEPS.length && STEPS.every(s => cats.rule_order.includes(s)) ? cats.rule_order : STEPS;
    // The face-sheet test as THIS TEST reads it out of the file's face_sheet data - the evening e-mail's kind_of() and headline()
    // (scripts/helpers/facesheets_needed.py) written out once more: the ask in small letters says yes or no; any other ask leaves
    // it to the first sentence of the need (its status prefix dropped, a long one cut as the e-mail cuts it), which must not open
    // like a decision and must name a face sheet, a card, a number or an authorization. Texts are measured in whole characters,
    // as Python measures them. Case 10 asks the e-mail's helper itself whether this reading is right.
    const FS = cats.face_sheet, HD = FS.headline, rxOf = p => new RegExp(p.pattern, (p.flags === 'i' ? 'i' : '') + 'u');
    const isFace = c => {
      const k = typeof c.ask === 'string' ? c.ask.toLowerCase() : '';
      if (FS.ask_yes.includes(k)) return true;
      if (FS.ask_no.includes(k)) return false;
      const s = (typeof c.need === 'string' ? c.need : '').replace(rxOf(HD.prefix), '').trim(); if (!s) return false;
      const m = rxOf(HD.first_sentence).exec(s); let h = Array.from(m ? m[1] : s);
      if (h.length > HD.max_len) { const cut = h.lastIndexOf(' ', HD.cut_at - 1); h = h.slice(0, cut > HD.cut_min ? cut : HD.cut_at).concat(['…']); }
      return !rxOf(FS.words_no).test(h.join('')) && rxOf(FS.words_yes).test(h.join(''));
    };
    // the answer of the first rule that has one, in an order of the four steps (the file's own unless a case names another) - the
    // default list when none has. The face-sheet answer is worked out for the card itself; the other three are the case's own
    const firstOf = (c, ans, order) => { const a = Object.assign({ face_sheet: isFace(c) ? FS.list : '' }, ans); for (const s of order || RULE) if (a[s]) return a[s]; return DEFAULT; };
    const LAB = Object.entries(cats.by_label), ASK = Object.entries(cats.by_ask);
    // an invented card filed under a list by the file's own rule (the list's first label) - or, if the list has none, by saying so itself
    const into = (list, o) => { const l = (LAB.find(([, v]) => v === list) || [])[0]; return card(Object.assign(l ? { need: l + ': invented for this test' } : { need: 'invented for this test', cat: list }, o || {})); };
    const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
    // one card on William's turn in each list
    const three = () => ({ 'meta/drive_sync': REG0, 'items/i1': into('insurance', { status: 'william', amount: 10 }), 'items/d1': into('denials', { status: 'william', amount: 20 }), 'items/q1': into('questions', { status: 'william', amount: 30 }) });
    // what an empty list says: its sentence, the line under it, and where that line's links go
    const emptyOf = t => t.page.evaluate(() => { const e = document.querySelector('#list .empty'); if (!e) return null; const l = e.querySelector('.elsewhere'), f = e.firstChild;
      return { says: f && f.nodeType === 3 ? f.textContent : '', line: l ? l.textContent : '', links: l ? [...l.querySelectorAll('a')].map(a => a.getAttribute('href') + ' ' + a.dataset.go) : [] }; });

    // ---------- 10: which list a card is filed under - rule by rule, against the category file itself
    {
      const docs = { 'meta/drive_sync': REG0 }, want = {}, groups = {};
      // a case either names the list outright (a text) or gives the answers of the three plain rules - in which order they are asked,
      // and whether the card is a face sheet, is then firstOf's to say
      const add = (group, id, o, ans) => { const c = docs['items/' + id] = card(o); want[id] = typeof ans === 'string' ? ans : firstOf(c, ans); (groups[group] = groups[group] || []).push(id); };
      const UNKNOWN = 'ZZZ NO SUCH LABEL';                                                    // capitals the file does not list
      const labelNotIn = list => (LAB.find(([, v]) => v !== list) || [])[0], askNotIn = list => (ASK.find(([, v]) => v !== list) || [])[0];
      const YES = FS.ask_yes[0], NO = FS.ask_no[0], lden = (LAB.find(([, v]) => v === 'denials') || [UNKNOWN])[0];
      const SAYS_YES = [], SAYS_NO = [];                                                      // the cards a case was written to be a face sheet, or not to be
      // THE FACE-SHEET TEST. The ask that means yes, in any capitals (the e-mail reads it in small letters) - alone, with no need at
      // all, and on a work-queue card whose label and id both say Denials
      [YES, YES.toUpperCase(), YES[0].toUpperCase() + YES.slice(1)].forEach((a, i) => {
        add('face ask', 'face-ask-' + i, { ask: a, need: 'no label here' }, {});
        add('face ask', 'denial-7001-' + (8001 + i), { ask: a, need: lden + ' ($120, v1, DOS 2026-11-28): invented' }, { by_label: cats.by_label[lden], denial_id: 'denials' });
        SAYS_YES.push('face-ask-' + i, 'denial-7001-' + (8001 + i));
      });
      add('face ask', 'face-ask-empty', { ask: YES, need: '' }, {}); SAYS_YES.push('face-ask-empty');
      // ... but with blanks round it the ask is not that ask - the e-mail does not trim it - and the other rules file the card
      add('face ask', 'face-ask-blanks', { ask: ' ' + YES + ' ', need: 'no label here' }, { by_ask: cats.by_ask[YES] });
      add('face ask', 'denial-7001-8009', { ask: ' ' + YES + ' ', need: 'no label here' }, { by_ask: cats.by_ask[YES], denial_id: 'denials' });
      SAYS_NO.push('face-ask-blanks', 'denial-7001-8009');
      // any other ask leaves it to the words of the need - [the need, is it a face sheet?]: every word of the e-mail's vocabulary and
      // its near misses, the opening words of a decision, the status prefix, the first sentence, the cut of a long text
      const WIDE = String.fromCodePoint(0x1F600).repeat(3);                                 // three characters, six halves
      const WORDS = [
        ['Face sheet needed for the 11/20 visit.', true], ['face  sheet needed', false], ['New facesheet please', true], ['The insurance card is needed.', true], ['Two cards are needed.', false],
        ['Please discard the old claim.', false], ['Member ID needed', true], ['member number is wrong.', true], ['Member # missing', true], ['The Medicare number is missing!', true],
        ['MBI needed?', true], ['The mbis differ.', false], ['Authorization needed for the stay.', true], ['authorisation on file?', true], ['Auth needed.', true], ['The author is unknown.', false],
        ['The name does not match Medicare.', true], ['Number needed', true], ['Policy ID needed.', true], ['Paid needed.', false], ['Nothing of the kind here.', false],
        ['Your call: is the member id right?', false], ['confirm or void the card', false], ['Add the carrier, then the card.', false], ['  which plan has the member id', false], ['Two visits past the card date.', false],
        ['WILLIAM: Face sheet needed. Then something else.', true], ['william flag : member id needed', true], ['CLAUDE: Your call: the card?', false], ['DONE 11/20: card needed', true],
        ['Rebilled 12/1 : auth needed', true], ['NOTE: card needed', true], ['WILLIAM: nothing of the kind', false],
        ['A first sentence that says nothing at all. The card is needed.', false], ['Short one. The card is needed.', true], ['Is the first sentence a question? The card is needed.', false],
        ['x'.repeat(100) + ' card ' + 'y '.repeat(70), true], ['x'.repeat(10) + ' ' + 'y '.repeat(110) + 'card', false], ['z'.repeat(240) + ' card', false], ['z'.repeat(60) + ' ' + 'w'.repeat(170) + ' card', false],
        ['q'.repeat(225) + ' card', true], ['q'.repeat(226) + ' card', false],
        // the edges, to the character: a blank at place 214 is the last a long text is cut at (215 is not), place 81 the first; a first sentence has 15 characters
        // before its end mark - and the same behind characters a browser stores in two halves: the e-mail counts each as one, so the page must too
        ['x'.repeat(100) + ' ' + 'y'.repeat(108) + ' card ' + 'z'.repeat(60), true], ['x'.repeat(100) + ' ' + 'y'.repeat(109) + ' card ' + 'z'.repeat(60), false],
        ['x'.repeat(80) + ' ' + 'z'.repeat(50) + '-card-' + 'z'.repeat(200), true], ['x'.repeat(81) + ' ' + 'z'.repeat(50) + '-card-' + 'z'.repeat(200), false],
        ['x'.repeat(14) + '. The card is needed.', true], ['x'.repeat(15) + '. The card is needed.', false],
        [WIDE + 'x'.repeat(97) + ' ' + 'y'.repeat(108) + ' card ' + 'z'.repeat(60), true], [WIDE + 'x'.repeat(97) + ' ' + 'y'.repeat(109) + ' card ' + 'z'.repeat(60), false],
        [WIDE + 'q'.repeat(222) + ' card', true], [WIDE + 'q'.repeat(223) + ' card', false]];
      WORDS.forEach(([need], i) => add('face words', 'face-w-' + i, { need }, {}));
      add('face words', 'face-other-ask', { ask: 'no-such-ask', need: 'Face sheet needed.' }, {}); SAYS_YES.push('face-other-ask');
      add('face words', 'denial-7003-8001', { need: 'The insurance card is needed.' }, { denial_id: 'denials' }); SAYS_YES.push('denial-7003-8001');   // the words come before a denial id, too
      // the ask that means no: the words are not read, the other rules file the card
      add('face no', 'face-no-0', { ask: NO, need: 'Face sheet needed.' }, { by_ask: cats.by_ask[NO] });
      add('face no', 'face-no-1', { ask: NO.toUpperCase(), need: 'Member ID needed' }, { by_ask: cats.by_ask[NO] });
      add('face no', 'denial-7002-8001', { ask: NO, need: 'The insurance card is needed.' }, { by_ask: cats.by_ask[NO], denial_id: 'denials' });
      SAYS_NO.push('face-no-0', 'face-no-1', 'denial-7002-8001');
      // the nine cases LIST-RULE 2 was written with (12/7/2026): the list each must be under is written out here, not worked out
      const NINE = [
        ['denial-9001-0001', { ask: 'facesheet', need: 'DENIAL ($120, v1, DOS 2026-11-28): invented' }, 'insurance'],          // an ask for a face sheet beats a DENIAL label and a denial id
        ['nine-2', { need: 'Face sheet needed for the 11/20 visit.' }, 'insurance'],                                             // no ask: the words say it
        ['nine-3', { need: 'Your call: write off or appeal?' }, 'questions'],                                                   // a decision by its opening words
        ['denial-9001-0004', { ask: 'decision', need: 'AUTHORIZATION ($80.5, v1, DOS 2026-11-29): paste the authorization' }, 'insurance'],   // the work queue's card: it asks for a decision, its label files it
        ['denial-9001-0005', { ask: 'decision', need: 'WHICH SECONDARY ($80.5, v1): invented' }, 'questions'],
        ['denial-9001-0006', { ask: 'decision', need: 'SOME NEW LABEL ($80.5, v1): invented' }, 'denials'],                      // a label the file does not know: the id files it
        ['some-card-denials', { need: '' }, 'denials'],                                                                         // an id that ends -denials
        ['nine-8', { ask: 'decision', need: '' }, 'questions'],                                                                 // no id, no label, a decision: the default list
        ['denial-9001-0009', { ask: 'facesheet', need: 'Face sheet needed.', cat: 'questions' }, 'questions']];                 // the card's own list wins
      NINE.forEach(([id, o, list]) => add('nine', id, o, list));
      // a denial card id - the work queue's denial-<chart>-<visit>, or one that ends -denials - and ids that only look like one
      for (const id of ['denial-1001-2002', 'denial-12x4-77', 'x-denials', 'work-queue-denials']) add('denial id', id, { need: 'no label here' }, { denial_id: 'denials' });
      for (const id of ['denial-1001', 'denial-1001-2002-b', 'xdenial-1001-2002', 'denial-abc-1', 'DENIAL-1001-2002', 'denial-1001-20y2', '-denials', 'some-card-denials-2', 'some-card-Denials', 'some-card-denial'])
        add('near id', id, { need: 'no label here' }, {});
      // EVERY label of by_label: before a colon, before a bracket, through untidy spacing - and against an ask that says another list
      LAB.forEach(([l, list], i) => {
        add('label', 'lab-' + i + '-colon', { need: l + ': invented' }, { by_label: list });
        add('label', 'lab-' + i + '-bracket', { need: l + ' (invented) and more words' }, { by_label: list });
        add('spacing', 'lab-' + i + '-spaced', { need: ' \t' + l.replace(/ /g, '   ') + '  : invented' }, { by_label: list });
        const a = askNotIn(list);
        if (a) add('two rules', 'lab-' + i + '-ask', { need: l + ': invented', ask: a }, { by_label: list, by_ask: cats.by_ask[a] });
        // the work queue's own cards: a denial card id, a label, the ask that means no - the label files them, not the id
        add('two rules', 'denial-3004-' + (5001 + i), { need: l + ' ($80.5, v1, DOS 2026-11-29): invented', ask: NO }, { by_label: list, by_ask: cats.by_ask[NO], denial_id: 'denials' });
      });
      // EVERY ask of by_ask: alone, in capitals with spaces round it, and under capitals the file does not list
      ASK.forEach(([a, list], i) => {
        add('ask', 'ask-' + i, { ask: a, need: 'no label here' }, { by_ask: list });
        add('ask', 'ask-' + i + '-case', { ask: '  ' + a.toUpperCase() + ' ', need: 'no label here' }, { by_ask: list });
        add('ask', 'ask-' + i + '-odd-label', { ask: a, need: UNKNOWN + ': invented' }, { by_ask: list });
      });
      // a denial card id whose label and ask both say another list - and one whose label the file does not know
      const l1 = labelNotIn('denials'), a1 = askNotIn('denials');
      add('two rules', 'denial-3003-4004', Object.assign({ need: (l1 || UNKNOWN) + ': invented' }, a1 ? { ask: a1 } : {}), { denial_id: 'denials', by_label: l1 && cats.by_label[l1], by_ask: a1 && cats.by_ask[a1] });
      add('two rules', 'denial-3003-4005', { need: UNKNOWN + ' ($80.5, v1): invented', ask: NO }, { denial_id: 'denials', by_ask: cats.by_ask[NO] });
      // nothing answers: the default list
      const lx = labelNotIn(DEFAULT) || (LAB[0] || [UNKNOWN])[0];                             // a label of another list than the default
      add('default', 'plain-1', { need: 'no label and no ask' }, {});
      add('default', 'plain-2', { need: '' }, {});
      add('default', 'plain-3', { need: UNKNOWN + ': capitals the file does not list' }, {});
      add('default', 'plain-4', { need: 'no label here', ask: 'no-such-ask' }, {});
      add('default', 'plain-5', { need: lx.toLowerCase() + ': small letters are not a label' }, {});
      add('default', 'plain-6', { need: lx + ' with neither a colon nor a bracket after it' }, {});
      add('default', 'plain-7', { need: 'see ' + lx + ': the label is not at the start' }, {});
      // the card's own cat field, against a face-sheet ask, an id, a label and an ask that all say another list
      LISTS.forEach((c, i) => {
        const l = labelNotIn(c), a = askNotIn(c), other = Object.assign({ need: (l || UNKNOWN) + ': invented' }, a ? { ask: a } : {});
        add('cat', 'denial-5005-' + (6001 + i), Object.assign({ cat: c }, other), c);
        add('cat', 'cat-' + i + '-case', Object.assign({ cat: '  ' + c.toUpperCase() + ' ' }, other), c);
        add('cat', 'cat-' + i + '-alone', { cat: c, need: 'no label here' }, c);
        add('cat', 'cat-' + i + '-face', { cat: c, ask: YES, need: 'Face sheet needed.' }, c);
      });
      [['all'], ['no-such-list'], [''], [7], [null], [true], [{ insurance: 1 }], [['insurance']]].forEach(([v], i) =>
        add('bad cat', 'badcat-' + i, { cat: v, need: lx + ': invented' }, { by_label: cats.by_label[lx] }));
      // an ask or a need that is not text - a list, an object, a number - answers no rule (the dashboard reads it the same way), so
      // the card goes where the other rules send it. An object stored in `ask` once stopped the whole list from drawing.
      const ax = askNotIn(DEFAULT) || 'no-such-ask';                                          // an ask of another list than the default
      [[ax], { toString: 'x' }, { ask: ax }, 7, true, [YES]].forEach((v, i) => { add('not text', 'oddask-' + i, { ask: v, need: 'no label here' }, {}); SAYS_NO.push('oddask-' + i); });
      [[lx + ': invented'], 7, ['Face sheet needed.']].forEach((v, i) => { add('not text', 'oddneed-' + i, { need: v }, {}); SAYS_NO.push('oddneed-' + i); });
      add('not text', 'oddask-words', { ask: { a: 1 }, need: 'Face sheet needed.' }, {}); SAYS_YES.push('oddask-words');     // an ask that is not text is no ask: the words decide
      add('not text', 'oddneed-ask', { ask: YES, need: 7 }, {}); SAYS_YES.push('oddneed-ask');                              // the ask is text and means yes, whatever the need is

      const t = await open({ docs, files: [], pageSize: 5 });
      await t.ready(Object.keys(want).length);
      // where the page shows each card: every list in turn under the chip Everything, then the All tab
      const where = {}; await t.chip('all');
      for (const c of LISTS) { await t.tab(c); for (const id of await t.shown()) (where[id] = where[id] || []).push(c); }
      await t.tab('all'); const all = await t.shown(), ids = Object.keys(want);
      const filed = (name, g) => { const w = (groups[g] || []).filter(id => !same(where[id], [want[id]])).map(id => ({ card: id, want: want[id], shown: where[id] || [] })); check(name, w.length === 0, w.slice(0, 8)); };
      check('10. the category file names the three lists the dashboard links to (#insurance, #denials, #questions), and its default is one of its lists',
        ['insurance', 'denials', 'questions'].every(c => LISTS.includes(c)) && LISTS.includes(DEFAULT) && !LISTS.includes('all'), { order: LISTS, default: DEFAULT });
      filed('10. the card\'s own cat field wins over the face-sheet test, its id, its label and its ask - for each list, in any case', 'cat');
      filed('10. a cat that names no list is ignored: the other rules file the card', 'bad cat');
      // the face-sheet test. First the test's own reading of it: of the cases as they are written, and against the e-mail's helper itself
      const faceOf = id => isFace(docs['items/' + id]);
      const asWritten = WORDS.filter(([, yes], i) => faceOf('face-w-' + i) !== yes).map(([need]) => need.slice(0, 60)).concat(SAYS_YES.filter(id => !faceOf(id)), SAYS_NO.filter(faceOf));
      check('10. the face-sheet test as this test reads it out of the file says of every case what the case was written to be: ' + WORDS.length + ' invented needs (each word of the vocabulary and its near misses, '
        + 'the opening words of a decision, the status prefix dropped, only the first sentence, a long text cut) and ' + (SAYS_YES.length + SAYS_NO.length) + ' cards by their ask',
        asWritten.length === 0 && LISTS.includes(FS.list) && WORDS.filter(([, yes]) => yes).length >= 20 && WORDS.filter(([, yes]) => !yes).length >= 20 && SAYS_YES.length >= 10 && SAYS_NO.length >= 10, asWritten);
      const textNeed = ids.filter(id => typeof docs['items/' + id].need === 'string');
      const hp = spawnSync('python3', ['-B', '-c', 'import json, sys\nsys.path.insert(0, sys.argv[1])\nimport facesheets_needed as fn\nprint(json.dumps([fn.kind_of(c) == "facesheet" for c in json.load(sys.stdin)]))',
        path.join(ROOT, 'scripts', 'helpers')], { input: JSON.stringify(textNeed.map(id => docs['items/' + id])), encoding: 'utf8' });
      let helper = null; try { helper = JSON.parse(hp.stdout); } catch (e) { helper = null; }
      const apart = Array.isArray(helper) && helper.length === textNeed.length ? textNeed.filter((id, i) => helper[i] !== faceOf(id)) : ['the helper did not answer: ' + String(hp.error || hp.stderr || '').slice(0, 300)];
      check('10. ... and that reading is the evening e-mail\'s own: scripts/helpers/facesheets_needed.py, asked about every card here whose need is a text (' + textNeed.length + ' cards), counts as a face sheet exactly the cards this test does',
        apart.length === 0 && textNeed.length >= 200 && helper.filter(Boolean).length >= 35 && helper.filter(v => !v).length >= 150, { apart: apart.slice(0, 8), cards: textNeed.length });
      filed('10. a card that asks for a face sheet (ask "' + YES + '", in any capitals) is under ' + TITLE[FS.list] + ' whatever its label and its id say - with blanks round it the ask is not that ask (the e-mail does not trim it) and the other rules file the card', 'face ask');
      filed('10. any other ask leaves it to the words of the need\'s first sentence, read as the e-mail reads them - on a card with a denial id as well', 'face words');
      filed('10. the ask "' + NO + '" means no: the words are not read, and the other rules file the card', 'face no');
      filed('10. the nine cases LIST-RULE 2 was written with are each under the list written next to them (' + NINE.map(([, , l]) => l).join(', ') + ')', 'nine');
      filed('10. a denial card id - denial-<chart>-<visit>, or an id that ends -denials - files the card under Denials when nothing else places it', 'denial id');
      filed('10. an id that only looks like one does not', 'near id');
      filed('10. EVERY label of by_label files its card under the list the file names - before a colon and before a bracket (' + LAB.length + ' labels)', 'label');
      filed('10. a label is read through untidy spacing', 'spacing');
      filed('10. EVERY ask of by_ask files its card under the list the file names, in any case (' + ASK.length + (ASK.length === 1 ? ' ask)' : ' asks)'), 'ask');
      filed('10. where two rules answer, the one earlier in the file\'s rule_order wins (' + RULE.join(', then ') + ') - so a work-queue card, which always carries a denial id and asks for a decision, goes where its label says', 'two rules');
      filed('10. a card none of the rules answers goes to the default list (' + DEFAULT + ')', 'default');
      filed('10. an ask or a need that is not text (a list, an object, a number) answers no rule - the card is filed by the others, and the page still draws', 'not text');
      check('10. every card is under exactly one list, and the All tab shows every card', ids.every(id => (where[id] || []).length === 1) && same(all, ids.slice().sort()), { cards: ids.length, all: all.length });
      const unread = await t.page.evaluate(ps => ps.map(([p, f]) => { try { new RegExp(p, f); return ''; } catch (e) { return String(e); } }).filter(Boolean),
        [[cats.denial_id, ''], [cats.label_pattern, ''], [FS.words_yes.pattern, 'iu'], [FS.words_no.pattern, 'iu'], [HD.prefix.pattern, 'giu'], ['^(?:' + HD.first_sentence.pattern + ')', 'u']]);
      check('10. the file\'s six patterns are ones a browser reads too - the four of the face-sheet test also when it counts whole characters (the dashboard reads the same file in Python, its database question in PostgreSQL)', unread.length === 0, unread);
      check('no script error on the page (the lists)', t.errors.length === 0, t.errors);
      await t.close();
    }
    // ---------- 11: the number on each tab, the chips inside a tab, the tiles whatever the tab
    {
      const said = (who, msAgo) => ({ who, text: 'invented', at: iso(msAgo) });
      const docs = { 'meta/drive_sync': REG0,
        'items/i1': into('insurance', { status: 'william', amount: 100 }),                                                                 // he never touched it: new for him
        'items/i2': into('insurance', { status: 'william', amount: '$315.00', notes: [said('Claude', 3 * D), said('William', 2 * D)] }),   // his word is the latest: not new
        'items/i3': into('insurance', { status: 'claude', amount: 40 }),
        'items/i4': into('insurance', { status: 'done', amount: 999 }),
        'items/i5': into('insurance', { status: 'william', amount: 0, notes: [said('William', 3 * D), said('Claude', 1 * D)] }),           // Claude spoke after him: new
        'items/d1': into('denials', { status: 'william', amount: 1250 }),
        'items/d2': into('denials', { status: 'claude', amount: 10 }),
        'items/q1': into('questions', { status: 'william', amount: 0 }),
        'items/q2': into('questions', { status: 'done', amount: 5 }) };
      const t = await open({ docs, files: [], pageSize: 5 });
      await t.ready(9);
      const nums = async () => { const o = {}; for (const c of TABS) o[c] = await t.num(c); return o; };
      const n0 = await nums(), TILES = ['5', 'Your turn · $1,665 · 4 new', '2', '$1,715', '2'];
      check('11. each tab carries the cards on his turn in its list with their dollars (an amount typed as text is counted)', n0.insurance === '3 · $415' && n0.denials === '1 · $1,250', n0);
      check('11. a list whose cards on his turn carry no dollars shows the count alone', n0.questions === '1', n0);
      check('11. the All tab repeats the Your turn tile: every card on his turn, every dollar', n0.all === '5 · $1,665', n0);
      check('11. the four tiles count the whole board, as they did before the tabs', same(await t.tiles(), TILES), await t.tiles());
      const WANT = {
        insurance: { william: 'i1 i2 i5', new: 'i1 i5', open: 'i1 i2 i3 i5', claude: 'i3', done: 'i4', all: 'i1 i2 i3 i4 i5' },
        denials: { william: 'd1', new: 'd1', open: 'd1 d2', claude: 'd2', done: '', all: 'd1 d2' },
        questions: { william: 'q1', new: 'q1', open: 'q1', claude: '', done: 'q2', all: 'q1 q2' },
        all: { william: 'd1 i1 i2 i5 q1', new: 'd1 i1 i5 q1', open: 'd1 d2 i1 i2 i3 i5 q1', claude: 'd2 i3', done: 'i4 q2', all: 'd1 d2 i1 i2 i3 i4 i5 q1 q2' } };
      const got = {}, tilesMoved = [], numsMoved = [];
      for (const c of Object.keys(WANT)) {
        got[c] = {}; await t.tab(c);
        for (const f of Object.keys(WANT[c])) {
          await t.chip(f); got[c][f] = (await t.shown()).join(' ');
          if (!same(await t.tiles(), TILES)) tilesMoved.push(c + '/' + f);
          if (!same(await nums(), n0)) numsMoved.push(c + '/' + f);
        }
      }
      check('11. the chips filter INSIDE the Insurance tab: Your turn / New for you / Open / Claude\'s turn / Done / Everything', same(got.insurance, WANT.insurance), got.insurance);
      check('11. ... and inside Denials and inside Billing Questions', same(got.denials, WANT.denials) && same(got.questions, WANT.questions), [got.denials, got.questions]);
      check('11. the All tab under each chip shows what the board showed before the tabs', same(got.all, WANT.all), got.all);
      check('11. the tiles read the same on every tab and under every chip', tilesMoved.length === 0, tilesMoved);
      check('11. the numbers on the tabs do not move with the chip or the tab', numsMoved.length === 0, numsMoved);
      await t.tab('insurance'); await t.chip('claude'); await t.tab('denials');
      const pressed = await t.page.evaluate(() => [...document.querySelectorAll('.chip[aria-pressed=true]')].map(b => b.dataset.f).join('+'));
      check('11. the chosen chip stays chosen when the tab changes', pressed === 'claude' && (await t.shown()).join(' ') === 'd2', [pressed, await t.shown()]);
      await t.tab('insurance'); await t.chip('all');
      const order = await t.page.evaluate(() => [...document.querySelectorAll('#list article.item')].map(a => a.id.slice(3)).join(' '));
      check('11. inside a tab the cards keep the board\'s order (A to Z by patient, then the larger dollars first)', order === 'i4 i2 i1 i3 i5', order);
      await t.put('items/d3', into('denials', { status: 'william', amount: 50 })); await t.ready(10);
      const n1 = await nums(), w1 = await t.text('#n-william');
      check('11. a card that arrives while the page is open moves the number on its tab, on the All tab and on the tile together', n1.denials === '2 · $1,300' && n1.all === '6 · $1,715' && n1.insurance === n0.insurance && n1.questions === n0.questions && w1 === '6', [n1, w1]);
      check('no script error on the page (the tabs)', t.errors.length === 0, t.errors);
      await t.close();
    }
    // ---------- 12: links that name a tab - when the page opens, while it is open, and the link a chosen tab writes
    {
      const LOAD = { '': ['insurance', 'i1', ''], '#': ['insurance', 'i1', ''],
        '#insurance': ['insurance', 'i1', '#insurance'], '#denials': ['denials', 'd1', '#denials'], '#questions': ['questions', 'q1', '#questions'], '#all': ['all', 'd1 i1 q1', '#all'],
        '#DENIALS': ['denials', 'd1', '#DENIALS'],
        '#no-such-tab': ['insurance', 'i1', '#no-such-tab'], '#settings': ['insurance', 'i1', '#settings'], '#denials/more': ['insurance', 'i1', '#denials/more'] };
      const got = {}; let errs = 0;
      for (const h of Object.keys(LOAD)) {
        const t = await open({ docs: three(), files: [], pageSize: 5, hash: h }); await t.ready(3);
        got[h] = [await t.sel(), (await t.shown()).join(' '), await t.hash()]; errs += t.errors.length; await t.close();
      }
      const holds = hs => hs.every(h => same(got[h], LOAD[h])), seen = hs => hs.map(h => [h, got[h]]);
      check('12. with no link the board opens on Insurance', holds(['', '#']), seen(['', '#']));
      check('12. the links #insurance, #denials, #questions and #all each open their tab', holds(['#insurance', '#denials', '#questions', '#all']), seen(['#insurance', '#denials', '#questions', '#all']));
      check('12. a link typed in capitals opens its tab too', holds(['#DENIALS']), seen(['#DENIALS']));
      check('12. a hash that names no tab is ignored: the board opens on Insurance, and the hash is left as it came', holds(['#no-such-tab', '#settings', '#denials/more']) && errs === 0, seen(['#no-such-tab', '#settings', '#denials/more']));
      const t = await open({ docs: three(), files: [], pageSize: 5 }); await t.ready(3);
      const walk = [];
      for (const h of ['#denials', '#questions', '#all', '#no-such-tab', '#insurance', '#settings', '#QUESTIONS']) { await t.go(h); walk.push([h, await t.sel(), (await t.shown()).join(' ')]); }
      check('12. while the page is open a link that names a tab chooses it, and one that names none changes nothing',
        same(walk, [['#denials', 'denials', 'd1'], ['#questions', 'questions', 'q1'], ['#all', 'all', 'd1 i1 q1'], ['#no-such-tab', 'all', 'd1 i1 q1'], ['#insurance', 'insurance', 'i1'], ['#settings', 'insurance', 'i1'], ['#QUESTIONS', 'questions', 'q1']]), walk);
      const back0 = await t.page.evaluate(() => history.length);
      await t.tab('denials'); const h1 = await t.hash(); await t.tab('all'); const h2 = await t.hash(), back1 = await t.page.evaluate(() => history.length);
      check('12. choosing a tab writes its name into the link', h1 === '#denials' && h2 === '#all' && (await t.sel()) === 'all', [h1, h2]);
      check('12. ... without adding a step for the Back button', back1 === back0, [back0, back1]);
      await t.page.reload(); await t.ready(3);
      check('12. ... so a reload opens the same list', (await t.sel()) === 'all' && (await t.hash()) === '#all' && (await t.shown()).join(' ') === 'd1 i1 q1', [await t.sel(), await t.hash()]);
      check('no script error on the page (the links)', t.errors.length === 0, t.errors);
      await t.close();
      const r = await open({ docs: three(), files: [], pageSize: 5, refuseReplaceState: true }); await r.ready(3);
      await r.tab('questions');
      const asked = await r.page.evaluate(() => window.__refused || 0), after = [await r.sel(), (await r.shown()).join(' '), await r.hash()];
      check('12. where the browser refuses to rewrite the link, the tab still changes, the link stays as it was and nothing breaks', asked > 0 && same(after, ['questions', 'q1', '']) && r.errors.length === 0, { asked, after, errors: r.errors });
      await r.close();
      // ---- a link that names a tab also brings the tab row to the top of the window. The row sits about a screen down the page -
      // more on a phone - so a link from the dashboard chose the right tab and showed the header, with nothing on screen saying
      // which list was open. A tall board: eight cards on his turn in every list.
      const tall = () => { const d = { 'meta/drive_sync': REG0 }; LISTS.forEach((c, k) => { for (let i = 1; i <= 8; i++) d['items/t' + k + '-' + i] = into(c, { status: 'william', amount: i, why: 'invented' }); }); return d; };
      const NT = LISTS.length * 8, PHONE = { width: 390, height: 844 };
      // in view: the row within the top 120 px of the window, all of it on screen, the chosen tab's middle its own, nothing lying over it
      const inView = r => !!r && r.top >= 0 && r.top <= 120 && r.bottom <= r.window && r.hit && r.clear;
      const landed = {}; let errs2 = 0;
      for (const [h, vp] of [['#insurance'], ['#denials'], ['#questions'], ['#all'], ['#DENIALS'], ['#insurance', { width: 1280, height: 600 }], ['#denials', PHONE], ['#all', PHONE]]) {
        const t = await open(Object.assign({ docs: tall(), files: [], pageSize: 5, hash: h }, vp ? { viewport: vp } : {})); await t.ready(NT);
        landed[h + (vp ? ' in a window ' + vp.width + ' x ' + vp.height : '')] = await t.row(); errs2 += t.errors.length; await t.close();
      }
      check('12. a link that names a tab also brings the tab row to the top of the window with the chosen tab in full view - on a desktop, in a low window and on a phone', Object.values(landed).every(inView) && errs2 === 0, landed);
      const still = {};
      for (const h of ['', '#no-such-tab']) { const t = await open({ docs: tall(), files: [], pageSize: 5, hash: h }); await t.ready(NT); still[h || '(no link)'] = await t.scrolled(); await t.close(); }
      check('12. ... a plain open, and a hash that names no tab, leave the page at its top', Object.values(still).every(y => y === 0), still);
      const o = await open({ docs: tall(), files: [], pageSize: 5 }); await o.ready(NT);
      await o.go('#insurance'); const sameTab = await o.row();                                 // the link of the tab that is open already
      await o.page.evaluate(() => window.scrollTo(0, 0)); await o.go('#questions'); const otherTab = await o.row();
      check('12. ... while the page is open such a link brings the row up too - also the link of the tab that is open already', inView(sameTab) && inView(otherTab) && (await o.sel()) === 'questions', { sameTab, otherTab });
      // from a place where the row is on screen (so a key can be pressed on it): nothing else moves the page
      await o.page.evaluate(() => { const y = document.querySelector('#tabs').getBoundingClientRect().top + scrollY; window.scrollTo(0, Math.max(0, y - 300)); });
      const y0 = await o.scrolled(), moved = {};
      await o.go('#no-such-tab'); moved['a hash that names no tab'] = (await o.scrolled()) - y0;
      await o.tab('denials'); moved['a click on a tab'] = (await o.scrolled()) - y0;
      await o.page.focus('#tab-denials', { timeout: 3000 }).catch(() => {}); await o.page.keyboard.press('ArrowRight'); moved['an arrow key'] = (await o.scrolled()) - y0;
      await o.chip('open'); moved['a chip'] = (await o.scrolled()) - y0;
      check('12. ... a click on a tab, the arrow keys, a chip and a hash that names no tab never move the page', y0 > 0 && Object.values(moved).every(d => d === 0) && (await o.sel()) === 'questions' && o.errors.length === 0, { from: y0, moved, tab: await o.sel() });
      await o.close();
      const once = await open({ docs: tall(), files: [], pageSize: 5, hash: '#denials' }); await once.ready(NT);
      await once.page.evaluate(() => window.scrollTo(0, 0));
      await once.put('items/late', into('denials', { status: 'william' })); await once.ready(NT + 1);
      const afterCard = await once.scrolled();
      check('12. ... and it happens once: a card that arrives later does not move the page again', afterCard === 0, afterCard);
      await once.close();
      // the store has not answered yet: the page is too short to scroll, so the link waits for the cards
      const w1 = await open({ docs: tall(), files: [], pageSize: 5, hash: '#questions', holdItems: true });
      const early1 = await w1.scrolled(); await w1.page.evaluate(() => window.__release()); await w1.ready(NT); const late1 = await w1.row();
      const w2 = await open({ docs: tall(), files: [], pageSize: 5, holdItems: true });
      await w2.go('#denials'); const early2 = await w2.scrolled(); await w2.page.evaluate(() => window.__release()); await w2.ready(NT); const late2 = await w2.row();
      check('12. ... it waits for the cards: nothing moves while the board store has not answered, the row comes up when it has (link at the start, or pressed meanwhile)',
        early1 === 0 && early2 === 0 && inView(late1) && inView(late2) && w1.errors.length === 0 && w2.errors.length === 0, { early1, late1, early2, late2 });
      await w1.close(); await w2.close();
    }
    // ---------- 13: a real tab row - for the keyboard, for a screen reader, for a finger, on a phone
    {
      const docs = { 'meta/drive_sync': REG0, 'items/i1': into('insurance', { status: 'william', amount: 1234 }), 'items/d1': into('denials', { status: 'william', amount: 25300 }), 'items/q1': into('questions', { status: 'william', amount: 118000 }) };
      const t = await open({ docs, files: [], pageSize: 5 }); await t.ready(3);
      const row = (await t.page.evaluate(() => { const r = document.querySelector('#tabs'), l = document.querySelector('#list'); return !r || !l ? null : {
        role: r.getAttribute('role'), label: r.getAttribute('aria-label') || '', panel: l.getAttribute('role'), by: l.getAttribute('aria-labelledby'),
        tabs: [...r.children].map(b => ({ tag: b.tagName, type: b.getAttribute('type'), role: b.getAttribute('role'), id: b.id, name: b.dataset.tab, title: (b.querySelector('.tl') || {}).textContent, sel: b.getAttribute('aria-selected'), stop: b.tabIndex, panel: b.getAttribute('aria-controls'), says: b.textContent })) }; })) || { tabs: [] };
      check('13. the row is a tablist of buttons: the file\'s lists in the file\'s order under the file\'s titles, then All',
        row.role === 'tablist' && !!row.label && same(row.tabs.map(b => b.name), TABS) && same(row.tabs.map(b => b.title), LISTS.map(c => TITLE[c]).concat(['All'])) && row.tabs.every(b => b.tag === 'BUTTON' && b.type === 'button' && b.role === 'tab' && b.id === 'tab-' + b.name), row);
      check('13. one tab is selected and is the only tab stop; the card list is its panel',
        row.tabs.every(b => b.sel === (b.name === 'insurance' ? 'true' : 'false') && b.stop === (b.name === 'insurance' ? 0 : -1) && b.panel === 'list') && row.panel === 'tabpanel' && row.by === 'tab-insurance', row);
      const ins = row.tabs.find(b => b.name === 'insurance') || {};
      check('13. a tab reads out whole: its title, then what its number counts', ins.says === TITLE.insurance + ', on your turn: 1 · $1,234', ins.says);
      const keys = ['ArrowRight', 'ArrowRight', 'ArrowRight', 'ArrowRight', 'ArrowLeft', 'Home', 'End', 'ArrowLeft', 'x'], n = TABS.length; let i = TABS.indexOf('insurance');
      const wantWalk = keys.map(k => { i = k === 'ArrowRight' ? (i + 1) % n : k === 'ArrowLeft' ? (i + n - 1) % n : k === 'Home' ? 0 : k === 'End' ? n - 1 : i; return ['tab-' + TABS[i], 'tab-' + TABS[i], 'tab-' + TABS[i], '#' + TABS[i]].join(' '); });
      await t.page.focus('#tab-insurance', { timeout: 3000 }).catch(() => {}); const walk = [];
      for (const k of keys) { await t.page.keyboard.press(k); walk.push(await t.page.evaluate(() => [document.activeElement.id, (document.querySelector('#tabs [aria-selected=true]') || {}).id, (document.querySelector('#list') || document.body).getAttribute('aria-labelledby'), location.hash].join(' '))); }
      check('13. the arrow keys move along the row and choose as they go, round the ends; Home and End jump to the ends; any other key is left alone', same(walk, wantWalk), walk);
      await t.put('items/i2', into('insurance', { status: 'william', amount: 1 })); await t.ready(4);
      const held = await t.page.evaluate(() => document.activeElement.id);
      check('13. the tab in use keeps the focus when the store changes under it (the cards are redrawn, the row is not)', held === 'tab-' + TABS[i], held);
      // the row in a window of a given size. rows: how many lines the four tabs take; widest / narrowest: their widths; stacked: in how
      // many tabs the number sits UNDER the title (in the others it sits beside it)
      const sizeAt = async (w, h) => { await t.page.setViewportSize({ width: w, height: h });
        return t.page.evaluate(() => { const bs = [...document.querySelectorAll('#tabs [role=tab]')], r = bs.map(b => b.getBoundingClientRect()), d = document.documentElement;
          const under = b => { const a = b.querySelector('.tl'), n = b.querySelector('.tn'); return !!a && !!n && n.getBoundingClientRect().top >= a.getBoundingClientRect().bottom - 1; };
          return { screen: d.clientWidth, page: d.scrollWidth, lowest: Math.floor(Math.min(...r.map(x => x.height))), left: Math.floor(Math.min(...r.map(x => x.left))), right: Math.ceil(Math.max(...r.map(x => x.right))), spilling: bs.filter(b => b.scrollWidth > b.clientWidth + 1).length,
            rows: new Set(r.map(x => Math.round(x.top))).size, widest: Math.round(Math.max(...r.map(x => x.width))), narrowest: Math.round(Math.min(...r.map(x => x.width))), stacked: bs.filter(under).length }; }); };
      const sizes = []; for (const [w, h] of [[1280, 800], [390, 800], [320, 640]]) sizes.push(await sizeAt(w, h));
      check('13. every tab is at least 44 px tall - room for a finger - on a desktop and on a phone', sizes.every(s => s.lowest >= 44), sizes);
      check('13. on a phone (390 and 320 px wide) the row wraps inside the screen: no tab sticks out and the page does not scroll sideways', sizes.every(s => s.left >= 0 && s.right <= s.screen && s.page <= s.screen && s.spilling === 0), sizes);
      check('13. ... as two rows of two tabs of one width, every tab the same way up: its title over its number', sizes.slice(1).every(s => s.rows === 2 && s.widest - s.narrowest <= 1 && s.stacked === TABS.length), sizes.slice(1));
      // between a phone and a desktop the last tab used to wrap alone onto a second line
      const mid = []; for (const w of [900, 820, 761]) mid.push(await sizeAt(w, 800));
      check('13. between a phone and a desktop (761 to 900 px wide) the four tabs share ONE row as equal columns, inside the screen and tall enough to tap',
        mid.every(s => s.rows === 1 && s.widest - s.narrowest <= 1 && s.stacked === TABS.length && s.left >= 0 && s.right <= s.screen && s.spilling === 0 && s.lowest >= 44), mid);
      check('13. on a desktop the four tabs stand in one row, each number beside its title', sizes[0].rows === 1 && sizes[0].stacked === 0, sizes[0]);
      check('no script error on the page (the tab row)', t.errors.length === 0, t.errors);
      await t.close();
    }
    // ---------- 14: an empty list says so plainly, and names the lists that do hold cards
    {
      const docs = { 'meta/drive_sync': REG0, 'items/i1': into('insurance', { status: 'claude' }), 'items/d1': into('denials', { status: 'william' }), 'items/d2': into('denials', { status: 'william' }), 'items/q1': into('questions', { status: 'william' }) };
      const t = await open({ docs, files: [], pageSize: 5 }); await t.ready(4);
      // "N in <its title>" for the other lists, in the file's order - the line the page should write
      const line = (from, counts) => LISTS.filter(c => c !== from && counts[c]).map(c => counts[c] + ' in ' + TITLE[c]).join(', ');
      const links = (from, counts) => LISTS.filter(c => c !== from && counts[c]).map(c => '#' + c + ' ' + c);
      const e1 = await emptyOf(t), his = { denials: 2, questions: 1 };
      check('14. an empty list says so plainly: "No insurance cards on your turn."', !!e1 && e1.says === 'No insurance cards on your turn.', e1);
      check('14. ... and names the lists that do hold cards, each one a link to its tab', !!e1 && e1.line === line('insurance', his) && same(e1.links, links('insurance', his)), e1);
      await t.page.setViewportSize({ width: 390, height: 800 });
      const tap = await t.page.evaluate(() => [...document.querySelectorAll('#list .elsewhere a')].map(a => { const c = getComputedStyle(a); return { tall: Math.floor(a.getBoundingClientRect().height), left: c.paddingLeft, right: c.paddingRight }; }));
      await t.page.setViewportSize({ width: 1280, height: 720 });
      check('14. ... on a phone each of these links is tall enough for a finger (44 px), with no gap between its words and the comma after them', tap.length === 2 && tap.every(x => x.tall >= 44 && x.left === '0px' && x.right === '0px'), tap);
      await t.page.evaluate(() => { window.__samePage = true; });
      const clicked = await t.page.click('#list .elsewhere a[data-go="denials"]', { timeout: 3000 }).then(() => true, () => false);   // a real click: the link must be there to be hit
      const landed = await t.page.evaluate(() => [window.__samePage === true, document.activeElement.id, location.hash]);
      check('14. such a link opens its tab on the same page and hands the keyboard to the tab', clicked && same(landed, [true, 'tab-denials', '#denials']) && (await t.sel()) === 'denials' && (await t.shown()).join(' ') === 'd1 d2', [clicked, landed, await t.sel(), await t.shown()]);
      await t.tab('insurance'); await t.chip('done'); const eDone = await emptyOf(t);
      await t.chip('new'); const eNew = await emptyOf(t);
      await t.tab('denials'); await t.chip('claude'); const eClaude = await emptyOf(t);
      check('14. each chip has its own plain words - and no line of links when nothing waits in another list',
        same(eDone, { says: 'No insurance cards marked done.', line: '', links: [] })
        && same(eNew, { says: 'No new insurance cards — every one on your turn already has your latest word on it.', line: line('insurance', his), links: links('insurance', his) })
        && same(eClaude, { says: 'No denial cards on Claude\'s turn.', line: line('denials', { insurance: 1 }), links: links('denials', { insurance: 1 }) }), [eDone, eNew, eClaude]);
      check('no script error on the page (an empty list)', t.errors.length === 0, t.errors);
      await t.close();
      // a board with no card at all
      const b = await open({ docs: { 'meta/drive_sync': REG0 }, files: [], pageSize: 5 }); await b.ready(0);
      const bare = {};
      await b.tab('questions'); for (const f of ['william', 'open', 'all']) { await b.chip(f); bare[f] = await emptyOf(b); }
      await b.tab('all'); await b.chip('william'); bare.allTab = await emptyOf(b); await b.chip('new'); bare.allNew = await emptyOf(b);
      const zero = []; for (const c of TABS) zero.push(await b.num(c));
      check('14. on a board with no cards every tab reads 0 and each list says so, with nothing to point to',
        zero.every(z => z === '0') && same([bare.william, bare.open, bare.all], ['No billing questions on your turn.', 'No open billing questions.', 'No billing questions on the board.'].map(s => ({ says: s, line: '', links: [] }))), [zero, bare]);
      check('14. the All tab keeps the board\'s old words for an empty list',
        same([bare.allTab, bare.allNew], ['Nothing here.', 'Nothing new — every row on your turn already has your latest word on it.'].map(s => ({ says: s, line: '', links: [] }))) && b.errors.length === 0, [bare.allTab, bare.allNew]);
      await b.close();
    }
    // ---------- 15: a card typed into "Add a patient" is filed under Insurance
    {
      const t = await open({ docs: { 'meta/drive_sync': REG0, 'items/q1': card({ status: 'william', need: 'no label and no ask' }) }, files: [], pageSize: 5 }); await t.ready(1);
      const before = await t.keys(), n0 = await t.num('insurance'), tiles0 = await t.tiles();
      const typed = { '#a-name': 'added,card', '#a-dob': 'dob here', '#a-fac': 'Test Facility', '#a-amd': '0000', '#a-ins': 'ins here', '#a-need': 'new facesheet please' };
      for (const [s, v] of Object.entries(typed)) await t.page.fill(s, v);
      await t.page.evaluate(() => document.querySelector('#a-go').click());
      await t.page.waitForFunction(() => /Added/.test(document.querySelector('#a-status').textContent), null, { timeout: 10000 }).catch(() => {});
      await t.ready(2);
      const made = (await t.keys()).filter(k => k.startsWith('items/') && !before.includes(k)), id = made.length === 1 ? made[0].slice('items/'.length) : '', doc = (id && await t.get('items/' + id)) || {};
      check('15. a card typed into "Add a patient" says itself which list it belongs to: cat insurance', made.length === 1 && doc.cat === 'insurance', [made, doc.cat]);
      const said = await t.text('#a-status');
      check('15. ... and the form says where the card went: "Added to ' + TITLE.insurance + ' — Claude will pick it up."', said === 'Added to ' + TITLE.insurance + ' — Claude will pick it up.', said);
      const sorted = o => JSON.stringify(Object.keys(o).sort().map(k => [k, o[k]])), rest = Object.assign({}, doc); for (const k of ['cat', 'notes', 'updated', 'created']) delete rest[k];
      const asBefore = { patient: 'ADDED,CARD', dob: 'dob here', facility: 'Test Facility', amdid: '0000', mbi: 'ins here', insid: 'ins here', inscarrier: '', lastfac: 'Test Facility', lastdos: '', need: 'new facesheet please', why: 'Added by William on the board', amount: 0, status: 'claude' };
      const note = (Array.isArray(doc.notes) && doc.notes.length === 1 && doc.notes[0]) || {};
      check('15. ... and every other field is written as it was before, under an id made as before',
        sorted(rest) === sorted(asBefore) && note.who === 'William' && note.text === 'new facesheet please' && !!doc.created && note.at === doc.created && doc.updated === doc.created && /^added-card-[0-9a-z]+$/.test(id), [id, doc]);
      await t.chip('claude'); await t.tab('insurance'); const underIns = await t.shown();
      await t.chip('all'); const elsewhere = [];
      for (const c of LISTS.filter(c => c !== 'insurance')) { await t.tab(c); if ((await t.shown()).includes(id)) elsewhere.push(c); }
      check('15. the new card shows under Insurance (on Claude\'s turn) and under no other list - not the default list ' + DEFAULT, !!id && same(underIns, [id]) && elsewhere.length === 0, [underIns, elsewhere]);
      const tiles1 = await t.tiles(), n1 = await t.num('insurance');
      check('15. it waits on Claude: the Claude\'s turn tile counts it, the number on the Insurance tab (his turn) stays', n1 === n0 && n0 === '0' && Number(tiles1[2]) === Number(tiles0[2]) + 1 && tiles1[0] === tiles0[0], [n0, n1, tiles0, tiles1]);
      check('no script error on the page (the form)', t.errors.length === 0, t.errors);
      await t.close();
    }
    // ---------- 16: the copy of the category file inside the page IS the file - checked with the tool that makes the copy
    {
      const py = (...args) => { const r = spawnSync('python3', [EMBED, ...args], { encoding: 'utf8' }); return { ends: r.status, says: String(r.stdout || '').replace(/\n$/, ''), err: (r.error ? String(r.error) + ' ' : '') + String(r.stderr || '').slice(0, 300) }; };
      const oneLine = r => r.says.length > 0 && r.says.split('\n').length === 1;
      const S = '/*IRB_CATEGORIES_START*/', E = '/*IRB_CATEGORIES_END*/', fileText = fs.readFileSync(CAT_FILE, 'utf8');
      const real = py('--check', '--page', PAGE);
      check('16. the page carries the category file as it is now: python3 boards/embed_categories.py --check ends 0', real.ends === 0, real);
      const m = (tpl.split(S).length === 2 && tpl.split(E).length === 2 ? tpl.split(S)[1].split(E)[0] : '').match(/^\s*const IRB_CATEGORIES=([\s\S]*);\s*$/);
      let copy = null; try { copy = m ? JSON.parse(m[1]) : null; } catch (e) { copy = null; }
      check('16. ... read back out of the page, the copy is the file character for character', !!m && m[1] === fileText.trim() && same(copy, cats), m ? { copy: m[1].length, file: fileText.trim().length } : 'the two markers were not found once each');
      // throwaway copies of the page and of the file: a rule changed WITHOUT the tool - the file's first ask now goes to another list
      const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'irb-embed-')), page2 = path.join(dir, 'page.html'), map2 = path.join(dir, 'map.json');
      const changed = JSON.parse(fileText), ask0 = Object.keys(changed.by_ask)[0], was = changed.by_ask[ask0], now = LISTS.find(c => c !== was);
      changed.by_ask[ask0] = now;
      fs.writeFileSync(page2, tpl); fs.writeFileSync(map2, JSON.stringify(changed, null, 2) + '\n');
      const c1 = py('--check', '--page', page2, '--map', map2);
      check('16. a category file changed without the tool FAILS the check: it ends 1 with one line and changes nothing', c1.ends === 1 && oneLine(c1) && /does NOT carry/.test(c1.says) && fs.readFileSync(page2, 'utf8') === tpl, c1);
      const w1 = py('--page', page2, '--map', map2), tpl2 = fs.readFileSync(page2, 'utf8'), c2 = py('--check', '--page', page2, '--map', map2);
      check('16. run without --check the tool rewrites the copy - between its two markers only - and the check passes again',
        w1.ends === 0 && oneLine(w1) && tpl2 !== tpl && tpl2.split(S)[0] === tpl.split(S)[0] && tpl2.split(E)[1] === tpl.split(E)[1] && c2.ends === 0, [w1, c2]);
      // the page files its cards by the copy it carries: under the changed copy the same card moves
      const wrapped2 = path.join(dir, 'board.html');
      fs.writeFileSync(wrapped2, '<!doctype html><html><head><meta charset=utf8></head><body>' + tpl2 + '</body></html>');
      const t = await open({ docs: { 'meta/drive_sync': REG0, 'items/a1': card({ ask: ask0, need: 'no label here' }) }, files: [], pageSize: 5, wrapped: wrapped2 }); await t.ready(1);
      await t.chip('all'); await t.tab(now); const inNow = await t.shown(); await t.tab(was); const inWas = await t.shown();
      check('16. the page files its cards by the copy it carries: with the changed copy the card moves to the other list', same(inNow, ['a1']) && inWas.length === 0 && t.errors.length === 0, { ask: ask0, was, now, inNow, inWas, errors: t.errors });
      await t.close();
      const back = py('--page', page2);
      check('16. embedding the real file again gives the page back byte for byte', back.ends === 0 && fs.readFileSync(page2, 'utf8') === tpl, back);
      // a file the page could not use is refused, whatever the mode - and a page without its markers is never written to
      const noList = JSON.parse(fileText); noList['default'] = 'no-such-list'; fs.writeFileSync(map2, JSON.stringify(noList, null, 2));
      const b1 = py('--page', page2, '--map', map2), b2 = py('--check', '--page', page2, '--map', map2);
      fs.writeFileSync(map2, '{ this is not JSON');
      const b3 = py('--page', page2, '--map', map2);
      check('16. a category file the page could not use is refused in one line (ends 2) and the page is left as it is', [b1, b2, b3].every(r => r.ends === 2 && oneLine(r)) && fs.readFileSync(page2, 'utf8') === tpl, [b1, b2, b3]);
      // the ORDER the rules are asked in is the copy's too (the file as shipped names the page's built-in order, so only another
      // order shows that the page reads it): the same two cards - a denial card id with an ask of another list, and a denial card
      // id that asks for a face sheet - under three orders of the four steps
      const askX = (ASK.find(([, v]) => v !== 'denials') || [])[0];
      if (askX) {
        const two = { 'denial-1001-2002': card({ ask: askX, need: 'no label here' }), 'denial-1001-2003': card({ ask: FS.ask_yes[0], need: 'no label here' }) };
        const under = {}, wanted = {};
        for (const ro of [['by_ask', 'denial_id', 'face_sheet', 'by_label'], ['denial_id', 'by_ask', 'face_sheet', 'by_label'], ['face_sheet', 'denial_id', 'by_label', 'by_ask']]) {
          const j = JSON.parse(fileText); j.rule_order = ro; fs.writeFileSync(map2, JSON.stringify(j, null, 2) + '\n'); fs.writeFileSync(page2, tpl);
          const w = py('--page', page2, '--map', map2);
          fs.writeFileSync(wrapped2, '<!doctype html><html><head><meta charset=utf8></head><body>' + fs.readFileSync(page2, 'utf8') + '</body></html>');
          const v = await open({ docs: { 'meta/drive_sync': REG0, 'items/denial-1001-2002': two['denial-1001-2002'], 'items/denial-1001-2003': two['denial-1001-2003'] }, files: [], pageSize: 5, wrapped: wrapped2 }); await v.ready(2);
          await v.chip('all'); const at = {}; for (const c of LISTS) { await v.tab(c); for (const id of await v.shown()) at[id] = (at[id] ? at[id] + '+' : '') + c; }
          under[ro.join(' > ')] = [w.ends, at['denial-1001-2002'] || '', at['denial-1001-2003'] || '', v.errors.length]; await v.close();
          wanted[ro.join(' > ')] = [0, firstOf(two['denial-1001-2002'], { by_ask: cats.by_ask[askX], denial_id: 'denials' }, ro), firstOf(two['denial-1001-2003'], { by_ask: cats.by_ask[FS.ask_yes[0]], denial_id: 'denials' }, ro), 0];
        }
        check('16. the order the rules are asked in is the copy\'s too: a denial card id with the ask "' + askX + '", and one that asks for a face sheet, are each under the list of the rule the copy asks first - three orders of the four steps, three different answers',
          same(under, wanted) && new Set(Object.values(wanted).map(v => v[1] + '/' + v[2])).size === 3, { shown: under, wanted });
        fs.writeFileSync(page2, tpl);
      }
      // a rule_order or a set of lists the DASHBOARD refuses (tools/db/main_dashboard.py wants exactly the four steps, and a list named
      // denials): the page would fall back to its built-in order without a word while the dashboard showed no lists at all - so the
      // tool refuses such a file, in both modes, and the page stays as it is
      const withFile = (change, modes) => { const j = JSON.parse(fileText); change(j); fs.writeFileSync(map2, JSON.stringify(j, null, 2) + '\n'); return modes.map(m => py(...m, '--page', page2, '--map', map2)); };
      const BOTH = [['--check'], []], refusedOrder = [['denial_id', 'by_label'], ['by_label', 'denial_id', 'by_ask'], ['face_sheet', 'denial_id', 'by_label', 'by_asks'], 'denial_id', ['denial_id', 'denial_id', 'by_label', 'by_ask'],
        ['face_sheet', 'by_ask', 'by_label', 'denial_id', 'by_ask'], []].map(v => withFile(j => { j.rule_order = v; }, BOTH));
      check('16. a rule_order that is not exactly the four steps, each once - two steps, the three steps of the rule before 12/7/2026, a misspelt step, a text, a step twice, five steps, none - is refused in one line that names it (ends 2), the page left as it is',
        refusedOrder.every(rs => rs.every(r => r.ends === 2 && oneLine(r) && /rule_order/.test(r.says))) && fs.readFileSync(page2, 'utf8') === tpl, refusedOrder);
      const noDenials = withFile(j => { j.order = j.order.filter(c => c !== 'denials'); const to = j.order[0]; for (const k of ['by_label', 'by_ask']) for (const a of Object.keys(j[k])) if (j[k][a] === 'denials') j[k][a] = to; if (j['default'] === 'denials') j['default'] = to; }, BOTH);
      check('16. a category file with no list named denials is refused the same way (the denial card id rule files its cards there)', noDenials.every(r => r.ends === 2 && oneLine(r) && /denials/.test(r.says)) && fs.readFileSync(page2, 'utf8') === tpl, noDenials);
      // a face_sheet part the page would skip without a word (it then files no card by the face-sheet test) while the dashboard refused
      // the whole file - or one whose patterns the three readers (Python, a browser, PostgreSQL) would not read alike: refused the same way
      const badFace = [j => { delete j.face_sheet; }, j => { j.face_sheet = 'insurance'; }, j => { j.face_sheet.list = 'no-such-list'; }, j => { j.face_sheet.label = ''; }, j => { delete j.face_sheet.label; },
        j => { j.face_sheet.ask_yes = 'facesheet'; }, j => { j.face_sheet.ask_yes = ['Face Sheet']; }, j => { j.face_sheet.ask_no = j.face_sheet.ask_yes.slice(); },
        j => { delete j.face_sheet.words_yes; }, j => { j.face_sheet.words_yes.flags = 'g'; }, j => { j.face_sheet.words_no.pattern = ''; },
        j => { j.face_sheet.words_yes.pattern = '(?<!no )card'; }, j => { j.face_sheet.words_yes.pattern = 'card\\d'; }, j => { j.face_sheet.words_yes.pattern = "it's a card"; }, j => { j.face_sheet.words_no.pattern = '(your call'; },
        j => { delete j.face_sheet.headline; }, j => { j.face_sheet.headline.first_sentence.pattern = '^[\\s\\S]{15,230}?[.!?]'; }, j => { j.face_sheet.headline.prefix.pattern = '^\\w+:'; },
        j => { j.face_sheet.headline.cut_at = 300; }, j => { j.face_sheet.headline.cut_min = 215; }, j => { j.face_sheet.headline.max_len = '230'; }, j => { j.face_sheet.headline.cut_min = 2.5; }].map(f => withFile(f, BOTH));
      check('16. a face_sheet part that is missing, incomplete or not readable alike by all its readers (' + badFace.length + ' such files: no part at all, no list, no label, asks that are not plain words or that mean both yes and no, '
        + 'a missing pattern, flags other than "" and "i", a pattern with a look-behind, a \\d, a quote or an open bracket, a first sentence with no group, numbers out of order or not whole) is refused in one line that names face_sheet (ends 2), the page left as it is',
        badFace.length === 22 && badFace.every(rs => rs.every(r => r.ends === 2 && oneLine(r) && /face_sheet/.test(r.says))) && fs.readFileSync(page2, 'utf8') === tpl, badFace.map(rs => rs.map(r => [r.ends, r.says.slice(0, 170)])));
      // a denial_id or a label_pattern that the page and the dashboard would read differently (12/7/2026): the page fits the id pattern
      // to the WHOLE id and reads a label with ONE fixed text in the first 300 characters of a card's words, and so does the dashboard.
      // So the tool takes a denial_id only as a plain pattern from its ^ to its $, a label_pattern only as that very text, a list name
      // only as a name to its last character, and top_labels / top_ask only as objects - and refuses the rest, as the dashboard does
      const badId = [j => { delete j.denial_id; }, j => { j.denial_id = ''; }, j => { j.denial_id = 5; }, j => { j.denial_id = 'denial-[0-9x]+-[0-9]+'; }, j => { j.denial_id = '^denial-[0-9x]+-[0-9]+'; },
        j => { j.denial_id = 'denial-[0-9x]+-[0-9]+$'; }, j => { j.denial_id = '^denial-\\d+-\\d+$'; }, j => { j.denial_id = '^(?:denial-[0-9x]+-[0-9]+|.+-denials)$'; }, j => { j.denial_id = '^(?i)denial-[0-9]+$'; },
        j => { j.denial_id = '^denial-[0-9x]{1,5}-[0-9]+$'; }, j => { j.denial_id = '^denial-[0-9x]++-[0-9]+$'; }, j => { j.denial_id = '^(denial-[0-9x]+-[0-9]+|.+-denials$'; }, j => { j.denial_id = '^d\u00e9nial-[0-9]+$'; },
        j => { j.denial_id = '^denial-[]0-9]+$'; }].map(f => withFile(f, BOTH));
      check('16. a denial_id that is not a plain pattern from its ^ to its $ (' + badId.length + ' such files: none, empty, a number, no ^ and no $, no $, no ^, a backslash, a (? group twice, a {m,n}, a repeat of a repeat, '
        + 'an open bracket, a letter outside plain print, an empty class) is refused in one line that names denial_id (ends 2), the page left as it is',
        badId.length === 14 && badId.every(rs => rs.every(r => r.ends === 2 && oneLine(r) && /denial_id/.test(r.says))) && fs.readFileSync(page2, 'utf8') === tpl, badId.map(rs => rs.map(r => [r.ends, r.says.slice(0, 120)])));
      const badLabel = [j => { delete j.label_pattern; }, j => { j.label_pattern = ''; }, j => { j.label_pattern = '^\\s*([A-Z][A-Z0-9 /-]*?)\\s*[(:]'; }, j => { j.label_pattern += ' '; }, j => { j.label_pattern = '^([A-Z]+):'; }].map(f => withFile(f, BOTH));
      check('16. a label_pattern that is not the very text the dashboard reads a label with (missing, empty, a class changed, a blank added, another pattern) is refused in one line that names label_pattern (ends 2)',
        badLabel.length === 5 && badLabel.every(rs => rs.every(r => r.ends === 2 && oneLine(r) && /label_pattern/.test(r.says))) && fs.readFileSync(page2, 'utf8') === tpl, badLabel.map(rs => rs.map(r => [r.ends, r.says.slice(0, 120)])));
      const badRest = [[j => { j.order = j.order.concat(['extra\n']); j.titles['extra\n'] = 'Extra'; }, /`order`/], [j => { j.top_labels = ['x']; }, /top_labels/], [j => { j.top_ask = 'x'; }, /top_ask/],
        [j => { j.face_sheet.headline.max_len = 10001; }, /face_sheet/]].map(([f, rx]) => withFile(f, BOTH).map(r => [r.ends === 2 && oneLine(r) && rx.test(r.says), r.ends, r.says.slice(0, 120)]));
      const fineRest = [j => { j.face_sheet.headline.max_len = 10000; }, j => { delete j.top_labels; delete j.top_ask; }, j => { j.denial_id = '^denial-[0-9x]+-[0-9]+|.+-denials$'; }].map(f => withFile(f, [['--check']])[0]);
      check('16. a list name that ends in a line break, top_labels or top_ask that is not an object, and a longest headline over 10000 are refused the same way, each by its name - while 10000, a file without '
        + 'top_labels and top_ask, and a denial_id whose $ stands only on its second choice are files like any other',
        badRest.every(rs => rs.every(r => r[0])) && fineRest.every(r => oneLine(r) && r.ends === 1 && /does NOT carry/.test(r.says)) && fs.readFileSync(page2, 'utf8') === tpl, [badRest, fineRest.map(r => [r.ends, r.says.slice(0, 120)])]);
      // ... and the page reads its copy the same way the dashboard reads the file: a denial_id whose $ stands only on its second choice
      // is fitted to the WHOLE id (an id that only starts, or only ends, like a denial id is not one), and a label is looked for in the
      // first 300 characters of a card's words - so one capital before 200,000 blanks (and no colon after them) costs the page no time
      {
        const j = JSON.parse(fileText); j.denial_id = '^denial-[0-9x]+-[0-9]+|.+-denials$';
        const second = tpl.split(S)[0] + S + '\nconst IRB_CATEGORIES=' + JSON.stringify(j, null, 2) + ';\n  ' + E + tpl.split(E)[1];
        const lab = (LAB.find(([l, v]) => v !== DEFAULT && !isFace({ need: l + ': invented' })) || [''])[0], room = 300 - 1 - lab.length, plain = { need: 'no label here' };
        const whole = {
          'denial-1001-2002': [card(plain), 'denials'], 'denial-1001-2002-more': [card(plain), DEFAULT], 'more-denial-1001-2002': [card(plain), DEFAULT],
          'x-fake-denials': [card(plain), 'denials'], 'x-fake-denials-not': [card(plain), DEFAULT],
          'label-in': [card({ need: lab + ' '.repeat(room) + ': invented' }), cats.by_label[lab]], 'label-out': [card({ need: lab + ' '.repeat(room + 1) + ': invented' }), DEFAULT],
          'label-far': [card({ need: 'A' + ' '.repeat(200000) + 'x' }), DEFAULT] };
        fs.writeFileSync(wrapped2, '<!doctype html><html><head><meta charset=utf8></head><body>' + second + '</body></html>');
        const docsW = { 'meta/drive_sync': REG0 }; for (const id of Object.keys(whole)) docsW['items/' + id] = whole[id][0];
        const t0 = Date.now(), v = await open({ docs: docsW, files: [], pageSize: 5, wrapped: wrapped2 }), drawn = await v.ready(Object.keys(whole).length);
        await v.chip('all'); const at = {}; for (const c of LISTS) { await v.tab(c); for (const id of await v.shown()) at[id] = (at[id] ? at[id] + '+' : '') + c; }
        const took = Date.now() - t0;
        check('16. the page fits the denial_id pattern to the WHOLE id - with a $ only on the second choice, an id that goes on after a denial id, or starts before one, is filed by the default and one that ends '
          + '-denials under ' + TITLE.denials + ' - and looks for a label in the first 300 characters: the label "' + lab + '" with its colon as the 300th character files the card, one blank more and it does not; '
          + 'a card of one capital and 200,000 blanks is drawn with the rest at once',
          !!lab && drawn && Object.keys(whole).every(id => at[id] === whole[id][1]) && Object.keys(at).length === Object.keys(whole).length && took < 15000 && v.errors.length === 0, { at, took, errors: v.errors });
        await v.close();
      }
      // ... and should a copy without that part reach a page all the same (it cannot through the tool), the page skips that one step
      // and nothing else: a card that asks for a face sheet is then filed by its label, and the board still draws
      {
        const j = JSON.parse(fileText); delete j.face_sheet;
        const lost = tpl.split(S)[0] + S + '\nconst IRB_CATEGORIES=' + JSON.stringify(j, null, 2) + ';\n  ' + E + tpl.split(E)[1], lab = (LAB.find(([, v]) => v !== FS.list) || [])[0];
        fs.writeFileSync(wrapped2, '<!doctype html><html><head><meta charset=utf8></head><body>' + lost + '</body></html>');
        const v = await open({ docs: { 'meta/drive_sync': REG0, 'items/f1': card({ ask: FS.ask_yes[0], need: (lab || 'ZZZ NO SUCH LABEL') + ': invented' }), 'items/f2': card({ need: 'Face sheet needed.' }) }, files: [], pageSize: 5, wrapped: wrapped2 }); await v.ready(2);
        await v.chip('all'); const at = {}; for (const c of LISTS) { await v.tab(c); for (const id of await v.shown()) at[id] = (at[id] ? at[id] + '+' : '') + c; }
        check('16. a copy with no face_sheet part at all makes the page skip that one step and nothing else: the card that asks for a face sheet is filed by its label, the one that only says so in words by the default, and the board draws',
          at.f1 === (lab ? cats.by_label[lab] : DEFAULT) && at.f2 === DEFAULT && v.errors.length === 0, { at, errors: v.errors });
        await v.close();
      }
      // ... and a copy with no rule_order at all (the tool lets such a file through) is asked in the page's built-in order - face sheet, ask,
      // label, id: the order tools/db/main_dashboard.py falls back to as well. Five cards, each answered by two rules that name different lists
      {
        const j = JSON.parse(fileText); delete j.rule_order;
        const noOrder = tpl.split(S)[0] + S + '\nconst IRB_CATEGORIES=' + JSON.stringify(j, null, 2) + ';\n  ' + E + tpl.split(E)[1];
        const lden = (LAB.find(([, v]) => v === 'denials') || [])[0], lq = (LAB.find(([, v]) => v !== 'denials' && v !== FS.list) || [])[0], ax = (ASK.find(([, v]) => v !== 'denials') || [])[0];
        const five = {
          'order-1': [card({ ask: FS.ask_yes[0], need: lden + ': invented' }), { by_label: 'denials' }],                              // the face-sheet test before the label
          'denial-1001-3002': [card({ ask: FS.ask_yes[0], need: 'no label here' }), { denial_id: 'denials' }],                         // ... and before the id
          'order-3': [card({ ask: ax, need: lden + ': invented' }), { by_ask: cats.by_ask[ax], by_label: 'denials' }],                // the ask before the label
          'denial-1001-3004': [card({ ask: ax, need: 'no label here' }), { by_ask: cats.by_ask[ax], denial_id: 'denials' }],          // ... and before the id
          'denial-1001-3005': [card({ need: lq + ': invented' }), { by_label: cats.by_label[lq], denial_id: 'denials' }] };           // the label before the id
        fs.writeFileSync(wrapped2, '<!doctype html><html><head><meta charset=utf8></head><body>' + noOrder + '</body></html>');
        const docs5 = { 'meta/drive_sync': REG0 }; for (const id of Object.keys(five)) docs5['items/' + id] = five[id][0];
        const v = await open({ docs: docs5, files: [], pageSize: 5, wrapped: wrapped2 }); await v.ready(5);
        await v.chip('all'); const at = {}; for (const c of LISTS) { await v.tab(c); for (const id of await v.shown()) at[id] = (at[id] ? at[id] + '+' : '') + c; }
        const wanted5 = {}; for (const id of Object.keys(five)) wanted5[id] = firstOf(five[id][0], five[id][1], STEPS);
        check('16. a copy with no rule_order at all is asked in the page\'s built-in order - ' + STEPS.join(', then ') + ', the order the dashboard falls back to as well: of five cards that two rules '
          + 'answer differently, each is under the list of the earlier rule (none under ' + TITLE.denials + ', which the later rule names every time)',
          !!(lden && lq && ax) && !/"rule_order"/.test(noOrder) && Object.keys(five).every(id => at[id] === wanted5[id]) && Object.keys(at).length === 5 && Object.values(wanted5).every(l => l !== 'denials') && v.errors.length === 0, { at, wanted5, errors: v.errors });
        await v.close();
      }
      // every order of the four steps, and no rule_order at all, is a file like any other: the check answers whether the page carries
      // it (it does not - or it does, where the order is the file's own), and never refuses it. It starts from the page as it is, so
      // a tool that failed the refusals above (and wrote into the throwaway page) fails those checks and not this one too.
      fs.writeFileSync(page2, tpl);
      const perms = a => a.length < 2 ? [a] : a.flatMap((x, i) => perms(a.filter((_, k) => k !== i)).map(p => [x].concat(p)));
      const orders = perms(STEPS);
      const fineOrder = orders.map(ro => j => { j.rule_order = ro; }).concat([j => { delete j.rule_order; }]).map(f => withFile(f, [['--check']])[0]);
      check('16. ... while the four steps in any of their ' + orders.length + ' orders, or no rule_order at all, make a file like any other - it is never refused',
        orders.length === 24 && new Set(orders.map(o => o.join())).size === 24 && fineOrder.every(r => oneLine(r) && ((r.ends === 1 && /does NOT carry/.test(r.says)) || (r.ends === 0 && /carries/.test(r.says)))) && fineOrder.some(r => r.ends === 1) && fs.readFileSync(page2, 'utf8') === tpl, fineOrder);
      const bare = tpl.replace(S, ''); fs.writeFileSync(page2, bare);
      const g1 = py('--check', '--page', page2), g2 = py('--page', page2);
      check('16. a page that lost a marker fails the check and is not written to', g1.ends === 1 && g2.ends === 2 && oneLine(g1) && oneLine(g2) && fs.readFileSync(page2, 'utf8') === bare, [g1, g2]);
      fs.rmSync(dir, { recursive: true, force: true });
    }
    // ---------- 17: what William is typing survives the tabs, and the four buttons write inside a tab what they wrote before
    // (a tab is a new way into the page's redraw; the redraw rebuilds every card, so the unsent note, the caret and the open fold are
    // carried across it by the page - and nothing tested that)
    {
      const I1 = { status: 'william', amount: 10, why: 'an invented reason', notes: [{ who: 'Claude', text: 'an invented note', at: iso(2 * D) }] };     // a reason and a note: the card has a Details fold
      const docs = { 'meta/drive_sync': REG0,
        'items/i1': into('insurance', I1),
        'items/i2': into('insurance', { status: 'william', amount: 11 }),
        'items/d1': into('denials', { status: 'william', amount: 20, why: 'an invented reason' }),
        'items/q1': into('questions', { status: 'william', amount: 30, why: 'an invented reason' }) };
      const t = await open({ docs, files: [], pageSize: 5 }); await t.ready(4);
      const box = id => t.page.evaluate(i => { const ta = document.querySelector('#list textarea[data-id="' + i + '"]'); return ta ? ta.value : null; }, id);            // null: the card is not in the list shown
      const fold = id => t.page.evaluate(i => { const d = document.querySelector('#list details[data-more="' + i + '"]'); return d ? d.open : null; }, id);
      const caret = () => t.page.evaluate(() => { const a = document.activeElement; return a && a.tagName === 'TEXTAREA' ? a.dataset.id + ' ' + a.selectionStart + '-' + a.selectionEnd : (a && a.id) || ''; });
      const DRAFT = 'half a thought', KEPT = [DRAFT, true], kept = async () => [await box('i1'), await fold('i1')];
      // he types into the first insurance card, opens its Details fold, and leaves the caret in the middle of a word
      await t.page.fill('#list textarea[data-id="i1"]', DRAFT, { timeout: 3000 }).catch(() => {});
      await t.page.evaluate(() => { const s = document.querySelector('#list details[data-more="i1"] summary'); if (s) s.click(); }); await t.tick();
      await t.page.evaluate(() => { const ta = document.querySelector('#list textarea[data-id="i1"]'); if (ta) { ta.focus(); ta.setSelectionRange(4, 6); } });
      await t.put('items/i2', into('insurance', { status: 'william', amount: 12 })); await t.tick();
      const a = [await t.num('insurance'), await box('i1'), await caret(), await fold('i1')];
      check('17. a store change while he types (a run file, a note) redraws the list and keeps his unsent note, the caret in it and the opened Details fold', same(a, ['2 · $22', DRAFT, 'i1 4-6', true]), a);
      await t.tab('denials'); const away = await box('i1');
      await t.put('items/d2', into('denials', { status: 'william', amount: 5 })); await t.ready(5);
      await t.put('items/i1', into('insurance', Object.assign({}, I1, { notes: I1.notes.concat([{ who: 'Claude', text: 'a later invented note', at: iso(1000) }]) }))); await t.tick();
      await t.tab('insurance'); const b = await kept();
      check('17. a click on another tab and back - a new card and a new note arriving meanwhile - keeps the unsent note and the open fold', away === null && same(b, KEPT), [away, b]);
      await t.go('#questions'); const onLink = await t.sel(); await t.go('#insurance'); const c = await kept();
      check('17. ... so does a link to another tab and back', onLink === 'questions' && same(c, KEPT), [onLink, c]);
      await t.chip('claude'); const hidden = await box('i1'); await t.chip('william'); const d = await kept();
      check('17. ... so does a chip that hides the card and the chip that shows it again', hidden === null && same(d, KEPT), [hidden, d]);
      await t.page.focus('#tab-insurance', { timeout: 3000 }).catch(() => {});
      await t.page.keyboard.press('ArrowRight'); const onKey = await t.sel(); await t.page.keyboard.press('ArrowLeft'); const e = await kept();
      check('17. ... and so do the arrow keys along the tab row', onKey !== 'insurance' && TABS.includes(onKey) && (await t.sel()) === 'insurance' && same(e, KEPT), [onKey, await t.sel(), e]);
      await t.tab('questions'); await t.page.fill('#list textarea[data-id="q1"]', 'a second draft', { timeout: 3000 }).catch(() => {});
      await t.tab('all'); const both = [await box('i1'), await box('q1')];
      check('17. two unsent notes in two lists are both kept, and the All tab shows both', same(both, [DRAFT, 'a second draft']), both);
      // a run rewrites the card's need, so the card moves to another list: the unsent note goes with the card
      await t.tab('insurance'); await t.put('items/i1', into('denials', I1)); await t.tick();
      const left = !(await t.shown()).includes('i1'); await t.tab('denials'); const moved = await box('i1');
      check('17. when a run moves the card to another list, the unsent note goes with it', left && moved === DRAFT, [left, moved]);
      // the four buttons, pressed inside a tab: each writes ONE update of its card - notes, status, updated - as before the tabs
      const cardWrites = async () => (await t.writes()).filter(w => String(w[1]).startsWith('items/'));
      const press = async (id, act) => { const n = (await cardWrites()).length;
        const pressed = await t.page.evaluate(([i, x]) => { const b = document.querySelector('#it-' + i + ' button[data-act="' + x + '"]'); if (b) b.click(); return !!b; }, [id, act]);
        await t.page.waitForFunction(k => window.__log.writes.filter(w => String(w[1]).indexOf('items/') === 0).length > k, n, { timeout: 3000 }).catch(() => {}); await t.tick();
        const doc = (await t.get('items/' + id)) || {}, last = (Array.isArray(doc.notes) ? doc.notes : []).slice(-1)[0] || {};
        return { pressed, wrote: (await cardWrites()).slice(n), status: doc.status, by: last.who, note: last.text }; };
      const ONE = id => [['update', 'items/' + id, ['notes', 'status', 'updated']]];
      const p1 = await press('i1', 'post'), after1 = [await box('i1'), (await t.shown()).includes('i1')];
      check('17. inside a tab, Post writes one update of the card (notes, status, updated): the note is saved, the turn stays his, the box is empty again',
        p1.pressed && same(p1.wrote, ONE('i1')) && p1.status === 'william' && p1.by === 'William' && p1.note === DRAFT && same(after1, ['', true]), [p1, after1]);
      await t.tab('questions'); const nq0 = await t.num('questions');
      const p2 = await press('q1', 'note'), after2 = [(await t.shown()).includes('q1'), await t.num('questions')];
      check('17. Post -> Claude writes the same three fields and hands the card to Claude: it leaves Your turn in this tab and the number on the tab drops',
        p2.pressed && same(p2.wrote, ONE('q1')) && p2.status === 'claude' && p2.by === 'William' && p2.note === 'a second draft' && nq0 === '1 · $30' && same(after2, [false, '0']), [p2, nq0, after2]);
      await t.tab('denials');
      const p3 = await press('d1', 'done'), after3 = (await t.shown()).includes('d1');
      check('17. Mark done writes them with status done and the note "Marked done"', p3.pressed && same(p3.wrote, ONE('d1')) && p3.status === 'done' && p3.by === 'William' && p3.note === 'Marked done' && after3 === false, [p3, after3]);
      await t.chip('done'); const underDone = (await t.shown()).join(' ');
      const p4 = await press('d1', 'reopen');
      check('17. Reopen - under the Done chip of the same tab - writes them with status claude and the note "Reopened"', underDone === 'd1' && p4.pressed && same(p4.wrote, ONE('d1')) && p4.status === 'claude' && p4.by === 'William' && p4.note === 'Reopened', [underDone, p4]);
      check('no script error on the page (unsent notes, folds and the buttons)', t.errors.length === 0, t.errors);
      await t.close();
    }
    // ---------- 18: before the board store has answered - and where the view has none
    {
      const t = await open({ docs: three(), files: [], pageSize: 5, holdItems: true });
      const noteShown = () => t.page.evaluate(() => { const n = document.querySelector('#list-note'); return !!n && !n.hidden; });
      const first = await emptyOf(t), zero = []; for (const c of TABS) zero.push(await t.num(c));
      check('18. before the board store has answered, the list says "Loading the board…" - not "No insurance cards on your turn." - and every tab reads 0',
        same(first, { says: 'Loading the board…', line: '', links: [] }) && zero.every(z => z === '0'), [first, zero]);
      await t.chip('all'); await t.tab(DEFAULT); const second = await emptyOf(t), early = await noteShown(); await t.tab('all'); const third = await emptyOf(t);
      check('18. ... under every chip and on every tab, until the cards come', !!second && second.says === 'Loading the board…' && !!third && third.says === 'Loading the board…' && early === false, [second, third, early]);
      await t.tab('insurance'); await t.chip('william'); await t.page.evaluate(() => window.__release()); await t.ready(3);
      const then = [await t.shown(), await t.num('insurance')];
      check('18. ... and then the cards are there', same(then, [['i1'], '1 · $10']) && t.errors.length === 0, [then, t.errors]);
      await t.close();
      const n = await open({ docs: three(), files: [], pageSize: 5, noDb: true, noSettle: true });
      await n.page.waitForFunction(() => /Read-only/.test((document.querySelector('#conn') || {}).textContent || ''), null, { timeout: 10000 }).catch(() => {});
      const ro = await emptyOf(n), conn = await n.text('#conn');
      await n.tab('denials'); const ro2 = await emptyOf(n);
      check('18. where the view has no board store, a list says the cards cannot be shown here - it does not say the list is empty',
        same([ro, ro2], [1, 2].map(() => ({ says: 'The cards cannot be shown in this view — the board storage is not available here.', line: '', links: [] }))) && /Read-only/.test(conn || '') && n.errors.length === 0, [ro, ro2, conn, n.errors]);
      await n.close();
    }
    // ---------- 19: the default list says what else it keeps; a long list ends with a button back up to the tab row
    {
      const docs = three(); docs['items/i2'] = into('insurance', { status: 'william' }); docs['items/i3'] = into('insurance', { status: 'william' });
      const t = await open({ docs, files: [], pageSize: 5 }); await t.ready(5);
      // under Claude's turn, Done and Everything the rule has little to go on (older cards carry no label and no ask), so the default
      // list holds every card no rule places. It says so: one line under the tab row while it is open, and its tab when pointed at.
      const KEEPS = ' also keeps every card that fits no other list — older cards, and cards Claude is only watching.';
      const line = {}, wantLine = {};
      for (const c of TABS) { await t.tab(c); line[c] = await t.page.evaluate(() => { const n = document.querySelector('#list-note'); return n && !n.hidden && n.getClientRects().length ? n.textContent : ''; }); wantLine[c] = c === DEFAULT ? TITLE[DEFAULT] + KEEPS : ''; }
      check('19. while the default list (' + TITLE[DEFAULT] + ') is open, one line under the tab row says what else it keeps: every card that fits no other list. No other tab shows the line', same(line, wantLine), line);
      const tips = await t.page.evaluate(() => [...document.querySelectorAll('#tabs [role=tab]')].map(b => [b.dataset.tab, /also keeps every card that fits no other list/.test(b.title)]));
      check('19. ... and the tab of that list says the same when pointed at; the other tabs do not', same(tips, TABS.map(c => [c, c === DEFAULT])), tips);
      const up = () => t.page.evaluate(() => { const u = document.querySelector('#uplink'), b = document.querySelector('#uplink-go'); return !!u && !!b && !u.hidden && b.getClientRects().length > 0; });
      const ends = {}; for (const c of TABS) { await t.tab(c); ends[c] = [(await t.shown()).length, await up()]; }
      await t.tab('insurance'); await t.chip('done'); ends['insurance, chip Done (an empty list)'] = [(await t.shown()).length, await up()]; await t.chip('william');
      check('19. a list of three cards or more ends with the button "Back to the lists"; a shorter list, and an empty one, has none',
        Object.values(ends).every(([k, u]) => u === (k >= 3)) && Object.values(ends).some(([k]) => k >= 3) && Object.values(ends).some(([k]) => k < 3), ends);
      await t.tab('insurance'); await t.page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
      const down = await t.row(); await t.page.evaluate(() => { const b = document.querySelector('#uplink-go'); if (b) b.click(); });
      const back = await t.row(), focus = await t.page.evaluate(() => document.activeElement.id);
      check('19. pressed at the end of the list, it brings the tab row back to the top of the window and hands the keyboard to the tab in use',
        !!down && down.top < 0 && !!back && back.top >= 0 && back.top <= 120 && back.hit && back.clear && focus === 'tab-insurance' && t.errors.length === 0, { down, back, focus });
      await t.close();
    }
    // ---------- 20: a note that is not an object (12/7/2026). Until then one null note threw in the "new" rule and the whole board stayed
    // blank, and a note that is a plain text or a list has a built-in .at (a function) that read as later than every date: New for ever.
    {
      const said = (who, msAgo) => ({ who, text: 'invented', at: iso(msAgo) });
      const docs = { 'meta/drive_sync': REG0,
        'items/n1': into('insurance', { status: 'william', notes: [said('Claude', 3 * D), said('William', 2 * D), null] }),             // his word is the latest real note: not new
        'items/n2': into('insurance', { status: 'william', notes: [said('Claude', 3 * D), said('William', 2 * D), 'a plain text'] }),   // the same
        'items/n3': into('insurance', { status: 'william', notes: [said('Claude', 3 * D), said('William', 2 * D), ['a', 'list']] }),    // the same
        'items/n4': into('insurance', { status: 'william', notes: [said('William', 3 * D), null, said('Claude', 1 * D)] }),             // Claude spoke after him: new
        'items/n5': into('insurance', { status: 'william', notes: [null, 'a plain text'] }) };                                          // no real note at all: he never touched it, new
      const t = await open({ docs, files: [], pageSize: 5 });
      const came = await t.ready(5);
      await t.tab('insurance'); await t.chip('william'); const mine = (await t.shown()).join(' ');
      await t.chip('new'); const fresh = (await t.shown()).join(' ');
      check('20. cards whose notes hold a null, a plain text or a list are drawn like any other card (a null note used to blank the whole board)',
        came && mine === 'n1 n2 n3 n4 n5' && t.errors.length === 0, [came, mine, t.errors]);
      check('20. ... and each is New for you by its real notes alone (a text or a list note used to keep a card new for ever)', fresh === 'n4 n5', fresh);
      await t.close();
    }
  } finally { await browser.close(); }
  console.log(FAILS.length ? '\n' + FAILS.length + ' of ' + N + ' checks FAILED' : '\nall ' + N + ' checks passed');
  process.exit(FAILS.length ? 1 : 0);
})().catch(e => { console.error('test harness error:', e); process.exit(2); });
