"""
Generate a realistic, synthetic ticketing dataset for a fictional Berlin basketball
club ("Berlin Hawks") playing in a 14,500-seat indoor arena over two seasons.

Why synthetic? Real ticket-level sales data is proprietary. This generator encodes
documented industry patterns (opponent quality, weekday effects, section-specific
price sensitivity, booking curves, sell-outs and resale premiums) so the analysis
pipeline is identical to what you would run on a club's real ticketing export.

Key design choice: in season 2025-26 the club runs a *randomised price test*
(prices moved -15% ... +15% per event x section). Randomisation is what makes the
price-elasticity estimate in the notebook causally credible.

Run:  python src/generate_data.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)
OUT = Path(__file__).resolve().parents[1] / "data" / "raw"
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- sections
# true_elasticity is the hidden "ground truth" the analysis tries to recover
sections = pd.DataFrame([
    # id, name, level, capacity, base_price, season_share, true_elasticity
    (1, "Courtside",           "Premium", 200,  180.0, 0.50, -0.6),
    (2, "Lower Bowl Center",   "Lower",   2500,  75.0, 0.45, -0.9),
    (3, "Lower Bowl Corner",   "Lower",   3000,  55.0, 0.35, -1.2),
    (4, "Upper Tier Center",   "Upper",   3800,  35.0, 0.25, -1.5),
    (5, "Upper Tier End",      "Upper",   4500,  22.0, 0.20, -1.8),
    (6, "Fan Zone (Standing)", "Standing", 500,  15.0, 0.30, -2.0),
], columns=["section_id", "section_name", "level", "capacity", "base_price",
            "season_ticket_share", "true_elasticity"])
assert sections.capacity.sum() == 14_500

# ---------------------------------------------------------------- opponents
euroleague = {  # city: tier (A = marquee, B = solid, C = low draw)
    "Madrid": "A", "Barcelona": "A", "Istanbul (Fener)": "A", "Athens": "A",
    "Piraeus": "A", "Belgrade (Red)": "B", "Belgrade (Partizan)": "B",
    "Tel Aviv": "B", "Kaunas": "B", "Milan": "B", "Munich": "A",
    "Monaco": "B", "Istanbul (Efes)": "B", "Vitoria": "C", "Paris": "C",
    "Valencia": "C", "Bologna": "C",
}
bbl = {
    "Munich": "A", "Bonn": "B", "Ulm": "B", "Bamberg": "B", "Oldenburg": "B",
    "Ludwigsburg": "B", "Wuerzburg": "C", "Chemnitz": "B", "Rostock": "C",
    "Hamburg": "B", "Braunschweig": "C", "Heidelberg": "C", "Frankfurt": "C",
    "Goettingen": "C", "Vechta": "C", "Weissenfels": "C", "Bayreuth": "C",
}
opp_rows, oid = [], 1
for comp, d in (("EuroLeague", euroleague), ("BBL", bbl)):
    for city, tier in d.items():
        opp_rows.append((oid, city, comp, tier, city == "Munich"))
        oid += 1
opponents = pd.DataFrame(opp_rows, columns=["opponent_id", "opponent_name",
                                            "competition", "tier", "is_rival"])

# ---------------------------------------------------------------- events
TIER_DEMAND = {"A": 1.30, "B": 1.00, "C": 0.78}
TIER_PRICE = {"A": 1.25, "B": 1.00, "C": 0.85}
WEEKDAY_DEMAND = {0: 0.80, 1: 0.85, 2: 0.86, 3: 0.92, 4: 1.08, 5: 1.12, 6: 1.00}
TEST_MULTS = np.array([0.85, 0.925, 1.0, 1.075, 1.15])

events, eid = [], 1
for season, start, inflation in (("2024-25", "2024-10-01", 1.00),
                                 ("2025-26", "2025-10-01", 1.05)):
    start = pd.Timestamp(start)
    form = 0.55  # rolling team win rate drives a small demand effect
    for comp in ("EuroLeague", "BBL"):
        opps = opponents[opponents.competition == comp]
        # 17 home games spread over ~33 weeks
        weeks = np.sort(rng.choice(np.arange(1, 33), size=len(opps), replace=False))
        for (_, o), wk in zip(opps.sample(frac=1, random_state=int(rng.integers(1e6))).iterrows(), weeks):
            if comp == "EuroLeague":
                dow = int(rng.choice([1, 2, 3, 4], p=[.15, .2, .35, .3]))
                tip = "20:00"
            else:
                dow = int(rng.choice([5, 6], p=[.55, .45]))
                tip = rng.choice(["15:00", "18:00", "20:30"])
            week_start = start + pd.Timedelta(weeks=int(wk))
            date = week_start + pd.Timedelta(days=(dow - week_start.dayofweek) % 7)
            events.append(dict(season=season, competition=comp,
                               opponent_id=o.opponent_id, event_date=date.normalize(),
                               tip_off=tip, inflation=inflation))
events = pd.DataFrame(events).sort_values("event_date").reset_index(drop=True)
events.insert(0, "event_id", np.arange(1, len(events) + 1))

# team form random walk, chronological per season
forms = []
for season, g in events.groupby("season", sort=False):
    f = 0.55
    for _ in range(len(g)):
        f = float(np.clip(f + rng.normal(0, 0.06), 0.3, 0.8))
        forms.append(f)
events["team_win_pct_to_date"] = np.round(forms, 3)
events = events.merge(opponents[["opponent_id", "tier", "is_rival"]], on="opponent_id")
events = events.sort_values("event_id").reset_index(drop=True)
events["day_of_week"] = events.event_date.dt.day_name()
events["is_holiday_period"] = events.event_date.dt.month.isin([12]) & (events.event_date.dt.day >= 20)

def event_demand_mult(e):
    m = TIER_DEMAND[e.tier] * WEEKDAY_DEMAND[e.event_date.dayofweek]
    m *= 1.08 if e.competition == "EuroLeague" else 0.96
    m *= 1.15 if e.is_rival else 1.0
    m *= 1.10 if e.is_holiday_period else 1.0
    m *= 0.85 + 0.30 * e.team_win_pct_to_date     # form effect 0.94 - 1.09
    m *= 0.97 if e.tip_off == "15:00" else 1.0
    return m * rng.lognormal(0, 0.07)

events["_demand_mult"] = events.apply(event_demand_mult, axis=1)

# ---------------------------------------------------------------- season tickets
season_tickets = []
for season, infl in (("2024-25", 1.00), ("2025-26", 1.05)):
    for _, s in sections.iterrows():
        seats = int(round(s.capacity * s.season_ticket_share * (1.0 if season == "2024-25" else 1.04)))
        season_tickets.append(dict(season=season, section_id=s.section_id,
                                   seats=seats,
                                   price_per_game=round(s.base_price * 0.72 * infl, 2),
                                   home_games=int((events.season == season).sum())))
season_tickets = pd.DataFrame(season_tickets)

# ---------------------------------------------------------------- inventory, prices, demand
ORDER_SIZES = np.array([1, 2, 3, 4, 5, 6])
ORDER_P = np.array([.28, .42, .10, .14, .03, .03])
order_rows, resale_rows, pricing_rows = [], [], []
order_id = 1

for _, e in events.iterrows():
    for _, s in sections.iterrows():
        st = season_tickets[(season_tickets.season == e.season) &
                            (season_tickets.section_id == s.section_id)].iloc[0]
        inventory = int(s.capacity - st.seats)

        ref_price = s.base_price * e.inflation * TIER_PRICE[e.tier]
        test_mult = float(rng.choice(TEST_MULTS)) if e.season == "2025-26" else 1.0
        price = max(5.0, round(ref_price * test_mult * 2) / 2)  # round to 0.50 EUR

        # potential demand at this price (constant elasticity demand curve)
        anchor = inventory * 0.82  # demand at the reference price for an average game
        demand = anchor * e._demand_mult * (price / (s.base_price * e.inflation)) ** s.true_elasticity
        demand = int(rng.poisson(max(demand, 1)))

        # booking curve: higher-demand games are bought earlier
        mean_days = np.clip(8 + 30 * (e._demand_mult - 0.6), 4, 45)
        days_out = np.sort(np.clip(rng.gamma(1.6, mean_days / 1.6, demand), 0, 120).astype(int))[::-1]

        sold_tickets = days_out[:inventory]
        sold_out = demand >= inventory
        sold_out_days_before = int(sold_tickets[-1]) if sold_out and len(sold_tickets) else None

        pricing_rows.append(dict(event_id=e.event_id, section_id=s.section_id,
                                 list_price=price, reference_price=round(ref_price, 2),
                                 price_test_multiplier=test_mult,
                                 single_ticket_inventory=inventory))

        # group tickets into orders
        i = 0
        while i < len(sold_tickets):
            q = int(rng.choice(ORDER_SIZES, p=ORDER_P))
            q = min(q, len(sold_tickets) - i)
            d = int(sold_tickets[i])
            channel = ("Box Office" if d <= 1 and rng.random() < 0.45 else
                       rng.choice(["Web", "Mobile App"], p=[.58, .42]))
            purchase_ts = (e.event_date - pd.Timedelta(days=d)
                           + pd.Timedelta(minutes=int(rng.integers(8 * 60, 23 * 60))))
            order_rows.append((order_id, e.event_id, s.section_id, purchase_ts, d, q,
                               price, round(price * 0.10, 2), channel))
            order_id += 1
            i += q

        # secondary market snapshot (resale) 24h before tip-off
        if sold_out:
            clearing = (demand / inventory) ** (1 / -s.true_elasticity)  # price that clears excess demand
            resale_mult = clearing * rng.lognormal(0.05, 0.08)
            listings = int(max(3, inventory * rng.uniform(0.02, 0.05)))
        else:
            resale_mult = rng.lognormal(np.log(0.82), 0.08)  # below face value when unsold seats remain
            listings = int(max(1, inventory * rng.uniform(0.005, 0.02)))
        resale_rows.append(dict(event_id=e.event_id, section_id=s.section_id,
                                active_listings=listings,
                                avg_resale_price=round(price * resale_mult, 2),
                                face_value=price))

orders = pd.DataFrame(order_rows, columns=["order_id", "event_id", "section_id",
                                           "purchase_ts", "days_before_event", "quantity",
                                           "unit_price", "booking_fee_per_ticket", "channel"])
pricing = pd.DataFrame(pricing_rows)
resale = pd.DataFrame(resale_rows)

# ---------------------------------------------------------------- write
events_out = events.drop(columns=["_demand_mult", "inflation", "tier", "is_rival"])
events_out["event_date"] = events_out.event_date.dt.date
events_out.to_csv(OUT / "events.csv", index=False)
opponents.to_csv(OUT / "opponents.csv", index=False)
sections.drop(columns=["true_elasticity"]).to_csv(OUT / "sections.csv", index=False)
season_tickets.to_csv(OUT / "season_tickets.csv", index=False)
pricing.to_csv(OUT / "event_section_pricing.csv", index=False)
orders.to_csv(OUT / "ticket_orders.csv", index=False)
resale.to_csv(OUT / "resale_snapshot.csv", index=False)
# ground truth kept separately so the analysis can be validated (not used by the analysis)
sections[["section_id", "true_elasticity"]].to_csv(OUT.parent / "ground_truth_elasticity.csv", index=False)

print(f"events={len(events)}  orders={len(orders):,}  tickets={orders.quantity.sum():,}")
