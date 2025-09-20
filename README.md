# VoltChain — онлайн-платформа управления торговой сети электроники

**VoltChain** — это учебно-прикладной проект (тестовое задание), демонстрирующий, как спроектировать и поднять
производственную Django/DRF-систему для управления **иерархической сетью продаж электроники**.  
Платформа предоставляет **REST API** и **админ-панель** для работы с участниками сети (заводы, розничные сети, ИП)
и их продуктовым каталогом, соблюдая строгие бизнес-правила цепочек поставок.
Django + DRF + JWT, PostgreSQL, Docker, OpenAPI (Swagger/Redoc).

---

## Содержание
- [Возможности](#возможности)
- [Стек](#стек)
- [Архитектура и ограничения модели](#архитектура-и-ограничения-модели)
- [Быстрый старт (Docker)](#быстрый-старт-docker)
- [Локальный запуск (без Docker)](#локальный-запуск-без-docker)
- [Маршруты и доступ](#маршруты-и-доступ)
- [Админка](#админка)
- [Тесты](#тесты)
- [Команды Docker](#команды-docker)
- [Структура проекта](#структура-проекта)

---

## Возможности

- Иерархия **ровно из 3 уровней**:
  - `factory` (завод) — уровень 0,
  - `retail` (розничная сеть) — уровень 1,
  - `ie` (индивидуальный предприниматель) — уровень 2.
- Правила:
  - **завод** не имеет поставщика,
  - любой `retail/ie` **обязан** иметь поставщика,
  - цепочка **обязана** заканчиваться заводом,
  - глубина **не более 0–2** (3 узла).
- Узлы хранят контакты, адрес, **задолженность** перед поставщиком (read-only в API).
- Продукты: название, модель, дата выхода, владелец (узел).
- Доступ к API — **только активные сотрудники** (`is_active=True`, `is_staff=True`).
- Админка:
  - ссылка на «Поставщика» в списке,
  - фильтры по стране/городу,
  - **admin action**: «Очистить задолженность перед поставщиком».

---

## Стек технологий

- Python 3.13, **Django 5**, **DRF**, **django-filter**, **SimpleJWT**
- **PostgreSQL**
- **drf-spectacular** (OpenAPI + Swagger/Redoc)
- Poetry
- Docker + docker-compose (Gunicorn; опционально Nginx)

---

## Быстрый старт (Docker)

1) Создайте `.env` (пример в `.env.sample`).  
2) Соберите и поднимите контейнеры:

    ```bash
    docker compose up -d --build
    ```
3) Примените миграции / создайте админа (если нужно):
   ```bash
   docker compose exec web python manage.py migrate
   docker compose exec web python manage.py createadmin
   ```
4) Откройте:

    - Swagger: http://localhost:8000/api/docs/

    - Redoc: http://localhost:8000/api/redoc/

    - Админка: http://localhost:8000/admin/

    Если админка «без стилей» — раздавайте /static/ через Nginx, либо временно используйте runserver при DEBUG=True.

---

## Локальный запуск (без Docker)
  ```bash
  poetry install
  python manage.py migrate
  python manage.py runserver
  ```

  Требуется установленный PostgreSQL и корректные параметры подключения из .env.
  
---

## Маршруты и доступ
  **Аутентификация (users)**
  
  - POST /users/register/ — регистрация (email + пароль)
  
  - POST /users/login/ — JWT (access/refresh)
  
  - GET/PATCH /users/profile/ — профиль текущего пользователя
  
  **Доступ к бизнес-API** — только для *активных сотрудников* (IsAuthenticated + is_active + is_staff).
  
  **Узлы сети (network)**
  
  - GET/POST /nodes/ — список/создание (фильтр: ?country=RU)
  
  - GET/PATCH/DELETE /nodes/{id}/
  
  **Продукты (network)**
  
  - GET/POST /products/
  
  - GET/PATCH/DELETE /products/{id}/
  
  **Документация**
  
  - GET /api/schema/ — OpenAPI JSON
  
  -  GET /api/docs/ — Swagger UI
  
  -  GET /api/redoc/ — Redoc

---

## Админка

  - Список: /admin/network/networknode/
  
  - Фильтры: type, city, country.
  
  - Колонка «Поставщик» — ссылка на карточку поставщика.
  
  - Action: «Очистить задолженность перед поставщиком» — массово ставит `debt_to_supplier = 0`.

---

## Тесты

  Покрытие:
  
  - модели (глубина, «обрыв» цепочки, неотрицательная задолженность),
  
  - API (CRUD, фильтрация, права доступа, read-only долг),
    
  - users (регистрация/логин/профиль, команда createadmin).
  
  Запуск:
  ```bash
  python manage.py test
  ```

---

## Команды Docker
  **Cборка и запуск**
  ```
  docker compose up -d --build
  ```
  
  **Статус/логи**
  ```
  docker compose ps
  docker compose logs -f web
  docker compose logs -f db
  ```
  
  **Manage-команды**  
  ```
  docker compose exec web python manage.py migrate
  docker compose exec web python manage.py createadmin
  ```
  
  **Перезапуск/остановка/удаление**
  ```
  docker compose restart web
  docker compose stop
  docker compose down
  ```

---

## Структура проекта
```
  volt_chain/
├─ config/
│  ├─ settings.py              # DRF, JWT, spectacular, БД, статика
│  └─ urls.py                  # /, /users/, /api/docs, /admin
├─ network/
│  ├─ models.py                # NetworkNode, Product (валидации глубины/циклов)
│  ├─ serializers.py           # read-only долг, вложенные продукты (read-only)
│  ├─ views.py                 # ViewSet'ы, фильтр по стране
│  ├─ admin.py                 # supplier_link, admin action clear_debt
│  ├─ tests.py                 # тесты
│  └─ urls.py                  # /nodes/, /products/
├─ users/
│  ├─ models.py                # кастомный User (email как логин)
│  ├─ serializers.py           # регистрация, профиль
│  ├─ views.py                 # профиль/регистрация; JWT — через SimpleJWT
│  ├─ permissions.py           # IsActiveStaff
│  ├─ tests.py                 # тесты
│  └─ urls.py                  # /users/register, /users/login, /users/profile
├─ manage.py
├─ .coverage
├─ .env
├─ .env.sample
├─ .flake8
├─ .dockerignore
├─ Dockerfile
├─ docker-compose.yml
├─ .gitignore
├─ pyproject.toml
└─ README.md
```