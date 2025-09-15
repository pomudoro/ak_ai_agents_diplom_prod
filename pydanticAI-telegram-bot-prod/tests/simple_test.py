"""
Simplified test to debug the study command implementation.
"""

import asyncio
import sys
import json
from datetime import datetime
from unittest.mock import AsyncMock

# Try to import our modules
try:
    from ai_study_buddy.tools import generate_study_plan_tool
    from ai_study_buddy.models import StudyPlanResponse, StudyPlanModule
    from ai_study_buddy.dependencies import Mem0Client, N8nWebhookClient
    print("All imports successful")
except Exception as e:
    print(f"Import error: {e}")
    sys.exit(1)


async def simple_test():
    """Simple test to verify 3 entities creation."""
    
    print("Creating mock data...")
    
    # Mock N8n response with Russian text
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
    
    # Store memories for verification
    stored_memories = []
    
    async def capture_memory(user_id, content, metadata):
        stored_memories.append({
            "user_id": user_id,
            "content": content,
            "metadata": metadata
        })
        print(f"Captured: {metadata.get('type', 'unknown')}")
        return True
    
    mock_mem0_client = AsyncMock(spec=Mem0Client)
    mock_mem0_client.add_memory.side_effect = capture_memory
    
    # Call the function
    print("Calling generate_study_plan_tool...")
    try:
        result = await generate_study_plan_tool(
            n8n_client=mock_n8n_client,
            mem0_client=mock_mem0_client,
            user_id="77594911",
            learning_topic="писание"
        )
        
        print(f"Result success: {result.get('success', False)}")
        print(f"Error: {result.get('error', 'None')}")
        print(f"Entities stored: {len(stored_memories)}")
        
        for i, memory in enumerate(stored_memories, 1):
            print(f"\nEntity {i}: {memory['metadata'].get('type', 'unknown')}")
            print(f"Content: {memory['content'][:100]}...")
            
        if len(stored_memories) == 3:
            print("\n[SUCCESS] Created exactly 3 entities!")
        else:
            print(f"\n[ERROR] Expected 3 entities, got {len(stored_memories)}")
            
    except Exception as e:
        print(f"Function call failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(simple_test())