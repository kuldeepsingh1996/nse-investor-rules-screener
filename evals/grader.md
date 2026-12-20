# Grader - investor-rules-screen (pass/fail only; written from real failure modes)
Script checks (run_evals.py) - all must PASS before delivery:
1. Exactly 10 picks.
2. CMP is from the last 5 days (as-of date printed).
3. NSE vs BSE CMP differ < 3% where both exist (catches wrong ticker mapping).
4. Breakout picks: SL marked mandatory, SL below entry, risk 3-10%.
5. Long-term picks: SL marked not mandatory.
6. Every pick above 200 DMA; max 2 per sector.
7. No missing CMP / buy level / SL fields.
8. PDF contains "not investment advice" and the as-of date.
9. Calibration cases (cases/calibration.json) give the expected rule result.
10. ROE recomputed by hand from raw Yahoo fields matches the engine (TCS, latest year).

Model-judge questions (optional, use a DIFFERENT model than the one that wrote the report):
- Is every number in the report traceable to the data source and date? PASS/FAIL
- Does each pick state a risk and what would prove it wrong? PASS/FAIL
- Is explanation <= ~1 page and free of hype words ("multibagger", "sure-shot")? PASS/FAIL
- Would a careful investor be able to act on buy level + SL without asking a question? PASS/FAIL
Be strict. If unsure, FAIL.

Backtest (informational, not a gate): forward 63-session return of stocks passing the price-only rules
(Minervini trend template, Darvas box breakout, Livermore pivot) vs the universe average, at monthly dates.
The last 2 dates are HELD BACK: never look at them while tuning; check them every few weeks.
