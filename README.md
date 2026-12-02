# Frank AI Assistant (Telegram Bot)

An asynchronous personal AI assistant for Telegram built with **Python** and **aiogram 3**, integrating **OpenAI (`gpt-4o-mini`)**, **Gmail API**, **iCloud Calendar (iCal)**, real-time weather, OpenStreetMap geocoding, web search, and RSS news aggregation.

## Key Features
* **Scheduled Daily Briefings:** Automated morning, afternoon, and evening digests (`07:30`, `14:00`, `20:00`) combining today's calendar schedule, recent Gmail messages, and top RSS headlines.
* **Context-Aware Q&A:** Answers user queries enriched with live weather data (**Open-Meteo**), local map lookups (**OpenStreetMap Nominatim**), and **DuckDuckGo**) search results.
* **System Health Monitoring:** Background task tracking host battery status with low-battery alerts and optional **UptimeRobot**) heartbeat pings.

## Tech Stack
* **Framework:** Python 3.10+, `aiogram` 3, `APScheduler`, `aiohttp`
* **AI & Search:** OpenAI API (`gpt-4o-mini`), `duckduckgo-search`
* **Integrations:** Google Gmail API (`google-api-python-client`), `icalendar`, `feedparser`, `psutil`

## Setup & Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/Bakha-i/Frank-AI-Assistant.git
   cd Frank-AI-Assistant
   ```
2. Create a virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Configure environment variables:
   ```bash
   cp .env.example .env
   ```
   Fill in your `BOT_TOKEN`, `ADMIN_CHAT_ID`, and `OPENAI_API_KEY`°`inside `.env`. *(Optional: place your Google OAuth `token.json` in the root directory to enable Gmail summaries.)*
4. Run the bot:
   ```bash
   python bot.py
   ```
