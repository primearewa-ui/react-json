import os
import json
import logging
from flask import Flask, request, jsonify
import requests
from telegram import Bot

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Get your bot token from environment variables
BOT_TOKEN = os.environ.get("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable not set, you idiot.")

# Global reaction count (persistent via file)
DATA_FILE = "/tmp/reaction_count.json"

def load_reaction_count():
    """Load reaction count from file"""
    try:
        with open(DATA_FILE, 'r') as f:
            return json.load(f).get('count', 1)
    except:
        return 1

def save_reaction_count(count):
    """Save reaction count to file"""
    with open(DATA_FILE, 'w') as f:
        json.dump({'count': count}, f)

# Initialize bot
bot = Bot(token=BOT_TOKEN)

# Webhook endpoint (synchronous)
@app.route("/webhook", methods=["POST"])
def webhook():
    """Handle incoming Telegram updates"""
    try:
        update_data = request.get_json(force=True)
        logger.info(f"Received update: {update_data}")
        
        # Process the update
        message = update_data.get("message", {})
        chat = message.get("chat", {})
        text = message.get("text", "")
        chat_id = chat.get("id")
        message_id = message.get("message_id")
        chat_type = chat.get("type", "")
        
        # Handle /setreactions command
        if text.startswith("/setreactions"):
            try:
                count = int(text.split()[1])
                if 1 <= count <= 10:
                    save_reaction_count(count)
                    bot.send_message(chat_id=chat_id, text=f"✅ Reaction count set to {count}")
                else:
                    bot.send_message(chat_id=chat_id, text="Choose a number between 1 and 10, you dumb fuck.")
            except (IndexError, ValueError):
                bot.send_message(chat_id=chat_id, text="Usage: /setreactions <number>")
            return jsonify({"status": "ok"})
        
        # React to regular messages in groups
        if chat_type in ["group", "supergroup"] and not text.startswith("/"):
            count = load_reaction_count()
            for _ in range(count):
                try:
                    # Use Telegram Bot API directly
                    response = requests.post(
                        f"https://api.telegram.org/bot{BOT_TOKEN}/setMessageReaction",
                        json={
                            "chat_id": chat_id,
                            "message_id": message_id,
                            "reaction": [{"type": "emoji", "emoji": "👍"}]
                        }
                    )
                    if response.status_code != 200:
                        logger.error(f"Reaction API error: {response.text}")
                        break
                except Exception as e:
                    logger.error(f"Reaction failed: {e}")
                    break
        
        return jsonify({"status": "ok"})
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

# Health check endpoint
@app.route("/", methods=["GET"])
def health():
    return "Bot is running, you pathetic piece of shit.", 200

# Set webhook function (synchronous)
@app.route("/setwebhook", methods=["GET"])
def set_webhook():
    """Set the webhook URL"""
    try:
        vercel_url = os.environ.get("VERCEL_URL", "")
        if not vercel_url:
            return "VERCEL_URL not set. Go set it, you moron.", 400
        
        webhook_url = f"https://{vercel_url}/webhook"
        
        # Delete existing webhook first
        requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/deleteWebhook")
        
        # Set the new webhook
        response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook",
            json={"url": webhook_url}
        )
        
        result = response.json()
        
        if result.get("ok"):
            return f"✅ Webhook set to {webhook_url}", 200
        else:
            return f"Failed to set webhook: {result.get('description', 'Unknown error')}", 500
    except Exception as e:
        logger.error(f"Set webhook error: {e}")
        return f"Error: {str(e)}", 500

# Run the app
if __name__ == "__main__":
    app.run(debug=True, port=5000)
