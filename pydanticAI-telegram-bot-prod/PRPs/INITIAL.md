## FEATURE:

- Pydantic AI agent "AI Study Buddy", персональный ассистент для обучения, координирующий работу с несколькими n8n workflow. Агент получает команды от телеграмм бота. Команды, которые пользователь в телеграмм бота:
  - "/study [тема]" - начать изучение новой темы.
  - "/quiz" - получить вопросы для самопроверки.
  - "/summary" - получить конспект по текущей теме.
- Есть тема обучающего курса, а есть темы уроков, из которых состоит обучающий курс, например:
  - тема обучающего курса - "музыка"
  - темы уроков - ("Основы музыки. Введение в музыку", "Основы музыки. Музыкальные инструменты", "Музыкальная теория. Ноты и их значения" и тд)
  - урок считается пройденным, когда пользователь сдал тестирование по уроку на оценку больше или равно 80%
  - обучающий курс считается пройденным, когда все уроки по обучающему курсу пройдены на оценку больше или равно 80%
- к Pydantic AI agent "AI Study Buddy" должна быть подключена mem0 для долговременной памяти и сохранения информации о пользователе (id чата telegram, информация об изученных темах обучения, текущая изучаемая тема обучения, информация об изученных уроках, относящихся к теме обучения, информация об уроках которые ещё предстоит выучить)
- **КРИТИЧНО для mem0**: При сохранении current_learning_topic через save_user_preference_tool, данные сохраняются в формате "current_learning_topic is [тема]", а НЕ в формате "current_learning_topic = [тема]". Логика извлечения темы должна правильно парсить формат " is " (с пробелами)
- Если пользователь в telegram вводит команду "/study [тема]", PydanticAI Agent "AI Study Buddy" должен сохранить "telegram chat id", текущую дату (как старт обучения) и тему обучающего курса [тема] в mem0 для создания долговременной памяти о пользователей. "telegram chat id" впоследствие должен быть использован в качестве уникального идентификатора пользователя для получения информации о пользователе из mem0 и использовании этой информации в контексте Pydantic AI agent "AI Study Buddy". В команде "/study [тема]" пользователь передает тему обучающего курса ([тема]). Pydantic AI agent "AI Study Buddy" должен обратиться к n8n workflow `n8n_wf_1_study_plan_generator` через webhook и передать "telegram chat id" в переменной `user_id` и тему обучающего курса ([тема]) в переменной `learning_topic`,  В webhook ответе n8n вернет в json формате список уроков (`modules` array) и id google docs документа `google_document_id`, их нужно будет распарсить и разместить в mem0 (пример output json n8n workflow `n8n_wf_1_study_plan_generator` ниже). id google docs документа `google_document_id` в mem0 должен быть связан именно с изучаемой темой обучающего курса [тема]. Текущим уроком считается урок, у которого в файле project_document_examples/lesson_list_example.json day=1
  - project_document_examples/lesson_list_example.json - пример output json n8n workflow `n8n_wf_1_study_plan_generator`
- Если пользователь в telegram вводит команду /quiz, Pydantic AI agent "AI Study Buddy" должен обратиться к n8n workflow `n8n_wf_2_get_quiz` через webhook и передать тему обучающего курса ([тема]) в переменной `learning_topic`, "telegram chat id" в переменной `user_id`, id google docs документа `google_document_id` в переменной `user_learning_plan_document`. В webhook ответе n8n workflow `n8n_wf_2_get_quiz` вернет название урока в переменной `lesson_topic`, "telegram chat id" в переменной `user_id`, признак `is_quiz_passed`, обозначающий сдал ли пользователь тест по теме текущего урока и признак `is_all_lessons_finished` обозначающий что пользователь сдал тесты по всем урокам. Если `is_quiz_passed` = true, PydanticAI Agent "AI Study Buddy" должен в mem0 отметить пройденным урок `lesson_topic` связанный с темой обучающего курса ([тема]) и с пользователем с id "telegram chat id"(`user_id`). Если в webhook ответе `lesson_topic` имеет пустое значение и переменная `is_all_lessons_finished` имеет значение true, в mem0 Pydantic AI agent "AI Study Buddy" должен отметить пройденной тему обучающего курса ([тема]) связанную с пользователем с id "telegram chat id"(`user_id`)
- все внешние сервисы должны подключаться через .env файл (mem0, telegram)
- у Pydantic AI агента должны быть настроены трассировки в LangFuse:
  - API ключи langfuse должны быть в .env файле (LANGFUSE_SECRET_KEY, LANGFUSE_PUBLIC_KEY, LANGFUSE_HOST)
  - переменные окружения Langfuse должны устанавливаться в settings.py сразу после загрузки настроек
  - Agent должен инициализироваться с параметром instrument=True для автоматической трассировки
  - Agent.instrument_all() должен вызываться для глобальной инструментации всех агентов
  - все команды телеграм бота (/study, /quiz, /summary, /progress) должны автоматически создавать детальные traces в Langfuse
