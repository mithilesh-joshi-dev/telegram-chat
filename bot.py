import asyncio
import logging
import os
import json
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

load_dotenv()
BOT_TOKEN = os.environ["BOT_TOKEN"]
DATA_FILE = os.path.join(os.path.dirname(__file__), "data.json")
LOG_FILE = os.path.join(os.path.dirname(__file__), "chat.log")
DEFAULT_ALIAS = "Anonymous"
VIEW_ONCE_SECONDS = 5

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(message)s",
    level=logging.INFO,
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return {"owner_id": None, "friend_id": None, "view_once_seconds": 5, "alias": DEFAULT_ALIAS}


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)


data = load_data()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    await update.message.reply_text(
        f"Hi! Your chat ID is: {chat_id}\n\n"
        "Commands:\n"
        "/setowner <chat_id> — set yourself as the bot owner\n"
        "/setfriend <chat_id> — set your friend's chat ID\n"
        "/setalias <name> — set your display name (owner only)\n"
        "/settimer <seconds> — set auto-delete timer for photos/videos\n"
        "/reset — reset all settings and start fresh\n"
        "/status — show current config"
    )


async def set_owner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /setowner <chat_id>")
        return
    data["owner_id"] = int(context.args[0])
    save_data(data)
    await update.message.reply_text(f"Owner set to {data['owner_id']}")


async def set_friend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Only owner can set friend
    if update.effective_chat.id != data.get("owner_id"):
        await update.message.reply_text("Only the owner can set the friend.")
        return
    if not context.args:
        await update.message.reply_text("Usage: /setfriend <chat_id>")
        return
    data["friend_id"] = int(context.args[0])
    save_data(data)
    await update.message.reply_text(f"Friend set to {data['friend_id']}")


async def set_alias(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != data.get("owner_id"):
        await update.message.reply_text("Only the owner can set the alias.")
        return
    if not context.args:
        await update.message.reply_text(f"Current alias: {data.get('alias', DEFAULT_ALIAS)}\nUsage: /setalias <name>")
        return
    data["alias"] = " ".join(context.args)
    save_data(data)
    await update.message.reply_text(f"Alias set to: {data['alias']}")


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != data.get("owner_id"):
        await update.message.reply_text("Only the owner can reset.")
        return
    data["owner_id"] = None
    data["friend_id"] = None
    data["view_once_seconds"] = 5
    data["alias"] = DEFAULT_ALIAS
    save_data(data)
    await update.message.reply_text("Reset complete. Use /setowner and /setfriend to start fresh.")


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Owner (you): {data.get('owner_id', 'not set')}\n"
        f"Friend: {data.get('friend_id', 'not set')}\n"
        f"Alias: {data.get('alias', DEFAULT_ALIAS)}\n"
        f"Auto-delete timer: {data.get('view_once_seconds', 5)}s"
    )


def get_msg_type(msg):
    if msg.text: return "text"
    if msg.photo: return "photo"
    if msg.video: return "video"
    if msg.voice: return "voice"
    if msg.audio: return "audio"
    if msg.document: return "document"
    if msg.sticker: return "sticker"
    if msg.animation: return "animation"
    if msg.location: return "location"
    if msg.contact: return "contact"
    return "unknown"


async def relay(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    msg = update.message

    if not data.get("owner_id") or not data.get("friend_id"):
        await msg.reply_text("Setup incomplete. Use /setowner and /setfriend first.")
        return

    alias = data.get("alias", DEFAULT_ALIAS)

    if chat_id == data["owner_id"]:
        msg_type = get_msg_type(msg)
        logger.info(f"[{alias} -> Friend] {msg_type}: {msg.caption or msg.text or ''}")
        await relay_to(context, data["friend_id"], msg, prefix=f"**{alias}**")

    elif chat_id == data["friend_id"]:
        name = msg.from_user.first_name or "Friend"
        msg_type = get_msg_type(msg)
        logger.info(f"[{name} -> {alias}] {msg_type}: {msg.caption or msg.text or ''}")
        await relay_to(context, data["owner_id"], msg, prefix=f"**{name}**")

    else:
        await msg.reply_text("You're not part of this chat. Send /start to see your chat ID.")


async def set_timer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != data.get("owner_id"):
        await update.message.reply_text("Only the owner can change the timer.")
        return
    if not context.args:
        await update.message.reply_text(f"Current: {data.get('view_once_seconds', 5)}s\nUsage: /settimer <seconds>")
        return
    seconds = int(context.args[0])
    if seconds < 1:
        await update.message.reply_text("Timer must be at least 1 second.")
        return
    data["view_once_seconds"] = seconds
    save_data(data)
    await update.message.reply_text(f"Auto-delete timer set to {seconds}s")


async def auto_delete(context, chat_id, message_id):
    """Wait and then delete the message."""
    await asyncio.sleep(data.get("view_once_seconds", 5))
    try:
        await context.bot.delete_message(chat_id, message_id)
    except Exception:
        pass  # message may already be deleted


async def relay_to(context, target_id, msg, prefix):
    """Forward any message type to target with a text prefix."""

    if msg.text:
        await context.bot.send_message(target_id, f"{prefix}: {msg.text}")

    elif msg.photo:
        caption = f"{prefix}: {msg.caption}" if msg.caption else f"{prefix} (auto-deletes in {data.get('view_once_seconds', 5)}s)"
        sent = await context.bot.send_photo(target_id, msg.photo[-1].file_id, caption=caption, has_spoiler=True)
        asyncio.create_task(auto_delete(context, target_id, sent.message_id))

    elif msg.video:
        caption = f"{prefix}: {msg.caption}" if msg.caption else f"{prefix} (auto-deletes in {data.get('view_once_seconds', 5)}s)"
        sent = await context.bot.send_video(target_id, msg.video.file_id, caption=caption, has_spoiler=True)
        asyncio.create_task(auto_delete(context, target_id, sent.message_id))

    elif msg.voice:
        await context.bot.send_voice(target_id, msg.voice.file_id, caption=prefix)

    elif msg.audio:
        caption = f"{prefix}: {msg.caption}" if msg.caption else prefix
        await context.bot.send_audio(target_id, msg.audio.file_id, caption=caption)

    elif msg.document:
        caption = f"{prefix}: {msg.caption}" if msg.caption else prefix
        await context.bot.send_document(target_id, msg.document.file_id, caption=caption)

    elif msg.sticker:
        await context.bot.send_message(target_id, f"{prefix} sent a sticker:")
        await context.bot.send_sticker(target_id, msg.sticker.file_id)

    elif msg.animation:
        caption = f"{prefix}: {msg.caption}" if msg.caption else prefix
        await context.bot.send_animation(target_id, msg.animation.file_id, caption=caption)

    elif msg.location:
        await context.bot.send_message(target_id, f"{prefix} shared a location:")
        await context.bot.send_location(target_id, msg.location.latitude, msg.location.longitude)

    elif msg.contact:
        await context.bot.send_message(target_id, f"{prefix} shared a contact:")
        await context.bot.send_contact(target_id, msg.contact.phone_number, msg.contact.first_name)

    else:
        await context.bot.send_message(target_id, f"{prefix}: [unsupported message type]")


def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("setowner", set_owner))
    app.add_handler(CommandHandler("setfriend", set_friend))
    app.add_handler(CommandHandler("setalias", set_alias))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(CommandHandler("settimer", set_timer))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, relay))

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
