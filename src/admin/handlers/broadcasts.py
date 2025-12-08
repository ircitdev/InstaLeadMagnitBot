"""Handlers for broadcast management commands."""

from telegram import Update
from telegram.ext import ContextTypes

from src.admin.handlers.common import is_admin


async def list_broadcasts(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /broadcasts command - list all broadcasts."""
    if not is_admin(update, context):
        await update.message.reply_text("Доступ запрещен.")
        return

    repository = context.bot_data.get("repository")
    if not repository:
        await update.message.reply_text("Бот не инициализирован.")
        return

    broadcasts = await repository.get_all_broadcasts()

    if not broadcasts:
        await update.message.reply_text("Рассылки не найдены.")
        return

    status_icons = {
        "pending": "⏳",
        "in_progress": "▶️",
        "paused": "⏸",
        "completed": "✅",
        "cancelled": "❌",
    }

    text = "*Рассылки:*\n\n"
    for b in broadcasts[:10]:  # Show last 10
        icon = status_icons.get(b.status.value, "❓")
        progress = f"{b.sent_count}/{b.total_users}" if b.total_users > 0 else "0/0"
        text += f"{icon} *{b.id}.* {b.name}\n"
        text += f"   Сегмент: {b.segment_type.value}\n"
        text += f"   Прогресс: {progress} (ошибок: {b.failed_count})\n\n"

    await update.message.reply_text(text, parse_mode="Markdown")


async def create_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /broadcast command - create and start a new broadcast.

    Usage:
    /broadcast keyword <keyword_id> | <name> | <message>
    /broadcast followers <days> | <name> | <message>
    /broadcast all | <name> | <message>
    """
    if not is_admin(update, context):
        await update.message.reply_text("Доступ запрещен.")
        return

    broadcast_manager = context.bot_data.get("broadcast_manager")
    if not broadcast_manager:
        await update.message.reply_text("Менеджер рассылок не инициализирован.")
        return

    args = " ".join(context.args) if context.args else ""

    if not args:
        help_text = """*Создание рассылки:*

/broadcast keyword <id> | <имя> | <сообщение>
Отправить пользователям, комментировавшим с ключевым словом

/broadcast followers <дни> | <имя> | <сообщение>
Отправить новым подписчикам за последние N дней

/broadcast all | <имя> | <сообщение>
Отправить всем комментаторам

*Пример:*
/broadcast keyword 1 | Промо | Привет, {username}! Посмотри наше новое предложение!

*Переменные:*
{username} - будет заменено на имя пользователя
"""
        await update.message.reply_text(help_text, parse_mode="Markdown")
        return

    try:
        # Parse command
        parts = args.split("|")
        if len(parts) < 2:
            await update.message.reply_text("Неверный формат. Используйте: /broadcast <тип> | <имя> | <сообщение>")
            return

        segment_part = parts[0].strip()
        name = parts[1].strip() if len(parts) > 1 else "Рассылка"
        message = parts[2].strip() if len(parts) > 2 else parts[1].strip()

        # Determine segment type
        segment_words = segment_part.split()
        segment_type = segment_words[0].lower()
        segment_filter = segment_words[1] if len(segment_words) > 1 else None

        if segment_type == "keyword":
            if not segment_filter:
                await update.message.reply_text("Укажите ID ключевого слова: /broadcast keyword <id> | ...")
                return
            segment_type = "keyword_commenters"
        elif segment_type == "followers":
            segment_type = "new_followers"
            segment_filter = segment_filter or "7"
        elif segment_type == "all":
            segment_type = "all_commenters"
            segment_filter = None
        else:
            await update.message.reply_text("Неизвестный тип сегмента. Используйте: keyword, followers или all")
            return

        # Create and start broadcast
        await update.message.reply_text(f"Создание рассылки '{name}'...")

        broadcast_id = await broadcast_manager.create_and_start_broadcast(
            name=name,
            message=message,
            segment_type=segment_type,
            segment_filter=segment_filter,
        )

        if broadcast_id:
            await update.message.reply_text(
                f"✅ Рассылка #{broadcast_id} запущена!\n"
                f"Используйте /broadcast\\_status {broadcast_id} для проверки прогресса."
            )
        else:
            await update.message.reply_text("❌ Не удалось создать рассылку. Пользователи для этого сегмента не найдены.")

    except Exception as e:
        await update.message.reply_text(f"Ошибка: {e}")


async def broadcast_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /broadcast_status <id> - get broadcast status."""
    if not is_admin(update, context):
        await update.message.reply_text("Доступ запрещен.")
        return

    repository = context.bot_data.get("repository")
    if not repository:
        await update.message.reply_text("Бот не инициализирован.")
        return

    if not context.args:
        await update.message.reply_text("Использование: /broadcast\\_status <id>")
        return

    try:
        broadcast_id = int(context.args[0])
        broadcast = await repository.get_broadcast(broadcast_id)

        if not broadcast:
            await update.message.reply_text(f"Рассылка #{broadcast_id} не найдена.")
            return

        status_icons = {
            "pending": "⏳ Ожидает",
            "in_progress": "▶️ В процессе",
            "paused": "⏸ Приостановлена",
            "completed": "✅ Завершена",
            "cancelled": "❌ Отменена",
        }

        progress_pct = (
            (broadcast.sent_count / broadcast.total_users * 100)
            if broadcast.total_users > 0
            else 0
        )

        text = f"""*Рассылка #{broadcast.id}*

Название: {broadcast.name}
Статус: {status_icons.get(broadcast.status.value, broadcast.status.value)}
Сегмент: {broadcast.segment_type.value}
Фильтр: {broadcast.segment_filter or 'Н/Д'}

*Прогресс:*
Всего: {broadcast.total_users}
Отправлено: {broadcast.sent_count} ({progress_pct:.1f}%)
Ошибок: {broadcast.failed_count}
Осталось: {broadcast.total_users - broadcast.sent_count - broadcast.failed_count}

Создана: {broadcast.created_at.strftime('%Y-%m-%d %H:%M')}
"""
        if broadcast.started_at:
            text += f"Запущена: {broadcast.started_at.strftime('%Y-%m-%d %H:%M')}\n"
        if broadcast.completed_at:
            text += f"Завершена: {broadcast.completed_at.strftime('%Y-%m-%d %H:%M')}\n"

        await update.message.reply_text(text, parse_mode="Markdown")

    except ValueError:
        await update.message.reply_text("Неверный ID рассылки.")


async def pause_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /pause_broadcast <id> - pause a broadcast."""
    if not is_admin(update, context):
        await update.message.reply_text("Доступ запрещен.")
        return

    broadcast_manager = context.bot_data.get("broadcast_manager")
    if not broadcast_manager:
        await update.message.reply_text("Менеджер рассылок не инициализирован.")
        return

    if not context.args:
        await update.message.reply_text("Использование: /pause\\_broadcast <id>")
        return

    try:
        broadcast_id = int(context.args[0])
        success = await broadcast_manager.pause_broadcast(broadcast_id)

        if success:
            await update.message.reply_text(f"⏸ Рассылка #{broadcast_id} приостановлена.")
        else:
            await update.message.reply_text(f"Не удалось приостановить рассылку #{broadcast_id}.")

    except ValueError:
        await update.message.reply_text("Неверный ID рассылки.")


async def resume_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /resume_broadcast <id> - resume a paused broadcast."""
    if not is_admin(update, context):
        await update.message.reply_text("Доступ запрещен.")
        return

    broadcast_manager = context.bot_data.get("broadcast_manager")
    if not broadcast_manager:
        await update.message.reply_text("Менеджер рассылок не инициализирован.")
        return

    if not context.args:
        await update.message.reply_text("Использование: /resume\\_broadcast <id>")
        return

    try:
        broadcast_id = int(context.args[0])
        success = await broadcast_manager.resume_broadcast(broadcast_id)

        if success:
            await update.message.reply_text(f"▶️ Рассылка #{broadcast_id} возобновлена.")
        else:
            await update.message.reply_text(f"Не удалось возобновить рассылку #{broadcast_id}.")

    except ValueError:
        await update.message.reply_text("Неверный ID рассылки.")


async def cancel_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /cancel_broadcast <id> - cancel a broadcast."""
    if not is_admin(update, context):
        await update.message.reply_text("Доступ запрещен.")
        return

    broadcast_manager = context.bot_data.get("broadcast_manager")
    if not broadcast_manager:
        await update.message.reply_text("Менеджер рассылок не инициализирован.")
        return

    if not context.args:
        await update.message.reply_text("Использование: /cancel\\_broadcast <id>")
        return

    try:
        broadcast_id = int(context.args[0])
        success = await broadcast_manager.cancel_broadcast(broadcast_id)

        if success:
            await update.message.reply_text(f"❌ Рассылка #{broadcast_id} отменена.")
        else:
            await update.message.reply_text(f"Не удалось отменить рассылку #{broadcast_id}.")

    except ValueError:
        await update.message.reply_text("Неверный ID рассылки.")


async def list_segments(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /segments command - show available segments with user counts."""
    if not is_admin(update, context):
        await update.message.reply_text("Доступ запрещен.")
        return

    repository = context.bot_data.get("repository")
    if not repository:
        await update.message.reply_text("Бот не инициализирован.")
        return

    # Get counts
    all_commenters = await repository.get_all_commenters()
    recent_followers = await repository.get_recent_followers(7)
    keywords = await repository.get_all_keywords()

    text = "*Доступные сегменты:*\n\n"

    text += f"*Все комментаторы:* {len(all_commenters)} пользователей\n"
    text += f"*Новые подписчики (7 дней):* {len(recent_followers)} пользователей\n\n"

    text += "*По ключевым словам:*\n"
    for kw in keywords[:10]:
        users = await repository.get_users_by_keyword(kw.id)
        text += f"  {kw.id}. {kw.word}: {len(users)} пользователей\n"

    text += "\n*Использование:*\n"
    text += "/broadcast keyword <id> | имя | сообщение\n"
    text += "/broadcast followers <дни> | имя | сообщение\n"
    text += "/broadcast all | имя | сообщение\n"

    await update.message.reply_text(text, parse_mode="Markdown")
