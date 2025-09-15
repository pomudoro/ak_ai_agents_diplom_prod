"""
Integration tests for AI Study Buddy external services.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
import httpx

from ai_study_buddy.dependencies import (
    Mem0Client, N8nWebhookClient, StudyBuddyDependencies,
    create_study_buddy_dependencies, validate_external_services
)
from ai_study_buddy.models import StudyPlanResponse, QuizResult, LessonSummary, UserProgress
from ai_study_buddy.settings import settings


class TestMem0Integration:
    """Test suite for Mem0 client integration."""
    
    def setup_method(self):
        """Set up test dependencies."""
        self.test_user_id = "test_user_123"
        self.test_api_key = "test_mem0_key"
        
    def test_mem0_client_initialization(self):
        """Test Mem0 client initialization."""
        # Test with API key
        client = Mem0Client(api_key=self.test_api_key)
        assert client.api_key == self.test_api_key
        assert client.enabled is True
        
        # Test without API key
        client_no_key = Mem0Client(api_key=None)
        assert client_no_key.enabled is False
    
    @pytest.mark.asyncio
    async def test_mem0_add_memory_success(self):
        """Test successful memory addition."""
        client = Mem0Client(api_key=self.test_api_key)
        
        # Mock httpx response
        mock_response = Mock()
        mock_response.status_code = 201
        mock_response.json.return_value = {"id": "memory_123"}
        
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            
            result = await client.add_memory(
                self.test_user_id,
                "User completed Python basics module",
                {"type": "learning_progress"}
            )
            
            assert result is True
    
    @pytest.mark.asyncio
    async def test_mem0_add_memory_failure(self):
        """Test memory addition failure."""
        client = Mem0Client(api_key=self.test_api_key)
        
        # Mock httpx response with error
        mock_response = Mock()
        mock_response.status_code = 400
        mock_response.text = "Bad request"
        
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            
            result = await client.add_memory(
                self.test_user_id,
                "Test content"
            )
            
            assert result is False
    
    @pytest.mark.asyncio
    async def test_mem0_search_memories(self):
        """Test memory search functionality."""
        client = Mem0Client(api_key=self.test_api_key)
        
        # Mock httpx response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "memories": [
                {"content": "User prefers visual learning", "score": 0.9},
                {"content": "User completed module 1", "score": 0.8}
            ]
        }
        
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            result = await client.search_memories(
                self.test_user_id,
                "learning progress"
            )
            
            assert len(result) == 2
            assert result[0]["content"] == "User prefers visual learning"
            assert result[0]["score"] == 0.9
    
    @pytest.mark.asyncio
    async def test_mem0_disabled_operations(self):
        """Test Mem0 operations when disabled (no API key)."""
        client = Mem0Client(api_key=None)
        
        # Test add_memory returns True (mock operation)
        result = await client.add_memory(self.test_user_id, "test content")
        assert result is True
        
        # Test search returns mock data
        search_result = await client.search_memories(self.test_user_id, "test query")
        assert len(search_result) == 1
        assert "Mock memory" in search_result[0]["content"]
    
    @pytest.mark.asyncio
    async def test_mem0_user_progress_operations(self):
        """Test user progress specific operations."""
        client = Mem0Client(api_key=self.test_api_key)
        
        # Test get_user_progress with no memories
        with patch.object(client, 'search_memories', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = []
            
            progress = await client.get_user_progress(self.test_user_id)
            assert progress is None
        
        # Test update_user_progress
        test_progress = UserProgress(
            user_id=self.test_user_id,
            learning_topic="Python",
            completion_percentage=50.0
        )
        
        with patch.object(client, 'add_memory', new_callable=AsyncMock) as mock_add:
            mock_add.return_value = True
            
            result = await client.update_user_progress(test_progress)
            assert result is True
            
            # Verify add_memory was called with correct content
            mock_add.assert_called_once()
            call_args = mock_add.call_args[0]
            assert "Topic: Python" in call_args[1]
            assert "Last quiz score: None" in call_args[1]


class TestN8nIntegration:
    """Test suite for n8n webhook client integration."""
    
    def setup_method(self):
        """Set up test dependencies."""
        self.test_user_id = "test_user_123"
        self.test_topic = "Data Science"
        self.test_doc_id = "doc_123"
        
    def test_n8n_client_initialization(self):
        """Test N8n client initialization."""
        # Mock settings
        with patch.object(settings, 'n8n_webhook_study_plan_url', 'https://test.n8n.url'):
            client = N8nWebhookClient()
            assert client.enabled is True
        
        # Test without URLs
        with patch.object(settings, 'n8n_webhook_study_plan_url', None), \
             patch.object(settings, 'n8n_webhook_quiz_url', None), \
             patch.object(settings, 'n8n_webhook_summary_url', None):
            client = N8nWebhookClient()
            assert client.enabled is False
    
    @pytest.mark.asyncio
    async def test_n8n_generate_study_plan_success(self):
        """Test successful study plan generation."""
        with patch.object(settings, 'n8n_webhook_study_plan_url', 'https://test.n8n.url/study-plan'):
            client = N8nWebhookClient()
            
            # Mock httpx response
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "user_id": self.test_user_id,
                "learning_topic": self.test_topic,
                "google_document_id": self.test_doc_id,
                "modules": [
                    {"module_id": "1", "title": "DS Basics", "order": 1},
                    {"module_id": "2", "title": "Statistics", "order": 2}
                ]
            }
            
            with patch("httpx.AsyncClient") as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                    return_value=mock_response
                )
                
                result = await client.generate_study_plan(self.test_user_id, self.test_topic)
                
                assert result is not None
                assert isinstance(result, StudyPlanResponse)
                assert result.learning_topic == self.test_topic
                assert len(result.modules) == 2
    
    @pytest.mark.asyncio
    async def test_n8n_generate_study_plan_failure(self):
        """Test study plan generation failure."""
        with patch.object(settings, 'n8n_webhook_study_plan_url', 'https://test.n8n.url/study-plan'):
            client = N8nWebhookClient()
            
            # Mock httpx response with error
            mock_response = Mock()
            mock_response.status_code = 500
            
            with patch("httpx.AsyncClient") as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                    return_value=mock_response
                )
                
                result = await client.generate_study_plan(self.test_user_id, self.test_topic)
                assert result is None
    
    @pytest.mark.asyncio
    async def test_n8n_start_quiz_success(self):
        """Test successful quiz start."""
        with patch.object(settings, 'n8n_webhook_quiz_url', 'https://test.n8n.url/quiz'):
            client = N8nWebhookClient()
            
            # Mock httpx response
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "user_id": self.test_user_id,
                "learning_topic": self.test_topic,
                "google_document_id": self.test_doc_id,
                "lesson_topic": "Quiz: DS Basics",
                "is_quiz_passed": True,
                "is_all_lessons_finished": False,
                "score": 85.0
            }
            
            with patch("httpx.AsyncClient") as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                    return_value=mock_response
                )
                
                result = await client.start_quiz(
                    self.test_user_id, self.test_topic, self.test_doc_id
                )
                
                assert result is not None
                assert isinstance(result, QuizResult)
                assert result.is_quiz_passed is True
                assert result.score == 85.0
    
    @pytest.mark.asyncio
    async def test_n8n_get_lesson_summary_success(self):
        """Test successful lesson summary retrieval."""
        with patch.object(settings, 'n8n_webhook_summary_url', 'https://test.n8n.url/summary'):
            client = N8nWebhookClient()
            
            # Mock httpx response
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "user_id": self.test_user_id,
                "learning_topic": self.test_topic,
                "google_document_id": self.test_doc_id,
                "lesson_topic": "Introduction to Statistics",
                "url_google_doc_with_current_lesson_summary": "https://docs.google.com/document/d/summary123"
            }
            
            with patch("httpx.AsyncClient") as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                    return_value=mock_response
                )
                
                result = await client.get_lesson_summary(
                    self.test_user_id, self.test_topic, self.test_doc_id
                )
                
                assert result is not None
                assert isinstance(result, LessonSummary)
                assert result.lesson_topic == "Introduction to Statistics"
                assert "summary123" in result.url_google_doc_with_current_lesson_summary
    
    @pytest.mark.asyncio
    async def test_n8n_disabled_operations(self):
        """Test n8n operations when disabled (no webhook URLs)."""
        with patch.object(settings, 'n8n_webhook_study_plan_url', None):
            client = N8nWebhookClient()
            
            # Test generate_study_plan returns mock data
            result = await client.generate_study_plan(self.test_user_id, self.test_topic)
            assert result is not None
            assert result.learning_topic == self.test_topic
            assert result.google_document_id == "mock_doc_id"
            assert len(result.modules) == 2


class TestDependencyManagement:
    """Test suite for dependency management functions."""
    
    def test_create_study_buddy_dependencies(self):
        """Test creation of StudyBuddyDependencies."""
        deps = create_study_buddy_dependencies(
            session_id="test_session",
            user_id="test_user"
        )
        
        assert isinstance(deps, StudyBuddyDependencies)
        assert deps.session_id == "test_session"
        assert deps.user_id == "test_user"
        assert deps.mem0_client is not None
        assert deps.n8n_client is not None
        assert isinstance(deps.langfuse_enabled, bool)
    
    def test_validate_external_services(self):
        """Test external service validation."""
        with patch.object(settings, 'mem0_api_key', 'test_key'), \
             patch.object(settings, 'langfuse_secret_key', 'test_secret'), \
             patch.object(settings, 'langfuse_public_key', 'test_public'):
            
            results = validate_external_services()
            
            assert isinstance(results, dict)
            assert "mem0" in results
            assert "n8n" in results  
            assert "langfuse" in results
            assert results["mem0"] is True
            assert results["langfuse"] is True
    
    def test_dependency_error_handling(self):
        """Test dependency creation with missing services."""
        # This should not raise an exception even with missing configurations
        deps = create_study_buddy_dependencies()
        
        assert deps is not None
        assert deps.mem0_client is not None
        assert deps.n8n_client is not None


class TestEndToEndIntegration:
    """End-to-end integration tests (when external services are available)."""
    
    @pytest.mark.asyncio
    @pytest.mark.integration  # Skip by default
    async def test_complete_learning_workflow(self):
        """Test complete learning workflow with real services (if configured)."""
        # This test would only run if real API keys are available
        # and integration tests are enabled
        
        deps = create_study_buddy_dependencies(
            session_id="integration_test",
            user_id="integration_user"
        )
        
        if not deps.mem0_client.enabled or not deps.n8n_client.enabled:
            pytest.skip("External services not configured for integration test")
        
        # Test workflow: generate study plan -> save progress -> check progress
        study_plan = await deps.n8n_client.generate_study_plan(
            "integration_user",
            "Integration Test Topic"
        )
        
        if study_plan:
            # Save progress
            progress = UserProgress(
                user_id="integration_user",
                learning_topic="Integration Test Topic",
                completion_percentage=25.0
            )
            
            saved = await deps.mem0_client.update_user_progress(progress)
            assert saved is True
            
            # Retrieve progress
            retrieved_progress = await deps.mem0_client.get_user_progress("integration_user")
            # Note: Due to mem0 processing time, this might not immediately return the saved progress