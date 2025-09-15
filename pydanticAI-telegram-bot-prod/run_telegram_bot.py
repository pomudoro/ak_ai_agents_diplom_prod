#!/usr/bin/env python3
"""
Quick start script for running the AI Study Buddy Telegram bot.

This script provides a simple way to start the bot with proper error handling
and configuration validation.
"""

import asyncio
import sys
import logging
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Force clean import to ensure Langfuse tracing works
print("Clearing cached modules for fresh start...")
modules_to_clear = [module for module in list(sys.modules.keys()) 
                   if any(x in module for x in ['ai_study_buddy', 'telegram_bot'])]
for module in modules_to_clear:
    del sys.modules[module]
print(f"Cleared {len(modules_to_clear)} cached modules")

from ai_study_buddy.settings import settings
from telegram_bot import StudyBuddyTelegramBot

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('telegram_bot.log')
    ]
)

logger = logging.getLogger(__name__)


def validate_configuration():
    """Validate that required configuration is present."""
    errors = []
    
    if not settings.llm_api_key:
        errors.append("❌ LLM_API_KEY is required but not set")
    
    if not settings.telegram_bot_token:
        errors.append("❌ TELEGRAM_BOT_TOKEN is required but not set")
    
    if errors:
        logger.error("Configuration validation failed:")
        for error in errors:
            logger.error(error)
        logger.error("\n📝 Please check your .env file configuration")
        logger.error("💡 Copy .env.example to .env and fill in your API keys")
        return False
    
    return True


def show_integration_status():
    """Show status of optional integrations."""
    integrations = settings.validate_integrations()
    
    logger.info("🔧 Integration Status:")
    logger.info(f"  • LLM: ✅ Configured ({settings.llm_model})")
    logger.info(f"  • Telegram: ✅ Configured")
    logger.info(f"  • Mem0 Memory: {'✅ Enabled' if integrations['mem0'] else '❌ Disabled (optional)'}")
    logger.info(f"  • LangFuse Tracing: {'✅ Enabled' if integrations['langfuse'] else '❌ Disabled (optional)'}")
    logger.info(f"  • n8n Study Plans: {'✅ Enabled' if integrations['n8n_study_plan'] else '❌ Disabled (optional)'}")
    logger.info(f"  • n8n Quizzes: {'✅ Enabled' if integrations['n8n_quiz'] else '❌ Disabled (optional)'}")
    logger.info(f"  • n8n Summaries: {'✅ Enabled' if integrations['n8n_summary'] else '❌ Disabled (optional)'}")


def main():
    """Main function to start the Telegram bot."""
    logger.info("Starting AI Study Buddy Telegram Bot...")
    
    # Debug Langfuse setup
    import os
    print(f"Langfuse env check: SECRET={bool(os.getenv('LANGFUSE_SECRET_KEY'))}, PUBLIC={bool(os.getenv('LANGFUSE_PUBLIC_KEY'))}")
    
    try:
        from langfuse import get_client
        langfuse = get_client()
        print(f"Langfuse auth: {langfuse.auth_check()}")
    except Exception as e:
        print(f"Langfuse error: {e}")
    
    # Validate configuration
    if not validate_configuration():
        sys.exit(1)
    
    # Show integration status
    show_integration_status()
    
    # Create and start bot
    try:
        bot = StudyBuddyTelegramBot(settings.telegram_bot_token)
        logger.info("✅ Bot initialized successfully")
        logger.info("🚀 Starting polling for messages...")
        
        bot.start_polling()
        
    except KeyboardInterrupt:
        logger.info("👋 Bot stopped by user")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("👋 Goodbye!")