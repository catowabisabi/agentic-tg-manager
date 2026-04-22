#!/usr/bin/env python3
import os
import sys
import logging
from datetime import datetime
import tkinter as tk
from tkinter import scrolledtext
import threading
import asyncio

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from dotenv import load_dotenv

load_dotenv()

LOG_FILE = "bot.log"

class TextAreaLogger(logging.Handler):
    def __init__(self, text_widget):
        super().__init__()
        self.text_widget = text_widget
    
    def emit(self, record):
        msg = self.format(record)
        def append():
            self.text_widget.insert(tk.END, msg + "\n")
            self.text_widget.see(tk.END)
        try:
            self.text_widget.after(0, append)
        except Exception:
            pass

def setup_logger(text_widget):
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
    file_handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
    logger.addHandler(file_handler)
    
    text_handler = TextAreaLogger(text_widget)
    text_handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
    logger.addHandler(text_handler)
    
    return logger

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger = logging.getLogger()
    if update.message:
        user = update.message.from_user
        chat_id = update.message.chat_id
        text = update.message.text or "(no text)"
        
        log_msg = f"MSG from {user.first_name} (@{user.username or 'N/A'}) [{chat_id}]: {text}"
        logger.info(log_msg)
        await update.message.reply_text(f"Received: {text}")

async def handle_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger = logging.getLogger()
    if update.message:
        logger.info(f"CMD: {update.message.text}")
        await update.message.reply_text(f"Command received: {update.message.text}")

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logging.getLogger().error(f"Error: {context.error}")

def run_telegram_bot(logger, app):
    async def start_bot():
        app.add_handler(CommandHandler("start", handle_command))
        app.add_handler(CommandHandler("help", handle_command))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        app.add_error_handler(error_handler)
        logger.info("Bot is running.")
        await app.run_polling()

    try:
        asyncio.run(start_bot())
    except Exception as e:
        logger.error(f"Bot error: {e}")

def create_gui():
    root = tk.Tk()
    root.title("Telegram Bot Monitor")
    root.geometry("800x600")
    
    log_area = scrolledtext.ScrolledText(
        root,
        width=80,
        height=35,
        font=("Consolas", 10),
        wrap=tk.WORD,
        state=tk.NORMAL
    )
    log_area.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    logger = setup_logger(log_area)
    logger.info("=" * 50)
    logger.info("Telegram Bot Monitor Started")
    logger.info("=" * 50)
    
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    
    if not bot_token:
        logger.error("TELEGRAM_BOT_TOKEN not found in .env file!")
        logger.error("Please add TELEGRAM_BOT_TOKEN=your_bot_token to .env")
    else:
        logger.info(f"Bot token loaded: {bot_token[:10]}...{bot_token[-5:]}")
        app = Application.builder().token(bot_token).build()
        bot_thread = threading.Thread(target=run_telegram_bot, args=(logger, app), daemon=True)
        bot_thread.start()
    
    def on_closing():
        logger.info("Shutting down...")
        root.destroy()
        sys.exit(0)
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    create_gui()
