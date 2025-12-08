"""Google Sheets logger for event tracking."""

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional

import gspread
from google.oauth2.service_account import Credentials
from loguru import logger


class GoogleSheetsLogger:
    """Logger that writes events to Google Sheets with multiple tabs."""

    # Sheet names (tabs)
    TAB_EVENTS = "Events"
    TAB_SENT_MESSAGES = "SentMessages"
    TAB_NEW_FOLLOWERS = "NewFollowers"
    TAB_COMMENTS = "Comments"
    TAB_ERRORS = "Errors"
    TAB_BROADCASTS = "Broadcasts"
    TAB_SETTINGS = "Settings"

    def __init__(
        self,
        credentials_file: str,
        spreadsheet_id: str,
    ):
        """Initialize Google Sheets logger.

        Args:
            credentials_file: Path to service account JSON file
            spreadsheet_id: Google Spreadsheet ID
        """
        self.credentials_file = Path(credentials_file)
        self.spreadsheet_id = spreadsheet_id
        self._client: Optional[gspread.Client] = None
        self._spreadsheet: Optional[gspread.Spreadsheet] = None
        self._sheets: dict = {}
        self._initialized = False
        self._queue = asyncio.Queue()
        self._running = False

    async def initialize(self) -> bool:
        """Initialize connection to Google Sheets.

        Returns:
            True if initialization successful
        """
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._connect)
            self._initialized = True
            logger.info("Google Sheets logger initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Google Sheets: {e}")
            return False

    def _connect(self) -> None:
        """Connect to Google Sheets (sync)."""
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        credentials = Credentials.from_service_account_file(
            str(self.credentials_file), scopes=scopes
        )
        self._client = gspread.authorize(credentials)
        self._spreadsheet = self._client.open_by_key(self.spreadsheet_id)

        # Get or create sheets
        self._ensure_sheets()

    def _ensure_sheets(self) -> None:
        """Ensure all required sheets exist with headers."""
        existing = [ws.title for ws in self._spreadsheet.worksheets()]

        # Define headers for each sheet
        headers = {
            self.TAB_EVENTS: ["Timestamp", "Type", "Description", "Details"],
            self.TAB_SENT_MESSAGES: [
                "Timestamp",
                "Username",
                "User ID",
                "Post ID",
                "Rule ID",
                "Status",
                "Message Preview",
            ],
            self.TAB_NEW_FOLLOWERS: [
                "Timestamp",
                "Username",
                "User ID",
                "Welcome Sent",
                "Message Preview",
            ],
            self.TAB_COMMENTS: [
                "Timestamp",
                "Post ID",
                "Username",
                "User ID",
                "Comment Text",
                "Matched Keyword",
                "Action Taken",
            ],
            self.TAB_ERRORS: ["Timestamp", "Component", "Error Type", "Message", "Details"],
            self.TAB_BROADCASTS: [
                "Timestamp",
                "Broadcast ID",
                "Segment",
                "Total Users",
                "Sent",
                "Failed",
                "Status",
            ],
        }

        for tab_name, tab_headers in headers.items():
            if tab_name not in existing:
                # Create new sheet
                worksheet = self._spreadsheet.add_worksheet(
                    title=tab_name, rows=1000, cols=len(tab_headers)
                )
                worksheet.append_row(tab_headers)
                logger.info(f"Created sheet: {tab_name}")
            else:
                worksheet = self._spreadsheet.worksheet(tab_name)

            self._sheets[tab_name] = worksheet

    async def start(self) -> None:
        """Start the async queue processor."""
        self._running = True
        logger.info("Google Sheets logger queue started")

        while self._running:
            try:
                # Wait for items in queue
                item = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                sheet_name, row_data = item

                # Write to sheet
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    None, self._write_row, sheet_name, row_data
                )
                self._queue.task_done()

            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error processing sheets queue: {e}")

    def stop(self) -> None:
        """Stop the queue processor."""
        self._running = False
        logger.info("Google Sheets logger stopped")

    def _write_row(self, sheet_name: str, row_data: list) -> None:
        """Write a row to specified sheet (sync)."""
        try:
            if sheet_name in self._sheets:
                self._sheets[sheet_name].append_row(row_data)
        except Exception as e:
            logger.error(f"Failed to write to sheet {sheet_name}: {e}")

    def _timestamp(self) -> str:
        """Get current timestamp string."""
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # === Event Logging Methods ===

    async def log_event(self, event_type: str, description: str, details: str = "") -> None:
        """Log a general event.

        Args:
            event_type: Type of event (startup, shutdown, config_change, etc.)
            description: Short description
            details: Additional details
        """
        if not self._initialized:
            return
        await self._queue.put(
            (self.TAB_EVENTS, [self._timestamp(), event_type, description, details])
        )

    async def log_sent_message(
        self,
        username: str,
        user_id: str,
        post_id: int,
        rule_id: int,
        status: str,
        message_preview: str = "",
    ) -> None:
        """Log a sent direct message.

        Args:
            username: Instagram username
            user_id: Instagram user ID
            post_id: Post database ID
            rule_id: Rule database ID
            status: Message status (sent, failed, pending)
            message_preview: First 100 chars of message
        """
        if not self._initialized:
            return
        await self._queue.put(
            (
                self.TAB_SENT_MESSAGES,
                [
                    self._timestamp(),
                    username,
                    user_id,
                    str(post_id),
                    str(rule_id),
                    status,
                    message_preview[:100] if message_preview else "",
                ],
            )
        )

    async def log_new_follower(
        self,
        username: str,
        user_id: str,
        welcome_sent: bool,
        message_preview: str = "",
    ) -> None:
        """Log a new follower.

        Args:
            username: Instagram username
            user_id: Instagram user ID
            welcome_sent: Whether welcome message was sent
            message_preview: First 100 chars of welcome message
        """
        if not self._initialized:
            return
        await self._queue.put(
            (
                self.TAB_NEW_FOLLOWERS,
                [
                    self._timestamp(),
                    username,
                    user_id,
                    "Yes" if welcome_sent else "No",
                    message_preview[:100] if message_preview else "",
                ],
            )
        )

    async def log_comment(
        self,
        post_id: str,
        username: str,
        user_id: str,
        comment_text: str,
        matched_keyword: str = "",
        action_taken: str = "",
    ) -> None:
        """Log a processed comment.

        Args:
            post_id: Instagram post ID
            username: Comment author username
            user_id: Comment author user ID
            comment_text: Comment text
            matched_keyword: Keyword that was matched (if any)
            action_taken: What action was taken (dm_sent, dm_queued, ignored)
        """
        if not self._initialized:
            return
        await self._queue.put(
            (
                self.TAB_COMMENTS,
                [
                    self._timestamp(),
                    post_id,
                    username,
                    user_id,
                    comment_text[:200] if comment_text else "",
                    matched_keyword,
                    action_taken,
                ],
            )
        )

    async def log_error(
        self,
        component: str,
        error_type: str,
        message: str,
        details: str = "",
    ) -> None:
        """Log an error.

        Args:
            component: Component name (monitor, messenger, admin_bot, etc.)
            error_type: Type of error
            message: Error message
            details: Additional details or stack trace
        """
        if not self._initialized:
            return
        await self._queue.put(
            (
                self.TAB_ERRORS,
                [
                    self._timestamp(),
                    component,
                    error_type,
                    message,
                    details[:500] if details else "",
                ],
            )
        )

    async def log_broadcast(
        self,
        broadcast_id: int,
        segment: str,
        total_users: int,
        sent: int,
        failed: int,
        status: str,
    ) -> None:
        """Log a broadcast operation.

        Args:
            broadcast_id: Broadcast database ID
            segment: User segment name
            total_users: Total users in segment
            sent: Number of messages sent
            failed: Number of failed sends
            status: Broadcast status (in_progress, completed, paused, cancelled)
        """
        if not self._initialized:
            return
        await self._queue.put(
            (
                self.TAB_BROADCASTS,
                [
                    self._timestamp(),
                    str(broadcast_id),
                    segment,
                    str(total_users),
                    str(sent),
                    str(failed),
                    status,
                ],
            )
        )

    async def sync_settings(
        self,
        posts: list,
        keywords: list,
        templates: list,
        rules: list,
    ) -> None:
        """Sync all settings to the Settings sheet.

        This creates a dashboard-style view of current bot configuration.

        Args:
            posts: List of Post objects
            keywords: List of Keyword objects
            templates: List of MessageTemplate objects
            rules: List of Rule objects
        """
        if not self._initialized:
            return

        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None, self._sync_settings_sync, posts, keywords, templates, rules
            )
            logger.info("Settings synced to Google Sheets")
        except Exception as e:
            logger.error(f"Failed to sync settings: {e}")

    def _sync_settings_sync(
        self,
        posts: list,
        keywords: list,
        templates: list,
        rules: list,
    ) -> None:
        """Sync settings to sheet (sync version)."""
        existing = [ws.title for ws in self._spreadsheet.worksheets()]

        # Create or get Settings sheet
        if self.TAB_SETTINGS not in existing:
            worksheet = self._spreadsheet.add_worksheet(
                title=self.TAB_SETTINGS, rows=200, cols=10
            )
        else:
            worksheet = self._spreadsheet.worksheet(self.TAB_SETTINGS)

        # Clear existing content
        worksheet.clear()

        # Build all data rows
        all_rows = []

        # Header row with timestamp
        all_rows.append([f"Обновлено: {self._timestamp()}", "", "", "", ""])
        all_rows.append(["", "", "", "", ""])

        # === POSTS SECTION ===
        all_rows.append(["ПОСТЫ", "", "", "", ""])
        all_rows.append(["ID", "Instagram ID", "URL", "Статус", "Добавлен"])

        if posts:
            for p in posts:
                status = "Активен" if p.is_active else "Неактивен"
                created = p.created_at.strftime("%Y-%m-%d %H:%M") if p.created_at else ""
                all_rows.append([
                    str(p.id),
                    p.instagram_id,
                    p.url or "",
                    status,
                    created,
                ])
        else:
            all_rows.append(["Нет постов", "", "", "", ""])

        all_rows.append(["", "", "", "", ""])

        # === KEYWORDS SECTION ===
        all_rows.append(["КЛЮЧЕВЫЕ СЛОВА", "", "", "", ""])
        all_rows.append(["ID", "Слово", "Тип", "Статус", ""])

        if keywords:
            for kw in keywords:
                status = "Активно" if kw.is_active else "Неактивно"
                match_type = kw.match_type.value if hasattr(kw.match_type, 'value') else str(kw.match_type)
                all_rows.append([
                    str(kw.id),
                    kw.word,
                    match_type,
                    status,
                    "",
                ])
        else:
            all_rows.append(["Нет ключевых слов", "", "", "", ""])

        all_rows.append(["", "", "", "", ""])

        # === TEMPLATES SECTION ===
        all_rows.append(["ШАБЛОНЫ", "", "", "", ""])
        all_rows.append(["ID", "Название", "Текст (превью)", "", ""])

        if templates:
            for t in templates:
                preview = t.content[:50] + "..." if len(t.content) > 50 else t.content
                all_rows.append([
                    str(t.id),
                    t.name,
                    preview,
                    "",
                    "",
                ])
        else:
            all_rows.append(["Нет шаблонов", "", "", "", ""])

        all_rows.append(["", "", "", "", ""])

        # === RULES SECTION ===
        all_rows.append(["ПРАВИЛА", "", "", "", ""])
        all_rows.append(["ID", "Слово ID", "Шаблон ID", "Пост ID", "Статус"])

        if rules:
            for r in rules:
                status = "Активно" if r.is_active else "Неактивно"
                post_id = str(r.post_id) if r.post_id else "Все"
                all_rows.append([
                    str(r.id),
                    str(r.keyword_id),
                    str(r.template_id),
                    post_id,
                    status,
                ])
        else:
            all_rows.append(["Нет правил", "", "", "", ""])

        # Write all data at once
        worksheet.update(f'A1:E{len(all_rows)}', all_rows)

        # Format headers (bold section titles)
        try:
            worksheet.format('A1', {'textFormat': {'bold': True}})
            worksheet.format('A3', {'textFormat': {'bold': True}, 'backgroundColor': {'red': 0.9, 'green': 0.9, 'blue': 1}})
            # Find and format other section headers
            for i, row in enumerate(all_rows, 1):
                if row[0] in ["ПОСТЫ", "КЛЮЧЕВЫЕ СЛОВА", "ШАБЛОНЫ", "ПРАВИЛА"]:
                    worksheet.format(f'A{i}:E{i}', {
                        'textFormat': {'bold': True},
                        'backgroundColor': {'red': 0.9, 'green': 0.95, 'blue': 1}
                    })
                elif row[0] in ["ID"] and row[1] in ["Shortcode", "Слово", "Название", "Слово ID"]:
                    worksheet.format(f'A{i}:E{i}', {
                        'textFormat': {'bold': True},
                        'backgroundColor': {'red': 0.95, 'green': 0.95, 'blue': 0.95}
                    })
        except Exception:
            pass  # Formatting is optional

        self._sheets[self.TAB_SETTINGS] = worksheet
