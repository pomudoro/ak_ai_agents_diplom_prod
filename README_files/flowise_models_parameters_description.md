## Настройка моделей flowise Agent Flow
### pom_diplom_get_summary_RAG
#### Check if docs relevant (conditional)
{
  "modelName": "gpt-4o-mini",
  "temperature": 0.1,
  "maxTokens": 100,
  "topP": 0.8,
  "frequencyPenalty": 0.0,
  "presencePenalty": 0.0
}
Обоснование:

Очень низкая temperature (0.1) для максимально последовательных решений
Малый maxTokens (100) — достаточно для простого "Relevant/Irrelevant"
Это критически важная точка принятия решений, требующая стабильности

#### Generate Lesson Summary
{
  "modelName": "gpt-4o-mini",
  "temperature": 0.2,
  "maxTokens": 3000,
  "topP": 0.9,
  "frequencyPenalty": 0.1,
  "presencePenalty": 0.1
}

Обоснование:

Низкая temperature (0.2) для структурированного, академического контента
Увеличенный maxTokens (3000) для подробных конспектов с разделами
FrequencyPenalty помогает избегать повторений в длинном тексте
PresencePenalty способствует разнообразию тем в разных разделах

#### Regenerate Document Store Request
{
  "modelName": "gpt-3.5-turbo",
  "temperature": 0.4,
  "maxTokens": 150,
  "topP": 0.9,
  "frequencyPenalty": 0.2,
  "presencePenalty": 0.1
}
Обоснование:

Можно использовать более дешевую модель для простой перефразировки
Умеренная temperature (0.4) для креативности в переформулировке
Небольшой maxTokens (150) — достаточно для улучшенного запроса
Повышенный frequencyPenalty для избегания дословного повтора исходного запроса

### pom_diplom_get_quiz_RAG
#### Generate Lesson Quiz (LLM)

1. GPT-4o-mini (оптимальный выбор)
json{
  "modelName": "gpt-4o-mini",
  "temperature": 0.3,
  "maxTokens": 2000,
  "topP": 0.9,
  "frequencyPenalty": 0.1,
  "presencePenalty": 0.1
}
Преимущества:

Отличное соотношение цена/качество
Хорошо следует инструкциям и форматированию
Стабильно генерирует структурированный контент
Низкая стоимость (~$0.15 за 1M входных токенов)

Объяснение параметров

Temperature: 0.2-0.3 — низкая креативность для последовательного, структурированного вывода
MaxTokens: 1500-2000 — достаточно для 7 вопросов с объяснениями
TopP: 0.9 — фокус на наиболее вероятных токенах
FrequencyPenalty: 0.1-0.2 — избегание повторений в формулировках вопросов
PresencePenalty: 0.1 — разнообразие в типах вопросов