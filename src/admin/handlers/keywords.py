"""Handlers for keyword management commands."""

from telegram import Update
from telegram.ext import ContextTypes

from src.admin.handlers.common import is_admin


async def list_keywords(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /keywords command - list all keywords."""
    if not is_admin(update, context):
        await update.message.reply_text("Доступ запрещен.")
        return

    repository = context.bot_data.get("repository")
    keywords = await repository.get_all_keywords()

    if not keywords:
        await update.message.reply_text("Ключевые слова пока не добавлены.")
        return

    text = "*Ключевые слова:*\n\n"
    for kw in keywords:
        status = "[ВКЛ]" if kw.is_active else "[ВЫКЛ]"
        text += f"{status} ID: {kw.id}\n"
        text += f"   Слово: `{kw.word}`\n"
        text += f"   Тип: {kw.match_type.value}\n\n"

    await update.message.reply_text(text, parse_mode="Markdown")


async def add_keyword(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /add_keyword command - add new keyword.

    Usage: /add_keyword <word> [match_type]
    Match types: exact, contains (default), regex
    """
    if not is_admin(update, context):
        await update.message.reply_text("Доступ запрещен.")
        return

    if not context.args:
        await update.message.reply_text(
            "Использование: /add\\_keyword <слово> [тип]\n"
            "Типы: exact (точное), contains (содержит), regex",
            parse_mode="Markdown",
        )
        return

    word = context.args[0].lower()
    match_type = context.args[1].lower() if len(context.args) > 1 else "contains"

    if match_type not in ("exact", "contains", "regex"):
        await update.message.reply_text("Неверный тип. Используйте: exact, contains, regex")
        return

    repository = context.bot_data.get("repository")

    # Check for duplicate
    existing = await repository.get_keyword_by_word(word)
    if existing:
        await update.message.reply_text(f"Ключевое слово уже существует (ID: {existing.id})")
        return

    # Invalidate matcher cache
    matcher = context.bot_data.get("matcher")
    if matcher:
        matcher.invalidate_cache()

    keyword = await repository.add_keyword(word, match_type)
    await update.message.reply_text(
        f"Ключевое слово добавлено (ID: {keyword.id})\nСлово: `{keyword.word}`\nТип: {match_type}",
        parse_mode="Markdown",
    )


async def remove_keyword(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /remove_keyword command - toggle keyword."""
    if not is_admin(update, context):
        await update.message.reply_text("Доступ запрещен.")
        return

    if not context.args:
        await update.message.reply_text("Использование: /remove\\_keyword <id>", parse_mode="Markdown")
        return

    try:
        keyword_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID должен быть числом.")
        return

    repository = context.bot_data.get("repository")
    result = await repository.toggle_keyword(keyword_id)

    # Invalidate matcher cache
    matcher = context.bot_data.get("matcher")
    if matcher:
        matcher.invalidate_cache()

    if result is not None:
        status = "активировано" if result else "деактивировано"
        await update.message.reply_text(f"Ключевое слово {keyword_id} {status}")
    else:
        await update.message.reply_text("Ключевое слово не найдено.")
