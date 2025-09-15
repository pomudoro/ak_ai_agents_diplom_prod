"""
Tests for AI Study Buddy tool functions.
"""

import pytest
from unittest.mock import Mock, AsyncMock

from ai_study_buddy.tools import (
    generate_study_plan_tool,
    start_quiz_tool,
    get_lesson_summary_tool,
    get_user_progress_tool,
    save_user_preference_tool
)
from ai_study_buddy.dependencies import Mem0Client, N8nWebhookClient
from ai_study_buddy.models import StudyPlanResponse, QuizResult, LessonSummary, UserProgress


class TestStudyBuddyTools:
    """Test suite for Study Buddy tool functions."""
    
    def setup_method(self):
        """Set up test dependencies."""
        self.test_user_id = "test_user_123"
        self.test_topic = "Machine Learning"
        self.test_doc_id = "doc_123"
        
        # Create mock clients
        self.mock_mem0_client = Mock(spec=Mem0Client)
        self.mock_n8n_client = Mock(spec=N8nWebhookClient)
    
    @pytest.mark.asyncio
    async def test_generate_study_plan_tool_success(self):
        """Test successful study plan generation."""
        # Mock study plan response
        mock_study_plan = StudyPlanResponse(
            user_id=self.test_user_id,
            learning_topic=self.test_topic,
            google_document_id=self.test_doc_id,
            modules=[
                {"module_id": "1", "title": "ML Basics", "order": 1},
                {"module_id": "2", "title": "Algorithms", "order": 2},
                {"module_id": "3", "title": "Neural Networks", "order": 3}
            ]
        )
        
        self.mock_n8n_client.generate_study_plan = AsyncMock(return_value=mock_study_plan)
        
        result = await generate_study_plan_tool(
            self.mock_n8n_client,
            self.test_user_id,
            self.test_topic
        )
        
        assert result["success"] is True
        assert "study_plan" in result
        assert result["study_plan"]["learning_topic"] == self.test_topic
        assert len(result["study_plan"]["modules"]) == 3
        assert "3 modules" in result["message"]
        
        # Verify the n8n client was called correctly
        self.mock_n8n_client.generate_study_plan.assert_called_once_with(
            self.test_user_id, self.test_topic
        )
    
    @pytest.mark.asyncio
    async def test_generate_study_plan_tool_failure(self):
        """Test study plan generation failure."""
        self.mock_n8n_client.generate_study_plan = AsyncMock(return_value=None)
        
        result = await generate_study_plan_tool(
            self.mock_n8n_client,
            self.test_user_id,
            self.test_topic
        )
        
        assert result["success"] is False
        assert "error" in result
        assert "couldn't create" in result["message"]
    
    @pytest.mark.asyncio
    async def test_generate_study_plan_tool_exception(self):
        """Test study plan generation with exception."""
        self.mock_n8n_client.generate_study_plan = AsyncMock(
            side_effect=Exception("Network error")
        )
        
        result = await generate_study_plan_tool(
            self.mock_n8n_client,
            self.test_user_id,
            self.test_topic
        )
        
        assert result["success"] is False
        assert "Network error" in result["error"]
        assert "error occurred" in result["message"]
    
    @pytest.mark.asyncio
    async def test_start_quiz_tool_success_passed(self):
        """Test successful quiz with passing grade."""
        # Mock quiz result - passed
        mock_quiz_result = QuizResult(
            user_id=self.test_user_id,
            learning_topic=self.test_topic,
            google_document_id=self.test_doc_id,
            lesson_topic="ML Basics Quiz",
            is_quiz_passed=True,
            is_all_lessons_finished=False,
            score=88.5
        )
        
        # Mock existing user progress
        mock_progress = UserProgress(
            user_id=self.test_user_id,
            learning_topic=self.test_topic,
            google_document_id=self.test_doc_id,
            completed_modules=["1"],
            total_modules=3
        )
        
        self.mock_n8n_client.start_quiz = AsyncMock(return_value=mock_quiz_result)
        self.mock_mem0_client.get_user_progress = AsyncMock(return_value=mock_progress)
        self.mock_mem0_client.update_user_progress = AsyncMock(return_value=True)
        
        result = await start_quiz_tool(
            self.mock_n8n_client,
            self.mock_mem0_client,
            self.test_user_id,
            self.test_topic,
            self.test_doc_id
        )
        
        assert result["success"] is True
        assert "quiz_result" in result
        assert "✅ Quiz passed" in result["message"]
        assert result["progress_updated"] is True
        
        # Verify progress was updated
        self.mock_mem0_client.update_user_progress.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_start_quiz_tool_failed_quiz(self):
        """Test quiz with failing grade."""
        mock_quiz_result = QuizResult(
            user_id=self.test_user_id,
            learning_topic=self.test_topic,
            google_document_id=self.test_doc_id,
            lesson_topic="ML Basics Quiz",
            is_quiz_passed=False,
            is_all_lessons_finished=False,
            score=45.0
        )
        
        self.mock_n8n_client.start_quiz = AsyncMock(return_value=mock_quiz_result)
        self.mock_mem0_client.get_user_progress = AsyncMock(return_value=None)
        
        result = await start_quiz_tool(
            self.mock_n8n_client,
            self.mock_mem0_client,
            self.test_user_id,
            self.test_topic,
            self.test_doc_id
        )
        
        assert result["success"] is True
        assert "❌ Quiz not passed" in result["message"]
        assert result["progress_updated"] is False
        
        # Verify progress was NOT updated for failed quiz
        self.mock_mem0_client.update_user_progress.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_start_quiz_tool_course_completed(self):
        """Test quiz with course completion."""
        mock_quiz_result = QuizResult(
            user_id=self.test_user_id,
            learning_topic=self.test_topic,
            google_document_id=self.test_doc_id,
            lesson_topic="Final ML Quiz",
            is_quiz_passed=True,
            is_all_lessons_finished=True,
            score=92.0
        )
        
        self.mock_n8n_client.start_quiz = AsyncMock(return_value=mock_quiz_result)
        self.mock_mem0_client.get_user_progress = AsyncMock(return_value=None)
        self.mock_mem0_client.update_user_progress = AsyncMock(return_value=True)
        
        result = await start_quiz_tool(
            self.mock_n8n_client,
            self.mock_mem0_client,
            self.test_user_id,
            self.test_topic,
            self.test_doc_id
        )
        
        assert result["success"] is True
        assert "✅ Quiz passed" in result["message"]
        assert "🎉 Congratulations" in result["message"]
        assert "completed all lessons" in result["message"]
    
    @pytest.mark.asyncio
    async def test_get_lesson_summary_tool_success(self):
        """Test successful lesson summary retrieval."""
        mock_summary = LessonSummary(
            user_id=self.test_user_id,
            learning_topic=self.test_topic,
            google_document_id=self.test_doc_id,
            lesson_topic="Introduction to Neural Networks",
            url_google_doc_with_current_lesson_summary="https://docs.google.com/document/d/summary123"
        )
        
        self.mock_n8n_client.get_lesson_summary = AsyncMock(return_value=mock_summary)
        
        result = await get_lesson_summary_tool(
            self.mock_n8n_client,
            self.test_user_id,
            self.test_topic,
            self.test_doc_id
        )
        
        assert result["success"] is True
        assert "summary" in result
        assert "📚 Current lesson" in result["message"]
        assert "Introduction to Neural Networks" in result["message"]
        assert result["url"] == mock_summary.url_google_doc_with_current_lesson_summary
    
    @pytest.mark.asyncio
    async def test_get_lesson_summary_tool_failure(self):
        """Test lesson summary retrieval failure."""
        self.mock_n8n_client.get_lesson_summary = AsyncMock(return_value=None)
        
        result = await get_lesson_summary_tool(
            self.mock_n8n_client,
            self.test_user_id,
            self.test_topic,
            self.test_doc_id
        )
        
        assert result["success"] is False
        assert "couldn't retrieve" in result["message"]
    
    @pytest.mark.asyncio
    async def test_get_user_progress_tool_with_progress(self):
        """Test user progress retrieval with existing progress."""
        mock_progress = UserProgress(
            user_id=self.test_user_id,
            learning_topic=self.test_topic,
            completed_modules=["1", "2"],
            total_modules=5,
            completion_percentage=40.0,
            last_quiz_score=85.5,
            is_course_completed=False
        )
        
        self.mock_mem0_client.get_user_progress = AsyncMock(return_value=mock_progress)
        
        result = await get_user_progress_tool(
            self.mock_mem0_client,
            self.test_user_id
        )
        
        assert result["success"] is True
        assert "progress" in result
        assert "📊 Learning Progress" in result["message"]
        assert "Completed: 2 modules" in result["message"]
        assert "Progress: 40.0%" in result["message"]
        assert "Last Quiz Score: 85.5%" in result["message"]
        assert "Keep going" in result["message"]
    
    @pytest.mark.asyncio
    async def test_get_user_progress_tool_completed_course(self):
        """Test user progress retrieval with completed course."""
        mock_progress = UserProgress(
            user_id=self.test_user_id,
            learning_topic=self.test_topic,
            completed_modules=["1", "2", "3", "4", "5"],
            total_modules=5,
            completion_percentage=100.0,
            is_course_completed=True
        )
        
        self.mock_mem0_client.get_user_progress = AsyncMock(return_value=mock_progress)
        
        result = await get_user_progress_tool(
            self.mock_mem0_client,
            self.test_user_id
        )
        
        assert result["success"] is True
        assert "🎉 Course completed!" in result["message"]
    
    @pytest.mark.asyncio
    async def test_get_user_progress_tool_no_progress(self):
        """Test user progress retrieval with no existing progress."""
        self.mock_mem0_client.get_user_progress = AsyncMock(return_value=None)
        
        result = await get_user_progress_tool(
            self.mock_mem0_client,
            self.test_user_id
        )
        
        assert result["success"] is True
        assert result["progress"] is None
        assert "No learning progress found" in result["message"]
        assert "/study [topic]" in result["message"]
    
    @pytest.mark.asyncio
    async def test_save_user_preference_tool_success(self):
        """Test successful preference saving."""
        self.mock_mem0_client.add_memory = AsyncMock(return_value=True)
        
        result = await save_user_preference_tool(
            self.mock_mem0_client,
            self.test_user_id,
            "learning_style",
            "visual"
        )
        
        assert result["success"] is True
        assert "Preference saved: learning_style = visual" in result["message"]
        
        # Verify memory was added with correct content
        self.mock_mem0_client.add_memory.assert_called_once()
        call_args = self.mock_mem0_client.add_memory.call_args
        assert call_args[0][0] == self.test_user_id  # user_id
        assert "learning_style = visual" in call_args[0][1]  # content
        assert call_args[0][2]["type"] == "user_preference"  # metadata
    
    @pytest.mark.asyncio
    async def test_save_user_preference_tool_failure(self):
        """Test preference saving failure."""
        self.mock_mem0_client.add_memory = AsyncMock(return_value=False)
        
        result = await save_user_preference_tool(
            self.mock_mem0_client,
            self.test_user_id,
            "difficulty_level",
            "intermediate"
        )
        
        assert result["success"] is False
        assert "couldn't save" in result["message"]
    
    @pytest.mark.asyncio
    async def test_tool_error_handling(self):
        """Test error handling in tool functions."""
        # Test with exception in n8n client
        self.mock_n8n_client.generate_study_plan = AsyncMock(
            side_effect=Exception("Connection timeout")
        )
        
        result = await generate_study_plan_tool(
            self.mock_n8n_client,
            self.test_user_id,
            self.test_topic
        )
        
        assert result["success"] is False
        assert "Connection timeout" in result["error"]
        assert "error occurred" in result["message"]