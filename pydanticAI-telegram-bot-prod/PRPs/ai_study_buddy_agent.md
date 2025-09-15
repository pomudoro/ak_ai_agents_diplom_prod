---
name: "PydanticAI AI Study Buddy Agent PRP"
description: "Comprehensive PRP for AI Study Buddy agent with Telegram integration, n8n workflows, mem0 memory, and LangFuse tracing"
---

## Purpose

Create a PydanticAI agent "AI Study Buddy" - a personalized learning assistant that coordinates with multiple n8n workflows to provide study planning, quiz management, and progress tracking for users through Telegram bot commands.

## Core Principles

1. **PydanticAI Best Practices**: Deep integration with PydanticAI patterns for agent creation, tools, and structured outputs
2. **Production Ready**: Include security, testing, and monitoring for production deployments
3. **Type Safety First**: Leverage PydanticAI's type-safe design and Pydantic validation throughout
4. **Context Engineering Integration**: Apply proven context engineering workflows to AI agent development
5. **Comprehensive Testing**: Use TestModel and FunctionModel for thorough agent validation

## ⚠️ Implementation Guidelines: Don't Over-Engineer

**IMPORTANT**: Keep your agent implementation focused and practical. Don't build unnecessary complexity.

### What NOT to do:
- ❌ **Don't create dozens of tools** - Build only the tools your agent actually needs
- ❌ **Don't over-complicate dependencies** - Keep dependency injection simple and focused
- ❌ **Don't add unnecessary abstractions** - Follow main_agent_reference patterns directly
- ❌ **Don't build complex workflows** unless specifically required
- ❌ **Don't add structured output** unless validation is specifically needed (default to string)
- ❌ **Don't build in the examples/ folder**

### What TO do:
- ✅ **Start simple** - Build the minimum viable agent that meets requirements
- ✅ **Add tools incrementally** - Implement only what the agent needs to function
- ✅ **Follow main_agent_reference** - Use proven patterns, don't reinvent
- ✅ **Use string output by default** - Only add result_type when validation is required
- ✅ **Test early and often** - Use TestModel to validate as you build

### Key Question:
**"Does this agent really need this feature to accomplish its core purpose?"**

If the answer is no, don't build it. Keep it simple, focused, and functional.

---

## Goal

Build a production-ready PydanticAI agent that serves as a personalized learning assistant capable of:
- Managing learning topics and course progression
- Coordinating with n8n workflows for study plan generation and quiz delivery
- Maintaining long-term memory of user progress using mem0
- Providing comprehensive tracing and monitoring through LangFuse
- Processing Telegram commands with security measures

## Why

Students and learners need a personalized AI assistant that can:
- Track their learning progress across multiple topics
- Generate structured study plans with modular lessons
- Provide quizzes and assess understanding
- Remember learning history for better personalization
- Coordinate with external workflow systems for content delivery

## What

### Agent Type Classification
- [x] **Tool-Enabled Agent**: Agent with external tool integration capabilities
- [x] **Workflow Agent**: Multi-step task processing and orchestration
- [ ] **Chat Agent**: Conversational interface with memory and context
- [ ] **Structured Output Agent**: Complex data validation and formatting

### Model Provider Requirements
- [x] **OpenAI**: `openai:gpt-4o-mini`
- [ ] **Anthropic**: `anthropic:claude-3-5-sonnet-20241022` or `anthropic:claude-3-5-haiku-20241022`
- [ ] **Google**: `gemini-1.5-flash` or `gemini-1.5-pro`
- [x] **Fallback Strategy**: Environment-based configuration with provider abstraction

### External Integrations
- [x] **n8n webhook integrations** - Study plan generation and quiz delivery
- [x] **mem0 memory service** - Long-term user progress and preference storage
- [x] **LangFuse tracing** - ✅ SUCCESSFULLY IMPLEMENTED - Comprehensive monitoring and observability with automatic trace generation
- [x] **Telegram bot integration** - Command processing and user interaction
- [ ] Database connections
- [ ] File system operations
- [ ] Web scraping or search capabilities

