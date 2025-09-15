# Решение проблемы n8n 64-секундного лимита через асинхронный polling

## Проблема
n8n workflow для генерации учебных планов выполняется 2-5 минут, но n8n имеет жесткое ограничение в 64 секунды на webhook ответы. После этого времени соединение обрывается, и клиент получает timeout ошибку.

## Решение: Асинхронный polling с Wait Node

### Архитектура n8n Workflow

```
1. Webhook Node (Start) → 2. Response Node (202) → 3. (логика workflow) → 4. Wait Node → 5. Response Node (200)
```

**Детальная схема:**

1. **Webhook Node** - принимает POST запрос от Python клиента
2. **Response Node #1** - немедленно отвечает статусом 202 Accepted с данными:
   ```json
   {
     "status": "processing",
     "execution_id": "{{ $execution.id }}",
     "resume_url": "https://n8n.ittelo.biz/webhook-waiting/{{ $execution.id }}"
   }
   ```
3. **Ноды логики workflow** - выполняют длительную операцию (2-5 минут)
5. **Wait Node** - ждет GET запросы на resume URL
6. **Response Node #2** - возвращает финальный результат

### Настройки ключевых нод

#### Response Node #1 (Immediate 202 Response)
- **Response Code:** 202
- **Response Headers:** `Content-Type: application/json`
- **Response Body (Expression mode):**
```json
{
  "status": "processing",
  "execution_id": "{{ $execution.id }}",
  "resume_url": "https://n8n.ittelo.biz/webhook-waiting/{{ $execution.id }}"
}
```

#### Wait Node
- **Resume On:** Webhook Call
- **Response:** Using 'Respond to Webhook' Node
- Эта нода создает уникальный resume URL для каждого execution

#### Response Node #2 (Final Result)
- **Response Code:** 200
- **Response Headers:** `Content-Type: application/json`
- **Response Body:** результат работы Code Node

### Логика Python клиента

#### Основные переменные

```python
max_attempts = 50  # Максимальное общее количество попыток polling
attempt <= 50      # Количество попыток, где 409 ответы считаются нормальными
```

**Объяснение переменных:**
- `max_attempts = 50` - определяет общее количество попыток опроса resume URL
- С интервалом 15 секунд это дает ~12.5 минут общего времени ожидания
- `attempt <= 50` - первые 50 попыток с 409 статусом считаются нормальными (Code node все еще работает)

#### Алгоритм работы

**Шаг 1: Инициация workflow**
```python
# POST запрос к основному webhook
response = await client.post(study_plan_url, json=payload)
if response.status_code == 202:
    data = response.json()
    resume_url = data.get("resume_url")  # Получаем resume URL
```

**Шаг 2: Polling цикл**
```python
for attempt in range(1, max_attempts + 1):
    # Ждем только ПОСЛЕ первой попытки (не блокируем немедленный опрос)
    if attempt > 1:
        await asyncio.sleep(15)
    
    try:
        # GET запрос к resume URL
        poll_response = await client.get(resume_url, timeout=5.0)
        
        if poll_response.status_code == 200:
            # Workflow завершен успешно
            return poll_response.json()
            
        elif poll_response.status_code == 409:
            # "Execution is running already" - нормальное состояние
            if attempt <= 50:  # Первые 50 попыток - это ОК
                continue  # Code node все еще работает
            else:
                # После 50 попыток - возможная ошибка конфигурации
                return None
                
        elif poll_response.status_code == 404:
            # Resume URL еще не готов - Wait node не достигнут
            continue
            
    except (httpx.ConnectTimeout, httpx.ConnectError):
        # Соединение не готово - ждем дальше
        continue
```

### Обработка различных состояний HTTP

#### 202 Accepted (начальный ответ)
- Workflow стартовал успешно
- Получен resume_url для последующего опроса
- **Действие:** переходим к polling циклу

#### 409 Conflict ("Execution is running already")
- **Ранние попытки (1-50):** нормальное состояние - Code node работает
- **Поздние попытки (50+):** возможная ошибка конфигурации workflow
- **Действие:** продолжаем опрос или завершаем с ошибкой

#### 404 Not Found
- Resume URL еще не активен
- Wait node еще не достигнут
- **Действие:** продолжаем опрос

#### 200 OK
- Workflow завершен успешно
- Получен финальный результат
- **Действие:** возвращаем результат

#### Connection Errors (Timeout, ConnectError)
- Resume URL еще не готов к соединению
- **Действие:** считаем это временной недоступностью, продолжаем опрос

### Временные характеристики

- **Первый опрос:** немедленно (без задержки)
- **Последующие опросы:** каждые 15 секунд
- **Общее время ожидания:** 50 попыток × 15 сек = ~12.5 минут
- **Допустимые 409 ответы:** первые 50 попыток

### Преимущества решения

1. **Обход 64-секундного лимита:** клиент получает немедленный 202 ответ
2. **Отсутствие дублированных executions:** опрос resume URL не создает новые workflow
3. **Graceful handling:** корректная обработка всех состояний HTTP
4. **Масштабируемость:** можно настроить время ожидания под любую длительность процесса
5. **Надежность:** устойчивость к временным сбоям соединения

### Логирование и мониторинг

```python
logger.info(f"Attempt {attempt}/{max_attempts}: Polling resume URL for results...")
logger.info(f"409 on early attempt {attempt} - Code node might still be processing, continuing...")
logger.info(f"Study plan generation completed successfully after {attempt} attempts")
```

Это позволяет отслеживать:
- Текущий прогресс опроса
- Состояние Code node (через 409 ответы)
- Время завершения процесса

## Заключение

Данное решение успешно обходит ограничения n8n webhook timeout, позволяя выполнять workflow любой длительности через асинхронный polling механизм с использованием Wait Node и resume URLs.