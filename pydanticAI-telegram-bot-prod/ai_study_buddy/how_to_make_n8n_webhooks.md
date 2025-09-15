Полное руководство по настройке n8n webhook для ai_study_buddy

  1. Создание Study Plan Webhook

  Шаг 1: Создание нового workflow
  1. В n8n создайте новый workflow
  2. Добавьте Webhook node

  Шаг 2: Настройка Webhook node
  - HTTP Method: POST
  - Path: /webhook/generate-study-plan (или любой другой путь)
  - Authentication: None (или настройте Basic Auth если нужно)
  - Response Mode: Using 'Respond to Webhook' Node
  - Options > Raw Body: включите, чтобы получать JSON

  Шаг 3: Добавление Code node для обработки
  // Получаем данные из webhook POST body
  const userId = $json.body.user_id;
  const learningTopic = $json.body.learning_topic;

  // Здесь ваша логика генерации учебного плана
  // Например, обращение к OpenAI API или другим сервисам

  // Создаем Google Document (здесь ваша интеграция)
  const googleDocId = `doc_${Date.now()}_${userId}`;

  // Формируем ответ в формате, который ожидает ai_study_buddy
  const response = {
    user_id: userId,
    learning_topic: learningTopic,
    google_document_id: googleDocId,
    modules: [
      {
        module_id: "1",
        title: `Введение в ${learningTopic}`,
        order: 1
      },
      {
        module_id: "2",
        title: `Основы ${learningTopic}`,
        order: 2
      },
      {
        module_id: "3",
        title: `Продвинутые темы ${learningTopic}`,
        order: 3
      }
    ]
  };

  return [{ json: response }];

  Шаг 4: Добавление Respond to Webhook node
  - Status Code: 200
  - Body: {{ $json }}
  - Headers:
    - Content-Type: application/json

  2. Создание Quiz Webhook

  Webhook node настройки:
  - Path: /webhook/start-quiz
  - HTTP Method: POST

  Code node:
  // Получаем данные
  const userId = $json.body.user_id;
  const learningTopic = $json.body.learning_topic;
  const googleDocumentId = $json.body.google_document_id;

  // Здесь ваша логика создания викторины
  // Например, генерация вопросов на основе Google Doc

  // Симуляция результата викторины
  const quizResult = {
    user_id: userId,
    learning_topic: learningTopic,
    google_document_id: googleDocumentId,
    lesson_topic: `Урок 1: Основы ${learningTopic}`,
    is_quiz_passed: Math.random() > 0.3, // случайный результат для
  примера
    is_all_lessons_finished: false,
    score: Math.floor(Math.random() * 40) + 60, // оценка от 60 до 100       
    created_at: new Date().toISOString()
  };

  return [{ json: quizResult }];

  3. Создание Summary Webhook

  Webhook node настройки:
  - Path: /webhook/get-lesson-summary
  - HTTP Method: POST

  Code node:
  const userId = $json.body.user_id;
  const learningTopic = $json.body.learning_topic;
  const googleDocumentId = $json.body.google_document_id;

  // Формируем URL к резюме урока
  const summaryUrl = `https://docs.google.com/document/d/${googleDocument    
  Id}/edit#heading=summary`;

  const summaryResponse = {
    user_id: userId,
    learning_topic: learningTopic,
    google_document_id: googleDocumentId,
    lesson_topic: `Текущий урок: ${learningTopic}`,
    url_google_doc_with_current_lesson_summary: summaryUrl
  };

  return [{ json: summaryResponse }];

  4. Получение URL для .env файла

  После создания workflow'ов:

  1. Активируйте каждый workflow (переключатель в правом верхнем углу)       
  2. Скопируйте Production URL из каждого Webhook node
  3. Обновите ваш .env файл:

  # Замените эти URL на реальные из n8n
  N8N_WEBHOOK_STUDY_PLAN_URL=https://your-n8n-instance.com/webhook/genera    
  te-study-plan
  N8N_WEBHOOK_QUIZ_URL=https://your-n8n-instance.com/webhook/start-quiz      
  N8N_WEBHOOK_SUMMARY_URL=https://your-n8n-instance.com/webhook/get-lesso    
  n-summary

  5. Тестирование

  Для тестирования используйте Test URL (до активации workflow):

  # Тест Study Plan webhook
  curl -X POST "https://your-n8n-test-url" \
    -H "Content-Type: application/json" \
    -d '{
      "user_id": "test_user",
      "learning_topic": "Python Programming"
    }'

  # Тест Quiz webhook
  curl -X POST "https://your-n8n-test-url" \
    -H "Content-Type: application/json" \
    -d '{
      "user_id": "test_user",
      "learning_topic": "Python Programming",
      "google_document_id": "doc_123456"
    }'

● Ключевые моменты:

  1. Доступ к данным: Используйте $json.body.parameter_name для получения
   параметров из POST запроса
  2. Структура ответа: Ваши webhook'и должны возвращать точно те поля,
  которые ожидает код ai_study_buddy
  3. Тестирование: Сначала используйте Test URL для отладки, затем
  Production URL для продакшн
  4. Активация: Не забудьте активировать workflow'ы перед использованием
  Production URL