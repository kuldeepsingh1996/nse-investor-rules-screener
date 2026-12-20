# NSE/BSE 10-Investor Rules Screener

Screens ~360 liquid NSE/BSE stocks every **Friday at 4:30 PM IST** using the buy rules of Peter Lynch, Philip Fisher, Buffett/Munger, William O'Neil, Nicolas Darvas, Mark Minervini, Rakesh Jhunjhunwala, Radhakishan Damani, Chris Mayer and Jesse Livermore. It picks a top 10 with CMP, buy level and stop-loss (marked mandatory for breakout picks), runs evals, and sends the result to **Telegram**.

**Educational research only. Not investment advice.** Data: Yahoo Finance (NSE `.NS`, BSE `.BO`).

## One-time Telegram setup
1. In Telegram, message **@BotFather** → `/newbot` → copy the bot token.
2. Send any message to your new bot, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat.id`.
3. In this repo: **Settings → Secrets and variables → Actions → New repository secret**
   - `TELEGRAM_BOT_TOKEN` = the token
   - `TELEGRAM_CHAT_ID` = the chat id
4. **Actions → Weekly screen + Telegram alert → Run workflow** to test it now.

## Run locally
```bash
pip install -r requirements.txt   # also needs DejaVu fonts + pdftotext
bash scripts/run_screen.sh        # writes output/ (PDF, CSVs, eval summary)
TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=... python scripts/telegram_alert.py
```

## Layout
- `scripts/` fetch → screen → rules → pick → report pipeline, `telegram_alert.py`
- `evals/` 18 pass/fail checks (data freshness, NSE/BSE agreement, stop-loss rules, calibration cases) + price-rule backtest
- `history/` each week's top-10 CSV (used to flag new/dropped picks)
- `brain/`, `SKILL.md` notes and rules for AI agents working on this repo
