import os
import sys
import logging
from django.core.management.base import BaseCommand
from django.conf import settings
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters
)
from accounts.telegram_bot import MedQueueTelegramBot

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = "Runs the MedQueue Tashkent Telegram Bot in polling mode."

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Validates bot setup and configuration without starting long polling loop.'
        )

    def handle(self, *args, **options):
        token = getattr(settings, 'TELEGRAM_BOT_TOKEN', None) or os.environ.get('TELEGRAM_BOT_TOKEN')
        dry_run = options.get('dry_run', False)

        if not token or token == '123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ':
            if dry_run:
                self.stdout.write(self.style.WARNING("DRY-RUN: TELEGRAM_BOT_TOKEN sozlanmagan, lekin skript sintaksisi va modellar to'g'ri."))
                return
            self.stdout.write(self.style.ERROR(
                "XATO: TELEGRAM_BOT_TOKEN topilmadi yoki namunaviy qiymatda!\n"
                "Iltimos, .env fayliga BotFather orqali olingan haqiqiy tokenni kiriting:\n"
                "TELEGRAM_BOT_TOKEN=123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ"
            ))
            return

        self.stdout.write(self.style.SUCCESS("[*] MedQueue Tashkent Telegram Bot ishga tushmoqda (Polling rejimi)..."))
        self.stdout.write(self.style.WARNING("Izoh: Production muhitda Webhook rejimiga o'tish tavsiya etiladi."))

        # Build application
        application = ApplicationBuilder().token(token).build()

        # Register Handlers
        application.add_handler(CommandHandler("start", MedQueueTelegramBot.start_command))
        application.add_handler(CommandHandler("help", MedQueueTelegramBot.help_handler))
        application.add_handler(CommandHandler("menu", MedQueueTelegramBot.start_command))
        
        # Contact Handler for 1-click registration/account linking
        application.add_handler(MessageHandler(filters.CONTACT, MedQueueTelegramBot.contact_handler))
        
        # Callback Query Handler (Inline buttons)
        application.add_handler(CallbackQueryHandler(MedQueueTelegramBot.callback_query_handler))
        
        # Text Message Handler
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, MedQueueTelegramBot.text_handler))

        if dry_run:
            self.stdout.write(self.style.SUCCESS("DRY-RUN: Bot sozlamalari va barcha handlerlar muvaffaqiyatli tekshirildi!"))
            return

        self.stdout.write(self.style.SUCCESS("[+] Bot muvaffaqiyatli ishga tushdi va xabarlarni qabul qilmoqda..."))
        application.run_polling()
