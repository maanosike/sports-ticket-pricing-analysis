# Tableau Public build guide (≈2–3 hours)

Goal: one dashboard, **"Ticket Pricing Command Center"**, plus a 3-page story. Publish to Tableau Public and link it in the README and on your CV.

## 0. Setup
1. Install **Tableau Public** (free desktop app): public.tableau.com → *Create* → download.
2. *Connect → Text file* → `event_section_performance.csv`.
3. Add the other CSVs as **separate data sources** (Data → New Data Source). They're already aggregated, so no joins needed.

## 1. Calculated fields (data source: event_section_performance)
| Name | Formula |
|---|---|
| `Sell-Through %` | `SUM([Single Tickets Sold]) / SUM([Single Ticket Inventory])` |
| `Occupancy %` | `(SUM([Single Tickets Sold]) + SUM([Season Ticket Seats])) / SUM([Capacity])` |
| `Ticket Revenue` | `SUM([Single Ticket Revenue]) + SUM([Season Ticket Revenue Alloc])` |
| `Sold-Out Rate` | `AVG([Is Sold Out])` |
| `Day Group` | `IF [Day Of Week] = "Friday" OR [Day Of Week] = "Saturday" THEN "Fri/Sat" ELSEIF [Day Of Week] = "Sunday" THEN "Sunday" ELSE "Mon–Thu" END` |
| `Underpriced Flag` | `IF [Is Sold Out] = 1 AND [Resale Premium] > 0.15 THEN "Underpriced" ELSE "OK" END` |

Format `%` fields as Percentage (0 decimals), revenue as Currency (€, display units K/M).

## 2. Sheets
1. **KPI tiles** — four text sheets: `Ticket Revenue`, `Occupancy %`, `Sell-Through %`, `Sold-Out Rate`. Put `Season` on Filters.
2. **Demand heatmap** — Rows: `Opponent Tier`; Columns: `Day Group`; Color + Label: `Sell-Through %`. Sequential single-hue blue palette.
3. **Game timeline** — Columns: `Event Date` (exact date, continuous); Rows: `Sell-Through %`; Color: `Opponent Tier`; Tooltip: opponent, competition, revenue.
4. **Underpricing table** — Rows: `Event Date`, `Opponent Name`, `Section Name`; Filter `Underpriced Flag = Underpriced`; Measures: `List Price`, `Avg Resale Price`, `Resale Premium`. Sort by premium desc.
5. **Booking curve** (source: `booking_curve.csv`) — Columns: `Days Before Event` (continuous, axis reversed: Edit Axis → Reversed); Rows: `Cumulative Share Sold`; Color: `Opponent Tier`. Add a reference line at 14.
6. **Elasticity** (source: `elasticity_by_section.csv`) — Rows: `Section Name`; Columns: `Elasticity Tobit` (circle mark). Add `Ci Low`/`Ci High` as a Gantt/band, and a constant reference line at −1 labelled "Unit elastic".
7. **Price simulator** (source: `price_simulation_curves.csv`) — Columns: `K` (continuous); Rows: `Sim Revenue`; Filters: `Section Name`, `Opponent Tier` (single-value dropdowns, show filter). This lets viewers see each section's revenue curve and its peak.
8. **Recommendations** (source: `pricing_recommendations.csv`) — table of `Section Name`, `Opponent Tier`, `Current Price`, `Recommended Price`, `Revenue Uplift Eur`; bar on uplift.

## 3. Dashboard layout (1200 × 900)
```
| Title + one-line takeaway ........................................ |
| KPI | KPI | KPI | KPI |                        [Season filter]     |
| Demand heatmap        | Game timeline                              |
| Booking curve         | Underpricing table                         |
```
Second dashboard **"Pricing Recommendations"**: Elasticity | Price simulator on top, Recommendations table below.
Use filter actions: clicking a tier on the heatmap filters the timeline and underpricing table.

## 4. Story (Story → New Story)
1. *Demand is predictable* — heatmap + timeline.
2. *We leave money on the table* — underpricing table (≈€658k captured by resellers over two seasons).
3. *Price by sensitivity, not by habit* — elasticity + recommendations (+€217k/season and +12.5k more fans).

## 5. Publish
File → Save to Tableau Public. In the workbook settings, allow downloads. Copy the URL into the README "Live dashboard" line.

Style tips: one font, max 3 tier colours used consistently (A blue, B orange, C green), titles that state the insight ("Weekend + marquee games sell out") rather than describe the chart ("Sell-through by tier").
