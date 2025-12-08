"""Menu handler with inline buttons for simplified bot control."""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import ContextTypes, CallbackQueryHandler

from src.admin.handlers.common import is_admin

HELP_URL = "https://tools.uspeshnyy.ru/UspInstaLeadMagnit/help"


def get_main_menu() -> InlineKeyboardMarkup:
    """Create main menu keyboard."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📊 Статус", callback_data="menu_status"),
            InlineKeyboardButton("📝 Посты", callback_data="menu_posts"),
        ],
        [
            InlineKeyboardButton("🔑 Слова", callback_data="menu_keywords"),
            InlineKeyboardButton("📋 Шаблоны", callback_data="menu_templates"),
        ],
        [
            InlineKeyboardButton("⚙️ Правила", callback_data="menu_rules"),
            InlineKeyboardButton("👋 Приветствие", callback_data="menu_welcome"),
        ],
        [
            InlineKeyboardButton("📢 Рассылки", callback_data="menu_broadcasts"),
            InlineKeyboardButton("📖 Справка", web_app=WebAppInfo(url=HELP_URL)),
        ],
    ])


def get_back_button() -> InlineKeyboardMarkup:
    """Create back to menu button."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("« Назад в меню", callback_data="menu_back")]
    ])


def get_posts_menu() -> InlineKeyboardMarkup:
    """Create posts submenu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 Список постов", callback_data="posts_list")],
        [InlineKeyboardButton("➕ Добавить пост", callback_data="posts_add")],
        [InlineKeyboardButton("« Назад", callback_data="menu_back")],
    ])


def get_keywords_menu() -> InlineKeyboardMarkup:
    """Create keywords submenu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 Список слов", callback_data="keywords_list")],
        [InlineKeyboardButton("➕ Добавить слово", callback_data="keywords_add")],
        [InlineKeyboardButton("« Назад", callback_data="menu_back")],
    ])


def get_templates_menu() -> InlineKeyboardMarkup:
    """Create templates submenu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 Список шаблонов", callback_data="templates_list")],
        [InlineKeyboardButton("➕ Создать шаблон", callback_data="templates_add")],
        [InlineKeyboardButton("« Назад", callback_data="menu_back")],
    ])


def get_rules_menu() -> InlineKeyboardMarkup:
    """Create rules submenu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 Список правил", callback_data="rules_list")],
        [InlineKeyboardButton("➕ Создать правило", callback_data="rules_add")],
        [InlineKeyboardButton("« Назад", callback_data="menu_back")],
    ])


def get_welcome_menu(is_enabled: bool) -> InlineKeyboardMarkup:
    """Create welcome submenu."""
    toggle_text = "🔴 Выключить" if is_enabled else "🟢 Включить"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 Текущие настройки", callback_data="welcome_status")],
        [InlineKeyboardButton("✏️ Изменить текст", callback_data="welcome_set")],
        [InlineKeyboardButton(toggle_text, callback_data="welcome_toggle")],
        [InlineKeyboardButton("« Назад", callback_data="menu_back")],
    ])


def get_broadcasts_menu() -> InlineKeyboardMarkup:
    """Create broadcasts submenu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 Список рассылок", callback_data="broadcasts_list")],
        [InlineKeyboardButton("👥 Сегменты", callback_data="broadcasts_segments")],
        [InlineKeyboardButton("➕ Создать рассылку", callback_data="broadcasts_create")],
        [InlineKeyboardButton("« Назад", callback_data="menu_back")],
    ])


def get_control_buttons(is_paused: bool) -> InlineKeyboardMarkup:
    """Create control buttons based on bot state."""
    if is_paused:
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("▶️ Возобновить работу", callback_data="control_resume")],
            [InlineKeyboardButton("« Назад", callback_data="menu_back")],
        ])
    else:
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("⏸ Приостановить", callback_data="control_pause")],
            [InlineKeyboardButton("« Назад", callback_data="menu_back")],
        ])


async def start_menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command - show main menu."""
    if not is_admin(update, context):
        await update.message.reply_text("Доступ запрещен.")
        return

    await update.message.reply_text(
        "🤖 *InstaLeadMagnitBot*\n\nВыберите раздел:",
        parse_mode="Markdown",
        reply_markup=get_main_menu()
    )


