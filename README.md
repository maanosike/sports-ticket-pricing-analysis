# 🏀 Sports Ticket Pricing Analysis

**Are we pricing arena seats right, and how much revenue are we leaving on the table?**

An end-to-end pricing analysis for a basketball club playing in a 14,500-seat Berlin arena:
**SQL** for data modelling and KPIs, **Pandas/Python** for analysis and a causal price-elasticity model,
and **Tableau Public** for the stakeholder dashboard.

🔗 **Live dashboard:** [View the interactive dashboard on Tableau Public](https://public.tableau.com/app/profile/marvellous.anosike/viz/SportsTicketPricingAnalysisBerlinHawks2024-26/Story)

---

## Results at a glance

| | |
|---|---|
| 💶 **+€217k per season** | Simulated extra single-ticket revenue (+1.7%) from re-pricing by section × opponent tier |
| 🎟️ **+12,500 more fans** | The same plan *also* fills more seats, by cutting prices where fans are price-sensitive |
| 🔁 **€658k to resellers** | Estimated value captured on the secondary market for sold-out sections over two seasons |
| 📐 **Elasticity −0.6 to −1.9** | Courtside is price-insensitive; upper tier and standing are highly price-sensitive |

![Elasticity by section](images/03_elasticity.png)

## The business problem
The club prices every seat with a simple rule: base price × opponent tier. Some games sell out weeks ahead while
resellers charge 30%+ over face value; other games leave a quarter of the upper tier empty. In 2025-26 the club
ran a **randomised price test** (prices moved −15% … +15% per game × section) to learn how fans react to price.

## Approach
1. **Data model (SQL):** star schema in SQLite: `events`, `opponents`, `sections`, `season_tickets`,
   `event_section_pricing`, `ticket_orders` (~250k orders, 580k tickets), `resale_snapshot`.
   A reusable view `v_event_section_performance` joins everything to one row per game × section.
   Data-quality checks (no oversold sections, prices match list prices, capacity integrity) run on every build.
2. **KPIs & exploration (SQL):** 7 queries in `sql/analysis/` using CTEs, window functions
   (running totals, `RANK()`, share of total) and conditional aggregation.
3. **Demand drivers (Pandas):** sell-through by opponent tier, weekday and booking window.
4. **Price elasticity (Python):** log-log demand model with game fixed effects, estimated as a **Tobit
   (censored) regression**. Sold-out sections only show capacity, not true demand; plain OLS ignores this and
   underestimates price sensitivity (orange × vs blue ● in the chart above).
5. **Pricing simulation:** rebuild unconstrained demand per game × section, then search for the
   revenue-maximising price per section × tier, **limited to the ±15% range that was actually tested**.
6. **Tableau Public:** five clean extracts in `tableau/` plus a step-by-step [build guide](tableau/TABLEAU_GUIDE.md).

## Key findings
**1. Demand is predictable.** Opponent quality and weekday drive sell-through: marquee weekend games sell out, while midweek games against weaker opponents leave seats empty.

![Demand drivers](images/01_demand_drivers.png)

**2. Marquee games sell early.** 73% of Tier-A tickets are gone two weeks before tip-off vs 41% for Tier C, so price increases must happen early to capture demand.

![Booking curve](images/02_booking_curve.png)

**3. Price by sensitivity, not by habit.**

| Section | Recommendation | Why |
|---|---|---|
| Courtside, Lower Bowl Center | **+15%** for all tiers | Inelastic (elasticity between 0 and −1); frequent sell-outs with resale above face value |
| Lower Bowl Corner | +2.5% (Tier A) to −7.5% (Tier C) | Close to revenue-neutral |
| Upper Tier, Fan Zone | **−2.5% to −7.5%** | Elastic (elasticity ≈ −1.8): lower prices fill seats *and* raise revenue |

![Uplift by section](images/04_uplift_by_section.png)

**4. Operational trigger.** Compare each game's sales pace against its tier's booking curve at day −21:
ahead of curve → step price up; behind → targeted discount.

## Limitations & next steps
- Data is **synthetic** (real ticketing data is proprietary), generated from documented industry patterns, with a hidden
  "true" elasticity per section. The Tobit model recovers it closely, which validates the method.
- Constant-elasticity demand; no substitution between sections; secondary spend (food, merch) from extra fans not
  modelled, so the upside for price cuts is conservative.
- Season-ticket-holder perception limits large increases. **Next step:** A/B test the recommended prices before rollout.

## Repository structure
```
├── data/raw/                 CSV source tables (generated)
├── data/ticketing.db         SQLite database
├── sql/01_schema.sql         schema, constraints, indexes, analytical view
├── sql/analysis/             7 business-question queries
├── src/generate_data.py      synthetic data generator (documented assumptions)
├── src/build_database.py     loads CSVs + data-quality checks
├── src/run_sql_analysis.py   runs all queries → outputs/sql_results/
├── src/build_notebook.py     builds the analysis notebook
├── notebooks/ticket_pricing_analysis.ipynb   main analysis (executed, with outputs)
├── tableau/                  Tableau-ready extracts + build guide
└── images/                   charts used in this README
```

## Reproduce
```bash
pip install -r requirements.txt
./run_all.sh
```

**Tools:** SQL (SQLite) · Python (Pandas, NumPy, SciPy, Matplotlib) · Jupyter · Tableau Public

---
*Author: Marvellous Anosike · BSc Data Science & Digital Business · https://www.linkedin.com/in/marvellous-anosike/ · [Tableau Public](https://public.tableau.com/app/profile/marvellous.anosike/vizzes)*
