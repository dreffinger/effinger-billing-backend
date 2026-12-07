#!/usr/bin/env node
// PLAIN ENGLISH (self-test of the ehpa Main Dashboard page, 12/7/2026)
// Decides: nothing. Opens tools/db/main_dashboard_page.html in a headless browser with a stand-in database (no network, no patient
//   data, no practice figure: every number, title and link below is invented for this test, the day series by a small formula) and
//   proves what the page is relied on for - and what three independent reviews of 12/7/2026 found missing:
//     0. the page is ONE self-contained document: no outside address but its one font stylesheet, and none of the calls a page of
//        this kind must not make (fetch, XMLHttpRequest, WebSocket, dialogs, window.open, print, frames, markup written from text);
//     1. it loads with no script or console error and reads nothing but its own database: the NEWEST document of five collections
//        (status, series, lists, amd, cred), each by collection(name).orderBy('at','desc').limit(1).onSnapshot(next, error), once;
//     2. the nine squares stand in William's order, three rows of three, in each of the five layouts (A to E) at 1280 x 720 and at
//        1440 x 900 - one page: no vertical scroll, nothing off the side, every part inside the window, the stand-in marks showing;
//        and on a day with more to say than the left console of layout E has room for, the console is tightened instead of
//        scrolling inside itself (each line that is cut keeps its full text as its title), and let out again when there is room;
//     3. each of the eight colour schemes applies - Light and Lapis light a light ground, the other six a dark one - differs from the
//        other seven, keeps the text that is read at 4.5:1 or better against what is behind it, shows the graph-paper grid on the
//        ground and on the panels, and is remembered;
//     4. there are no status colours: a day on which every run is late or failed, every column over its limit and the task overdue
//        is drawn in exactly the colours of a day on which all is well, in every layout and every scheme - late and failed are a
//        hollow ring and a bold word;
//     5. an empty database, a database with one collection only, an error, no database, no runtime at all and a database that does
//        not answer each draw their own plain notice - the last one after 10 seconds, and the page keeps listening;
//     6. text from the database never becomes markup, and a link is only made when it starts with https://;
//     7. NO RECORD and ZERO never look the same: a null day is a dotted tick, a recorded zero the dash of the original graph; a null
//        cell is a dash and a 0 is a 0; the words null, NaN and undefined never reach the page;
//     8. a section made from our own records instead of AdvancedMD (source "ours") is MARKED "our records", and its note - like the
//        notes of the report ("1 note") - can be read by a click and from the keyboard, not only by hovering;
//     9. the credentialing task shows why it matters, what comes after it and how many payers are not paying; a document that says
//        nothing is waiting is believed; a document of the older shape still reads;
//    10. Refresh subscribes again exactly once per collection and closes the five old subscriptions; while it reads, Refresh is busy
//        yet keeps the keyboard focus, and what was read stays on the page; a new document arriving through an open subscription is
//        drawn without subscribing again, and neither the focus nor an open note is lost; the page never tries to change a document
//        the database handed over;
//    11. the 7 d / 30 d / All switch changes the days drawn, in All no two bars touch, and the window, the layout and the colour
//        scheme are remembered - or the page simply carries on where the browser refuses to remember anything;
//    12. every time is Eastern whatever zone the viewer is in; a time written without a zone is read as UTC; an old document says
//        its year and its age;
//    13. under 1000 px the page stacks and never overflows sideways, down to 320 px.
// Never touches: AdvancedMD, Neon, Drive, the dashboard's real database, the network (every request is answered here or refused).
// Playwright: loaded with require('playwright') - this repository's node_modules or NODE_PATH first, then the machine's global npm
//   folder. Where it is not installed, or has no Chromium to start, the test prints ONE line that begins with SKIP and ends with exit
//   code 0: nothing was tested, and the line says so. Exit 1: a check failed (a part of the test that the page would not let finish
//   counts as a failed check, by name). Exit 2: the test itself broke.
// The page under test can be another copy: DASHBOARD_PAGE=/path/to/copy.html node tools/selftest/test_main_dashboard_page.js
// Run: node tools/selftest/test_main_dashboard_page.js      (129 checks, about half a minute)
'use strict';
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '..', '..');
const PAGE = process.env.DASHBOARD_PAGE || path.join(ROOT, 'tools', 'db', 'main_dashboard_page.html');
const ORIGIN = 'https://dashboard.test';                                // never resolved: the page is handed over by this test
const COLL = ['status', 'series', 'lists', 'amd', 'cred'];
const SQUARES = ['sq-pulled', 'sq-dos', 'sq-cascade', 'sq-columns', 'sq-sub', 'sq-eff', 'sq-insurance', 'sq-denials', 'sq-questions'];
const LAYOUTS = ['a', 'b', 'c', 'd', 'e'], SCHEMES = ['light', 'lapislight', 'lapis', 'black', 'charcoal', 'midnight', 'navy', 'plum'];

function loadPlaywright() {
  try { return require('playwright'); } catch (e) { if (e.code !== 'MODULE_NOT_FOUND') throw e; }
  try { const g = require('child_process').execSync('npm root -g', { stdio: ['ignore', 'pipe', 'ignore'], timeout: 20000 }).toString().trim(); if (g) return require(path.join(g, 'playwright')); } catch (e) {}
  return null;
}
const skip = why => { console.log('SKIP ' + path.basename(__filename) + ': ' + why + ' - nothing was tested'); process.exit(0); };

// ---- fixtures: the invented documents (begin)
const NOW = '2026-12-07T12:40:00Z', TODAY = '2026-12-07';              // the clock of the page under test: a Monday, 7:40 AM Eastern
const ago = h => new Date(Date.parse(NOW) - h * 36e5).toISOString().replace('.000Z', 'Z');
const dayN = n => new Date(Date.parse(TODAY + 'T12:00:00Z') - n * 864e5).toISOString().slice(0, 10);     // the day n days before today
const DAYS = Array.from({ length: 100 }, (_, i) => dayN(99 - i));        // 100 days, oldest first; the last one is today
// a made-up series: a formula for the first 93 days, then the week this test reads, written out (null = no record, 0 = a recorded zero)
const made = (a, b, m, floor, week) => DAYS.map((_, i) => (i < 93 ? floor + (i * a + b) % m : week[i - 93]));
const series = () => ({ schema: 'ehpa-dashboard-series/1', stamp: 'se1', at: ago(0.6), days: { d: DAYS.slice(),
  pulled: made(37, 11, 41, 0, [31, 18, 44, null, 0, 52, 0]), pulled_not: made(1, 0, 1, 0, [0, 3, 0, 0, 0, 0, 0]),
  dos: made(29, 5, 23, 9, [22, 27, 19, 24, null, 0, 0]), dos_hosp: made(13, 2, 9, 8, [16, 18, 15, 17, null, 0, 0]), dos_not: made(1, 0, 1, 0, [0, 0, 0, 0, 0, 0, 0]),
  casc_checked: made(17, 3, 19, 6, [21, 0, 17, null, 25, 19, 14]), casc_changed: made(7, 1, 5, 0, [2, 0, null, null, 6, 0, 3]), casc_dollars: made(7, 1, 5, 0, [150, 0, null, null, 430, 0, 95]) } });
const PROC = { fine: h => ({ key: 'p-fine', label: 'Process on time', cadence: 'every 2 hours', expect_every_h: 2, last_at: ago(h || 1), last_ok: true, headline: 'all well' }),
  late: { key: 'p-late', label: 'Process late', cadence: 'every 2 hours', expect_every_h: 2, last_at: ago(9), last_ok: true, headline: 'all well' },
  failed: { key: 'p-failed', label: 'Process failed', cadence: 'every night', expect_every_h: 24, last_at: ago(3), last_ok: false, headline: 'the invented reason it failed' },
  demand: { key: 'p-demand', label: 'Process on demand', cadence: 'when asked', last_at: ago(200), last_ok: true },
  never: { key: 'p-never', label: 'Process never run', cadence: 'every week', expect_every_h: 168 } };
const status = () => ({ schema: 'ehpa-dashboard-status/1', stamp: 'st1', at: ago(0.5), by: 'test run', today: TODAY,
  feed: { newest_file: 'invented.csv', last_ingest_at: ago(6), last_ingest_entered: 52, last_check_at: ago(2), last_check_result: 'nothing_new', newest_dos: dayN(1) },
  columns: { at: ago(1), charge_review: 0, claim_inspector: 3, unbilled: 12, exclusions: 25,
    trend: { at: [ago(30), ago(24), ago(18), ago(12), ago(6), ago(1)], charge_review: [2, 0, 1, 0, 0, 0], claim_inspector: [5, 4, 3, 6, 3, 3], unbilled: [9, 14, 30, 12, 11, 12], exclusions: [22, 22, 24, 25, 25, 25] },
    lines: [{ column: 'Unbilled', text: 'waiting on a second plan', visits: 7 }, { column: 'Exclusions', text: 'an invented reason ' + 'that goes on and on '.repeat(8), visits: 25 }] },
  processes: [PROC.fine(), PROC.late, PROC.failed, PROC.demand, PROC.never],
  pages: [{ title: 'Invented billing page', url: 'https://example.org/p/one', group: 'billing' }, { title: 'Second billing page', url: 'https://example.org/p/two', group: 'billing' },
    { title: 'Invented practice page', url: 'https://example.org/p/three', group: 'practice' }, { title: 'Plain http page', url: 'http://example.org/p/four', group: 'billing' },
    { title: 'Script page', url: 'javascript:window.__pwned=1', group: 'practice' }, { title: 'Data page', url: 'data:text/html,<p>x</p>', group: 'practice' }],
  targets: { column_max: 20, hospital_min: 15, hospital_max: 20, expected_share: 0.5 }, notes: ['An invented note for this test.'] });
const lists = () => ({ schema: 'ehpa-dashboard-lists/1', stamp: 'li1', at: ago(0.7), as_of: ago(0.7),
  insurance: { n: 12, usd: 3400, new: 2, url: 'https://example.org/lists#insurance', top: [{ label: 'Invented reason one', n: 7, usd: 2100 }, { label: 'Invented reason two', n: null, usd: 900 }, { label: 'Invented reason three', n: 0, usd: null }] },
  denials: { n: 40, usd: 8800, new: 0, url: 'https://example.org/lists#denials', top: [{ label: 'Invented group one', n: 25, usd: 5000 }, { label: 'Invented group two', n: 15, usd: 3800 }] },
  questions: { n: 0, usd: 0, new: 0, url: 'http://example.org/lists#questions', top: [] } });
