# Frank AI Assistant (Python / Telegram Bot)

An asynchronous personal AI assistant built with **Python 3.10+** and **aiogram 3**, featuring OpenAI integration (`gpt-4o-mini`), automated daily briefings, email and calendar management, real-time web search, and system health monitoring.

## Key Features

- **Scheduled Daily Briefings:** Automated morning, afternoon, and evening digests (07:30, 14:00, 20:00) combining Gmail messages, iCloud Calendar events, and RSS news headlines.
- **Context-Aware AI Assistant:** Generates responses enriched with real-time weather data (Open-Meteo), geocoding (OpenStreetMap Nominatim), and DuckDuckGo search results.
- **System Health Monitoring:** Tracks host battery status, sends low-battery alerts, and supports optional UptimeRobot heartbeat monitoring.
- **Asynchronous Architecture:** Handles user requests and scheduled background tasks using `asyncio`, `aiohttp`, and `APScheduler`.

## Tech Stack

- **Core:** Python 3.10+, aiogram 3, aiohttp, APScheduler.
- **AI & Search:** OpenAI API (`gpt-4o-mini`), DuckDuckGo Search.
- **Integrations:** Gmail API, iCloud Calendar (iCal), Open-Meteo, OpenStreetMap, RSS.
- **System Monitoring:** psutil, UptimeRobot.

## How to Run

Clone the repository:

```bash
git clone https://github.com/Bakha-i/Frank-AI-Assistant.git
cd Frank-AI-Assistant
```

Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Configure environment variables:

```bash
cp .env.example .env
```

Set `BOT_TOKEN`, `ADMIN_CHAT_ID`, and `OPENAI_API_KEY` in `.env`. Optionally, add your Google OAuth `token.json` to enable Gmail integration.

Start the bot:

```bash
python bot.py
```
