"""Builds notebooks/ticket_pricing_analysis.ipynb from the cells below.
(Kept as a script so the notebook is reproducible and diff-friendly.)

Run:  python src/build_notebook.py
then: jupyter nbconvert --to notebook --execute --inplace notebooks/ticket_pricing_analysis.ipynb
"""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
nb = nbf.v4.new_notebook()
C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Sports Ticket Pricing Analysis — Berlin Hawks (fictional club)

**Business question:** *Are we pricing our arena seats right — and if not, how much revenue are we leaving on the table?*

**Data:** 68 home games across two seasons (2024-25, 2025-26), 6 seating sections, 14,500 seats,
~250k ticket orders, secondary-market (resale) snapshots. The data is synthetic but built on real
industry patterns (see `src/generate_data.py`). In 2025-26 the club ran a **randomised price test**
(±15% per game × section), which is what lets us measure price sensitivity causally.

**Workflow:** SQL (SQLite) for extraction and KPIs → Pandas for analysis → a censored regression
(Tobit) for price elasticity → revenue simulation for pricing recommendations → CSV extracts for Tableau Public.
""")

code("""
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.optimize import minimize
from scipy.stats import norm

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
con = sqlite3.connect(ROOT / "data" / "ticketing.db")
IMG = ROOT / "images"; IMG.mkdir(exist_ok=True)

