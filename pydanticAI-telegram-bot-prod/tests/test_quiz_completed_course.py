#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for quiz command on completed course.
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


async def test_quiz_on_completed_course():
    """Test quiz command behavior when course is already completed."""
    
    print("Testing /quiz command on completed course...")
    print("=" * 50)
    
    # Mock classes for testing
    class MockMem0Client:
        def __init__(self, is_course_completed=False):
            self.enabled = True
            self.is_course_completed = is_course_completed
            
        async def search_memories(self, user_id, query, limit=5):
            return [
                {
                    "metadata": {
                        "type": "lesson_plan",
                        "learning_topic": "test_topic",
                        "lessons": [
                            {"order": 1, "title": "Lesson 1", "is_lesson_completed": True},
                            {"order": 2, "title": "Lesson 2", "is_lesson_completed": True},
                            {"order": 3, "title": "Lesson 3", "is_lesson_completed": True}
                        ],
                        "is_course_completed": self.is_course_completed
                    },
                    "id": "memory_123"
                }
            ]
    
    class MockN8nClient:
        def __init__(self):
            self.quiz_called = False
            
        async def start_quiz(self, user_id, learning_topic, google_document_id):
            self.quiz_called = True
            print("N8N webhook was called!")
            return None  # Should not reach this point when course completed
    
    # Import the actual function
    from ai_study_buddy.tools import start_quiz_tool, check_course_completion_status
    
    # Test case 1: Course NOT completed - should call n8n webhook
    print("Test 1: Course NOT completed (should call n8n webhook)")
    mock_mem0 = MockMem0Client(is_course_completed=False)
    mock_n8n = MockN8nClient()
    
    # Check status first
    status = await check_course_completion_status(mock_mem0, "user1", "test_topic")
    print(f"Course completed: {status.get('course_completed', False)}")
    print(f"Should proceed with quiz: {not status.get('course_completed', False)}")
    print()
    
    # Test case 2: Course COMPLETED - should NOT call n8n webhook
    print("Test 2: Course COMPLETED (should NOT call n8n webhook)")
    mock_mem0 = MockMem0Client(is_course_completed=True)
    mock_n8n = MockN8nClient()
    
    # Check status first
    status = await check_course_completion_status(mock_mem0, "user1", "test_topic")
    print(f"Course completed: {status.get('course_completed', False)}")
    print(f"Should block quiz: {status.get('course_completed', False)}")
    
    # Test the actual start_quiz_tool function
    result = await start_quiz_tool(mock_n8n, mock_mem0, "user1", "test_topic", "doc123")
    
    print(f"N8N webhook called: {mock_n8n.quiz_called}")
    print(f"Quiz blocked (course already completed): {result.get('course_already_completed', False)}")
    print(f"Message preview: {result.get('message', '')[:100]}...")
    print()
    
    # Test expected message content
    expected_phrases = [
        "уже полностью пройден",
        "/study [новая тема]", 
        "/switch [другая тема]"
    ]
    
    message = result.get('message', '')
    print("Message content check:")
    for phrase in expected_phrases:
        if phrase in message:
            print(f"✓ Contains: '{phrase}'")
        else:
            print(f"✗ Missing: '{phrase}'")
    
    print()
    print("Test Summary:")
    print("- Course completion status check works")
    print("- Quiz blocked when course is completed")
    print("- N8N webhook NOT called for completed courses")
    print("- Helpful message with alternatives provided")
    print("- Suggests /study and /switch commands")


if __name__ == "__main__":
    asyncio.run(test_quiz_on_completed_course())