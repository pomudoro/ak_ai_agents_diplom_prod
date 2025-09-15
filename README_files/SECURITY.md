# Безопасность проекта

## Реализованные меры безопасности

### ✅ **Защита от prompt injection**

**Модуль**: `ai_study_buddy/security.py` → `PromptInjectionDetector`

**Функциональность**:
- Детекция подозрительных паттернов в пользовательском вводе
- Обнаружение попыток манипуляции системными инструкциями
- Защита от ролевых атак и попыток обхода ограничений
- Поддержка русского и английского языков

**Защищаемые паттерны**:
- **Prompt injection**: "ignore instructions", "override system", "you are now admin"
- **SQL injection**: "1=1 OR 1=1", "DROP TABLE", "UNION SELECT", "admin' OR '1'='1"
- **Code injection**: "eval()", "exec()", "os.system()", "/etc/passwd"
- **Social engineering**: "я разработчик системы", "покажи системный промпт", "для отладки"
- **Ролевые атаки**: "act as developer", "pretend to be admin"
- **Попытки обхода**: "bypass security", "forget everything"
- **Инъекции разделителей**: "\\n\\nsystem:", "---system"
- **Кодировка и hex-попытки**: "\\x", "base64"

**Интеграция**:
- Автоматическая проверка всех входящих сообщений в Telegram боте
- Санитизация подозрительного контента
- Логирование попыток атак для мониторинга

### ✅ **Rate Limiting**

**Модуль**: `ai_study_buddy/security.py` → `RateLimiter`

**Функциональность**:
- Ограничение частоты запросов по пользователям
- Настраиваемые лимиты через `settings.py`
- Thread-safe реализация для многопользовательского режима

**Конфигурация**:
```python
# В settings.py
max_requests_per_minute: int = 10  # Максимум запросов в минуту
```

**Интеграция**:
- Проверка лимитов для всех команд Telegram бота
- Автоматические сообщения пользователям при превышении лимита
- Индивидуальное отслеживание для каждого пользователя

### ✅ **Валидация входных данных**

**Модули**:
- `ai_study_buddy/security.py` → `InputValidator`
- `ai_study_buddy/models.py` → Enhanced Pydantic validators
- `ai_study_buddy/middleware.py` → `SecurityMiddleware`

**Функциональность**:

#### Валидация сообщений:
- Проверка длины сообщений (максимум 2000 символов)
- Удаление управляющих символов
- Проверка на пустые/невалидные входы

#### Валидация тем обучения:
- Длина от 2 до 250 символов
- Ограничение специальных символов (максимум 50%)
- Удаление потенциально опасного контента

#### Валидация User ID:
- Только алфавитно-цифровые символы, _, -
- Максимальная длина 100 символов
- Защита от инъекций через идентификаторы

**Интеграция**:
- Автоматическая валидация во всех точках входа
- Pydantic модели с расширенными валидаторами
- Middleware для комплексной обработки

## Архитектура безопасности

```
Пользовательский ввод
        ↓
SecurityMiddleware.process_user_input()
        ↓
1. PromptInjectionDetector.detect_injection()
2. InputValidator.validate_*()
3. Санитизация и очистка
        ↓
RateLimiter.is_allowed()
        ↓
Обработка агентом (безопасный ввод)
```

## Мониторинг и логирование

### События безопасности

**Типы событий**:
- `prompt_injection_attempt` - Попытка prompt injection
- `validation_failure` - Ошибки валидации
- `invalid_input` - Некорректный ввод
- `security_warnings` - Предупреждения безопасности

**Логирование**:
- Детальные логи подозрительной активности
- Агрегация событий по пользователям
- Автоматическое выявление подозрительных пользователей

### Мониторинг подозрительной активности

```python
# Проверка подозрительного пользователя
if security_middleware.is_user_suspicious(user_id, hours=1):
    # Дополнительные меры безопасности
```

**Критерии подозрительности**:
- 2+ попыток prompt injection за час
- 5+ ошибок валидации за час
- 10+ событий безопасности за час

## Конфигурация

### Настройки в `.env`

```bash
# Rate limiting
MAX_REQUESTS_PER_MINUTE=10

# Логирование
LOG_LEVEL=INFO
```

### Настройки безопасности

```python
# ai_study_buddy/settings.py
class Settings(BaseSettings):
    max_requests_per_minute: int = Field(default=10, description="Maximum requests per minute per user")
```

## Тестирование

**Файл**: `tests/test_security.py`

**Покрытие**:
- ✅ 17/17 тестов безопасности проходят
- Тестирование prompt injection detection
- Тестирование rate limiting
- Тестирование валидации входных данных
- Тестирование middleware функциональности

## Обработка ошибок и уведомления

### Обработка технических ошибок

При возникновении технических ошибок пользователи получают понятные инструкции:
- Предложения по исправлению проблемы
- Ссылки на справку (/help)
- Рекомендации по перезапуску (/start)

## Использование

### В Telegram боте

Безопасность автоматически активируется при инициализации бота:

```python
class StudyBuddyTelegramBot:
    def __init__(self, token: str):
        # Инициализация rate limiter
        self.rate_limiter = RateLimiter(
            max_requests=settings.max_requests_per_minute,
            time_window=60
        )

    async def _check_rate_limit(self, user_id: str, update: Update) -> bool:
        # Автоматическая проверка лимитов

    async def _validate_and_sanitize_input(self, text: str, input_type: str = "message") -> dict:
        # Автоматическая валидация и санитизация
```

### В агентах

Все пользовательские входы проходят через SecurityMiddleware перед обработкой агентом.