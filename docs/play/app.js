"use strict";
// Many Earths, small playable version. The game itself is the Python engine, run in the browser by Pyodide.
const $ = (id) => document.getElementById(id);
let S = null;            // the many_earths.session Python module
let menu = [], view = null, me = null, plan = [];
const LOCATIONS = ["L1", "L2", "L3"];
const GOODS = ["oil", "gold", "food", "grain"];
const POOLS = { economic: "Economic", diplomatic: "Diplomatic", military: "Military", regent: "Regent" };

function fmt(n) {
  const a = Math.abs(n);
  if (a >= 1e12) return "$" + (n / 1e12).toFixed(2) + " T";
  if (a >= 1e9) return "$" + (n / 1e9).toFixed(1) + " B";
  if (a >= 1e6) return "$" + (n / 1e6).toFixed(1) + " M";
  return Math.round(n).toLocaleString();
}
function count(n) { return n >= 1e6 ? (n / 1e6).toFixed(1) + " M" : Math.round(n).toLocaleString(); }
function pct(r) { return (r >= 0 ? "+" : "") + (r * 100).toFixed(1) + "%"; }
function el(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (k === "class") e.className = v; else if (k.startsWith("on")) e[k] = v; else e.setAttribute(k, v); }
  for (const k of kids.flat()) e.append(k instanceof Node ? k : document.createTextNode(k));
  return e;
}
function show(id) { for (const s of ["loading", "setup", "game", "result", "final"]) $(s).hidden = s !== id; }
function pretty(p) { return p.replace(/_/g, " "); }

// ---------- loading ----------
async function boot() {
  try {
    const py = await loadPyodide();
    $("loadmsg").textContent = "Loading the rules...";
    const buf = await (await fetch("many_earths.zip")).arrayBuffer();
    py.unpackArchive(buf, "zip", { extractDir: "/home/pyodide/app" });
    py.runPython("import sys; sys.path.insert(0, '/home/pyodide/app')");
    S = py.pyimport("many_earths.session");
    buildSetup();
    show("setup");
  } catch (e) {
    $("loadmsg").textContent = "The engine could not load: " + e + ". This page needs an internet connection the first time, and a browser that is not blocking the CDN.";
  }
}

// ---------- setup ----------
let chosenSeat = "X01";
function codes(n) { const w = Math.max(2, String(n).length); return Array.from({ length: n }, (_, i) => "X" + String(i + 1).padStart(w, "0")); }
function buildSetup() {
  const redraw = () => {
    const n = +$("countries").value, t = +$("turns").value;
    $("countries_out").textContent = n; $("turns_out").textContent = t;
    $("years").textContent = `Turns run from 2027 to ${2027 + 2 * t - 1} (two years each).`;
    const list = [...codes(n), "REGENT"];
    if (!list.includes(chosenSeat)) chosenSeat = list[0];
    const box = $("seatchoices"); box.replaceChildren();
    for (const c of list) box.append(el("button", { class: "chip", "aria-pressed": String(c === chosenSeat), onclick: () => { chosenSeat = c; redraw(); } }, c === "REGENT" ? "The Regent" : "Country " + c));
  };
  $("countries").oninput = redraw; $("turns").oninput = redraw; redraw();
  $("start").onclick = startGame;
}
function startGame() {
  const g = JSON.parse(S.new_game(+$("countries").value, chosenSeat, +$("turns").value));
  menu = g.menu; view = g.view; me = g.code; plan = [];
  show("game"); render();
}

// ---------- the turn screen ----------
function others() { return view.country_order.filter((c) => c !== me); }
function paramInput(k, m) {
  const opts = m.param_options && m.param_options[k];
  if (opts) return el("select", { "data-k": k }, opts.map((c) => el("option", { value: c }, c)));
  if (k === "partner" || k === "target" || k === "opponent") return el("select", { "data-k": k }, others().map((c) => el("option", { value: c }, c)));
  if (k === "location") return el("select", { "data-k": k }, LOCATIONS.map((c) => el("option", { value: c }, c)));
  if (k === "gives" || k === "gets") return el("select", { "data-k": k }, GOODS.map((c, i) => el("option", Object.assign({ value: c }, (k === "gets" && i === 1) ? { selected: "" } : {}), c)));
  return el("input", { type: "number", min: "0", max: "100", value: k === "rate" ? "10" : "5", "data-k": k });
}
function effectText(m, chosen) {
  const who = { seat: "your", target: "the target's", partner: "the partner's", opponent: "the opponent's" };
  let list = m.effects;
  if (m.effects_by) {
    const key = m.effects_by.param.map((p) => (chosen && chosen[p]) || m.param_options[p][0]).join("|");
    list = m.effects_by.options[key] || [];
  }
  return list.map((e) => {
    const [o, p] = e.parameter.split(".");
    const key = o.replace(/[{}]/g, "");
    return `${who[key] || key} ${pretty(p)} ${pct(e.ratio_ppm / 1e6)}`;
  }).join(", ");
}
function noteText() { return `TURN ${view.turn}\n` + plan.map((p) => `ACTION ${p.name} ` + Object.entries(p.params).map(([k, v]) => `${k}=${v}`).join(" ")).join("\n") + "\n"; }

