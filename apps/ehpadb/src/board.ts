// The Insurance Refresh Board for the app: the board's cards, read from the practice's Neon copy (ehpa.insurance_refresh_cards, built
// in tools/db/neon_schema.sql over the documents the daily practice-database sync copies in). READ-ONLY: the board on claude.ai stays
// the place where notes are posted and patients are handed to Claude; this is the same cards on the practice's own store.
// UNLIKE the app's other views this one carries patient names, dates of birth and insurance ids - a card is a patient. Two shapes
// leave here: the list (every card, compact: no note thread, no lookup trail) and ONE card's detail, asked for by id in a POST body
// so that an id (which can spell a patient's name) never sits in a URL or in the access log.
// (12/07/2026) THE BOARD'S NEWER RULES, ASKED HERE. Three things on a card follow rules of the board that need more than the view
// ehpa.insurance_refresh_cards carries: which of the three lists the card belongs to, how its amount reads, and the badge of the
// facility its charge came from. So the list query also reads, next to each card of the view, the few fields those rules need from
// the same card as the board stored it (raw.documents - the rows the view itself is built on, joined by the card's id; no view of
// the database changes for this). cardOf() below asks the board's rules (./boardview: catOf, amt, cfOnCard) and sends the ANSWERS:
// the name of the list, the amount as a number, and the badge without its list of chart numbers. The card's `ask`, its own `cat`
// and the badge's chart list are used for those answers and stay on the server.
// (12/07/2026, after review) Two things need ALL the cards at once and are settled here as well (cardsOf): the cards leave in the
// order of their ids - the order the board page gets them in - and each card carries the board's "Also on this chart" line, the
// other cards on the same AMD chart number. The query itself is as it was.
import type { Pool } from "pg";
import { amt, catOf, cfOnCard, sameChartLines } from "./boardview";

export const BOARD_URL = "https://claude.ai/artifact/NXKjnsha2dTyGHsiB4k6zg";

// card_raw: the card's fields as the board stored them, whatever their kind (a text, a number, nothing at all) - the board's rules
// look at the kind as well. Its id is the card's id as the board page reads it (a card's own `id` field when it has one, else
// the document's id); need_text says whether `need` is a text (the view hands it over as one either way).
const LIST_SQL = `select c.doc_id as id, c.patient, c.chart_id as chart, c.dob, c.turn, c.need, c.why, c.insid, c.inscarrier, c.mbi, c.insplans,
       c.facnow, c.facilities, c.lastfac, c.lastdos, c.facility, c.updated, c.notes_n, c.checks_n, c.api_n, c.is_new,
       c.last_note_who, c.last_note_at, left(c.last_note_text, 280) as last_note_text, coalesce(length(c.last_note_text) > 280, false) as last_note_more,
       jsonb_build_object('id', coalesce(d.body->'id', to_jsonb(d.doc_id)), 'need_text', jsonb_typeof(d.body->'need') = 'string',
                          'ask', d.body->'ask', 'cat', d.body->'cat', 'amount', d.body->'amount', 'chargefac', d.body->'chargefac',
                          'amdid', d.body->'amdid', 'pid', d.body->'pid', 'chart', d.body->'chart') as card_raw
  from ehpa.insurance_refresh_cards c
  join raw.documents d on d.source = 'insurance_refresh_board' and d.collection = 'items' and d.doc_id = c.doc_id`;
// when the nightly copy last ran for the board (it logs itself even when nothing changed), and when a card last changed in the copy
const SYNC_SQL = `select (select max(at) from ops.load_log where source = 'insurance_refresh_board' and command like 'load-docs%') as synced_at,
       (select max(loaded_at) from ehpa.insurance_refresh_cards) as changed_at`;
const ITEM_SQL = `select doc_id as id, chart_id as chart, notes, checks, api from ehpa.insurance_refresh_cards where doc_id = $1`;

export async function runBoard(pool: Pool) {
  const cards = await pool.query(LIST_SQL);
  const sync = await pool.query(SYNC_SQL);
  const iso = (v: unknown) => (v instanceof Date ? v.toISOString() : v ? String(v) : null);
  return { url: BOARD_URL, synced_at: iso(sync.rows[0]?.synced_at), changed_at: iso(sync.rows[0]?.changed_at), items: cardsOf(cards.rows) };
}

const TIC = new Set(["ok", "no", "na", "human"]);
const str = (v: unknown) => (v === null || v === undefined ? "" : String(v));
const rec = (v: unknown): Record<string, unknown> | null => (v && typeof v === "object" && !Array.isArray(v) ? (v as Record<string, unknown>) : null);
const list = (v: unknown): unknown[] => (Array.isArray(v) ? v : []);