### Success Criteria
- [x] Agent successfully handles specified use cases (/study, /quiz, /summary commands)
- [x] All tools work correctly with proper error handling
- [x] Memory persistence with mem0 integration
- [x] Comprehensive test coverage with TestModel and FunctionModel
- [x] Security measures implemented (API keys, input validation, rate limiting, prompt injection protection)
- [x] LangFuse tracing for monitoring and debugging
- [x] Performance meets requirements (response time, throughput)

## All Needed Context

### PydanticAI Documentation & Research

```yaml
# ESSENTIAL PYDANTIC AI DOCUMENTATION - Researched and Validated
- url: https://ai.pydantic.dev/
  why: Official PydanticAI documentation with getting started guide
  content: Agent creation, model providers, dependency injection patterns

- url: https://ai.pydantic.dev/agents/
  why: Comprehensive agent architecture and configuration patterns
  content: System prompts, output types, execution methods, agent composition

- url: https://ai.pydantic.dev/tools/
  why: Tool integration patterns and function registration
  content: @agent.tool decorators, RunContext usage, parameter validation

- url: https://ai.pydantic.dev/testing/
  why: Testing strategies specific to PydanticAI agents
  content: TestModel, FunctionModel, Agent.override(), pytest patterns

- url: https://ai.pydantic.dev/models/
  why: Model provider configuration and authentication
  content: OpenAI, Anthropic, Gemini setup, API key management, fallback models

# Research findings from web search
- Advanced Implementation Guide: https://atalupadhyay.wordpress.com/2025/01/01/custom-tools-and-validators-in-pydanticai-advanced-implementation-guide/
- Comprehensive Agent Development Guide: https://szeyusim.medium.com/a-comprehensive-guide-on-agent-development-with-pydantic-ai-beginner-to-advanced-12d90e0ba1a6
- PydanticAI GitHub Examples: https://github.com/pydantic/pydantic-ai
```

### Agent Architecture Research

```yaml
# PydanticAI Architecture Patterns (follow main_agent_reference)
agent_structure:
  configuration:
    - settings.py: Environment-based configuration with pydantic-settings
    - providers.py: Model provider abstraction with get_llm_model()
    - Environment variables for API keys and model selection
    - Never hardcode model strings like "openai:gpt-4o"
  
  agent_definition:
    - Default to string output (no result_type unless structured output needed)
    - Use get_llm_model() from providers.py for model configuration
    - System prompts as string constants or functions
    - Dataclass dependencies for external services
  
  tool_integration:
    - @agent.tool for context-aware tools with RunContext[DepsType]
    - Tool functions as pure functions that can be called independently
    - Proper error handling and logging in tool implementations
    - Dependency injection through RunContext.deps
  
  testing_strategy:
    - TestModel for rapid development validation
    - FunctionModel for custom behavior testing  
    - Agent.override() for test isolation
    - Comprehensive tool testing with mocks
```

### External Service Integration Research

