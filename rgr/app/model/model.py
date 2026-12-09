"""Model: доступ до PostgreSQL засобами Psycopg 3, без ORM."""

import time

import psycopg
from psycopg import errors, sql

from app.model.queries import GENERATE, GENERATE_DEPENDS, SEARCH
from app.model.schema import FOREIGN_KEYS, TABLES, UNIQUE_KEYS


class ModelError(Exception):
    """Помилка операції з БД у вигляді, зрозумілому користувачу."""


class Model:
    def __init__(self, conninfo: str):
        try:
            self.conn = psycopg.connect(conninfo)
        except psycopg.OperationalError as e:
            raise ModelError("Не вдалося підключитися до PostgreSQL. Перевірте параметри у файлі .env.") from e

    def close(self):
        self.conn.close()

    # ---------- службові ----------

    @staticmethod
    def tables():
        return list(TABLES)

    @staticmethod
    def columns(table):
        return TABLES[table]["columns"]

    @staticmethod
    def pk(table):
        return TABLES[table]["pk"]

    def _execute(self, query, params=None, operation=""):
        """Виконання DML у транзакції: commit при успіху, rollback і ModelError при помилці."""
        try:
            with self.conn.cursor() as cur:
                cur.execute(query, params)
                count = cur.rowcount
            self.conn.commit()
            return count
        except psycopg.Error as e:
            self.conn.rollback()
            raise ModelError(self._message(e, operation)) from e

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
        if isinstance(e, errors.NumericValueOutOfRange):
            return "Числове значення виходить за межі типу integer."
        if isinstance(e, (errors.InvalidDatetimeFormat, errors.DatetimeFieldOverflow)):
            return "Некоректна дата."
        return "Помилка виконання запиту до БД. Операцію скасовано."

    @staticmethod
    def _where_pk(table):
        return sql.SQL(" AND ").join(
            sql.SQL("{} = %s").format(sql.Identifier(c)) for c in TABLES[table]["pk"]
        )

    # ---------- CRUD ----------

    def count(self, table):
        with self.conn.cursor() as cur:
            cur.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table)))
            n = cur.fetchone()[0]
        self.conn.commit()
        return n

    def select(self, table, limit, offset):
        order = sql.SQL(", ").join(map(sql.Identifier, TABLES[table]["pk"]))
        query = sql.SQL("SELECT * FROM {} ORDER BY {} LIMIT %s OFFSET %s").format(sql.Identifier(table), order)
        with self.conn.cursor() as cur:
            cur.execute(query, (limit, offset))
            names = [d.name for d in cur.description]
            rows = cur.fetchall()
        self.conn.commit()
        return names, rows

    def insert(self, table, values: dict):
        cols = list(values)
        query = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
            sql.Identifier(table),
            sql.SQL(", ").join(map(sql.Identifier, cols)),
            sql.SQL(", ").join(sql.Placeholder() * len(cols)),
        )
        self._execute(query, [values[c] for c in cols], "insert")

    def update(self, table, key: list, values: dict):
        cols = list(values)
        query = sql.SQL("UPDATE {} SET {} WHERE {}").format(
            sql.Identifier(table),
            sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(c)) for c in cols),
            self._where_pk(table),
        )
        if self._execute(query, [values[c] for c in cols] + key, "update") == 0:
            raise ModelError("Запис з таким ключем не знайдено.")

    def delete(self, table, key: list):
        query = sql.SQL("DELETE FROM {} WHERE {}").format(sql.Identifier(table), self._where_pk(table))
        if self._execute(query, key, "delete") == 0:
            raise ModelError("Запис з таким ключем не знайдено.")

    # ---------- генерація ----------

    def generate(self, table, n: int):
        for dep in GENERATE_DEPENDS[table]:
            if self.count(dep) == 0:
                raise ModelError(f"Таблиця {dep} порожня. Спочатку згенеруйте дані для {dep}.")
        start = time.perf_counter()
        rows = self._execute(GENERATE[table], {"n": n}, "insert")
        return rows, (time.perf_counter() - start) * 1000

    # ---------- пошук ----------

    @staticmethod
    def search_list():
        return {k: (v["title"], v["params"]) for k, v in SEARCH.items()}

    def search(self, number, params: dict):
        try:
            with self.conn.cursor() as cur:
                start = time.perf_counter()
                cur.execute(SEARCH[number]["sql"], params)
                rows = cur.fetchall()
                elapsed = (time.perf_counter() - start) * 1000
                names = [d.name for d in cur.description]
            self.conn.commit()
            return names, rows, elapsed
        except psycopg.Error as e:
            self.conn.rollback()
            raise ModelError(self._message(e, "select")) from e
