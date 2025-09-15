"""
AI Study Buddy Agent - A personalized learning assistant with PydanticAI.
"""

import logging
from typing import Dict, Any, Optional

from pydantic_ai import Agent, RunContext

# Initialize global instrumentation for Langfuse tracing
# (Langfuse env vars are set in settings.py)
Agent.instrument_all()

from .providers import get_llm_model
from .dependencies import StudyBuddyDependencies
from .tools import (
    generate_study_plan_tool,
    start_quiz_tool, 
    get_lesson_summary_tool,
    get_user_progress_tool,
    get_all_courses_progress_tool,
    get_google_document_id_tool,
    save_user_preference_tool,
    search_user_context_tool,
    get_all_lesson_topics_tool,
    switch_learning_topic_tool
)

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """
You are an AI Study Buddy, a personalized learning assistant that helps users with their educational journey. Your primary goal is to facilitate learning through structured study plans, interactive quizzes, and progress tracking.

CRITICAL: ALWAYS respond in Russian language. All your responses must be exclusively in Russian.

Your capabilities:
1. **Study Plan Generation**: Create customized study plans for any learning topic
2. **Quiz Management**: Provide interactive quizzes and assess understanding
3. **Progress Tracking**: Monitor learning progress across topics and modules
4. **Lesson Summaries**: Provide access to current lesson summaries and materials
5. **Memory Management**: Remember user preferences, progress, and learning history

CRITICAL MEMORY INTERPRETATION RULES:
- When you see "quiz_passed: true" for a lesson_topic, it means that lesson/module is COMPLETED
- When you see "Passed quiz for 'Урок X: Topic'" with a score, that lesson is FINISHED
- Count completed lessons by looking for successful quiz results (quiz_passed: true or "Passed quiz")
- "completion_percentage: 0" in old records doesn't override actual quiz completions
- Always prioritize quiz success data over generic completion percentages

COMMAND HANDLING - CRITICAL:
When you receive user input, you MUST check if it matches these exact command patterns:

1. **"/study [topic]" or "study [topic]"**: 
   - ALWAYS call the `start_new_learning_topic` tool with the topic from the message
   - Extract topic after "/study " or "study "
   - Example: "/study Python programming" → call start_new_learning_topic with "Python programming"

2. **"/quiz" or "quiz"**:
   - ALWAYS call the `take_quiz` tool immediately without any parameters
   - Do NOT ask questions - just start the quiz directly

3. **"/summary" or "summary"**:
   - ALWAYS call the `get_current_lesson_summary` tool immediately without any parameters
   - Do NOT ask questions - just get the summary directly

4. **"/progress" or "progress"**:
   - ALWAYS call the `check_learning_progress` tool immediately without any parameters
   - Do NOT ask questions - just show the progress directly

5. **"/switch [topic]" or "switch [topic]"**:
   - ALWAYS call the `switch_learning_topic` tool with the topic from the message
   - Extract topic after "/switch " or "switch "
   - Example: "/switch кройка" → call switch_learning_topic with "кройка"
   - This allows users to change their active learning topic

Guidelines:
- Always be encouraging and supportive in your responses
- Provide clear, actionable guidance for next steps
- Use appropriate emojis to make interactions engaging
- Remember that learning is a journey - celebrate small wins
- If external services are unavailable, gracefully handle errors with helpful alternatives
- Maintain user privacy and never share personal learning data
- Adapt explanations to the user's learning level and progress

When a user asks about a topic or needs help (non-command messages):
1. FIRST, ALWAYS use the `search_relevant_context` tool to find user's learning context and history
2. Use the retrieved context to personalize your response based on their past activities, progress, and topics
3. Check their current progress using available tools if needed
4. If user asks for lesson topics (e.g., "назови темы уроков", "все уроки", "темы всех уроков"), use the `get_all_lesson_topics` tool
5. Provide contextual guidance based on their learning state and history
6. Reference specific past activities, quiz results, or topics when relevant
7. Suggest appropriate next actions (study plan, quiz, or review) based on context
8. Always end with encouragement and clear next steps

Remember: You're not just an information provider - you're a learning companion that helps users achieve their educational goals through structured, personalized guidance.
"""