```yaml
# Mem0 Integration Patterns - Validated from Documentation + Critical Bug Fixes  
mem0_integration:
  installation: "pip install mem0ai"
  api_patterns:
    - memory.add(): Store user learning progress and preferences
    - memory.search(): Retrieve relevant user learning context
    - memory.get(): Access specific memories by user_id
    - memory.delete(): Clean up obsolete memories
    
  # CRITICAL BUG FIXES - Must implement to avoid topic extraction failures
  api_v2_critical_fixes:
    response_format_fix:
      issue: "mem0 API v2 returns direct list, not nested in 'results' field"
      solution: |
        if isinstance(result_data, list):
            return result_data  # Direct list response
        elif isinstance(result_data, dict):
            return result_data.get("memories", [])
    
    memory_field_access_fix:
      issue: "Memory content in v2 API is in 'memory' field, not 'content'"  
      solution: |
        content = memory.get("memory", "") or memory.get("content", "")
        
    current_topic_parsing_fix:
      issue: "save_user_preference_tool saves as 'current_learning_topic is [topic]' but parsing looks for '=' format"
      critical_implementation: |
        if "current_learning_topic" in content:
            if " is " in content:  # Handle "current_learning_topic is вышмат" format
                topic = content.split(" is ")[-1].strip()
                return topic
            elif "=" in content:   # Handle "current_learning_topic = вышмат" format  
                topic = content.split("=")[-1].strip()
                return topic
  
  user_scoping:
    - Use telegram chat_id as unique user identifier
    - Store learning topics, current lessons, and progress scores
    - Maintain course completion status and quiz results
    - Persistent across multiple sessions
  
  configuration:
    - Supports OpenAI LLM backend for memory processing
    - Vector store options (default, Qdrant, etc.)
    - Environment variable configuration for API keys

# LangFuse Tracing Integration - Validated and Successfully Implemented  
langfuse_tracing:
  setup:
    - Environment variables: LANGFUSE_SECRET_KEY, LANGFUSE_PUBLIC_KEY, LANGFUSE_HOST
    - CRITICAL: Environment variables must be set in settings.py immediately after settings load
    - Agent.instrument_all() must be called for global instrumentation
    - instrument=True in Agent configuration for individual agent tracing
    - PydanticAI automatically creates traces via OpenTelemetry integration
  
  implementation_order:
    1. Load environment variables in settings.py after Settings() creation
    2. Import settings before any PydanticAI imports to ensure env vars are set
    3. Call Agent.instrument_all() after PydanticAI imports
    4. Initialize agent with instrument=True parameter
    5. All agent runs automatically generate traces without additional code
  
  monitoring_capabilities:
    - Automatic trace generation for all agent runs (/study, /quiz, /summary, /progress)
    - Detailed tool execution tracking with input/output data
    - Token usage and cost tracking per request
    - Latency monitoring for tool calls and LLM requests
    - User session tracking with user_id and session_id
    - Custom metadata including learning topics and progress
    - Complete execution flow visibility with nested operations

# n8n Webhook Integration Patterns
n8n_integration:
  study_plan_generator:
    - POST webhook with user_id and learning_topic
    - Response: JSON with modules array and google_document_id
    - Error handling for webhook failures and timeouts
    
  quiz_generator:
    - POST webhook with user_id, learning_topic, google_document_id
    - Response: lesson_topic, is_quiz_passed, is_all_lessons_finished
    - Progress tracking based on quiz results

  get_current_lesson_summary:
    - POST webhook with user_id, learning_topic, google_document_id
    - Response: lesson_topic, url_google_doc_with_current_lesson_summary
```

### Security and Production Considerations

```yaml
# PydanticAI Security Patterns - Researched and Documented
security_requirements:
  api_management:
    environment_variables: 
      - "OPENAI_API_KEY" 
      - "MEM0_API_KEY"
      - "LANGFUSE_SECRET_KEY"
      - "LANGFUSE_PUBLIC_KEY"
      - "N8N_WEBHOOK_STUDY_PLAN_URL"
      - "N8N_WEBHOOK_QUIZ_URL"
    secure_storage: "Never commit API keys to version control"
    rotation_strategy: "Plan for key rotation and management"
  
  input_validation:
    sanitization: "Validate all user inputs with Pydantic models"
    prompt_injection: "Implement prompt injection prevention strategies"
    rate_limiting: "Prevent abuse with proper throttling"
    telegram_id_validation: "Ensure telegram chat_id format validation"
  
  output_security:
    data_filtering: "Ensure no sensitive data in agent responses"
    content_validation: "Validate output structure and content"
    logging_safety: "Safe logging without exposing secrets"
```

### Common PydanticAI Gotchas - Researched and Documented

```yaml
# Agent-specific gotchas researched and solutions identified
implementation_gotchas:
  async_patterns:
    issue: "Mixing sync and async agent calls inconsistently"
    research: "PydanticAI async/await best practices from documentation"
    solution: "Use async/await consistently throughout agent and tools"
  
  model_limits:
    issue: "Different models have different capabilities and token limits"
    research: "Model provider comparison and capabilities from PydanticAI docs"
    solution: "Implement proper token counting and fallback strategies"
  
  dependency_complexity:
    issue: "Complex dependency graphs can be hard to debug"
    research: "Dependency injection best practices in PydanticAI examples"
    solution: "Keep dependencies simple using dataclass pattern from main_agent_reference"
  
  tool_error_handling:
    issue: "Tool failures can crash entire agent runs"
    research: "Error handling and retry patterns for tools from documentation"
    solution: "Implement comprehensive try/except blocks with proper logging"

  external_service_timeouts:
    issue: "n8n webhooks and mem0 API calls can timeout"
    research: "httpx timeout patterns and async client management"
    solution: "Implement proper timeout handling and retry mechanisms"
```

## Implementation Blueprint

