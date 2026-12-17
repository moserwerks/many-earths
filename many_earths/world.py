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
