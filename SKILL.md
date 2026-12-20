---
name: investor-rules-screen
description: Refresh the NSE/BSE screen built on 10 legendary investors' rules (Lynch, Fisher, Buffett/Munger, O'Neil, Darvas, Minervini, Jhunjhunwala, Damani, Mayer, Livermore) and produce the top-10 PDF with CMP, buy level and stop-loss. Use when asked to "refresh the screen", "run the 10 investor screener", "latest CMP and buy levels" or "update the top 10 stocks".
---
1. Read brain/AGENTS.md, facts.md, decisions.md, taste.md. Never invent a number (Kuldeep acts on these levels).
2. Run scripts/run_screen.sh. It fetches Yahoo Finance prices (.NS/.BO) and fundamentals for scripts/universe.txt,
   computes indicators (screen.py), applies the 10 rule-sets (rules.py), picks the top 10 (pick.py), verifies
   example stocks (hist.py), writes the PDF + CSVs (report.py) and runs the evals.
3. If a ticker fails to fetch, check for a rename (facts.md lists known ones) and update universe.txt.
4. Top-10 logic: most investors fully passed, then composite score; price > 200 DMA; <=2 per sector; one per business group (GRP in pick.py).
5. Levels: breakout picks -> buy within 5% above the 20-session pivot, SL = max(8% below entry, under box low), "SL mandatory: YES".
   Long-term picks -> accumulate 50 DMA..CMP, "SL not mandatory", review level 5% under 200 DMA.
6. Update the RISK dict in report.py for any NEW pick (one line: risk + what proves it wrong). Don't reuse stale text.
7. Compare with the previous top-10 CSV and list what changed and why.

Before you finish:
- evals/investor-rules-screen/run_evals.py integrity pass rate = 100% (all checks PASS).
- PDF page 1 shows the as-of date and "not investment advice".
- Write proposed brain updates to brain/proposed/<date>.md.

Mistakes to avoid:
- 2026-12-19: annualTotalRevenue is empty for Indian stocks - use annualOperatingRevenue.
- 2026-12-19: raw "<" in rule names broke the PDF (reportlab markup) - escape text in tables.
- 2026-12-19: CAMS and KFin both made the list - same business; dedupe via GRP.
- 2026-12-20: calibration case assumed VST FCF always positive; data showed FY23 negative. Check raw data before writing a case.