const NOTE = { sub: 'Invented note: the claims square is made from our own lists.', eff: 'Invented note: the billed columns are not in our records.', fin: 'Invented note: adjustments are not recorded.' };
const amd = () => ({ schema: 'ehpa-dashboard-amd/1', stamp: 'am1', at: ago(0.8),
  submissions: { from: dayN(13), to: TODAY, claims: 93, dollars: 13950, expected: 6975, posted: 6410, as_of: ago(0.8), source: 'ours', note: NOTE.sub,
    days: { d: DAYS.slice(-14), n: [12, 9, null, 0, 14, 11, 8, 0, 10, 13, null, 7, 9, 0], usd: [1800, 1350, null, 0, 2100, 1650, 1200, 0, 1500, 1950, null, 1050, 1350, 0] } },
  efficiency: { as_of: ago(0.8), source: 'ours', note: NOTE.eff, months: [
    { label: 'Nov', service_received: 1.5, service_posted: 3, service_billed: null, received_posted: 1.5, posted_billed: null },
    { label: 'Dec', service_received: 1, service_posted: 2.5, service_billed: null, received_posted: 1.5, posted_billed: 0 }] },
  financial: { thru: dayN(1), prev_label: 'Nov', cur_label: 'Dec', source: 'ours', note: NOTE.fin, rows: [
    { key: 'days_in_ar', label: 'Days in A/R', cur: 30.5, pct: -2, unit: 'days' }, { key: 'total_ar', label: 'Total A/R', cur: 90000, pct: 1.5, unit: 'usd' },
    { key: 'unbilled', label: 'Unbilled', cur: 5, pct: null, unit: 'count' }, { key: 'excluded', label: 'Excluded', cur: 0, pct: 0, unit: 'count' },
    { key: 'encounters', label: 'Encounters', cur: 310, pct: 4, unit: 'count' }, { key: 'charges', label: 'Charges', cur: 40000, pct: 5, unit: 'usd' },
    { key: 'payments', label: 'Payments', cur: 20000, pct: -3, unit: 'usd' }, { key: 'adjustments', label: 'Adjustments', cur: null, pct: null, unit: 'usd' }] } });
const credNext = () => ({ title: 'Send the invented form', why: 'Until it is sent, one payer holds its claims.', usd_blocked: 4300, due: dayN(-9), next_step: 'Sign the form and send it.', url: 'https://example.org/cred' });
const cred = () => ({ schema: 'ehpa-dashboard-cred/1', stamp: 'cr1', at: ago(3), next: Object.assign(credNext(), { tier: '2', kind: 'payer' }),
  then: [{ title: 'Renew the invented license', usd_blocked: null, due: dayN(-20), tier: '1b' }, { title: 'Return the invented form', usd_blocked: 900, due: dayN(-40), tier: '4' }],
  counts: { overdue: 0, due_14: 2, open: 6, not_paying: 1, usd_not_paying: 4300 }, cutoffs: [{ date: dayN(-20), title: 'Invented license', kind: 'license' }], cutoffs_as_of: ago(3),
  source: { cards: 'live', cards_as_of: ago(3), payers: 'live', calendar: 'read now' } });
const DOCS = change => { const d = { status: [status()], series: [series()], lists: [lists()], amd: [amd()], cred: [cred()] }; if (change) change(d); return d; };
// a good day and a bad day, for the colours: the same documents - on the good day every run is on time, every column under its limit and
// nothing overdue; on the bad day every run is late or failed, every column far over, the task overdue and every change for the worse
const GOOD = () => DOCS(d => { const s = d.status[0]; s.processes = [1, 1.2, 0.5, 1.4].map((h, i) => Object.assign(PROC.fine(h), { key: 'g' + i, label: 'Process ' + (i + 1) }));
  s.columns.unbilled = 2; s.columns.exclusions = 4; d.amd[0].financial.rows.forEach(r => { if (r.pct != null) r.pct = Math.abs(r.pct) + 1; }); });
const BAD = () => DOCS(d => { const s = d.status[0]; s.processes = [PROC.late, PROC.failed, PROC.late, PROC.failed].map((q, i) => Object.assign({}, q, { key: 'b' + i, label: 'Process ' + (i + 1) }));
  s.columns.unbilled = 153; s.columns.exclusions = 87; s.columns.charge_review = 64; s.columns.claim_inspector = 41; d.cred[0].next.due = dayN(12); d.cred[0].counts.overdue = 3; d.lists[0].denials.new = 30;
  d.amd[0].financial.rows.forEach(r => { if (r.pct != null) r.pct = -(Math.abs(r.pct) + 1) * 9; }); d.amd[0].submissions.posted = 12; });
const X = '<img src=x onerror="window.__pwned=1">"\'&<script>window.__pwned=1</script>';                 // text that would be markup if it were ever written as markup
const HOSTILE = () => DOCS(d => { const s = d.status[0], l = d.lists[0], a = d.amd[0], c = d.cred[0];
  s.by = X; s.feed.last_check_result = X; s.notes = [X]; s.columns.lines.forEach(q => { q.column = X; q.text = X; }); s.processes.forEach(p => { p.label = X; p.headline = X; p.cadence = X; });
  s.pages.forEach(p => { p.title = X + ' ' + p.title; }); s.pages.push({ title: X, url: 'https://example.org/p/"onmouseover="window.__pwned=1', group: 'billing' });
  [l.insurance, l.denials, l.questions].forEach(q => { q.url = 'javascript:window.__pwned=1'; q.top = [{ label: X, n: 1, usd: 1 }]; });
  a.submissions.note = X; a.efficiency.note = X; a.financial.note = X; a.financial.prev_label = X; a.financial.cur_label = X; a.financial.rows.forEach(r => { r.label = X; });
  a.efficiency.months.forEach(m => { m.label = X; }); c.next.title = X; c.next.why = X; c.next.next_step = X; c.next.url = 'javascript:window.__pwned=1'; c.then.forEach(t => { t.title = X; }); });
// a day with more to say than the left console of layout E holds at 1280 x 720: seven processes, three of them failed; two full groups of
// links; a task whose every line is long
const LONGDAY = () => DOCS(d => { const s = d.status[0], c = d.cred[0].next; s.by = 'an invented run that was started by hand';
  s.processes = [PROC.failed, PROC.late, PROC.fine(), PROC.failed, PROC.fine(2), PROC.failed, PROC.demand].map((q, i) => Object.assign({}, q, { key: 'k' + i, label: 'Invented process ' + (i + 1) }));
  s.pages = [1, 2, 3, 4, 5, 6, 7, 8].map(i => ({ title: 'Invented billing page ' + i, url: 'https://example.org/b/' + i, group: 'billing' }))
    .concat([1, 2, 3, 4, 5, 6].map(i => ({ title: 'Invented practice page ' + i, url: 'https://example.org/q/' + i, group: 'practice' })));
  c.title = 'Send the invented form together with the two invented attestations'; c.why = 'Until it is sent, one payer holds its claims and the older ones cannot be sent again.';
  c.next_step = 'Sign the form, add the invented copy and send all three to the invented office.'; });
// ---- fixtures (end)

// ---- the stand-in runtime, injected before the page's own script: window.claude.use('db') and a store that knows ONE query
const MOCK = `(() => {
  const cfg = window.__cfg || {}, COLL = ['status', 'series', 'lists', 'amd', 'cred'];
  const rec = window.__rec = { use: [], calls: [], subs: {}, unsubs: {}, refused: [], forbidden: [], changed: [], pending: 0, total: 0, since: 0, noStore: /^(noclaude|nodb|never)$/.test(cfg.mode) };
  // nothing on this page may talk to the outside or open a dialog: each of these is replaced by a recorder that refuses
  for (const k of ['fetch', 'alert', 'confirm', 'prompt', 'open', 'print', 'XMLHttpRequest', 'WebSocket', 'EventSource', 'Worker']) {
    try { window[k] = function () { rec.forbidden.push(k); throw new Error(k + ' is not allowed on this page'); }; } catch (e) {} }
  try { navigator.sendBeacon = () => { rec.forbidden.push('sendBeacon'); return false; }; } catch (e) {}
  // what the viewer saved on an earlier visit - written once, so that a reload keeps what the page itself has saved since
  try { if (cfg.noStorage) { for (const k of ['getItem', 'setItem', 'removeItem']) Storage.prototype[k] = () => { throw new DOMException('storage is refused in this frame', 'SecurityError'); }; }
    else if (!sessionStorage.getItem('__seeded')) { sessionStorage.setItem('__seeded', '1'); for (const [k, v] of Object.entries(cfg.saved || {})) localStorage.setItem(k, v); } } catch (e) {}
  if (cfg.mode === 'noclaude') return;
  const data = JSON.parse(JSON.stringify(cfg.docs || {}));
  const freeze = o => { if (o && typeof o === 'object' && !Object.isFrozen(o)) { Object.freeze(o); Object.values(o).forEach(freeze); } return o; };
  // the store's contract: the newest document by its "at", and nothing it hands over can be changed. The real store freezes its documents;
  // this one does the same through a guard that also WRITES DOWN every attempt (a frozen object fails silently inside a try / catch)
  const guards = new WeakMap();
  const guard = (o, at) => { if (!o || typeof o !== 'object') return o; let g = guards.get(o);
    if (!g) { const no = what => (t, k) => { rec.changed.push(what + ' ' + at + (k === undefined ? '' : '.' + String(k))); return false; };
      g = new Proxy(o, { get: (t, k, r) => guard(Reflect.get(t, k, r), at + '.' + String(k)), set: no('set'), defineProperty: no('define'), deleteProperty: no('delete'), setPrototypeOf: no('setPrototypeOf'), preventExtensions: no('preventExtensions') }); guards.set(o, g); }
    return g; };
  const snap = name => { const docs = (data[name] || []).slice().sort((a, b) => (a.at < b.at ? 1 : a.at > b.at ? -1 : 0)).slice(0, 1), meta = { fromCache: false, hasPendingWrites: false };
    return freeze({ docs: docs.map(d => ({ id: String(d.stamp), exists: true, data: () => guard(JSON.parse(JSON.stringify(d)), name), metadata: meta })), size: docs.length, empty: !docs.length, docChanges: () => [], metadata: meta }); };
  const refuse = what => { rec.refused.push(what); throw Object.assign(new Error('the stand-in store refuses: ' + what), { code: 'invalid_argument' }); };
  const only = (o, what) => new Proxy(o, { get(t, k) { if (k in t || typeof k === 'symbol' || k === 'then') return t[k]; return refuse(what + '.' + String(k)); } });
  const listeners = [], held = [];
  // first answers come at once - or, with cfg.hold, when the test lets them go (window.__go), so that it can look at the page while it reads
  const soon = fn => { if (cfg.hold) held.push(fn); else Promise.resolve().then(fn); };
  window.__go = () => { const h = held.splice(0); h.forEach(f => f()); return h.length; };
  const query = name => only({ onSnapshot(next, err) {
    rec.calls.push('onSnapshot(' + typeof next + ',' + typeof err + ')'); if (typeof next !== 'function' || typeof err !== 'function') refuse('onSnapshot without both callbacks');
    rec.subs[name] = (rec.subs[name] || 0) + 1; rec.total++; rec.since++; rec.pending++;
    let open = true, first = true; const heard = () => { if (first) { first = false; rec.pending--; } };
    const L = { name, next, get open() { return open; } }; listeners.push(L);
    const fail = (code, msg) => { if (!open) return; heard(); open = false; err(Object.assign(new Error(msg), { code })); };
    if (cfg.mode === 'silent') { /* a database that never answers */ }
    else if (cfg.mode === 'errorfirst') soon(() => fail('permission_denied', 'This page has no database grant.'));
    else soon(() => { if (!open) return; heard(); next(snap(name)); if (cfg.mode === 'error' && name === 'status') Promise.resolve().then(() => fail('unavailable', 'The database could not be reached.')); });
    return function unsubscribe() { if (open) { open = false; heard(); rec.unsubs[name] = (rec.unsubs[name] || 0) + 1; } };
  } }, 'query');
  const store = only({ collection(name) { rec.calls.push('collection(' + JSON.stringify(name) + ')'); if (!COLL.includes(name)) refuse('collection ' + name);
    return only({ orderBy(f, d) { rec.calls.push('orderBy(' + JSON.stringify(f) + ',' + JSON.stringify(d) + ')'); if (f !== 'at' || d !== 'desc') refuse('orderBy ' + f + ' ' + d);
      return only({ limit(n) { rec.calls.push('limit(' + n + ')'); if (n !== 1) refuse('limit ' + n); return query(name); } }, 'query'); } }, 'collection'); } }, 'store');
  // a new document arriving while the page is open
  window.__push = (name, doc) => { data[name] = (data[name] || []).concat([JSON.parse(JSON.stringify(doc))]); listeners.forEach(L => { if (L.name === name && L.open) L.next(snap(name)); }); };
  window.claude = Object.freeze({ use(what) { rec.use.push(what); rec.since = 0; if (what !== 'db') { rec.refused.push('use ' + what); return Promise.resolve(null); }
    return cfg.mode === 'nodb' ? Promise.resolve(null) : cfg.mode === 'never' ? new Promise(() => {}) : Promise.resolve(store); } });
})();`;