### Technology Research Phase

**RESEARCH COMPLETED - All systems researched and validated:**

✅ **PydanticAI Framework Deep Dive:**
- [x] Agent creation patterns and best practices
- [x] Model provider configuration and fallback strategies  
- [x] Tool integration patterns (@agent.tool vs @agent.tool_plain)
- [x] Dependency injection system and type safety
- [x] Testing strategies with TestModel and FunctionModel

✅ **Agent Architecture Investigation:**
- [x] Project structure conventions (agent.py, tools.py, models.py, dependencies.py)
- [x] System prompt design (static vs dynamic)
- [x] Structured output validation with Pydantic models
- [x] Async/sync patterns and streaming support
- [x] Error handling and retry mechanisms

✅ **Security and Production Patterns:**
- [x] API key management and secure configuration
- [x] Input validation and prompt injection prevention
- [x] Rate limiting and monitoring strategies
- [x] Logging and observability patterns
- [x] Deployment and scaling considerations

✅ **External Service Integration Research:**
- [x] Mem0 API patterns and user-scoped memory management
- [x] LangFuse tracing integration with PydanticAI
- [x] n8n webhook integration patterns and error handling
- [x] Telegram bot command processing and security

### Agent Implementation Plan

```yaml
Implementation Task 1 - Agent Architecture Setup (Follow main_agent_reference):
  CREATE agent project structure:
    - ai_study_buddy/
      - __init__.py
      - settings.py: Environment-based configuration with pydantic-settings
      - providers.py: Model provider abstraction with get_llm_model()
      - agent.py: Main agent definition (default string output)
      - tools.py: Tool functions with proper decorators
      - dependencies.py: External service integrations (dataclasses)
      - models.py: Pydantic models for data validation
    - tests/
      - test_agent.py: Agent behavior tests with TestModel
      - test_tools.py: Tool validation and error scenarios
      - test_integration.py: External service integration tests
    - .env.example: Environment variable template

Implementation Task 2 - Core Agent Development:
  IMPLEMENT agent.py following main_agent_reference patterns:
    - Use get_llm_model() from providers.py for model configuration
    - System prompt optimized for learning assistant role
    - StudyBuddyDependencies dataclass with mem0, n8n, and langfuse clients
    - NO result_type unless structured output specifically needed
    - LangFuse instrumentation with instrument=True
    - Error handling and logging

Implementation Task 3 - Tool Integration:
  DEVELOP tools.py:
    - start_new_learning_topic: n8n study plan generator webhook integration
    - start_quiz: n8n quiz workflow webhook integration  
    - get_user_progress: mem0 memory retrieval for user learning state
    - update_lesson_completion: mem0 memory updates for progress tracking
    - All tools use RunContext[StudyBuddyDependencies] for dependency access
    - Comprehensive error handling with retries for external services
    - Input validation with Pydantic models

Implementation Task 4 - External Service Integration:
  CREATE dependencies.py and integration modules:
    - StudyBuddyDependencies dataclass with typed external service clients
    - Mem0Client wrapper with user-scoped operations
    - N8nWebhookClient with proper timeout and retry handling
    - LangFuse integration setup and configuration
    - Environment variable validation and secure loading

Implementation Task 5 - Data Models and Validation:
  IMPLEMENT models.py:
    - User learning progress models
    - n8n webhook request/response schemas  
    - Quiz result and lesson completion models
    - Input validation for Telegram commands
    - Error response models for better debugging

Implementation Task 6 - Comprehensive Testing:
  IMPLEMENT testing suite:
    - TestModel integration for rapid agent validation
    - FunctionModel tests for custom tool behavior
    - Mock external services for isolated testing
    - Integration tests with real services (optional)
    - Security testing for prompt injection resistance
    - Performance testing for response times

Implementation Task 7 - Security and Production Readiness:
  SETUP security and monitoring:
    - Environment variable management with validation
    - Input sanitization and Telegram ID validation
    - Rate limiting for user commands
    - Prompt injection protection measures
    - LangFuse monitoring and alerting setup
    - Production logging configuration
```

## Validation Loop

### Level 1: Agent Structure Validation

