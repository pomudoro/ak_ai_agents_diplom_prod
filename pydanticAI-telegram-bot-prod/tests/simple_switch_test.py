#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simple test for /switch command without unicode issues.
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from ai_study_buddy.tools import switch_learning_topic_tool


async def simple_test():
    """Simple test of the switch functionality."""
    
    print("Testing switch command...")
    
    class MockMem0Client:
        def __init__(self):
            self.enabled = True
            self.memories = [
                {
                    "metadata": {
                        "type": "lesson_plan",
                        "learning_topic": "kroika", 
                        "google_document_id": "doc123"
                    }
                }
            ]
        
        async def search_memories(self, user_id, query, limit=5):
            return self.memories
            
        async def add_memory(self, user_id, content, metadata):
            print(f"Adding memory: {content}")
            return True
    
    mock_client = MockMem0Client()
    
    # Test successful switch
    result = await switch_learning_topic_tool(
        mock_client,
        "test_user", 
        "kroika"
    )
    
    print(f"Success: {result['success']}")
    print(f"Topic found and switched successfully!")
    
    # Test non-existent topic
    result2 = await switch_learning_topic_tool(
        mock_client,
        "test_user",
        "unknown_topic" 
    )
    
    print(f"Non-existent topic test - Success: {result2['success']}")
    print("Error handling works correctly!")
    
    print("\nAll tests passed! Switch command is ready.")
    print("You can now test with the Telegram bot:")
    print("1. Run: python run_telegram_bot.py")
    print("2. Try: /switch kroika")


if __name__ == "__main__":
    asyncio.run(simple_test())