async def menu_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle all menu callback queries."""
    query = update.callback_query
    await query.answer()

    if not is_admin(update, context):
        await query.edit_message_text("Доступ запрещен.")
        return

    data = query.data
    repository = context.bot_data.get("repository")
    monitor = context.bot_data.get("monitor")
    messenger = context.bot_data.get("messenger")

    # Main menu navigation
    if data == "menu_back":
        await query.edit_message_text(
            "🤖 *InstaLeadMagnitBot*\n\nВыберите раздел:",
            parse_mode="Markdown",
            reply_markup=get_main_menu()
        )

    # STATUS
    elif data == "menu_status":
        await show_status(query, repository, monitor, messenger)

    # POSTS
    elif data == "menu_posts":
        await query.edit_message_text(
            "📝 *Управление постами*\n\nВыберите действие:",
            parse_mode="Markdown",
            reply_markup=get_posts_menu()
        )
    elif data == "posts_list":
        await show_posts_list(query, repository)
    elif data == "posts_add":
        await query.edit_message_text(
            "📝 *Добавление поста*\n\n"
            "Отправьте команду:\n"
            "`/add_post <url>`\n\n"
            "Пример:\n"
            "`/add_post https://instagram.com/p/ABC123`",
            parse_mode="Markdown",
            reply_markup=get_back_button()
        )

    # KEYWORDS
    elif data == "menu_keywords":
        await query.edit_message_text(
            "🔑 *Ключевые слова*\n\nВыберите действие:",
            parse_mode="Markdown",
            reply_markup=get_keywords_menu()
        )
    elif data == "keywords_list":
        await show_keywords_list(query, repository)
    elif data == "keywords_add":
        await query.edit_message_text(
            "🔑 *Добавление ключевого слова*\n\n"
            "Отправьте команду:\n"
            "`/add_keyword <слово> [тип]`\n\n"
            "Типы: exact, contains, regex\n\n"
            "Примеры:\n"
            "`/add_keyword ГАЙД` - точное совпадение\n"
            "`/add_keyword прайс contains` - содержит",
            parse_mode="Markdown",
            reply_markup=get_back_button()
        )

    # TEMPLATES
    elif data == "menu_templates":
        await query.edit_message_text(
            "📋 *Шаблоны сообщений*\n\nВыберите действие:",
            parse_mode="Markdown",
            reply_markup=get_templates_menu()
        )
    elif data == "templates_list":
        await show_templates_list(query, repository)
    elif data == "templates_add":
        await query.edit_message_text(
            "📋 *Создание шаблона*\n\n"
            "Отправьте команду:\n"
            "`/add_template <имя> | <текст>`\n\n"
            "Переменные:\n"
            "• {username} - имя пользователя\n"
            "• {post_url} - ссылка на пост\n"
            "• {keyword} - ключевое слово\n\n"
            "Пример:\n"
            "`/add_template Приветствие | Привет, {username}! Держи гайд: link.com`",
            parse_mode="Markdown",
            reply_markup=get_back_button()
        )

    # RULES
    elif data == "menu_rules":
        await query.edit_message_text(
            "⚙️ *Правила автоответов*\n\nВыберите действие:",
            parse_mode="Markdown",
            reply_markup=get_rules_menu()
        )
    elif data == "rules_list":
        await show_rules_list(query, repository)
    elif data == "rules_add":
        await query.edit_message_text(
            "⚙️ *Создание правила*\n\n"
            "Отправьте команду:\n"
            "`/add_rule <keyword_id> <template_id> [post_id]`\n\n"
            "Пример:\n"
            "`/add_rule 1 1` - для всех постов\n"
            "`/add_rule 1 1 2` - только для поста #2",
            parse_mode="Markdown",
            reply_markup=get_back_button()
        )

    # WELCOME
    elif data == "menu_welcome":
        settings = await repository.get_welcome_settings() if repository else None
        is_enabled = settings.is_enabled if settings else False
        await query.edit_message_text(
            "👋 *Приветствие новых подписчиков*\n\nВыберите действие:",
            parse_mode="Markdown",
            reply_markup=get_welcome_menu(is_enabled)
        )
    elif data == "welcome_status":
        await show_welcome_status(query, repository)
    elif data == "welcome_set":
        await query.edit_message_text(
            "👋 *Установка приветствия*\n\n"
            "Отправьте команду:\n"
            "`/set_welcome <текст>`\n\n"
            "Переменные: {username}\n\n"
            "Пример:\n"
            "`/set_welcome Привет, {username}! Спасибо за подписку!`",
            parse_mode="Markdown",
            reply_markup=get_back_button()
        )
    elif data == "welcome_toggle":
        await toggle_welcome(query, repository)

    # BROADCASTS
    elif data == "menu_broadcasts":
        await query.edit_message_text(
            "📢 *Массовые рассылки*\n\nВыберите действие:",
            parse_mode="Markdown",
            reply_markup=get_broadcasts_menu()
        )
    elif data == "broadcasts_list":
        await show_broadcasts_list(query, repository)
    elif data == "broadcasts_segments":
        await show_segments(query, repository)
    elif data == "broadcasts_create":
        await query.edit_message_text(
            "📢 *Создание рассылки*\n\n"
            "Отправьте команду:\n"
            "`/broadcast <тип> | <имя> | <сообщение>`\n\n"
            "Типы:\n"
            "• `keyword <id>` - комментаторы по слову\n"
            "• `followers <дни>` - новые подписчики\n"
            "• `all` - все комментаторы\n\n"
            "Пример:\n"
            "`/broadcast keyword 1 | Промо | Привет, {username}!`",
            parse_mode="Markdown",
            reply_markup=get_back_button()
        )

    # CONTROL
    elif data == "control_pause":
        if monitor:
            monitor.pause()
        if messenger:
            messenger.pause()
        await query.edit_message_text(
            "⏸ *Бот приостановлен*\n\n"
            "Мониторинг и отправка сообщений остановлены.",
            parse_mode="Markdown",
            reply_markup=get_control_buttons(True)
        )
    elif data == "control_resume":
        if monitor:
            monitor.resume()
        if messenger:
            messenger.resume()
        await query.edit_message_text(
            "▶️ *Бот возобновлен*\n\n"
            "Мониторинг и отправка сообщений активны.",
            parse_mode="Markdown",
            reply_markup=get_control_buttons(False)
        )


async def show_status(query, repository, monitor, messenger) -> None:
    """Show bot status."""
    if not repository:
        await query.edit_message_text("Бот не инициализирован.", reply_markup=get_back_button())
        return

    stats = await repository.get_stats()
    is_paused = monitor.is_paused if monitor else False
    queue_size = messenger.queue_size if messenger else 0

    status_text = f"""📊 *Статус бота*

