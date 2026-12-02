import os
import logging
import datetime
import aiohttp
import feedparser
from dotenv import load_dotenv
from icalendar import Calendar
from openai import AsyncOpenAI
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "YOUR_OPENAI_API_KEY")
openai_client = AsyncOpenAI(api_key=OPENAI_API_KEY)

_raw_calendars = os.getenv("APPLE_CALENDAR_URLS", "")
APPLE_CALENDAR_URLS = [u.strip() for u in _raw_calendars.split(",") if u.strip()]

RSS_FEEDS = {
    "Gazeta.uz": "https://www.gazeta.uz/ru/rss/",
    "Kun.uz": "https://kun.uz/ru/news/rss",
    "Podrobno.uz": "https://podrobno.uz/rss/",
    "UzNews.uz": "https://uznews.uz/rss",
    "NOVA24.uz": "https://nova24.uz/feed/",
    "UPL.uz": "https://upl.uz/rss.xml",
    "Repost.uz": "https://repost.uz/rss",
    "Euronews": "https://ru.euronews.com/rss?format=mrss",
}


async def get_apple_calendar_events() -> str:
    """Fetch and parse today's events from configured iCloud/iCal feeds."""
    if not APPLE_CALENDAR_URLS:
        return "iCloud Calendar integration is not configured (APPLE_CALENDAR_URLS is empty)."

    events_list = []
    today = datetime.date.today()

    async with aiohttp.ClientSession() as session:
        for url in APPLE_CALENDAR_URLS:
            clean_url = url.replace("webcal://", "https://")
            try:
                async with session.get(clean_url, timeout=10) as resp:
                    if resp.status == 200:
                        cal_data = await resp.read()
                        cal = Calendar.from_ical(cal_data)

                        for event in cal.walk("VEVENT"):
                            start = event.get("dtstart").dt
                            summary = str(event.get("summary", "Untitled event"))

                            if isinstance(start, datetime.datetime):
                                event_date = start.date()
                                time_str = start.strftime("%H:%M")
                            else:
                                event_date = start
                                time_str = "All day"

                            if event_date == today:
                                events_list.append(f"• {time_str} — {summary}")
            except Exception as e:
                logger.warning(f"iCal fetch error: {e}")

    if events_list:
        return "Today's Apple Calendar schedule:\n" + "\n".join(events_list)
    return "No events scheduled in Apple Calendar for today."


async def get_rss_news() -> str:
    """Aggregate latest headlines from configured RSS feeds."""
    news_items = []

    async with aiohttp.ClientSession() as session:
        for source, url in RSS_FEEDS.items():
            try:
                async with session.get(url, timeout=5) as resp:
                    if resp.status == 200:
                        content = await resp.text()
                        feed = feedparser.parse(content)

                        for entry in feed.entries[:2]:
                            title = entry.get("title", "")
                            if title:
                                news_items.append(f"[{source}] {title}")
            except Exception as e:
                logger.warning(f"RSS fetch error ({source}): {e}")

    if news_items:
        return "Latest RSS headlines:\n" + "\n".join(news_items[:10])
    return "Unable to fetch RSS news at the moment."


async def get_gmail_updates() -> str:
    """Retrieve recent unread/inbox messages via Gmail API."""
    token_path = os.path.join(os.path.dirname(__file__), "token.json")
    if not os.path.exists(token_path):
        return "Gmail integration is not configured (missing token.json)."

    try:
        creds = Credentials.from_authorized_user_file(
            token_path, ["https://www.googleapis.com/auth/gmail.readonly"]
        )
        service = build("gmail", "v1", credentials=creds)

        results = service.users().messages().list(userId="me", maxResults=5).execute()
        messages = results.get("messages", [])

        if not messages:
            return "No new messages in Gmail."

        email_summaries = []
        for msg in messages:
            msg_data = service.users().messages().get(
                userId="me", id=msg["id"], format="full"
            ).execute()
            headers = msg_data.get("payload", {}).get("headers", [])

            subject = "No subject"
            sender = "Unknown sender"
            for h in headers:
                if h["name"].lower() == "subject":
                    subject = h["value"]
                if h["name"].lower() == "from":
                    sender = h["value"]

            snippet = msg_data.get("snippet", "")
            email_summaries.append(f"• From: {sender} | Subject: {subject}\n  Summary: {snippet}")

        return "Recent Gmail messages:\n" + "\n\n".join(email_summaries)

    except Exception as e:
        logger.error(f"Gmail API error: {e}")
        return "Unable to access Gmail."


async def get_morning_briefing() -> str:
    """Compile and summarize calendar, email, and news updates via OpenAI."""
    calendar_info = await get_apple_calendar_events()
    gmail_info = await get_gmail_updates()
    news_info = await get_rss_news()

    prompt = (
        "Compile a clear, concise, well-formatted Telegram daily briefing.\n\n"
        f"{calendar_info}\n\n"
        f"{gmail_info}\n\n"
        f"{news_info}\n\n"
        "Instructions: Highlight key calendar events, prioritize important emails, "
        "and summarize top local and world news headlines using clean formatting and emojis."
    )

    try:
        response = await openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are Frank, a personal AI assistant."},
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"Briefing generation error: {e}")
        return "An error occurred while generating the daily briefing."
