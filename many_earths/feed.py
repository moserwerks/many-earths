"""The referee's feed (test branch; game 5). Off by default.

Each turn the referee may add, before the turn is applied:
  events     up to 3 world events (disasters, shocks), each a headline and up to 4 percent changes to country or
             world numbers (population included, capped lower). They are ledger changes with cause "event" and
             actor "EVENT", and they spread through the causal graph like any change.
  headlines  up to 6 current-events headlines on the two years just played (plain text, no links). A joke line
             must carry a satire source: comedysite.fake or buffalo<place>news.fake.
  planted    a situation for one seat, shown in that seat's next briefing only.
With the referee_chain setting on (game 7 fixes), every event also names its cause: a chain of one to three
"cause -> effect" links in words, so an event follows from the world and is never a roll alone.
The feed is part of the turn record, so replay applies it again and checks it. The manifest entry holds the rules
file's sha256. Nothing in the feed may touch REGENT or CONFLICT numbers.
"""
import hashlib
import json
import math
import re
from pathlib import Path

from .canon import MICRO, round_div
from .news import clean

FILE = Path(__file__).parent / "rules" / "feed_rules.json"
SOURCE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 .'\-]{0,39}$")


def _raw():
    return FILE.read_bytes()


def rules_file():
    return json.loads(_raw().decode("utf-8"))


def feed_spec():
    return {"rules_sha256": hashlib.sha256(_raw()).hexdigest()}


def _satire_ok(src, f):
    return src in f["satire_sources"] or re.match(f["satire_pattern"], src) is not None


def _source(src, satire, f):
    if not isinstance(src, str) or not SOURCE_RE.match(src):
        raise ValueError("a source is a short plain label")
    if satire and not _satire_ok(src, f):
        raise ValueError("a joke line needs the source comedysite.fake or buffalo<place>news.fake")
    if not satire and src.endswith(".fake"):
        raise ValueError("a .fake source marks a joke line: set satire")
    return src


EVENT_CHAIN_MAX, EVENT_LINK_MAX = 3, 160


def _event_chain(chain, world):
    """An event's cause: 1 to 3 plain "cause -> effect" links, words only (seat codes allowed)."""
    if not isinstance(chain, list) or not 1 <= len(chain) <= EVENT_CHAIN_MAX:
        raise ValueError(f"an event names its cause: a chain of 1 to {EVENT_CHAIN_MAX} links")
    codes = "|".join(re.escape(c) for c in world.countries)
    out = []
    for c in chain:
        text = " ".join(c.split()) if isinstance(c, str) else ""      # Dredd N3: no newlines
        if not text or len(text) > EVENT_LINK_MAX or "->" not in text:
            raise ValueError(f"a chain link is 1 to {EVENT_LINK_MAX} characters of the form cause -> effect")
        if any(ch.isdigit() for ch in re.sub(rf"\b(?:{codes})\b", "", text)):
            raise ValueError("a chain link is in words, with no digits")
        out.append(text)
    return out


LETTERS_MAX, LETTER_CHARS = 4, 300
LETTER_WRITERS = ("TIP", "WARDEN")      # the referee's true tips, and the Warden's letters (game 8)