# chart styling: one consistent, quiet look
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TIER_COLORS = {"A": BLUE, "B": ORANGE, "C": AQUA}
plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 160, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "axes.titlecolor": INK,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "font.size": 10, "legend.frameon": False,
})
pd.set_option("display.float_format", "{:,.2f}".format)
""")

md("## 1. Pull the analytical view with SQL")
code("""
df = pd.read_sql(\"\"\"
    SELECT *
    FROM v_event_section_performance
\"\"\", con, parse_dates=["event_date"])
print(df.shape)
df.head()
""")

md("### Season KPIs (query: `sql/analysis/01_season_kpis.sql`)")
code("""
kpis = pd.read_sql((ROOT / "sql/analysis/01_season_kpis.sql").read_text(), con)
kpis
""")

md("""
## 2. What drives demand?
Sell-through = single tickets sold ÷ single-ticket inventory (seats left after season tickets).
Using 2024-25 only, because prices that season were not experimentally varied.
""")
code("""
s1 = df[df.season == "2024-25"].copy()
s1["day_group"] = np.select(
    [s1.day_of_week.isin(["Friday", "Saturday"]), s1.day_of_week.eq("Sunday")],
    ["Fri/Sat", "Sunday"], "Mon–Thu")

drivers = (s1.groupby(["opponent_tier", "day_group"])
             .agg(games=("event_id", "nunique"),
                  sell_through=("single_sell_through", "mean"),
                  sold_out_rate=("is_sold_out", "mean"))
             .round(3))
drivers
""")

code("""
order = ["Mon–Thu", "Sunday", "Fri/Sat"]
pivot = drivers["sell_through"].unstack()[order]
fig, ax = plt.subplots(figsize=(7, 3.6))
x = np.arange(len(order)); w = 0.26
for i, tier in enumerate(["A", "B", "C"]):
    vals = pivot.loc[tier].values
    ax.bar(x + (i - 1) * w, vals, width=w - 0.02, color=TIER_COLORS[tier], label=f"Tier {tier}")
ax.set_xticks(x, order); ax.set_ylim(0.5, 1.0)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
ax.set_title("Weekend games and marquee opponents sell out the arena")
ax.set_ylabel("Avg single-ticket sell-through")
ax.legend(title="Opponent tier", ncols=3, loc="upper left")
fig.savefig(IMG / "01_demand_drivers.png"); plt.show()
""")

md("## 3. Booking curve — when do fans buy? (query: `04_booking_curve.sql`)")
code("""
curve = pd.read_sql((ROOT / "sql/analysis/04_booking_curve.sql").read_text(), con)
fig, ax = plt.subplots(figsize=(7, 3.6))
for tier, g in curve.groupby("opponent_tier"):
    ax.plot(g.days_before_event, g.cumulative_share_sold, lw=2, color=TIER_COLORS[tier], label=f"Tier {tier}")
    d14 = g.loc[g.days_before_event == 14, "cumulative_share_sold"].iloc[0]
    ax.annotate(f"{d14:.0%}", (14, d14), xytext=(-8, 0), textcoords="offset points", ha="left", va="center",
                color=INK, fontsize=9, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    ax.plot(14, d14, "o", ms=5, color=TIER_COLORS[tier])
ax.axvline(14, color=INK2, lw=0.8, ls=":")
ax.text(13.5, 0.03, "2 weeks out", ha="left", color=INK2, fontsize=9, transform=ax.get_xaxis_transform())
ax.invert_xaxis(); ax.set_xlabel("Days before tip-off")
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
ax.set_ylabel("Cumulative share of tickets sold")
ax.set_title("Marquee games sell earlier — a signal to raise prices before the rush")
ax.legend(title="Opponent tier")
fig.savefig(IMG / "02_booking_curve.png"); plt.show()
""")

md("""
## 4. Money left on the table — resale premiums on sold-out sections
If resellers charge well above face value, fans were willing to pay more than our price.
""")
code("""
sold_out = df[df.is_sold_out == 1].copy()
sold_out["resale_gap_eur"] = (sold_out.avg_resale_price - sold_out.list_price).clip(lower=0) * sold_out.single_tickets_sold
summary = (sold_out.groupby(["season", "section_name"])
                   .agg(sold_out_games=("event_id", "count"),
                        median_resale_premium=("resale_premium", "median"),
                        value_to_resellers_eur=("resale_gap_eur", "sum"))
                   .sort_values("value_to_resellers_eur", ascending=False))
print(f"Estimated value captured by resellers (both seasons): €{sold_out.resale_gap_eur.sum():,.0f}")
summary.head(8)
""")

md("""
## 5. Price elasticity from the 2025-26 randomised price test

**Model:** `log(tickets sold) = game fixed effect + section effect + elasticity_section × log(price multiplier)`

**Why not plain OLS?** When a section sells out, we only see *capacity*, not true demand. Cheap test
prices sell out more often, so dropping or ignoring sold-out rows flattens the demand curve. A **Tobit
(censored) regression** treats sold-out observations as "demand was *at least* capacity".
""")
code("""
t = df[df.season == "2025-26"].reset_index(drop=True)
y = np.log(t.single_tickets_sold.values)
censored = t.is_sold_out.values == 1
sections = sorted(t.section_name.unique())

X = pd.concat([pd.get_dummies(t.event_id, prefix="game", dtype=float),
               pd.get_dummies(t.section_name, prefix="sec", drop_first=True, dtype=float)], axis=1)
for s in sections:
    X[f"elasticity::{s}"] = (t.section_name == s) * np.log(t.price_test_multiplier)
Xv = X.values

def neg_loglik(theta):
    beta, sigma = theta[:-1], np.exp(theta[-1])
    mu = Xv @ beta
    z = (y - mu) / sigma
    ll = np.where(censored, norm.logsf(z), norm.logpdf(z) - np.log(sigma))
    return -ll.sum()

start = np.r_[np.linalg.lstsq(Xv, y, rcond=None)[0], np.log(0.1)]
fit = minimize(neg_loglik, start, method="BFGS")
beta, sigma = fit.x[:-1], np.exp(fit.x[-1])
se = np.sqrt(np.diag(fit.hess_inv))[:-1]

# naive OLS on non-sold-out rows, for comparison
mask = ~censored
ols_beta = np.linalg.lstsq(Xv[mask], y[mask], rcond=None)[0]

el = pd.DataFrame({
    "elasticity_tobit": beta[-len(sections):],
    "std_error": se[-len(sections):],
    "elasticity_naive_ols": ols_beta[-len(sections):],
}, index=sections)
el["ci_low"] = el.elasticity_tobit - 1.96 * el.std_error
el["ci_high"] = el.elasticity_tobit + 1.96 * el.std_error

# validation only: the generator's hidden ground truth (would not exist with real data)
truth = (pd.read_csv(ROOT / "data/ground_truth_elasticity.csv")
           .merge(pd.read_sql("SELECT section_id, section_name FROM sections", con))
           .set_index("section_name").true_elasticity)
el["true_elasticity (validation)"] = truth
el = el.loc[["Courtside", "Lower Bowl Center", "Lower Bowl Corner",
             "Upper Tier Center", "Upper Tier End", "Fan Zone (Standing)"]]
el.round(2)
""")

md("""
**Reading it:** an elasticity of −0.6 means a 10% price rise loses only ~6% of tickets → revenue goes **up**.
Below −1 (upper tier, fan zone) a price rise loses more tickets than it gains in price → revenue goes **down**
— unless the section is already selling out. The naive OLS underestimates sensitivity, exactly as the censoring argument predicts.
""")

code("""
fig, ax = plt.subplots(figsize=(7, 3.8))
ypos = np.arange(len(el))[::-1]
ax.errorbar(el.elasticity_tobit, ypos, xerr=1.96 * el.std_error, fmt="o", ms=8,
            color=BLUE, ecolor=BLUE, elinewidth=2, capsize=0, label="Tobit estimate (95% CI)")
ax.scatter(el.elasticity_naive_ols, ypos, marker="x", s=50, color=ORANGE, label="Naive OLS (ignores sell-outs)", zorder=3)
ax.axvline(-1, color=INK2, lw=1, ls=":")
ax.text(-0.98, -0.75, "unit elastic (−1)", color=INK2, fontsize=9)
ax.set_ylim(-1, len(el) - 0.4)
ax.set_yticks(ypos, el.index); ax.set_xlabel("Price elasticity of demand")
ax.set_title("Premium seats are price-insensitive; cheap seats are not")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncols=2, fontsize=9)
fig.savefig(IMG / "03_elasticity.png"); plt.show()
""")

md("""
## 6. Pricing recommendation — revenue simulation

For each 2025-26 game × section we reconstruct **unconstrained demand at the reference price**
(for sold-out rows we use the Tobit model's expected latent demand), then simulate next season with a
price multiplier *k* per **section × opponent tier** (a rule the box office can actually run):

`tickets(k) = min(demand_ref × k^elasticity, inventory)` and `revenue(k) = k × reference price × tickets(k)`.

**Guardrail:** *k* is limited to 0.85–1.15, the range the price test covered. A constant-elasticity curve would
otherwise tell us to raise courtside prices without limit — the model is only trustworthy where we have data.
""")
code("""
mu = Xv @ beta
a = (np.log(t.single_ticket_inventory.values) - mu) / sigma
latent_log = np.where(censored, mu + sigma * norm.pdf(a) / norm.sf(a), y)   # E[log demand | sold out]
e_map = el.elasticity_tobit.to_dict()
t["elasticity"] = t.section_name.map(e_map)
t["demand_at_ref"] = np.exp(latent_log) * (1 / t.price_test_multiplier) ** t.elasticity
t["ref_price"] = t.list_price / t.price_test_multiplier

# guardrail: only recommend within the range the price test actually observed (±15%) — never extrapolate a demand curve
grid = np.round(np.arange(0.85, 1.1501, 0.025), 3)
rows = []
for k in grid:
    sold = np.minimum(t.demand_at_ref * k ** t.elasticity, t.single_ticket_inventory)
    rows.append(t.assign(k=k, sim_tickets=sold, sim_revenue=sold * t.ref_price * k))
sim = pd.concat(rows)

agg = sim.groupby(["section_name", "opponent_tier", "k"])[["sim_revenue", "sim_tickets"]].sum().reset_index()
best = agg.loc[agg.groupby(["section_name", "opponent_tier"]).sim_revenue.idxmax()]
base = agg[agg.k == 1.0].set_index(["section_name", "opponent_tier"])
reco = best.set_index(["section_name", "opponent_tier"]).join(base, rsuffix="_current")
reco["recommended_change"] = reco.k - 1
reco["revenue_uplift_eur"] = reco.sim_revenue - reco.sim_revenue_current
reco["ticket_change"] = reco.sim_tickets - reco.sim_tickets_current
ref_prices = t.groupby(["section_name", "opponent_tier"]).ref_price.mean()
reco["current_price"] = ref_prices
reco["recommended_price"] = (ref_prices * reco.k * 2).round() / 2

section_order = list(el.index)
reco = reco.reset_index()
reco["section_name"] = pd.Categorical(reco.section_name, section_order, ordered=True)
reco = reco.sort_values(["section_name", "opponent_tier"])
cols = ["section_name", "opponent_tier", "current_price", "recommended_price",
        "recommended_change", "ticket_change", "revenue_uplift_eur"]
reco[cols].round(2)
""")

code("""
total_now = base.sim_revenue.sum(); total_new = reco.sim_revenue.sum()
print(f"Single-ticket revenue, current pricing:     €{total_now:,.0f}")
print(f"Single-ticket revenue, recommended pricing: €{total_new:,.0f}")
print(f"Uplift: €{total_new - total_now:,.0f}  ({(total_new / total_now - 1):+.1%}) per season")
print(f"Change in tickets sold: {reco.ticket_change.sum():+,.0f}")
""")

code("""
by_sec = reco.groupby("section_name", observed=True).revenue_uplift_eur.sum().reindex(section_order)
fig, ax = plt.subplots(figsize=(7, 3.4))
ax.barh(by_sec.index[::-1], by_sec.values[::-1] / 1000, color=BLUE, height=0.6)
for i, v in enumerate(by_sec.values[::-1]):
    ax.text(v / 1000 + 2, i, f"€{v/1000:,.0f}k", va="center", color=INK, fontsize=9)
ax.set_xlabel("Simulated revenue uplift per season (€ thousands)")
ax.set_title("Where re-pricing adds revenue")
ax.grid(axis="y", visible=False)
fig.savefig(IMG / "04_uplift_by_section.png"); plt.show()
""")

md("""
## 7. Findings & recommendations

1. **Demand is predictable.** Opponent tier and weekday explain most of the variation in sell-through —
   Tier-A weekend games sell out; Tier-C midweek games leave a quarter of seats empty.
2. **Premium seats are underpriced.** Courtside and Lower Bowl Center are inelastic (|e| < 1):
   raising prices for Tier A/B games increases revenue with little attendance loss. Resale premiums on sold-out games confirm it.
3. **Cheap seats are price-sensitive.** Upper Tier and Fan Zone demand is elastic (|e| > 1). Price *cuts* for
   low-demand games fill seats and add revenue — and extra fans spend on food, drinks and merchandise (not modelled, so the upside is conservative).
4. **Use the booking curve as a trigger.** Marquee games are mostly sold >2 weeks out; if a game is pacing ahead
   of its tier's curve at day −21, step the price up; if behind, release a targeted discount.

**Limitations:** synthetic data; constant-elasticity demand; no competition or cannibalisation between sections;
fan goodwill and season-ticket-holder price perception are real constraints on large increases. Next step: a
second price test on the recommended prices to confirm the uplift before full rollout.
""")

md("## 8. Export extracts for Tableau Public")
code("""
TAB = ROOT / "tableau"; TAB.mkdir(exist_ok=True)
df.round(4).to_csv(TAB / "event_section_performance.csv", index=False)
curve.to_csv(TAB / "booking_curve.csv", index=False)
el.reset_index(names="section_name").drop(columns="true_elasticity (validation)").round(3).to_csv(TAB / "elasticity_by_section.csv", index=False)
reco[cols + ["k"]].round(3).to_csv(TAB / "pricing_recommendations.csv", index=False)
(sim[sim.k.isin(grid)].groupby(["section_name", "opponent_tier", "k"])[["sim_revenue", "sim_tickets"]]
    .sum().round(2).reset_index().to_csv(TAB / "price_simulation_curves.csv", index=False))
sorted(p.name for p in TAB.glob("*.csv"))
""")

nb["cells"] = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = ROOT / "notebooks" / "ticket_pricing_analysis.ipynb"
nbf.write(nb, out)
print("wrote", out.relative_to(ROOT))
