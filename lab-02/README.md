# Лабораторна робота №2

**Тема:** Об'єктно-реляційне відображення, індексація та тригери PostgreSQL.  
**Варіант:** 19 — індекси B-tree, BRIN; тригер BEFORE INSERT, DELETE.  
**Виконав:** Ткач Дімітрій, група КВ-41.  
**Звіт:** [Google Docs](https://docs.google.com/document/d/1MGHUNtz9UfJuLCEBy6OXFerauZTh3Z3KjpLzTXwIbwY/edit?usp=sharing), PDF — [report/LAB2.DB.TKACH.pdf](report/LAB2.DB.TKACH.pdf).

## Завдання

1. Альтернативна реалізація компонента Model застосунку РГР засобами SQLAlchemy ORM. View і Controller не змінюються.
2. Дослідження індексів B-tree і BRIN на даних РГР (~100000 рядків у Users, Orders, OrderItem): EXPLAIN (ANALYZE, BUFFERS) до і після індексування.
3. Тригерна функція PL/pgSQL і тригер BEFORE INSERT, DELETE на таблиці Orders.

## Структура

```
lab-02/
├── main.py                  # точка входу: URL підключення SQLAlchemy, Model/View/Controller
├── bench.py                 # вимірювання запитів sql/02_queries.sql без індексів, з B-tree, з BRIN
├── app/
│   ├── model/
│   │   ├── orm.py           # ORM-класи User, Item, Order, OrderItem і зв'язки relationship()
│   │   ├── model.py         # Model на Session: CRUD, генерація, пошук, обробка помилок
│   │   └── queries.py       # SQL генерації даних, пошукові запити через select()
│   ├── view/view.py         # без змін з РГР
│   └── controller/controller.py  # без змін з РГР
├── sql/
│   ├── 01_indexes.sql       # підготовка таблиці Orders, DDL індексів B-tree і BRIN
│   ├── 02_queries.sql       # запити Q1–Q6 з EXPLAIN (ANALYZE, BUFFERS)
│   ├── 03_trigger.sql       # функція orders_before_ins_del() і тригер
│   └── 04_trigger_tests.sql # сценарії перевірки тригера
├── report/                  # звіт у форматі PDF
├── requirements.txt
└── .env.example
```

## Залежності

- Python 3.13
- PostgreSQL 18, pgAdmin 4
- SQLAlchemy 2.1.10, psycopg[binary] 3.3.9, python-dotenv 1.2.3

## Запуск

1. БД з ЛР1 і даними РГР. У pgAdmin 4 виконати `sql/03_trigger.sql`.
2. Встановити залежності:
   ```
   cd lab-02
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Скопіювати `.env.example` у `.env` і вказати параметри підключення.
4. Застосунок: `python main.py`. Вимірювання індексів: `python bench.py`.
