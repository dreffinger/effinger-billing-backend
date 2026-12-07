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
//   tabs - Insurance / Denials / Billing Questions, then All. Cases 10 to 16 prove what the page SHOWS, and that nothing else moved:
//    10. which list a card is filed under, rule by rule, read from boards/templates/irb_categories.json itself: the card's own cat
//        field, a work-queue denial card id, EVERY label of by_label, EVERY ask of by_ask, the default list;
//    11. the number on each tab is the cards on William's turn in that list with their dollars; the chips work inside the chosen
//        tab; the four tiles count the whole board whatever tab is open (the evening e-mail quotes the same Your turn figures);
//    12. the links #insurance / #denials / #questions / #all choose the tab when the page opens and while it is open, any other
//        hash changes nothing, and choosing a tab writes its name into the link - or skips that quietly where the browser refuses;
//    13. the row is a real tab row for the keyboard and for screen readers, tall enough to tap, and never wider than a phone;
//    14. an empty list says so plainly and names the other lists that do hold cards, as links to their tabs;
//    15. a card typed into "Add a patient" is filed under Insurance (it says cat 'insurance' itself), every other field as before;
//    16. the copy of the category file inside the page equals the file: `python3 boards/embed_categories.py --check` is run here,
//        and is shown to fail on a difference, to repair it, and to refuse a file the page could not use.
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
    const q = { path: c, get: async () => qs(), onSnapshot: next => { const f = () => { const s = qs(); try { next(s); } finally { seen[c] = s.size; } }; listeners.push(f); Promise.resolve().then(f); return () => {}; }, doc: id => docRef(c + '/' + id), where: () => q, orderBy: () => q, limit: () => q };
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
  window.claude = Object.freeze({ use: async n => n === 'db' ? db : n === 'mcp' ? mcp : n === 'downloads' ? { save: async () => {} } : null });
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
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.route(/^https?:/, r => r.abort());                       // fonts / pdf.js: not needed here
  const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.addInitScript(c => { window.__cfg = c; }, cfg);
  await page.addInitScript({ content: MOCK });
  await page.goto('file://' + (cfg.wrapped || wrapped) + (cfg.hash || ''));       // cfg.hash: a link that names a tab; cfg.wrapped: another copy of the page (case 16)
  const settle = async () => page.waitForFunction(() => { const el = document.querySelector('#sync-st'); return !!el && /(^|\s)(ok|err)(\s|$)/.test(el.className); }, null, { timeout: 20000 });
  await settle();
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
    const STEPS = ['denial_id', 'by_label', 'by_ask'];
    const RULE = Array.isArray(cats.rule_order) && cats.rule_order.length === STEPS.length && STEPS.every(s => cats.rule_order.includes(s)) ? cats.rule_order : STEPS;
    // the answer of the first rule, in the file's rule_order, that has one - the default list when none has
    const firstOf = ans => { for (const s of RULE) if (ans[s]) return ans[s]; return DEFAULT; };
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
      const add = (group, id, o, list) => { docs['items/' + id] = card(o); want[id] = list; (groups[group] = groups[group] || []).push(id); };
      const UNKNOWN = 'ZZZ NO SUCH LABEL';                                                    // capitals the file does not list
      const labelNotIn = list => (LAB.find(([, v]) => v !== list) || [])[0], askNotIn = list => (ASK.find(([, v]) => v !== list) || [])[0];
      // a work-queue denial card id - and ids that only look like one
      add('denial id', 'denial-1001-2002', { need: 'no label here' }, firstOf({ denial_id: 'denials' }));
      add('denial id', 'denial-12x4-77', { need: 'no label here' }, firstOf({ denial_id: 'denials' }));
      for (const id of ['denial-1001', 'denial-1001-2002-b', 'xdenial-1001-2002', 'denial-abc-1', 'DENIAL-1001-2002', 'denial-1001-20y2', 'some-card-denials']) add('near id', id, { need: 'no label here' }, DEFAULT);
      // EVERY label of by_label: before a colon, before a bracket, through untidy spacing - and against an ask that says another list
      LAB.forEach(([l, list], i) => {
        add('label', 'lab-' + i + '-colon', { need: l + ': invented' }, firstOf({ by_label: list }));
        add('label', 'lab-' + i + '-bracket', { need: l + ' (invented) and more words' }, firstOf({ by_label: list }));
        add('spacing', 'lab-' + i + '-spaced', { need: ' \t' + l.replace(/ /g, '   ') + '  : invented' }, firstOf({ by_label: list }));
        const a = askNotIn(list);
        if (a) add('two rules', 'lab-' + i + '-ask', { need: l + ': invented', ask: a }, firstOf({ by_label: list, by_ask: cats.by_ask[a] }));
      });
      // EVERY ask of by_ask: alone, in capitals with spaces round it, and under capitals the file does not list
      ASK.forEach(([a, list], i) => {
        add('ask', 'ask-' + i, { ask: a, need: 'no label here' }, firstOf({ by_ask: list }));
        add('ask', 'ask-' + i + '-case', { ask: '  ' + a.toUpperCase() + ' ', need: 'no label here' }, firstOf({ by_ask: list }));
        add('ask', 'ask-' + i + '-odd-label', { ask: a, need: UNKNOWN + ': invented' }, firstOf({ by_ask: list }));
      });
      // a denial card id whose label and ask both say another list
      const l1 = labelNotIn('denials'), a1 = askNotIn('denials');
      add('two rules', 'denial-3003-4004', Object.assign({ need: (l1 || UNKNOWN) + ': invented' }, a1 ? { ask: a1 } : {}), firstOf({ denial_id: 'denials', by_label: l1 && cats.by_label[l1], by_ask: a1 && cats.by_ask[a1] }));
      // nothing answers: the default list
      const lx = labelNotIn(DEFAULT) || (LAB[0] || [UNKNOWN])[0];                             // a label of another list than the default
      add('default', 'plain-1', { need: 'no label and no ask' }, DEFAULT);
      add('default', 'plain-2', { need: '' }, DEFAULT);
      add('default', 'plain-3', { need: UNKNOWN + ': capitals the file does not list' }, DEFAULT);
      add('default', 'plain-4', { need: 'no label here', ask: 'no-such-ask' }, DEFAULT);
      add('default', 'plain-5', { need: lx.toLowerCase() + ': small letters are not a label' }, DEFAULT);
      add('default', 'plain-6', { need: lx + ' with neither a colon nor a bracket after it' }, DEFAULT);
      add('default', 'plain-7', { need: 'see ' + lx + ': the label is not at the start' }, DEFAULT);
      // the card's own cat field, against an id, a label and an ask that all say another list
      LISTS.forEach((c, i) => {
        const l = labelNotIn(c), a = askNotIn(c), other = Object.assign({ need: (l || UNKNOWN) + ': invented' }, a ? { ask: a } : {});
        add('cat', 'denial-5005-' + (6001 + i), Object.assign({ cat: c }, other), c);
        add('cat', 'cat-' + i + '-case', Object.assign({ cat: '  ' + c.toUpperCase() + ' ' }, other), c);
        add('cat', 'cat-' + i + '-alone', { cat: c, need: 'no label here' }, c);
      });
      [['all'], ['no-such-list'], [''], [7], [null], [true], [{ insurance: 1 }], [['insurance']]].forEach(([v], i) =>
        add('bad cat', 'badcat-' + i, { cat: v, need: lx + ': invented' }, firstOf({ by_label: cats.by_label[lx] })));

      const t = await open({ docs, files: [], pageSize: 5 });
      await t.ready(Object.keys(want).length);
      // where the page shows each card: every list in turn under the chip Everything, then the All tab
      const where = {}; await t.chip('all');
      for (const c of LISTS) { await t.tab(c); for (const id of await t.shown()) (where[id] = where[id] || []).push(c); }
      await t.tab('all'); const all = await t.shown(), ids = Object.keys(want);
      const filed = (name, g) => { const w = (groups[g] || []).filter(id => !same(where[id], [want[id]])).map(id => ({ card: id, want: want[id], shown: where[id] || [] })); check(name, w.length === 0, w.slice(0, 8)); };
      check('10. the category file names the three lists the dashboard links to (#insurance, #denials, #questions), and its default is one of its lists',
        ['insurance', 'denials', 'questions'].every(c => LISTS.includes(c)) && LISTS.includes(DEFAULT) && !LISTS.includes('all'), { order: LISTS, default: DEFAULT });
      filed('10. the card\'s own cat field wins over its id, its label and its ask - for each list, in any case', 'cat');
      filed('10. a cat that names no list is ignored: the other rules file the card', 'bad cat');
      filed('10. a work-queue denial card id (denial-<chart>-<visit>) files the card under Denials', 'denial id');
      filed('10. an id that only looks like one does not', 'near id');
      filed('10. EVERY label of by_label files its card under the list the file names - before a colon and before a bracket (' + LAB.length + ' labels)', 'label');
      filed('10. a label is read through untidy spacing', 'spacing');
      filed('10. EVERY ask of by_ask files its card under the list the file names, in any case (' + ASK.length + ' asks)', 'ask');
      filed('10. where two rules answer, the one earlier in the file\'s rule_order wins (' + RULE.join(', then ') + ')', 'two rules');
      filed('10. a card none of the rules answers goes to the default list (' + DEFAULT + ')', 'default');
      check('10. every card is under exactly one list, and the All tab shows every card', ids.every(id => (where[id] || []).length === 1) && same(all, ids.slice().sort()), { cards: ids.length, all: all.length });
      const unread = await t.page.evaluate(ps => ps.map(p => { try { new RegExp(p); return ''; } catch (e) { return String(e); } }).filter(Boolean), [cats.denial_id, cats.label_pattern]);
      check('10. the file\'s two patterns are ones a browser reads too (the dashboard reads the same file in Python)', unread.length === 0, unread);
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
      const sizes = [];
      for (const [w, h] of [[1280, 800], [390, 800], [320, 640]]) {
        await t.page.setViewportSize({ width: w, height: h });
        sizes.push(await t.page.evaluate(() => { const bs = [...document.querySelectorAll('#tabs [role=tab]')], r = bs.map(b => b.getBoundingClientRect()), d = document.documentElement;
          return { screen: d.clientWidth, page: d.scrollWidth, lowest: Math.floor(Math.min(...r.map(x => x.height))), left: Math.floor(Math.min(...r.map(x => x.left))), right: Math.ceil(Math.max(...r.map(x => x.right))), spilling: bs.filter(b => b.scrollWidth > b.clientWidth + 1).length }; }));
      }
      check('13. every tab is at least 44 px tall - room for a finger - on a desktop and on a phone', sizes.every(s => s.lowest >= 44), sizes);
      check('13. on a phone (390 and 320 px wide) the row wraps inside the screen: no tab sticks out and the page does not scroll sideways', sizes.every(s => s.left >= 0 && s.right <= s.screen && s.page <= s.screen && s.spilling === 0), sizes);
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
      const bare = tpl.replace(S, ''); fs.writeFileSync(page2, bare);
      const g1 = py('--check', '--page', page2), g2 = py('--page', page2);
      check('16. a page that lost a marker fails the check and is not written to', g1.ends === 1 && g2.ends === 2 && oneLine(g1) && oneLine(g2) && fs.readFileSync(page2, 'utf8') === bare, [g1, g2]);
      fs.rmSync(dir, { recursive: true, force: true });
    }
  } finally { await browser.close(); }
  console.log(FAILS.length ? '\n' + FAILS.length + ' of ' + N + ' checks FAILED' : '\nall ' + N + ' checks passed');
  process.exit(FAILS.length ? 1 : 0);
})().catch(e => { console.error('test harness error:', e); process.exit(2); });
