"""
Telegram Bot integration for AI Study Buddy.
"""

import asyncio
import logging
from typing import Optional
from datetime import datetime
import aiohttp
from telegram import Update, Bot
from telegram.constants import ParseMode
from telegram.ext import (
    Application, CommandHandler, MessageHandler, ContextTypes, filters
)

from ai_study_buddy.agent import study_buddy_agent
from ai_study_buddy.dependencies import create_study_buddy_dependencies
from ai_study_buddy.models import TelegramCommand, CommandType
from ai_study_buddy.settings import settings
from ai_study_buddy.security import RateLimiter, InputValidator, PromptInjectionDetector

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


class StudyBuddyTelegramBot:
    """Telegram bot for AI Study Buddy with security features."""

    def __init__(self, token: str):
        self.token = token
        self.application = None

        # Initialize rate limiter with settings
        self.rate_limiter = RateLimiter(
            max_requests=settings.max_requests_per_minute,
            time_window=60  # 1 minute
        )

        self._setup_application()
    
    async def validate_token(self) -> bool:
        """Validate bot token by calling getMe API directly."""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"https://api.telegram.org/bot{self.token}/getMe"
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get('ok'):
                            bot_info = data.get('result', {})
                            logger.info(f"Bot token valid: @{bot_info.get('username', 'unknown')}")
                            return True
                    logger.error(f"Invalid bot token. Status: {response.status}")
                    return False
        except Exception as e:
            logger.error(f"Token validation failed: {e}")
            return False
    
    def _setup_application(self):
        """Setup application with very extended timeouts for slow connections."""
        self.application = (Application.builder()
                          .token(self.token)
                          .read_timeout(120)         # 2 minutes
                          .write_timeout(120)        # 2 minutes
                          .connect_timeout(120)      # 2 minutes
                          .get_updates_read_timeout(300)  # 5 minutes for long polling
                          .pool_timeout(120)         # 2 minutes
                          .build())
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Set up command and message handlers."""
        # Command handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("study", self.study_command))
        self.application.add_handler(CommandHandler("quiz", self.quiz_command))
        self.application.add_handler(CommandHandler("summary", self.summary_command))
        self.application.add_handler(CommandHandler("progress", self.progress_command))
        self.application.add_handler(CommandHandler("switch", self.switch_command))

        # Handler for unknown commands
        self.application.add_handler(
            MessageHandler(filters.COMMAND, self.unknown_command)
        )

        # Message handler for non-command messages
        self.application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message)
        )
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command."""
        welcome_message = """
🎓 Привет! Я AI Study Buddy - твой персонализированный помощник для обучения!

Доступные команды:
📚 /study [тема] - Начать изучение новой темы
🧠 /quiz - Пройти тест по текущей теме
📄 /summary - Получить резюме текущего урока
📊 /progress - Посмотреть прогресс обучения
🔄 /switch [тема] - Переключиться на другую активную тему
❓ /help - Показать справку

Начни с команды /study [название темы], например:
/study Python программирование
        """
        await update.message.reply_text(welcome_message)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command."""
        help_message = """
🔧 Команды AI Study Buddy:

📚 /study [тема] - Создать план обучения для новой темы
   Пример: /study Machine Learning

🧠 /quiz - Пройти тест по текущей изучаемой теме
   
📄 /summary - Получить ссылку на резюме текущего урока

📊 /progress - Посмотреть твой прогресс по всем темам

🔄 /switch [тема] - Переключиться на другую активную тему
   Пример: /switch кройка

❓ /help - Показать эту справку