const FAILS = []; let N = 0; const OPEN = [];
// one numbered part of the test. Where the page is so wrong that a part cannot go on (something to press is not there, the database was
// asked the wrong thing), that part FAILS by name with what stopped it, the pages it had open are closed, and the test goes on
async function part(n, fn) {
  try { await fn(); } catch (e) { check(n + '. this part of the test could not be finished', false, String((e && e.message) || e).split('\n')[0].slice(0, 300)); }
  while (OPEN.length) { try { await OPEN.pop().close(); } catch (e) {} }
}
const check = (name, ok, detail) => { N++; console.log((ok ? 'ok   ' : 'FAIL ') + name + (ok || detail === undefined ? '' : '  -> ' + JSON.stringify(detail))); if (!ok) FAILS.push(name); };
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const HTML = fs.readFileSync(PAGE, 'utf8');
const ONE_QUERY = COLL.flatMap(n => ['collection("' + n + '")', 'orderBy("at","desc")', 'limit(1)', 'onSnapshot(function,function)']);

let browser;
// cfg: mode (ok | noclaude | nodb | never | silent | error | errorfirst), docs, saved (localStorage), noStorage, hold, width, height, tz
async function open(cfg) {
  cfg = Object.assign({ mode: 'ok', width: 1280, height: 720, tz: 'Asia/Tokyo' }, cfg); if (!cfg.docs) cfg.docs = DOCS();
  const ctx = await browser.newContext({ viewport: { width: cfg.width, height: cfg.height }, timezoneId: cfg.tz, locale: 'en-US' });
  OPEN.push(ctx); ctx.setDefaultTimeout(5000);                         // nothing here takes seconds: a part that is not there fails fast
  await ctx.clock.install({ time: new Date(NOW) });                    // the page's clock starts at NOW and runs on by itself
  const page = await ctx.newPage(), errors = [], asked = [];
  page.on('pageerror', e => errors.push('script error: ' + e)); page.on('console', m => { if (m.type() === 'error') errors.push('console error: ' + m.text()); });
  await page.route('**/*', r => { const u = r.request().url(); if (u === ORIGIN + '/') return r.fulfill({ contentType: 'text/html; charset=utf-8', body: HTML });
    asked.push(u); return /^https:\/\/fonts\.googleapis\.com\/css2\?/.test(u) ? r.fulfill({ contentType: 'text/css', body: '' }) : r.abort(); });   // the font stylesheet: an empty answer, no network
  await page.addInitScript(c => { window.__cfg = c; }, { mode: cfg.mode, docs: cfg.docs, saved: cfg.saved || {}, noStorage: !!cfg.noStorage, hold: !!cfg.hold });
  await page.addInitScript({ content: MOCK });
  await page.goto(ORIGIN + '/');
  const frames = n => page.evaluate(k => new Promise(r => { const f = () => (k-- > 0 ? requestAnimationFrame(f) : r()); f(); }), n || 3);
  // at rest: the page has subscribed since it last asked for the database and every subscription has had its first answer (or the view has
  // no store, or the store has refused what it was asked), and the graphs have been redrawn
  const settle = async () => {
    try { await page.waitForFunction(() => { const r = window.__rec; return !!r && r.pending === 0 && (r.noStore || r.refused.length > 0 || (r.use.length > 0 && r.since >= 5)); }, null, { timeout: 10000 }); }
    catch (e) { const r = await page.evaluate(() => JSON.parse(JSON.stringify(window.__rec || null))).catch(() => null);
      throw new Error('the page did not come to rest in 10 seconds' + (r ? ': it asked for the database ' + r.use.length + ' time(s), opened ' + r.total + ' subscription(s), ' + r.pending + ' still unanswered' : '')); }
    await frames(3); };
  if (cfg.mode !== 'silent' && !cfg.hold) await settle();
  const t = {
    page, errors, asked, frames, settle, close: () => ctx.close(),
    rec: () => page.evaluate(() => JSON.parse(JSON.stringify(window.__rec))),
    text: sel => page.evaluate(s => { const e = document.querySelector(s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : null; }, sel),
    texts: sel => page.evaluate(s => [...document.querySelectorAll(s)].map(e => e.textContent.replace(/\s+/g, ' ').trim()), sel),
    count: sel => page.evaluate(s => document.querySelectorAll(s).length, sel),
    attr: (sel, a) => page.evaluate(([s, k]) => { const e = document.querySelector(s); return e ? e.getAttribute(k) : null; }, [sel, a]),
    notice: () => page.evaluate(() => { const n = document.querySelector('#notice'); return n.hidden ? '' : n.textContent; }),
    press: async (group, key, value) => { await page.click('#' + group + ' button[data-' + key + '="' + value + '"]'); await frames(3); },
    size: async (w, h) => { await page.setViewportSize({ width: w, height: h }); await frames(4); },
    saved: k => page.evaluate(x => { try { return localStorage.getItem(x); } catch (e) { return 'refused'; } }, k),
    push: async (name, doc) => { await page.evaluate(([n, d]) => window.__push(n, d), [name, doc]); await frames(3); },
    go: async () => { const n = await page.evaluate(() => window.__go()); await settle(); return n; },      // let the held answers go
    // where everything is: the window, the document, the nine squares, the other parts, the marks
    geo: () => page.evaluate(() => { const de = document.documentElement, box = e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom].map(v => Math.round(v * 10) / 10); };
      const sq = [...document.querySelectorAll('#sqs > article.sq')], one = s => { const e = document.querySelector(s); return e && e.getClientRects().length ? box(e) : null; };
      // the quick links: layouts C and E lay the links out without a box of their own around them, so the box here is the one around the links themselves
      const all = s => { const b = [...document.querySelectorAll(s)].filter(e => e.getClientRects().length).map(box); return b.length ? [Math.min(...b.map(x => x[0])), Math.min(...b.map(x => x[1])), Math.max(...b.map(x => x[2])), Math.max(...b.map(x => x[3]))] : null; };
      return { vw: de.clientWidth, vh: de.clientHeight, sw: de.scrollWidth, sh: de.scrollHeight, layout: de.getAttribute('data-layout'), fit: de.getAttribute('data-fit'), ids: sq.map(e => e.id), sq: sq.map(box),
        wide: sq.filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.id),
        scrolls: [...document.querySelectorAll('#cock, #cock *')].filter(e => { const c = getComputedStyle(e); return (/auto|scroll/.test(c.overflowY) && e.scrollHeight > e.clientHeight + 1) || (/auto|scroll/.test(c.overflowX) && e.scrollWidth > e.clientWidth + 1); }).map(e => e.id || e.className),
        parts: { bar: one('#bar'), fin: one('#fin'), cred: one('#cred'), runs: one('#runs'), links: all('#links a.lk'), title: one('#bar h1'), fresh: one('#fresh'), refresh: one('#refresh') },
        marks: { notes: one('#notes'), sub: one('#sq-sub .src'), eff: one('#sq-eff .src'), fin: one('#fin-src .src') },
        fin: document.querySelectorAll('#fin-cells .fc').length, runs: document.querySelectorAll('#runs-in .run').length, links: document.querySelectorAll('#links a.lk').length }; }),
    // the bars of one graph, left to right: [class, x, width]
    bars: sel => page.evaluate(s => [...document.querySelectorAll(s + ' svg rect:not(.hit), ' + s + ' svg line.b-norec')].map(e => { const b = e.getBBox(); return [e.getAttribute('class'), Math.round(b.x * 10) / 10, Math.round(b.width * 10) / 10]; }).sort((p, q) => p[1] - q[1]), sel),
    marks: (sel, cls) => page.evaluate(([s, c]) => document.querySelectorAll(s + ' svg .' + c).length, [sel, cls]),
    pop: () => page.evaluate(() => { const p = document.querySelector('#pop'); return p.hidden ? null : [...p.querySelectorAll('p')].map(x => x.textContent); }),
    // every colour in use on the page: text, grounds, borders, and the fills and strokes of the graphs
    colours: () => page.evaluate(() => { const out = new Set(), clear = /^(rgba\(0, 0, 0, 0\)|transparent|none)$/;
      const box = (c, text) => { if (text) out.add(c.color); if (!clear.test(c.backgroundColor)) out.add(c.backgroundColor); if (c.backgroundImage !== 'none') out.add(c.backgroundImage);
        for (const s of ['Top', 'Right', 'Bottom', 'Left']) if (parseFloat(c['border' + s + 'Width']) > 0 && c['border' + s + 'Style'] !== 'none' && !clear.test(c['border' + s + 'Color'])) out.add(c['border' + s + 'Color']);
        if (c.outlineStyle !== 'none' && parseFloat(c.outlineWidth) > 0) out.add(c.outlineColor); if (c.boxShadow !== 'none') out.add(c.boxShadow); };
      for (const e of document.querySelectorAll('#cock, #cock *')) { if (!e.getClientRects().length) continue; const c = getComputedStyle(e);
        if (e instanceof SVGElement && !(e instanceof SVGSVGElement)) { for (const k of ['fill', 'stroke']) if (!clear.test(c[k])) out.add(c[k]); continue; }
        box(c, [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
        for (const ps of ['::before', '::after']) { const q = getComputedStyle(e, ps); if (q.content !== 'none' && q.display !== 'none') box(q, /[^"'\s]/.test(q.content.replace(/^["']|["']$/g, ''))); } }
      return [...out].sort(); }),
  };
  return t;
}

