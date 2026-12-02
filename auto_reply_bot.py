"""
Telegram Auto-Reply Bot
-----------------------
A complete, asynchronous Telegram bot built with python-telegram-bot (v20+).
Features:
- Command handlers (/start, /help, /status)
- Keyword-based auto-replies (case-insensitive)
- Default fallback auto-reply for unrecognized messages
- Comprehensive logging and error handling

Prerequisites:
1. Install the library:
   pip install python-telegram-bot --upgrade

2. Get a Bot Token from @BotFather on Telegram.
3. Set the BOT_TOKEN variable below (or use an environment variable).
"""

import os
import logging
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# =====================================================================
# CONFIGURATION
# =====================================================================
# Replace 'YOUR_TELEGRAM_BOT_TOKEN' with your actual token from @BotFather,
# or set it as an environment variable named TELEGRAM_BOT_TOKEN.
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")

# Define your auto-reply rules here (Keys must be lowercase)
AUTO_REPLIES = {
    "hello": "👋 Hello there! How can I assist you today?",
    "hi": "👋 Hi! Need help with something? Type /help to see what I can do.",
    "price": "💰 Our pricing starts at $10/month. Visit our website for full details!",
    "pricing": "💰 Our pricing starts at $10/month. Visit our website for full details!",
    "hours": "🕒 We are open Monday to Friday, from 9:00 AM to 6:00 PM.",
    "support": "🛠️ You can reach our support team at support@example.com.",
    "location": "📍 We are located at 123 Main Street, Tech City.",
    "thanks": "😊 You're very welcome! Let me know if you need anything else.",
    "thank you": "😊 You're very welcome! Let me know if you need anything else.",
}

# Default message sent when no keywords match (Set to None to disable fallback)
DEFAULT_REPLY = (
    "🤖 Thanks for your message! I am an automated assistant.\n"
    "I didn't quite catch that, but a human will review your message soon.\n"
    "Type /help for available commands."
)

# =====================================================================
# LOGGING SETUP
# =====================================================================
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
# Reduce noise from httpx library used internally by python-telegram-bot
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


# =====================================================================
# COMMAND HANDLERS
# =====================================================================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends a welcome message when the /start command is issued."""
    user = update.effective_user
    welcome_text = (
        f"Hi {user.mention_html()}! 👋\n\n"
        "Welcome to our automated assistant. Send me a message with keywords like "
        "<b>price</b>, <b>hours</b>, or <b>support</b>, and I'll reply right away!"
    )
    await update.message.reply_html(welcome_text)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends a list of available commands and keywords when /help is issued."""
    keywords_list = ", ".join(f"`{k}`" for k in AUTO_REPLIES.keys())
    help_text = (
        "*Available Commands:*\n"
        "/start - Start the bot\n"
        "/help - Show this help message\n"
        "/status - Check if the bot is online\n\n"
        f"*Supported Auto-Reply Keywords:*\n{keywords_list}"
    )
    await update.message.reply_markdown(help_text)


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Confirms the bot is actively running."""
    await update.message.reply_text("✅ Bot is online and ready to reply!")


# =====================================================================
# MESSAGE AUTO-REPLY HANDLER
# =====================================================================
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Evaluates incoming text messages and sends matching auto-replies."""
    # Ensure the update contains a text message
    if not update.message or not update.message.text:
        return

    user_text = update.message.text.lower().strip()
    user_id = update.effective_user.id
    username = update.effective_user.username or "Unknown"

    logger.info(f"Received message from {username} ({user_id}): {update.message.text}")

    # 1. Check for exact or substring keyword matches
    matched_reply = None
    for keyword, reply_text in AUTO_REPLIES.items():
        # Checks if the keyword appears anywhere in the user's message
        if keyword in user_text:
            matched_reply = reply_text
            break

    # 2. Send the matched reply or the fallback default reply
    if matched_reply:
        await update.message.reply_text(matched_reply)
        logger.info(f"Sent keyword auto-reply to {username} ({user_id})")
    elif DEFAULT_REPLY:
        await update.message.reply_text(DEFAULT_REPLY)
        logger.info(f"Sent default auto-reply to {username} ({user_id})")


# =====================================================================
# ERROR HANDLER
# =====================================================================
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Logs errors caused by updates."""
    logger.error("Exception while handling an update:", exc_info=context.error)


# =====================================================================
# DUMMY WEB SERVER FOR FREE CLOUD HOSTING (Render, Koyeb, etc.)
# =====================================================================
class HealthCheckHandler(BaseHTTPRequestHandler):
    """Responds to HTTP health checks so free web hosts keep the bot alive."""
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain")
        self.end_headers()
        self.wfile.write(b"Telegram Bot is running!")

    def log_message(self, format, *args):
        # Suppress noisy HTTP logs
        pass


def start_health_server():
    """Starts a background HTTP server on the port assigned by the cloud host."""
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
    logger.info(f"Health check server listening on port {port}")
    server.serve_forever()


# =====================================================================
# MAIN APPLICATION ENTRY POINT
# =====================================================================
def main() -> None:
    """Initializes and starts the Telegram bot."""
    if BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN" or not BOT_TOKEN:
        logger.error(
            "CRITICAL: You must set your Telegram Bot Token! "
            "Get one from @BotFather and replace 'YOUR_TELEGRAM_BOT_TOKEN'."
        )
        return

    try:
        # Start the dummy web server in a background thread for cloud hosting
        threading.Thread(target=start_health_server, daemon=True).start()

        # Build the Application
        application = Application.builder().token(BOT_TOKEN).build()

        # Register Command Handlers
        application.add_handler(CommandHandler("start", start_command))
        application.add_handler(CommandHandler("help", help_command))
        application.add_handler(CommandHandler("status", status_command))

        # Register Message Handler (triggers on all text messages that aren't commands)
        application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
        )

        # Register Error Handler
        application.add_error_handler(error_handler)

        # Start polling for updates
        logger.info("Starting bot... Press Ctrl+C to stop.")
        application.run_polling(allowed_updates=Update.ALL_TYPES)

    except Exception as e:
        logger.critical(f"Failed to start bot: {e}")


if __name__ == "__main__":
    main()
