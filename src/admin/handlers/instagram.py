"""Handler for Instagram session management."""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler

from src.admin.handlers.common import is_admin


async def instahow_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /instahow command - check Instagram connection status."""
    if not is_admin(update, context):
        await update.message.reply_text("Доступ запрещен.")
        return

    await update.message.reply_text("🔄 Проверяю подключение к Instagram...")

    # Get Instagram client from monitor
    monitor = context.bot_data.get("monitor")
    if not monitor or not monitor._client:
        await update.message.reply_text("❌ Instagram клиент не инициализирован")
        return

    client = monitor._client
    is_valid, status_msg = await client.check_session_valid()

    if is_valid:
        await update.message.reply_text(status_msg)
    else:
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 Пересоздать сессию", callback_data="insta_recreate_session")]
        ])
        await update.message.reply_text(status_msg, reply_markup=keyboard)


async def recreate_session_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle callback for session recreation."""
    query = update.callback_query
    await query.answer()

    if not is_admin(update, context):
        await query.edit_message_text("Доступ запрещен.")
        return

    await query.edit_message_text("🔄 Пересоздаю сессию Instagram...\n⏳ Это может занять до 30 секунд...")

    # Get Instagram client
    monitor = context.bot_data.get("monitor")
    if not monitor or not monitor._client:
        await query.edit_message_text("❌ Instagram клиент не инициализирован")
        return

    client = monitor._client
    success, status_msg = await client.recreate_session()

    if success:
        await query.edit_message_text(status_msg)
    else:
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 Попробовать снова", callback_data="insta_recreate_session")]
        ])
        await query.edit_message_text(status_msg, reply_markup=keyboard)


def get_instagram_handlers():
    """Get Instagram-related callback handlers."""
    return [
        CallbackQueryHandler(recreate_session_callback, pattern="^insta_recreate_session$"),
    ]
