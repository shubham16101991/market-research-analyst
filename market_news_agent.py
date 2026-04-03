"""
Daily Market News Agent (Claude Code Edition)
==============================================
Uses Claude Code CLI (claude -p) instead of the API, so it runs
entirely on your Pro/Max subscription — no API credits needed.

Requirements:
  - Claude Code installed:  npm install -g @anthropic-ai/claude-code
  - Claude Code logged in:  claude login  (use your Pro account)
  - Python packages:        pip install python-dotenv schedule

How it works:
  Claude Code's `-p` flag runs prompts non-interactively. The agent
  sends separate focused prompts for India, US, and global news
  (each with web search), then a final prompt to format the email.
  Breaking into steps avoids stalling on large web-search-then-write tasks.
"""

import subprocess
import smtplib
import json
import os
import schedule
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ──────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────
EMAIL_SENDER = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_RECIPIENT = os.getenv("EMAIL_RECIPIENT")
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SCHEDULE_TIME = os.getenv("SCHEDULE_TIME", "07:00")

# Claude Code model preference (uses your Pro subscription)
# Options: "sonnet" (faster, cheaper on quota) or "opus" (deeper analysis)
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "sonnet")


# ──────────────────────────────────────────────
# Claude Code CLI wrapper
# ──────────────────────────────────────────────
def ask_claude(prompt: str, use_web_search: bool = False, max_turns: int = 10) -> str:
    """
    Run a prompt through Claude Code CLI (claude -p).
    Uses your Pro/Max subscription — no API credits.

    Args:
        prompt: The prompt to send
        use_web_search: Whether to allow web search tool
        max_turns: Max agentic turns (for web search loops)

    Returns:
        Claude's text response
    """
    cmd = [
        "claude",
        "-p", prompt,
        "--model", CLAUDE_MODEL,
        "--output-format", "json",
        "--max-turns", str(max_turns),
        "--bare",  # Skip local config for clean scripted runs
    ]

    # Allow web search when needed, deny everything else for safety
    if use_web_search:
        cmd.extend(["--allowedTools", "WebSearch,WebFetch"])
    else:
        cmd.extend(["--allowedTools", ""])

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,  # 5 min timeout per step
        )

        if result.returncode != 0:
            print(f"  ⚠️  Claude Code error: {result.stderr.strip()}")
            return ""

        # Parse JSON output — the text is in the "result" field
        try:
            data = json.loads(result.stdout)
            return data.get("result", result.stdout)
        except json.JSONDecodeError:
            # If not valid JSON, return raw output
            return result.stdout.strip()

    except subprocess.TimeoutExpired:
        print("  ⚠️  Claude Code timed out")
        return ""
    except FileNotFoundError:
        print("  ❌ Claude Code CLI not found!")
        print("     Install it:  npm install -g @anthropic-ai/claude-code")
        print("     Then log in:  claude login")
        return ""


# ──────────────────────────────────────────────
# Step 1: Research — separate searches to avoid stalling
# ──────────────────────────────────────────────
def research_india_news() -> str:
    """Search for Indian market news."""
    today = datetime.now().strftime("%B %d, %Y")
    prompt = f"""Today is {today}. Search the web for the latest news (last 24 hours) 
that could impact the Indian stock market. Cover:
- RBI policy decisions, repo rate, inflation data
- Government policy changes (budget, taxation, FDI, PLI)
- Major Indian company earnings, IPOs, M&A (Reliance, TCS, Infosys, HDFC, etc.)
- INR/USD exchange rate movement
- FII and DII flow data
- Sector news: IT, pharma, banking, auto, FMCG, metals

For each item, note: impact level (HIGH/MEDIUM/LOW), 
whether it's BULLISH/BEARISH/NEUTRAL, and a 1-2 line explanation.
Search multiple times to be thorough."""

    print("  🇮🇳 Searching Indian market news...")
    return ask_claude(prompt, use_web_search=True, max_turns=12)


def research_us_news() -> str:
    """Search for US market news."""
    today = datetime.now().strftime("%B %d, %Y")
    prompt = f"""Today is {today}. Search the web for the latest news (last 24 hours) 
that could impact the US stock market. Cover:
- Federal Reserve decisions, interest rates, inflation (CPI/PPI)
- Major tech earnings and guidance (Apple, Google, Microsoft, Nvidia, Meta, Amazon)
- Employment data (NFP, jobless claims), GDP, consumer spending
- SEC regulations, trade policy, tariffs
- Treasury yields, dollar index (DXY)
- S&P 500, NASDAQ, Dow Jones movements and outlook

For each item, note: impact level (HIGH/MEDIUM/LOW),
whether it's BULLISH/BEARISH/NEUTRAL, and a 1-2 line explanation.
Search multiple times to be thorough."""

    print("  🇺🇸 Searching US market news...")
    return ask_claude(prompt, use_web_search=True, max_turns=12)


