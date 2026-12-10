// The Insurance Refresh Board inside the dashboard: the state behind its row of lists, its filters and its search box, and one
// card's notes fetched when the card is opened. ../boardview.ts draws everything; this file only keeps what was chosen and
// repaints. It is the one dashboard page that shows patients, so nothing of it is written to the browser's storage, the rows are
// dropped when the page is left, and signing out also drops what was typed into the search box and the list that was open. A
// card's notes are asked for with the card id in the body of a POST, never in the address.
// (12/07/2026) The three lists of the board (Insurance / Denials / Billing Questions, then All): the list picks the cards and the
// filter works inside it, as on the board. The chosen list lives in this file's memory only - never in the address (the site
// finds its views by the address) and never in storage.
import { apiPost } from "./core";
import { boardShellHtml, boardListHtml, boardCountText, cardHtml, searching, keepsShown, backShown, DEFAULT_LIST, LIST_TABS, type Board, type BoardState, type CardDetail } from "../boardview";

let board: Board | null = null;
const state: BoardState = { filter: "william", list: DEFAULT_LIST, query: "", open: new Set(), details: new Map() };
let searchTimer: number | undefined;
const stopSearchTimer = () => { if (searchTimer) { window.clearTimeout(searchTimer); searchTimer = undefined; } };

// the dashboard calls this with every view it draws: the board's rows are kept for the filters, any other view drops them
export function boardBlock(b: Board | undefined): string {
  board = b || null; state.open.clear(); state.details.clear();   // fresh rows: a card's notes are asked for again
  return board ? `<div id="board">${boardShellHtml(board, state)}</div>` : "";
}
// Refresh and leaving the page drop the rows; signing out (all) also forgets the search text, the filter and the list
export function forgetBoard(all = false) {
  stopSearchTimer();
  board = null; state.open.clear(); state.details.clear();
  if (all) { state.query = ""; state.filter = "william"; state.list = DEFAULT_LIST; }
}

// A repaint replaces nodes. When the keyboard was on a card's Show/Hide button (the only thing in a card that takes it), it is put
// back on the same card's button, so Enter and Space keep working and a screen reader reads the button's new state.
const cardBtn = (id: string) => Array.from(document.querySelectorAll<HTMLElement>("#board-list button[data-card]")).find((b) => b.dataset.card === id);
const listBtn = (name: string) => Array.from(document.querySelectorAll<HTMLElement>("#board-l button[data-l]")).find((b) => b.dataset.l === name);
function syncChips() {
  const on = searching(state);   // while a search is typed no filter and no list is in force, so none shows as pressed
  document.querySelectorAll<HTMLElement>("#board-f button").forEach((b) => b.setAttribute("aria-pressed", String(!on && b.dataset.f === state.filter)));
  document.querySelectorAll<HTMLElement>("#board-l button[data-l]").forEach((b) => b.setAttribute("aria-pressed", String(!on && b.dataset.l === state.list)));
  const keeps = document.getElementById("board-keeps");   // the line that says what else the Billing Questions list keeps
  if (keeps) keeps.hidden = !keepsShown(state);
}
function paintList() {
  const el = document.getElementById("board-list");
  if (!el || !board) return;
  const active = document.activeElement as HTMLElement | null;
  const had = active && el.contains(active) ? active.dataset.card : undefined;
  el.innerHTML = boardListHtml(board, state);
  const count = document.getElementById("board-count");
  if (count) count.textContent = boardCountText(board, state);
  const up = document.getElementById("board-up");   // "Back to the lists": under a list of three cards or more
  if (up) up.hidden = !backShown(board, state);
  if (had) (cardBtn(had) || document.getElementById("board-q"))?.focus({ preventScroll: true });   // its card left the list: back to the search box
}
function paintCard(id: string) {
  if (!board) return;
  const c = board.items.find((x) => x.id === id);
  const el = Array.from(document.querySelectorAll<HTMLElement>("#board-list article.rb-card")).find((a) => a.dataset.id === id);
  if (!c || !el) return;
  const had = el.contains(document.activeElement);
  el.outerHTML = cardHtml(c, state);
  if (had) cardBtn(id)?.focus({ preventScroll: true });
}
async function toggleCard(id: string) {
  if (state.open.has(id)) { state.open.delete(id); paintCard(id); return; }
  state.open.add(id);
  const have = state.details.get(id);
  if (have === "loading" || (have && !("error" in have))) { paintCard(id); return; }   // on its way, or already here
  state.details.set(id, "loading"); paintCard(id);
  const shown = board;
  try {
    const d = await apiPost<CardDetail>("/api/board/item", { id });
    if (board !== shown) return;   // the page was left, refreshed or signed out of while this was on its way
    state.details.set(id, d);
  } catch (e: any) {
    if (board !== shown) return;
    state.details.set(id, { error: e?.message || String(e) });
  }
  paintCard(id);
}

document.addEventListener("click", (ev) => {
  const t = ev.target as HTMLElement;
  const f = t.closest("#board-f button") as HTMLElement | null;
  // A list is chosen in the row of lists, or by one of the "2 in Denials" buttons an empty list shows. Any other name is ignored.
  const l = f ? null : (t.closest("#board button[data-l]") as HTMLElement | null);
  const listName = l && l.dataset.l && LIST_TABS.includes(l.dataset.l) ? l.dataset.l : "";
  if ((f && f.dataset.f) || listName) {
    // choosing a filter or a list is also the way out of a search: the box is emptied, so what shows as pressed is what is in force
    if (f && f.dataset.f) state.filter = f.dataset.f; else state.list = listName;
    state.query = ""; stopSearchTimer();
    const q = document.getElementById("board-q") as HTMLInputElement | null;
    if (q) q.value = "";
    const below = !!l && !l.closest("#board-l");   // a button inside the list: the repaint removes it, so the keyboard goes to the list's own button
    syncChips(); paintList();
    if (below) listBtn(listName)?.focus({ preventScroll: true });
    return;
  }
  // "Back to the lists", under a long list: the row of lists comes back into view and the keyboard goes to the list in use
  if (t.closest("#board-up-go")) {
    document.getElementById("board-l")?.scrollIntoView({ block: "start" });
    listBtn(state.list)?.focus({ preventScroll: true });
    return;
  }
  const more = t.closest("#board-list button[data-card]") as HTMLElement | null;
  if (more && more.dataset.card) void toggleCard(more.dataset.card);
});
document.addEventListener("input", (ev) => {
  const q = ev.target as HTMLInputElement | null;
  if (!q || q.id !== "board-q") return;
  stopSearchTimer();
  searchTimer = window.setTimeout(() => { searchTimer = undefined; if (!board) return; state.query = q.value; syncChips(); paintList(); }, 120);
});
// the rows do not outlive the page: any address that is not the board's drops them
addEventListener("hashchange", () => { if (!/^#\/?(db\/)?insurance_refresh$/.test(location.hash)) forgetBoard(); });
