"""
Pure tool functions for AI Study Buddy agent.
These are standalone functions that can be imported and used by any agent.
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

from .models import StudyPlanResponse, QuizResult, LessonSummary, UserProgress
from .dependencies import Mem0Client, N8nWebhookClient

logger = logging.getLogger(__name__)


async def generate_study_plan_tool(
    n8n_client: N8nWebhookClient,
    mem0_client: Mem0Client,
    user_id: str,
    learning_topic: str
) -> Dict[str, Any]:
    """
    Pure function to generate a study plan via n8n webhook and save exactly 2 entities to mem0:
    1. Current learning topic entity
    2. Study plan entity with google_document_id, quiz_score and is_lesson_completed fields
    
    Args:
        n8n_client: N8n webhook client instance
        mem0_client: Mem0 memory client instance
        user_id: User identifier
        learning_topic: Topic to create study plan for
        
    Returns:
        Dictionary with study plan results
    """
    try:
        result = await n8n_client.generate_study_plan(user_id, learning_topic)
        
        if result:
            current_time = datetime.now().isoformat()
            
            # Entity 1: Current learning topic preference
            current_topic_content = f"current_learning_topic is {learning_topic}"
            current_topic_metadata = {
                "type": "user_preference",
                "updated_at": current_time,
                "preference_type": "current_learning_topic"
            }
            
            # Entity 2: Study plan with google_document_id, quiz_score and is_lesson_completed fields
            lessons_with_order = [f"{module.order}. {module.title}" for module in result.modules]
            lessons_memory_content = f"Study plan for '{learning_topic}' includes lessons: {', '.join(lessons_with_order)}"
            lessons_metadata = {
                "type": "lesson_plan",
                "lessons": [
                    {
                        "order": module.order,
                        "title": module.title,
                        "module_id": module.module_id,
                        "quiz_score": 0,
                        "is_lesson_completed": False
                    } for module in result.modules
                ],
                "user_id": user_id,
                "created_at": current_time,
                "total_lessons": len(result.modules),
                "learning_topic": learning_topic,
                "google_document_id": result.google_document_id,
                "is_course_completed": False
            }
            
            # Store only 2 entities in mem0
            topic_success = await mem0_client.add_memory(user_id, current_topic_content, current_topic_metadata)
            lessons_success = await mem0_client.add_memory(user_id, lessons_memory_content, lessons_metadata)
            
            # Log results
            if topic_success:
                logger.info(f"Current learning topic entity saved to mem0 for user {user_id}: {learning_topic}")
            else:
                logger.warning(f"Failed to save current learning topic entity to mem0 for user {user_id}")
            
            if lessons_success:
                logger.info(f"Study plan entity saved to mem0 for user {user_id}: {len(result.modules)} lessons")
            else:
                logger.warning(f"Failed to save study plan entity to mem0 for user {user_id}")
                
            logger.info(f"Study plan generated for user {user_id}, topic: {learning_topic} - 2 entities created")
            return {
                "success": True,
                "study_plan": result.dict(),
                "message": f"Study plan created for '{learning_topic}' with {len(result.modules)} modules.\n\nВаш план обучения по курсу {learning_topic} доступен по ссылке https://docs.google.com/document/d/{result.google_document_id}",
                "google_document_id": result.google_document_id,
                "entities_created": 2,
                "mem0_saved": {
                    "current_learning_topic": topic_success,
                    "lesson_plan": lessons_success
                }
            }
        else:
            logger.error(f"Failed to generate study plan for user {user_id}")
            return {
                "success": False,
                "error": "Failed to generate study plan via n8n webhook",
                "message": "Sorry, I couldn't create your study plan right now. Please try again later."
            }
            
    except Exception as e:
        logger.error(f"Error in generate_study_plan_tool: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "An error occurred while creating your study plan."
        }


async def check_course_completion_status(
    mem0_client: Mem0Client,
    user_id: str,
    learning_topic: str
) -> Dict[str, Any]:
    """
    Check course completion status without updating anything.
    
    Args:
        mem0_client: Mem0 memory client instance
        user_id: User identifier
        learning_topic: Topic to check
        
    Returns:
        Dictionary with course status
    """
    try:
        if not mem0_client.enabled:
            return {"success": False, "error": "Mem0 client not enabled"}
        
        # Search for study plan memories
        search_query = f"study plan {learning_topic}"
        memories = await mem0_client.search_memories(user_id, search_query.strip(), limit=10)
        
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
                    
                    # Check current course completion status
                    is_course_completed = metadata.get("is_course_completed", False)
                    
                    return {
                        "success": True,
                        "course_completed": is_course_completed,
                        "completed_lessons": completed_count,
                        "total_lessons": total_lessons,
                        "learning_topic": learning_topic
                    }
        
        return {
            "success": False,
            "error": "Study plan not found",
            "course_completed": False
        }
        
    except Exception as e:
        logger.error(f"Error checking course completion status: {e}")
        return {
            "success": False,
            "error": str(e),
            "course_completed": False
        }


async def start_quiz_tool(
    n8n_client: N8nWebhookClient,
    mem0_client: Mem0Client,
    user_id: str,
    learning_topic: str,
    google_document_id: str
) -> Dict[str, Any]:
    """
    Pure function to start a quiz and update the Study plan metadata (no new entities created).
    
    Args:
        n8n_client: N8n webhook client instance
        mem0_client: Mem0 memory client instance
        user_id: User identifier
        learning_topic: Topic being studied
        google_document_id: Google document ID for the course
        
    Returns:
        Dictionary with quiz results
    """
    try:
        # First check if the course is already completed
        if mem0_client.enabled:
            course_status = await check_course_completion_status(mem0_client, user_id, learning_topic)
            
            if course_status.get("success") and course_status.get("course_completed", False):
                logger.info(f"Course already completed for user {user_id}, topic: {learning_topic}")
                return {
                    "success": True,
                    "course_already_completed": True,
                    "message": f"🎉 Курс '{learning_topic}' уже полностью пройден!\n\n"
                              f"Все тестирования по урокам в этом курсе завершены.\n\n"
                              f"📚 Вы можете:\n"
                              f"• Начать новую тему: /study [новая тема]\n"
                              f"• Переключиться на другую тему: /switch [другая тема]",
                    "learning_topic": learning_topic,
                    "completed_lessons": course_status.get("completed_lessons", 0),
                    "total_lessons": course_status.get("total_lessons", 0),
                    "quiz_result": None
                }
        
        # If course not completed, proceed with normal quiz
        quiz_result = await n8n_client.start_quiz(user_id, learning_topic, google_document_id)
        
        if quiz_result:
            # Extract the lesson title from lesson_topic
            # Example: "Урок 3: Продвинутые темы пение" -> "Продвинутые темы пение"
            lesson_title = quiz_result.lesson_topic
            if ":" in lesson_title:
                lesson_title = lesson_title.split(":", 1)[1].strip()
            
            # Always update individual lesson progress first
            study_plan_updated = await mem0_client.find_and_update_study_plan(
                user_id=user_id,
                learning_topic=learning_topic,
                lesson_title=lesson_title,
                quiz_score=quiz_result.score,
                is_lesson_completed=quiz_result.is_quiz_passed
            )
            
            if study_plan_updated:
                logger.info(f"Study plan updated for user {user_id}: lesson '{lesson_title}' - score: {quiz_result.score}, completed: {quiz_result.is_quiz_passed}")
            else:
                logger.warning(f"Failed to update study plan for user {user_id}")
            
            # After updating lesson, check if all lessons are now completed
            course_check_result = await mem0_client.check_and_update_course_completion(
                user_id=user_id,
                learning_topic=learning_topic
            )
            
            # Create status message based on quiz result and course completion
            if quiz_result.is_quiz_passed:
                status_msg = "✅ Quiz passed! Great job!"
                # Add course completion celebration if it was just completed
                if course_check_result.get("was_just_completed", False):
                    status_msg += f"\n🎉 {course_check_result.get('message', 'Курс завершен!')}"
            else:
                status_msg = "❌ Quiz not passed. Keep studying and try again!"
            
            # Add progress info
            if course_check_result.get("success"):
                progress_msg = course_check_result.get("message", "")
                if not course_check_result.get("was_just_completed", False):
                    status_msg += f"\n📊 {progress_msg}"
            
            logger.info(f"Quiz completed for user {user_id}, passed: {quiz_result.is_quiz_passed}")
            
            return {
                "success": True,
                "course_already_completed": False,  # Course was not already completed
                "quiz_result": quiz_result.dict(),
                "message": f"{status_msg}\nLesson: {quiz_result.lesson_topic}",
                "study_plan_updated": study_plan_updated,
                "course_completion_check": course_check_result,
                "lesson_title": lesson_title,
                "quiz_score": quiz_result.score,
                "is_lesson_completed": quiz_result.is_quiz_passed,
                "course_completed": course_check_result.get("course_completed", False),
                "was_just_completed": course_check_result.get("was_just_completed", False),
                "completed_lessons": course_check_result.get("completed_lessons", 0),
                "total_lessons": course_check_result.get("total_lessons", 0)
            }
        else:
            return {
                "success": False,
                "error": "Failed to start quiz via n8n webhook",
                "message": "Sorry, I couldn't start the quiz right now. Please try again later."
            }
            
    except Exception as e:
        logger.error(f"Error in start_quiz_tool: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "An error occurred while starting the quiz."
        }


async def get_lesson_summary_tool(
    n8n_client: N8nWebhookClient,
    user_id: str,
    learning_topic: str,
    google_document_id: str
) -> Dict[str, Any]:
    """
    Pure function to get current lesson summary.
    
    Args:
        n8n_client: N8n webhook client instance
        user_id: User identifier
        learning_topic: Topic being studied
        google_document_id: Google document ID for the course
        
    Returns:
        Dictionary with lesson summary results
    """
    try:
        summary = await n8n_client.get_lesson_summary(user_id, learning_topic, google_document_id)
        
        if summary:
            logger.info(f"Lesson summary retrieved for user {user_id}")
            return {
                "success": True,
                "summary": summary.dict(),
                "message": f"📚 Current lesson: {summary.lesson_topic}\n🔗 Summary: {summary.url_google_doc_with_current_lesson_summary}",
                "url": summary.url_google_doc_with_current_lesson_summary
            }
        else:
            return {
                "success": False,
                "error": "Failed to get lesson summary via n8n webhook",
                "message": "Sorry, I couldn't retrieve the lesson summary right now. Please try again later."
            }
            
    except Exception as e:
        logger.error(f"Error in get_lesson_summary_tool: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "An error occurred while retrieving the lesson summary."
        }


async def get_user_progress_tool(
    mem0_client: Mem0Client,
    user_id: str
) -> Dict[str, Any]:
    """
    Pure function to get user learning progress by analyzing quiz results.
    
    Args:
        mem0_client: Mem0 memory client instance
        user_id: User identifier
        
    Returns:
        Dictionary with user progress
    """
    try:
        if not mem0_client.enabled:
            return {
                "success": False,
                "progress": None,
                "message": "Progress tracking is not available"
            }
        
        # Get current learning topic
        learning_topic = await mem0_client.get_current_learning_topic(user_id)
        
        if not learning_topic:
            return {
                "success": True,
                "progress": None,
                "message": "No learning progress found. Start a new study topic with /study [topic]!"
            }
        
        # Search for quiz and progress memories to calculate real progress
        quiz_memories = await mem0_client.search_memories(user_id, "quiz", limit=20)
        lesson_memories = await mem0_client.search_memories(user_id, f"study plan {learning_topic}", limit=10)
        
        completed_lessons = []
        total_lessons = 0
        quiz_results = []
        last_quiz_score = None
        
        # Count completed lessons from quiz results
        for memory in quiz_memories:
            if isinstance(memory, dict):
                content = memory.get("memory", "") or memory.get("content", "")
                metadata = memory.get("metadata", {})
                
                # Check if quiz was passed and is for current learning topic
                if (metadata.get("quiz_passed") is True or 
                    "passed quiz" in content.lower() or
                    "quiz passed" in content.lower()):
                    
                    # Extract lesson name and check if it's for current topic
                    lesson_name = None
                    if "lesson_topic" in metadata:
                        lesson_name = metadata["lesson_topic"]
                    elif "Урок" in content:
                        try:
                            lesson_name = content.split("'")[1] if "'" in content else content
                        except:
                            pass
                    
                    if lesson_name and lesson_name not in completed_lessons:
                        completed_lessons.append(lesson_name)
                        logger.info(f"Found completed lesson: {lesson_name}")
                    
                    # Get last quiz score
                    if "score" in metadata:
                        try:
                            score = float(metadata["score"])
                            if last_quiz_score is None or score > last_quiz_score:
                                last_quiz_score = score
                        except:
                            pass
        
        # Count total lessons from lesson plan
        for memory in lesson_memories:
            if isinstance(memory, dict):
                metadata = memory.get("metadata", {})
                if metadata.get("type") == "lesson_plan" and "total_lessons" in metadata:
                    total_lessons = metadata["total_lessons"]
                    break
        
        # If no total found, try to extract from lessons list
        if total_lessons == 0:
            for memory in lesson_memories:
                if isinstance(memory, dict):
                    metadata = memory.get("metadata", {})
                    if metadata.get("type") == "lesson_plan" and "lessons" in metadata:
                        total_lessons = len(metadata["lessons"])
                        break
        
        # Calculate completion percentage
        completion_percentage = 0.0
        if total_lessons > 0:
            completion_percentage = (len(completed_lessons) / total_lessons) * 100
        
        # Create progress message
        progress_msg = f"📊 Прогресс обучения по теме '{learning_topic}':\n"
        progress_msg += f"• Завершено уроков: {len(completed_lessons)}"
        
        if total_lessons > 0:
            progress_msg += f" из {total_lessons}\n"
            progress_msg += f"• Прогресс: {completion_percentage:.1f}%\n"
        else:
            progress_msg += "\n"
            
        if completed_lessons:
            progress_msg += f"• Сданные уроки: {', '.join(completed_lessons[:3])}"
            if len(completed_lessons) > 3:
                progress_msg += f" и еще {len(completed_lessons) - 3}"
            progress_msg += "\n"
            
        if last_quiz_score:
            progress_msg += f"• Последний результат теста: {last_quiz_score:.0f}%\n"
            
        if total_lessons > 0 and len(completed_lessons) >= total_lessons:
            progress_msg += "🎉 Курс завершен! Поздравляем!"
        elif len(completed_lessons) > 0:
            progress_msg += "💪 Продолжайте! У вас отличные результаты!"
        else:
            progress_msg += "🚀 Начните с изучения первого урока!"
        
        # Create progress object for compatibility
        progress_data = {
            "user_id": user_id,
            "learning_topic": learning_topic,
            "completed_modules": completed_lessons,
            "completion_percentage": completion_percentage,
            "last_quiz_score": last_quiz_score,
            "total_modules": total_lessons,
            "is_course_completed": total_lessons > 0 and len(completed_lessons) >= total_lessons
        }
        
        logger.info(f"Progress calculated for user {user_id}: {len(completed_lessons)}/{total_lessons} lessons completed")
        return {
            "success": True,
            "progress": progress_data,
            "message": progress_msg,
            "completed_lessons_count": len(completed_lessons),
            "total_lessons_count": total_lessons,
            "completion_percentage": completion_percentage
        }
            
    except Exception as e:
        logger.error(f"Error in get_user_progress_tool: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "An error occurred while retrieving your progress."
        }


async def get_all_courses_progress_tool(
    mem0_client: Mem0Client,
    user_id: str
) -> Dict[str, Any]:
    """
    Pure function to get all learning courses with detailed progress information.
    
    Args:
        mem0_client: Mem0 memory client instance
        user_id: User identifier
        
    Returns:
        Dictionary with all courses and their progress
    """
    try:
        if not mem0_client.enabled:
            return {
                "success": False,
                "courses": [],
                "message": "Отслеживание прогресса недоступно"
            }
        
        # Get current active learning topic
        current_learning_topic = await mem0_client.get_current_learning_topic(user_id)
        
        # Search for all study plans (lesson_plan type)
        study_plan_memories = await mem0_client.search_memories(user_id, "study plan", limit=20)
        
        courses = []
        
        # Process each study plan memory
        for memory in study_plan_memories:
            if isinstance(memory, dict):
                metadata = memory.get("metadata", {})
                
                # Only process lesson_plan type memories
                if metadata.get("type") != "lesson_plan":
                    continue
                
                learning_topic = metadata.get("learning_topic", "Неизвестный курс")
                total_lessons = metadata.get("total_lessons", 0)
                lessons_data = metadata.get("lessons", [])
                google_document_id = metadata.get("google_document_id", "")
                is_course_completed = metadata.get("is_course_completed", False)
                
                # Build Google Docs URL if we have the document ID
                google_doc_url = ""
                if google_document_id:
                    google_doc_url = f"https://docs.google.com/document/d/{google_document_id}"
                
                # Process lessons with progress information
                lessons_with_progress = []
                completed_lessons_count = 0
                
                for lesson in lessons_data:
                    lesson_order = lesson.get("order", 0)
                    lesson_title = lesson.get("title", f"Урок {lesson_order}")
                    lesson_completed = lesson.get("is_lesson_completed", False)
                    lesson_quiz_score = lesson.get("quiz_score", 0)
                    
                    if lesson_completed:
                        completed_lessons_count += 1
                    
                    lessons_with_progress.append({
                        "order": lesson_order,
                        "title": lesson_title,
                        "is_lesson_completed": lesson_completed,
                        "quiz_score": lesson_quiz_score
                    })
                
                # Sort lessons by order
                lessons_with_progress.sort(key=lambda x: x["order"])
                
                # Calculate completion percentage
                completion_percentage = (completed_lessons_count / total_lessons * 100) if total_lessons > 0 else 0
                
                # Determine if this is the active course
                is_active_course = (learning_topic == current_learning_topic)
                
                course_info = {
                    "learning_topic": learning_topic,
                    "total_lessons": total_lessons,
                    "completed_lessons": completed_lessons_count,
                    "completion_percentage": completion_percentage,
                    "google_doc_url": google_doc_url,
                    "lessons": lessons_with_progress,
                    "is_active_course": is_active_course,
                    "is_course_completed": is_course_completed
                }
                
                courses.append(course_info)
        
        # Sort courses - active course first, then by completion percentage (descending)
        courses.sort(key=lambda x: (not x["is_active_course"], -x["completion_percentage"]))
        
        # Generate detailed message
        if not courses:
            message = "📚 У вас пока нет активных курсов обучения.\n🚀 Начните новый курс командой /study [тема]!"
        else:
            message = f"📊 <b>Все ваши обучающие курсы</b> ({len(courses)} курса)\n\n"
            
            for i, course in enumerate(courses, 1):
                # Status icon
                if course["is_active_course"]:
                    status_icon = "🔥"
                    status_text = " <i>(активный курс)</i>"
                elif course["completion_percentage"] == 100:
                    status_icon = "✅"
                    status_text = " <i>(завершен)</i>"
                else:
                    status_icon = "📖"
                    status_text = ""
                
                # Escape HTML characters in course name
                course_name = course['learning_topic'].replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                message += f"<b>{i}. {status_icon} {course_name}</b>{status_text}\n"
                message += f"   📈 Прогресс: <b>{course['completed_lessons']}/{course['total_lessons']} уроков</b> ({course['completion_percentage']:.1f}%)\n"
                
                if course['google_doc_url']:
                    message += f"   📄 <a href=\"{course['google_doc_url']}\">План обучения</a>\n"
                
                # Show lessons with their completion status and scores
                message += "   📚 <b>Уроки:</b>\n"
                for lesson in course['lessons']:
                    if lesson['is_lesson_completed']:
                        lesson_icon = "✅"
                        score_text = f" <i>({lesson['quiz_score']:.0f}% баллов)</i>" if lesson['quiz_score'] > 0 else " <i>(пройден)</i>"
                    else:
                        lesson_icon = "⏳"
                        score_text = ""
                    
                    # Escape HTML characters in lesson title
                    lesson_title = lesson['title'].replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    message += f"      {lesson_icon} {lesson['order']}. {lesson_title}{score_text}\n"
                
                message += "\n"
            
            # Add summary
            active_courses = [c for c in courses if c["is_active_course"]]
            completed_courses = [c for c in courses if c["completion_percentage"] == 100]
            
            message += "📋 <b>Сводка:</b>\n"
            message += f"• Активных курсов: {len(active_courses)}\n"
            message += f"• Завершенных курсов: {len(completed_courses)}\n"
            message += f"• Всего курсов: {len(courses)}\n"
            
            if active_courses:
                active_course_name = active_courses[0]['learning_topic'].replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                message += f"\n💡 Продолжайте изучение курса <b>'{active_course_name}'</b>!"
        
        logger.info(f"Retrieved progress for {len(courses)} courses for user {user_id}")
        return {
            "success": True,
            "courses": courses,
            "courses_count": len(courses),
            "current_learning_topic": current_learning_topic,
            "message": message
        }
            
    except Exception as e:
        logger.error(f"Error in get_all_courses_progress_tool: {e}")
        return {
            "success": False,
            "courses": [],
            "error": str(e),
            "message": "Произошла ошибка при получении информации о ваших курсах."
        }


async def get_google_document_id_tool(
    mem0_client: Mem0Client,
    user_id: str,
    learning_topic: Optional[str] = None
) -> Dict[str, Any]:
    """
    Pure function to retrieve google_document_id from study plan metadata in mem0.
    
    Args:
        mem0_client: Mem0 memory client instance
        user_id: User identifier
        learning_topic: Optional topic to filter by (if None, returns most recent)
        
    Returns:
        Dictionary with google_document_id results
    """
    try:
        # Search for study plan memories that contain google_document_id in metadata
        search_query = f"study plan {learning_topic if learning_topic else ''}"
        memories = await mem0_client.search_memories(user_id, search_query.strip(), limit=10)
        
        # Filter memories by type and look for google_document_id in metadata
        for memory in memories:
            if isinstance(memory, dict):
                metadata = memory.get("metadata", {})
                
                # Check if this is a lesson_plan with google_document_id
                if (metadata.get("type") == "lesson_plan" and 
                    "google_document_id" in metadata):
                    
                    doc_id = metadata["google_document_id"]
                    topic = metadata.get("learning_topic", learning_topic or "Unknown topic")
                    
                    # If we have a specific topic, match it
                    if learning_topic and topic != learning_topic:
                        continue
                        
                    logger.info(f"Found Google Document ID in study plan metadata for user {user_id}, topic {topic}: {doc_id}")
                    return {
                        "success": True,
                        "google_document_id": doc_id,
                        "learning_topic": topic,
                        "message": f"Found Google Document ID: {doc_id}"
                    }
        
        return {
            "success": False,
            "error": "No Google Document ID found",
            "message": f"No Google Document ID found for user. Please start a study plan first with /study [topic]."
        }
            
    except Exception as e:
        logger.error(f"Error in get_google_document_id_tool: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "An error occurred while retrieving Google Document ID."
        }


async def save_user_preference_tool(
    mem0_client: Mem0Client,
    user_id: str,
    preference_type: str,
    preference_value: str
) -> Dict[str, Any]:
    """
    Pure function to save user preferences in memory.
    
    Args:
        mem0_client: Mem0 memory client instance
        user_id: User identifier
        preference_type: Type of preference (e.g., "learning_style", "difficulty")
        preference_value: Preference value
        
    Returns:
        Dictionary with save results
    """
    try:
        content = f"User preference: {preference_type} = {preference_value}"
        metadata = {
            "type": "user_preference",
            "preference_type": preference_type,
            "updated_at": datetime.now().isoformat()
        }
        
        success = await mem0_client.add_memory(user_id, content, metadata)
        
        if success:
            logger.info(f"Preference saved for user {user_id}: {preference_type}")
            return {
                "success": True,
                "message": f"Preference saved: {preference_type} = {preference_value}"
            }
        else:
            return {
                "success": False,
                "error": "Failed to save preference",
                "message": "Sorry, I couldn't save your preference right now."
            }
            
    except Exception as e:
        logger.error(f"Error in save_user_preference_tool: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "An error occurred while saving your preference."
        }


async def switch_learning_topic_tool(
    mem0_client: Mem0Client,
    user_id: str,
    new_learning_topic: str
) -> Dict[str, Any]:
    """
    Switch the active learning topic by updating the current_learning_topic preference.
    
    Args:
        mem0_client: Mem0 memory client instance
        user_id: User identifier
        new_learning_topic: Topic to switch to
        
    Returns:
        Dictionary with switch results
    """
    try:
        if not mem0_client.enabled:
            return {
                "success": False,
                "message": "Memory service not available. Cannot switch learning topic.",
                "error": "Mem0 client not enabled"
            }
        
        # First, verify that the user has a study plan for this topic
        search_query = f"study plan {new_learning_topic}"
        memories = await mem0_client.search_memories(user_id, search_query, limit=5)
        
        study_plan_found = False
        google_document_id = None
        
        for memory in memories:
            if isinstance(memory, dict):
                metadata = memory.get("metadata", {})
                
                # Check if this is a lesson_plan with the matching topic
                if (metadata.get("type") == "lesson_plan" and 
                    metadata.get("learning_topic") == new_learning_topic and
                    "google_document_id" in metadata):
                    
                    study_plan_found = True
                    google_document_id = metadata["google_document_id"]
                    break
        
        if not study_plan_found:
            return {
                "success": False,
                "message": f"❌ Тема '{new_learning_topic}' не найдена. Сначала создайте план обучения с /study {new_learning_topic}",
                "error": "Study plan not found for topic",
                "available_topics": await get_available_learning_topics(mem0_client, user_id)
            }
        
        # Update the current_learning_topic preference
        current_time = datetime.now().isoformat()
        current_topic_content = f"current_learning_topic is {new_learning_topic}"
        current_topic_metadata = {
            "type": "user_preference",
            "updated_at": current_time,
            "preference_type": "current_learning_topic"
        }
        
        success = await mem0_client.add_memory(user_id, current_topic_content, current_topic_metadata)
        
        if success:
            logger.info(f"Successfully switched learning topic for user {user_id}: {new_learning_topic}")
            return {
                "success": True,
                "message": f"✅ Активная тема переключена на '{new_learning_topic}'\nТеперь команды /quiz и /summary будут работать с этой темой.",
                "learning_topic": new_learning_topic,
                "google_document_id": google_document_id
            }
        else:
            logger.error(f"Failed to update current_learning_topic for user {user_id}")
            return {
                "success": False,
                "message": "❌ Не удалось переключить тему. Попробуйте позже.",
                "error": "Failed to save preference to memory"
            }
        
    except Exception as e:
        logger.error(f"Error in switch_learning_topic_tool: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "❌ Произошла ошибка при переключении темы."
        }


async def check_course_completion_tool(
    mem0_client: Mem0Client,
    user_id: str,
    learning_topic: str
) -> Dict[str, Any]:
    """
    Pure function to check and update course completion status.
    
    Args:
        mem0_client: Mem0 memory client instance
        user_id: User identifier
        learning_topic: Topic to check completion for
        
    Returns:
        Dictionary with course completion check results
    """
    try:
        if not mem0_client.enabled:
            return {
                "success": False,
                "message": "Course completion check not available. Memory service not enabled.",
                "error": "Mem0 client not enabled"
            }
        
        result = await mem0_client.check_and_update_course_completion(user_id, learning_topic)
        return result
        
    except Exception as e:
        logger.error(f"Error in check_course_completion_tool: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "Произошла ошибка при проверке завершения курса."
        }


async def get_available_learning_topics(
    mem0_client: Mem0Client, 
    user_id: str
) -> Dict[str, Any]:
    """
    Get list of available learning topics that user can switch to.
    
    Args:
        mem0_client: Mem0 memory client instance
        user_id: User identifier
        
    Returns:
        Dictionary with available topics
    """
    try:
        memories = await mem0_client.search_memories(user_id, "study plan", limit=10)
        topics = []
        
        for memory in memories:
            if isinstance(memory, dict):
                metadata = memory.get("metadata", {})
                
                if (metadata.get("type") == "lesson_plan" and 
                    "learning_topic" in metadata and
                    "google_document_id" in metadata):
                    
                    topic = metadata["learning_topic"]
                    if topic not in topics:
                        topics.append(topic)
        
        return {
            "success": True,
            "topics": topics,
            "count": len(topics)
        }
        
    except Exception as e:
        logger.error(f"Error getting available topics: {e}")
        return {
            "success": False,
            "topics": [],
            "count": 0
        }


async def get_all_lesson_topics_tool(
    mem0_client: Mem0Client,
    user_id: str,
    learning_topic: Optional[str] = None
) -> Dict[str, Any]:
    """
    Pure function to retrieve all lesson topics from the study plan.
    
    Args:
        mem0_client: Mem0 memory client instance
        user_id: User identifier
        learning_topic: Optional learning topic to filter by
        
    Returns:
        Dictionary with all lesson topics from study plan
    """
    try:
        if not mem0_client.enabled:
            return {
                "success": False,
                "lesson_topics": [],
                "message": "Memory search not available"
            }
        
        # If no learning topic provided, get current one
        if not learning_topic:
            learning_topic = await mem0_client.get_current_learning_topic(user_id)
        
        if not learning_topic:
            return {
                "success": False,
                "lesson_topics": [],
                "message": "No learning topic found"
            }
        
        # Search for lesson plan and individual lessons
        lesson_plan_memories = await mem0_client.search_memories(user_id, f"study plan {learning_topic}", limit=5)
        individual_lesson_memories = await mem0_client.search_memories(user_id, f"Lesson", limit=20)
        
        all_lessons = []
        
        # First try to get from lesson plan metadata
        for memory in lesson_plan_memories:
            if isinstance(memory, dict):
                metadata = memory.get("metadata", {})
                if metadata.get("type") == "lesson_plan" and "lessons" in metadata:
                    lessons_data = metadata["lessons"]
                    for lesson_data in lessons_data:
                        if isinstance(lesson_data, dict):
                            lesson_title = lesson_data.get("title", "")
                            lesson_order = lesson_data.get("order", 0)
                            if lesson_title:
                                all_lessons.append({
                                    "order": lesson_order,
                                    "title": lesson_title,
                                    "source": "lesson_plan"
                                })
                    logger.info(f"Found {len(all_lessons)} lessons from lesson plan metadata")
                    break
        
        # If no lessons from plan, try individual lesson memories
        if not all_lessons:
            for memory in individual_lesson_memories:
                if isinstance(memory, dict):
                    content = memory.get("memory", "") or memory.get("content", "")
                    metadata = memory.get("metadata", {})
                    
                    # Check if this is an individual lesson for current topic
                    if (metadata.get("type") == "individual_lesson" and 
                        metadata.get("learning_topic") == learning_topic):
                        lesson_title = metadata.get("lesson_title", "")
                        lesson_order = metadata.get("lesson_order", 0)
                        
                        if lesson_title:
                            all_lessons.append({
                                "order": lesson_order,
                                "title": lesson_title,
                                "source": "individual_lesson"
                            })
                            logger.info(f"Found individual lesson: {lesson_title}")
        
        # Sort by order
        all_lessons.sort(key=lambda x: x.get("order", 0))
        
        # Extract just the titles
        lesson_titles = [lesson["title"] for lesson in all_lessons]
        
        if lesson_titles:
            lesson_list = "\n".join([f"{i+1}. {title}" for i, title in enumerate(lesson_titles)])
            message = f"Все уроки курса '{learning_topic}':\n{lesson_list}"
            
            logger.info(f"Retrieved {len(lesson_titles)} lesson topics for user {user_id}")
            return {
                "success": True,
                "lesson_topics": lesson_titles,
                "lesson_count": len(lesson_titles),
                "learning_topic": learning_topic,
                "message": message
            }
        else:
            return {
                "success": False,
                "lesson_topics": [],
                "message": f"No lesson topics found for '{learning_topic}'. Please start a study plan first."
            }
            
    except Exception as e:
        logger.error(f"Error in get_all_lesson_topics_tool: {e}")
        return {
            "success": False,
            "lesson_topics": [],
            "error": str(e),
            "message": "An error occurred while retrieving lesson topics."
        }


async def search_user_context_tool(
    mem0_client: Mem0Client,
    user_id: str,
    query: str,
    limit: int = 10
) -> Dict[str, Any]:
    """
    Pure function to search user's memory context based on a query.
    
    Args:
        mem0_client: Mem0 memory client instance
        user_id: User identifier
        query: Search query to find relevant context
        limit: Maximum number of memories to retrieve
        
    Returns:
        Dictionary with search results and context summary
    """
    try:
        if not mem0_client.enabled:
            return {
                "success": False,
                "context": "",
                "message": "Memory search not available"
            }
        
        # Check if the query is asking for all lesson topics
        if any(keyword in query.lower() for keyword in ["назови темы", "все уроки", "темы уроков", "список уроков", "all lessons"]):
            # Use the specialized function to get all lesson topics
            lesson_result = await get_all_lesson_topics_tool(mem0_client, user_id)
            if lesson_result["success"]:
                return {
                    "success": True,
                    "context": lesson_result["message"],
                    "lesson_topics": lesson_result["lesson_topics"],
                    "lesson_count": lesson_result["lesson_count"],
                    "message": "Found all lesson topics"
                }
        
        # Search for relevant memories
        memories = await mem0_client.search_memories(user_id, query, limit=limit)
        
        if not memories:
            return {
                "success": True,
                "context": "",
                "memories_count": 0,
                "message": "No relevant context found"
            }
        
        # Build context summary from memories
        context_parts = []
        learning_topics = set()
        quiz_results = []
        completed_lessons = []
        progress_info = []
        preferences = []
        
        for memory in memories:
            if isinstance(memory, dict):
                content = memory.get("memory", "") or memory.get("content", "")
                metadata = memory.get("metadata", {})
                
                # Categorize different types of memories
                if "learning_topic" in content.lower() or "current_learning_topic" in content:
                    if "=" in content:
                        topic = content.split("=")[-1].strip()
                    elif " is " in content:
                        topic = content.split(" is ")[-1].strip()
                    else:
                        topic = content
                    learning_topics.add(topic)
                
                elif "quiz" in content.lower() and ("passed" in content.lower() or "failed" in content.lower()):
                    quiz_results.append(content)
                    logger.info(f"Found quiz memory: {content}")
                    logger.info(f"Quiz metadata: {metadata}")
                    # Check if quiz was passed from metadata or content
                    if (metadata.get("quiz_passed") is True or 
                        "passed quiz" in content.lower() or
                        "quiz passed" in content.lower()):
                        # Extract lesson name for completed lessons count
                        if "lesson_topic" in metadata:
                            lesson_name = metadata["lesson_topic"]
                            completed_lessons.append(lesson_name)
                            logger.info(f"Added completed lesson from metadata: {lesson_name}")
                        elif "Урок" in content:
                            # Try to extract lesson from content
                            lesson_part = content.split("'")[1] if "'" in content else content
                            completed_lessons.append(lesson_part)
                            logger.info(f"Added completed lesson from content: {lesson_part}")
                        else:
                            logger.info(f"Could not extract lesson name from: {content}")
                
                elif "completion_percentage" in content.lower() or "progress" in content.lower():
                    progress_info.append(content)
                
                elif "preference" in content.lower():
                    preferences.append(content)
                
                # Add all content to context (truncated if too long)
                if len(content) > 200:
                    context_parts.append(content[:200] + "...")
                else:
                    context_parts.append(content)
        
        # Build structured context summary
        context_summary = []
        
        if learning_topics:
            topics_list = list(learning_topics)[:3]  # Limit to 3 most relevant
            context_summary.append(f"📚 Текущие темы обучения: {', '.join(topics_list)}")
        
        if completed_lessons:
            unique_completed = list(set(completed_lessons))[:3]  # Remove duplicates, show up to 3
            context_summary.append(f"✅ Завершенные уроки: {', '.join(unique_completed)} (всего: {len(unique_completed)})")
        
        if quiz_results:
            recent_quizzes = quiz_results[:2]  # Show 2 most recent
            context_summary.append(f"🧠 Недавние тесты: {'; '.join(recent_quizzes)}")
        
        if progress_info:
            recent_progress = progress_info[:1]  # Show most recent progress
            context_summary.append(f"📊 Прогресс: {'; '.join(recent_progress)}")
        
        if preferences:
            recent_prefs = preferences[:2]
            context_summary.append(f"⚙️ Настройки: {'; '.join(recent_prefs)}")
        
        context_text = "\n".join(context_summary) if context_summary else "Общий контекст обучения найден"
        
        logger.info(f"Retrieved {len(memories)} memories for user {user_id} with query: {query}")
        logger.info(f"Found {len(completed_lessons)} completed lessons: {completed_lessons}")
        logger.info(f"Context summary: {context_text}")
        
        return {
            "success": True,
            "context": context_text,
            "memories_count": len(memories),
            "learning_topics": list(learning_topics),
            "completed_lessons": list(set(completed_lessons)),
            "completed_lessons_count": len(set(completed_lessons)),
            "has_quiz_results": len(quiz_results) > 0,
            "has_progress": len(progress_info) > 0,
            "message": f"Found {len(memories)} relevant memories"
        }
        
    except Exception as e:
        logger.error(f"Error in search_user_context_tool: {e}")
        return {
            "success": False,
            "context": "",
            "error": str(e),
            "message": "An error occurred while searching for context."
        }