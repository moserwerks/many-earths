# Sector rules (built Dec 17; numbers are draft starting points)

All numbers are draft starting points to tune in play. The toy countries get sector values from the seed;
later the Seed World takes them from the World Bank snapshot in `data/worldbank/`.

## New parameters, one set per country

| Parameter | Meaning | Range | Visible to others | Toy start (from seed) | Later real-data source |
|---|---|---|---|---|---|
| `industry` | Industrial output index | 0 to 100 | public | 20 to 80 | industry and manufacturing share of GDP |
| `agriculture` | Food production index | 0 to 100 | public | 20 to 80 | agriculture share of GDP, food imports |
| `energy` | Energy supply index | 0 to 100 | public | 20 to 80 | fuel exports |
| `health` | Health system index | 0 to 100 | public | 20 to 80 | health spending % of GDP |
| `education` | Education index | 0 to 100 | public | 20 to 80 | education spending % of GDP |
| `defence` | Existing `military_spending` | as now | private | as now | military spending (when its terms are checked) |

## "Fund programme" by sector (1 economic point each; amount 1 to 10 scales the effect)

| Sector | Direct effect on the funder | Ratio at amount 5 |
|---|---|---|
| defence | `military_spending` up | +1.5% |
| industry | `industry` up | +3 points |
| food | `agriculture` up | +3 points |
| energy | `energy` up | +3 points |
| health | `health` up | +3 points |
| education | `education` up | +3 points |

Funding any sector also costs a little GDP now (-0.2%), so spending is a real choice, not free growth.

## New links in the causal graph (strength is the share of the source change that passes on)

| From | To | Scope | Strength | Delay (turns) | Why |
|---|---|---|---|---|---|
| `industry` | `gdp` | same | +0.30 | 1 | factories produce goods |
| `energy` | `gdp` | same | +0.20 | 1 | cheap, reliable power |
| `energy` | `industry` | same | +0.15 | 1 | industry needs power |
| `agriculture` | `unrest` | same | -0.20 | 0 | fed people are calmer |
| `agriculture` | `food_price` | world | -0.02 | 0 | more supply, lower price |
| `health` | `population` | same | +0.05 | 2 | healthier people live longer |
| `health` | `unrest` | same | -0.10 | 1 | |
| `education` | `workforce` | same | +0.10 | 3 | the mechanics doc says 5 turns; 3 fits a short game |
| `workforce` | `gdp` | same | +0.15 | 0 | |

The existing links stay: oil export volume to oil price, oil price to food price, food price to unrest,
unrest to GDP (one turn later), GDP to military spending.

## Questions for Todd

1. Is "other" a sector, or does industry cover it? I used industry.
2. Should energy also move the world oil price? I left it out so only the one oil exporter does.
3. Do sector indices decay each turn if not funded (so spending must continue)? I left drift off.

Built as written, with Todd's go: other = industry only for now, energy does not move the world oil price, no decay. The amount (1 to 10) scales a fund_programme effect; 5 is the base.
