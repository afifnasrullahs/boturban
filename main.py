import asyncio

from telegram.ext import ApplicationBuilder

from app.config import BOT_TOKEN
from app.handlers.commands import register_handlers
from app.services.spreadsheet import get_sheet


def main():
    sheet = get_sheet()
    application = ApplicationBuilder().token(BOT_TOKEN).build()
    register_handlers(application, sheet)
    try:
        asyncio.get_event_loop()
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())
    application.run_polling()


if __name__ == "__main__":
    main()
