"""Fetch the World Bank sector snapshot: one latest value per country for 13 indicators.

    python data/worldbank/fetch.py          # the public file: leaves out the two columns whose terms are unchecked
    python data/worldbank/fetch.py --all    # all 13 columns, for your own use only (do not publish the file)

Writes worldbank_snapshot.csv (values and the year of each value) and INDICATORS.md (what each column is,
who produced it, and the date fetched). Standard library only. World Bank Open Data terms:
https://data.worldbank.org/summary-terms-of-use (CC BY 4.0 unless a series says otherwise).
"""
import csv
import datetime
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
API = "https://api.worldbank.org/v2"
# SIPRI (military) and IEA (energy) have their own reuse terms, not yet checked. The public file leaves them out.
UNCHECKED_TERMS = {"military_pct_gdp", "energy_imports_pct_energy_use"}
INDICATORS = [
    ("gdp_usd", "NY.GDP.MKTP.CD"), ("population", "SP.POP.TOTL"),
    ("agriculture_pct_gdp", "NV.AGR.TOTL.ZS"), ("industry_pct_gdp", "NV.IND.TOTL.ZS"),
    ("manufacturing_pct_gdp", "NV.IND.MANF.ZS"), ("services_pct_gdp", "NV.SRV.TOTL.ZS"),
    ("military_pct_gdp", "MS.MIL.XPND.GD.ZS"), ("health_pct_gdp", "SH.XPD.CHEX.GD.ZS"),
    ("education_pct_gdp", "SE.XPD.TOTL.GD.ZS"), ("exports_pct_gdp", "NE.EXP.GNFS.ZS"),
    ("fuel_exports_pct_merch_exports", "TX.VAL.FUEL.ZS.UN"), ("food_imports_pct_merch_imports", "TM.VAL.FOOD.ZS.UN"),
    ("energy_imports_pct_energy_use", "EG.IMP.CONS.ZS"),
]


def get(path):
    req = urllib.request.Request(f"{API}/{path}", headers={"User-Agent": "many-earths-data-script"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main():
    everything = "--all" in sys.argv
    wanted = [(c, code) for c, code in INDICATORS if everything or c not in UNCHECKED_TERMS]
    countries = {}
    for c in get("country?format=json&per_page=400")[1]:
        if c["region"]["id"] != "NA":                      # NA = aggregate (regions, income groups)
            countries[c["iso2Code"]] = c["name"]
    iso2_to_3 = {}
    data, meta = {}, []
    for col, code in wanted:
        info = get(f"indicator/{code}?format=json")[1][0]
        meta.append((col, code, info["name"], info.get("sourceOrganization", "").strip(), info["source"]["value"]))
        res = get(f"country/all/indicator/{code}?format=json&mrnev=1&per_page=400")
        updated = res[0]["lastupdated"]
        for row in res[1]:
            if row["country"]["id"] in countries and row["value"] is not None:
                iso2_to_3[row["country"]["id"]] = row["countryiso3code"]
                data.setdefault(row["country"]["id"], {})[col] = (row["value"], row["date"])
    with (HERE / "worldbank_snapshot.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["iso3", "country"] + [c for c, _ in wanted] + [f"{c}_year" for c, _ in wanted])
        for iso2 in sorted(data, key=lambda k: iso2_to_3.get(k, k)):
            d = data[iso2]
            w.writerow([iso2_to_3.get(iso2, ""), countries[iso2]]
                       + [d[c][0] if c in d else "" for c, _ in wanted]
                       + [d[c][1] if c in d else "" for c, _ in wanted])
    lines = ["# World Bank snapshot: columns and sources", "",
             f"Fetched {datetime.date.today().isoformat()} from the World Bank Indicators API (data last updated {updated}).",
             "One row per country (aggregates such as regions and income groups are left out), the most recent value",
             "per indicator, and the year of that value in the matching `_year` column. Blank means the World Bank has",
             "no value. Terms: https://data.worldbank.org/summary-terms-of-use. Data is CC BY 4.0 unless the series",
             "says otherwise; check the producing organisation below before reusing a column on its own.", "",
             "| Column | Indicator code | Indicator | Producing organisation | World Bank source |", "|---|---|---|---|---|"]
    clean = lambda t: " ".join(t.split()).replace("|", "/")
    lines += [f"| {c} | {code} | {n} | {clean(o) or 'not stated'} | {s} |" for c, code, n, o, s in meta]
    if not everything:
        lines += ["", "Left out of the public file until their reuse terms are checked: military_pct_gdp (SIPRI) and",
                  "energy_imports_pct_energy_use (IEA). `python data/worldbank/fetch.py --all` fetches them for your own use."]
    (HERE / "INDICATORS.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(len(data), "countries")


if __name__ == "__main__":
    main()
