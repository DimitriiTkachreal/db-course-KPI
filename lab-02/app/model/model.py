"""Model: доступ до PostgreSQL засобами SQLAlchemy ORM. Інтерфейс збігається з Model з РГР."""

import time

from psycopg import errors
from sqlalchemy import Date, Integer, Text, create_engine, func, inspect, select
from sqlalchemy.exc import DBAPIError, OperationalError
from sqlalchemy.orm import Session

from app.model.orm import Item, Order, OrderItem, User
from app.model.queries import GENERATE, GENERATE_DEPENDS, SEARCH

TABLES = {"Users": User, "Items": Item, "Orders": Order, "OrderItem": OrderItem}

KINDS = {Integer: "int", Date: "date", Text: "text"}

# Ім'я обмеження FK -> (дочірня таблиця, стовпець, батьківська таблиця).
FOREIGN_KEYS = {
    fk.name: (fk.parent.name, fk.column_keys[0], fk.referred_table.name)
    for cls in TABLES.values()
    for fk in cls.__table__.foreign_key_constraints
}

UNIQUE_KEYS = {
    "Users_Email_key": "Користувач з таким Email уже існує.",
    "Users_pkey": "Користувач з таким UserID уже існує.",
    "Items_pkey": "Товар з таким ArticleID уже існує.",
    "Orders_pkey": "Замовлення з таким OrderID уже існує.",
    "OrderItem_pkey": "Цей товар уже є в цьому замовленні (OrderID, ArticleID).",
}


class ModelError(Exception):
    """Помилка операції з БД у вигляді, зрозумілому користувачу."""


class Model:
    def __init__(self, url):
        self.engine = create_engine(url)
        try:
            with self.engine.connect():
                pass
        except OperationalError as e:
            raise ModelError("Не вдалося підключитися до PostgreSQL. Перевірте параметри у файлі .env.") from e

    def close(self):
        self.engine.dispose()

    # ---------- службові ----------

    @staticmethod
    def tables():
        return list(TABLES)

    @staticmethod
    def columns(table):
        return [(c.key, KINDS[type(c.type)]) for c in inspect(TABLES[table]).columns]

    @staticmethod
    def pk(table):
        return [c.key for c in inspect(TABLES[table]).primary_key]

    @staticmethod
    def _message(e, operation):
        constraint = e.diag.constraint_name
        column = e.diag.column_name
        if isinstance(e, errors.UniqueViolation):
            return UNIQUE_KEYS.get(constraint, "Порушено умову унікальності.")
        if isinstance(e, errors.ForeignKeyViolation):
            child, col, parent = FOREIGN_KEYS.get(constraint, ("?", "?", "?"))
            if operation == "delete":
                return (f"Вилучення заборонене: на запис посилаються рядки таблиці {child} ({col}). "
                        f"Дія зовнішнього ключа NO ACTION. Спочатку вилучіть пов'язані записи в {child}.")
            return f"Значення {col} не існує в таблиці {parent}."
        if isinstance(e, errors.NotNullViolation):
            return f"Поле {column} обов'язкове (NOT NULL)."
        if isinstance(e, errors.CheckViolation):
            return f"Значення не відповідає умові CHECK ({constraint})."
        if isinstance(e, errors.RaiseException):
            return e.diag.message_primary
        if isinstance(e, errors.NumericValueOutOfRange):
            return "Числове значення виходить за межі типу integer."
        if isinstance(e, (errors.InvalidDatetimeFormat, errors.DatetimeFieldOverflow)):
            return "Некоректна дата."
        return "Помилка виконання запиту до БД. Операцію скасовано."

    def _commit(self, session, operation):
        """Фіксація транзакції: commit при успіху, rollback і ModelError при помилці БД."""
        try:
            session.commit()
        except DBAPIError as e:
            session.rollback()
            raise ModelError(self._message(e.orig, operation)) from e

    def _get(self, session, table, key):
        obj = session.get(TABLES[table], tuple(key))
        if obj is None:
            raise ModelError("Запис з таким ключем не знайдено.")
        return obj

    # ---------- CRUD ----------

    def count(self, table):
        with Session(self.engine) as s:
            return s.scalar(select(func.count()).select_from(TABLES[table]))

    def select(self, table, limit, offset):
        cls = TABLES[table]
        names = [c for c, _ in self.columns(table)]
        order = [getattr(cls, c) for c in self.pk(table)]
        with Session(self.engine) as s:
            objs = s.scalars(select(cls).order_by(*order).limit(limit).offset(offset)).all()
            rows = [tuple(getattr(o, c) for c in names) for o in objs]
        return names, rows

    def insert(self, table, values: dict):
        # Об'єкт ORM без значення первинного ключа не можна ідентифікувати в Session.
        for col in self.pk(table):
            if values.get(col) is None:
                raise ModelError(f"Поле {col} обов'язкове (NOT NULL).")
        with Session(self.engine) as s:
            s.add(TABLES[table](**values))
            self._commit(s, "insert")

    def update(self, table, key: list, values: dict):
        with Session(self.engine) as s:
            obj = self._get(s, table, key)
            for col, value in values.items():
                setattr(obj, col, value)
            self._commit(s, "update")

    def delete(self, table, key: list):
        with Session(self.engine) as s:
            s.delete(self._get(s, table, key))
            self._commit(s, "delete")

    # ---------- генерація ----------

    def generate(self, table, n: int):
        for dep in GENERATE_DEPENDS[table]:
            if self.count(dep) == 0:
                raise ModelError(f"Таблиця {dep} порожня. Спочатку згенеруйте дані для {dep}.")
        with Session(self.engine) as s:
            start = time.perf_counter()
            try:
                rows = s.connection().exec_driver_sql(GENERATE[table], {"n": n}).rowcount
            except DBAPIError as e:
                s.rollback()
                raise ModelError(self._message(e.orig, "insert")) from e
            self._commit(s, "insert")
            return rows, (time.perf_counter() - start) * 1000

    # ---------- пошук ----------

    @staticmethod
    def search_list():
        return {k: (v["title"], v["params"]) for k, v in SEARCH.items()}

    def search(self, number, params: dict):
        with Session(self.engine) as s:
            try:
                start = time.perf_counter()
                result = s.execute(SEARCH[number]["stmt"](params))
                rows = result.all()
                elapsed = (time.perf_counter() - start) * 1000
                return list(result.keys()), rows, elapsed
            except DBAPIError as e:
                s.rollback()
                raise ModelError(self._message(e.orig, "select")) from e