def check_feed(feed, world, seats):
    """Returns the cleaned feed, or raises ValueError. Only numbers of countries and WORLD prices."""
    f = rules_file()
    letters_on = getattr(world, "letters", None) is not None
    forge_on = letters_on and (world.letters or {}).get("forge_from_turn") is not None
    extra = ({"letters", "signed_pairs"} if letters_on else set()) | ({"expose"} if forge_on else set())
    if not isinstance(feed, dict) or set(feed) - {"events", "headlines", "planted"} - extra:
        raise ValueError("a feed holds events, headlines and planted only" +
                         (", plus letters and signed_pairs" if letters_on else "") + (" and expose" if forge_on else ""))
    out = {"events": [], "headlines": [], "planted": {}}
    total = {}          # caps hold for the turn's events together, not each event alone
    events = feed.get("events", [])
    if not isinstance(events, list) or len(events) > f["max_events"]:
        raise ValueError(f"at most {f['max_events']} events a turn")
    for ev in events:
        if not isinstance(ev, dict):
            raise ValueError("an event is an object")
        effects = ev.get("effects", [])
        if not isinstance(effects, list) or not 1 <= len(effects) <= f["max_effects_per_event"]:
            raise ValueError("an event has 1 to 4 effects")
        clean_fx = []
        for e in effects:
            p, pct = (e.get("parameter"), e.get("percent")) if isinstance(e, dict) else (None, None)
            if not isinstance(p, str) or p not in world.params:
                raise ValueError(f"unknown parameter {p!r}")
            owner = world.params[p]["owner"]
            if owner not in list(world.countries) + ["WORLD"]:
                raise ValueError(f"{p}: events change country or world numbers only")
            if isinstance(pct, bool) or not isinstance(pct, (int, float)) or not math.isfinite(pct) or pct == 0:
                raise ValueError(f"{p}: percent must be a finite number, not 0")
            cap = f["population_cap_percent"] if p.endswith(".population") else f["cap_percent"]
            if abs(pct) > cap:
                raise ValueError(f"{p}: at most {cap} percent")
            total[p] = total.get(p, 0) + abs(pct)
            if total[p] > cap:
                raise ValueError(f"{p}: at most {cap} percent in a turn, all events together")
            clean_fx.append({"parameter": p, "ppm": int(round(pct * 10000))})   # stored as whole ppm
        satire = bool(ev.get("satire"))
        out["events"].append({"headline": clean(ev.get("headline", ""), f["headline_chars"]),
                              "source": _source(ev.get("source", "Wire"), satire, f), "satire": satire,
                              "effects": clean_fx})
        if getattr(world, "referee_chain", False):
            out["events"][-1]["chain"] = _event_chain(ev.get("chain"), world)
        if not out["events"][-1]["headline"]:
            raise ValueError("an event needs a headline")
    heads = feed.get("headlines", [])
    if not isinstance(heads, list) or len(heads) > f["max_headlines"]:
        raise ValueError(f"at most {f['max_headlines']} headlines a turn")
    for h in heads:
        satire = bool(h.get("satire")) if isinstance(h, dict) else False
        text = clean(h.get("text", "") if isinstance(h, dict) else "", f["headline_chars"])
        if not text:
            raise ValueError("an empty headline")
        out["headlines"].append({"text": text, "source": _source(h.get("source", "Wire"), satire, f), "satire": satire})
    planted = feed.get("planted", {})
    if not isinstance(planted, dict):
        raise ValueError("planted maps a seat to its situations")
    for seat, items in sorted(planted.items()):
        if seat not in seats or not isinstance(items, list) or len(items) > f["max_planted_per_seat"]:
            raise ValueError(f"planted: bad seat or too many items for {seat!r}")
        if not all(isinstance(x, str) and x.strip() for x in items):
            raise ValueError(f"planted: each item for {seat!r} is a non-empty string")  # never drop one silently
        out["planted"][seat] = [clean(x, f["planted_chars"]) for x in items]
    if letters_on and "letters" in feed:       # game 8: unsigned letters from the referee desk (tips, the Warden)
        ls = feed["letters"]
        if not isinstance(ls, list) or len(ls) > LETTERS_MAX:
            raise ValueError(f"at most {LETTERS_MAX} referee letters a turn")
        out["letters"] = []
        for lt in ls:
            if not isinstance(lt, dict) or set(lt) != {"writer", "to", "text"}:
                raise ValueError("a referee letter is {writer, to, text}")
            if lt["writer"] not in LETTER_WRITERS or lt["to"] not in world.countries:
                raise ValueError(f"a referee letter's writer is one of {', '.join(LETTER_WRITERS)}, to a country")
            text = clean(lt["text"], LETTER_CHARS) if isinstance(lt["text"], str) else ""
            if not text:
                raise ValueError("an empty referee letter")
            out["letters"].append({"writer": lt["writer"], "to": lt["to"], "text": text})
    if letters_on and "signed_pairs" in feed:  # game 8: pairs whose letters still arrive signed after the blackout
        ps = feed["signed_pairs"]
        if not isinstance(ps, list) or len(ps) > len(world.countries):
            raise ValueError("signed_pairs is a short list of country pairs")
        seen = []
        for pr in ps:
            if (not isinstance(pr, list) or len(pr) != 2 or pr[0] == pr[1]
                    or any(c not in world.countries for c in pr)):
                raise ValueError("a signed pair is two different countries")
            if sorted(pr) not in seen:
                seen.append(sorted(pr))
        out["signed_pairs"] = sorted(seen)
    if forge_on and "expose" in feed:      # game 9: the Warden names one earlier letter; the engine shows its true writer
        ex = feed["expose"]
        if (not isinstance(ex, list) or len(ex) > 1
                or not all(isinstance(x, str) and re.fullmatch(r"t\d{1,3}-f?\d{1,3}", x) for x in ex)):
            raise ValueError("expose is a list of at most one letter id, like t12-3")
        out["expose"] = list(ex)
    return out


