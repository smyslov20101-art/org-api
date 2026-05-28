# Org Structure API

REST API для управления организационной структурой компании.

## Стек

- **FastAPI** — веб-фреймворк
- **SQLAlchemy 2** — ORM
- **PostgreSQL** — база данных
- **Alembic** — миграции
- **Docker + docker-compose** — контейнеризация
- **pytest** — тесты

## Запуск

```bash
docker-compose up --build
```

API будет доступен на http://localhost:8000

Документация (Swagger): http://localhost:8000/docs

## Endpoints

| Метод | URL | Описание |
|---|---|---|
| POST | /departments/ | Создать подразделение |
| GET | /departments/{id} | Получить подразделение + дерево + сотрудники |
| PATCH | /departments/{id} | Переименовать / переместить подразделение |
| DELETE | /departments/{id} | Удалить (cascade или reassign) |
| POST | /departments/{id}/employees/ | Добавить сотрудника |

## Параметры GET /departments/{id}

| Параметр | По умолчанию | Описание |
|---|---|---|
| depth | 1 | Глубина дерева (1–5) |
| include_employees | true | Включать ли сотрудников |
| sort_by | created_at | Сортировка сотрудников (created_at или full_name) |

## Параметры DELETE /departments/{id}

| Параметр | Описание |
|---|---|
| mode=cascade | Удалить со всеми дочерними и сотрудниками |
| mode=reassign | Перевести сотрудников в другой отдел перед удалением |
| reassign_to_department_id | Обязателен при mode=reassign |

## Бизнес-логика

- Имя подразделения уникально в пределах одного родителя
- Нельзя сделать подразделение родителем самого себя
- Нельзя создать цикл в дереве (→ 409 Conflict)
- Нельзя создать сотрудника в несуществующем отделе (→ 404)

## Тесты

```bash
pip install -r requirements.txt
pytest tests/ -v
```
