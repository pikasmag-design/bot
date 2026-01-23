# API-схема (черновик)

Документ описывает REST API для Telegram-бота «Партнер-м». Схема ориентирована на backend и бот-слой: все эндпоинты вызываются из обработчиков Telegram-бота или админ-интерфейса.

## Общие правила
- Все даты: ISO-8601 (UTC)
- Телефон: E.164, например `+79999999999`
- Авторизация: JWT (Bearer) или session token (зависит от реализации)

## 1. Auth

### POST /auth/register
Создать пользователя и организацию (если указана)

**Body**
```json
{
  "full_name": "Иванов Иван Иванович",
  "organization_name": "ООО Ромашка",
  "is_private": false,
  "phone": "+79990001122",
  "delivery_address": "Москва, ул. Ленина, 1",
  "work_time": "09:00-18:00",
  "email": "user@example.com",
  "password": "secret"
}
```

**Response 201**
```json
{
  "user_id": "uuid",
  "org_id": "uuid",
  "token": "jwt-token"
}
```

### POST /auth/login

**Body**
```json
{ "phone": "+79990001122", "password": "secret" }
```

**Response 200**
```json
{ "token": "jwt-token" }
```

### POST /auth/recover

**Body**
```json
{ "phone": "+79990001122" }
```

**Response 200**
```json
{ "message": "SMS отправлено" }
```

### POST /auth/request-access

**Body**
```json
{ "owner_phone": "+79990001122", "requester_phone": "+79995556677" }
```

**Response 200**
```json
{ "request_id": "uuid", "status": "pending" }
```

### POST /auth/approve-access

**Body**
```json
{ "request_id": "uuid", "approved": true }
```

**Response 200**
```json
{ "status": "approved" }
```

---

## 2. Catalog

### GET /catalog/categories
**Response 200**
```json
[
  { "id": "uuid", "name": "Напитки", "image_url": "..." }
]
```

### GET /catalog/categories/{category_id}/children
Возвращает подкатегории или товары.

### GET /catalog/products
**Query**: `q`, `category_id`, `page`, `limit`

### GET /catalog/products/{product_id}

---

## 3. Search

### POST /search/parse
Разбор текста (NER + извлечение quantities).

**Body**
```json
{ "text": "привет, два сока яблочных и вода 0.5" }
```

**Response 200**
```json
{
  "items": [
    { "raw": "сока яблочных", "qty": 2 },
    { "raw": "вода 0.5", "qty": 1 }
  ]
}
```

### POST /search/match
Поиск позиций по каталогу.

**Body**
```json
{
  "items": [
    { "raw": "сока яблочных", "qty": 2 },
    { "raw": "вода 0.5", "qty": 1 }
  ]
}
```

**Response 200**
```json
{
  "matches": [
    {
      "raw": "сока яблочных",
      "qty": 2,
      "candidates": [
        { "product_id": "uuid", "score": 0.92 }
      ]
    }
  ]
}
```

---

## 4. Orders

### POST /orders
Создать заказ по подтвержденным позициям.

**Body**
```json
{
  "org_id": "uuid",
  "items": [
    { "product_id": "uuid", "qty": 2 }
  ],
  "delivery_date": "2024-07-01"
}
```

### GET /orders
**Query**: `status`, `org_id`

### GET /orders/{order_id}

### PATCH /orders/{order_id}
Изменение заказа (товары/количество/доставка/статус)

---

## 5. Questions

### POST /questions
Создать вопрос

**Body**
```json
{ "order_id": "uuid", "title": "2024-06-01_вода", "text": "Есть ли 0.5?" }
```

### GET /questions
### GET /questions/{question_id}
### POST /questions/{question_id}/messages
### PATCH /questions/{question_id}
Закрыть/переименовать.

---

## 6. Team

### POST /team/invite

### GET /team

### DELETE /team/{user_id}

---

## 7. Balance

### GET /balance

---

## 8. Notifications

### GET /notifications
### POST /notifications/read
