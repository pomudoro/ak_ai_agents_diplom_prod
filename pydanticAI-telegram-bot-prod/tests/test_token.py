#!/usr/bin/env python3
"""
Quick test script to validate Telegram bot token.
"""

import asyncio
import aiohttp
from pathlib import Path
import sys

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from ai_study_buddy.settings import settings

async def test_token():
    """Test if the Telegram bot token is valid."""
    token = settings.telegram_bot_token
    
    if not token:
        print("ERROR: TELEGRAM_BOT_TOKEN not found in settings")
        return False
    
    print(f"Testing token: {token[:10]}...")
    
    try:
        async with aiohttp.ClientSession() as session:
            url = f"https://api.telegram.org/bot{token}/getMe"
            print(f"Making request to: {url}")
            
            timeout = aiohttp.ClientTimeout(total=30)
            async with session.get(url, timeout=timeout) as response:
                print(f"Response status: {response.status}")
                
                if response.status == 200:
                    data = await response.json()
                    print(f"Response data: {data}")
                    
                    if data.get('ok'):
                        bot_info = data.get('result', {})
                        print("SUCCESS: Bot token is valid!")
                        print(f"Bot username: @{bot_info.get('username', 'unknown')}")
                        print(f"Bot name: {bot_info.get('first_name', 'unknown')}")
                        return True
                    else:
                        print(f"ERROR: API returned error: {data.get('description', 'Unknown error')}")
                        return False
                else:
                    text = await response.text()
                    print(f"ERROR: HTTP Error {response.status}: {text}")
                    return False
                    
    except asyncio.TimeoutError:
        print("TIMEOUT: Request timed out - check your internet connection")
        return False
    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_token())
    if result:
        print("SUCCESS: Token test passed! You can run the bot.")
    else:
        print("FAILED: Token test failed. Please check your .env file.")
    sys.exit(0 if result else 1)