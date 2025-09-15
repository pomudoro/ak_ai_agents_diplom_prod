"""
Test script to verify that the /study command creates exactly 3 entities in Mem0
with the correct metadata structure.
"""

import asyncio
import json
from datetime import datetime
from unittest.mock import AsyncMock, Mock

from ai_study_buddy.tools import generate_study_plan_tool
from ai_study_buddy.models import StudyPlanResponse, StudyPlanModule
from ai_study_buddy.dependencies import Mem0Client, N8nWebhookClient


async def test_study_command_entities():
    """Test that /study command creates exactly 3 entities with correct metadata."""
    
    # Mock N8n response with study plan
    mock_study_plan = StudyPlanResponse(
        user_id="77594911",
        learning_topic="писание", 
        google_document_id="doc_17577896134_77594911",
        modules=[
            StudyPlanModule(order=1, title="Введение в писание", module_id="1"),
            StudyPlanModule(order=2, title="Основы писание", module_id="2"),
            StudyPlanModule(order=3, title="Продвинутые темы писание", module_id="3")
        ]
    )
    
    # Mock N8n client
    mock_n8n_client = AsyncMock(spec=N8nWebhookClient)
    mock_n8n_client.generate_study_plan.return_value = mock_study_plan
    
    # Mock Mem0 client with memory storage
    stored_memories = []
    
    async def mock_add_memory(user_id, content, metadata):
        """Mock add_memory function that stores memories for verification."""
        try:
            memory = {
                "user_id": user_id,
                "content": content,
                "metadata": metadata,
                "timestamp": datetime.now().isoformat()
            }
            stored_memories.append(memory)
            print(f"[OK] Stored memory: {metadata.get('type', 'unknown')} - {content[:50]}...")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to add memory: {e}")
            return False
    
    mock_mem0_client = AsyncMock(spec=Mem0Client)
    mock_mem0_client.add_memory.side_effect = mock_add_memory
    
    # Test the function
    result = await generate_study_plan_tool(
        n8n_client=mock_n8n_client,
        mem0_client=mock_mem0_client,
        user_id="77594911",
        learning_topic="писание"
    )
    
    # Verify the result
    print(f"\n=== RESULT ===")
    print(f"Success: {result['success']}")
    print(f"Entities created: {result.get('entities_created', 'unknown')}")
    print(f"Message: {result['message']}")
    
    # Verify exactly 3 entities were created
    assert len(stored_memories) == 3, f"Expected 3 entities, got {len(stored_memories)}"
    print(f"\n[OK] Created exactly 3 entities")
    
    # Verify entity types
    entity_types = [memory["metadata"]["type"] for memory in stored_memories]
    expected_types = ["google_document_id", "lesson_plan", "user_preference"]
    
    assert set(entity_types) == set(expected_types), f"Expected types {expected_types}, got {entity_types}"
    print(f"[OK] All required entity types present: {entity_types}")
    
    # Verify each entity structure
    for memory in stored_memories:
        metadata = memory["metadata"]
        entity_type = metadata["type"]
        
        print(f"\n=== ENTITY: {entity_type.upper()} ===")
        print(f"Content: {memory['content']}")
        print(f"Metadata: {json.dumps(metadata, indent=2, ensure_ascii=False)}")
        
        # Verify common fields
        assert "user_id" in metadata or metadata.get("type") == "user_preference"
        
        if entity_type == "google_document_id":
            # Verify Google Document ID entity
            assert metadata["learning_topic"] == "писание"
            assert metadata["google_document_id"] == "doc_17577896134_77594911"
            assert "created_at" in metadata
            print("[OK] Google Document ID entity structure correct")
            
        elif entity_type == "lesson_plan":
            # Verify Study Plan entity with quiz_score and is_lesson_completed
            assert metadata["learning_topic"] == "писание"
            assert metadata["total_lessons"] == 3
            assert "lessons" in metadata
            assert len(metadata["lessons"]) == 3
            
            # Verify each lesson has required fields
            for lesson in metadata["lessons"]:
                assert "order" in lesson
                assert "title" in lesson
                assert "module_id" in lesson
                assert "quiz_score" in lesson
                assert "is_lesson_completed" in lesson
                assert lesson["quiz_score"] == 0
                assert lesson["is_lesson_completed"] == False
            
            print("[OK] Study Plan entity structure correct")
            print(f"  - Lessons: {[lesson['title'] for lesson in metadata['lessons']]}")
            print(f"  - All quiz_score = 0: {all(lesson['quiz_score'] == 0 for lesson in metadata['lessons'])}")
            print(f"  - All is_lesson_completed = False: {all(lesson['is_lesson_completed'] == False for lesson in metadata['lessons'])}")
            
        elif entity_type == "user_preference":
            # Verify Current Learning Topic entity
            assert metadata["preference_type"] == "current_learning_topic"
            assert "updated_at" in metadata
            assert "current_learning_topic is писание" in memory["content"]
            print("[OK] Current Learning Topic entity structure correct")
    
    print(f"\nAll tests passed! The /study command creates exactly 3 entities with correct structure.")
    return True


async def main():
    """Run the test."""
    try:
        await test_study_command_entities()
        print("\n[SUCCESS] All entity creation tests passed!")
    except Exception as e:
        print(f"\n[FAILED] {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())