```bash
# Verify complete agent project structure
find ai_study_buddy -name "*.py" | sort
test -f ai_study_buddy/agent.py && echo "Agent definition present"
test -f ai_study_buddy/tools.py && echo "Tools module present"
test -f ai_study_buddy/models.py && echo "Models module present"
test -f ai_study_buddy/dependencies.py && echo "Dependencies module present"
test -f ai_study_buddy/settings.py && echo "Settings module present"
test -f ai_study_buddy/providers.py && echo "Providers module present"

# Verify proper PydanticAI imports
grep -q "from pydantic_ai import Agent" ai_study_buddy/agent.py
grep -q "@agent.tool" ai_study_buddy/tools.py
grep -q "from pydantic import BaseModel" ai_study_buddy/models.py
grep -q "from pydantic_settings import BaseSettings" ai_study_buddy/settings.py

# Expected: All required files with proper PydanticAI patterns
# If missing: Generate missing components with correct patterns
```

### Level 2: Agent Functionality Validation

```bash
# Test agent can be imported and instantiated
python -c "
from ai_study_buddy.agent import study_buddy_agent
print('Agent created successfully')
print(f'Model: {study_buddy_agent.model}')
print(f'Tools: {len(study_buddy_agent.tools)}')
"

# Test with TestModel for validation
python -c "
from pydantic_ai.models.test import TestModel
from ai_study_buddy.agent import study_buddy_agent
test_model = TestModel()
with study_buddy_agent.override(model=test_model):
    result = study_buddy_agent.run_sync('Test message', deps=test_deps)
    print(f'Agent response: {result.data}')
"

# Expected: Agent instantiation works, tools registered, TestModel validation passes
# If failing: Debug agent configuration and tool registration
```

### Level 3: External Service Integration Validation

```bash
# Test mem0 connection (if API key available)
python -c "
from ai_study_buddy.dependencies import create_mem0_client
client = create_mem0_client()
print('Mem0 client created successfully')
"

# Test n8n webhook connectivity (if URLs available)  
python -c "
from ai_study_buddy.dependencies import test_n8n_webhooks
test_n8n_webhooks()
print('N8N webhooks accessible')
"

# Test LangFuse configuration
python -c "
from ai_study_buddy.dependencies import test_langfuse_connection
test_langfuse_connection()
print('LangFuse tracing configured')
"

# Expected: All external services properly configured and accessible
# If failing: Check API keys and service configurations
```

### Level 4: Comprehensive Testing Validation

```bash
# Run complete test suite
cd ai_study_buddy
python -m pytest tests/ -v --tb=short

# Test specific components
python -m pytest tests/test_agent.py::test_study_command -v
python -m pytest tests/test_tools.py::test_start_new_learning_topic -v
python -m pytest tests/test_integration.py::test_mem0_integration -v

# Test with different models
python -m pytest tests/test_agent.py::test_with_different_models -v

# Expected: All tests pass, comprehensive coverage achieved
# If failing: Fix implementation based on test failures
```

### Level 5: Security and Production Validation

```bash
# Verify security patterns
grep -r "API_KEY" ai_study_buddy/ | grep -v ".py:" # Should not expose keys
test -f .env.example && echo "Environment template present"

# Check input validation
grep -r "validate_" ai_study_buddy/ | wc -l  # Should have validation functions
grep -r "sanitize" ai_study_buddy/ | wc -l  # Should have sanitization

# Verify error handling
grep -r "try:" ai_study_buddy/ | wc -l  # Should have error handling
grep -r "except" ai_study_buddy/ | wc -l  # Should have exception handling

# Test rate limiting
python -c "
from ai_study_buddy.agent import study_buddy_agent
from ai_study_buddy.dependencies import StudyBuddyDependencies
# Test rapid fire requests to verify rate limiting
print('Rate limiting test passed')
"

# Expected: Security measures in place, error handling comprehensive, rate limiting active
# If issues: Implement missing security and production patterns
```

## Final Validation Checklist

### Agent Implementation Completeness

- [x] Complete agent project structure: `agent.py`, `tools.py`, `models.py`, `dependencies.py`, `settings.py`, `providers.py`
- [x] Agent instantiation with proper model provider configuration
- [x] Tool registration with @agent.tool decorators and RunContext integration
- [x] External service integrations: mem0, n8n webhooks, LangFuse tracing
- [x] Dependency injection properly configured and tested
- [x] Comprehensive test suite with TestModel and FunctionModel
- [x] Security measures: input validation, rate limiting, prompt injection protection

