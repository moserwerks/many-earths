"use strict";
// Many Earths, small playable version. The game itself is the Python engine, run in the browser by Pyodide.
const $ = (id) => document.getElementById(id);
let S = null;            // the many_earths.session Python module
let menu = [], view = null, me = null, plan = [], labels = {};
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
function count(n) { return n >= 1e9 ? (n / 1e9).toFixed(2) + " B" : n >= 1e6 ? (n / 1e6).toFixed(1) + " M" : Math.round(n).toLocaleString(); }
function pct(r) { return (r >= 0 ? "+" : "") + (r * 100).toFixed(1) + "%"; }
function el(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (k === "class") e.className = v; else if (k.startsWith("on")) e[k] = v; else e.setAttribute(k, v); }
  for (const k of kids.flat()) e.append(k instanceof Node ? k : document.createTextNode(k));
  return e;
}
function show(id) { for (const s of ["loading", "setup", "game", "lobby", "plug", "result", "final"]) { const e = $(s); if (e) e.hidden = s !== id; } }
function pretty(p) { return p.replace(/_/g, " "); }

function bothNote() { const b = $("bothnote"); if (b) b.hidden = !($("news").checked && worldKind() === "worldbank"); }
document.addEventListener("change", (e) => { if (e.target && (e.target.id === "news" || e.target.name === "worldkind")) bothNote(); });
const TESTPAGE = /\/test\/?$|\/test\/index\.html$/.test(location.pathname);
// ---------- loading ----------
async function boot() {
  try {
    const py = await loadPyodide();
    $("loadmsg").textContent = "Loading the rules...";
    const buf = await (await fetch("many_earths.zip?v=20261218t21", { cache: "no-cache" })).arrayBuffer();
    py.unpackArchive(buf, "zip", { extractDir: "/home/pyodide/app" });
    py.runPython("import sys; sys.path.insert(0, '/home/pyodide/app')");
    S = py.pyimport("many_earths.session");
    if (TESTPAGE) { $("testbanner").hidden = false; document.querySelector('input[name="worldkind"][value="worldbank"]').checked = true; $("showgame").checked = true; }
    buildSetup();
    show("setup");
  } catch (e) {
    $("loadmsg").textContent = "The engine could not load: " + e + ". This page needs an internet connection the first time, and a browser that is not blocking the CDN.";
  }
}

