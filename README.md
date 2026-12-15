# ToDo лист API

### Описание
Благодаря этому проекту можно управлять задачами с использованием матрицы Эйзенхауэра (квадранты Q1–Q4).

### Технологии
* Python 3.11
* FastAPI 0.119
* Uvicorn

### Запуск проекта в dev-режиме
1. Установите и активируйте виртуальное окружение:
   ```bash
   python -m venv venv
   source venv/Scripts/activate
   ```
2. Установите зависимости из файла `requirements.txt`:
   ```bash
   pip install -r requirements.txt
   ```
3. В папке с файлом `main.py` выполните команду:
   ```bash
   uvicorn main:app --reload
   ```
4. Документация API будет доступна по адресу: `http://127.0.0.1:8000`

### Эндпоинты
* `GET /` — информация об API
* `GET /tasks` — список всех задач
* `GET /tasks/quadrant/{quadrant}` — задачи по квадранту (`Q1`–`Q4`)
* `GET /tasks/stats` — статистика по задачам
* `GET /tasks/status/{status}` — задачи по статусу (`completed` / `pending`)
* `GET /tasks/search?q=слово` — поиск по названию и описанию
* `GET /tasks/{task_id}` — задача по ID

### Автор
Нестругина София
