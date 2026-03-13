# Telegram Anonymous Chat Bot

A Telegram relay bot that lets you chat with someone without revealing your real Telegram identity. Messages are forwarded through the bot under a configurable alias.

## Features

- **Anonymous messaging** — Your real Telegram name/ID is hidden behind a configurable alias (default: "Anonymous")
- **Configurable alias** — Change your display name anytime via `/setalias`
- **Media support** — Text, photos, videos, voice, audio, documents, stickers, GIFs, locations, contacts
- **View-once photos/videos** — Sent with spoiler blur + auto-delete after a configurable timer
- **Configurable auto-delete timer** — Change via `/settimer` command
- **Chat logging** — All messages logged to `chat.log`
- **Reset** — Wipe all settings and start fresh with `/reset`

## Setup

### 1. Create a bot

Talk to [@BotFather](https://t.me/BotFather) on Telegram, send `/newbot`, and copy the token.

### 2. Configure

Create a `.env` file:

```
BOT_TOKEN=your-bot-token-here
```

### 3. Install & run

```bash
pip install -r requirements.txt
python bot.py
```

### 4. Connect

1. Open your bot in Telegram, send `/start` — note your chat ID
2. Send `/setowner <your_chat_id>`
3. Ask your friend to open the bot and send `/start` — they'll see their chat ID
4. Send `/setfriend <their_chat_id>`

Start chatting! Your friend sees messages from your alias, not your real identity.

## Bot Commands

| Command | Description |
|---|---|
| `/start` | Show chat ID and available commands |
| `/setowner <id>` | Set yourself as the bot owner |
| `/setfriend <id>` | Set your friend's chat ID (owner only) |
| `/setalias <name>` | Set your display name (owner only) |
| `/settimer <seconds>` | Set auto-delete timer for photos/videos (owner only) |
| `/reset` | Reset all settings (owner only) |
| `/status` | Show current configuration |

## How It Works

```
You  →  Bot (as your alias)  →  Friend
You  ←  Bot (as friend's name)  ←  Friend
```

Photos and videos are sent with a spoiler blur overlay and auto-deleted after the configured timer (default: 5 seconds).