function render() {
  $("yearline").textContent = `${view.year}`;
  $("turnline").textContent = `turn ${view.turn} of ${view.turns}`;
  $("seatline").textContent = view.regent ? "You are the Regent" : `You govern ${me}`;
  const mineCard = $("mine"); mineCard.replaceChildren(el("h3", {}, view.regent ? "The Regent" : `Your country, ${me}`));
  if (view.regent) mineCard.append(el("p", { class: "note" }, "You have no territory. You can nudge any country; the Regent has 3 points a turn."));
  else {
    const c = view.countries[me];
    mineCard.append(el("table", {}, [["GDP", fmt(c.gdp)], ["Population", count(c.population)], ["Workforce", count(c.workforce)], ["Military spending", fmt(c.military_spending)], ["Trade partners", Math.round(c.partners)], ["Unrest (0 to 100)", c.unrest.toFixed(1)]]
      .map(([a, b]) => el("tr", {}, el("td", {}, a), el("td", { class: "n" }, b)))));
  }
  $("world").replaceChildren(el("h3", {}, "World"), el("table", {}, el("tr", {}, el("td", {}, "Oil price"), el("td", { class: "n" }, "$" + view.world.oil_price.toFixed(1))), el("tr", {}, el("td", {}, "Food price index"), el("td", { class: "n" }, view.world.food_price.toFixed(1)))));
  const t = $("others"); t.replaceChildren(el("tr", {}, el("th", {}, ""), el("th", { class: "n" }, "GDP"), el("th", { class: "n" }, "Population"), el("th", { class: "n" }, "Partners")));
  for (const c of others()) { const r = view.countries[c]; t.append(el("tr", {}, el("td", {}, c), el("td", { class: "n" }, fmt(r.gdp)), el("td", { class: "n" }, count(r.population)), el("td", { class: "n" }, Math.round(r.partners)))); }
  renderMenu(); renderPlan();
}

let picked = null;
function renderMenu() {
  const box = $("menu"); box.replaceChildren();
  if (!menu.some((m) => m.name === picked)) picked = menu[0].name;
  const sel = el("select", { id: "pick", "aria-label": "Choose a move" });
  for (const pool of [...new Set(menu.map((m) => m.pool))]) {
    const g = el("optgroup", { label: (POOLS[pool] || pool) + " moves" });
    for (const m of menu.filter((x) => x.pool === pool)) g.append(el("option", Object.assign({ value: m.name }, m.name === picked ? { selected: "" } : {}), `${pretty(m.name)}  (${m.cost} pt${m.cost > 1 ? "s" : ""})`));
    sel.append(g);
  }
  sel.onchange = () => { picked = sel.value; renderMenu(); };
  box.append(sel);
  const m = menu.find((x) => x.name === picked);
  const inputs = m.params.map((k) => el("label", {}, pretty(k) + " ", paramInput(k, m)));
  const odds = m.automatic ? "No roll: it always happens." : `Rolls ${m.dice}, about ${m.base_odds}% to succeed.`;
  const desc = el("div", { class: "d" });
  const chosenNow = () => { const c = {}; card.querySelectorAll("[data-k]").forEach((i) => { c[i.dataset.k] = i.value; }); return c; };
  const setDesc = () => { desc.textContent = `${odds} Effect: ${effectText(m, card ? chosenNow() : null)}.` + (m.deal ? " Counts only if the other side offers the mirror deal." : "") + (m.scaled ? " The amount (1 to 10) scales the effect; 5 is the base." : ""); };
  const card = el("div", { class: "mv" },
    el("div", { class: "t" }, el("strong", {}, pretty(m.name)), el("span", {}, `${m.cost} ${m.pool} point${m.cost > 1 ? "s" : ""}`)),
    desc,
    el("div", { class: "f" }, inputs, el("button", { class: "primary", onclick: () => {
      const params = {}; card.querySelectorAll("[data-k]").forEach((i) => { params[i.dataset.k] = i.value; });
      plan.push({ name: m.name, params }); renderPlan();
    } }, "Add to plan")));
  card.querySelectorAll("select[data-k]").forEach((i) => { i.onchange = setDesc; });
  setDesc();
  box.append(card);
}

