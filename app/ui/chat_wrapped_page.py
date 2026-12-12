from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from nicegui import events, ui

from app.application.chat_export import ChatExport
from app.application.chat_importer import ChatImporter
from app.application.services import ConversationSummarizer
from app.ui.brand_theme import BrandTheme
from app.ui.components.text_block import TextBlock
from app.ui.report.chat_report import ChatReport
from app.ui.report_view import ReportView
from app.wrapped_card.wrapped_card_renderer import generate_wrapped_image

logger = logging.getLogger(__name__)

INTRO = (
    "See who talks the most, who sends the voice notes and what your group keeps saying. "
    "The files are read, summarised and deleted straight away."
)
EXPORT_HELP = (
    "WhatsApp: the .txt from Android or iPhone, or the .md from WhatsApp Web. "
    "Telegram: every messages*.html file in the ChatExport folder. "
    "Export without media: photos and videos are not needed."
)


class ChatWrappedPage:
    def __init__(self, chat_importer: ChatImporter) -> None:
        self._chat_importer = chat_importer
        self._summarizer = ConversationSummarizer()
        self._report: ChatReport | None = None
        self._report_container: ui.element | None = None

    def render(self) -> None:
        BrandTheme.apply_to_page()
        self._render_header()
        self._render_intro()
        self._report_container = ui.element("section").classes("report")
        with self._report_container:
            TextBlock("Upload a chat export to see its report.").classes("empty-state")

    def _render_header(self) -> None:
        with ui.element("header").classes("site-header"):
            ui.html(BrandTheme.logo_markup(), sanitize=False).classes("site-header__logo")
            TextBlock("Chat Wrapped", tag="span").classes("eyebrow")

    def _render_intro(self) -> None:
        with ui.element("section").classes("intro"):
            TextBlock("Your chat, wrapped.", tag="h1")
            TextBlock(INTRO).classes("lede")
            with ui.element("div").classes("upload-panel"):
                ui.upload(
                    multiple=True,
                    auto_upload=True,
                    on_multi_upload=self._handle_upload,
                    label="Choose or drop your chat export",
                ).props("accept=.txt,.md,.html flat")
                TextBlock(EXPORT_HELP).classes("muted")

    async def _handle_upload(self, event: events.MultiUploadEventArguments) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            try:
                saved_files: list[Path] = []
                for index, uploaded in enumerate(event.files):
                    target = Path(tmp_dir) / Path(uploaded.name or f"chat-{index}.txt").name
                    await uploaded.save(target)
                    saved_files.append(target)
                export = ChatExport(name=saved_files[0].stem, files=tuple(saved_files))
                conversation = self._chat_importer.import_chat(export)
                stats = self._summarizer.summarize(conversation, top_n=20)
                self._show_report(ChatReport.from_stats(stats, conversation.chat_name))
            except Exception as exc:
                logger.exception("Failed to process uploaded chat")
                ui.notify(f"Unable to process files: {exc}", type="negative")

    def _show_report(self, report: ChatReport) -> None:
        self._report = report
        if self._report_container is None:
            return
        self._report_container.clear()
        with self._report_container:
            ReportView(report, self._download_card).render()

    async def _download_card(self) -> None:
        if self._report is None:
            ui.notify("Upload a chat export first", type="warning")
            return
        try:
            buffer = generate_wrapped_image(self._report.share_payload)
        except Exception as exc:
            logger.exception("Failed to generate summary card")
            ui.notify(str(exc), type="warning", close_button="OK")
            return
        ui.download(buffer.getvalue(), filename="chat-wrapped.png")