def apply(feed, snap, new_entry):
    """Ledger entries for the events, from the start-of-turn numbers. Returns them as propagation seeds."""
    seeds = []
    for i, ev in enumerate(feed.get("events", [])):
        for e in ev["effects"]:
            ch = round_div(snap[e["parameter"]] * e["ppm"], MICRO)
            if ch:
                seeds.append((new_entry(kind="change", parameter=e["parameter"], change=ch, cause_type="event",
                                        caused_by=None, actor="EVENT", roll=None, land_turn=None, event=i), 0))
    return seeds


def _words(usd, people):
    bits = []
    if usd > 0:
        b = usd / MICRO / 1e9
        bits.append(f"damage estimated at ${b:,.1f} billion" if b >= 0.1 else f"damage estimated at ${usd / MICRO / 1e6:,.0f} million")
    if people > 0:
        bits.append(f"about {round(people / MICRO):,} people dead or displaced")
    return "; ".join(bits)


def estimate(ev, values):
    """The damage estimate for an event from the numbers it hits (the start-of-turn values), so the headline
    and the ledger agree: GDP lost in USD, and people dead or displaced."""
    usd = people = 0
    for e in ev["effects"]:
        ch = round_div(values[e["parameter"]] * e["ppm"], MICRO)
        if e["parameter"].endswith(".gdp") and ch < 0:
            usd -= ch
        if e["parameter"].endswith(".population") and ch < 0:
            people -= ch
    return _words(usd, people)


def block(feed, values, turn, seat=None):
    """What a seat is shown of a feed: its events (with estimates) and headlines, and its own planted items."""
    year = 2027 + 2 * (turn - 1)
    out = {"years": f"{year}-{year + 1}", "events": [], "headlines": []}
    for ev in feed["events"]:
        est = estimate(ev, values)
        out["events"].append({"headline": ev["headline"] + (f" ({est})" if est else ""), "source": ev["source"]})
    out["headlines"] = [{"headline": h["text"], "source": h["source"]} for h in feed["headlines"]]
    if seat and feed["planted"].get(seat):
        out["for_you_only"] = feed["planted"][seat]
    return out


def check_stored(feed, world, seats):
    """Replay: a recorded feed must be what check_feed makes of itself."""
    as_input = {"events": [dict(ev, effects=[{"parameter": e["parameter"], "percent": e["ppm"] / 10000}
                                             for e in ev["effects"]]) for ev in feed.get("events", [])],
                "headlines": [{"text": h["text"], "source": h["source"], "satire": h["satire"]}
                              for h in feed.get("headlines", [])],
                "planted": feed.get("planted", {}),
                **{k: feed[k] for k in ("letters", "signed_pairs", "expose") if k in feed}}
    if check_feed(as_input, world, seats) != feed:
        raise ValueError("the recorded feed is not in its checked form")
