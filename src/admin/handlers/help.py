"""Handler for tutor command - opens WebApp with documentation."""

from telegram import Update, WebAppInfo, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from src.admin.handlers.common import is_admin

HELP_URL = "https://tools.uspeshnyy.ru/UspInstaLeadMagnit/help"


async def tutor_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /tutor command - open help page in Telegram WebApp."""
    if not is_admin(update, context):
        await update.message.reply_text("Доступ запрещен.")
        return

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            text="📖 Открыть справку",
            web_app=WebAppInfo(url=HELP_URL)
        )]
    ])

    await update.message.reply_text(
        "Нажмите кнопку ниже, чтобы открыть полную справку по командам бота:",
        reply_markup=keyboard
    )