{'⏸ Приостановлен' if is_paused else '▶️ Работает'}

*Статистика:*
• Постов: {stats['active_posts']} / {stats['total_posts']}
• Ключевых слов: {stats['total_keywords']}
• Шаблонов: {stats['total_templates']}
• Правил: {stats['total_rules']}
• Обработано: {stats['total_comments_processed']}
• Отправлено: {stats['total_sent']}
• За час: {stats['sent_last_hour']}
• В очереди: {queue_size}"""

    await query.edit_message_text(
        status_text,
        parse_mode="Markdown",
        reply_markup=get_control_buttons(is_paused)
    )


async def show_posts_list(query, repository) -> None:
    """Show posts list."""
    if not repository:
        await query.edit_message_text("Бот не инициализирован.", reply_markup=get_back_button())
        return

    posts = await repository.get_all_posts()
    if not posts:
        await query.edit_message_text(
            "📝 *Посты*\n\nСписок пуст.\n\nДобавьте пост командой:\n`/add_post <url>`",
            parse_mode="Markdown",
            reply_markup=get_back_button()
        )
        return

    text = "📝 *Посты:*\n\n"
    for p in posts[:10]:
        status = "✅" if p.is_active else "❌"
        text += f"{status} *{p.id}.* `{p.shortcode}`\n"

    text += "\n`/remove_post <id>` - удалить"

    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=get_back_button())


async def show_keywords_list(query, repository) -> None:
    """Show keywords list."""
    if not repository:
        await query.edit_message_text("Бот не инициализирован.", reply_markup=get_back_button())
        return

    keywords = await repository.get_all_keywords()
    if not keywords:
        await query.edit_message_text(
            "🔑 *Ключевые слова*\n\nСписок пуст.\n\nДобавьте слово командой:\n`/add_keyword <слово>`",
            parse_mode="Markdown",
            reply_markup=get_back_button()
        )
        return

    text = "🔑 *Ключевые слова:*\n\n"
    for kw in keywords[:15]:
        status = "✅" if kw.is_active else "❌"
        text += f"{status} *{kw.id}.* {kw.word} ({kw.match_type.value})\n"

    text += "\n`/remove_keyword <id>` - удалить"

    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=get_back_button())


async def show_templates_list(query, repository) -> None:
    """Show templates list."""
    if not repository:
        await query.edit_message_text("Бот не инициализирован.", reply_markup=get_back_button())
        return

    templates = await repository.get_all_templates()
    if not templates:
        await query.edit_message_text(
            "📋 *Шаблоны*\n\nСписок пуст.\n\nСоздайте шаблон командой:\n`/add_template <имя> | <текст>`",
            parse_mode="Markdown",
            reply_markup=get_back_button()
        )
        return

    text = "📋 *Шаблоны:*\n\n"
    for t in templates[:10]:
        preview = t.content[:40] + "..." if len(t.content) > 40 else t.content
        text += f"*{t.id}.* {t.name}\n_{preview}_\n\n"

    text += "`/preview_template <id>` - просмотр"

    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=get_back_button())


async def show_rules_list(query, repository) -> None:
    """Show rules list."""
    if not repository:
        await query.edit_message_text("Бот не инициализирован.", reply_markup=get_back_button())
        return

    rules = await repository.get_all_rules()
    if not rules:
        await query.edit_message_text(
            "⚙️ *Правила*\n\nСписок пуст.\n\nСоздайте правило командой:\n`/add_rule <keyword_id> <template_id>`",
            parse_mode="Markdown",
            reply_markup=get_back_button()
        )
        return

    text = "⚙️ *Правила:*\n\n"
    for r in rules[:10]:
        status = "✅" if r.is_active else "❌"
        post_info = f"пост #{r.post_id}" if r.post_id else "все посты"
        text += f"{status} *{r.id}.* Слово #{r.keyword_id} → Шаблон #{r.template_id} ({post_info})\n"

    text += "\n`/toggle_rule <id>` - вкл/выкл"

    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=get_back_button())


async def show_welcome_status(query, repository) -> None:
    """Show welcome settings."""
    if not repository:
        await query.edit_message_text("Бот не инициализирован.", reply_markup=get_back_button())
        return

    settings = await repository.get_welcome_settings()
    if not settings or not settings.message:
        await query.edit_message_text(
            "👋 *Приветствие*\n\nНе настроено.\n\nУстановите текст:\n`/set_welcome <текст>`",
            parse_mode="Markdown",
            reply_markup=get_back_button()
        )
        return

    status = "🟢 Включено" if settings.is_enabled else "🔴 Выключено"
    text = f"""👋 *Приветствие*