// Every row of the list query as it leaves the server. Two things about a card depend on the OTHER cards:
//   the order. Both pages list cards A to Z, then the larger amount first, and leave cards that tie on both in the order they
//     arrived. The board page gets its cards in the order of their ids (its store hands them over that way; the repository's
//     stand-in for that store does the same), while the database promises no order at all. So the rows are put in id order here,
//     and two cards of one patient with the same dollars come out the same way round on both pages, every time.
//   same_chart. The board's "Also on this chart" line: the other cards with the same AMD chart number, each with its state (the
//     rule is the board's, in ./boardview sameChartLines). It is asked with each card's id and `amdid` as the board stored them
//     and the turn and last change the view gives; only the finished line leaves, and only on a card that has one.
export function cardsOf(rows: Record<string, unknown>[]): Record<string, unknown>[] {
  const inOrder = rows.slice().sort((x, y) => { const a = str(x.id), b = str(y.id); return a < b ? -1 : a > b ? 1 : 0; });
  const lines = sameChartLines(inOrder.map((row) => { const raw = rec(row.card_raw) || {}; return { id: raw.id, amdid: raw.amdid, turn: row.turn, updated: row.updated }; }));
  return inOrder.map((row, i) => { const card = cardOf(row); if (lines[i]) card.same_chart = lines[i]; return card; });
}

// One row of the list query as it leaves the server. `card_raw` never leaves: it is asked three questions and dropped.
//   list      which of the board's lists the card belongs to (catOf - the board's own map, see ./boardview);
//   amount    the card's amount read the way the board reads it (amt), a number;
//   chargefac the facility the card's charge came from, when the card has that badge and it still belongs to the card's chart
//             (cfOnCard, the board's test). Only what the badge shows is sent - name, kind, date, visit code, visit, how it was
//             found, the other places billed, where the patient lives - and each only when it is a plain value (a text, a number,
//             yes or no), so the browser reads the same values the board reads. The badge's own list of chart numbers stays here.
//   facnow    the older badge (the facility of the chart's newest visit) is narrowed the same way: its name, kind, date and where
//             the patient lives, each only when it is a plain value. Whatever else the stored badge holds stays here.
const plain = (v: unknown) => (typeof v === "string" || typeof v === "number" || typeof v === "boolean" ? v : undefined);
export function cardOf(row: Record<string, unknown>): Record<string, unknown> {
  const { card_raw: stored, ...card } = row;
  const raw = rec(stored) || {};
  const fn = rec(card.facnow), fnRes = fn ? rec(fn.res) : null;
  if (fn) card.facnow = { name: plain(fn.name), kind: plain(fn.kind), dos: plain(fn.dos), res: fnRes ? { name: plain(fnRes.name), kind: plain(fnRes.kind) } : undefined };
  else if (card.facnow !== undefined && card.facnow !== null) card.facnow = null;
  card.amount = amt(raw.amount);
  card.list = catOf({ id: raw.id, need: raw.need_text === true ? card.need : undefined, ask: raw.ask, cat: raw.cat });
  const cf = rec(raw.chargefac);
  if (cf && cf.name && cfOnCard(cf, raw)) {
    const res = rec(cf.res);
    card.chargefac = { name: plain(cf.name), kind: plain(cf.kind), dos: plain(cf.dos), cpt: plain(cf.cpt), visit: plain(cf.visit), how: plain(cf.how), chart_from: plain(cf.chart_from),
      also: Array.isArray(cf.also) ? cf.also.map(plain).filter((x) => x !== undefined) : undefined, res: res ? { name: plain(res.name), kind: plain(res.kind) } : undefined };
  }
  return card;
}

// checks[] entries come in two shapes: the board's {ok, src, result, when} and the billing run's {result, step, text, at}
// (boards/templates/tracker.html normCheck - same rule here, so the trail reads the same in both places)
export function normCheck(c: unknown) {
  const o = rec(c);
  if (!o) return { k: "na", src: "", res: "", when: "", at: "" };
  const stepStyle = !o.src && (o.step !== undefined || TIC.has(str(o.result)));
  const k = stepStyle ? (TIC.has(str(o.result)) ? str(o.result) : "na") : TIC.has(str(o.ok)) ? str(o.ok) : "na";
  return { k, src: str(o.src || o.step || ""), res: stepStyle ? str(o.text || "") : str(o.result || ""), when: str(o.when || ""), at: str(o.at || "") };
}

export async function boardItem(pool: Pool, id: string) {
  const r = await pool.query(ITEM_SQL, [id]);
  const row = r.rows[0];
  if (!row) return null;
  return {
    id: str(row.id),
    chart: str(row.chart),
    notes: list(row.notes).map(rec).filter((n): n is Record<string, unknown> => !!n).map((n) => ({ who: str(n.who), at: str(n.at), text: str(n.text) })),
    checks: list(row.checks).map(normCheck),
    api: list(row.api).map(rec).filter((x): x is Record<string, unknown> => !!x).map((x) => ({ src: str(x.src) || "API result", at: str(x.at), text: str(x.text) })),
  };
}
