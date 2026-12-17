# World Bank snapshot: columns and sources

Fetched 2026-12-17 from the World Bank Indicators API (data last updated 2026-12-16).
One row per country (aggregates such as regions and income groups are left out), the most recent value
per indicator, and the year of that value in the matching `_year` column. Blank means the World Bank has
no value. Terms: https://data.worldbank.org/summary-terms-of-use. Data is CC BY 4.0 unless the series
says otherwise; check the producing organisation below before reusing a column on its own.

| Column | Indicator code | Indicator | Producing organisation | World Bank source |
|---|---|---|---|---|
| gdp_usd | NY.GDP.MKTP.CD | GDP (current US$) | Country official statistics, National Statistical Organizations and/or Central Banks; National Accounts data files, Organisation for Economic Co-operation and Development (OECD); Staff estimates, World Bank (WB) | World Development Indicators |
| population | SP.POP.TOTL | Population, total | World Population Prospects, United Nations (UN), uri: https://population.un.org/wpp/, publisher: UN Population Division; Statistical databases and publications from national statistical offices, National Statistical Offices (NSOs), uri: https://unstats.un.org/home/nso_sites/, publisher: National Statistical Offices; Eurostat: Demographic Statistics, Eurostat (ESTAT), uri: https://ec.europa.eu/eurostat/data/database?node_code=earn_ses_monthly, publisher: Eurostat; Population and Vital Statistics Report (various years), United Nations (UN), uri: https://unstats.un.org, publisher: UN Statistics Division | World Development Indicators |
| agriculture_pct_gdp | NV.AGR.TOTL.ZS | Agriculture, forestry, and fishing, value added (% of GDP) | Country official statistics, National Statistical Organizations and/or Central Banks; National Accounts data files, Organisation for Economic Co-operation and Development (OECD); Staff estimates, World Bank (WB) | World Development Indicators |
| industry_pct_gdp | NV.IND.TOTL.ZS | Industry (including construction), value added (% of GDP) | Country official statistics, National Statistical Offices (NSOs); National Accounts data files, Central Banks; Staff estimates, World Bank (WB) | World Development Indicators |
| manufacturing_pct_gdp | NV.IND.MANF.ZS | Manufacturing, value added (% of GDP) | Country official statistics, National Statistical Offices (NSOs); National Accounts data files, Central Banks; Staff estimates, World Bank (WB) | World Development Indicators |
| services_pct_gdp | NV.SRV.TOTL.ZS | Services, value added (% of GDP) | Country official statistics, National Statistical Offices (NSOs); National Accounts data files, Central Banks; Staff estimates, World Bank (WB) | World Development Indicators |
| health_pct_gdp | SH.XPD.CHEX.GD.ZS | Current health expenditure (% of GDP) | Global Health Expenditure Database, updated December 12th, 2025, World Health Organization (WHO), uri: https://apps.who.int/nha/database | World Development Indicators |
| education_pct_gdp | SE.XPD.TOTL.GD.ZS | Government expenditure on education, total (% of GDP) | Data API, UN Educational, Scientific and Cultural Organization (UNESCO), uri: https://databrowser.uis.unesco.org/resources, note: The data are obtained through the UIS API. Detailed documentation is available at: https://api.uis.unesco.org/api/public/documentation/, publisher: UNESCO Institute for Statistics (UIS), date accessed: 2026-11-19, date published: 2026-11 | World Development Indicators |
| exports_pct_gdp | NE.EXP.GNFS.ZS | Exports of goods and services (% of GDP) | Country official statistics, National Statistical Offices (NSOs); National Accounts data files, Central Banks; Staff estimates, World Bank (WB) | World Development Indicators |
| fuel_exports_pct_merch_exports | TX.VAL.FUEL.ZS.UN | Fuel exports (% of merchandise exports) | Staff estimates, World Bank (WB); Comtrade database, United Nations (UN), publisher: UN Statistics Division; World Integrated Trade Solution system (WITS), World Bank (WB) | World Development Indicators |
| food_imports_pct_merch_imports | TM.VAL.FOOD.ZS.UN | Food imports (% of merchandise imports) | Comtrade database, United Nations (UN), publisher: UN Statistics Division; World Integrated Trade Solution system (WITS); Staff estimates, World Bank (WB) | World Development Indicators |

Left out of the public file until their reuse terms are checked: military_pct_gdp (SIPRI) and
energy_imports_pct_energy_use (IEA). `python data/worldbank/fetch.py --all` fetches them for your own use.
