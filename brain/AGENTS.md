# AGENTS.md - rules for any agent working on the NSE/BSE investor-rules screener

Before any task, read brain/me.md, brain/facts.md and brain/decisions.md.
If the task is a screen refresh or report, follow skills/investor-rules-screen/SKILL.md.

Hard rules (why in brackets):
- Never invent a number. Every figure needs a source and an as-of date; if missing write "data not available". [Kuldeep acts on these levels.]
- Educational research only. Every output carries "not investment advice". [Regulatory + honesty.]
- Never place trades, move money or log in to a broker. [Irreversible.]
- Breakout picks (O'Neil/Minervini/Darvas/Livermore) MUST carry a stop-loss and say "mandatory". Long-term picks (Buffett/Fisher/Lynch/Damani/Mayer/RJ) say "not mandatory - thesis-based exit". [Matches each investor's own rules.]
- Run evals/investor-rules-screen/run_evals.py before delivering a report. Do not deliver if integrity pass rate < 100%.
- Never delete files in brain/. Add new facts with today's date. If two files disagree, ask.
- Ask before anything that can't be undone or that leaves the project (sending, publishing, scheduling).
- End every task by proposing brain updates in brain/proposed/<date>.md.
