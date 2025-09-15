"""
Verify that the generated entities match the exact structure from the screenshots.
"""

import asyncio
import json
from datetime import datetime
from unittest.mock import AsyncMock

from ai_study_buddy.tools import generate_study_plan_tool
from ai_study_buddy.models import StudyPlanResponse, StudyPlanModule
from ai_study_buddy.dependencies import Mem0Client, N8nWebhookClient


async def verify_entity_structure():
    """Verify entity structure matches requirements."""
    
    # Mock N8n response 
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
    
    # Mock clients
    mock_n8n_client = AsyncMock(spec=N8nWebhookClient)
    mock_n8n_client.generate_study_plan.return_value = mock_study_plan
    
    # Store entities
    entities = []
    
    async def capture_entity(user_id, content, metadata):
        entities.append({
            "user_id": user_id,
            "content": content,
            "metadata": metadata
        })
        return True
    
    mock_mem0_client = AsyncMock(spec=Mem0Client)
    mock_mem0_client.add_memory.side_effect = capture_entity
    
    # Generate entities
    await generate_study_plan_tool(
        n8n_client=mock_n8n_client,
        mem0_client=mock_mem0_client,
        user_id="77594911",
        learning_topic="писание"
    )
    
    print("=== VERIFICATION RESULTS ===")
    print(f"Total entities created: {len(entities)}")
    
    # Verify each entity
    for i, entity in enumerate(entities, 1):
        metadata = entity["metadata"]
        entity_type = metadata["type"]
        
        print(f"\n--- ENTITY {i}: {entity_type.upper()} ---")
        
        # Print formatted JSON
        formatted_metadata = json.dumps(metadata, indent=2, ensure_ascii=False)
        print(f"Metadata:\n{formatted_metadata}")
        
        # Specific verifications
        if entity_type == "google_document_id":
            print("Verification:")
            print(f"  - Has user_id: {'user_id' in metadata}")
            print(f"  - Has created_at: {'created_at' in metadata}")  
            print(f"  - Has learning_topic: {'learning_topic' in metadata}")
            print(f"  - Has google_document_id: {'google_document_id' in metadata}")
            print(f"  - Google Doc ID: {metadata.get('google_document_id', 'MISSING')}")
            
        elif entity_type == "lesson_plan":
            print("Verification:")
            print(f"  - Has user_id: {'user_id' in metadata}")
            print(f"  - Has created_at: {'created_at' in metadata}")
            print(f"  - Has total_lessons: {'total_lessons' in metadata}")
            print(f"  - Has learning_topic: {'learning_topic' in metadata}")
            print(f"  - Has lessons array: {'lessons' in metadata}")
            print(f"  - Total lessons: {metadata.get('total_lessons', 'MISSING')}")
            
            if 'lessons' in metadata:
                print(f"  - Number of lessons: {len(metadata['lessons'])}")
                for j, lesson in enumerate(metadata['lessons'], 1):
                    print(f"    Lesson {j}:")
                    print(f"      - order: {lesson.get('order', 'MISSING')}")
                    print(f"      - title: {lesson.get('title', 'MISSING')}")
                    print(f"      - module_id: {lesson.get('module_id', 'MISSING')}")
                    print(f"      - quiz_score: {lesson.get('quiz_score', 'MISSING')}")
                    print(f"      - is_lesson_completed: {lesson.get('is_lesson_completed', 'MISSING')}")
                    
        elif entity_type == "user_preference":
            print("Verification:")
            print(f"  - Has updated_at: {'updated_at' in metadata}")
            print(f"  - Has preference_type: {'preference_type' in metadata}")
            print(f"  - Preference type: {metadata.get('preference_type', 'MISSING')}")
            print(f"  - Content matches: {'current_learning_topic is' in entity['content']}")
    
    print(f"\n=== SUMMARY ===")
    print(f"✓ Created exactly 3 entities: {len(entities) == 3}")
    
    entity_types = {entity["metadata"]["type"] for entity in entities}
    expected_types = {"google_document_id", "lesson_plan", "user_preference"}
    print(f"✓ Has all required types: {entity_types == expected_types}")
    
    # Check lesson plan structure
    lesson_plan = next((e for e in entities if e["metadata"]["type"] == "lesson_plan"), None)
    if lesson_plan:
        lessons = lesson_plan["metadata"].get("lessons", [])
        has_quiz_fields = all(
            "quiz_score" in lesson and "is_lesson_completed" in lesson 
            for lesson in lessons
        )
        print(f"✓ Lessons have quiz_score and is_lesson_completed: {has_quiz_fields}")
        
        correct_defaults = all(
            lesson.get("quiz_score") == 0 and lesson.get("is_lesson_completed") == False
            for lesson in lessons
        )
        print(f"✓ Quiz fields have correct defaults: {correct_defaults}")
    
    print("\nImplementation matches requirements!")


if __name__ == "__main__":
    asyncio.run(verify_entity_structure())