Статус: {status}

*Текст:*
_{settings.message}_"""

    is_enabled = settings.is_enabled
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=get_welcome_menu(is_enabled)
    )


async def toggle_welcome(query, repository) -> None:
    """Toggle welcome messages."""
    if not repository:
        await query.edit_message_text("Бот не инициализирован.", reply_markup=get_back_button())
        return

    settings = await repository.get_welcome_settings()
    if not settings or not settings.message:
        await query.edit_message_text(
            "👋 Сначала установите текст:\n`/set_welcome <текст>`",
            parse_mode="Markdown",
            reply_markup=get_back_button()
        )
        return

    new_status = await repository.toggle_welcome()
    status = "🟢 ВКЛЮЧЕНЫ" if new_status else "🔴 ВЫКЛЮЧЕНЫ"

    await query.edit_message_text(
        f"👋 Приветственные сообщения {status}",
        parse_mode="Markdown",
        reply_markup=get_welcome_menu(new_status)
    )


async def show_broadcasts_list(query, repository) -> None:
    """Show broadcasts list."""
    if not repository:
        await query.edit_message_text("Бот не инициализирован.", reply_markup=get_back_button())
        return

    broadcasts = await repository.get_all_broadcasts()
    if not broadcasts:
        await query.edit_message_text(
            "📢 *Рассылки*\n\nСписок пуст.",
            parse_mode="Markdown",
            reply_markup=get_back_button()
        )
        return

    status_icons = {
        "pending": "⏳",
        "in_progress": "▶️",
        "paused": "⏸",
        "completed": "✅",
        "cancelled": "❌",
    }

    text = "📢 *Рассылки:*\n\n"
    for b in broadcasts[:10]:
        icon = status_icons.get(b.status.value, "❓")
        progress = f"{b.sent_count}/{b.total_users}" if b.total_users > 0 else "0/0"
        text += f"{icon} *{b.id}.* {b.name}\n   {progress} (ошибок: {b.failed_count})\n\n"

    text += "`/broadcast_status <id>` - подробности"

    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=get_back_button())


async def show_segments(query, repository) -> None:
    """Show available segments."""
    if not repository:
        await query.edit_message_text("Бот не инициализирован.", reply_markup=get_back_button())
        return

    all_commenters = await repository.get_all_commenters()
    recent_followers = await repository.get_recent_followers(7)
    keywords = await repository.get_all_keywords()

    text = "👥 *Сегменты:*\n\n"
    text += f"• Все комментаторы: {len(all_commenters)}\n"
    text += f"• Новые подписчики (7д): {len(recent_followers)}\n\n"

    if keywords:
        text += "*По ключевым словам:*\n"
        for kw in keywords[:5]:
            users = await repository.get_users_by_keyword(kw.id)
            text += f"  {kw.id}. {kw.word}: {len(users)}\n"

    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=get_back_button())


def get_menu_handlers():
    """Return list of handlers for menu."""
    return [
        CallbackQueryHandler(menu_callback_handler, pattern="^(menu_|posts_|keywords_|templates_|rules_|welcome_|broadcasts_|control_)")
    ]
