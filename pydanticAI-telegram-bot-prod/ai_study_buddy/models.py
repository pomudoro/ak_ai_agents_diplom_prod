"""
Pydantic models for AI Study Buddy data validation.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, validator
from enum import Enum
import re


class CommandType(str, Enum):
    """Telegram command types."""
    STUDY = "study"
    QUIZ = "quiz"
    SUMMARY = "summary"
    PROGRESS = "progress"


class TelegramCommand(BaseModel):
    """Telegram command input validation."""
    command: CommandType
    user_id: str = Field(..., description="Telegram chat ID as user identifier")
    topic: Optional[str] = Field(None, description="Learning topic for study command")
    
    @validator("user_id")
    def validate_user_id(cls, v):
        """Validate telegram user ID format with enhanced security."""
        if not v or not str(v).strip():
            raise ValueError("User ID cannot be empty")

        user_id = str(v).strip()

        # Enhanced validation
        if len(user_id) > 100:
            raise ValueError("User ID too long")

        # Allow only alphanumeric, underscore, hyphen for user IDs
        if not re.match(r'^[a-zA-Z0-9_-]+$', user_id):
            raise ValueError("User ID contains invalid characters")

        return user_id
    
    @validator("topic")
    def validate_topic(cls, v):
        """Validate learning topic with enhanced security."""
        if v is not None:
            v = v.strip()
            if not v:
                return None

            # Length validation
            if len(v) > 200:
                raise ValueError("Topic too long (maximum 200 characters)")

            if len(v) < 2:
                raise ValueError("Topic too short (minimum 2 characters)")

            # Check for excessive special characters
            special_chars = sum(1 for c in v if not c.isalnum() and not c.isspace())
            if special_chars > len(v) * 0.5:
                raise ValueError("Topic contains too many special characters")

            # Remove potential security risks
            v = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', v)

        return v


class StudyPlanModule(BaseModel):
    """Individual module in a study plan."""
    module_id: str = Field(..., description="Unique module identifier")
    title: str = Field(..., description="Module title")
    description: Optional[str] = Field(None, description="Module description")
    order: int = Field(..., description="Module order in the curriculum")


class StudyPlanResponse(BaseModel):
    """Response from n8n study plan generation webhook."""
    user_id: str = Field(..., description="User identifier")
    learning_topic: str = Field(..., description="Topic being studied")
    google_document_id: str = Field(..., description="Google Doc ID for the study plan")
    modules: List[StudyPlanModule] = Field(..., description="List of study modules")
    created_at: Optional[datetime] = Field(default_factory=datetime.now)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class QuizResult(BaseModel):
    """Quiz result from n8n quiz webhook."""
    user_id: str = Field(..., description="User identifier")
    learning_topic: str = Field(..., description="Topic being studied")
    google_document_id: str = Field(..., description="Google Doc ID")
    lesson_topic: str = Field(..., description="Current lesson topic")
    is_quiz_passed: bool = Field(..., description="Whether the user passed the quiz")
    is_all_lessons_finished: bool = Field(..., description="Whether all lessons are completed")
    score: Optional[float] = Field(None, description="Quiz score if provided")
    completion_time: Optional[datetime] = Field(default_factory=datetime.now)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class LessonSummary(BaseModel):
    """Lesson summary response from n8n webhook."""
    user_id: str = Field(..., description="User identifier")
    learning_topic: str = Field(..., description="Topic being studied")
    google_document_id: str = Field(..., description="Google Doc ID")
    lesson_topic: str = Field(..., description="Current lesson topic")
    url_google_doc_with_current_lesson_summary: str = Field(
        ..., description="URL to the lesson summary document"
    )
    retrieved_at: Optional[datetime] = Field(default_factory=datetime.now)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class UserProgress(BaseModel):
    """User learning progress stored in mem0."""
    user_id: str = Field(..., description="User identifier")
    learning_topic: str = Field(..., description="Topic being studied")
    current_module: Optional[str] = Field(None, description="Current module ID")
    completed_modules: List[str] = Field(default_factory=list, description="Completed module IDs")
    google_document_id: Optional[str] = Field(None, description="Associated Google Doc ID")
    total_modules: Optional[int] = Field(None, description="Total number of modules")
    completion_percentage: float = Field(default=0.0, description="Completion percentage")
    last_quiz_score: Optional[float] = Field(None, description="Last quiz score")
    is_course_completed: bool = Field(default=False, description="Course completion status")
    started_at: Optional[datetime] = Field(default_factory=datetime.now)
    updated_at: Optional[datetime] = Field(default_factory=datetime.now)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    def update_progress(self, completed_module: str, quiz_score: Optional[float] = None):
        """Update progress with a newly completed module."""
        if completed_module not in self.completed_modules:
            self.completed_modules.append(completed_module)
        
        if quiz_score is not None:
            self.last_quiz_score = quiz_score
        
        if self.total_modules:
            self.completion_percentage = len(self.completed_modules) / self.total_modules * 100
            self.is_course_completed = self.completion_percentage >= 80.0
        
        self.updated_at = datetime.now()


class WebhookRequest(BaseModel):
    """Generic webhook request model."""
    user_id: str = Field(..., description="User identifier")
    learning_topic: str = Field(..., description="Learning topic")
    google_document_id: Optional[str] = Field(None, description="Google Doc ID")
    additional_data: Optional[Dict[str, Any]] = Field(default_factory=dict)


class WebhookResponse(BaseModel):
    """Generic webhook response model."""
    success: bool = Field(..., description="Whether the request was successful")
    data: Optional[Dict[str, Any]] = Field(None, description="Response data")
    error: Optional[str] = Field(None, description="Error message if failed")
    timestamp: datetime = Field(default_factory=datetime.now)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class MemoryEntry(BaseModel):
    """Memory entry for mem0 storage."""
    user_id: str = Field(..., description="User identifier")
    content: str = Field(..., description="Memory content")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    category: str = Field(default="learning_progress", description="Memory category")
    created_at: Optional[datetime] = Field(default_factory=datetime.now)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AgentResponse(BaseModel):
    """Structured agent response model."""
    success: bool = Field(..., description="Whether the operation was successful")
    message: str = Field(..., description="Response message for the user")
    data: Optional[Dict[str, Any]] = Field(None, description="Additional response data")
    command_processed: Optional[CommandType] = Field(None, description="Command that was processed")
    next_actions: Optional[List[str]] = Field(None, description="Suggested next actions")
    
    def to_telegram_message(self) -> str:
        """Convert to a formatted message for Telegram."""
        message = self.message
        
        if self.next_actions:
            message += "\n\n📋 Next actions:\n"
            for action in self.next_actions:
                message += f"• {action}\n"
        
        return message