function renderPlan() {
  const ol = $("plan"); ol.replaceChildren();
  plan.forEach((p, i) => ol.append(el("li", {}, `${pretty(p.name)} (${Object.entries(p.params).map(([k, v]) => `${pretty(k)} ${v}`).join(", ")})`, el("button", { onclick: () => { plan.splice(i, 1); renderPlan(); } }, "remove"))));
  $("planempty").hidden = plan.length > 0;
  const note = noteText(); $("notetext").textContent = note;
  const c = JSON.parse(S.check(note));
  const bars = $("pointbars"); bars.replaceChildren();
  for (const [pool, have] of Object.entries(c.points)) {
    const used = c.spent[pool] || 0;
    bars.append(el("div", { class: "pb" + (used > have ? " over" : "") }, el("div", { class: "lab" }, el("span", {}, POOLS[pool] || pool), el("span", {}, `${used} of ${have} used`)),
      el("div", { class: "track" }, el("div", { class: "fill", style: `width:${Math.min(100, have ? used / have * 100 : 0)}%` }))));
  }
  $("warn").textContent = c.dropped.length ? "Over budget: the last " + c.dropped.length + " move(s) in the over-spent pool will be dropped." : (c.rejects.length ? "Some lines are not understood and will be ignored." : "");
  $("suggest").onclick = () => { plan = parseNote(S.suggest()); renderPlan(); };
  $("clear").onclick = () => { plan = []; renderPlan(); };
  $("end").onclick = endTurn;
}
function parseNote(text) {
  return text.split("\n").filter((l) => l.startsWith("ACTION ")).map((l) => {
    const [, name, ...kv] = l.trim().split(/\s+/); const params = {}; kv.forEach((t) => { const [k, v] = t.split("="); params[k] = v; }); return { name, params };
  });
}

// ---------- results ----------
function endTurn() {
  const out = JSON.parse(S.play(noteText()));
  const r = out.result; view = out.view;
  const sec = $("result"); sec.replaceChildren(el("h2", {}, `Turn ${r.turn} results`));
  if (!r.mine.length) sec.append(el("p", {}, "You made no moves."));
  for (const a of r.mine) {
    const line = el("div", { class: "mv" }, el("div", { class: "t" }, el("strong", {}, `${pretty(a.action)} ${a.target}`), el("span", { class: "badge " + a.outcome }, a.automatic ? "done" : a.outcome)));
    if (!a.possible) line.append(el("div", { class: "d" }, "That target is not in this world, so nothing happened."));
    else if (a.automatic) line.append(el("div", { class: "d" }, "No roll: inside your own authority."));
    else line.append(el("div", { class: "d" }, `Rolled ${a.dice}: got ${a.kept}${a.rolled && a.rolled.length > 1 ? " (" + a.rolled.join(", ") + ")" : ""}; needed ${a.dc} or more. Published odds ${a.odds}%.`));
    sec.append(line);
  }
  for (const e of r.events) sec.append(el("p", { class: "note" }, "Note: " + pretty(e.event) + (e.reason ? " (" + e.reason + ")" : "")));
  sec.append(el("h3", {}, "What changed (that you can see)"));
  sec.append(el("table", {}, r.changes.map((c) => el("tr", {}, el("td", {}, c.parameter.replace(".", " ").replace(/_/g, " ")), el("td", { class: "n " + (c.rel >= 0 ? "up" : "down") }, pct(c.rel))))));
  sec.append(el("p", {}, el("button", { class: "primary", onclick: () => { plan = []; if (out.final) showFinal(out.final); else { show("game"); render(); } } }, out.final ? "See the end of the game" : "Next turn")));
  show("result");
}

function showFinal(f) {
  const sec = $("final"); sec.replaceChildren(el("h2", {}, "The game is over"),
    el("p", {}, "Each row compares this Earth with its Control Earth, which had the same start, the same dice and the same rival moves, but no Regent."));
  const t = el("table", {}, el("tr", {}, el("th", {}, ""), el("th", { class: "n" }, "GDP at start"), el("th", { class: "n" }, "GDP now"), el("th", { class: "n" }, "GDP, no Regent"), el("th", { class: "n" }, "Unrest now"), el("th", { class: "n" }, "Unrest, no Regent")));
  for (const r of f.rows) t.append(el("tr", {}, el("td", {}, r.country + (r.country === f.seat ? " (you)" : "")), el("td", { class: "n" }, fmt(r.start)), el("td", { class: "n" }, fmt(r.game)), el("td", { class: "n" }, fmt(r.control)), el("td", { class: "n" }, r.unrest_game.toFixed(1)), el("td", { class: "n" }, r.unrest_control.toFixed(1))));
  sec.append(t, el("p", { class: "note" }, `${f.ledger_entries} ledger entries. Game fingerprint ${f.game_head.slice(0, 16)}.`));
  sec.append(el("p", {}, el("button", { onclick: download }, "Download the game record"), " ", el("button", { class: "primary", onclick: () => show("setup") }, "Play again")));
  show("final");
}
function download() {
  const blob = new Blob([S.export()], { type: "application/json" });
  const a = el("a", { href: URL.createObjectURL(blob), download: "many-earths-game.json" }); document.body.append(a); a.click(); a.remove();
}
boot();
