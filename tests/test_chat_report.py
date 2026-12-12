from __future__ import annotations

from pathlib import Path

from app.application.chat_export import ChatExport
from app.application.services import ConversationSummarizer
from app.composition import build_chat_importer
from app.ui.report.bar_item import BarItem
from app.ui.report.chat_report import ChatReport

CHAT = """12/05/2023, 09:15 - Ana: Hola a todos
12/05/2023, 09:16 - Luis: <Media omitted>
13/05/2024, 10:00 - Luis: ok
13/05/2024, 10:01 - Ana: Nos vemos mañana
para el café
14/05/2024, 11:00 - Marta: audio omitted
"""


def _report(tmp_path: Path) -> ChatReport:
    chat = tmp_path / "WhatsApp Chat with Book club.txt"
    chat.write_text(CHAT, encoding="utf-8")
    conversation = build_chat_importer().import_chat(ChatExport(name=chat.stem, files=(chat,)))
    stats = ConversationSummarizer().summarize(conversation)
    return ChatReport.from_stats(stats, conversation.chat_name)


def test_period_spans_every_year_of_the_chat(tmp_path: Path) -> None:
    report = _report(tmp_path)

    assert report.period == "2023–2024"
    assert report.share_payload["period"] == "2023–2024"
    assert [year.label for year in report.years] == ["2023", "2024"]


def test_people_are_sorted_by_messages_with_their_longest_text(tmp_path: Path) -> None:
    report = _report(tmp_path)

    ana = report.people[0]
    assert ana.name == "Ana"
    assert ana.text_messages == 2
    assert ana.longest_text == "Nos vemos mañana\npara el café"
    assert ana.average_length == round((len("Hola a todos") + len(ana.longest_text)) / 2)


def test_leader_and_card_highlights(tmp_path: Path) -> None:
    report = _report(tmp_path)

    assert report.leader.label == "Chatterbox"
    assert report.highlights[0] is report.leader
    assert len(report.share_payload["stats"]) == len(report.card_highlights) == 5


def test_bar_series_shares() -> None:
    items = BarItem.series([("a", 3), ("b", 1)])

    assert items[0].share_of_largest == 1.0
    assert items[1].share_of_largest == 1 / 3
    assert items[1].formatted_share == "25%"
    assert BarItem.series([]) == []
