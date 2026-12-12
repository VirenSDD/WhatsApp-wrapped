# Chat Wrapped

Generate high-level stats and shareable "wrapped" cards from exported WhatsApp and Telegram chats.

## Features

- Upload a WhatsApp or Telegram export and browse the report in four tabs: summary and highlights, messages per year, a card per person (with their longest message) and the most frequent words.
- Download a vertical 1080×1920 “wrapped” card highlighting the most talkative participants, styled after the VIREN brand guide (Burdeos palette; Fraunces, Inter and JetBrains Mono).
- FastAPI + NiceGUI front-end styled with the VIREN brand tokens, light and dark themes, from 375 px up.

## Supported exports

| App | How to export | What to upload |
|---|---|---|
| WhatsApp (Android/iOS) | Chat → Export chat → Without media | The `.txt` file |
| Telegram (Desktop or macOS) | Chat → Export chat history → HTML | Every `messages*.html` file in the `ChatExport_…` folder |

Media files are not needed: Telegram's HTML already records whether each message is a voice note, round video, video, photo or sticker.

## Getting Started

1. Install Python 3.13 (matching the version used in `pyproject.toml`).
2. Install [uv](https://docs.astral.sh/uv/) if you don’t have it yet (`pip install uv`).
3. Install project dependencies with uv:
   ```bash
   uv sync
   ```
4. Run the app from the project root:
   ```bash
   uv run python -m app.main
   ```
5. Open `http://127.0.0.1:8000` and upload a chat export.

## CLI Summary Tool

You can also summarize chats via CLI, passing a WhatsApp `.txt`, Telegram `messages*.html` files, or a Telegram `ChatExport_…` folder:

```bash
uv run python -m app.summarize_chat path/to/chat.txt
uv run python -m app.summarize_chat path/to/ChatExport_folder
```

## Project Structure

- `app/domain/` – Conversation model, `ChatMessage`, and the `ConversationBuilder` that turns messages into per-participant stats.
- `app/application/` – `ChatExportReader` port, `ChatImporter` (picks the reader for an export), and summary aggregations.
- `app/infrastructure/whatsapp_text_reader.py` – WhatsApp text export reader.
- `app/infrastructure/telegram_html_reader.py` – Telegram HTML export reader.
- `app/composition.py` – Wires the available readers together.
- `app/main.py` – NiceGUI entrypoint.
- `app/ui/` – The page: `report/` turns summary stats into a view model, `sections/` renders each tab, `components/` holds presentational pieces, and `app/assets/styles/` the CSS.
- `app/wrapped_card/` – Shareable card renderer: palette, fonts with a Noto Sans fallback for non-Latin scripts, the logo drawn from its SVG, and the layout.

Supporting another messaging app means adding one `ChatExportReader` in `app/infrastructure/` and registering it in `app/composition.py`.

## Fonts and logo

The card bundles Fraunces, Inter, JetBrains Mono and Noto Sans in `app/assets/fonts/`, each under the SIL Open Font License (licence files alongside). The VIREN logo in `app/assets/brand/` is the author's personal brand mark.
