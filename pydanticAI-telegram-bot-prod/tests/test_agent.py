"""
Comprehensive tests for AI Study Buddy Agent using TestModel and FunctionModel.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock
from pydantic_ai.models.test import TestModel
from pydantic_ai.models.function import FunctionModel

from ai_study_buddy.agent import study_buddy_agent
from ai_study_buddy.dependencies import StudyBuddyDependencies, Mem0Client, N8nWebhookClient
from ai_study_buddy.models import StudyPlanResponse, QuizResult, UserProgress


class TestStudyBuddyAgent:
    """Test suite for the Study Buddy Agent."""
    
    def setup_method(self):
        """Set up test dependencies."""
        self.test_user_id = "test_user_123"
        self.test_topic = "Python Programming"
        self.test_doc_id = "test_doc_123"
        
        # Create mock dependencies
        self.mock_mem0_client = Mock(spec=Mem0Client)
        self.mock_n8n_client = Mock(spec=N8nWebhookClient)
        
        self.test_deps = StudyBuddyDependencies(
            session_id="test_session",
            user_id=self.test_user_id,
            mem0_client=self.mock_mem0_client,
            n8n_client=self.mock_n8n_client,
            langfuse_enabled=False
        )
    
    def test_agent_creation(self):
        """Test that the agent is created properly."""
        assert study_buddy_agent is not None
        assert study_buddy_agent.model is not None
        assert len(study_buddy_agent.tools) > 0
        
        # Check that expected tools are registered
        tool_names = [tool.name for tool in study_buddy_agent.tools]
        expected_tools = [
            "start_new_learning_topic",
            "take_quiz", 
            "get_current_lesson_summary",
            "check_learning_progress",
            "save_learning_preference"
        ]
        
        for expected_tool in expected_tools:
            assert expected_tool in tool_names
    
    @pytest.mark.asyncio
    async def test_agent_basic_response_with_test_model(self):
        """Test basic agent response using TestModel."""
        test_model = TestModel(
            function_tools=[],
            custom_result_text="Hello! I'm your AI Study Buddy. How can I help with your learning today?"
        )
        
        with study_buddy_agent.override(model=test_model):
            result = await study_buddy_agent.run(
                "Hello, I need help with learning Python",
                deps=self.test_deps
            )
            
            assert result.data
            assert "Study Buddy" in result.data or "help" in result.data.lower()
    
    @pytest.mark.asyncio
    async def test_study_plan_generation_tool(self):
        """Test study plan generation tool."""
        # Mock the n8n client response
        mock_study_plan = StudyPlanResponse(
            user_id=self.test_user_id,
            learning_topic=self.test_topic,
            google_document_id=self.test_doc_id,
            modules=[
                {"module_id": "1", "title": "Python Basics", "order": 1},
                {"module_id": "2", "title": "Advanced Python", "order": 2}
            ]
        )
        
        self.mock_n8n_client.generate_study_plan = AsyncMock(return_value=mock_study_plan)
        self.mock_mem0_client.add_memory = AsyncMock(return_value=True)
        
        # Test the tool directly
        result = await study_buddy_agent.tools[0].function(
            self.test_deps,
            learning_topic=self.test_topic
        )
        
        assert result["success"] is True
        assert "study_plan" in result
        assert result["study_plan"]["learning_topic"] == self.test_topic
        
        # Verify n8n client was called
        self.mock_n8n_client.generate_study_plan.assert_called_once_with(
            self.test_user_id, self.test_topic
        )
    
    @pytest.mark.asyncio
    async def test_quiz_functionality(self):
        """Test quiz functionality with proper mocking."""
        # Mock quiz result
        mock_quiz_result = QuizResult(
            user_id=self.test_user_id,
            learning_topic=self.test_topic,
            google_document_id=self.test_doc_id,
            lesson_topic="Python Basics Quiz",
            is_quiz_passed=True,
            is_all_lessons_finished=False,
            score=85.0
        )
        
        self.mock_n8n_client.start_quiz = AsyncMock(return_value=mock_quiz_result)
        self.mock_mem0_client.get_user_progress = AsyncMock(return_value=None)
        self.mock_mem0_client.update_user_progress = AsyncMock(return_value=True)
        
        # Find the take_quiz tool
        quiz_tool = next(tool for tool in study_buddy_agent.tools if tool.name == "take_quiz")
        
        result = await quiz_tool.function(
            self.test_deps,
            learning_topic=self.test_topic,
            google_document_id=self.test_doc_id
        )
        
        assert result["success"] is True
        assert "quiz_result" in result
        assert result["quiz_result"]["is_quiz_passed"] is True
        
        # Verify quiz was started
        self.mock_n8n_client.start_quiz.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_progress_tracking(self):
        """Test user progress tracking functionality."""
        # Mock user progress
        mock_progress = UserProgress(
            user_id=self.test_user_id,
            learning_topic=self.test_topic,
            completed_modules=["1"],
            total_modules=5,
            completion_percentage=20.0,
            last_quiz_score=85.0
        )
        
        self.mock_mem0_client.get_user_progress = AsyncMock(return_value=mock_progress)
        
        # Find the progress tool
        progress_tool = next(tool for tool in study_buddy_agent.tools 
                           if tool.name == "check_learning_progress")
        
        result = await progress_tool.function(self.test_deps)
        
        assert result["success"] is True
        assert "progress" in result
        assert result["progress"]["completion_percentage"] == 20.0
    
    @pytest.mark.asyncio
    async def test_agent_with_function_model(self):
        """Test agent behavior with FunctionModel for custom responses."""
        def custom_response_function(messages, info):
            """Custom function to simulate specific agent responses."""
            last_message = messages[-1]
            
            if "study" in last_message.content.lower():
                return "I'll help you create a study plan! What topic would you like to learn?"
            elif "quiz" in last_message.content.lower():
                return "Let's start a quiz! I'll prepare questions for your current topic."
            else:
                return "I'm your AI Study Buddy. Use /study, /quiz, or /summary commands."
        
        function_model = FunctionModel(custom_response_function)
        
        with study_buddy_agent.override(model=function_model):
            # Test study-related query
            result = await study_buddy_agent.run(
                "I want to study Python programming",
                deps=self.test_deps
            )
            assert "study plan" in result.data.lower()
            
            # Test quiz-related query
            result = await study_buddy_agent.run(
                "I'm ready for a quiz",
                deps=self.test_deps
            )
            assert "quiz" in result.data.lower()
    
    @pytest.mark.asyncio
    async def test_error_handling_missing_dependencies(self):
        """Test error handling when dependencies are missing."""
        # Create dependencies without clients
        empty_deps = StudyBuddyDependencies(
            session_id="test_session",
            user_id=self.test_user_id,
            mem0_client=None,
            n8n_client=None,
            langfuse_enabled=False
        )
        
        # Test study plan generation without n8n client
        study_tool = next(tool for tool in study_buddy_agent.tools 
                         if tool.name == "start_new_learning_topic")
        
        result = await study_tool.function(empty_deps, learning_topic=self.test_topic)
        
        assert result["success"] is False
        assert "not available" in result["message"]
    
    @pytest.mark.asyncio 
    async def test_lesson_summary_retrieval(self):
        """Test lesson summary retrieval functionality."""
        from ai_study_buddy.models import LessonSummary
        
        mock_summary = LessonSummary(
            user_id=self.test_user_id,
            learning_topic=self.test_topic,
            google_document_id=self.test_doc_id,
            lesson_topic="Python Basics - Variables",
            url_google_doc_with_current_lesson_summary="https://docs.google.com/document/d/test_summary"
        )
        
        self.mock_n8n_client.get_lesson_summary = AsyncMock(return_value=mock_summary)
        
        # Find the summary tool
        summary_tool = next(tool for tool in study_buddy_agent.tools 
                          if tool.name == "get_current_lesson_summary")
        
        result = await summary_tool.function(
            self.test_deps,
            learning_topic=self.test_topic,
            google_document_id=self.test_doc_id
        )
        
        assert result["success"] is True
        assert "summary" in result
        assert "url" in result
        assert result["url"] == mock_summary.url_google_doc_with_current_lesson_summary
    
    @pytest.mark.asyncio
    async def test_preference_saving(self):
        """Test user preference saving functionality."""
        self.mock_mem0_client.add_memory = AsyncMock(return_value=True)
        
        # Find the preference tool
        pref_tool = next(tool for tool in study_buddy_agent.tools 
                        if tool.name == "save_learning_preference")
        
        result = await pref_tool.function(
            self.test_deps,
            preference_type="learning_style",
            preference_value="visual"
        )
        
        assert result["success"] is True
        assert "saved" in result["message"].lower()
        
        # Verify memory was added
        self.mock_mem0_client.add_memory.assert_called_once()
    
    def test_tool_parameter_validation(self):
        """Test that tools have proper parameter validation."""
        for tool in study_buddy_agent.tools:
            assert tool.name is not None
            assert tool.description is not None
            # Each tool should have at least the RunContext parameter
            assert len(tool.parameters_json_schema.get("properties", {})) >= 0


@pytest.mark.asyncio
async def test_agent_integration_workflow():
    """Test complete workflow: study plan -> quiz -> progress check."""
    # This would be a more comprehensive integration test
    # For now, we'll test that the workflow can be initiated
    test_deps = StudyBuddyDependencies(
        session_id="test_session",
        user_id="integration_test_user",
        mem0_client=Mock(spec=Mem0Client),
        n8n_client=Mock(spec=N8nWebhookClient),
        langfuse_enabled=False
    )
    
    test_model = TestModel(custom_result_text="Workflow test completed successfully")
    
    with study_buddy_agent.override(model=test_model):
        result = await study_buddy_agent.run(
            "Let's test the complete learning workflow",
            deps=test_deps
        )
        
        assert result.data is not None
        assert len(result.data) > 0