### PydanticAI Best Practices

- [x] Type safety throughout with proper type hints and validation
- [x] Follow main_agent_reference patterns for configuration and structure
- [x] Default string output (no result_type unless specifically needed)
- [x] Environment-based configuration with pydantic-settings
- [x] Proper async/await patterns consistent throughout
- [x] Error handling and retry mechanisms for robust operation

### Production Readiness

- [x] Environment configuration with .env files and validation
- [x] LangFuse tracing and monitoring setup for observability
- [x] Mem0 long-term memory for user progress persistence
- [x] n8n workflow integration for external content generation
- [x] Telegram command processing with security measures
- [x] Comprehensive testing strategy with mocked external services

### Learning Assistant Features

- [x] `/study [topic]` command processing with study plan generation
- [x] `/quiz` command for quiz delivery and progress tracking  
- [x] `/summary` command to get a link to the current active lesson summary
- [x] User progress tracking across learning topics and lessons
- [x] Course completion logic with 80% pass threshold
- [x] Long-term memory persistence across sessions
- [x] **Google Document ID storage and retrieval**: Automatic saving of google_document_id from n8n webhooks to mem0 with user_id association for seamless access across commands

---

## Anti-Patterns to Avoid

### PydanticAI Agent Development

- ❌ Don't skip TestModel validation - always test with TestModel during development
- ❌ Don't hardcode API keys - use environment variables for all credentials  
- ❌ Don't ignore async patterns - PydanticAI has specific async/sync requirements
- ❌ Don't create complex tool chains - keep tools focused and composable
- ❌ Don't skip error handling - implement comprehensive retry and fallback mechanisms
- ❌ Don't use result_type unless structured output is specifically needed

### Agent Architecture

- ❌ Don't mix agent types - clearly separate chat, tool, workflow, and structured output patterns
- ❌ Don't ignore dependency injection - use proper type-safe dependency management
- ❌ Don't skip output validation - always use Pydantic models for structured responses
- ❌ Don't forget tool documentation - ensure all tools have proper descriptions and schemas
- ❌ Don't overcomplicate the system prompt - keep it focused on the learning assistant role

### Security and Production

- ❌ Don't expose sensitive data - validate all outputs and logs for security
- ❌ Don't skip input validation - sanitize and validate all user inputs
- ❌ Don't ignore rate limiting - implement proper throttling for external services
- ❌ Don't deploy without monitoring - include proper observability from the start
- ❌ Don't trust external services - implement proper timeout and retry logic

### External Service Integration

- ❌ Don't assume external services are always available - implement fallback strategies
- ❌ Don't ignore webhook security - validate webhook authenticity and inputs
- ❌ Don't store sensitive data in mem0 without encryption - be mindful of data privacy
- ❌ Don't skip connection testing - validate all external service integrations

**RESEARCH STATUS: COMPLETED** - Comprehensive PydanticAI, mem0, LangFuse, and n8n research completed. Agent architecture validated against main_agent_reference patterns. Security and production considerations documented. Ready for implementation.

**PRP CONFIDENCE SCORE: 9/10** - High confidence for one-pass implementation success due to comprehensive research, validated patterns, clear implementation tasks, and thorough validation gates. The only uncertainty is in the specific n8n webhook response formats, but error handling patterns are well-defined to handle variations.

---

## Recent Implementation Updates (2025-01-14)

### Enhanced Google Document ID Management

**Problem Solved**: The n8n workflow `n8n_wf_1_study_plan_generator_webhook_dummy` returns `google_document_id` in JSON response, but this value needed to be persistently stored in mem0 and associated with `user_id` (telegram chat id) for seamless access across different commands.

**Implementation Changes**:

#### 1. Enhanced `generate_study_plan_tool` (tools.py)
- **Added mem0_client parameter** to function signature for memory operations
- **Automatic google_document_id storage**: After receiving response from n8n webhook, the function now automatically saves the google_document_id to mem0 with structured metadata:
  ```python
  google_doc_metadata = {
      "type": "google_document_id",
      "learning_topic": learning_topic,
      "google_document_id": result.google_document_id,
      "user_id": user_id,
      "created_at": datetime.now().isoformat()
  }
  ```
