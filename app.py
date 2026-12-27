import os
import logging
import asyncio
from flask import Flask, request, jsonify
from telegram import Bot, Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Get your bot token from environment variables
BOT_TOKEN = os.environ.get("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable not set, you idiot.")

# Global reaction count (default: 1)
reaction_count = 1

# Create the Application
application = Application.builder().token(BOT_TOKEN).build()

# Handlers
async def set_reactions(update: Update, context) -> None:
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

async def react_to_message(update: Update, context) -> None:
    global reaction_count
    if update.message and update.message.chat.type in ["group", "supergroup"]:
        for _ in range(reaction_count):
            try:
                # Use the raw API method instead of ReactionTypeEmoji
                await context.bot.set_message_reaction(
                    chat_id=update.message.chat_id,
                    message_id=update.message.message_id,
                    reaction=[{"type": "emoji", "emoji": "👍"}]
                )
            except Exception as e:
                logger.error(f"Reaction failed: {e}")
                await asyncio.sleep(0.5)

# Add handlers to the application
application.add_handler(CommandHandler("setreactions", set_reactions))
application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, react_to_message))

# Webhook endpoint
@app.route("/webhook", methods=["POST"])
async def webhook():
    """Handle incoming Telegram updates"""
    try:
        update = Update.de_json(request.get_json(force=True), application.bot)
        await application.process_update(update)
        return jsonify({"status": "ok"})
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

# Health check endpoint
@app.route("/", methods=["GET"])
def health():
    return "Bot is running, you pathetic piece of shit.", 200

# Set webhook function
@app.route("/setwebhook", methods=["GET"])
async def set_webhook():
    """Set the webhook URL"""
    try:
        vercel_url = os.environ.get("VERCEL_URL", "")
        if not vercel_url:
            return "VERCEL_URL not set. Go set it, you moron.", 400
        
        webhook_url = f"https://{vercel_url}/webhook"
        
        # Delete existing webhook first
        await application.bot.delete_webhook()
        
        # Set the new webhook
        result = await application.bot.set_webhook(url=webhook_url)
        
        if result:
            return f"✅ Webhook set to {webhook_url}", 200
        else:
            return "Failed to set webhook. Check your token.", 500
    except Exception as e:
        logger.error(f"Set webhook error: {e}")
        return f"Error: {str(e)}", 500