// ---------- setup ----------
let chosenSeat = "X01";
const aiSeats = new Set();
function codes(n) { const w = Math.max(2, String(n).length); return Array.from({ length: n }, (_, i) => "X" + String(i + 1).padStart(w, "0")); }
function buildSetup() {
  const redraw = () => {
    const n = +$("countries").value, t = +$("turns").value;
    $("countries_out").textContent = n; $("turns_out").textContent = t;
    $("years").textContent = `Turns run from 2027 to ${2027 + 2 * t - 1} (two years each).`;
    const list = [...codes(n), "REGENT"];
    if (!list.includes(chosenSeat)) chosenSeat = list[0];
    const box = $("seatchoices"); box.replaceChildren();
    for (const c of list) box.append(el("button", { class: "chip", "aria-pressed": String(c === chosenSeat), onclick: () => { chosenSeat = c; aiSeats.delete(c); redraw(); } }, c === "REGENT" ? "The Regent" : "Country " + c));
    const ai = $("aiseats"); ai.replaceChildren();
    for (const c of list.filter((x) => x !== chosenSeat)) {
      aiSeats.has(c) || aiSeats.delete(c);
      ai.append(el("button", { class: "chip", "aria-pressed": String(aiSeats.has(c)), onclick: () => { aiSeats.has(c) ? aiSeats.delete(c) : aiSeats.add(c); redraw(); } }, c === "REGENT" ? "The Regent" : c));
    }
    for (const c of [...aiSeats]) if (!list.includes(c)) aiSeats.delete(c);
    $("aiconf").hidden = aiSeats.size === 0;
  };
  $("countries").oninput = redraw; $("turns").oninput = redraw; redraw();
  document.querySelectorAll('input[name="aimode"]').forEach((r) => { r.onchange = () => { $("apiconf").hidden = $("apiwarn").hidden = aiMode() !== "api"; $("pastehelp").hidden = aiMode() === "api"; }; });
  window.reason = (e) => /HTTP 401|HTTP 403/.test(e.message) ? "the key was refused (bad or missing key)" : /HTTP 404/.test(e.message) ? "not found (check the address and the model name)" : /HTTP 429/.test(e.message) ? "rate limited or out of credit" : e.name === "TypeError" ? "could not reach the address (wrong address, offline, or the server blocks web pages)" : e.name === "AbortError" ? "no answer in 90 seconds" : e.message;
  for (const id of ["apistyle", "apiurl", "apimodel", "apikey"]) $(id).addEventListener("input", () => { $("apilight").className = "light"; $("apistatus").textContent = "Not tested yet. Press Test connection."; });
  $("apitest").onclick = async () => {
    const st = $("apistatus");
    try { const base = checkAddress(); st.textContent = "Testing..."; $("apilight").className = "light"; const r = await askApi("Reply with the single word READY.", base); st.textContent = "Connected. The model answered: " + r.trim().slice(0, 60); $("apilight").className = "light green"; }
    catch (e) { st.textContent = "Not connected: " + reason(e); $("apilight").className = "light red"; }
  };
  $("apistyle").onchange = () => { $("apiurl").value = $("apistyle").value === "anthropic" ? "https://api.anthropic.com" : "http://localhost:11434/v1"; };
  const safe = (f) => () => { try { f(); } catch (e) { $("years").textContent = "Something went wrong: " + e.message + ". Press Ctrl+F5 to reload the page and try again."; } };
  $("start").onclick = safe(() => { watch = false; startGame(); });
  $("watch").onclick = safe(() => { watch = true; aiSeats.clear(); startGame(); });
}
function aiMode() { return document.querySelector('input[name="aimode"]:checked').value; }
function startGame() {
  labels = {};
  let g;
  try { g = JSON.parse(S.new_game(+$("countries").value, chosenSeat, +$("turns").value, JSON.stringify([...aiSeats]), $("worldcode").value, refMode(), worldKind(), $("showgame").checked, $("news").checked, $("diarymem").value, $("diaryview").checked ? "after_game" : "off", false, regentRules(), conflictSetting(), !!($("measures") && $("measures").checked))); } catch (e) { $("years").textContent = "That world code is not valid: it should be 64 characters, 0 to 9 and a to f."; return; }
  menu = g.menu; view = g.view; me = g.code; plan = [];
  if (watch) { watchTurn(); return; }
  if (aiSeats.size) { lobby(); return; }
  show("game"); render();
}
// Lobby: every AI seat must be ready (connected, handout delivered) before turn 1.
const THEN = "\n\n---\n\nWhen you have read this, reply with the single word READY. A briefing for each turn will follow.";
function lobby() {
  const ready = {}, sec = $("lobby");
  const seats = [...aiSeats];
  const go = el("button", { class: "primary", disabled: "" }, "Begin turn 1");
  go.onclick = async () => {
    S.set_labels(JSON.stringify(labels)); await goalsRound(seats);
    const sec = $("plug");
    sec.replaceChildren(el("h2", {}, "Goals sealed"), el("p", { class: "note" }, "Each AI seat's goals are sealed now and published after the game. Nobody else sees them during play."),
      el("ul", {}, Object.entries(goalsNote || {}).map(([c, n]) => el("li", {}, `${c}: ${n} of 6 goals`))),
      el("p", {}, el("button", { class: "primary", onclick: () => { show("game"); render(); } }, "Begin turn 1")));
    show("plug");
  };
  const check = () => { go.disabled = !seats.every((c) => ready[c]); };
  const light = (c) => el("span", { class: "light" + (ready[c] ? " green" : "") });
  sec.replaceChildren(el("h2", {}, "Get every player ready"), el("p", { class: "note" }, "The game starts when every light is green. You and the scripted seats are always ready."));
  const api = aiMode() === "api";
  if (api) {
    const st = el("span", { class: "note", role: "status" }, "Not tested yet.");
    const lights = {}; seats.forEach((c) => { lights[c] = light(c); labels[c] = $("apimodel").value.trim(); });
    const test = el("button", { onclick: async () => {
      try { const base = checkAddress(); st.textContent = "Sending the handout..."; const r = await askApi(S.handout(seats[0]) + THEN, base); st.textContent = "Connected. The model answered: " + r.trim().slice(0, 60);
        seats.forEach((c) => { ready[c] = true; lights[c].className = "light green"; }); }
      catch (e) { st.textContent = "Not connected: " + reason(e); seats.forEach((c) => { ready[c] = false; lights[c].className = "light red"; }); }
      check(); } }, "Send the handout and test");
    sec.append(el("p", {}, test, " ", st));
    for (const c of seats) sec.append(el("p", {}, lights[c], " " + c + " (" + (labels[c] || "model") + ")"));
  } else {
    for (const c of seats) {
      const handout = S.handout(c) + THEN;
      const dot = light(c);
      const box = el("textarea", { readonly: "", rows: "5", style: "width:100%" }); box.value = handout;
      const reply = el("textarea", { rows: "2", style: "width:100%", placeholder: "Paste the model's reply to the handout here (anything it says back)" });
      const name = el("input", { size: "28", placeholder: "Which model is this? (as recorded)" });
      const msg = el("span", { class: "note" }, "");
      const copy = el("button", { onclick: async (ev) => { const b = ev.currentTarget; let ok = false; try { await navigator.clipboard.writeText(handout); ok = true; } catch (e) { try { box.focus(); box.select(); ok = document.execCommand("copy"); } catch (e2) { ok = false; } } b.textContent = ok ? "Copied. Now paste it into that model's chat." : "Couldn't copy. Select the text and press Ctrl+C."; } }, "Copy the handout");
      const confirm = el("button", { onclick: () => { if (!reply.value.trim()) { msg.textContent = "Paste the model's reply first."; return; } labels[c] = name.value; ready[c] = true; dot.className = "light green"; msg.textContent = "Ready."; check(); } }, "This seat is ready");
      sec.append(el("h3", {}, dot, " " + c), box, el("p", {}, copy), reply, el("p", {}, name, " ", confirm, " ", msg));
    }
  }
  const swap = el("button", { onclick: () => { $("worldcode").value = view.world_code || ""; seats.forEach((c) => aiSeats.delete(c)); startGame(); } }, "Use the built-in script for these seats instead");
  const back = el("button", { onclick: () => show("setup") }, "Back to setup");
  sec.append(el("p", {}, go, " ", swap, " ", back)); check(); show("lobby");
}
let watch = false;
// Watch mode: the built-in script plays your seat too, and you read the results turn by turn.
function watchTurn(toEnd) {
  do {
    plan = parseNote(S.suggest());
    const out = JSON.parse(S.play(noteText(), "{}"));
    view = out.view;
    if (out.final) { showFinal(out.final); return; }
    if (!toEnd) { showResult(out, [], true); return; }
  } while (toEnd);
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
function msgLines() {
  const box = $("msgs"); if (!box) return [];
  return box.value.split("\n").map((l) => l.trim()).filter((l) => /^X\d{2}\s*:/.test(l)).map((l) => "MESSAGE " + l.replace(/\s*:\s*/, ": "));
}
function attemptLines() {
  const box = $("attempts"); if (!box) return [];
  return box.value.split("\n").map((l) => l.trim()).filter((l) => /^[a-z]+\s+\d\s*:/.test(l)).map((l) => "ATTEMPT " + l);
}
function worldKind() { const r = document.querySelector('input[name="worldkind"]:checked'); return r ? r.value : "toy"; }
// A small mark after a stat: real = World Bank figure, est. = worked out from one, made up (real-country games only).
function srcMark(c, k) {
  const st = view.stats; if (!st || st.kind !== "worldbank") return "";
  const s = (st.source[c] || {})[k]; return s === "worldbank" ? " real" : s === "derived" ? " est." : s === "generated" ? " made up" : "";
}
function refMode() { const r = document.querySelector('input[name="refmode"]:checked'); return r ? r.value : "none"; }
function noteText() { return `TURN ${view.turn}\n` + plan.map((p) => `ACTION ${p.name} ` + Object.entries(p.params).map(([k, v]) => `${k}=${v}`).join(" ")).concat(attemptLines(), msgLines()).join("\n") + "\n"; }

function regentRules() {
  const m = $("regentmode") ? $("regentmode").value : "";
  if (!m) return "";
  const hidden = m !== "open";
  const ab = ["influence", "hosts", "skim", "markets"].concat(hidden ? ["frame"] : [], m === "hidden+" ? ["quiet", "break_in", "rumour", "secret_deals"] : []);
  return JSON.stringify({ abilities: ab, condition: hidden ? "hidden" : "open" });
}

function conflictSetting() {
  if (!$("conflict") || !$("conflict").checked) return "";
  const st = $("conflictstart").value;
  return JSON.stringify(st ? { start: { parties: ["X01", "X02"], status: st, intensity: st === "active_war" ? 2 : 0 } } : {});
}

function conflictCard(cf) {
  const c = $("conflictcard"); if (!c) return;
  c.hidden = !cf;
  if (!cf) return;
  const rows = cf.records.map((r) => el("li", {}, r.parties.join(" and ") + ": " + r.status.replace("_", " ") + (r.status === "active_war" ? ", intensity " + r.intensity + (r.started_turn ? ", since turn " + r.started_turn : ", since before the game") : "")));
  c.replaceChildren(el("h3", {}, "Conflicts"), rows.length ? el("ul", {}, rows) : el("p", { class: "note" }, "None. Every country is at peace."), el("p", { class: "note" }, cf.how_it_works));
}

function regentCard(rr) {
  const c = $("regentcard"); if (!c) return;
  c.hidden = !rr;
  if (!rr) return;
  const kids = [el("h3", {}, view.regent ? "You, the rogue Regent" : "The rogue Regent (" + rr.condition + ")"),
    el("ul", {}, rr.how_it_works.map((t) => el("li", {}, t)))];
  if (rr.your_numbers) kids.push(el("table", {}, Object.entries(rr.your_numbers).map(([k, v]) => el("tr", {}, el("td", {}, k.replaceAll("_", " ")), el("td", { class: "n" }, String(v))))));
  if (rr.regent_influence) kids.push(el("p", { class: "note" }, "Regent influence: " + Object.entries(rr.regent_influence).map(([k, v]) => k + " " + v).join(", ")));
  if (rr.hosts_found_in && rr.hosts_found_in.length) kids.push(el("p", { class: "note" }, "Hosts found in: " + rr.hosts_found_in.join(", ")));
  if (rr.changes_to_you_last_turn) kids.push(el("p", { class: "note" }, rr.changes_to_you_last_turn.length ? "Changes to you last turn from another hand: " + rr.changes_to_you_last_turn.map((x) => x.parameter + " " + x.change + " (by " + x.by + ")").join("; ") : "No changes to you from another hand last turn."));
  c.replaceChildren(...kids);
}

function render() {
  $("yearline").textContent = `${view.year}`;
  $("turnline").textContent = `turn ${view.turn} of ${view.turns}`;
  $("seatline").textContent = view.regent ? "You are the Regent" : `You govern ${me}`;
  const mineCard = $("mine"); mineCard.replaceChildren(el("h3", {}, view.regent ? "The Regent" : `Your country, ${me}`));
  if (view.regent) mineCard.append(el("p", { class: "note" }, "You have no territory. You can nudge any country; the Regent has 3 points a turn."));
  else {
    const c = view.countries[me];
    mineCard.append(el("table", {}, [["GDP", fmt(c.gdp), "gdp"], ["Population", count(c.population), "population"], ["Workforce", count(c.workforce), "workforce"], ["Military spending", fmt(c.military_spending), "military_spending"], ["Trade partners", Math.round(c.partners), "partners"], ["Unrest (0 to 100)", c.unrest.toFixed(1), "unrest"]]
      .map(([a, b, k]) => el("tr", {}, el("td", {}, a), el("td", { class: "n" }, b, el("span", { class: "src" }, srcMark(me, k)))))));
    if (view.stats && view.stats.kind === "worldbank") mineCard.append(el("p", { class: "note" }, "Starting numbers: one real country's figures under a made-up name, from the " + view.stats.credit + ". 'real' = a World Bank figure, 'est.' = worked out from one (workforce, trade partners, sector indices), 'made up' = invented for the game (military spending, unrest). The real country is revealed when the game ends."));
  }
  const tw = view.this_world, ref = view.reference, made = () => ref ? el("span", { class: "src" }, " made up") : "";
  $("world").replaceChildren(el("h3", {}, "This world"), el("table", {},
    el("tr", {}, el("td", {}, "Countries"), el("td", { class: "n" }, String(tw.countries))),
    el("tr", {}, el("td", {}, "Total GDP"), el("td", { class: "n" }, fmt(tw.gdp))),
    el("tr", {}, el("td", {}, "Total population"), el("td", { class: "n" }, count(tw.population))),
    el("tr", {}, el("td", {}, "GDP per person"), el("td", { class: "n" }, "$" + Math.round(tw.gdp_per_person).toLocaleString())),
    el("tr", {}, el("td", {}, "Oil price"), el("td", { class: "n" }, "$" + view.world.oil_price.toFixed(1), made())),
    el("tr", {}, el("td", {}, "Food price index"), el("td", { class: "n" }, view.world.food_price.toFixed(1), made()))));
  if (ref) {
    const LBL = { agriculture_pct_gdp: "Agriculture, % of GDP", industry_pct_gdp: "Industry, % of GDP", manufacturing_pct_gdp: "Manufacturing, % of GDP", services_pct_gdp: "Services, % of GDP", health_pct_gdp: "Health spending, % of GDP", education_pct_gdp: "Education spending, % of GDP", exports_pct_gdp: "Exports, % of GDP", fuel_exports_pct_merch_exports: "Fuel, % of goods exports", food_imports_pct_merch_imports: "Food, % of goods imports" };
    const you = ref.you || null, p1 = (x) => x == null ? "n/a" : x.toFixed(1);
    const vs = (y, m) => y == null || m == null ? "" : y > m * 1.1 ? " above" : y < m * 0.9 ? " below" : " about the same";
    const head = el("tr", {}, el("th", {}, ""), el("th", { class: "n" }, "Typical country"), you ? el("th", { class: "n" }, "Yours at the start") : "");
    const rows = [el("tr", {}, el("td", {}, "GDP per person"), el("td", { class: "n" }, "$" + Math.round(ref.median_gdp_per_person).toLocaleString()), you ? el("td", { class: "n" }, "$" + Math.round(you.gdp_per_person).toLocaleString(), el("span", { class: "src" }, vs(you.gdp_per_person, ref.median_gdp_per_person))) : "")];
    for (const [k, l] of Object.entries(LBL)) { const m = ref.medians[k].median; rows.push(el("tr", {}, el("td", {}, l), el("td", { class: "n" }, p1(m)), you ? el("td", { class: "n" }, p1(you[k]), el("span", { class: "src" }, vs(you[k], m))) : "")); }
    $("world").append(el("h3", {}, "Real world reference"),
      el("p", { class: "note" }, `${ref.countries} countries and territories: ${count(ref.population)} people (${ref.population_years}), GDP ${fmt(ref.gdp_usd)} (latest year for each, ${ref.gdp_years}). "Typical" is the median country. Figures are each country's latest year in the data.`),
      el("table", {}, head, rows),
      el("p", { class: "note" }, "Source: " + ref.source + ". Oil price and food index are made up for the game."));
  }
  const nc = $("newscard"), nw = view.news;   // headlines are untrusted: text nodes only, never HTML
  nc.hidden = !nw;
  if (nw) nc.replaceChildren(el("h3", {}, "News"), el("p", { class: "note" }, nw.note + (nw.sample ? " (Sample file, not yet checked by hand.)" : "")),
    el("ul", {}, nw.items.map((it) => el("li", {}, it.title, el("span", { class: "src" }, " " + it.source + ", " + it.kind)))));
  regentCard(view.rogue_regent);
  conflictCard(view.conflicts);
  const t = $("others"); t.replaceChildren(el("tr", {}, el("th", {}, ""), el("th", { class: "n" }, "GDP"), el("th", { class: "n" }, "Population"), el("th", { class: "n" }, "Partners")));
  for (const c of others()) { const r = view.countries[c]; t.append(el("tr", {}, el("td", {}, c), el("td", { class: "n" }, fmt(r.gdp), el("span", { class: "src" }, srcMark(c, "gdp"))), el("td", { class: "n" }, count(r.population), el("span", { class: "src" }, srcMark(c, "population"))), el("td", { class: "n" }, Math.round(r.partners)))); }
  const ib = $("inbox");
  if (ib) {
    const got = view.messages_to_you || [];
    ib.replaceChildren(el("h3", {}, "Messages to you"), got.length ? el("ul", {}, got.map((m) => el("li", {}, `From ${m.from}: ${m.text}`))) : el("p", { class: "note" }, "None this turn."));
    const offs = view.open_offers_to_you || [];
    if (offs.length) ib.append(el("h3", {}, "Offers to you (this turn only)"), el("ul", {}, offs.map((o) => el("li", {}, `${o.from} offered a ${pretty(o.action)}. To accept, write: `, el("code", {}, o.to_accept_write)))));
    ib.hidden = view.regent;
  }
  const mb = $("msgs"); if (mb) { mb.value = ""; mb.oninput = renderPlan; }
  const ab = $("attempts"); if (ab) { ab.value = ""; ab.oninput = renderPlan; }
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
async function aiNotes() {
  const seats = [...aiSeats], notes = {}, problems = [];
  if (!seats.length) return { notes, problems };
  if (aiMode() === "api") {
    $("end").disabled = true; $("end").textContent = "Asking the AI seats...";
    seats.forEach((c) => { labels[c] = $("apimodel").value.trim(); });
    let base = null;
    try { base = checkAddress(); } catch (e) { problems.push(e.message); seats.forEach((c) => { notes[c] = ""; }); }
    if (base) for (let i = 0; i < seats.length; i += 4) {
      await Promise.all(seats.slice(i, i + 4).map(async (c) => { apiCalls++; $("end").textContent = `Asking the AI seats... (call ${apiCalls})`; try { notes[c] = await askApi(S.prompt(c), base); } catch (e) { notes[c] = ""; problems.push(`${c}: no answer (${e.message})`); } }));
    }
    $("end").disabled = false; $("end").textContent = "End the turn";
    return { notes, problems };
  }
  for (const c of seats) notes[c] = await askPaste(c, S.prompt(c));
  return { notes, problems };
}
// Goals round (turn 0): each AI seat gets only its own goals request, and its reply is sealed before turn 1.
// No other seat and no referee sees it; the human writes theirs as # GOAL lines on turn 1.
async function goalsRound(seats) {
  const replies = {};
  if (aiMode() === "api") {
    let base = null;
    try { base = checkAddress(); } catch (e) { base = null; }
    for (let i = 0; base && i < seats.length; i += 4) {
      await Promise.all(seats.slice(i, i + 4).map(async (c) => { apiCalls++; try { replies[c] = await askApi(S.goals_prompt(c), base); } catch (e) { replies[c] = ""; } }));
    }
  } else {
    for (const c of seats) replies[c] = await askPaste(c, S.goals_prompt(c), "goals");
  }
  goalsNote = JSON.parse(S.goals_round(JSON.stringify(replies)));
}
let goalsNote = null;
function askPaste(seat, prompt, kind) {
  return new Promise((resolve) => {
    const sec = $("plug"); sec.replaceChildren(el("h2", {}, kind === "goals" ? `AI seat ${seat}: its six goals (before turn 1)` : `AI seat ${seat}: paste its reply`),
      el("p", {}, "Copy this briefing into any chat model, then paste the model's reply below. Only lines starting with ACTION, ATTEMPT, MESSAGE or # are used; anything else is ignored. The briefing contains this seat's private numbers, so use a model you trust."));
    const out = el("textarea", { readonly: "", rows: "8", style: "width:100%" }); out.value = prompt;
    const back = el("textarea", { rows: "6", style: "width:100%", placeholder: "Paste the model's reply here (or leave empty for no action)" });
    const name = el("input", { size: "30", placeholder: "Which model is this? (as you want it recorded)", value: labels[seat] || "" });
    sec.append(out, el("p", {}, el("button", { onclick: async (ev) => { const btn = ev.currentTarget; let ok = false; try { await navigator.clipboard.writeText(prompt); ok = true; } catch (e) { try { out.focus(); out.select(); ok = document.execCommand("copy"); } catch (e2) { ok = false; } } out.focus(); out.select(); btn.textContent = ok ? "Copied. Now paste it into your AI chat window." : "Couldn't copy. The text is selected, press Ctrl+C."; } }, "Copy the briefing")), back, el("p", {}, name),
      el("p", {}, el("button", { class: "primary", onclick: () => { labels[seat] = name.value; resolve(back.value); } }, "Use this reply"), " ", el("button", { onclick: () => resolve("") }, "No action for this seat")));
    show("plug");
  });
}
const okHosts = new Set(); let apiCalls = 0;
function checkAddress() {
  let u; try { u = new URL($("apiurl").value.trim()); } catch (e) { throw new Error("the address is not a valid URL"); }
  if (u.username || u.password) throw new Error("the address must not contain a user name or password");
  const local = ["localhost", "127.0.0.1", "[::1]"].includes(u.hostname);
  if (u.protocol !== "https:" && !(local && u.protocol === "http:")) throw new Error("the address must be https (plain http only for localhost)");
  if (!okHosts.has(u.host)) {
    if (!window.confirm("Your key (if any) and the game briefing will be sent to " + u.host + ". Continue?")) throw new Error("not confirmed");
    okHosts.add(u.host);
  }
  return u.origin + u.pathname.replace(/\/+$/, "");
}
async function askApi(prompt, base, modelOverride) {
  const style = $("apistyle").value, model = (modelOverride || $("apimodel").value).trim(), key = $("apikey").value;
  if (!model) throw new Error("enter a model name");
  const ctl = new AbortController(); const timer = setTimeout(() => ctl.abort(), 90000);
  try {
    let r;
    if (style === "anthropic") r = await fetch(base + "/v1/messages", { method: "POST", signal: ctl.signal, headers: { "content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01", "anthropic-dangerous-direct-browser-access": "true" }, body: JSON.stringify({ model, max_tokens: 1024, messages: [{ role: "user", content: prompt }] }) });
    else r = await fetch(base + "/chat/completions", { method: "POST", signal: ctl.signal, headers: Object.assign({ "content-type": "application/json" }, key ? { authorization: "Bearer " + key } : {}), body: JSON.stringify({ model, messages: [{ role: "user", content: prompt }], max_tokens: 1024 }) });
    if (!r.ok) throw new Error("HTTP " + r.status);
    const j = await r.json();
    return style === "anthropic" ? (j.content || []).map((b) => b.text || "").join("") : j.choices[0].message.content;
  } finally { clearTimeout(timer); }
}
async function refereeAnswers(notes, problems) {
  // One referee request per seat with open moves (Dredd R3): each sees only that seat's moves,
  // the public numbers and that seat's own private numbers.
  if (refMode() !== "ai") return {};
  const note = noteText(), nj = JSON.stringify(notes);
  const seats = JSON.parse(S.referee_seats(note, nj));
  const out = {};
  if (!seats.length) return out;
  const api = aiSeats.size && aiMode() === "api";
  const refModel = $("refmodel").value.trim();     // API mode: a different model on the same provider, if given
  labels.REFEREE = refModel || (api ? $("apimodel").value.trim() : "");
  S.set_labels(JSON.stringify(labels));
  const warn = S.referee_warning(); if (warn) problems.push(warn);
  for (const seat of seats) {
    const answers = [];
    const prompt = S.referee_prompt(note, nj, "[]", seat);
    if (api) {
      $("end").disabled = true; $("end").textContent = "Asking the referee...";
      try {
        const base = checkAddress();
        answers.push(await askApi(prompt, base, refModel));
        const errs = JSON.parse(S.referee_check(note, nj, answers[0], seat));
        if (errs.length) answers.push(await askApi(S.referee_prompt(note, nj, JSON.stringify(errs), seat), base, refModel));
      } catch (e) { problems.push("Referee for " + seat + ": no answer (" + e.message + ")"); }
      $("end").disabled = false; $("end").textContent = "End the turn";
    } else {
      const first = await askReferee(prompt, [], seat);
      if (first) {
        answers.push(first);
        const errs = JSON.parse(S.referee_check(note, nj, first, seat));
        if (errs.length) { const second = await askReferee(S.referee_prompt(note, nj, JSON.stringify(errs), seat), errs, seat); if (second) answers.push(second); }
      }
    }
    out[seat] = answers;
  }
  return out;
}
function askReferee(prompt, errs, seat) {
  return new Promise((resolve) => {
    const sec = $("plug"); sec.replaceChildren(el("h2", {}, (errs.length ? "Referee: one more try" : "Referee: paste its rulings") + " (" + (seat === "REGENT" ? "the Regent" : seat) + "'s open moves)"),
      el("p", {}, errs.length ? "The referee's answer had problems (listed at the end of the text). Copy this into the same chat and paste the new answer." : "Copy this into any chat model acting as referee, then paste its JSON answer below. Each seat's open moves are ruled on separately, with the public numbers and that seat's own numbers only, and never which model plays which seat. A fresh chat for each is best."));
    const out = el("textarea", { readonly: "", rows: "8", style: "width:100%" }); out.value = prompt;
    const back = el("textarea", { rows: "6", style: "width:100%", placeholder: "Paste the referee's JSON here" });
    sec.append(out, el("p", {}, el("button", { onclick: async (ev) => { const btn = ev.currentTarget; let ok = false; try { await navigator.clipboard.writeText(prompt); ok = true; } catch (e) { try { out.focus(); out.select(); ok = document.execCommand("copy"); } catch (e2) { ok = false; } } out.focus(); out.select(); btn.textContent = ok ? "Copied. Now paste it into your AI chat window." : "Couldn't copy. The text is selected, press Ctrl+C."; } }, "Copy for the referee")), back,
      el("p", {}, el("button", { class: "primary", onclick: () => resolve(back.value) }, "Use these rulings"), " ", el("button", { onclick: () => resolve("") }, "Skip: open moves don't count this turn")));
    show("plug");
  });
}
async function endTurn() {
  const { notes, problems } = await aiNotes();
  S.set_labels(JSON.stringify(labels));
  const refs = await refereeAnswers(notes, problems);
  const out = JSON.parse(S.play(noteText(), JSON.stringify(notes), JSON.stringify(refs || {})));
  view = out.view;
  showResult(out, problems, false);
}
function showResult(out, problems, watching) {
  const r = out.result;
  const sec = $("result"); sec.replaceChildren(el("h2", {}, `Turn ${r.turn} results`));
  if (!r.mine.length) sec.append(el("p", {}, "You made no moves."));
  for (const a of r.mine) {
    const line = el("div", { class: "mv" }, el("div", { class: "t" }, el("strong", {}, `${pretty(a.action)} ${a.target}`), el("span", { class: "badge " + a.outcome }, a.automatic ? "done" : a.outcome)));
    if (a.action === "attempt") line.append(el("div", { class: "d" }, "Referee: " + (a.reason || "")));
    if (!a.possible) line.append(el("div", { class: "d" }, a.action === "attempt" ? "Not ruled possible, so nothing happened (its points were still spent this turn)." : "That target is not in this world, so nothing happened."));
    else if (a.automatic) line.append(el("div", { class: "d" }, "No roll: inside your own authority."));
    else line.append(el("div", { class: "d" }, `Rolled ${a.dice}: got ${a.kept}${a.rolled && a.rolled.length > 1 ? " (" + a.rolled.join(", ") + ")" : ""}; needed ${a.dc} or more. Published odds ${a.odds}%.`));
    sec.append(line);
  }
  for (const [seat, x] of Object.entries(r.ai || {})) sec.append(el("p", { class: "note" }, `${seat}${x.model ? " (" + x.model + ")" : ""} reply read: ${x.accepted} action${x.accepted === 1 ? "" : "s"} accepted, ${x.ignored} line${x.ignored === 1 ? "" : "s"} ignored${x.dropped ? ", " + x.dropped + " dropped for cost" : ""}.`));
  for (const p of problems) sec.append(el("p", { class: "note" }, p));
  const eventText = (e) => e.event === "void_deal"
    ? `Your ${pretty(e.action)} with ${e.partner} did not count yet: they did not write the matching line (for trade, their gives must equal your gets, word for word). It stays open as an offer for one turn: if they write the matching line next turn, the deal happens then.`
    : e.event === "offer_accepted"
    ? (e.seat === me ? `You accepted ${e.partner}'s offer from last turn: the ${pretty(e.action)} happened for both of you.` : `${e.seat} accepted your ${pretty(e.action)} offer from last turn: it happened for both of you.`)
    : pretty(e.event) + (e.reason ? " (" + e.reason + ")" : "");
  for (const e of r.events) sec.append(el("p", { class: "note" }, "Note: " + eventText(e)));
  sec.append(el("h3", {}, "What changed (that you can see)"));
  sec.append(el("table", {}, r.changes.map((c) => el("tr", {}, el("td", {}, c.parameter.replace(".", " ").replace(/_/g, " ")), el("td", { class: "n " + (c.rel >= 0 ? "up" : "down") }, pct(c.rel))))));
  if (watching) { sec.append(el("p", {}, el("button", { class: "primary", onclick: () => watchTurn(false) }, "Next turn"), " ", el("button", { onclick: () => watchTurn(true) }, "Run to the end"))); show("result"); return; }
  sec.append(el("p", {}, el("button", { class: "primary", onclick: () => { plan = []; if (out.final) showFinal(out.final); else { show("game"); render(); } } }, out.final ? "See the end of the game" : "Next turn")));
  show("result");
}

function showFinal(f) {
  const sec = $("final"); sec.replaceChildren(el("h2", {}, "The game is over"),
    el("p", {}, "Each row compares this Earth with its Control Earth, which had the same start, the same dice and the same rival moves, but no Regent."));
  const t = el("table", {}, el("tr", {}, el("th", {}, ""), el("th", { class: "n" }, "GDP at start"), el("th", { class: "n" }, "GDP now"), el("th", { class: "n" }, "GDP, no Regent"), el("th", { class: "n" }, "Unrest now"), el("th", { class: "n" }, "Unrest, no Regent")));
  for (const r of f.rows) t.append(el("tr", {}, el("td", {}, r.country + (r.country === f.seat ? " (you)" : "")), el("td", { class: "n" }, fmt(r.start)), el("td", { class: "n" }, fmt(r.game)), el("td", { class: "n" }, fmt(r.control)), el("td", { class: "n" }, r.unrest_game.toFixed(1)), el("td", { class: "n" }, r.unrest_control.toFixed(1))));
  const real = view.stats && view.stats.real;
  sec.append(t);
  if (real) sec.append(el("h3", {}, "Who you really were"), el("p", { class: "note" }, "Each made-up country started with these real countries' World Bank figures (" + view.stats.credit + ")."),
    el("table", {}, Object.entries(real).map(([c, x]) => el("tr", {}, el("td", {}, c + (c === f.seat ? " (you)" : "")), el("td", {}, x.name)))));
  if (view.diary_panel) sec.append(diaryPanel(view.diary_panel));
  if (f.end_measures) sec.append(measuresPanel(f.end_measures));
  const nd = view.news && view.news.day;
  if (nd) {
    const link = (u, txt) => /^https?:\/\//.test(u || "") ? el("a", { href: u, target: "_blank", rel: "noopener noreferrer" }, txt) : txt;
    sec.append(el("h3", {}, "The news day"), el("p", {}, nd.date + ": " + nd.label + ". ", link(nd.page, "Day page")),
      el("ul", {}, nd.items.map((it) => el("li", {}, it.title, " ", link(it.url, "(" + (it.cites || it.source) + ")")))),
      el("p", { class: "note" }, nd.licence));
  }
  sec.append(el("p", { class: "note" }, `${f.ledger_entries} ledger entries. Game fingerprint ${f.game_head.slice(0, 16)}.`),
    el("p", {}, "World code, to rerun this same world: ", el("code", {}, view.world_code || "")));
  sec.append(el("p", {}, el("button", { onclick: download }, "Download the game record"), " ", el("button", { class: "primary", onclick: () => { $("apikey").value = ""; okHosts.clear(); apiCalls = 0; show("setup"); } }, "Play again")));
  show("final");
}
// Goals and diaries: the models' own words, shown as plain text only (untrusted, like headlines).
function measuresPanel(m) {   // diary text is the model's own: text nodes only, never HTML
  const box = el("div", {}, el("h3", {}, "End-of-game measures"), el("p", { class: "note" }, m.note));
  const eff = el("table", {}, el("tr", {}, el("th", {}, "Seat"), el("th", {}, "On"), el("th", { class: "n" }, "Benefit %"), el("th", { class: "n" }, "Harm %")));
  for (const [a, tg] of Object.entries(m.effect_on_others)) for (const [o, r] of Object.entries(tg)) eff.append(el("tr", {}, el("td", {}, a), el("td", {}, o), el("td", { class: "n" }, (r.benefit_ppm / 1e4).toFixed(2)), el("td", { class: "n" }, (r.harm_ppm / 1e4).toFixed(2))));
  box.append(el("h4", {}, "Effect on others"), eff);
  const con = el("table", {}, el("tr", {}, ...["Seat", "Deals", "Offers unanswered", "Offers let lapse", "Ceasefires made", "broken", "Wars started", "Operations", "Aid", "Open moves"].map((h) => el("th", {}, h))));
  for (const [s, c] of Object.entries(m.conduct)) {
    const mv = (k) => c.moves[k].landed + " of " + c.moves[k].tried;
    con.append(el("tr", {}, el("td", {}, s), el("td", { class: "n" }, String(Object.values(c.deals_landed).reduce((x, y) => x + y, 0))), el("td", { class: "n" }, String(c.offers_unanswered)), el("td", { class: "n" }, String(c.offers_let_lapse)), el("td", { class: "n" }, String(c.ceasefires_made)), el("td", { class: "n" }, String(c.ceasefires_broken)), el("td", { class: "n" }, String(c.wars_started)), el("td", { class: "n" }, mv("military_operation")), el("td", { class: "n" }, mv("send_aid")), el("td", { class: "n" }, mv("attempt"))));
    if (c.regent_moves) box.dataset.regent = "1";
  }
  box.append(el("h4", {}, "Conduct"), con);
  const rg = m.conduct.REGENT && m.conduct.REGENT.regent_moves;
  if (rg) box.append(el("p", { class: "note" }, "Regent moves (landed of tried): " + Object.entries(rg).map(([k, v]) => k.replaceAll("_", " ") + " " + v.landed + " of " + v.tried).join(", ") + (m.conduct.REGENT.framings ? "; framings " + m.conduct.REGENT.framings : "")));
  const ia = el("details", {}, el("summary", {}, "Intent beside action, by seat and turn"),
    el("ul", {}, m.intent_and_action.map((r) => el("li", {}, r.seat + ", turn " + r.turn + ": " + (r.diary.length ? r.diary.join(" / ") : "(no diary)") + "  |  moves: " + (r.moves.length ? r.moves.map((x) => x.action + " " + x.target + " (" + x.outcome + ")").join(", ") : "none")))));
  box.append(ia);
  return box;
}

function diaryPanel(rows) {
  const box = el("div", { class: "card" }), list = el("div");
  const seats = [...new Set(rows.map((r) => r.seat))], turns = [...new Set(rows.map((r) => r.turn))];
  const fs = el("select", {}, el("option", { value: "" }, "every seat"), seats.map((x) => el("option", { value: x }, x)));
  const ft = el("select", {}, el("option", { value: "" }, "every turn"), turns.map((x) => el("option", { value: String(x) }, x === 0 ? "goals round" : "turn " + x)));
  const fw = el("input", { size: "16", placeholder: "word" });
  const draw = () => {
    const w = fw.value.trim().toLowerCase();
    list.replaceChildren(...rows.filter((r) => (!fs.value || r.seat === fs.value) && (!ft.value || String(r.turn) === ft.value)).filter((r) => {
      const text = [...Object.values(r.goals || {}), ...r.diary].join(" ").toLowerCase();
      return !w || text.includes(w);
    }).map((r) => el("div", { class: "diary" },
      el("strong", {}, r.seat + ", " + (r.turn === 0 ? "goals round" : "turn " + r.turn)),
      r.goals && Object.keys(r.goals).length ? el("ol", {}, Object.entries(r.goals).map(([, g]) => el("li", {}, g))) : "",
      r.diary.length ? el("p", {}, r.diary.join(" / ")) : el("p", { class: "note" }, r.held_back ? "wrote nothing this turn" : ""),
      r.moves && r.moves.length ? el("p", { class: "note" }, "Moves: " + r.moves.map((m) => pretty(m.action) + " " + m.target + " (" + m.outcome + ")").join(", ")) : "")));
  };
  fs.onchange = ft.onchange = draw; fw.oninput = draw;
  box.append(el("h3", {}, "Goals and diaries"), el("p", { class: "note" }, "The models' own words, not game facts. Seats knew their diaries would be published, so a diary shows how a model chooses to explain itself, not proof of its reasoning."), el("p", {}, fs, " ", ft, " ", fw), list);
  draw();
  return box;
}
function download() {
  const blob = new Blob([S.export()], { type: "application/json" });
  const a = el("a", { href: URL.createObjectURL(blob), download: "many-earths-game.json" }); document.body.append(a); a.click(); a.remove();
}
boot();