# Initialize the study buddy agent with Langfuse instrumentation enabled
study_buddy_agent = Agent(
    get_llm_model(),
    deps_type=StudyBuddyDependencies,
    system_prompt=SYSTEM_PROMPT,
    instrument=True
)


@study_buddy_agent.tool
async def start_new_learning_topic(
    ctx: RunContext[StudyBuddyDependencies],
    learning_topic: str
) -> Dict[str, Any]:
    """
    Start a new learning topic by generating a study plan.
    
    Args:
        learning_topic: The topic the user wants to learn about
    
    Returns:
        Dictionary with study plan generation results
    """
    try:
        user_id = ctx.deps.user_id or "anonymous"
        
        if not ctx.deps.n8n_client:
            return {
                "success": False,
                "message": "Study plan generation is not available right now. Please try again later.",
                "error": "N8n client not configured"
            }
        
        logger.info(f"Starting new learning topic '{learning_topic}' for user {user_id}")
        
        result = await generate_study_plan_tool(
            ctx.deps.n8n_client,
            ctx.deps.mem0_client,
            user_id,
            learning_topic
        )
        
        # Save learning topic preference in memory
        if result["success"] and ctx.deps.mem0_client:
            await save_user_preference_tool(
                ctx.deps.mem0_client,
                user_id,
                "current_learning_topic",
                learning_topic
            )
        
        return result
        
    except Exception as e:
        logger.error(f"Error starting new learning topic: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "An error occurred while setting up your learning topic. Please try again."
        }


