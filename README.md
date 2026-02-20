# Yad2 Apartment Finder Bot

Search yad2.co.il for apartments using **Bright Data MCP** (anti-bot bypass) with a visual web UI and **Telegram** notifications.

## Requirements

- **Python 3.11+** — [python.org](https://python.org)
- **Node.js 18+** — [nodejs.org](https://nodejs.org)
- **Bright Data account** with a Web Unlocker zone — [brightdata.com](https://brightdata.com)
- **Telegram bot** — create one free via [@BotFather](https://t.me/BotFather) on Telegram

## Quick Start

1. **Double-click `start.bat`** — it will:
   - Create a Python virtual environment
   - Install all dependencies (first run takes ~1 minute)
   - Open `backend/.env` for you to fill in your keys
   - Launch the app and open your browser

2. **Fill in `backend/.env`**:
   ```
   BRIGHTDATA_API_TOKEN=your_token
   BRIGHTDATA_WEB_UNLOCKER_ZONE=your_zone_name
   TELEGRAM_BOT_TOKEN=your_bot_token
   TELEGRAM_CHAT_ID=your_chat_id
   ```

3. **Or configure everything via the Settings page** in the web UI.

## Getting Your Keys

### Bright Data
1. Sign up at [brightdata.com](https://brightdata.com)
2. Go to **Proxies & Scraping → Web Unlocker** and create a zone
3. Copy your **API Token** from User Settings
4. Note your **zone name** (e.g. `unlocker`)

### Telegram Bot
1. Open Telegram → search for **@BotFather**
2. Send `/newbot` → follow instructions → copy the **token**
3. Start your new bot (click Start)
4. Find your **chat ID**: visit `https://api.telegram.org/bot<TOKEN>/getUpdates` after sending the bot a message
5. Your chat ID is in `result[0].message.chat.id`

## Features

- **Preferences**: Save multiple search filters (price, rooms, size, city, amenities)
- **Live search**: Run a search and see results in the UI or get them via Telegram
- **Scheduled searches**: Set interval (every X minutes) or specific times of day (cron)
- **Smart deduplication**: Only notifies for NEW listings or ones with PRICE/DETAIL CHANGES
  - Same listing won't be shown again for 7 days (unless it changes)
- **Israel-wide**: Not limited to Tel Aviv — search any city in Israel
- **Image gallery**: Real apartment photos from yad2 listings shown in cards

## Database

The app uses a local SQLite database (`backend/yad2bot.db`).

To view data visually, download [DB Browser for SQLite](https://sqlitebrowser.org/) — free Windows app.

## How Bright Data MCP is Used

The backend launches `@brightdata/mcp` (Node.js) as a subprocess and communicates
with it via the MCP protocol. When a search runs:
1. The scraper builds the yad2.co.il search URL with your filters
2. It calls `scrape_as_html` on the Bright Data MCP server
3. Bright Data's Web Unlocker fetches the page, bypassing anti-bot protection
4. The parser extracts apartment data from the HTML
5. Results are deduplicated and stored; notifications sent if configured