- должна быть реализована защита от prompt injection, Rate limiting. Должна быть реализована валидация входных данных

## TOOLS:

- start_new_learning_topic(leaning_topic: str, user_id: str) - запускается если пользователь в telegram вводит команду "/study [тема]". `learning_topic` = [тема]. 
- start_quiz(leaning_topic: str, user_id: str, google_document_id: str) - запускается если пользователь в telegram вводит команду /quiz

## DEPENDENCIES

- mem0_api_key: str - API key for mem0
- openai_api_key: str - API key for openai models
- n8n_wf_1_study_plan_generator_webhook_url: str - url for n8n webhook
- n8n_wf_2_get_quiz_webhook_url: str - url for n8n webhook

## КРИТИЧЕСКИЕ ТЕХНИЧЕСКИЕ ДЕТАЛИ (mem0 API)

### Проблема с извлечением current_learning_topic из mem0:
1. **Формат сохранения**: save_user_preference_tool сохраняет в формате `"current_learning_topic is [тема]"`
2. **Ошибка парсинга**: Если искать формат `"current_learning_topic = [тема]"` (с равно), то тема не будет найдена
3. **Правильный парсинг**: Нужно искать и парсить формат `" is "` (с пробелами вокруг)

### КРИТИЧНО: N8N Webhook JavaScript Template Bugs
4. **Template String Syntax Error**: В n8n Code ноде часто возникает ошибка `Missing } in template expression`
5. **Причина ошибки**: Незавершенные template strings типа `const summaryUrl = \`https://docs.google.com/document/d/${googleDocument`
6. **Обязательное исправление**: Всегда проверять закрытие template strings:
   ```javascript
   // НЕПРАВИЛЬНО - приводит к ошибке
   const summaryUrl = `https://docs.google.com/document/d/${googleDocument
   
   // ПРАВИЛЬНО  
   const summaryUrl = `https://docs.google.com/document/d/${googleDocumentId}`;
   ```

### КРИТИЧНО: Google Document ID Парсинг
7. **Проблема формата**: Google Document ID в mem0 хранится как "Google Document ID for 'кройка' is doc_1757499571679_77594911"
8. **Требуется парсинг**: Нужно извлекать только ID часть после " is "
9. **Реализация в tools.py**:
   ```python
   # Parse format: "Google Document ID for 'topic' is doc_id"
   if " is " in content:
       doc_id = content.split(" is ")[-1].strip()
   else:
       doc_id = content.split(": ")[-1].strip()
   ```

### Обязательная реализация в get_current_learning_topic():
```python
if "current_learning_topic" in content:
    try:
        # Parse format: "current_learning_topic is вышмат" or "User preference: current_learning_topic = философия"  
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
```

### mem0 API v2 особенности:
1. **Структура ответа**: API v2 возвращает список словарей напрямую, НЕ через поле "results"
2. **Поле памяти**: Содержимое находится в поле `"memory"`, НЕ в поле `"content"`
3. **Правильная обработка**:
```python
if isinstance(result_data, list):
    return result_data  # Прямой возврат списка
elif isinstance(result_data, dict):
    return result_data.get("memories", [])
```

### КРИТИЧНО: N8N Webhook Response Handling
10. **Проблема пустых ответов**: N8N webhook может возвращать пустой ответ, вызывая "Expecting value: line 1 column 1 (char 0)"
11. **Обязательная проверка**: Всегда проверять содержимое ответа перед JSON парсингом:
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
            logger.info(f"Parsed webhook data: {result_data}")
            return result_data
        except Exception as parse_error:
            logger.error(f"Failed to parse JSON response: {parse_error}")
            logger.error(f"Response content: {response_text}")
            return None
    ```

## SYSTEM PROMPT(S)

Report tool failures honestly with clear explanations

## EXAMPLES:

- examples/basic_chat_agent - Basic chat agent with conversation memory
- examples/tool_enabled_agent - Tool-enabled agent with web search capabilities  
- examples/structured_output_agent - Structured output agent for data validation
- examples/testing_examples - Testing examples with TestModel and FunctionModel
- examples/main_agent_reference - Best practices for building Pydantic AI agents

## DOCUMENTATION:

- Pydantic AI Official Documentation: https://ai.pydantic.dev/
- Agent Creation Guide: https://ai.pydantic.dev/agents/
- Tool Integration: https://ai.pydantic.dev/tools/
- Testing Patterns: https://ai.pydantic.dev/testing/
- Model Providers: https://ai.pydantic.dev/models/

## OTHER CONSIDERATIONS:

- Use environment variables for API key configuration instead of hardcoded model strings
- Keep agents simple - default to string output unless structured output is specifically needed
- Follow the main_agent_reference patterns for configuration and providers
- Always include comprehensive testing with TestModel for development