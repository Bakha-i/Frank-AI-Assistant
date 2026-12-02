import asyncio
import logging
import os
import aiohttp
import psutil
from dotenv import load_dotenv
from duckduckgo_search import DDGS
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from services import get_morning_briefing, openai_client

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "0"))
UPTIMEROBOT_URL = os.getenv("UPTIMEROBOT_URL", "")
CITY_NAME = os.getenv("CITY_NAME", "Tashkent")
CITY_LAT = os.getenv("CITY_LAT", "41.2995")
CITY_LON = os.getenv("CITY_LON", "69.2401")
TIMEZONE = os.getenv("TIMEZONE", "Asia/Tashkent")

bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
dp = Dispatcher()

battery_alert_sent = False


async def get_weather() -> str:
    """Fetch current weather conditions via Open-Meteo API,"""
    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={CITY_LAT}&longitude={CITY_LON}&current_weather=true"
        )
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    current = data.get("current_weather", {})
                    temp = current.get("temperature")
                    wind = current.get("windspeed")
                    return f"Current weather in {CITY_NAME}: {temp} ³, wind speed: {wind} km/h."
    except Exception as e:
        logger.warning(f"Weather fetch error: {e}")
    return "Weather data is temporarily unavailable."


async def monitor_battery():
    """Background health check: ping UptimeRobot and monitor host battery level."""
    global battery_alert_sent

    while True:
        try:
            if UPTIMEROBOT_URL:
                async with aiohttp.ClientSession() as session:
                    await session.get(UPTIMEROBOT_URL, timeout=10)

            battery = psutil.sensors_battery()
            if battery and ADMIN_CHAT_ID:
                percent = battery.percent
                power_plugged = battery.power_plugged

                if percent <= 30 and not power_plugged:
                    if not battery_alert_sent:
                        await bot.send_message(
                            chat_id=ADMIN_CHAT_ID,
                            text=(
                                f"🪫 <b>Low Battery Warning!</b>\n\n"
                                f"Remaining: <b>{percent}%</b>\n"
                                f"Please connect the host machine to power to prevent downtime."
                            )
                        )
                        battery_alert_sent = True
                elif power_plugged or percent > 30:
                    battery_alert_sent = False

        except Exception as e:
            logger.warning(f"Battery/heartbeat check error: {e}")

        await asyncio.sleep(300)


async def send_scheduled_briefing():
    """Send automated daily digest to the configured chat ID."""
    if not ADMIN_CHAT_ID:
        logger.warning("ADMIN_CHAT_ID is not set; skipping scheduled briefing.")
        return

    try:
        logger.info("Sending scheduled briefing...")
        briefing = await get_morning_briefing()
        await bot.send_message(chat_id=ADMIN_CHAT_ID, text=briefing)
    except Exception as e:
        logger.error(f"Scheduled briefing error: {e}")


async def search_osm_place(query: str) -> str:
    """Search local points of interest and addresses via OpenStreetMap Nominatim."""
    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": f"{query}, {CITY_NAME}",
            "format": "json",
            "addressdetails": 1,
            "limit": 1
        }
        headers = {"User-Agent": "FrankAssistantBot/1.0"}

        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, headers=headers, timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data:
                        place = data[0]
                        display_name = place.get("display_name", "")
                        place_type = place.get("type", "")
                        return f"OpenStreetMap data:\nLocation: {display_name}\nType: {place_type}"
    except Exception as e:
        logger.warning(f"OSM lookup error: {e}")
    return ""


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "Hi! I'm <b>Frank</b> — your personal AI assistant.\n\n"
        "• Automated daily briefings at <b>07:30</b>, <b>14:00</b>, and <b>20:00</b>.\n"
        "• Use /briefing to get an instant digest, or ask me anything!"
    )


@dp.message(Command("briefing"))
async def cmd_briefing(message: types.Message):
    await message.answer("⏰ Compiling your briefing...")
    briefing = await get_morning_briefing()
    await message.answer(briefing)


@dp.message()
async def handle_chat_and_briefing(message: types.Message):
    if not message.text:
        return

    text_lower = message.text.lower().strip()

    if text_lower in {"briefing", "digest", "сводка", "брифинг"}:
        await message.answer("⏳ Compiling your briefing...")
        briefing = await get_morning_briefing()
        await message.answer(briefing)
        return

    try:
        await bot.send_chat_action(chat_id=message.chat.id, action="typing")

        weather_info = await get_weather()
        map_info = await search_osm_place(message.text)

        search_results = ""
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(f"{message.text} {CITY_NAME}", max_results=3))
                if results:
                    search_results = "\n".join([f"- {r['title']}: {r['body']}" for r in results])
        except Exception as search_err:
            logger.warning(f"DuckDuckGo search error: {search_err}")

        prompt = (
            f"User query: {message.text}\n\n"
            f"{weather_info}\n\n"
            f"{map_info}\n\n"
            f"Web search context:\n{search_results if search_results else 'No additional web results'}\n\n"
            f"Instructions: You are Frank, a concise and helpful personal AI assistant "
            f"familiar with {CITY_NAME}. Respond clearly and directly in the user's language."
        )

        response = await openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are Frank, a personal AI assistant."},
                {"role": "user", "content": prompt}
            ]
        )
        await message.answer(response.choices[0].message.content)

    except Exception as e:
        logger.error(f"Message handling error: {e}")
        await message.answer("An error occurred while processing your request.")


async def main():
    logger.info("Starting Frank AI Assistant...")

    scheduler = AsyncIOScheduler(timezone=TIMEZONE)
    scheduler.add_job(send_scheduled_briefing, "cron", hour=7, minute=30)
    scheduler.add_job(send_scheduled_briefing, "cron", hour=14, minute=0)
    scheduler.add_job(send_scheduled_briefing, "cron", hour=20, minute=0)
    scheduler.start()

    asyncio.create_task(monitor_battery())

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
