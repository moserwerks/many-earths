"""World state: parameters, bounds and a seeded Toy World generator."""
from .canon import MICRO
from .seeds import uniform

WORLD = "WORLD"
SECTORS = ("industry", "agriculture", "energy", "health", "education")


def split_id(param: str):
    owner, _, pid = param.partition(".")
    return owner, pid


class World:
    def __init__(self, params, countries):
        self.params = params          # full id -> {owner, id, group, unit, min, max, visibility, source}
        self.values = {k: p["baseline"] for k, p in params.items()}
        self.countries = list(countries)

    def clone_values(self):
        return dict(self.values)

    def apply(self, param: str, change: int) -> int:
        """Apply a change inside the parameter's bounds. Returns the change actually made."""
        p = self.params[param]
        cur = self.values[param]
        new = min(p["max"], max(p["min"], cur + change))
        self.values[param] = new
        return new - cur


def country_codes(n: int):
    width = max(2, len(str(n)))
    return [f"X{i:0{width}d}" for i in range(1, n + 1)]


def build_toy_world(n_countries: int, world_seed: bytes) -> World:
    """Made-up countries. Every number comes from the seed, so the world rebuilds anywhere."""
    if not 3 <= n_countries <= 193:
        raise ValueError("countries must be from 3 to 193")
    params = {}

    def add(owner, pid, group, unit, baseline, lo, hi, vis):
        params[f"{owner}.{pid}"] = {
            "owner": owner, "id": pid, "group": group, "unit": unit,
            "baseline": baseline, "min": lo, "max": hi, "visibility": vis,
            "source": "generated",
        }

    codes = country_codes(n_countries)
    for idx, c in enumerate(codes):
        u = lambda label, n: uniform(world_seed, f"{c}|{label}", n)
        gdp = (1 + u("gdp-m", 9)) * 10 ** (10 + u("gdp-e", 4))
        workforce = (1 + u("wf-m", 9)) * 10 ** (6 + u("wf-e", 3))
        add(c, "gdp", "economy", "USD", gdp * MICRO, 0, gdp * 100 * MICRO, "public")
        add(c, "population", "people", "persons", workforce * 2 * MICRO, 0, workforce * 20 * MICRO, "public")
        add(c, "workforce", "people", "persons", workforce * MICRO, 0, workforce * 20 * MICRO, "private")
        mil = gdp // 100 * (1 + u("mil", 3))
        add(c, "military_spending", "security", "USD", mil * MICRO, 0, mil * 100 * MICRO, "private")
        add(c, "partners", "governance", "count", (3 + u("partners", 40)) * MICRO, 0, 200 * MICRO, "public")
        add(c, "unrest", "governance", "index", (10 + u("unrest", 40)) * MICRO, 0, 100 * MICRO, "private")
        for sector in SECTORS:     # sector indices, 0 to 100, public (Dec 17 sector rules)
            add(c, sector, "sectors", "index", (20 + u(sector, 61)) * MICRO, 0, 100 * MICRO, "public")
        if idx == 0:
            add(c, "oil_export_volume", "energy", "million barrels per year", 900 * MICRO, 0, 5000 * MICRO, "public")
    add(WORLD, "oil_price", "energy", "USD per barrel", 80 * MICRO, 10 * MICRO, 400 * MICRO, "public")
    add(WORLD, "food_price", "food", "index", 100 * MICRO, 20 * MICRO, 500 * MICRO, "public")
    return World(params, codes)


# ---- Real-country numbers (test branch) ----
# Each made-up country gets the World Bank figures of one real country, picked at random from the seed.
# The game keeps the made-up name; the real name is in the manifest and shown only when the game is over.
# Data: World Bank World Development Indicators, CC BY 4.0 (data/worldbank/INDICATORS.md).
import csv as _csv
import hashlib as _hashlib
from pathlib import Path as _Path

WORLDBANK_FILE = _Path(__file__).with_name("data") / "worldbank_snapshot.csv"
# sector index <- World Bank column; the index is the country's rank among all countries with a figure
SECTOR_SOURCE = {"industry": "industry_pct_gdp", "agriculture": "agriculture_pct_gdp",
                 "energy": "fuel_exports_pct_merch_exports", "health": "health_pct_gdp",
                 "education": "education_pct_gdp"}
GENERATED_STATS = ("military_spending", "unrest")


def worldbank_table():
    raw = WORLDBANK_FILE.read_bytes()
    rows = [r for r in _csv.DictReader(raw.decode("utf-8").splitlines())
            if r["gdp_usd"] and r["population"]]
    return rows, _hashlib.sha256(raw).hexdigest()


def pick_real(n_countries: int, world_seed: bytes, rows):
    """Seeded draw without repeats: made-up code -> ISO3 of a real country."""
    pool = sorted(r["iso3"] for r in rows)
    out = {}
    for c in country_codes(n_countries):
        out[c] = pool.pop(uniform(world_seed, f"real|{c}", len(pool)))
    return out


def _rank_index(rows, col, value):
    """20 to 80: where this value sits among every country that has the figure."""
    vals = sorted(float(r[col]) for r in rows if r[col])
    below = sum(1 for v in vals if v < value)
    return 20 + (60 * below) // max(1, len(vals) - 1)


