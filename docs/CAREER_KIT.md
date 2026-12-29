# Career kit: how to use this project

## CV bullets (pick 2–3)
- Built an end-to-end ticket-pricing analysis for a 14,500-seat arena (68 games, 580k tickets) using **SQL, Python (Pandas) and Tableau Public**; identified **€217k (+1.7%) annual revenue uplift** while increasing attendance by 12,500 fans.
- Designed a SQLite star schema with an analytical view and automated data-quality checks; wrote 7 KPI queries using CTEs and window functions.
- Estimated section-level **price elasticity** from a randomised price test with a censored (Tobit) regression, correcting the underestimate caused by sold-out games.
- Built an interactive Tableau Public dashboard translating the findings into tier-based pricing rules for non-technical stakeholders.

## LinkedIn post (draft)
> Certificates show you've learned a tool. Projects show you can use it.
>
> I built a ticket-pricing analysis for a (fictional) Berlin basketball club: 68 home games, 580k tickets, a randomised price test.
>
> Three things I learned:
> 1️⃣ Courtside fans barely react to price; upper-tier fans react strongly. One price rule for all seats leaves money on the table.
> 2️⃣ Sold-out games hide true demand. A standard regression underestimates price sensitivity, so I used a censored (Tobit) model.
> 3️⃣ The best plan raised revenue by €217k *and* put 12,500 more fans in seats.
>
> SQL → Pandas → Tableau. Dashboard: [link] · Code: [GitHub link]
> #DataAnalytics #SportsBusiness #PricingStrategy #Tableau

## 60-second interview pitch
"I wanted to show I can go from raw transactions to a pricing decision. I modelled ticketing data for an arena in SQL
and used a randomised price test to measure how sensitive each section is to price. Because sold-out games hide real
demand, I used a censored regression rather than plain OLS. The result: raise premium-seat prices by 15%, cut
upper-tier prices slightly. That's about €217k more revenue per season with more fans in the building. I limited
recommendations to the range we had tested, because extrapolating a demand curve is risky. My work at the arena
taught me that a full building matters for atmosphere and for food and drink sales, not only for ticket revenue."

## Likely interview questions
- *Why is the data synthetic?* Real ticketing data is confidential. I documented every assumption in the generator, and hid a "true" elasticity so I could check my model recovered it. It did, within about 0.1–0.35.
- *Why Tobit and not OLS?* Sales are capped at capacity. With OLS, low-price tests that sold out look less responsive than they were, which biases elasticity toward zero (Courtside: OLS −0.12 vs true −0.6).
- *Why cap changes at ±15%?* That's the tested range. Outside it, the constant-elasticity assumption is untested.
- *What would you do with real data?* Add time-varying (dynamic) pricing by booking pace, model secondary spend per attendee, and run a follow-up A/B test on the recommended prices.

## Publishing checklist
- [ ] Create GitHub repo `sports-ticket-pricing-analysis`, upload everything, pin it on your profile
- [ ] Build the Tableau dashboard (`tableau/TABLEAU_GUIDE.md`) and publish it
- [ ] Paste the Tableau link into README + add your LinkedIn URL
- [ ] Add the project to the LinkedIn *Projects* section and your CV under "Projects"
