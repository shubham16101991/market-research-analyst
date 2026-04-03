# Daily Market News Agent (Claude Code Edition) 📈

An AI agent that delivers a daily stock market intelligence email covering
India and US markets — powered by your existing Claude Pro subscription.

**No API credits needed.** This version uses Claude Code CLI, which is
included with your Pro ($20/mo) or Max subscription.

## What you get every morning

A professional HTML email with:
- Executive summary of what matters today
- 🔴 High-impact news ranked by importance
- 🟡 Medium-impact developments
- 🟢 Low-impact watch list
- Market snapshot (Sensex, Nifty, S&P 500, NASDAQ, USD/INR)
- Week-ahead calendar (Fed, RBI, earnings dates)

## Setup guide (20 minutes)

### Step 1: Install Claude Code

You need Node.js (v18+) installed first. Then:

```bash
npm install -g @anthropic-ai/claude-code
```

### Step 2: Log in with your Pro account

```bash
claude login
```

Choose "Claude.ai account" when prompted — this connects Claude Code
to your Pro subscription so everything runs on your existing plan.

### Step 3: Install Python packages

```bash
pip install python-dotenv schedule
```

### Step 4: Set up Gmail sending

1. Enable 2-Factor Authentication on your Google account
2. Go to https://myaccount.google.com/apppasswords
3. Create a new App Password (select "Mail")
4. Copy the 16-character password

### Step 5: Configure

```bash
cp .env.example .env
```

Edit `.env` — fill in your Gmail address, App Password, and recipient email.

### Step 6: Verify everything works

```bash
python market_news_agent.py --check
```

This tests Claude Code, authentication, web search, and email config.

### Step 7: Run it!

```bash
# Test immediately
python market_news_agent.py --now

# Or start the daily scheduler
python market_news_agent.py
```

## How it works under the hood

The agent runs 5 separate Claude Code calls in sequence:

| Step | What it does                    | Web search? | ~Time  |
|------|---------------------------------|-------------|--------|
| 1    | Search Indian market news       | Yes         | 30-60s |
| 2    | Search US market news           | Yes         | 30-60s |
| 3    | Search global/macro news        | Yes         | 30-60s |
| 4    | Analyze + format HTML email     | No          | 20-30s |
| 5    | Generate email subject line     | No          | 5s     |

Breaking research into separate steps is deliberate — single large
web-search-then-write prompts can stall in headless mode.

Each step uses `claude -p` (print mode), which runs Claude Code
non-interactively and returns the result to our Python script.

## Running in the background

### Option A: Cron (recommended)

```bash
crontab -e
```

Add (runs at 7:00 AM daily):
```
0 7 * * * cd /path/to/market_agent && /usr/bin/python3 market_news_agent.py --now >> agent.log 2>&1
```

### Option B: Background process

```bash
nohup python market_news_agent.py > agent.log 2>&1 &
```

### Option C: Cloud deployment

Deploy to any always-on server:
- AWS EC2 free tier
- Google Cloud (scheduled Cloud Run job)
- A Raspberry Pi at home
- Railway.app (~$5/month)

## Cost

- **Claude Code**: Included in your Pro/Max subscription
- **Email**: Free (Gmail SMTP)
- **Total extra cost**: $0

The agent uses your Pro plan's quota. Each run consumes roughly
5 messages worth of quota (3 research + 1 format + 1 subject line).
Using "sonnet" model (default) is lighter on quota than "opus".

## Customization ideas

Edit the research prompts in the script to:
- Track specific stocks you own
- Add cryptocurrency coverage
- Focus on particular sectors (e.g., only IT and pharma)
- Run twice daily (pre-market at 7 AM + post-market at 5 PM)
- Add Telegram or Slack delivery instead of email

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `claude: command not found` | Install: `npm install -g @anthropic-ai/claude-code` |
| Authentication failed | Run `claude login`, choose "Claude.ai account" |
| Web search not working | Ensure Claude Code is updated: `npm update -g @anthropic-ai/claude-code` |
| Email send fails | Check App Password (not your Google password) |
| Response is empty | You may have hit Pro quota limits — wait or use "sonnet" model |
| Stalls during research | Reduce `max_turns` in the script or simplify prompts |

## Files

```
market_agent/
├── market_news_agent.py   # Main agent (uses Claude Code CLI)
├── .env.example           # Config template
├── .env                   # Your config (you create this)
└── archives/              # Auto-created, stores past digests
```
