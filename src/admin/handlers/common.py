"""Common handlers for start and status commands."""

from telegram import Update
from telegram.ext import ContextTypes


def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Check if user is admin.

    Args:
        update: Telegram update
        context: Bot context

    Returns:
        True if user is admin
    """
    admin_ids = context.bot_data.get("admin_ids", [])
    return update.effective_user.id in admin_ids


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command."""
    if not is_admin(update, context):
        await update.message.reply_text("Access denied.")
        return

    welcome_text = """
*InstaLeadMagnitBot - Панель управления*

*Посты:*
/posts - Список отслеживаемых постов
/add\\_post <url> - Добавить пост
/remove\\_post <id> - Удалить пост

*Ключевые слова:*
/keywords - Список ключевых слов
/add\\_keyword <слово> - Добавить слово
/remove\\_keyword <id> - Удалить слово

*Шаблоны сообщений:*
/templates - Список шаблонов
/add\\_template <имя> | <текст> - Создать шаблон

*Правила:*
/rules - Список правил
/add\\_rule <keyword\\_id> <template\\_id> [post\\_id]
/toggle\\_rule <id> - Вкл/выкл правило

*Приветствия (новые подписчики):*
/welcome - Настройки
/set\\_welcome <текст> - Установить сообщение
/toggle\\_welcome - Вкл/выкл

*Рассылки (массовые DM):*
/broadcasts - Список рассылок
/segments - Сегменты с количеством
/broadcast <тип> | <имя> | <сообщение>
/broadcast\\_status <id> - Прогресс рассылки
/pause\\_broadcast <id> - Пауза
/resume\\_broadcast <id> - Продолжить
/cancel\\_broadcast <id> - Отменить

*Управление:*
/status - Статус бота
/pause - Приостановить
/resume - Возобновить
"""
    await update.message.reply_text(welcome_text, parse_mode="Markdown")


async def status_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /status command."""
    if not is_admin(update, context):
        await update.message.reply_text("Access denied.")
        return

    repository = context.bot_data.get("repository")
    messenger = context.bot_data.get("messenger")
    monitor = context.bot_data.get("monitor")

    if not repository:
        await update.message.reply_text("Bot not initialized.")
        return

    stats = await repository.get_stats()

    # Determine bot state
    is_paused = False
    if monitor:
        is_paused = monitor.is_paused

    queue_size = messenger.queue_size if messenger else 0

    status_emoji = "Приостановлен" if is_paused else "Работает"

    status_text = f"""
*Статус бота*

Состояние: {status_emoji}

*Статистика:*
- Постов отслеживается: {stats['active_posts']} / {stats['total_posts']}
- Ключевых слов: {stats['total_keywords']}
- Шаблонов: {stats['total_templates']}
- Правил: {stats['total_rules']}
- Комментариев обработано: {stats['total_comments_processed']}
- Сообщений отправлено: {stats['total_sent']}
- Отправлено за час: {stats['sent_last_hour']}

В очереди: {queue_size}
"""
    await update.message.reply_text(status_text, parse_mode="Markdown")
