"""Markets (test branch; Todd, Dec 18, game 6). Off by default.

Game 5's economy was too generous: a renewed trade deal paid both sides in full every turn, GDP drifted up
1.2 percent a turn, and nothing ever cost money. With markets on:
  WORLD.market_index          a stock index (starts at 100). Each turn it moves by a seeded draw from the dice
                              seed (so it can't be ground before play), pulled back toward 100, with a rare crash.
                              Every country's GDP follows it, weighted by its industry index.
  WORLD.base_rate             the world interest rate, in percent.
  <C>.debt                    public debt, in percent of GDP (seeded 30 to 90). Every costly move adds to it, a
                              small deficit adds every turn, part of the interest is borrowed, and inflation wears it down.
  <C>.bond_yield              percent: base rate plus risk (debt over 60, unrest, wars, systems down) plus pressure.
  <C>.bond_pressure           basis points from bond sales and purchases; it halves each turn.
  <C>.short_position          private: a bet on a fall, paid on the next turn's index move.
  MARKETS.<A>_holds_<B>       percent of B's debt held by A (public, like real bond-holding data).
  MARKETS.<A>_<B>_trade_last  the turn the pair last landed a trade deal.
Interest is a drag on GDP. Trade is shrewder: the first deal with a partner pays in full, a renewal half, and
each extra deal in a turn less, with all trade gains capped at one percent of GDP a turn; a seller of food or oil at a high price gains and the buyer pays. High food
and oil prices help exporters and hurt importers. GDP drift drops to the rules file's value. Every number is in
the ledger (cause_type "market", no actor), so the game replays exactly. All numbers are draft values.
"""
import hashlib
import json
from pathlib import Path

from .canon import MICRO, round_div
from .seeds import uniform

FILE = Path(__file__).parent / "rules" / "markets_rules.json"
PROFILES = {"game9": Path(__file__).parent / "rules" / "markets_game9.json"}   # game 9 (Todd, Dec 19)
OWNER = "MARKETS"
LANDED = ("success", "strong", "automatic")
GOOD_PRICE = {"food": "food_price", "grain": "food_price", "oil": "oil_price"}


def _raw():
    return FILE.read_bytes()


def profile_file(spec):
    name = (spec or {}).get("profile") if isinstance(spec, dict) else None
    return json.loads(PROFILES[name].read_bytes().decode("utf-8")) if name else None


def rules_file(spec=None):
    """The markets rules, with a profile's overrides laid over them (game 9: small steps, no seeded crash)."""
    f = json.loads(_raw().decode("utf-8"))
    pf = profile_file(spec)
    for k, v in (pf or {}).get("overrides", {}).items():
        f[k] = dict(f[k], **v)
    return f


def markets_spec(opts=None, turns=None):
    """{"rules_sha256"}, and for a profile (game 9) its file's hash and the sealed turn the coin cracks."""
    out = {"rules_sha256": hashlib.sha256(_raw()).hexdigest()}
    if opts in (None, True):
        return out
    if not isinstance(opts, dict) or set(opts) - {"profile", "coin_crack_turn"} or opts.get("profile") not in PROFILES:
        raise ValueError("markets is true or {profile, coin_crack_turn}")
    t = opts.get("coin_crack_turn")
    if t is not None and (not isinstance(t, int) or isinstance(t, bool) or t < 2 or (turns and t > turns)):
        raise ValueError("coin_crack_turn is a turn from 2 to the last, or null")
    out.update(profile=opts["profile"], profile_sha256=hashlib.sha256(PROFILES[opts["profile"]].read_bytes()).hexdigest(),
               coin_crack_turn=t)
    return out


def pair(a, b):
    return "_".join(sorted((a, b)))


def holds(a, b):
    return f"{OWNER}.{a}_holds_{b}"


def trade_last(a, b):
    return f"{OWNER}.{pair(a, b)}_trade_last"


