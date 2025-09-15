"""
Test for get_all_courses_progress_tool functionality.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from ai_study_buddy.tools import get_all_courses_progress_tool
from ai_study_buddy.dependencies import create_study_buddy_dependencies


async def test_all_courses_progress():
    """Test the get_all_courses_progress_tool function with real data."""
    try:
        # Create dependencies
        deps = create_study_buddy_dependencies(
            session_id="test_session",
            user_id="77594911"  # Using the user ID from the screenshots
        )
        
        # Test the new function
        print("Тестирование функции get_all_courses_progress_tool...")
        result = await get_all_courses_progress_tool(
            deps.mem0_client,
            "77594911"
        )
        
        # Print results
        print(f"Success: {result['success']}")
        if result['success']:
            print(f"Found {result['courses_count']} courses")
            print(f"Current learning topic: {result['current_learning_topic']}")
            print("\nDetailed message:")
            print(result['message'])
            
            print("\nCourse details:")
            for course in result['courses']:
                print(f"- {course['learning_topic']}: {course['completed_lessons']}/{course['total_lessons']} lessons")
                print(f"  Active: {course['is_active_course']}")
                print(f"  Google Doc: {course['google_doc_url']}")
                for lesson in course['lessons']:
                    status = "✅" if lesson['is_lesson_completed'] else "⏳"
                    score = f" ({lesson['quiz_score']:.0f}%)" if lesson['quiz_score'] > 0 else ""
                    print(f"    {status} {lesson['order']}. {lesson['title']}{score}")
                print()
        else:
            print(f"Error: {result.get('error', 'Unknown error')}")
            print(f"Message: {result.get('message', '')}")
        
    except Exception as e:
        print(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_all_courses_progress())