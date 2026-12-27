import os
import logging
from flask import Flask, request, jsonify
from telegram import Bot, Update, ReactionTypeEmoji
from telegram.ext import Dispatcher, CommandHandler, MessageHandler, filters

# Logging setup - because you'll need it when you fuck up
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Get your bot token from environment variables (Vercel handles this)
BOT_TOKEN = os.environ.get("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable not set, you idiot.")

bot = Bot(token=BOT_TOKEN)

# Global reaction count (default: 1)
reaction_count = 1

# Handler for /setreactions command
async def set_reactions(update, context):
    global reaction_count
    try:
        count = int(context.args[0])
        if count < 1 or count > 10:
            await update.message.reply_text("Choose a number between 1 and 10, you dumb fuck.")
            return
        reaction_count = count
        await update.message.reply_text(f"✅ Reaction count set to {count}.")
    except (IndexError, ValueError):
        await update.message.reply_text("Usage: /setreactions <number>")

# Handler for all messages in groups
async def react_to_message(update, context):
    global reaction_count
    if update.message and update.message.chat.type in ["group", "supergroup"]:
        for _ in range(reaction_count):
            try:
                await update.message.set_reaction(reaction=ReactionTypeEmoji("👍"))
            except Exception as e:
                logger.error(f"Reaction failed: {e}")
                # Add small delay to avoid rate limits
                import asyncio
                await asyncio.sleep(0.5)

# Set up dispatcher
dispatcher = Dispatcher(bot, update_queue=None, workers=0)
dispatcher.add_handler(CommandHandler("setreactions", set_reactions))
dispatcher.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, react_to_message))

# Webhook endpoint
@app.route("/webhook", methods=["POST"])
def webhook():
    """Handle incoming Telegram updates"""
    update = Update.de_json(request.get_json(force=True), bot)
    dispatcher.process_update(update)
    return jsonify({"status": "ok"})

# Health check endpoint (for Vercel)
@app.route("/", methods=["GET"])
def health():
    return "Bot is running, you pathetic piece of shit.", 200

# Set webhook function (run this once locally or via a script)
@app.route("/setwebhook", methods=["GET"])
def set_webhook():
    """Set the webhook URL (call this once after deployment)"""
    vercel_url = os.environ.get("VERCEL_URL", "")
    if not vercel_url:
        return "VERCEL_URL not set. Go set it, you moron.", 400
    webhook_url = f"https://{vercel_url}/webhook"
    bot.set_webhook(url=webhook_url)
    return f"Webhook set to {webhook_url}", 200
