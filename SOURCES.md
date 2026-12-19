# Sources

Every data source and every idea we build on, with its licence. Check a dataset's own licence
again before you commit any file taken from it.

| Source | Used for | Licence (checked 2026-12-17) | Status |
|---|---|---|---|
| Covalence, "I Gave a Rogue AI Its Own Earth to End War and Hunger" (YouTube, Dec 2026) | The core game | Not a data source. Credit only. | Credited in NOTICE |
| World Bank Open Data | Country indicators for the Seed World | CC BY 4.0. Some datasets come from third parties and may not be redistributed: check each one | `data/worldbank/` holds a fetch script and an 11-column snapshot (size, industry mix, health and education spending, exports, fuel exports, food imports). SIPRI (military) and IEA (energy imports) columns are left out of the public file until their terms are checked. The fuel and food import columns are built from UN Comtrade trade data and rely on the World Bank's CC BY label; confirm before heavy reuse. Credit: World Bank, World Development Indicators |
| Our World in Data | Country indicators for the Seed World | CC BY for data it produces. Third-party sources keep their own licence. Its Grapher code needs written permission | Not used yet |
| Concordia (Google DeepMind) | Reference only | Apache-2.0 | Not a dependency |
| pyworld3 (World3 in Python) | Reference for causal graph shape only | CeCILL 2.1 (copyleft). Do not copy its code here | Not a dependency |
| AI Diplomacy (Good Start Labs) | Reference only | Not confirmed | Not a dependency |
| System Reference Document 3.5 (Wizards of the Coast) | Game rules for the fantasy pack (`packs/fantasy/`) | Open Game License 1.0a, not this repository's licence. Product Identity (listed in the license notice) is not used | The pack carries the license and its Section 15 notice in `packs/fantasy/LICENSE-OGL.txt`. The SRD text itself is not in the repository: the referee cites it by page and heading |

Toy World is made up. It uses no outside data.