def research_global_news() -> str:
    """Search for global factors affecting both markets."""
    today = datetime.now().strftime("%B %d, %Y")
    prompt = f"""Today is {today}. Search the web for global news (last 24 hours) 
that could impact BOTH Indian and US stock markets. Cover:
- Crude oil prices (Brent and WTI) and OPEC decisions
- Geopolitical tensions, wars, sanctions, trade disputes
- China economic data and policy (it impacts both markets)
- Global supply chain disruptions
- Major cryptocurrency moves (if significant)
- Upcoming events this week: Fed meetings, RBI policy, 
  major earnings, economic data releases

For each item, note which market it primarily affects (INDIA/US/BOTH),
impact level, and whether it's BULLISH/BEARISH/NEUTRAL.
Search multiple times to be thorough."""

    print("  🌍 Searching global macro news...")
    return ask_claude(prompt, use_web_search=True, max_turns=12)


# ──────────────────────────────────────────────
# Step 2: Analyze and format — no web search needed
# ──────────────────────────────────────────────
def format_email_digest(india: str, us: str, global_news: str) -> dict:
    """Combine all research into a formatted HTML email."""
    today = datetime.now().strftime("%A, %B %d, %Y")

    prompt = f"""You are a financial analyst creating a daily market digest email.
Combine and deduplicate the following research into a professional HTML email.

<india_research>
{india}
</india_research>

<us_research>
{us}
</us_research>

<global_research>
{global_news}
</global_research>

Create an HTML email with this structure:

1. HEADER: "Market Intelligence Digest — {today}"

2. EXECUTIVE SUMMARY (3-4 sentences): Most important takeaway for 
   an investor with positions in both Indian and US markets.

3. HIGH IMPACT NEWS (use 🔴): Sorted by importance. Each item shows:
   headline, market tag [India/US/Both], signal (↗️ bullish / ↘️ bearish / ↔️ neutral),
   2-line explanation.

4. MEDIUM IMPACT NEWS (use 🟡): Same format, briefer.

5. LOW IMPACT / WATCH LIST (use 🟢): One-liners.

6. MARKET SNAPSHOT: Key index levels if available 
   (Sensex, Nifty 50, S&P 500, NASDAQ, USD/INR).

7. WEEK AHEAD: Scheduled events (Fed, RBI, earnings, data releases).

Design rules:
- Clean, modern HTML with ALL CSS inline (email-safe, no <style> block)
- Color scheme: navy #1a1a2e headers, white #ffffff body, 
  subtle gray #f8f9fa section backgrounds
- Mobile-friendly: max-width 600px, responsive font sizes
- Professional financial newsletter aesthetic
- Source attribution where possible
- Add a small footer: "Generated by your AI Market Agent"

Return ONLY valid HTML. Start with <!DOCTYPE html>, end with </html>.
No markdown fences, no preamble, no explanation before or after."""

    print("  📝 Formatting email digest...")
    html = ask_claude(prompt, use_web_search=False)

    # Clean up if wrapped in code fences
    if html.startswith("```"):
        html = html.split("\n", 1)[1]
    if html.endswith("```"):
        html = html.rsplit("```", 1)[0]
    html = html.strip()

    # Generate subject line
    subject_prompt = f"""Based on this market research, write ONE email subject line 
(under 80 characters) capturing today's top market story.
Format: "Market Digest: [key headline]"

India: {india[:800]}
US: {us[:800]}
Global: {global_news[:800]}

Return ONLY the subject line. Nothing else."""

    subject = ask_claude(subject_prompt, use_web_search=False)
    subject = subject.strip().strip('"').strip("'")

    print(f"  ✅ Done | Subject: {subject}")
    return {"subject": subject, "html": html}


