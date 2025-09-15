# 🤖 AI Study Buddy - Telegram Bot для обучения

Персонализированный помощник для обучения, построенный на PydanticAI с интеграцией Telegram бота и внешних сервисов для управления планами обучения, проведения викторин и отслеживания прогресса.

## 🚀 Quick Start (5 минут до запуска!)

### 1. Установка зависимостей
```bash
pip install -r requirements.txt
```

### 2. Настройка конфигурации
```bash
# Скопируйте файл конфигурации
cp .env.example .env

# Отредактируйте .env файл в любом текстовом редакторе
notepad .env  # Windows
nano .env     # Linux/Mac
```

### 3. Получение API ключей

#### 🔑 OpenAI API Key (ОБЯЗАТЕЛЬНО)
1. Перейдите на https://platform.openai.com/api-keys
2. Создайте новый API ключ
3. Вставьте в `.env`: `LLM_API_KEY=your_openai_key_here`

#### 🤖 Telegram Bot Token (ОБЯЗАТЕЛЬНО)
1. Найдите [@BotFather](https://t.me/BotFather) в Telegram
2. Отправьте команду `/newbot`
3. Следуйте инструкциям для создания бота
4. Скопируйте полученный токен
5. Вставьте в `.env`: `TELEGRAM_BOT_TOKEN=your_bot_token_here`

### 4. Запуск Telegram бота
```bash
python run_telegram_bot.py
```

**Готово! Ваш Telegram бот запущен! 🎉**

### 📱 Тестирование бота

После запуска найдите вашего бота в Telegram и протестируйте команды:

1. `/start` - Приветствие и список команд
2. `/study Python` - Создать план изучения Python
3. `/quiz` - Пройти тест по текущей теме  
4. `/progress` - Посмотреть прогресс
5. `/help` - Справка по командам

### 📊 Проверка Langfuse трассировки

После выполнения команд в Telegram:

1. Откройте ваш Langfuse dashboard: https://cloud.langfuse.com/
2. Перейдите в раздел "Tracing" 
3. Вы увидите traces с названием "study_buddy_agent_run"
4. Каждый trace содержит:
   - Входящую команду пользователя
   - Детали выполнения инструментов  
   - LLM запросы и ответы
   - Использование токенов и время выполнения
   - Метаданные с информацией о пользователе и сессии

**Все команды бота автоматически трассируются!** 🎯

## Возможности

### 🎓 Основные функции
- **Генерация планов обучения** - Создание персонализированных учебных планов для любых тем
- **Интерактивные викторины** - Проведение тестов с оценкой понимания материала  
- **Отслеживание прогресса** - Мониторинг прогресса обучения по модулям и темам
- **Резюме уроков** - Доступ к материалам текущего урока
- **Долгосрочная память** - Запоминание предпочтений пользователя и истории обучения
- **Автоматическое связывание документов** - Сохранение и извлечение Google Document ID с привязкой к пользователю

### 🔌 Внешние интеграции
- **Mem0** - Долгосрочная память, отслеживание прогресса и автоматическое сохранение Google Document ID с привязкой к user_id
- **n8n Webhooks** - Генерация планов обучения, викторины и резюме уроков  
- **LangFuse** ✅ - **Полностью интегрировано!** Автоматическая трассировка всех команд с детальным мониторингом выполнения агента, инструментов и LLM запросов
- **Telegram Bot** - Обработка команд пользователей с автоматическим созданием traces для каждой команды

## 📝 Структура проекта

```
├── ai_study_buddy/           # Основной пакет агента
│   ├── __init__.py          # Инициализация пакета
│   ├── agent.py            # PydanticAI агент с инструментами
│   ├── dependencies.py     # Интеграции внешних сервисов
│   ├── models.py          # Pydantic модели для валидации
│   ├── providers.py       # Абстракция провайдеров моделей
│   ├── settings.py        # Конфигурация на основе переменных окружения
│   └── tools.py           # Чистые функции инструментов
├── telegram_bot.py          # Telegram бот обработчик
├── run_telegram_bot.py      # Скрипт запуска бота
├── requirements.txt         # Python зависимости
├── .env.example            # Пример конфигурации
└── README.md               # Этот файл
```

## ⚙️ Дополнительные интеграции (Опционально)

Эти сервисы не обязательны, но значительно расширяют возможности:

### 🧠 Mem0 - Долговременная память
- Регистрация: https://app.mem0.ai/
- Добавьте в `.env`: `MEM0_API_KEY=your_mem0_key`
- **Возможности**: 
  - Запоминание прогресса и предпочтений пользователей
  - Автоматическое сохранение Google Document ID при создании планов обучения
  - Связывание документов с user_id (telegram chat id) для персонализированного доступа
  - Автоматический поиск документов по теме или возврат последнего созданного

### 📊 LangFuse - Мониторинг ✅ РАБОТАЕТ!
- Регистрация: https://cloud.langfuse.com/
- Добавьте в `.env`:
  ```
  LANGFUSE_SECRET_KEY=your_secret_key
  LANGFUSE_PUBLIC_KEY=your_public_key
  LANGFUSE_HOST=https://cloud.langfuse.com
  ```
- **Возможности**: 
  - ✅ Автоматическая трассировка всех команд (/study, /quiz, /summary, /progress)
  - 📊 Детальное отслеживание выполнения инструментов и LLM запросов
  - 💰 Трекинг использования токенов и стоимости
  - ⏱️ Мониторинг времени ответа
  - 👥 Отслеживание сессий пользователей
  - 📈 Аналитика производительности агента

### 🔄 n8n - Внешние workflow
- Настройте n8n instance
- Создайте webhooks для генерации планов и тестов
- Добавьте URL в `.env`:
  ```
  N8N_WEBHOOK_STUDY_PLAN_URL=https://your-n8n.com/webhook/study-plan
  N8N_WEBHOOK_QUIZ_URL=https://your-n8n.com/webhook/quiz
  N8N_WEBHOOK_SUMMARY_URL=https://your-n8n.com/webhook/summary
  ```

## 🤖 Команды Telegram бота

### Доступные команды:

- **`/start`** - Приветствие и список команд
- **`/study [тема]`** - Начать новую тему обучения с генерацией плана
- **`/quiz`** - Пройти викторину по текущей теме  
- **`/summary`** - Получить ссылку на резюме текущего урока
- **`/progress`** - Посмотреть прогресс обучения
- **`/help`** - Справка по командам

### Примеры команд в Telegram:

```
/study Python программирование
/study Machine Learning
/quiz
/summary
/progress
```

### Программное использование агента:

```python
import asyncio
from ai_study_buddy.agent import study_buddy_agent
from ai_study_buddy.dependencies import create_study_buddy_dependencies

async def main():
    deps = create_study_buddy_dependencies(
        session_id="session_123",
        user_id="user_456"
    )
    
    result = await study_buddy_agent.run(
        "/study Python программирование",
        deps=deps
    )
    
    print(result.data)

if __name__ == "__main__":
    asyncio.run(main())
```

## Тестирование

### Запуск быстрой валидации:

```bash
python simple_validation.py
```

### Запуск полного набора тестов:

```bash
pip install pytest pytest-asyncio
python -m pytest tests/ -v
```

### Структура тестов:
- `tests/test_agent.py` - Тестирование поведения агента с TestModel/FunctionModel
- `tests/test_tools.py` - Валидация функций инструментов
- `tests/test_integration.py` - Тесты интеграции с внешними сервисами

## 🚀 Продвинутое использование

### Запуск с виртуальной средой
```bash
# Создание виртуальной среды
python -m venv venv

# Активация (Windows)
venv\Scripts\activate
# Активация (Linux/Mac)
source venv/bin/activate

# Установка зависимостей
pip install -r requirements.txt

# Запуск
python run_telegram_bot.py
```

### Развертывание на сервере
```bash
# Установите pm2 или supervisor для автозапуска
npm install -g pm2

# Запуск бота как демон
pm2 start run_telegram_bot.py --interpreter python3 --name "study-buddy-bot"

# Просмотр логов
pm2 logs study-buddy-bot
```

## 🐛 Решение проблем

### Бот не запускается
1. Проверьте, что заполнены `LLM_API_KEY` и `TELEGRAM_BOT_TOKEN`
2. Убедитесь, что установлены все зависимости: `pip install -r requirements.txt`
3. Проверьте логи в `telegram_bot.log`

### Бот не отвечает
1. Убедитесь, что токен бота правильный
2. Проверьте, что бот запущен и активен в Telegram
3. Попробуйте команду `/start` для инициализации

### Ошибки OpenAI API
1. Проверьте баланс на аккаунте OpenAI
2. Убедитесь, что API ключ действителен
3. Проверьте лимиты запросов

## Архитектурные решения

### Следование паттернам PydanticAI:
- **Строгая типизация** с Pydantic моделями
- **Инъекция зависимостей** через RunContext
- **Декораторы инструментов** @agent.tool  
- **Конфигурация на основе окружения**
- **Строковый вывод по умолчанию** (без result_type)

### Безопасность:
- Валидация всех входных данных
- Безопасное хранение API ключей в переменных окружения
- Обработка ошибок с повторными попытками
- Защита от prompt injection

### Надёжность:
- Mock операции при недоступности сервисов
- Comprehensive error handling с логированием
- Retry механизмы для внешних API
- Таймауты для HTTP запросов

## Разработка

### Добавление новых инструментов:

1. Создайте чистую функцию в `tools.py`:
```python
async def your_tool_function(
    client: YourClient,
    param: str
) -> Dict[str, Any]:
    # Ваша логика
    return {"success": True, "result": result}
```

2. Добавьте инструмент в `agent.py`:
```python
@study_buddy_agent.tool  
async def your_tool(
    ctx: RunContext[StudyBuddyDependencies],
    param: str
) -> Dict[str, Any]:
    return await your_tool_function(
        ctx.deps.your_client,
        param
    )
```

### Добавление новых интеграций:

1. Добавьте конфигурацию в `settings.py`
2. Создайте клиент в `dependencies.py`  
3. Обновите `StudyBuddyDependencies`
4. Добавьте тесты в `tests/test_integration.py`

## Лицензия

Этот проект создан для демонстрации возможностей PydanticAI и следует лучшим практикам разработки AI агентов.

## 🤝 Поддержка

При возникновении проблем:
1. Проверьте логи в `telegram_bot.log`
2. Убедитесь, что все API ключи правильные
3. Попробуйте команду `/help` в боте
4. Создайте issue в репозитории проекта

**Удачного обучения с AI Study Buddy! 🎓**