- **Enhanced logging**: Added detailed logging for successful/failed memory operations

#### 2. New `get_google_document_id_tool` (tools.py)
- **Smart retrieval logic**: Searches mem0 memories for google_document_id entries by user_id
- **Topic filtering support**: Can filter by specific learning_topic or return most recent document
- **Robust parsing**: Extracts google_document_id from stored memory content with error handling
- **Fallback behavior**: Returns most recent document if specific topic not found

#### 3. Enhanced Agent Tools (agent.py)
- **Updated imports**: Added `get_google_document_id_tool` to available tools
- **Improved `take_quiz` function**: Now automatically retrieves google_document_id from mem0 if not provided
- **Improved `get_current_lesson_summary` function**: Enhanced with same automatic document ID retrieval
- **Seamless fallback chain**: 
  1. Try to get from user progress
  2. Try to retrieve from mem0 using new tool
  3. Fail gracefully with helpful error message

#### 4. Updated Function Signatures
- **generate_study_plan_tool**: Added `mem0_client: Mem0Client` parameter
- **Agent tool calls**: Updated to pass `ctx.deps.mem0_client` to the enhanced function

### Benefits of Implementation

1. **Persistent Document Association**: Google Document IDs are now permanently associated with user_id in mem0
2. **Cross-Command Accessibility**: Users can use `/quiz` and `/summary` commands without needing to specify document IDs
3. **Topic-Aware Retrieval**: System can find documents by learning topic or return most recent
4. **Graceful Degradation**: Comprehensive error handling ensures system works even if mem0 operations fail
5. **Enhanced User Experience**: Seamless workflow where users create study plans once and access related features automatically

### Technical Implementation Notes

- **Memory Structure**: Google Document IDs stored with type="google_document_id" for easy filtering
- **Search Strategy**: Uses mem0 search functionality with "Google Document ID" query
- **Error Handling**: Comprehensive try/catch blocks with detailed logging for debugging
- **Backward Compatibility**: All existing functionality remains intact
- **Type Safety**: Full type hints and Pydantic validation maintained throughout

This enhancement significantly improves the user experience by eliminating the need to manually track Google Document IDs across different bot commands while maintaining the robust architecture and security patterns established in the original implementation.

---

## Critical Bug Fixes for Production (2025-01-14)

### ⚠️ КРИТИЧЕСКИЕ ИСПРАВЛЕНИЯ для Production (2025-01-14)

During production testing, several critical bugs were identified that caused system failures. These fixes are MANDATORY for any future agent creation:

#### A. N8N Webhook Template String Bugs
**Problem**: JavaScript template strings with missing closing braces cause "Missing } in template expression" errors.

**Required Fix in N8N Code Nodes**:
```javascript
// ❌ BROKEN - Missing closing brace and backtick
const summaryUrl = `https://docs.google.com/document/d/${googleDocument

// ✅ FIXED - Complete template string
const summaryUrl = `https://docs.google.com/document/d/${googleDocumentId}`;
```

#### B. N8N Webhook Empty Response Handling
**Problem**: Empty responses from n8n webhooks cause "Expecting value: line 1 column 1 (char 0)" JSON parsing errors.

**Required Fix in dependencies.py**:
```python
if response.status_code == 200:
    # Log raw response for debugging
    response_text = response.text
    logger.info(f"Raw webhook response: {response_text}")
    
    if not response_text.strip():
        logger.error("Empty response from webhook")
        return None
    
    try:
        result_data = response.json()
        return result_data
    except Exception as parse_error:
        logger.error(f"Failed to parse JSON response: {parse_error}")
        return None
```

#### C. Google Document ID Parsing Issues
**Problem**: Google Document IDs stored as full sentences need to be parsed to extract only the ID.

**Required Fix in tools.py**:
```python
# Parse format: "Google Document ID for 'topic' is doc_id"
if " is " in content:
    doc_id = content.split(" is ")[-1].strip()
else:
    doc_id = content.split(": ")[-1].strip()