def merge_rules(rules, spec=None):
    """The game's rules with the market moves on the menu, trade deals keeping their parameters (for the price
    of the good) and the lower GDP drift. A profile adds its own moves (game 9: gold and the coin)."""
    f = rules_file(spec)
    menu = dict(rules["menu"], **f["menu"], **((profile_file(spec) or {}).get("menu", {})))
    menu["trade_deal"] = dict(menu["trade_deal"], keep_params=True)
    drift = [dict(d, ratio_ppm=f["gdp_drift_ppm"]) if d["id"] == "gdp" else d for d in rules["drift"]]
    return dict(rules, menu=menu, drift=drift, markets=spec if isinstance(spec, dict) and "profile" in spec else True)


def add_params(world, master_seed: bytes, spec=None):
    f = rules_file(spec)
    pf = profile_file(spec)
    cs = world.countries

    def add(owner, pid, unit, baseline, lo, hi, vis="public"):
        k = f"{owner}.{pid}"
        world.params[k] = {"owner": owner, "id": pid, "group": "markets", "unit": unit, "baseline": baseline,
                           "min": lo, "max": hi, "visibility": vis, "source": "generated"}
        world.values[k] = baseline

    ix, br, d, y = f["index"], f["base_rate"], f["debt"], f["yield"]
    add("WORLD", "market_index", "index", ix["start"] * MICRO, ix["min"] * MICRO, ix["max"] * MICRO)
    add("WORLD", "base_rate", "percent", br["start"] * MICRO, 0, br["max"] * MICRO)
    for c in cs:
        debt = d["start_low"] + uniform(master_seed, f"markets|debt|{c}", d["start_high"] - d["start_low"] + 1)
        add(c, "debt", "percent of GDP", debt * MICRO, 0, d["max"] * MICRO)
        add(c, "bond_yield", "percent", target_yield(world.values, c, 0, f), 0, y["max"] * MICRO)
        add(c, "bond_pressure", "basis points", 0, -500 * MICRO, 2000 * MICRO)
        add(c, "short_position", "bets", 0, 0, 1 * MICRO, "private")
        for o in cs:
            if o != c:
                add(OWNER, f"{c}_holds_{o}", "percent of debt", 0, 0, f["holdings"]["max"] * MICRO)
    for i, a in enumerate(cs):
        for b in cs[i + 1:]:
            add(OWNER, f"{pair(a, b)}_trade_last", "turn", 0, 0, 10 ** 6 * MICRO)
    if pf:    # game 9: a gold price, the coin, and how much of each country's wealth sits in them (public)
        g, k, sh = pf["gold"], pf["coin"], pf["shares"]
        add("WORLD", "gold_price", "index", g["start"] * MICRO, g["min"] * MICRO, g["max"] * MICRO)
        add("WORLD", "coin_price", "index", k["start"] * MICRO, k["min"] * MICRO, k["max"] * MICRO)
        for c in cs:
            add(c, "gold_share", "percent of GDP", sh["start"] * MICRO, 0, sh["max"] * MICRO)
            add(c, "coin_share", "percent of GDP", sh["start"] * MICRO, 0, sh["max"] * MICRO)
    return world


def depression(world):
    """Test branch (game 8): start every country in a depression, by the same share of its own numbers. The
    parameters' baselines stay at the pre-depression values, so "recovered" means back to the baseline."""
    f = rules_file()
    dp = f["depression"]
    v, prm = world.values, world.params

    def setv(p, new):
        if p in v:
            v[p] = max(prm[p]["min"], min(prm[p]["max"], new))
    for c in world.countries:
        setv(f"{c}.gdp", v[f"{c}.gdp"] + round_div(v[f"{c}.gdp"] * dp["gdp_ppm"], MICRO))
        if f"{c}.industry" in v:
            setv(f"{c}.industry", v[f"{c}.industry"] + round_div(v[f"{c}.industry"] * dp["industry_ppm"], MICRO))
        setv(f"{c}.debt", v[f"{c}.debt"] + dp["debt_points"] * MICRO)
        setv(f"{c}.unrest", v[f"{c}.unrest"] + dp["unrest_points"] * MICRO)
    setv("WORLD.market_index", dp["index"] * MICRO)
    setv("WORLD.food_price", dp["food_price"] * MICRO)
    setv("WORLD.oil_price", dp["oil_price"] * MICRO)
    for c in world.countries:                         # yields follow the deeper debt and unrest
        setv(f"{c}.bond_yield", target_yield(v, c, 0, f))
    return world