(async () => {
  const pw = loadPlaywright();
  if (!pw) skip('Playwright is not installed here (npm install -g playwright, then npx playwright install chromium)');
  try { browser = await pw.chromium.launch(); } catch (e) { skip('Playwright has no Chromium to start here (npx playwright install chromium): ' + String((e && e.message) || e).split('\n')[0]); }
  try {
    // ---------- 0: one self-contained document
    await part('0', async () => {
      const urls = [...new Set(HTML.match(/https?:\/\/[^\s"'<>)\\]+/g) || [])], outside = urls.filter(u => !/^https:\/\/fonts\.googleapis\.com\/css2\?family=Quicksand[^ ]*JetBrains\+Mono/.test(u) && u !== 'http://www.w3.org/2000/svg');
      check('0. the page names no outside address but its one font stylesheet (Quicksand + JetBrains Mono)', outside.length === 0 && urls.length === 2, urls);
      const banned = ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'fetch(', 'XMLHttpRequest', 'WebSocket', 'EventSource', 'sendBeacon', 'alert(', 'confirm(', 'prompt(', 'window.open', '.print(', '<iframe', '<object', '<embed', '<form', '<img', 'srcdoc', 'javascript:', ' download'];
      check('0. its source has none of the calls or tags a page of this kind must not use', banned.every(w => !HTML.includes(w)), banned.filter(w => HTML.includes(w)));
      check('0. its script and its styles are inline: one stylesheet link (the fonts), no script file', (HTML.match(/<link\b/g) || []).length === 1 && !/<script[^>]+src=/i.test(HTML) && (HTML.match(/<script>/g) || []).length === 2, (HTML.match(/<(link|script)\b[^>]*>/g) || []).map(s => s.slice(0, 60)));
    });

    // ---------- 1: loads clean and reads only its own five collections, with the one allowed query
    await part('1', async () => {
      const t = await open({});
      const r = await t.rec();
      check('1. the page loads with no script error and no console error', t.errors.length === 0, t.errors);
      check('1. it asks the network for one thing only: the font stylesheet (answered empty here)', t.asked.length === 1 && /^https:\/\/fonts\.googleapis\.com\/css2\?family=Quicksand/.test(t.asked[0]), t.asked);
      check('1. it never calls fetch, XMLHttpRequest, WebSocket, a dialog, window.open or print', r.forbidden.length === 0, r.forbidden);
      check('1. it never tries to change a document the database handed over', r.changed.length === 0, r.changed.slice(0, 6));
      check('1. it asks the runtime for the database once, and for nothing else', same(r.use, ['db']), r.use);
      check('1. it reads the five collections, each with collection(name).orderBy("at","desc").limit(1).onSnapshot(next, error)', same(r.calls, ONE_QUERY) && r.refused.length === 0, { calls: r.calls, refused: r.refused });
      check('1. one live subscription per collection, none closed', COLL.every(n => r.subs[n] === 1) && Object.keys(r.unsubs).length === 0, { subs: r.subs, unsubs: r.unsubs });
      check('1. the bar carries the title, the freshness line, the three switches and Refresh', (await t.text('#bar h1')) === 'ehpa Main Dashboard' && (await t.page.title()) === 'ehpa Main Dashboard'
        && same(await t.texts('#win button'), ['7 d', '30 d', 'All']) && same(await t.texts('#lay button'), ['A', 'B', 'C', 'D', 'E']) && (await t.count('#pal button')) === 8 && (await t.text('#refresh')) === 'Refresh',
      [await t.text('#bar h1'), await t.texts('#win button'), await t.texts('#lay button'), await t.count('#pal button')]);
      check('1. the freshness line says when the report was written, in Eastern time, how long ago and by what', (await t.text('#fresh')) === 'Updated 7:10 AM ET, 30 min ago, by test run', await t.text('#fresh'));
      check('1. the eight financial-health numbers, each with its change; a count says what it counts', same(await t.texts('#fin-cells .fc .v'), ['30.5', '$90,000', '5 visits', '0 visits', '310 visits', '$40,000', '$20,000', '–'])
        && same(await t.texts('#fin-cells .fc .d'), ['2%', '1.5%', '–', '0%', '4%', '5%', '3%', '']), [await t.texts('#fin-cells .fc .v'), await t.texts('#fin-cells .fc .d')]);
      check('1. the four Claim Center counts, each with its trend line, and the reason lines with their visit counts', same(await t.texts('#sq-columns .col .v'), ['0', '3', '12', '25']) && (await t.count('#sq-columns .spark svg')) === 4
        && same(await t.texts('#sq-columns .ln .lc'), ['(7)', '(25)']), [await t.texts('#sq-columns .col .v'), await t.texts('#sq-columns .ln .lc')]);
      check('1. claims submitted: the total, the claim count, the days, about half expected, posted', (await t.attr('#sq-sub [data-big]', 'title')) === '$13,950 submitted in 93 claims, Nov 24 to Dec 7'
        && /^about half expected: \$6,975 · posted in the same days: \$6,410/.test(await t.attr('#sq-sub [data-cap]', 'title')), [await t.attr('#sq-sub [data-big]', 'title'), await t.attr('#sq-sub [data-cap]', 'title')]);
      check('1. claims efficiency says its unit', /in days/.test(await t.text('#h-eff')), await t.text('#h-eff'));
      check('1. the three lists: count, dollars pending, breakdown, "as of", new', (await t.attr('#sq-insurance .bigrow', 'title')) === 'Insurance to add: 12 · $3,400 pending' && /^as of 6:58 AM ET 2 new$/.test(await t.attr('#sq-insurance [data-foot]', 'title'))
        && (await t.attr('#sq-denials .bigrow', 'title')) === 'Denials: 40 · $8,800 pending', [await t.attr('#sq-insurance .bigrow', 'title'), await t.attr('#sq-insurance [data-foot]', 'title'), await t.attr('#sq-denials .bigrow', 'title')]);
      await t.close();
    });

    // ---------- 2: nine squares, three rows of three, five layouts, two screens, one page
    await part('2', async () => {
      const t = await open({ width: 1280, height: 720 });
      for (const [w, h] of [[1280, 720], [1440, 900]]) {
        await t.size(w, h);
        for (const lay of LAYOUTS) {
          await t.press('lay', 'lay', lay); const g = await t.geo(), bad = [], near = (a, b) => Math.abs(a - b) <= 1;
          if (g.layout !== lay) bad.push('layout is ' + g.layout);
          if (!same(g.ids, SQUARES)) bad.push('squares out of order: ' + g.ids.join(','));
          if (g.sh > g.vh) bad.push('vertical scroll: ' + g.sh + ' > ' + g.vh);
          if (g.sw > g.vw) bad.push('sideways overflow: ' + g.sw + ' > ' + g.vw);
          if (g.sq.length === 9) {
            for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) { const q = g.sq[r * 3 + c];
              if (!near(q[1], g.sq[r * 3][1]) || !near(q[3], g.sq[r * 3][3])) bad.push('row ' + (r + 1) + ' is not one row');
              if (!near(q[0], g.sq[c][0]) || !near(q[2], g.sq[c][2])) bad.push('column ' + (c + 1) + ' is not one column');
              if (q[3] - q[1] < 149 || q[2] - q[0] < 200) bad.push(SQUARES[r * 3 + c] + ' is ' + Math.round(q[2] - q[0]) + ' x ' + Math.round(q[3] - q[1])); }
            if (!(g.sq[0][3] <= g.sq[3][1] && g.sq[3][3] <= g.sq[6][1] && g.sq[0][2] <= g.sq[1][0] && g.sq[1][2] <= g.sq[2][0])) bad.push('rows or columns overlap');
          }
          const inside = (name, b) => { if (!b) bad.push(name + ' is not shown'); else if (b[0] < -1 || b[1] < -1 || b[2] > g.vw + 1 || b[3] > g.vh + 1) bad.push(name + ' leaves the window: ' + b.join(',')); };
          g.sq.forEach((b, i) => inside(SQUARES[i], b)); Object.entries(g.parts).forEach(([k, b]) => inside(k, b));
          Object.entries(g.marks).forEach(([k, b]) => inside(k === 'notes' ? 'the notes mark' : 'the "our records" mark of ' + k, b));
          if (g.wide.length) bad.push('wider than its square: ' + g.wide.join(','));
          if (g.scrolls.length) bad.push('scrolls inside the page: ' + g.scrolls.join(','));
          if (g.fit !== null) bad.push('the console is tightened (step ' + g.fit + ') although everything fits');
          if (g.fin !== 8 || g.runs !== 5 || g.links !== 3) bad.push('financial cells ' + g.fin + ', back-end rows ' + g.runs + ', links ' + g.links);
          check('2. layout ' + lay.toUpperCase() + ' at ' + w + ' x ' + h + ': nine squares in order, 3 x 3, one page, every part and mark inside the window', bad.length === 0, [...new Set(bad)]);
        }
      }
      check('2. no script error in any layout', t.errors.length === 0, t.errors);
      await t.close();
      // layout E keeps the bar, the eight numbers, the task, the back end and the links in one column: a day with more to say than the
      // column holds is tightened a step at a time, never scrolled - and only for as long as it does not fit
      const e = await open({ width: 1280, height: 720, docs: LONGDAY(), saved: { 'ehpa-dash-layout': 'e' } }), g = await e.geo(), bad = [];
      const lines = await e.page.evaluate(() => ['.ct', '.cw', '.cn'].map(s => { const x = document.querySelector('#cred-body ' + s); return x ? [x.textContent, x.getAttribute('title') || ''] : null; }));
      if (g.layout !== 'e') bad.push('layout is ' + g.layout);
      if (g.fit === null) bad.push('the console was not tightened');
      if (g.scrolls.length) bad.push('scrolls inside the page: ' + g.scrolls.join(','));
      if (g.sh > g.vh || g.sw > g.vw) bad.push('the page scrolls: ' + g.sw + ' x ' + g.sh + ' in ' + g.vw + ' x ' + g.vh);
      Object.entries(g.parts).forEach(([k, b]) => { if (!b) bad.push(k + ' is not shown'); else if (b[0] < -1 || b[1] < -1 || b[2] > g.vw + 1 || b[3] > g.vh + 1) bad.push(k + ' leaves the window: ' + b.join(',')); });
      if (g.runs !== 7 || g.links !== 14) bad.push('back-end rows ' + g.runs + ', links ' + g.links);
      if (!lines.every(l => l && l[1].indexOf(l[0].replace(/^Next: /, '')) >= 0)) bad.push('a line of the task has no title with its full text: ' + JSON.stringify(lines));
      check('2. layout E at 1280 x 720 on a day with more to say than its console holds: tightened, not scrolled - every part inside the window, every line of the task with its full text as title', bad.length === 0, bad);
      await e.size(1440, 900); const roomy = await e.geo();
      check('2. ...and let out again in a window with room for all of it (1440 x 900)', roomy.fit === null && roomy.scrolls.length === 0 && roomy.sh <= roomy.vh, [roomy.fit, roomy.scrolls, roomy.sh, roomy.vh]);
      await e.size(1280, 720); await e.press('lay', 'lay', 'a'); const inA = await e.geo(); await e.press('lay', 'lay', 'e'); const inE = await e.geo();
      check('2. ...tightened again when the window is short again, in layout E only (A is left as it is)', inA.fit === null && inA.scrolls.length === 0 && inE.fit === g.fit && inE.scrolls.length === 0 && e.errors.length === 0, [inA.fit, inA.scrolls, inE.fit, g.fit, inE.scrolls, e.errors]);
      await e.close();
    });

    // ---------- 3 + 4: the eight colour schemes; no status colours in any of them
    await part('3 + 4', async () => {
      const good = await open({ docs: GOOD(), width: 1440, height: 900 }), bad = await open({ docs: BAD(), width: 1440, height: 900 });
      // the text that is read - on the ground (the bar, the links) and on a panel - against the colour that is really behind it
      const READ = ['#bar h1', '#fresh', '#win button[aria-pressed="true"]', '#win button[aria-pressed="false"]', '#refresh', '#links .lt', '#h-pulled', '#sq-pulled [data-cap]', '#sq-pulled [data-hx]', '#sq-columns .col .k', '#sq-columns .col .v', '#sq-columns .ln',
        '#sq-sub [data-big]', '#sq-eff .c b', '#sq-insurance .bigrow', '#sq-insurance .top .l', '#sq-insurance [data-foot]', '#fin-cells .k', '#fin-cells .v', '#fin-cells .d', '#cred-body .ct', '#cred-body .cw', '#cred-sub', '#runs-in .rn', '#runs-in .ra'];
      const look = () => good.page.evaluate(READ => { const cs = s => getComputedStyle(document.querySelector(s)), rgb = c => (c.match(/[\d.]+/g) || []).map(Number);
        const lum = c => { const m = c.slice(0, 3).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]; };
        const behind = e => { for (let x = e; x; x = x.parentElement) { const c = rgb(getComputedStyle(x).backgroundColor); if (c.length === 3 || c[3] > 0.5) return c; } return [255, 255, 255]; };
        const ratio = e => { const a = lum(rgb(getComputedStyle(e).color)), b = lum(behind(e)); return Math.round((Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05) * 100) / 100; };
        return { scheme: document.documentElement.getAttribute('data-ehpa'), pressed: [...document.querySelectorAll('#pal button[aria-pressed="true"]')].map(b => b.getAttribute('data-pal')), ground: cs('body').backgroundColor, grid: cs('body').backgroundImage, panel: cs('#sq-pulled').backgroundColor, panelGrid: cs('#sq-pulled').backgroundImage, ink: cs('#bar h1').color,
          lum: ['body', '#sq-pulled'].map(s => Math.round(lum(rgb(cs(s).backgroundColor)) * 100) / 100).concat(Math.round(lum(rgb(cs('#bar h1').color)) * 100) / 100),      // how light the ground, a panel and the ink are (0 black, 1 white)
          read: READ.filter(s => document.querySelector(s)).length, low: READ.map(s => { const e = document.querySelector(s); return [s, e ? ratio(e) : 0]; }).filter(q => q[1] < 4.5) }; }, READ);
      const seen = [], differ = {}; let pairs = 0, fewest = 99;
      for (const s of SCHEMES) {
        await Promise.all([good.press('pal', 'pal', s), bad.press('pal', 'pal', s)]); const k = await look(); seen.push(k);
        // Light and Lapis light are light grounds with dark ink; the other six are dark grounds with light ink
        const dark = !/^(light|lapislight)$/.test(s), kind = dark ? k.lum[0] < 0.2 && k.lum[1] < 0.25 && k.lum[2] > 0.6 : k.lum[0] > 0.6 && k.lum[1] > 0.6 && k.lum[2] < 0.2;
        check('3. colour scheme ' + s + ' applies: the page, its button, a ' + (dark ? 'dark' : 'light') + ' ground, the text that is read at 4.5:1 or better against what is behind it, the grid on the ground and on the panels',
          k.scheme === s && same(k.pressed, [s]) && kind && k.read === READ.length && k.low.length === 0 && /gradient/.test(k.grid) && /gradient/.test(k.panelGrid), k);
        for (const lay of LAYOUTS) {
          await Promise.all([good.press('lay', 'lay', lay), bad.press('lay', 'lay', lay)]); const [cg, cb] = await Promise.all([good.colours(), bad.colours()]);
          const only = { 'bad day only': cb.filter(c => !cg.includes(c)), 'good day only': cg.filter(c => !cb.includes(c)) }; pairs++; fewest = Math.min(fewest, cg.length);
          if (only['bad day only'].length || only['good day only'].length) differ[s + ' ' + lay.toUpperCase()] = only;
        }
      }
      check('3. the eight schemes are eight different looks (ground, panel and ink)', new Set(seen.map(k => k.ground + '|' + k.panel + '|' + k.ink)).size === 8, seen.map(k => [k.scheme, k.ground, k.panel, k.ink]));
      check('4. a bad day and a good day are drawn in exactly the same colours, in all five layouts of all eight schemes (no green-to-red)', Object.keys(differ).length === 0 && pairs === 40 && fewest >= 8, { pairs, fewest, differ });
      check('3. the chosen scheme is saved under ehpa-dash-palette', (await good.saved('ehpa-dash-palette')) === 'plum', await good.saved('ehpa-dash-palette'));
      await good.page.reload(); await good.settle();
      check('3. ... and is back after a reload', (await good.attr('html', 'data-ehpa')) === 'plum' && (await good.attr('#pal button[data-pal="plum"]', 'aria-pressed')) === 'true', await good.attr('html', 'data-ehpa'));
      // late and failed are a FORM, not a colour: a hollow ring and a bold word (the page of section 1 again, in Light)
      const t = await open({});
      const rows = await t.page.evaluate(() => [...document.querySelectorAll('#runs-in .run')].map(r => { const d = getComputedStyle(r.querySelector('.dot')), w = r.querySelector('.rw');
        return { name: r.querySelector('.rn').textContent, word: w ? w.textContent : '', bold: w ? Number(getComputedStyle(w).fontWeight) >= 600 : null, hollow: /^rgba\(0, 0, 0, 0\)$/.test(d.backgroundColor) && parseFloat(d.borderTopWidth) > 0, ink: getComputedStyle(r.querySelector('.rn')).color, age: (r.querySelector('.ra') || {}).textContent || '', title: r.title }; }));
      const by = n => rows.find(r => r.name === n) || {};
      check('4. back end: a late run and a failed run are a hollow ring and a bold word, an on-time run a filled dot - all in the same ink',
        by('Process late').hollow && by('Process late').word === 'late' && by('Process late').bold && by('Process failed').hollow && by('Process failed').word === 'failed' && by('Process failed').bold
        && !by('Process on time').hollow && by('Process on time').word === '' && new Set(rows.map(r => r.ink)).size === 1, rows.map(r => [r.name, r.word, r.hollow, r.ink]));
      check('4. back end: the count says what failed and what is late; a run with no cadence is counted "on demand", one never run "not run yet"', (await t.text('#runs-sub')) === '1 failed · 1 late'
        && (await t.attr('#runs-sub', 'title')) === '1 failed, 1 late, 1 on time, 1 on demand, 1 not run yet' && !by('Process on demand').hollow && by('Process on demand').word === '' && /no run yet/.test(by('Process never run').age),
      [await t.text('#runs-sub'), await t.attr('#runs-sub', 'title'), by('Process never run').age]);
      check('4. back end: the reason a run failed is on its row', /the invented reason it failed/.test(by('Process failed').title) && (await t.text('#runs-in .run.fail .rhl')) === 'the invented reason it failed', by('Process failed').title);
      check('3 + 4. no script error', good.errors.length + bad.errors.length + t.errors.length === 0, good.errors.concat(bad.errors, t.errors));
      await good.close(); await bad.close(); await t.close();
    });

    // ---------- 5: the states of the database, each with its own plain notice
    await part('5', async () => {
      const nones = t => t.page.evaluate(() => { const c = {}; document.querySelectorAll('#cock .none').forEach(e => { c[e.textContent] = (c[e.textContent] || 0) + 1; }); return c; });
      let t = await open({ docs: { status: [], series: [], lists: [], amd: [], cred: [] } });
      check('5. an empty database: the first-run notice, and every part says "Not captured yet"', /^Nothing has been reported here yet\./.test(await t.notice()) && (await t.text('#fresh')) === 'No report has been written yet'
        && same(Object.keys(await nones(t)), ['Not captured yet']) && (await nones(t))['Not captured yet'] >= 13 && t.errors.length === 0, [await t.notice(), await t.text('#fresh'), await nones(t), t.errors]);
      await t.close();
      t = await open({ docs: { status: [status()] } });
      check('5. one collection only (status): what it carries is drawn, the rest says "Not captured yet", no notice, no error', (await t.notice()) === '' && (await t.text('#fresh')) === 'Updated 7:10 AM ET, 30 min ago, by test run'
        && same(await t.texts('#sq-columns .col .v'), ['0', '3', '12', '25']) && (await t.count('#runs-in .run')) === 5 && (await t.count('#links a.lk')) === 3
        && same(await t.texts('#sq-pulled .none, #sq-dos .none, #sq-cascade .none, #sq-sub .none, #sq-eff .none, #sq-insurance .none, #fin-cells .none, #cred-body .none'), Array(8).fill('Not captured yet')) && t.errors.length === 0,
      [await t.notice(), await nones(t), t.errors]);
      await t.close();
      t = await open({ mode: 'error' });
      check('5. an error after the first answer: the notice names it, and what was read stays on the page', (await t.notice()) === 'Database error on status: unavailable - The database could not be reached. What is shown may be out of date; Refresh tries again.'
        && same(await t.texts('#sq-columns .col .v'), ['0', '3', '12', '25']) && t.errors.length === 0, [await t.notice(), t.errors]);
      await t.close();
      t = await open({ mode: 'errorfirst' });
      check('5. an error before any answer: the notice says nothing could be read, the parts say "Could not be read"', (await t.notice()) === 'Database error on status: permission_denied - This page has no database grant. Nothing could be read; Refresh tries again.'
        && same(Object.keys(await nones(t)), ['Could not be read']) && t.errors.length === 0, [await t.notice(), await nones(t), t.errors]);
      await t.close();
      t = await open({ mode: 'nodb' });
      check('5. a view with no database: the notice says so, the parts say "No database here"', (await t.notice()) === 'The database is not available in this view. Open the page inside claude.ai while signed in.'
        && same(Object.keys(await nones(t)), ['No database here']) && t.errors.length === 0, [await t.notice(), await nones(t), t.errors]);
      await t.close();
      t = await open({ mode: 'noclaude' });
      check('5. opened outside claude.ai (no runtime at all): the notice says where to open it', (await t.notice()) === 'Open this page inside claude.ai to read the database.' && t.errors.length === 0, [await t.notice(), t.errors]);
      await t.close();
      for (const [mode, what] of [['silent', 'a database that does not answer'], ['never', 'a runtime that never hands the database over']]) {
        t = await open({ mode }); await t.frames(3); await t.page.evaluate(() => { window.__sameDocument = true; });
        const before = [await t.notice(), Object.keys(await nones(t))];
        await t.page.clock.fastForward(10200); await t.frames(3);
        const r = await t.rec();
        check('5. ' + what + ': "Reading the database…" at first, the plain notice after 10 seconds - no reload, still listening', before[0] === '' && same(before[1], ['Reading the database…'])
          && (await t.notice()) === 'The database has not answered yet. It may be unreachable from here.' && (await t.page.evaluate(() => window.__sameDocument === true)) && Object.keys(r.unsubs).length === 0 && same(r.use, ['db']) && t.errors.length === 0,
        [before, await t.notice(), r.unsubs, r.use, t.errors]);
        await t.close();
      }
    });

    // ---------- 6: text from the database never becomes markup; only https links are made
    await part('6', async () => {
      const t = await open({ docs: HOSTILE(), width: 1440, height: 900 });
      for (const lay of ['a', 'b']) {
        await t.press('lay', 'lay', lay); await t.page.click('#notes'); await t.page.hover('#sq-sub .src');
        const f = await t.page.evaluate(() => ({ pwned: window.__pwned, made: document.querySelectorAll('img, iframe, object, embed, form, input, video, audio, link[rel=import]').length, scripts: document.querySelectorAll('script').length,
          handlers: [...document.querySelectorAll('*')].filter(e => [...e.attributes].some(a => /^on/i.test(a.name))).length, links: [...document.querySelectorAll('a')].map(a => a.getAttribute('href')),
          shown: document.querySelector('#fresh').textContent.includes('<img src=x') && document.querySelector('#cred-body .ct').textContent.includes('<script>') && document.querySelector('#pop').textContent.includes('<img src=x') }));
        check('6. layout ' + lay.toUpperCase() + ': hostile text is shown as text - no element, no handler, no script comes of it', f.pwned === undefined && f.made === 0 && f.scripts === 2 && f.handlers === 0 && f.shown, f);
        check('6. layout ' + lay.toUpperCase() + ': every link on the page starts with https:// (javascript:, data: and http: addresses make no link)', f.links.length === 4 && f.links.every(h => /^https:\/\//.test(h)), f.links);
      }
      check('6. no script error with hostile text', t.errors.length === 0, t.errors);
      await t.close();
      const u = await open({});
      const links = await u.page.evaluate(() => [...document.querySelectorAll('a')].map(a => [a.textContent.trim().slice(0, 24), a.getAttribute('href'), a.target, a.rel]));
      check('6. the plain page: six https links (three quick links, the task, two lists), each in a new tab without an opener; the list whose address is http has no link',
        links.length === 6 && links.every(l => /^https:\/\/example\.org\//.test(l[1]) && l[2] === '_blank' && /noopener/.test(l[3])) && (await u.count('#sq-questions a')) === 0, links);
      await u.close();
    });

    // ---------- 7: no record and zero never look the same
    await part('7', async () => {
      const t = await open({ width: 1440, height: 900 });
      const kinds = async sel => { const b = await t.bars(sel), n = {}; b.forEach(x => { const k = x[0].split(' ')[0]; n[k] = (n[k] || 0) + 1; }); return n; };
      check('7. pulled, past 7 days: four bars, the amber stack, two recorded zeros as dashes, the one day with no record as a dotted tick', same(await kinds('#sq-pulled'), { 'b-pulled': 4, 'b-notin': 1, 'b-norec': 1, 'b-zero': 2 }), await kinds('#sq-pulled'));
      check('7. date of service: the same three forms, and the two faint cut-off lines with their numbers', same(await kinds('#sq-dos'), { 'b-dos': 4, 'b-norec': 1, 'b-zero': 2 }) && (await t.marks('#sq-dos', 'gh')) === 2 && same(await t.texts('#sq-dos svg .gdt'), ['20', '15']),
        [await kinds('#sq-dos'), await t.texts('#sq-dos svg .gdt')]);
      check('7. cascade: a night with no recorded run is a dash, a run whose changed count is not recorded has no changed bar', same(await kinds('#sq-cascade'), { 'b-checked': 6, 'b-changed': 5, 'b-norun': 1 }), await kinds('#sq-cascade'));
      check('7. claims submitted: nine bars, three recorded zeros, two days with no record', same(await kinds('#sq-sub'), { 'b-sub': 9, 'b-norec': 2, 'b-zero': 3 }) && /12 of the 14 days have a record/.test(await t.attr('#sq-sub [data-cap]', 'title')),
        [await kinds('#sq-sub'), await t.attr('#sq-sub [data-cap]', 'title')]);
      const zero = await t.page.evaluate(() => { const g = s => { const e = document.querySelector('#sq-pulled svg .' + s), c = getComputedStyle(e); return { tag: e.tagName, dash: c.strokeDasharray, h: Math.round(e.getBBox().height * 10) / 10 }; }; return [g('b-zero'), g('b-norec')]; });
      check('7. the two forms differ in shape: the zero a solid dash, no record a dotted line', zero[0].tag === 'rect' && zero[0].h === 2 && zero[1].tag === 'line' && zero[1].dash !== 'none', zero);
      check('7. the legend says what the dotted tick is, and counts the days among those recorded', /dotted = no record/.test(await t.attr('#sq-pulled [data-foot]', 'title')) && /4 of 6 recorded days had visits pulled into AdvancedMD/.test(await t.attr('#sq-pulled [data-foot]', 'title')), await t.attr('#sq-pulled [data-foot]', 'title'));
      const tip = async i => { await t.page.hover('#sq-pulled .hit[data-i="' + i + '"]'); return t.texts('#sq-pulled .tip > div'); };
      check('7. pointing at the day with no record says so; pointing at the recorded zero says 0', same(await tip(3), ['Fri, Dec 4', 'Nothing is recorded for this day.']) && same(await tip(4), ['Sat, Dec 5', '0 pulled in']), [await tip(3), await tip(4)]);
      check('7. efficiency grid: a null cell is a dash, a 0 is a 0', same(await t.texts('#sq-eff .c b'), ['1', '2.5', '–', '1.5', '0']), await t.texts('#sq-eff .c b'));
      check('7. list breakdown: a null cell is a dash, a 0 is a 0', same(await t.texts('#sq-insurance .top .n'), ['7', '–', '0']) && same(await t.texts('#sq-insurance .top .u'), ['$2,100', '$900', '–']), [await t.texts('#sq-insurance .top .n'), await t.texts('#sq-insurance .top .u')]);
      const words = await t.page.evaluate(() => (document.body.innerText + ' ' + [...document.querySelectorAll('[title],[aria-label]')].map(e => (e.getAttribute('title') || '') + ' ' + (e.getAttribute('aria-label') || '')).join(' ')).match(/\b(null|NaN|undefined|Infinity)\b|\[object/g));
      check('7. the words null, NaN, undefined never reach the page, its titles or its labels', words === null, words);
      await t.close();
      // every day null against every day zero; last night's changed count not recorded; a count that is missing
      const none = await open({ docs: DOCS(d => { const s = d.series[0].days; ['pulled', 'pulled_not', 'dos', 'dos_hosp', 'dos_not'].forEach(k => { s[k] = s[k].map(() => null); }); s.casc_changed[99] = null; s.casc_dollars[99] = null;
        d.amd[0].submissions.days.usd = d.amd[0].submissions.days.usd.map(() => null); d.amd[0].submissions.days.n = d.amd[0].submissions.days.n.map(() => null); delete d.cred[0].counts.overdue; d.cred[0].counts.open = 0; }) });
      check('7. a graph whose days are all without a record says "Nothing is recorded for these days" - and draws no bar, no cut-off words', same(await none.texts('#sq-pulled .none, #sq-dos .none, #sq-sub .none'), Array(3).fill('Nothing is recorded for these days'))
        && (await none.count('#sq-pulled svg, #sq-dos svg, #sq-sub svg')) === 0 && !/dashed/.test((await none.page.evaluate(() => document.querySelector('#sq-dos').innerText))), [await none.texts('#sq-pulled .none, #sq-dos .none, #sq-sub .none'), await none.text('#sq-dos [data-cap]')]);
      check('7. last night\'s run with no changed count says "changed: not recorded", never "0 changed"', /14 checked last night · changed: not recorded/.test(await none.text('#sq-cascade [data-cap]')), await none.text('#sq-cascade [data-cap]'));
      check('7. a credentialing count that is missing is a dash, a count of 0 is a 0', /^– overdue · 2 due in 14 days · 0 open/.test(await none.attr('#cred-sub', 'title')), await none.attr('#cred-sub', 'title'));
      await none.close();
      const zeros = await open({ docs: DOCS(d => { const s = d.series[0].days; ['pulled', 'pulled_not', 'dos', 'dos_hosp', 'dos_not'].forEach(k => { s[k] = s[k].map(() => 0); }); }) });
      const kz = await zeros.bars('#sq-pulled');
      check('7. ... while seven recorded zeros draw seven dashes, not that sentence', kz.length === 7 && kz.every(b => /^b-zero/.test(b[0])) && (await zeros.count('#sq-pulled .none')) === 0, kz);
      await zeros.close();
    });

    // ---------- 8: stand-ins are marked; notes and marks can be read by a click and from the keyboard
    await part('8', async () => {
      const t = await open({ width: 1440, height: 900 });
      const marks = () => t.page.evaluate(() => [...document.querySelectorAll('.src')].map(b => [b.closest('article, section').id, b.tagName, b.textContent, b.title, b.getAttribute('data-note')]));
      check('8. source "ours": claims submitted, claims efficiency and financial health each carry the mark "our records", a button whose title is the section\'s note',
        same(await marks(), [['sq-sub', 'BUTTON', 'our records', NOTE.sub, NOTE.sub], ['sq-eff', 'BUTTON', 'our records', NOTE.eff, NOTE.eff], ['fin', 'BUTTON', 'our records', NOTE.fin, NOTE.fin]]), await marks());
      await t.page.click('#sq-sub .src'); const byClick = await t.pop();
      await t.page.keyboard.press('Escape'); const afterEsc = await t.pop();
      check('8. a click on the mark opens its note; Escape closes it', same(byClick, [NOTE.sub]) && afterEsc === null, [byClick, afterEsc]);
      await t.page.focus('#refresh'); let hops = 0, at = '';
      while (hops++ < 40 && at !== 'sq-eff') { await t.page.keyboard.press('Tab'); at = await t.page.evaluate(() => { const a = document.activeElement; return a && a.classList.contains('src') ? a.closest('article, section').id : ''; }); }
      check('8. the Tab key reaches the mark, and its note opens by keyboard focus alone', at === 'sq-eff' && same(await t.pop(), [NOTE.eff]), [at, hops, await t.pop()]);
      check('8. the notes of the report: one small mark beside the freshness line ("1 note"), no row of its own', (await t.text('#notes')) === '1 note' && (await t.attr('#notes', 'title')) === 'An invented note for this test.'
        && (await t.page.evaluate(() => { const n = document.querySelector('#notes').getBoundingClientRect(), f = document.querySelector('#fresh').getBoundingClientRect(); return n.height > 0 && n.top < f.bottom && n.bottom > f.top; })), await t.text('#notes'));
      await t.page.click('#notes');
      check('8. ... a click opens the note itself', same(await t.pop(), ['An invented note for this test.']), await t.pop());
      await t.page.click('#bar h1');
      check('8. ... and a click elsewhere closes it', (await t.pop()) === null, await t.pop());
      await t.push('status', Object.assign(status(), { stamp: 'st2', at: ago(0.1), notes: ['First invented note.', 'Second invented note.'] }));
      await t.page.click('#notes');
      check('8. two notes: the mark says "2 notes" and opens both', (await t.text('#notes')) === '2 notes' && same(await t.pop(), ['First invented note.', 'Second invented note.']), [await t.text('#notes'), await t.pop()]);
      await t.push('status', Object.assign(status(), { stamp: 'st3', at: ago(0.05), notes: [] }));
      check('8. no notes: no mark, and the open box goes with it', (await t.page.evaluate(() => document.querySelector('#notes').hidden)) && (await t.pop()) === null, await t.pop());
      check('8. no script error', t.errors.length === 0, t.errors);
      await t.close();
      for (const [how, change, want] of [['"amd" (AdvancedMD\'s own numbers)', a => { ['submissions', 'efficiency', 'financial'].forEach(k => { a[k].source = 'amd'; delete a[k].note; }); }, 0],
        ['missing', a => { ['submissions', 'efficiency', 'financial'].forEach(k => { delete a[k].source; }); }, 0], ['" Ours " without a note', a => { ['submissions', 'efficiency', 'financial'].forEach(k => { a[k].source = ' Ours '; delete a[k].note; }); }, 3]]) {
        const u = await open({ docs: DOCS(d => change(d.amd[0])) }), found = await u.page.evaluate(() => [...document.querySelectorAll('.src')].map(b => b.title));
        check('8. source ' + how + ': ' + (want ? 'marked, with the page\'s own sentence as the note' : 'no mark'), found.length === want && found.every(s => s === 'Made from our own records, not read from AdvancedMD.') && !(want === 0 && /our records/.test(await u.page.evaluate(() => document.body.innerText))), found);
        await u.close();
      }
    });

    // ---------- 9: the credentialing task
    await part('9', async () => {
      let t = await open({ width: 1440, height: 900 });
      check('9. the task: its title, WHY it matters, the dollars blocked and the due day, the next step', (await t.text('#cred-body .ct')) === 'Send the invented form' && (await t.text('#cred-body .cw')) === 'Until it is sent, one payer holds its claims.'
        && (await t.attr('#cred-body .cf', 'title')) === '$4,300 blocked · due Wed, Dec 16 (in 9 days)' && (await t.text('#cred-body .cn')) === 'Next: Sign the form and send it.', [await t.text('#cred-body .ct'), await t.text('#cred-body .cw'), await t.attr('#cred-body .cf', 'title'), await t.text('#cred-body .cn')]);
      check('9. the why line is shown, not only a hover title', await t.page.evaluate(() => { const e = document.querySelector('#cred-body .cw'); return !!e && e.getClientRects().length > 0 && e.getBoundingClientRect().height > 8; }));
      check('9. one faint "then" line names the two tasks after it (layout A at 1440 x 900 has the room)', (await t.text('#cred-body .cth')) === 'then: Renew the invented license · Return the invented form'
        && (await t.page.evaluate(() => document.querySelector('#cred-body .cth').getClientRects().length > 0)), await t.text('#cred-body .cth'));
      check('9. the counts: overdue, due in 14 days, open, and how many payers are not paying with their dollars', (await t.attr('#cred-sub', 'title')) === '0 overdue · 2 due in 14 days · 6 open · 1 not paying, $4,300' && /^0 overdue/.test(await t.text('#cred-sub')), [await t.attr('#cred-sub', 'title'), await t.text('#cred-sub')]);
      for (const lay of LAYOUTS) { await t.press('lay', 'lay', lay); for (const [w, h] of [[1280, 720], [1440, 900]]) { await t.size(w, h);
        const seen = await t.page.evaluate(() => { const s = document.querySelector('#cred-sub'), b = s.getBoundingClientRect(), f = s.firstElementChild, q = f && f.getBoundingClientRect(); return !!q && q.height > 0 && q.top < b.bottom - 2 && q.bottom > b.top + 2 && q.right <= b.right + 1 ? f.textContent : null; });
        if (seen !== '0 overdue') check('9. layout ' + lay.toUpperCase() + ' at ' + w + ' x ' + h + ': the overdue count is on the page', false, seen); } }
      check('9. the overdue count stays on the page in all five layouts at both screens', true);
      await t.close();
      t = await open({ docs: DOCS(d => { d.cred[0] = { schema: 'ehpa-dashboard-cred/1', stamp: 'old', at: ago(3), next: credNext(), counts: { overdue: 0, due_14: 2, open: 6 } }; }) });
      check('9. a document of the older shape (no tier, then, cutoffs or source; three counts) reads as before', (await t.text('#cred-body .ct')) === 'Send the invented form' && (await t.count('#cred-body .cth')) === 0 && (await t.attr('#cred-sub', 'title')) === '0 overdue · 2 due in 14 days · 6 open' && t.errors.length === 0,
        [await t.text('#cred-body .ct'), await t.attr('#cred-sub', 'title'), t.errors]);
      await t.close();
      t = await open({ docs: DOCS(d => { d.cred[0].next = null; d.cred[0].then = []; d.status[0].credentialing = { title: 'An older task from the status report', due: dayN(-3) }; }) });
      check('9. a document whose next task is null says that nothing is waiting - not "Not captured yet", and not an older task from the status report', (await t.text('#cred-body')) === 'No credentialing task is waiting', await t.text('#cred-body'));
      await t.close();
      t = await open({ docs: DOCS(d => { delete d.cred; d.status[0].credentialing = { title: 'An older task from the status report', due: dayN(-3) }; }) });
      check('9. with no cred document at all, the task an older status report carries is shown', (await t.text('#cred-body .ct')) === 'An older task from the status report', await t.text('#cred-body'));
      await t.close();
    });

    // ---------- 10: Refresh, a live update, and the keyboard focus through both
    await part('10', async () => {
      const t = await open({ hold: true });                          // this store answers when the test says so
      await t.frames(2);
      const first = await t.page.evaluate(() => ({ busy: document.querySelector('#refresh').getAttribute('aria-disabled'), fresh: document.querySelector('#fresh').textContent, pending: window.__rec.pending }));
      check('10. while the first answers are awaited the page says "Reading the database…" and Refresh shows it is busy', first.pending === 5 && first.busy === 'true' && first.fresh === 'Reading the database…', first);
      await t.go();
      await t.page.focus('#refresh'); await t.page.keyboard.press('Enter'); await t.frames(2);
      const mid = await t.page.evaluate(() => { const b = document.querySelector('#refresh'); return { pending: window.__rec.pending, busy: b.getAttribute('aria-disabled'), disabled: b.disabled, focus: document.activeElement === b, shown: [...document.querySelectorAll('#sq-columns .col .v')].map(x => x.textContent).join(' ') }; });
      check('10. Refresh from the keyboard: while the database is read again the button is busy but still a button with the focus on it, and what was read stays on the page',
        mid.pending === 5 && mid.busy === 'true' && mid.disabled === false && mid.focus && mid.shown === '0 3 12 25', mid);
      await t.page.keyboard.press('Enter'); await t.frames(2);       // a press while it is busy: nothing new is asked
      const asked = (await t.rec()).use.length;
      await t.go();
      let r = await t.rec();
      check('10. a press on Refresh while it is busy asks the database nothing', asked === 2 && r.use.length === 2, [asked, r.use.length]);
      check('10. Refresh subscribes again exactly once per collection, with the same one query', COLL.every(n => r.subs[n] === 2) && same(r.calls, ONE_QUERY.concat(ONE_QUERY)) && r.refused.length === 0, { subs: r.subs, refused: r.refused });
      check('10. ... and closes the five subscriptions it replaces', COLL.every(n => r.unsubs[n] === 1), r.unsubs);
      check('10. ... and the keyboard focus is still on Refresh', (await t.page.evaluate(() => document.activeElement.id)) === 'refresh');
      await t.page.evaluate(() => { const b = document.querySelector('#refresh'); b.click(); b.click(); }); await t.frames(2); await t.go();
      r = await t.rec();
      check('10. a double press still leaves ONE open subscription per collection', COLL.every(n => r.subs[n] - (r.unsubs[n] || 0) === 1) && COLL.every(n => r.subs[n] === 3), { subs: r.subs, unsubs: r.unsubs });
      await t.page.focus('#sq-insurance a.open'); const before = await t.rec();
      await t.push('status', Object.assign(status(), { stamp: 'st9', at: ago(0.01), columns: Object.assign(status().columns, { unbilled: 99 }) }));
      await t.push('lists', Object.assign(lists(), { stamp: 'li9', at: ago(0.01), denials: Object.assign(lists().denials, { n: 41 }) }));
      r = await t.rec();
      check('10. a newer document arriving through the open subscription is drawn at once', same(await t.texts('#sq-columns .col .v'), ['0', '3', '99', '25']) && (await t.text('#sq-denials .bigrow b')) === '41', [await t.texts('#sq-columns .col .v'), await t.text('#sq-denials .bigrow b')]);
      check('10. ... without asking the database anything new', same(r.subs, before.subs) && same(r.unsubs, before.unsubs) && r.use.length === before.use.length, { subs: r.subs, use: r.use });
      check('10. ... and the link that had the keyboard focus still has it', await t.page.evaluate(() => { const a = document.activeElement; return !!a && a.matches('#sq-insurance a.open'); }), await t.page.evaluate(() => document.activeElement && (document.activeElement.id || document.activeElement.className)));
      await t.page.click('#sq-sub .src'); const open1 = await t.pop();
      await t.push('amd', Object.assign(amd(), { stamp: 'am9', at: ago(0.01) })); await t.push('status', Object.assign(status(), { stamp: 'st10', at: ago(0.005) }));
      check('10. ... and a note that was open is still open', same(open1, [NOTE.sub]) && same(await t.pop(), [NOTE.sub]), [open1, await t.pop()]);
      check('10. through Refresh and the new documents, the page never tried to change one it was handed (and no script error)', r.changed.length === 0 && t.errors.length === 0, [r.changed.slice(0, 6), t.errors]);
      await t.close();
    });

    // ---------- 11: the window switch, bars that never touch, what is remembered
    await part('11', async () => {
      const t = await open({ width: 1280, height: 720, saved: { 'ehpa-dash-layout': 'b' } });
      const hits = () => Promise.all(['#sq-pulled', '#sq-dos', '#sq-cascade'].map(s => t.count(s + ' svg .hit')));
      const touching = async sel => { const b = (await t.bars(sel)).filter(x => !/b-notin/.test(x[0])), bad = []; for (let i = 1; i < b.length; i++) if (b[i - 1][1] + b[i - 1][2] > b[i][1] + 0.05) bad.push([b[i - 1], b[i]]); return bad.length ? bad.slice(0, 3) : (b.length ? null : 'no bars'); };
      const labels = sel => t.page.evaluate(s => { const r = [...document.querySelectorAll(s + ' svg text.ax')].map(e => e.getBoundingClientRect()).filter(b => b.width > 0), bad = []; for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) if (r[i].left < r[j].right - 0.5 && r[j].left < r[i].right - 0.5 && r[i].top < r[j].bottom - 1 && r[j].top < r[i].bottom - 1) bad.push(i + '/' + j); return bad; }, sel);
      check('11. a layout saved on an earlier visit is the layout the page opens in', (await t.attr('html', 'data-layout')) === 'b' && (await t.attr('#lay button[data-lay="b"]', 'aria-pressed')) === 'true', await t.attr('html', 'data-layout'));
      check('11. 7 d: seven days in each of the three graphs', same(await hits(), [7, 7, 7]), await hits());
      await t.press('win', 'win', 'month');
      check('11. 30 d: thirty days', same(await hits(), [30, 30, 30]) && (await touching('#sq-pulled')) === null && (await touching('#sq-cascade')) === null, [await hits(), await touching('#sq-pulled'), await touching('#sq-cascade')]);
      await t.press('win', 'win', 'all');
      check('11. All: everything on hand (100 days)', same(await hits(), [100, 100, 100]), await hits());
      for (const lay of LAYOUTS) { await t.press('lay', 'lay', lay);
        const bad = {}; for (const s of ['#sq-pulled', '#sq-dos', '#sq-cascade']) { const x = await touching(s), l = await labels(s); if (x) bad[s] = x; if (l.length) bad[s + ' labels'] = l; }
        check('11. All in layout ' + lay.toUpperCase() + ' at 1280 x 720: no two bars touch, no two day labels overlap', Object.keys(bad).length === 0, bad); }
      check('11. the window, the layout and the colour scheme are saved under the page\'s own three keys', (await t.saved('ehpa-dash-win')) === 'all' && (await t.saved('ehpa-dash-layout')) === 'e', [await t.saved('ehpa-dash-win'), await t.saved('ehpa-dash-layout')]);
      await t.page.reload(); await t.settle();
      check('11. ... and are back after a reload', same(await hits(), [100, 100, 100]) && (await t.attr('html', 'data-layout')) === 'e' && (await t.attr('#win button[data-win="all"]', 'aria-pressed')) === 'true', [await hits(), await t.attr('html', 'data-layout')]);
      check('11. through the three windows and the five layouts: no script error, and no document changed', t.errors.length === 0 && (await t.rec()).changed.length === 0, [t.errors, (await t.rec()).changed.slice(0, 6)]);
      await t.close();
      const u = await open({ noStorage: true });
      await u.press('lay', 'lay', 'c'); await u.press('pal', 'pal', 'navy'); await u.press('win', 'win', 'month');
      check('11. a browser that refuses to remember anything: the page still works, and the switches still switch', u.errors.length === 0 && (await u.attr('html', 'data-layout')) === 'c' && (await u.attr('html', 'data-ehpa')) === 'navy' && (await u.count('#sq-pulled svg .hit')) === 30 && (await u.saved('ehpa-dash-win')) === 'refused',
        [u.errors, await u.attr('html', 'data-layout'), await u.attr('html', 'data-ehpa')]);
      await u.close();
    });

    // ---------- 12: times
    await part('12', async () => {
      const zoneless = () => DOCS(d => { d.status[0].at = ago(0.5).replace('Z', ''); d.amd[0].submissions.as_of = dayN(1); });
      const read = async tz => { const t = await open({ tz, docs: zoneless() }); const v = [await t.text('#fresh'), await t.text('#sq-columns [data-hx]'), await t.text('#sq-sub [data-hx]'), await t.attr('#sq-sub [data-hx]', 'title'), await t.text('#sq-pulled [data-cap]'), t.errors.length]; await t.close(); return v; };
      const tokyo = await read('Asia/Tokyo'), west = await read('America/Los_Angeles');
      check('12. every time is Eastern, whatever zone the viewer is in', same(tokyo, west) && tokyo[0] === 'Updated 7:10 AM ET, 30 min ago, by test run' && tokyo[1] === 'as of 6:40 AM ET', [tokyo, west]);
      check('12. a time written without a zone is read as UTC, not in the viewer\'s zone', tokyo[0] === 'Updated 7:10 AM ET, 30 min ago, by test run', tokyo[0]);
      check('12. an "as of" that is a bare day is shown as that day - no invented clock time, not the day before', tokyo[2] === 'our records as of Dec 6' && tokyo[3] === 'as of Dec 6', [tokyo[2], tokyo[3]]);
      check('12. the feed check carries its zone', /feed checked 5:40 AM ET: nothing new/.test(tokyo[4]), tokyo[4]);
      const old = await open({ docs: DOCS(d => { const back = s => new Date(Date.parse(s) - 400 * 864e5).toISOString().replace('.000Z', 'Z'); [d.status[0], d.series[0], d.lists[0], d.amd[0], d.cred[0]].forEach(o => { o.at = back(o.at); });
        d.lists[0].as_of = back(d.lists[0].as_of); d.status[0].columns.at = back(d.status[0].columns.at); ['submissions', 'efficiency'].forEach(k => { d.amd[0][k].as_of = back(d.amd[0][k].as_of); }); }) });
      check('12. a document more than a year old says its year and its age, in the bar and in the squares', /^Updated Nov 2, 2025, 7:10 AM ET, 400 days ago/.test(await old.text('#fresh')) && (await old.text('#sq-columns [data-hx]')) === 'as of Nov 2, 2025, 400 days ago'
        && /^as of Nov 2, 2025, 6:58 AM ET \(400 days ago\)/.test(await old.attr('#sq-insurance [data-foot]', 'title')) && /^as of Nov 2, 2025, 400 days ago/.test(await old.text('#cred-sub')) && old.errors.length === 0,
      [await old.text('#fresh'), await old.text('#sq-columns [data-hx]'), await old.attr('#sq-insurance [data-foot]', 'title'), await old.text('#cred-sub')]);
      await old.close();
    });

    // ---------- 13: the stacked page
    await part('13', async () => {
      const t = await open({ width: 800, height: 900 });
      for (const [w, h, cols] of [[800, 900, 2], [390, 844, 1], [320, 700, 1]]) {
        await t.size(w, h); const g = await t.geo(), lefts = new Set(g.sq.map(b => Math.round(b[0])));
        const marks = await t.page.evaluate(() => [...document.querySelectorAll('#notes, .src, a.open')].map(e => Math.round(e.getBoundingClientRect().height)));
        check('13. ' + w + ' px wide: the page stacks in ' + (cols === 2 ? 'two columns' : 'one column') + ', nothing leaves the side, and what is pressed is at least 22 px tall', g.sw <= g.vw && lefts.size === cols && same(g.ids, SQUARES) && g.wide.length === 0 && marks.length === 7 && marks.every(m => m >= 22),
          { doc: [g.sw, g.vw], columns: [...lefts], wide: g.wide, marks });
      }
      check('13. no script error', t.errors.length === 0, t.errors);
      await t.close();
    });
  } finally { await browser.close(); }
  console.log(FAILS.length ? '\n' + FAILS.length + ' of ' + N + ' checks FAILED' : '\nall ' + N + ' checks passed');
  process.exit(FAILS.length ? 1 : 0);
})().catch(e => { console.error('test harness error:', e); process.exit(2); });