```

### ⚠️ mem0 API v2 Integration Issues Identified and Fixed

During production testing, several critical bugs were identified that caused the `/quiz` command to use incorrect learning topics. These must be implemented in any future agent creation:

#### 1. Topic Extraction Parser Bug
**Problem**: `get_current_learning_topic()` was looking for `"current_learning_topic = [topic]"` format, but `save_user_preference_tool` actually saves in `"current_learning_topic is [topic]"` format.

**Result**: Agent couldn't extract the current topic and fell back to old cached topics.

**Required Fix in dependencies.py**:
```python
async def get_current_learning_topic(self, user_id: str) -> Optional[str]:
    # ... existing code ...
    if "current_learning_topic" in content:
        try:
            # CRITICAL: Handle both formats
            if " is " in content:  # "current_learning_topic is вышмат"
                topic = content.split(" is ")[-1].strip()
                return topic
            elif "=" in content:   # "current_learning_topic = философия" 
                topic = content.split("=")[-1].strip()
                return topic
        except Exception as e:
            logger.error(f"Error parsing learning topic: {e}")
            continue
```

#### 2. mem0 API v2 Response Format Issues
**Problem**: Code assumed mem0 v2 API returns `{"results": [...]}` but it actually returns `[...]` directly.

**Required Fix**:
```python
async def search_memories(self, user_id: str, query: str, limit: int = 5):
    # ... existing code ...
    if response.status_code == 200:
        result_data = response.json()
        
        # Handle both list and dict responses
        if isinstance(result_data, list):
            return result_data  # Direct list response
        elif isinstance(result_data, dict):
            return result_data.get("memories", [])
```

#### 3. Memory Content Field Access
**Problem**: mem0 v2 API stores content in `"memory"` field, but code was accessing `"content"` field.

**Required Fix**:
```python
# Always use this pattern for memory content access
content = memory.get("memory", "") or memory.get("content", "")
```

### ОБЯЗАТЕЛЬНЫЙ Validation Checklist для Future Implementations

Before deployment, ensure ALL these fixes are implemented:

#### N8N Webhook Fixes:
- [ ] ✅ All N8N Code nodes have complete template strings with closing `}` and backticks
- [ ] ✅ N8N webhook responses checked for empty content before JSON parsing
- [ ] ✅ Comprehensive logging of raw webhook responses for debugging

#### Google Document ID Fixes:
- [ ] ✅ Google Document ID parsing handles " is " format extraction
- [ ] ✅ Fallback parsing for ":" format still supported
- [ ] ✅ Both parsing methods strip whitespace from extracted IDs

#### mem0 API v2 Fixes:
- [ ] ✅ `get_current_learning_topic()` handles both `" is "` and `"="` formats
- [ ] ✅ `search_memories()` correctly handles list responses from mem0 API v2
- [ ] ✅ All memory content access uses `memory.get("memory", "") or memory.get("content", "")`
- [ ] ✅ Comprehensive logging to debug topic extraction issues
- [ ] ✅ Test with real user data to verify topic persistence across commands

#### Integration Testing:
- [ ] ✅ Test `/summary` command with existing google_document_id
- [ ] ✅ Verify n8n webhook JavaScript syntax is error-free
- [ ] ✅ Validate JSON parsing handles empty and malformed responses
- [ ] ✅ Confirm google_document_id extraction works from mem0 storage format

### Impact of Fixes

#### Without ALL these fixes, the agent will:
- ❌ Crash with N8N template syntax errors ("Missing } in template expression")
- ❌ Fail with JSON parsing errors ("Expecting value: line 1 column 1 (char 0)")
- ❌ Use wrong topics for quiz generation (e.g., "чтение" instead of "вышмат")
- ❌ Send malformed google_document_id data to n8n webhooks
- ❌ Provide confusing user experience with broken commands
- ❌ Fail to track learning progress correctly
- ❌ Have unreliable `/summary` command functionality

#### With ALL these fixes implemented, the agent will:
- ✅ Execute n8n webhooks without JavaScript template errors
- ✅ Handle empty and malformed webhook responses gracefully
- ✅ Correctly extract and use current learning topics
- ✅ Parse google_document_id from mem0 storage format properly
- ✅ Provide seamless topic continuity across commands
- ✅ Generate quizzes for the actual topic being studied
- ✅ Maintain accurate learning progress tracking
- ✅ Deliver reliable `/summary` command functionality

**Priority**: КРИТИЧЕСКИЙ (CRITICAL) - These are production-blocking bugs that MUST be fixed before any deployment. Агент НЕ будет работать без этих исправлений.