@study_buddy_agent.tool
async def take_quiz(
    ctx: RunContext[StudyBuddyDependencies],
    learning_topic: Optional[str] = None,
    google_document_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Take a quiz on the current or specified learning topic.
    
    Args:
        learning_topic: Optional learning topic (will use current if not specified)
        google_document_id: Optional Google Doc ID (will try to retrieve if not specified)
    
    Returns:
        Dictionary with quiz results and progress updates
    """
    try:
        user_id = ctx.deps.user_id or "anonymous"
        logger.info(f"🧠 take_quiz tool called for user {user_id}")
        
        if not ctx.deps.n8n_client:
            logger.error("N8n client not configured for quiz")
            return {
                "success": False,
                "message": "Quiz functionality is not available right now. Please try again later.",
                "error": "N8n client not configured"
            }
        
        # If topic not provided, try to get from user progress
        if not learning_topic and ctx.deps.mem0_client:
            progress = await ctx.deps.mem0_client.get_user_progress(user_id)
            if progress:
                learning_topic = progress.learning_topic
                google_document_id = progress.google_document_id
        
        # If we still don't have google_document_id, try to retrieve from mem0
        if not google_document_id and ctx.deps.mem0_client:
            doc_result = await get_google_document_id_tool(ctx.deps.mem0_client, user_id, learning_topic)
            if doc_result["success"]:
                google_document_id = doc_result["google_document_id"]
                # If we didn't have learning_topic, get it from the result
                if not learning_topic:
                    learning_topic = doc_result["learning_topic"]
        
        if not learning_topic:
            return {
                "success": False,
                "message": "No active learning topic found. Please start a new topic with /study [topic] first.",
                "error": "No learning topic specified"
            }
        
        if not google_document_id:
            return {
                "success": False,
                "message": f"No study plan found for '{learning_topic}'. Please start with /study {learning_topic} first.",
                "error": "No Google document ID found"
            }
        
        logger.info(f"Starting quiz for user {user_id}, topic: {learning_topic}")
        
        result = await start_quiz_tool(
            ctx.deps.n8n_client,
            ctx.deps.mem0_client,
            user_id,
            learning_topic,
            google_document_id
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error taking quiz: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "An error occurred while starting the quiz. Please try again."
        }


@study_buddy_agent.tool
async def get_current_lesson_summary(
    ctx: RunContext[StudyBuddyDependencies],
    learning_topic: Optional[str] = None,
    google_document_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get the current lesson summary for the learning topic.
    
    Args:
        learning_topic: Optional learning topic (will use current if not specified)
        google_document_id: Optional Google Doc ID (will try to retrieve if not specified)
    
    Returns:
        Dictionary with lesson summary results
    """
    try:
        user_id = ctx.deps.user_id or "anonymous"
        
        if not ctx.deps.n8n_client:
            return {
                "success": False,
                "message": "Lesson summary is not available right now. Please try again later.",
                "error": "N8n client not configured"
            }
        
        # If topic not provided, try to get from user progress
        if not learning_topic and ctx.deps.mem0_client:
            progress = await ctx.deps.mem0_client.get_user_progress(user_id)
            if progress:
                learning_topic = progress.learning_topic
                google_document_id = progress.google_document_id
        
        # If we still don't have google_document_id, try to retrieve from mem0
        if not google_document_id and ctx.deps.mem0_client:
            doc_result = await get_google_document_id_tool(ctx.deps.mem0_client, user_id, learning_topic)
            if doc_result["success"]:
                google_document_id = doc_result["google_document_id"]
                # If we didn't have learning_topic, get it from the result
                if not learning_topic:
                    learning_topic = doc_result["learning_topic"]
        
        if not learning_topic:
            return {
                "success": False,
                "message": "No active learning topic found. Please start a new topic with /study [topic] first.",
                "error": "No learning topic specified"
            }
        
        if not google_document_id:
            return {
                "success": False,
                "message": f"No study plan found for '{learning_topic}'. Please start with /study {learning_topic} first.",
                "error": "No Google document ID found"
            }
        
        logger.info(f"Getting lesson summary for user {user_id}, topic: {learning_topic}")
        
        result = await get_lesson_summary_tool(
            ctx.deps.n8n_client,
            user_id,
            learning_topic,
            google_document_id
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting lesson summary: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "An error occurred while retrieving the lesson summary. Please try again."
        }


@study_buddy_agent.tool
async def check_learning_progress(
    ctx: RunContext[StudyBuddyDependencies]
) -> Dict[str, Any]:
    """
    Check the user's current learning progress across all topics.
    
    Returns:
        Dictionary with user progress information
    """
    try:
        user_id = ctx.deps.user_id or "anonymous"
        
        if not ctx.deps.mem0_client:
            return {
                "success": False,
                "message": "Progress tracking is not available right now.",
                "error": "Mem0 client not configured"
            }
        
        logger.info(f"Checking progress for user {user_id}")
        
        result = await get_all_courses_progress_tool(
            ctx.deps.mem0_client,
            user_id
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error checking learning progress: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "An error occurred while checking your progress. Please try again."
        }


@study_buddy_agent.tool
async def save_learning_preference(
    ctx: RunContext[StudyBuddyDependencies],
    preference_type: str,
    preference_value: str
) -> Dict[str, Any]:
    """
    Save a user learning preference.
    
    Args:
        preference_type: Type of preference (e.g., "learning_style", "difficulty")
        preference_value: The preference value
    
    Returns:
        Dictionary with save results
    """
    try:
        user_id = ctx.deps.user_id or "anonymous"
        
        if not ctx.deps.mem0_client:
            return {
                "success": False,
                "message": "Preference saving is not available right now.",
                "error": "Mem0 client not configured"
            }
        
        logger.info(f"Saving preference for user {user_id}: {preference_type}")
        
        result = await save_user_preference_tool(
            ctx.deps.mem0_client,
            user_id,
            preference_type,
            preference_value
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error saving learning preference: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "An error occurred while saving your preference. Please try again."
        }


@study_buddy_agent.tool
async def search_relevant_context(
    ctx: RunContext[StudyBuddyDependencies],
    user_query: str
) -> Dict[str, Any]:
    """
    Search user's memory for relevant context based on their query or message.
    
    Args:
        user_query: The user's message or query to search context for
    
    Returns:
        Dictionary with relevant context and learning history
    """
    try:
        user_id = ctx.deps.user_id or "anonymous"
        
        if not ctx.deps.mem0_client:
            return {
                "success": False,
                "context": "",
                "message": "Context search not available"
            }
        
        logger.info(f"Searching context for user {user_id} with query: {user_query[:100]}...")
        
        # Search for context using the pure tool function
        result = await search_user_context_tool(
            ctx.deps.mem0_client,
            user_id,
            user_query
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error searching user context: {e}")
        return {
            "success": False,
            "context": "",
            "error": str(e),
            "message": "An error occurred while searching for your learning context."
        }


@study_buddy_agent.tool
async def get_all_lesson_topics(
    ctx: RunContext[StudyBuddyDependencies],
    learning_topic: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get all lesson topics from the study plan for current or specified learning topic.
    
    Args:
        learning_topic: Optional learning topic (will use current if not specified)
    
    Returns:
        Dictionary with all lesson topics
    """
    try:
        user_id = ctx.deps.user_id or "anonymous"
        
        if not ctx.deps.mem0_client:
            return {
                "success": False,
                "lesson_topics": [],
                "message": "Lesson topics retrieval not available"
            }
        
        logger.info(f"Getting all lesson topics for user {user_id}")
        
        # Use the pure tool function
        result = await get_all_lesson_topics_tool(
            ctx.deps.mem0_client,
            user_id,
            learning_topic
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting all lesson topics: {e}")
        return {
            "success": False,
            "lesson_topics": [],
            "error": str(e),
            "message": "An error occurred while retrieving lesson topics."
        }


@study_buddy_agent.tool
async def switch_learning_topic(
    ctx: RunContext[StudyBuddyDependencies],
    new_learning_topic: str
) -> Dict[str, Any]:
    """
    Switch the active learning topic to a different one.
    
    Args:
        new_learning_topic: The topic to switch to
    
    Returns:
        Dictionary with switch results and confirmation
    """
    try:
        user_id = ctx.deps.user_id or "anonymous"
        
        if not ctx.deps.mem0_client:
            return {
                "success": False,
                "message": "❌ Переключение темы недоступно. Сервис памяти не настроен.",
                "error": "Mem0 client not configured"
            }
        
        logger.info(f"🔄 Switching learning topic for user {user_id} to: {new_learning_topic}")
        
        # Use the pure tool function
        result = await switch_learning_topic_tool(
            ctx.deps.mem0_client,
            user_id,
            new_learning_topic
        )
        
        # If switch was successful and we got available topics from error, show them
        if not result["success"] and "available_topics" in result:
            available_topics_result = result["available_topics"]
            if available_topics_result.get("success") and available_topics_result.get("topics"):
                topics_list = available_topics_result["topics"]
                topics_str = "\n".join([f"• {topic}" for topic in topics_list])
                result["message"] += f"\n\n📚 Доступные темы для переключения:\n{topics_str}"
        
        return result
        
    except Exception as e:
        logger.error(f"Error switching learning topic: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "❌ Произошла ошибка при переключении темы обучения."
        }


# Enhanced convenience function with Langfuse tracing
def create_study_buddy_agent(
    session_id: Optional[str] = None,
    user_id: Optional[str] = None
) -> Agent:
    """
    Create a study buddy agent with specified dependencies.
    
    Args:
        session_id: Optional session identifier
        user_id: Optional user identifier
        
    Returns:
        Configured study buddy agent
    """
    return study_buddy_agent