# ──────────────────────────────────────────────
# Step 3: Send email
# ──────────────────────────────────────────────
def send_email(subject: str, html_body: str):
    """Send the digest via SMTP."""
    msg = MIMEMultipart("alternative")
    msg["From"] = EMAIL_SENDER
    msg["To"] = EMAIL_RECIPIENT
    msg["Subject"] = subject

    plain = f"Your daily market digest is ready.\nSubject: {subject}\nView in an HTML email client."
    msg.attach(MIMEText(plain, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    print(f"  📧 Sending to {EMAIL_RECIPIENT}...")

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.sendmail(EMAIL_SENDER, EMAIL_RECIPIENT, msg.as_string())
        print("  ✅ Email sent!")
    except Exception as e:
        print(f"  ❌ Send failed: {e}")
        backup = f"digest_{datetime.now().strftime('%Y%m%d')}.html"
        with open(backup, "w") as f:
            f.write(html_body)
        print(f"  💾 Saved backup: {backup}")


# ──────────────────────────────────────────────
# Agent pipeline
# ──────────────────────────────────────────────
def run_agent():
    """Full pipeline: research → format → send."""
    print("\n" + "=" * 55)
    print(f"🚀 Market Agent | {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"   Model: {CLAUDE_MODEL} | Using Pro subscription")
    print("=" * 55)

    try:
        # Step 1: Research (3 parallel-ish searches)
        print("\n📡 Step 1/3: Researching news...")
        india = research_india_news()
        us = research_us_news()
        global_news = research_global_news()

        if not any([india, us, global_news]):
            print("❌ All research steps failed. Check Claude Code is installed and logged in.")
            print("   Run: claude --version")
            print("   Run: claude login")
            return

        # Step 2: Format email (no web search, just analysis)
        print("\n📊 Step 2/3: Analyzing and formatting...")
        digest = format_email_digest(india, us, global_news)

        # Step 3: Send
        print("\n📬 Step 3/3: Delivering...")
        send_email(digest["subject"], digest["html"])

        # Archive
        os.makedirs("archives", exist_ok=True)
        archive = f"archives/digest_{datetime.now().strftime('%Y%m%d')}.html"
        with open(archive, "w") as f:
            f.write(digest["html"])
        print(f"\n📁 Archived: {archive}")

    except Exception as e:
        print(f"\n❌ Agent failed: {e}")
        import traceback
        traceback.print_exc()

    print("=" * 55 + "\n")


# ──────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────
if __name__ == "__main__":
    import sys

    if "--now" in sys.argv:
        run_agent()
    elif "--check" in sys.argv:
        # Verify Claude Code is set up correctly
        print("🔍 Checking Claude Code setup...\n")

        # Check if claude CLI exists
        try:
            v = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=10)
            print(f"  ✅ Claude Code installed: {v.stdout.strip()}")
        except FileNotFoundError:
            print("  ❌ Claude Code not found!")
            print("     Install: npm install -g @anthropic-ai/claude-code")
            sys.exit(1)

        # Check authentication
        print("  🔑 Testing authentication...")
        test = ask_claude("Say 'hello' in one word.", use_web_search=False)
        if test:
            print(f"  ✅ Authentication works! Response: {test[:50]}")
        else:
            print("  ❌ Authentication failed. Run: claude login")
            sys.exit(1)

        # Check web search
        print("  🌐 Testing web search...")
        test2 = ask_claude("Search the web: what is today's date?", use_web_search=True)
        if test2:
            print(f"  ✅ Web search works!")
        else:
            print("  ⚠️  Web search may not be available")

        # Check email config
        print(f"\n  📧 Email config:")
        print(f"     Sender:    {EMAIL_SENDER or '❌ NOT SET'}")
        print(f"     Recipient: {EMAIL_RECIPIENT or '❌ NOT SET'}")
        print(f"     SMTP:      {SMTP_HOST}:{SMTP_PORT}")
        print(f"     Password:  {'✅ SET' if EMAIL_PASSWORD else '❌ NOT SET'}")

        print(f"\n  ⏰ Schedule: Daily at {SCHEDULE_TIME}")
        print(f"  🤖 Model: {CLAUDE_MODEL}")
        print("\n✅ All checks passed! Run with --now to test the full pipeline.")

    else:
        schedule.every().day.at(SCHEDULE_TIME).do(run_agent)
        print(f"⏰ Scheduled daily at {SCHEDULE_TIME}")
        print(f"   Model: {CLAUDE_MODEL} (Pro subscription)")
        print(f"   Tip: --check to verify setup, --now to run immediately\n")

        while True:
            schedule.run_pending()
            time.sleep(60)
