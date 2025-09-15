"""
External service integrations and dependencies for AI Study Buddy.
"""

import logging
import asyncio
import httpx
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime

from .models import (
    StudyPlanResponse, QuizResult, LessonSummary, 
    UserProgress, WebhookRequest, WebhookResponse, MemoryEntry
)
from .settings import settings

logger = logging.getLogger(__name__)


@dataclass
class StudyBuddyDependencies:
    """Dependencies for the AI Study Buddy agent."""
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    mem0_client: Optional['Mem0Client'] = None
    n8n_client: Optional['N8nWebhookClient'] = None
    langfuse_enabled: bool = False


class Mem0Client:
    """Client wrapper for mem0 memory management."""
    
    def __init__(self, api_key: Optional[str] = None, base_url: str = "https://api.mem0.ai"):
        self.api_key = api_key or settings.mem0_api_key
        self.base_url = base_url
        self.enabled = bool(self.api_key)
        
        if not self.enabled:
            logger.warning("Mem0 client created without API key - operations will be mocked")
    
    async def add_memory(self, user_id: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Add a memory entry for a user."""
        if not self.enabled:
            logger.info(f"Mock mem0 add_memory for user {user_id}: {content}")
            return True
        
        try:
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": f"Token {self.api_key}",
                    "Content-Type": "application/json"
                }
                data = {
                    "messages": [{"role": "user", "content": content}],
                    "user_id": user_id,
                    "agent_id": "ai_study_buddy"
                }
                
                # Add metadata if provided
                if metadata:
                    data["metadata"] = metadata
                
                response = await client.post(
                    f"{self.base_url}/v1/memories/",
                    headers=headers,
                    json=data,
                    timeout=30.0
                )
                
                if response.status_code in [200, 201]:
                    logger.info(f"Added memory for user {user_id}")
                    return True
                else:
                    logger.error(f"Failed to add memory: {response.status_code} - {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error adding memory: {e}")
            return False
    
    async def search_memories(self, user_id: str, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search user memories."""
        if not self.enabled:
            logger.info(f"Mock mem0 search for user {user_id}: {query}")
            return [{"content": f"Mock memory for {query}", "score": 0.9}]
        
        try:
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": f"Token {self.api_key}",
                    "Content-Type": "application/json"
                }
                data = {
                    "query": query,
                    "version": "v2",
                    "filters": {
                        "AND": [
                            {
                                "user_id": user_id
                            }
                        ]
                    }
                }
                
                response = await client.post(
                    f"{self.base_url}/v2/memories/search/",
                    headers=headers,
                    json=data,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    result_data = response.json()
                    logger.debug(f"Raw mem0 response: {result_data}")
                    logger.info(f"Response type: {type(result_data)}")
                    
                    # v2 API returns memories in "memories" field
                    if isinstance(result_data, dict):
                        memories = result_data.get("memories", [])
                        logger.info(f"Extracted {len(memories)} memories from dict response")
                        return memories
                    elif isinstance(result_data, list):
                        logger.info(f"Direct list response with {len(result_data)} items")
                        return result_data
                    else:
                        logger.warning(f"Unexpected response type: {type(result_data)}")
                        return []
                else:
                    logger.error(f"Failed to search memories: {response.status_code} - {response.text}")
                    logger.error(f"Request data: {data}")
                    return []
                    
        except Exception as e:
            logger.error(f"Error searching memories: {e}")
            return []
    
    async def get_current_learning_topic(self, user_id: str) -> Optional[str]:
        """Get current learning topic from user preferences."""
        try:
            memories = await self.search_memories(user_id, "current_learning_topic")
            logger.info(f"Retrieved {len(memories)} memories for current_learning_topic")
            
            # Find the most recent topic preference
            for memory in memories:
                if isinstance(memory, dict):
                    content = memory.get("memory", "") or memory.get("content", "")
                    logger.info(f"Checking topic memory: {content[:100]}...")
                    
                    if "current_learning_topic" in content.lower() or "Current learning topic" in content:
                        try:
                            # Parse format: "current_learning_topic is тема" or "User preference: current_learning_topic = тема"
                            if " is " in content:
                                topic = content.split(" is ")[-1].strip()
                                logger.info(f"Found current learning topic (is format): {topic}")
                                return topic
                            elif "=" in content:
                                topic = content.split("=")[-1].strip()
                                logger.info(f"Found current learning topic (= format): {topic}")
                                return topic
                        except Exception as e:
                            logger.error(f"Error parsing learning topic: {e}")
                            continue
            
            logger.info(f"No current learning topic found for user {user_id}")
            return None
            
        except Exception as e:
            logger.error(f"Error getting current learning topic: {e}")
            return None

    async def get_user_progress(self, user_id: str) -> Optional[UserProgress]:
        """Get user progress from memories."""
        try:
            # First get the current learning topic
            learning_topic = await self.get_current_learning_topic(user_id)
            if not learning_topic:
                return None
            
            # Search for progress memories
            memories = await self.search_memories(user_id, "learning progress")
            logger.info(f"Retrieved {len(memories)} memories for user progress")
            
            # Find the most recent progress entry
            for memory in memories:
                # Handle case where memory might be a dict or have different structure
                if isinstance(memory, dict):
                    content = memory.get("memory", "") or memory.get("content", "")
                    logger.info(f"Checking memory content: {content[:100]}...")
                    
                    if "learning_topic" in content and "completion_percentage" in content:
                        try:
                            # Return UserProgress with the current learning topic
                            logger.info(f"Found progress memory for user {user_id}")
                            return UserProgress(
                                user_id=user_id,
                                learning_topic=learning_topic,  # Use the extracted topic
                                completion_percentage=0.0
                            )
                        except Exception as e:
                            logger.error(f"Error parsing user progress: {e}")
                else:
                    logger.warning(f"Unexpected memory format: {type(memory)} - {memory}")
            
            # Even if no progress found, return UserProgress with current topic
            if learning_topic:
                logger.info(f"No progress found, but returning current topic: {learning_topic}")
                return UserProgress(
                    user_id=user_id,
                    learning_topic=learning_topic,
                    completion_percentage=0.0
                )
            
            logger.info(f"No progress found for user {user_id}")
            return None
            
        except Exception as e:
            logger.error(f"Error in get_user_progress: {e}")
            return None
    
    async def update_user_progress(self, progress: UserProgress) -> bool:
        """Update user progress in memory."""
        content = f"""User learning progress update:
        Topic: {progress.learning_topic}
        Last quiz score: {progress.last_quiz_score}
        Course completed: {progress.is_course_completed}
        Updated at: {progress.updated_at}"""
        
        metadata = {
            "type": "learning_progress",
            "topic": progress.learning_topic,
            "completion_percentage": progress.completion_percentage,
            "is_completed": progress.is_course_completed
        }
        
        return await self.add_memory(progress.user_id, content, metadata)

    async def update_memory(self, memory_id: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Update an existing memory by ID."""
        if not self.enabled:
            logger.info(f"Mock mem0 update_memory for memory_id {memory_id}: {content}")
            return True
        
        try:
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": f"Token {self.api_key}",
                    "Content-Type": "application/json"
                }
                data = {
                    "text": content
                }
                
                # Add metadata if provided
                if metadata:
                    data["metadata"] = metadata
                
                response = await client.put(
                    f"{self.base_url}/v1/memories/{memory_id}/",
                    headers=headers,
                    json=data,
                    timeout=30.0
                )
                
                if response.status_code in [200, 201]:
                    logger.info(f"Updated memory {memory_id}")
                    return True
                else:
                    logger.error(f"Failed to update memory: {response.status_code} - {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error updating memory: {e}")
            return False

    async def delete_memory(self, memory_id: str) -> bool:
        """Delete a memory by ID."""
        if not self.enabled:
            logger.info(f"Mock mem0 delete_memory for memory_id {memory_id}")
            return True
        
        try:
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": f"Token {self.api_key}",
                    "Content-Type": "application/json"
                }
                
                response = await client.delete(
                    f"{self.base_url}/v1/memories/{memory_id}/",
                    headers=headers,
                    timeout=30.0
                )
                
                if response.status_code in [200, 204]:
                    logger.info(f"Deleted memory {memory_id}")
                    return True
                else:
                    logger.error(f"Failed to delete memory: {response.status_code} - {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error deleting memory: {e}")
            return False

    async def find_and_update_study_plan(self, user_id: str, learning_topic: str, lesson_title: str, quiz_score: int, is_lesson_completed: bool) -> bool:
        """Find and update the study plan with quiz results."""
        try:
            # Search for study plan memories
            search_query = f"study plan {learning_topic}"
            memories = await self.search_memories(user_id, search_query.strip(), limit=10)
            
            # Find the study plan memory
            for memory in memories:
                if isinstance(memory, dict):
                    metadata = memory.get("metadata", {})
                    
                    # Check if this is the correct lesson_plan
                    if (metadata.get("type") == "lesson_plan" and 
                        metadata.get("learning_topic") == learning_topic):
                        
                        # Update the lessons metadata
                        lessons = metadata.get("lessons", [])
                        lesson_found = False
                        
                        for lesson in lessons:
                            # Check if lesson title matches (lesson_title should be contained in lesson_topic)
                            if lesson.get("title", "") in lesson_title or lesson_title in lesson.get("title", ""):
                                lesson["quiz_score"] = quiz_score
                                lesson["is_lesson_completed"] = is_lesson_completed
                                lesson_found = True
                                logger.info(f"Updated lesson '{lesson.get('title')}' with score {quiz_score}, completed: {is_lesson_completed}")
                                break
                        
                        if lesson_found:
                            # Update the metadata
                            updated_metadata = metadata.copy()
                            updated_metadata["lessons"] = lessons
                            
                            # Get the content and memory_id
                            content = memory.get("memory", "") or memory.get("content", "")
                            memory_id = memory.get("id") or memory.get("memory_id")
                            
                            if memory_id:
                                # Try to update the existing memory
                                success = await self.update_memory(memory_id, content, updated_metadata)
                                if success:
                                    return True
                            
                            # If update fails or no memory_id, delete old and create new
                            if memory_id:
                                await self.delete_memory(memory_id)
                            
                            # Create new memory with updated metadata
                            return await self.add_memory(user_id, content, updated_metadata)
                        else:
                            logger.warning(f"Lesson not found in study plan: {lesson_title}")
                            return False
            
            logger.error(f"Study plan not found for user {user_id}, topic: {learning_topic}")
            return False
            
        except Exception as e:
            logger.error(f"Error updating study plan: {e}")
            return False

    async def check_and_update_course_completion(self, user_id: str, learning_topic: str) -> Dict[str, Any]:
        """
        Check if all lessons are completed and update course completion status accordingly.
        
        Returns:
            Dictionary with check results and update status
        """
        try:
            # Search for study plan memories
            search_query = f"study plan {learning_topic}"
            memories = await self.search_memories(user_id, search_query.strip(), limit=10)
            
            # Find the study plan memory
            for memory in memories:
                if isinstance(memory, dict):
                    metadata = memory.get("metadata", {})
                    
                    # Check if this is the correct lesson_plan
                    if (metadata.get("type") == "lesson_plan" and 
                        metadata.get("learning_topic") == learning_topic):
                        
                        lessons = metadata.get("lessons", [])
                        total_lessons = len(lessons)
                        completed_lessons = [lesson for lesson in lessons if lesson.get("is_lesson_completed", False)]
                        completed_count = len(completed_lessons)
                        
                        # Check if all lessons are completed
                        all_lessons_completed = (total_lessons > 0 and completed_count == total_lessons)
                        current_course_status = metadata.get("is_course_completed", False)
                        
                        logger.info(f"Course completion check for user {user_id}, topic '{learning_topic}': {completed_count}/{total_lessons} lessons completed")
                        
                        # Only update if status has changed
                        if all_lessons_completed and not current_course_status:
                            # Update course completion to true
                            updated_metadata = metadata.copy()
                            updated_metadata["is_course_completed"] = True
                            
                            # Get the content and memory_id
                            content = memory.get("memory", "") or memory.get("content", "")
                            memory_id = memory.get("id") or memory.get("memory_id")
                            
                            if memory_id:
                                # Try to update the existing memory
                                success = await self.update_memory(memory_id, content, updated_metadata)
                                if success:
                                    logger.info(f"🎉 Course completed! Updated is_course_completed=True for user {user_id}, topic: {learning_topic}")
                                    return {
                                        "success": True,
                                        "course_completed": True,
                                        "was_just_completed": True,
                                        "completed_lessons": completed_count,
                                        "total_lessons": total_lessons,
                                        "message": "Поздравляем! Курс полностью пройден!"
                                    }
                            
                            # If update fails, try delete and recreate
                            if memory_id:
                                await self.delete_memory(memory_id)
                            
                            success = await self.add_memory(user_id, content, updated_metadata)
                            if success:
                                logger.info(f"🎉 Course completed! Updated is_course_completed=True (via recreate) for user {user_id}, topic: {learning_topic}")
                                return {
                                    "success": True,
                                    "course_completed": True,
                                    "was_just_completed": True,
                                    "completed_lessons": completed_count,
                                    "total_lessons": total_lessons,
                                    "message": "Поздравляем! Курс полностью пройден!"
                                }
                        
                        # Return current status without update
                        return {
                            "success": True,
                            "course_completed": all_lessons_completed,
                            "was_just_completed": False,
                            "completed_lessons": completed_count,
                            "total_lessons": total_lessons,
                            "message": f"Прогресс: {completed_count}/{total_lessons} уроков завершено"
                        }
            
            logger.error(f"Study plan not found for course completion check: user {user_id}, topic: {learning_topic}")
            return {
                "success": False,
                "error": "Study plan not found",
                "message": "План обучения не найден"
            }
            
        except Exception as e:
            logger.error(f"Error checking course completion: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Ошибка при проверке завершения курса"
            }

    async def update_course_completion_status(self, user_id: str, learning_topic: str, is_course_completed: bool) -> bool:
        """Update the is_course_completed status for a study plan."""
        try:
            # Search for study plan memories
            search_query = f"study plan {learning_topic}"
            memories = await self.search_memories(user_id, search_query.strip(), limit=10)
            
            # Find the study plan memory
            for memory in memories:
                if isinstance(memory, dict):
                    metadata = memory.get("metadata", {})
                    
                    # Check if this is the correct lesson_plan
                    if (metadata.get("type") == "lesson_plan" and 
                        metadata.get("learning_topic") == learning_topic):
                        
                        # Update the course completion status
                        updated_metadata = metadata.copy()
                        updated_metadata["is_course_completed"] = is_course_completed
                        
                        # Get the content and memory_id
                        content = memory.get("memory", "") or memory.get("content", "")
                        memory_id = memory.get("id") or memory.get("memory_id")
                        
                        if memory_id:
                            # Try to update the existing memory
                            success = await self.update_memory(memory_id, content, updated_metadata)
                            if success:
                                logger.info(f"Course completion status updated for user {user_id}, topic: {learning_topic}, completed: {is_course_completed}")
                                return True
                        
                        # If update fails or no memory_id, delete old and create new
                        if memory_id:
                            await self.delete_memory(memory_id)
                        
                        # Create new memory with updated metadata
                        success = await self.add_memory(user_id, content, updated_metadata)
                        if success:
                            logger.info(f"Course completion status updated (via recreate) for user {user_id}, topic: {learning_topic}, completed: {is_course_completed}")
                        return success
            
            logger.error(f"Study plan not found for course completion update: user {user_id}, topic: {learning_topic}")
            return False
            
        except Exception as e:
            logger.error(f"Error updating course completion status: {e}")
            return False


class N8nWebhookClient:
    """Client wrapper for n8n webhook integrations."""
    
    def __init__(self):
        self.study_plan_url = settings.n8n_webhook_study_plan_url
        self.quiz_url = settings.n8n_webhook_quiz_url
        self.summary_url = settings.n8n_webhook_summary_url
        
        self.enabled = bool(
            self.study_plan_url or self.quiz_url or self.summary_url
        )
        
        logger.info(f"🔗 N8n client initialized:")
        logger.info(f"  • Study Plan URL: {self.study_plan_url}")
        logger.info(f"  • Quiz URL: {self.quiz_url}")
        logger.info(f"  • Summary URL: {self.summary_url}")
        logger.info(f"  • Enabled: {self.enabled}")
        
        if not self.enabled:
            logger.warning("N8n client created without webhook URLs - operations will be mocked")
    
    async def generate_study_plan(self, user_id: str, learning_topic: str) -> Optional[StudyPlanResponse]:
        """Generate a study plan via n8n webhook with async processing and polling."""
        if not self.study_plan_url:
            logger.info(f"Mock study plan generation for user {user_id}, topic: {learning_topic}")
            return StudyPlanResponse(
                user_id=user_id,
                learning_topic=learning_topic,
                google_document_id="mock_doc_id",
                modules=[
                    {"module_id": "1", "title": f"Introduction to {learning_topic}", "order": 1},
                    {"module_id": "2", "title": f"Advanced {learning_topic}", "order": 2}
                ]
            )
        
        try:
            async with httpx.AsyncClient() as client:
                # Step 1: Start processing - отправляем запрос на запуск workflow
                data = {
                    "user_id": user_id,
                    "learning_topic": learning_topic
                }
                
                logger.info(f"Starting study plan generation for user {user_id}, topic: {learning_topic}")
                response = await client.post(
                    self.study_plan_url,
                    json=data,
                    timeout=10.0  # Короткий таймаут для первоначального запроса
                )
                
                # Ожидаем код 202 (Accepted) с информацией для опроса
                if response.status_code == 202:
                    result = response.json()
                    execution_id = result.get("execution_id")
                    resume_url = result.get("resume_url")
                    status = result.get("status")
                    
                    logger.info(f"Study plan generation started. Status: {status}, Execution ID: {execution_id}")
                    logger.info(f"Resume URL: {resume_url}")
                    
                    if not resume_url:
                        logger.error("No resume URL received from n8n workflow")
                        return None
                    
                    # Step 2: Wait and poll for results - опрашиваем resume URL до получения результата
                    max_attempts = 50  # Максимум 50 попыток = ~12.5 минут (15s * 50)
                    
                    for attempt in range(1, max_attempts + 1):
                        logger.info(f"Attempt {attempt}/{max_attempts}: Polling resume URL for results...")
                        
                        # Ждем только ПОСЛЕ первой попытки
                        if attempt > 1:
                            await asyncio.sleep(15)  # Ждем 15 секунд между запросами
                        
                        try:
                            # Опрашиваем resume URL (GET запрос) - это НЕ создает новый workflow
                            # Короткий timeout - если Wait node не готов, быстро переходим к следующей попытке
                            poll_response = await client.get(
                                resume_url,
                                timeout=5.0
                            )
                            
                            if poll_response.status_code == 200:
                                # Получили финальный результат от Wait node
                                result_data = poll_response.json()
                                logger.info(f"Study plan generation completed successfully after {attempt} attempts")
                                return StudyPlanResponse(**result_data)
                            
                            elif poll_response.status_code == 409:
                                # Workflow завершился до того, как дошел до Wait node
                                logger.warning(f"Received 409 on attempt {attempt}. Response body: {poll_response.text}")
                                # Если это первые попытки, возможно workflow еще работает в Code node
                                if attempt <= 50:
                                    logger.info(f"409 on early attempt {attempt} - Code node might still be processing, continuing...")
                                    continue
                                else:
                                    logger.error(f"Persistent 409 after {attempt} attempts - workflow configuration issue")
                                    return None
                            
                            elif poll_response.status_code == 404:
                                # Resume URL еще не готов - Wait node не достигнут
                                logger.info(f"Resume URL not yet available (404) - Wait node not reached, continuing...")
                                continue
                            
                            elif poll_response.status_code == 401:
                                # Unauthorized - возможно resume URL еще не полностью активирован
                                logger.info(f"401 Unauthorized on attempt {attempt} - resume URL not fully activated yet, continuing...")
                                continue
                            
                            elif poll_response.status_code == 408 or poll_response.status_code == 204:
                                # Wait node еще ожидает (timeout или no content)
                                logger.info(f"Still waiting for workflow completion... (attempt {attempt})")
                                continue
                            
                            else:
                                logger.warning(f"Unexpected response code from resume URL: {poll_response.status_code}")
                                # Попробуем еще раз
                                continue
                                
                        except httpx.ConnectTimeout:
                            # Wait node еще не активен - timeout при подключении
                            logger.info(f"Connection timeout on attempt {attempt} - Wait node not ready yet, continuing...")
                            continue
                            
                        except httpx.ConnectError:
                            # Resume URL еще недоступен - ошибка соединения
                            logger.info(f"Connection error on attempt {attempt} - Resume URL not ready yet, continuing...")
                            continue
                            
                        except httpx.TimeoutException:
                            # Общий timeout
                            logger.info(f"Timeout on resume URL attempt {attempt} - workflow still processing, continuing...")
                            continue
                            
                        except Exception as poll_error:
                            logger.warning(f"Error during resume URL polling attempt {attempt}: {poll_error}")
                            continue
                    
                    # Если дошли сюда - превышено время ожидания
                    logger.error(f"Study plan generation timeout after {max_attempts} attempts (~{max_attempts * 15 / 60:.1f} minutes)")
                    return None
                
                elif response.status_code == 200:
                    # Workflow завершился быстро (меньше 64 секунд) - получили сразу результат
                    result_data = response.json()
                    logger.info("Study plan generated quickly (< 64 seconds)")
                    return StudyPlanResponse(**result_data)
                
                else:
                    logger.error(f"Failed to start study plan generation: {response.status_code} - {response.text}")
                    return None
                    
        except httpx.TimeoutException:
            logger.error("Timeout while starting study plan generation")
            return None
        except Exception as e:
            logger.error(f"Error in study plan generation: {e}")
            return None
    
    async def start_quiz(self, user_id: str, learning_topic: str, google_document_id: str) -> Optional[QuizResult]:
        """Start a quiz via n8n webhook with async processing and polling."""
        if not self.quiz_url:
            logger.info(f"Mock quiz start for user {user_id}")
            return QuizResult(
                user_id=user_id,
                learning_topic=learning_topic,
                google_document_id=google_document_id,
                lesson_topic=f"Quiz on {learning_topic}",
                is_quiz_passed=True,
                is_all_lessons_finished=False,
                score=85.0
            )
        
        try:
            async with httpx.AsyncClient() as client:
                # Step 1: Start processing - отправляем запрос на запуск quiz workflow
                data = {
                    "user_id": user_id,
                    "learning_topic": learning_topic,
                    "google_document_id": google_document_id
                }
                
                logger.info(f"🌐 Starting quiz generation for user {user_id}, topic: {learning_topic}")
                logger.info(f"📤 Quiz webhook data: {data}")
                response = await client.post(
                    self.quiz_url,
                    json=data,
                    timeout=10.0  # Короткий таймаут для первоначального запроса
                )
                
                # Ожидаем код 202 (Accepted) с информацией для опроса
                if response.status_code == 202:
                    result = response.json()
                    execution_id = result.get("execution_id")
                    resume_url = result.get("resume_url")
                    status = result.get("status")
                    
                    logger.info(f"Quiz generation started. Status: {status}, Execution ID: {execution_id}")
                    logger.info(f"Resume URL: {resume_url}")
                    
                    if not resume_url:
                        logger.error("No resume URL received from n8n quiz workflow")
                        return None
                    
                    # Step 2: Wait and poll for results - опрашиваем resume URL до получения результата
                    max_attempts = 50  # Максимум 50 попыток = ~12.5 минут (15s * 50)
                    
                    for attempt in range(1, max_attempts + 1):
                        logger.info(f"Attempt {attempt}/{max_attempts}: Polling quiz resume URL for results...")
                        
                        # Ждем только ПОСЛЕ первой попытки
                        if attempt > 1:
                            await asyncio.sleep(15)  # Ждем 15 секунд между запросами
                        
                        try:
                            # Опрашиваем resume URL (GET запрос) - это НЕ создает новый workflow
                            # Короткий timeout - если Wait node не готов, быстро переходим к следующей попытке
                            poll_response = await client.get(
                                resume_url,
                                timeout=5.0
                            )
                            
                            if poll_response.status_code == 200:
                                # Получили финальный результат от Wait node
                                result_data = poll_response.json()
                                logger.info(f"✅ Quiz generation completed successfully after {attempt} attempts")
                                logger.info(f"Quiz result: {result_data}")
                                return QuizResult(**result_data)
                            
                            elif poll_response.status_code == 409:
                                # "Execution is running already" - нормальное состояние во время HITL interaction
                                logger.info(f"409 on attempt {attempt}. Response: {poll_response.text}")
                                # Если это первые попытки, возможно HITL Telegram node ещё ждет ответа от пользователя
                                if attempt <= 50:
                                    logger.info(f"409 on attempt {attempt} - HITL Telegram node might still be waiting for user response, continuing...")
                                    continue
                                else:
                                    logger.error(f"Persistent 409 after {attempt} attempts - workflow configuration issue")
                                    return None
                            
                            elif poll_response.status_code == 404:
                                # Resume URL еще не готов - Wait node не достигнут
                                logger.info(f"Resume URL not yet available (404) - Wait node not reached, continuing...")
                                continue
                            
                            elif poll_response.status_code == 401:
                                # Unauthorized - возможно resume URL еще не полностью активирован  
                                logger.info(f"401 Unauthorized on attempt {attempt} - resume URL not fully activated yet, continuing...")
                                continue
                            
                            elif poll_response.status_code == 408 or poll_response.status_code == 204:
                                # Wait node еще ожидает (timeout или no content)
                                logger.info(f"Still waiting for quiz workflow completion... (attempt {attempt})")
                                continue
                            
                            else:
                                logger.warning(f"Unexpected response code from quiz resume URL: {poll_response.status_code}")
                                # Попробуем еще раз
                                continue
                                
                        except httpx.ConnectTimeout:
                            # Wait node еще не активен - timeout при подключении
                            logger.info(f"Connection timeout on quiz attempt {attempt} - Wait node not ready yet, continuing...")
                            continue
                            
                        except httpx.ConnectError:
                            # Resume URL еще недоступен - ошибка соединения
                            logger.info(f"Connection error on quiz attempt {attempt} - Resume URL not ready yet, continuing...")
                            continue
                            
                        except httpx.TimeoutException:
                            # Общий timeout
                            logger.info(f"Timeout on quiz resume URL attempt {attempt} - workflow still processing, continuing...")
                            continue
                            
                        except Exception as poll_error:
                            logger.warning(f"Error during quiz resume URL polling attempt {attempt}: {poll_error}")
                            continue
                    
                    # Если дошли сюда - превышено время ожидания
                    logger.error(f"Quiz generation timeout after {max_attempts} attempts (~{max_attempts * 15 / 60:.1f} minutes)")
                    return None
                
                elif response.status_code == 200:
                    # Workflow завершился быстро (меньше 64 секунд) - получили сразу результат
                    result_data = response.json()
                    logger.info("✅ Quiz generated quickly (< 64 seconds)")
                    logger.info(f"Quiz result: {result_data}")
                    return QuizResult(**result_data)
                
                else:
                    logger.error(f"Failed to start quiz generation: {response.status_code} - {response.text}")
                    return None
                    
        except httpx.TimeoutException:
            logger.error("Timeout while starting quiz generation")
            return None
        except Exception as e:
            logger.error(f"Error in quiz generation: {e}")
            return None
    
    async def get_lesson_summary(self, user_id: str, learning_topic: str, google_document_id: str) -> Optional[LessonSummary]:
        """Get lesson summary via n8n webhook."""
        if not self.summary_url:
            logger.info(f"Mock lesson summary for user {user_id}")
            return LessonSummary(
                user_id=user_id,
                learning_topic=learning_topic,
                google_document_id=google_document_id,
                lesson_topic=f"Current lesson on {learning_topic}",
                url_google_doc_with_current_lesson_summary="https://docs.google.com/document/d/mock_summary_id"
            )
        
        try:
            async with httpx.AsyncClient() as client:
                data = {
                    "user_id": user_id,
                    "learning_topic": learning_topic,
                    "google_document_id": google_document_id
                }
                
                response = await client.post(
                    self.summary_url,
                    json=data,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    # Log raw response for debugging
                    response_text = response.text
                    logger.info(f"Raw lesson summary response: {response_text}")
                    
                    if not response_text.strip():
                        logger.error("Empty response from lesson summary webhook")
                        return None
                    
                    try:
                        result_data = response.json()
                        logger.info(f"Parsed lesson summary data: {result_data}")

                        # Ensure proper URL construction for Google Docs
                        if "url_google_doc_with_current_lesson_summary" in result_data:
                            url_or_id = result_data["url_google_doc_with_current_lesson_summary"]

                            # Extract document ID if it's already a URL
                            if "docs.google.com/document/d/" in url_or_id or "drive.google.com/document/d/" in url_or_id:
                                # Extract ID from URL
                                doc_id = url_or_id.split("/document/d/")[1].split("/")[0]
                            else:
                                # It's already just an ID
                                doc_id = url_or_id

                            # Always construct proper docs.google.com URL
                            result_data["url_google_doc_with_current_lesson_summary"] = f"https://docs.google.com/document/d/{doc_id}"
                            logger.info(f"Constructed proper Google Docs URL: {result_data['url_google_doc_with_current_lesson_summary']}")

                        return LessonSummary(**result_data)
                    except Exception as parse_error:
                        logger.error(f"Failed to parse JSON response: {parse_error}")
                        logger.error(f"Response content: {response_text}")
                        return None
                else:
                    logger.error(f"Lesson summary failed: {response.status_code}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error getting lesson summary: {e}")
            return None


def create_study_buddy_dependencies(
    session_id: Optional[str] = None,
    user_id: Optional[str] = None
) -> StudyBuddyDependencies:
    """Create StudyBuddyDependencies with configured services."""
    
    # Create service clients
    mem0_client = Mem0Client()
    n8n_client = N8nWebhookClient()
    
    # Check LangFuse configuration
    langfuse_enabled = bool(
        settings.langfuse_secret_key and settings.langfuse_public_key
    )
    
    return StudyBuddyDependencies(
        session_id=session_id,
        user_id=user_id,
        mem0_client=mem0_client,
        n8n_client=n8n_client,
        langfuse_enabled=langfuse_enabled
    )


def validate_external_services() -> Dict[str, bool]:
    """Validate that external services are properly configured."""
    results = {}
    
    # Test mem0
    mem0_client = Mem0Client()
    results["mem0"] = mem0_client.enabled
    
    # Test n8n
    n8n_client = N8nWebhookClient()
    results["n8n"] = n8n_client.enabled
    
    # Test LangFuse
    results["langfuse"] = bool(
        settings.langfuse_secret_key and settings.langfuse_public_key
    )
    
    return results