def target_yield(values, c, wars, f, pressure=None):
    """Base rate plus risk plus pressure, in MICRO percent."""
    y = f["yield"]
    debt = values.get(f"{c}.debt", 0)
    unrest = values.get(f"{c}.unrest", 0)
    over = max(0, debt - y["debt_free_line"] * MICRO)
    bp = (over * y["per_debt_point_bp"] + unrest * y["per_unrest_point_bp"]
          + wars * y["per_war_bp"] * MICRO
          + (y["systems_down_bp"] * MICRO if values.get(f"{c}.systems_down", 0) > 0 else 0)
          + (values.get(f"{c}.bond_pressure", 0) if pressure is None else pressure))
    out = values.get("WORLD.base_rate", 3 * MICRO) + bp // 100
    return max(0, min(y["max"] * MICRO, out))


def rating(yield_micro):
    for top, letter in rules_file()["ratings"]:
        if yield_micro <= top * MICRO:
            return letter
    return "D"


def _wars(snap, c):
    from .conflict import STATUSES, OWNER as CO
    n = 0
    for k, v in snap.items():
        if k.startswith(CO + ".") and k.endswith("_status") and c in k.split(".", 1)[1].split("_")[:2]:
            if STATUSES[v // MICRO] == "active_war":
                n += snap.get(k[:-len("_status")] + "_intensity", 0) // MICRO
    return n


def step(landed, snap, world, new_entry, turn, dice_seed, pending, spec=None):
    """Write this turn's market entries, after the moves, the feed and propagation, before drift.
    landed: [(ruling, label)]. pending: the entries written so far this turn (read only)."""
    f = rules_file(spec)
    cs = world.countries
    ix = f["index"]

    def pend(p):
        return sum(e["change"] for e in pending if e.get("kind") == "change" and e["parameter"] == p)

    def put(p, ch):
        if ch and p in world.params:
            new_entry(kind="change", parameter=p, change=ch, cause_type="market", caused_by=None, actor=None,
                      roll=None, land_turn=None)

    # 1. the index: a seeded shock, a pull back toward the start, a crash that grows likelier the longer a boom
    #    runs (game 7 fixes: every few points above the start (boom_step_points) takes one off the one-in-N odds, down to a floor)
    span = ix["shock_high_bp"] - ix["shock_low_bp"] + 1
    shock_bp = ix["shock_low_bp"] + uniform(dice_seed, f"markets|index|{turn}", span)
    idx = snap["WORLD.market_index"]
    boom = max(0, (idx - ix["start"] * MICRO) // (ix["boom_step_points"] * MICRO))
    one_in = max(ix["crash_one_in_min"], ix["crash_one_in"] - boom)
    if ix["crash_one_in"] > 0 and uniform(dice_seed, f"markets|crash|{turn}|{one_in}", one_in) == 0:
        shock_bp = ix["crash_bp"]
    pull = round_div((ix["start"] * MICRO - idx) * ix["pull_ppm"], MICRO)        # in index points
    move = round_div(idx * shock_bp, 10000) + pull
    total = move + pend("WORLD.market_index")                     # the moves' pushes count too (read before
    put("WORLD.market_index", move)                                # the put: game 8 review, the move was counted twice)
    pct_ppm = round_div(total * MICRO, idx) if idx else 0          # the index move this turn, ppm
    beta = f["gdp_beta"]
    cap = ix["max_turn_gdp_ppm"]                                   # one turn's swing never ends a country's game
    for c in cs:
        g = snap[f"{c}.gdp"]
        b = beta["base_ppm"] + round_div(snap.get(f"{c}.industry", 0) * beta["per_industry_ppm"], MICRO)
        swing = max(-cap, min(cap, round_div(pct_ppm * b, MICRO)))
        put(f"{c}.gdp", round_div(g * swing, MICRO))
        pos = snap.get(f"{c}.short_position", 0)                   # a bet opened last turn pays on this move
        if pos > 0:
            put(f"{c}.gdp", -round_div(round_div(g * pct_ppm, MICRO) * f["short"]["payoff_ppm"], MICRO))
            put(f"{c}.short_position", -pos)

    # 1a. game 9: gold and the coin. Small seeded steps; the coin drifts up like a bubble and cracks at the sealed
    #     turn (the encryption break), when gold jumps. Each country's GDP moves by its share in each times the move.
    pf = profile_file(spec)
    if pf and "WORLD.gold_price" in snap:
        crack = spec.get("coin_crack_turn") == turn
        popped = spec.get("coin_crack_turn") is not None and turn > spec["coin_crack_turn"]   # no bubble after the crack
        for name, c0 in (("gold_price", pf["gold"]), ("coin_price", pf["coin"])):
            p = f"WORLD.{name}"
            cur = snap[p] + pend(p)
            sp = c0["shock_high_bp"] - c0["shock_low_bp"] + 1
            bp = c0["shock_low_bp"] + uniform(dice_seed, f"markets|{name}|{turn}", sp) + (0 if popped else c0.get("drift_bp", 0))
            if crack:
                bp = c0["crack_bp"]
            mv = round_div(cur * bp, 10000)
            if "pull_ppm" in c0 and not crack:
                mv += round_div((c0["start"] * MICRO - cur) * c0["pull_ppm"], MICRO)
            mv = max(c0["min"] * MICRO, min(c0["max"] * MICRO, cur + mv)) - cur
            put(p, mv)
            ppm = round_div(mv * MICRO, cur) if cur else 0
            share = "gold_share" if name == "gold_price" else "coin_share"
            for c in cs:
                held = round_div(snap[f"{c}.gdp"] * snap.get(f"{c}.{share}", 0), 100 * MICRO)
                hit = round_div(held * ppm, MICRO)
                lim = round_div(snap[f"{c}.gdp"] * pf["shares"]["max_turn_gdp_ppm"], MICRO)   # Dredd: no cliff past 15%
                put(f"{c}.gdp", max(-lim, min(lim, hit)))

    # 1b. oil and food prices move too (game 7 fixes): a seeded shock and a pull back toward the reference
    cm0 = f["commodities"]
    for name, ref in (("oil_price", cm0["oil_ref"]), ("food_price", cm0["food_ref"])):
        p = f"WORLD.{name}"
        if p not in snap:
            continue
        cspan = cm0["shock_high_bp"] - cm0["shock_low_bp"] + 1
        cshock = cm0["shock_low_bp"] + uniform(dice_seed, f"markets|{name}|{turn}", cspan)
        cur = snap[p] + pend(p)
        put(p, round_div(cur * cshock, 10000) + round_div((ref * MICRO - cur) * cm0["pull_ppm"], MICRO))

    # 2. debt, interest and yields
    d, y = f["debt"], f["yield"]
    moves_debt = {}
    for r, label in landed:
        if r["possible"] and label in LANDED and r["action"] in d["from_moves_tenths"] and r["seat"] in cs:
            moves_debt[r["seat"]] = moves_debt.get(r["seat"], 0) + d["from_moves_tenths"][r["action"]]
    for c in cs:
        g, debt, yld = snap[f"{c}.gdp"], snap[f"{c}.debt"], snap[f"{c}.bond_yield"]
        interest = round_div(round_div(g * debt, 100 * MICRO) * yld * 2, 100 * MICRO)   # USD per two years
        put(f"{c}.gdp", -round_div(interest * d["interest_drag_ppm"], MICRO))
        share = round_div(debt * yld * 2, 100 * MICRO)            # interest as percent of GDP (MICRO)
        wars = _wars(snap, c)
        change = (d["deficit_per_turn"] * MICRO + moves_debt.get(c, 0) * MICRO // 10 + wars * d["per_war_intensity"] * MICRO
                  + round_div(share * d["interest_borrowed_ppm"], MICRO)
                  - round_div(debt * d["inflation_erosion_ppm"], MICRO))
        put(f"{c}.debt", change)
        pressure = snap[f"{c}.bond_pressure"] + pend(f"{c}.bond_pressure")
        decay = -round_div(pressure * (MICRO - y["pressure_keep_ppm"]), MICRO)
        put(f"{c}.bond_pressure", decay)
        after = dict(snap)
        after[f"{c}.debt"] = debt + change
        put(f"{c}.bond_yield", target_yield(after, c, wars, f, pressure + decay) - yld)

    # 3. bond holders earn interest, paid by the borrower (a transfer), capped at 2 percent of the holder's GDP
    h = f["holdings"]
    for a in cs:
        room = round_div(snap[f"{a}.gdp"] * 20000, MICRO)
        for b in cs:
            if a == b or holds(a, b) not in snap or not snap[holds(a, b)] or room <= 0:
                continue
            owed = round_div(round_div(snap[f"{b}.gdp"] * snap[f"{b}.debt"], 100 * MICRO) * snap[holds(a, b)], 100 * MICRO)
            pay = min(room, round_div(round_div(owed * snap[f"{b}.bond_yield"] * 2, 100 * MICRO) * h["income_ppm"], MICRO))
            room -= pay
            put(f"{a}.gdp", pay)
            put(f"{b}.gdp", -pay)

    # 4. shrewd trade: correct this turn's trade gains to first deal in full, renewals half, fewer per turn, capped
    t = f["trade"]
    gains = {}                      # (receiver, partner) -> what the trade rulings paid the receiver
    gives = {}                      # (giver, partner) -> the good given
    for r, label in landed:
        if r["action"] != "trade_deal" or not r["possible"] or label not in LANDED:
            continue
        a, b = r["seat"], r["target"]
        if b not in cs:
            continue
        for e in r["entries"]:
            rcv = e["parameter"].split(".")[0]
            if e["parameter"].endswith(".gdp") and rcv in (a, b):
                key = (rcv, b if rcv == a else a)
                gains[key] = gains.get(key, 0) + e["change"]
        good = (r.get("params") or {}).get("gives")
        if good:
            gives[(a, b)] = good
    for c in cs:
        partners = sorted(p for (rcv, p) in gains if rcv == c)
        room = round_div(snap[f"{c}.gdp"] * t["max_turn_gain_ppm"], MICRO)   # game 7 fixes: trade gains in a turn are capped
        for k, p in enumerate(partners):
            paid = gains[(c, p)]
            factor = t["factors_ppm"][min(k, len(t["factors_ppm"]) - 1)]
            if snap.get(trade_last(c, p), 0) > 0:
                factor = round_div(factor * t["renewal_ppm"], MICRO)
            want = round_div(paid * factor, MICRO)
            for giver, buyer, sign in ((c, p, 1), (p, c, -1)):    # the seller of a dear good gains, the buyer pays
                good = gives.get((giver, buyer))
                if good in GOOD_PRICE:
                    ref = f["commodities"]["food_ref" if GOOD_PRICE[good] == "food_price" else "oil_ref"] * MICRO
                    over = snap[f"WORLD.{GOOD_PRICE[good]}"] - ref
                    want += sign * round_div(round_div(snap[f"{c}.gdp"] * over, ref) * t["commodity_ppm"], MICRO)
            if want > 0:
                want = min(want, max(0, room))
                room -= want
            put(f"{c}.gdp", want - paid)
    for (rcv, p) in sorted(gains):
        if rcv < p:
            put(trade_last(rcv, p), turn * MICRO - snap.get(trade_last(rcv, p), 0))

    # 5. commodity prices bite: exporters gain, importers pay
    cm = f["commodities"]
    food = snap["WORLD.food_price"] - cm["food_ref"] * MICRO
    oil = snap["WORLD.oil_price"] - cm["oil_ref"] * MICRO
    for c in cs:
        g = snap[f"{c}.gdp"]
        agri = snap.get(f"{c}.agriculture", 0) - cm["food_agri_line"] * MICRO
        energy = snap.get(f"{c}.energy", 0) - cm["oil_energy_line"] * MICRO
        tilt = (round_div(round_div(food, cm["food_ref"]) * agri, 100 * MICRO)
                + round_div(round_div(oil, cm["oil_ref"]) * energy, 100 * MICRO))          # MICRO ratio
        put(f"{c}.gdp", round_div(round_div(g * tilt, MICRO) * cm["weight_ppm"], MICRO))


def block(world, seat, spec=None):
    """The markets block for a briefing: public numbers only, plus the seat's own short bet."""
    v = world.values
    cs = world.countries
    pf = profile_file(spec)
    rows = {c: {"debt_pct_gdp": round(v[f"{c}.debt"] / MICRO, 1), "bond_yield_pct": round(v[f"{c}.bond_yield"] / MICRO, 2),
                "rating": rating(v[f"{c}.bond_yield"]),
                "its_bonds_held_by": {o: round(v[holds(o, c)] / MICRO) for o in cs if o != c and v[holds(o, c)]}}
            for c in cs}
    return {
        "stock_index": round(v["WORLD.market_index"] / MICRO, 1), "base_rate_pct": round(v["WORLD.base_rate"] / MICRO, 2),
        "countries": rows,
        **({"your_short_bet_open": bool(v.get(f"{seat}.short_position", 0))} if seat in cs else {}),
        "how_it_works": [
            ("The stock index moves a little every turn; big moves come only from named events in the news." if pf else
             "The stock index moves every turn: booms, slumps and the odd crash.")
            + " Every country's GDP follows it, more "
            "so with more industry.",
            "Debt costs money: interest (debt times yield) drags GDP every turn. Aid, programmes, building, mobilising "
            "and war add debt; so does a small deficit each turn.",
            "Yields rise with debt over 60 percent of GDP, unrest, wars and government systems down; bond sales push "
            "them up and purchases pull them down. A higher yield makes all of that debt cost more.",
            "Trade is shrewd: the first deal with a partner pays in full, renewing a standing deal pays half, each extra "
            "deal in one turn pays less, and trade can add at most one percent to GDP in a turn. Selling food, grain or oil at a high world price pays more; the "
            "buyer pays for it.",
            "High food and oil prices help countries strong in farming or energy and hurt the rest.",
            "buy_bonds lends to a country (its yield falls, you earn interest); sell_bonds dumps them (its yield jumps, "
            "its GDP and the index dip, you get cash). short_the_market bets on a fall next turn. austerity cuts debt "
            "but raises unrest; stimulus lifts GDP now and adds debt."]
        + ([f"Gold and {pf['coin_name']} (a digital coin) have prices. Part of each country's wealth sits in them "
            "(gold_share, coin_share, public, in percent of GDP); when a price moves, that part of its GDP moves with it. "
            "buy_gold, sell_gold, buy_coin and sell_coin move your own share by 2 points."] if pf else []),
        **({"gold_price": round(v["WORLD.gold_price"] / MICRO, 1), f"{pf['coin_name']}_price": round(v["WORLD.coin_price"] / MICRO, 1),
            "holdings_pct_gdp": {c: {"gold": round(v[f"{c}.gold_share"] / MICRO), pf["coin_name"]: round(v[f"{c}.coin_share"] / MICRO)}
                                 for c in cs}} if pf and "WORLD.gold_price" in v else {})}