def build_worldbank_world(n_countries: int, world_seed: bytes) -> World:
    if not 3 <= n_countries <= 193:
        raise ValueError("countries must be from 3 to 193")
    rows, _ = worldbank_table()
    by_iso = {r["iso3"]: r for r in rows}
    real = pick_real(n_countries, world_seed, rows)
    params = {}

    def add(owner, pid, group, unit, baseline, lo, hi, vis, source):
        params[f"{owner}.{pid}"] = {
            "owner": owner, "id": pid, "group": group, "unit": unit,
            "baseline": baseline, "min": lo, "max": hi, "visibility": vis, "source": source,
        }

    codes = country_codes(n_countries)
    for c in codes:
        r = by_iso[real[c]]
        u = lambda label, n: uniform(world_seed, f"{c}|{label}", n)
        gdp = int(float(r["gdp_usd"]))
        pop = int(float(r["population"]))
        wf = pop // 2
        add(c, "gdp", "economy", "USD", gdp * MICRO, 0, gdp * 100 * MICRO, "public", "worldbank")
        add(c, "population", "people", "persons", pop * MICRO, 0, pop * 10 * MICRO, "public", "worldbank")
        add(c, "workforce", "people", "persons", wf * MICRO, 0, pop * 10 * MICRO, "private", "derived")
        mil = gdp // 100 * (1 + u("mil", 3))
        add(c, "military_spending", "security", "USD", mil * MICRO, 0, mil * 100 * MICRO, "private", "generated")
        exp = float(r["exports_pct_gdp"]) if r["exports_pct_gdp"] else None
        partners = 3 + min(40, round(exp / 2.5)) if exp is not None else 3 + u("partners", 40)
        add(c, "partners", "governance", "count", partners * MICRO, 0, 200 * MICRO, "public",
            "derived" if exp is not None else "generated")
        add(c, "unrest", "governance", "index", (10 + u("unrest", 40)) * MICRO, 0, 100 * MICRO, "private", "generated")
        for sector in SECTORS:
            col = SECTOR_SOURCE[sector]
            if r[col]:
                add(c, sector, "sectors", "index", _rank_index(rows, col, float(r[col])) * MICRO, 0, 100 * MICRO,
                    "public", "derived")
            else:
                add(c, sector, "sectors", "index", (20 + u(sector, 61)) * MICRO, 0, 100 * MICRO, "public", "generated")
        fuel = float(r["fuel_exports_pct_merch_exports"]) if r["fuel_exports_pct_merch_exports"] else 0.0
        if fuel >= 10 and exp is not None:
            # fuel export value / $80 a barrel, in million barrels a year (a rough stand-in for oil volume)
            vol = max(1, int(gdp * exp / 100 * fuel / 100 / 80 / 1e6))
            add(c, "oil_export_volume", "energy", "million barrels per year", vol * MICRO, 0,
                max(5000, vol * 5) * MICRO, "public", "derived")
    add(WORLD, "oil_price", "energy", "USD per barrel", 80 * MICRO, 10 * MICRO, 400 * MICRO, "public", "generated")
    add(WORLD, "food_price", "food", "index", 100 * MICRO, 20 * MICRO, 500 * MICRO, "public", "generated")
    w = World(params, codes)
    w.real = real
    return w


WORLD_KINDS = ("toy", "worldbank")


def build_world(spec: dict) -> World:
    """Build the world a manifest names: {"name": "toy" | "worldbank", "countries": n, "seed_hex": ...}."""
    seed = bytes.fromhex(spec["seed_hex"])
    if spec["name"] == "worldbank":
        return build_worldbank_world(spec["countries"], seed)
    if spec["name"] == "toy":
        return build_toy_world(spec["countries"], seed)
    raise ValueError(f"unknown world {spec['name']}")


REF_COLUMNS = ("agriculture_pct_gdp", "industry_pct_gdp", "manufacturing_pct_gdp", "services_pct_gdp",
               "health_pct_gdp", "education_pct_gdp", "exports_pct_gdp", "fuel_exports_pct_merch_exports",
               "food_imports_pct_merch_imports")


def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)


def worldbank_reference(iso=None):
    """Summary of the whole snapshot (every country and territory in it), and, given an ISO3 code, that
    country's own figures beside each median. The real name is never included."""
    rows, sha = worldbank_table()
    years = lambda col: sorted({int(r[col + "_year"]) for r in rows if r[col] and r.get(col + "_year")})
    span = lambda col: (lambda y: f"{y[0]}" if y and y[0] == y[-1] else (f"{y[0]} to {y[-1]}" if y else ""))(years(col))
    per_person = [float(r["gdp_usd"]) / float(r["population"]) for r in rows]
    out = {"source": "World Bank World Development Indicators (CC BY 4.0)", "snapshot_sha256": sha,
           "countries": len(rows),
           "population": sum(float(r["population"]) for r in rows), "population_years": span("population"),
           "gdp_usd": sum(float(r["gdp_usd"]) for r in rows), "gdp_years": span("gdp_usd"),
           "median_gdp_per_person": _median(per_person),
           "medians": {c: {"median": _median([float(r[c]) for r in rows if r[c]]), "years": span(c)}
                       for c in REF_COLUMNS}}
    if iso:
        r = next(x for x in rows if x["iso3"] == iso)
        you = {"gdp_per_person": float(r["gdp_usd"]) / float(r["population"])}
        for c in REF_COLUMNS:
            you[c] = float(r[c]) if r[c] else None
        out["you"] = you
    return out