💡 Совет: Начни с /study [тема], затем используй /quiz для проверки знаний!
        """
        await update.message.reply_text(help_message)

    async def unknown_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle unknown commands."""
        unknown_message = """
❌ Неизвестная команда!

Доступные команды:
📚 /study [тема] - Начать изучение новой темы
🧠 /quiz - Пройти тест по текущей теме
📄 /summary - Получить резюме текущего урока
📊 /progress - Посмотреть прогресс обучения
🔄 /switch [тема] - Переключиться на другую активную тему
❓ /help - Показать справку

Начни с команды /study [название темы], например:
/study Python программирование
        """
        await update.message.reply_text(unknown_message)

    async def _check_rate_limit(self, user_id: str, update: Update) -> bool:
        """Check rate limit for user and send appropriate response if exceeded."""
        if not self.rate_limiter.is_allowed(user_id):
            remaining = self.rate_limiter.get_remaining_requests(user_id)
            reset_time = self.rate_limiter.get_reset_time(user_id)

            if reset_time:
                reset_mins = max(1, int((reset_time - datetime.now()).total_seconds() / 60))
                message = (
                    f"⚠️ Превышен лимит запросов!\n"
                    f"Лимит: {settings.max_requests_per_minute} запросов в минуту\n"
                    f"Попробуйте через {reset_mins} минут."
                )
            else:
                message = (
                    f"⚠️ Превышен лимит запросов!\n"
                    f"Лимит: {settings.max_requests_per_minute} запросов в минуту\n"
                    f"Попробуйте позже."
                )

            await update.message.reply_text(message)
            logger.warning(f"Rate limit exceeded for user {user_id}")
            return False

        return True

    async def _validate_and_sanitize_input(self, text: str, input_type: str = "message") -> dict:
        """Validate and sanitize user input."""
        if input_type == "topic":
            validation = InputValidator.validate_topic(text)
        else:
            validation = InputValidator.validate_user_message(text)

        # Log security issues
        if validation.get("security_flags"):
            logger.warning(f"Security flags detected: {validation['security_flags']} in input: {text[:100]}...")

        if validation["warnings"]:
            logger.info(f"Input validation warnings: {validation['warnings']}")

        return validation

    async def study_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /study command with security checks."""
        user_id = str(update.effective_chat.id)

        # Check rate limit
        if not await self._check_rate_limit(user_id, update):
            return
        
        # Extract topic from command arguments
        if context.args:
            topic = " ".join(context.args)

            # Validate and sanitize topic
            validation = await self._validate_and_sanitize_input(topic, "topic")
            if not validation["is_valid"]:
                # Check if it's a security block
                if validation.get("block_reason") in ["critical_threat", "high_threat"]:
                    await update.message.reply_text(
                        "🚫 **Запрос заблокирован системой безопасности**\n\n"
                        "Ваш запрос содержит потенциально опасный контент и не может быть обработан.\n\n"
                        "💡 **Что можно сделать:**\n"
                        "• Переформулируйте ваш запрос более конкретно\n"
                        "• Используйте простые образовательные термины\n"
                        "• Попробуйте команду /help для справки\n\n"
                        "Если вы считаете, что это ошибка, попробуйте другую формулировку."
                    )
                else:
                    await update.message.reply_text(
                        f"❌ Некорректная тема: {', '.join(validation['errors'])}\n"
                        f"Пример: /study Python программирование"
                    )
                return

            # Use sanitized topic
            topic = validation["sanitized_topic"]

            # Show warning if security issues detected
            if validation.get("security_flags"):
                await update.message.reply_text(
                    f"⚠️ Ваш запрос был обработан с особой осторожностью.\n"
                    f"Продолжаю создание плана обучения по теме: {topic}"
                )
        else:
            await update.message.reply_text(
                "❌ Укажите тему для изучения!\n"
                "Пример: /study Python программирование"
            )
            return
        
        # Show initial information message about course creation process
        info_msg = await update.message.reply_text(
            f"📚 **Создание курса: {topic}**\n\n"
            f"⏱️ **Время создания курса:** 5-10 минут\n\n"
            f"📱 **Что произойдет:**\n"
            f"• Сейчас будет создан персонализированный план обучения\n"
            f"• После завершения вы получите уведомление с готовым курсом\n"
            f"• План обучения по курсу будет доступен в Google Docs для удобного изучения\n\n"
            f"🔄 Создаю план обучения...",
            parse_mode=ParseMode.MARKDOWN
        )
        
        try:
            # Create dependencies and run agent (tracing happens automatically)
            deps = create_study_buddy_dependencies(
                session_id=f"telegram_{user_id}",
                user_id=user_id
            )
            
            # Run agent with automatic Langfuse tracing
            result = await study_buddy_agent.run(
                f"/study {topic}",
                deps=deps
            )
            
            # Delete information message and send result
            await info_msg.delete()
            await update.message.reply_text(result.output)
            
        except Exception as e:
            logger.error(f"Error in study command: {e}")
            await info_msg.edit_text(
                "❌ Произошла ошибка при создании плана обучения. Попробуйте позже."
            )
    
    async def quiz_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /quiz command with security checks."""
        user_id = str(update.effective_chat.id)

        # Check rate limit
        if not await self._check_rate_limit(user_id, update):
            return
        
        # Show initial information message about quiz process
        info_msg = await update.message.reply_text(
            "🧠 **Запуск тестирования**\n\n"
            "📋 Сейчас будет создан персональный тест по вашей текущей теме обучения.\n\n"
            "📱 **Что произойдет дальше:**\n"
            "• Скоро вам придет ссылка на форму тестирования\n"
            "• Время на прохождение теста: **15 минут**\n"
            "• После завершения вы получите уведомление с результатами\n\n"
            "⏳ Подготавливаю тест...",
            parse_mode=ParseMode.MARKDOWN
        )
        
        try:
            # Create dependencies and run agent
            deps = create_study_buddy_dependencies(
                session_id=f"telegram_{user_id}",
                user_id=user_id
            )
            
            # Run agent with automatic Langfuse tracing
            result = await study_buddy_agent.run("/quiz", deps=deps)
            
            # Delete information message and send result
            await info_msg.delete()
            await update.message.reply_text(result.output)
            
        except Exception as e:
            logger.error(f"Error in quiz command: {e}")
            await info_msg.edit_text(
                "❌ Произошла ошибка при создании теста. Попробуйте позже."
            )
    
    async def summary_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /summary command with security checks."""
        user_id = str(update.effective_chat.id)

        # Check rate limit
        if not await self._check_rate_limit(user_id, update):
            return
        
        # Show processing message
        processing_msg = await update.message.reply_text("📄 Получаю резюме урока...")
        
        try:
            # Create dependencies and run agent
            deps = create_study_buddy_dependencies(
                session_id=f"telegram_{user_id}",
                user_id=user_id
            )
            
            # Run agent with automatic Langfuse tracing
            result = await study_buddy_agent.run("/summary", deps=deps)
            
            # Delete processing message and send result
            await processing_msg.delete()
            await update.message.reply_text(result.output)
            
        except Exception as e:
            logger.error(f"Error in summary command: {e}")
            await processing_msg.edit_text(
                "❌ Произошла ошибка при получении резюме. Попробуйте позже."
            )
    
    async def progress_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /progress command with security checks."""
        user_id = str(update.effective_chat.id)

        # Check rate limit
        if not await self._check_rate_limit(user_id, update):
            return
        
        # Show processing message
        processing_msg = await update.message.reply_text("📊 Проверяю ваш прогресс...")
        
        try:
            # Create dependencies and run agent
            deps = create_study_buddy_dependencies(
                session_id=f"telegram_{user_id}",
                user_id=user_id
            )
            
            # Run agent with automatic Langfuse tracing
            result = await study_buddy_agent.run("/progress", deps=deps)
            
            # Delete processing message and send result with HTML formatting
            await processing_msg.delete()
            await update.message.reply_text(result.output, parse_mode=ParseMode.HTML)
            
        except Exception as e:
            logger.error(f"Error in progress command: {e}")
            await processing_msg.edit_text(
                "❌ Произошла ошибка при получении прогресса. Попробуйте позже."
            )
    
    async def switch_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /switch command with security checks."""
        user_id = str(update.effective_chat.id)

        # Check rate limit
        if not await self._check_rate_limit(user_id, update):
            return
        
        # Extract topic from command arguments
        if context.args:
            topic = " ".join(context.args)

            # Validate and sanitize topic
            validation = await self._validate_and_sanitize_input(topic, "topic")
            if not validation["is_valid"]:
                await update.message.reply_text(
                    f"❌ Некорректная тема: {', '.join(validation['errors'])}\n"
                    f"Пример: /switch кройка\n"
                    f"Используйте /progress чтобы посмотреть доступные темы."
                )
                return

            # Use sanitized topic
            topic = validation["sanitized_topic"]

            # Show warning if security issues detected
            if validation.get("security_flags"):
                await update.message.reply_text(
                    f"⚠️ Ваш запрос был обработан с особой осторожностью.\n"
                    f"Продолжаю переключение на тему: {topic}"
                )
        else:
            await update.message.reply_text(
                "❌ Укажите тему для переключения!\n"
                "Пример: /switch кройка\n"
                "Используйте /progress чтобы посмотреть доступные темы."
            )
            return
        
        # Show processing message
        processing_msg = await update.message.reply_text(
            f"🔄 Переключаюсь на тему: {topic}..."
        )
        
        try:
            # Create dependencies and run agent
            deps = create_study_buddy_dependencies(
                session_id=f"telegram_{user_id}",
                user_id=user_id
            )
            
            # Run agent with automatic Langfuse tracing
            result = await study_buddy_agent.run(f"/switch {topic}", deps=deps)
            
            # Delete processing message and send result
            await processing_msg.delete()
            await update.message.reply_text(result.output)
            
        except Exception as e:
            logger.error(f"Error in switch command: {e}")
            await processing_msg.edit_text(
                "❌ Произошла ошибка при переключении темы. Попробуйте позже."
            )
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle non-command messages with security checks."""
        user_id = str(update.effective_chat.id)
        message_text = update.message.text

        # Check rate limit
        if not await self._check_rate_limit(user_id, update):
            return

        # Validate and sanitize message
        validation = await self._validate_and_sanitize_input(message_text)
        if not validation["is_valid"]:
            # Check if it's a security block
            if validation.get("block_reason") in ["critical_threat", "high_threat"]:
                await update.message.reply_text(
                    "🚫 **Запрос заблокирован системой безопасности**\n\n"
                    "Ваш запрос содержит потенциально опасный контент и не может быть обработан.\n\n"
                    "💡 **Что можно сделать:**\n"
                    "• Переформулируйте ваш запрос более конкретно\n"
                    "• Используйте простые образовательные термины\n"
                    "• Попробуйте команду /help для справки\n\n"
                    "Если вы считаете, что это ошибка, попробуйте другую формулировку."
                )
            else:
                await update.message.reply_text(
                    f"❌ Сообщение содержит ошибки: {', '.join(validation['errors'])}\n"
                    "Попробуйте переформулировать ваш запрос."
                )
            return

        # Use sanitized message
        message_text = validation["sanitized_message"]

        # Show warning if security issues detected
        if validation.get("security_flags"):
            await update.message.reply_text(
                "⚠️ Ваш запрос был обработан с особой осторожностью.\n"
                "Продолжаю обработку вашего сообщения..."
            )
        
        # Show processing message
        processing_msg = await update.message.reply_text("🤔 Обрабатываю ваш запрос...")
        
        try:
            # Create dependencies and run agent with user message
            deps = create_study_buddy_dependencies(
                session_id=f"telegram_{user_id}",
                user_id=user_id
            )
            
            # Run agent with automatic Langfuse tracing using sanitized input
            result = await study_buddy_agent.run(message_text, deps=deps)
            
            # Delete processing message and send result
            await processing_msg.delete()
            await update.message.reply_text(result.output)
            
        except Exception as e:
            logger.error(f"Error handling message: {e}")
            await processing_msg.edit_text(
                "❌ Произошла ошибка при обработке сообщения. Попробуйте использовать команды /help"
            )
    
    async def error_handler(self, update: object, context: ContextTypes.DEFAULT_TYPE):
        """Log errors caused by Updates and notify users when appropriate."""
        logger.error(f"Update {update} caused error {context.error}")

        # Try to send user-friendly error message if possible
        if update and hasattr(update, 'message') and update.message:
            try:
                error_message = (
                    "❌ Произошла техническая ошибка при обработке вашего запроса.\n\n"
                    "🔧 Что можно сделать:\n"
                    "• Попробуйте повторить запрос через несколько секунд\n"
                    "• Используйте команду /help для справки\n"
                    "• Проверьте правильность написания команды\n\n"
                    "Если ошибка повторяется, попробуйте перезапустить бота командой /start"
                )
                await update.message.reply_text(error_message)
            except Exception as e:
                logger.error(f"Failed to send error message to user: {e}")
    
    def start_polling(self):
        """Start the bot with polling (synchronous method)."""
        logger.info("Starting Telegram bot...")
        
        # Skip token validation due to connectivity issues - let PTB handle it
        logger.info("Skipping token validation due to network issues...")
        
        # Add error handler
        self.application.add_error_handler(self.error_handler)
        
        # Use the synchronous run_polling method
        try:
            logger.info("Starting bot polling with extended timeouts...")
            logger.info("This may take several minutes due to network connectivity...")
            
            # This is a blocking synchronous call
            self.application.run_polling(
                timeout=60,                # 1 minute timeout for each poll request
                bootstrap_retries=5,       # More retries
                close_loop=False,
                stop_signals=None
            )
        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
        except Exception as e:
            logger.error(f"Bot polling failed: {e}")
            logger.error("This might be due to network connectivity issues.")
            logger.error("Try using VPN or check your firewall settings.")
            raise
    
    def run_polling(self):
        """Run the bot with polling (blocking call)."""
        self.start_polling()


async def main():
    """Main function to run the Telegram bot."""
    if not settings.telegram_bot_token:
        logger.error("TELEGRAM_BOT_TOKEN not found in settings. Please set it in your .env file.")
        return
    
    bot = StudyBuddyTelegramBot(settings.telegram_bot_token)
    await bot.start_polling()


if __name__ == "__main__":
    asyncio.run(main())