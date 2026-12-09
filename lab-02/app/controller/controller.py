"""Controller: сценарії меню, перевірка введених значень, виклик Model і View."""

from datetime import date

from app.model.model import Model, ModelError
from app.view.view import View


class InputError(Exception):
    pass


def convert(raw: str, kind: str):
    """Перетворення введеного рядка в тип стовпця. Порожній рядок -> None (NOT NULL перевіряє БД)."""
    if raw == "":
        return None
    try:
        if kind == "int":
            return int(raw)
        if kind == "date":
            return date.fromisoformat(raw)
        if kind == "bool":
            low = raw.lower()
            if low in ("true", "t", "1", "так"):
                return True
            if low in ("false", "f", "0", "ні"):
                return False
            raise ValueError
    except ValueError:
        hints = {"int": "ціле число", "date": "дата у форматі YYYY-MM-DD", "bool": "true або false"}
        raise InputError(f"Очікується {hints[kind]}, введено «{raw}».")
    return raw


class Controller:
    def __init__(self, model: Model, view: View):
        self.model = model
        self.view = view

    def run(self):
        actions = {
            "1": self.show_table,
            "2": self.insert,
            "3": self.update,
            "4": self.delete,
            "5": self.generate,
            "6": self.search,
        }
        while True:
            choice = self.view.main_menu()
            if choice == "0":
                break
            action = actions.get(choice)
            if action is None:
                self.view.error("Невідомий пункт меню.")
                continue
            try:
                action()
            except (InputError, ModelError) as e:
                self.view.error(str(e))
            self.view.pause()

    # ---------- допоміжні ----------

    def _choose_table(self):
        tables = self.model.tables()
        idx = convert(self.view.choose("Таблиця:", tables), "int")
        if idx is None or not 1 <= idx <= len(tables):
            raise InputError("Немає таблиці з таким номером.")
        return tables[idx - 1]

    def _ask_key(self, table):
        types = dict(self.model.columns(table))
        key = []
        for col in self.model.pk(table):
            value = convert(self.view.ask(col), types[col])
            if value is None:
                raise InputError(f"Не задано значення ключа {col}.")
            key.append(value)
        return key

    # ---------- сценарії ----------

    def show_table(self):
        table = self._choose_table()
        limit = convert(self.view.ask("Кількість рядків (Enter = 20)"), "int") or 20
        offset = convert(self.view.ask("Пропустити рядків (Enter = 0)"), "int") or 0
        if limit < 0 or offset < 0:
            raise InputError("Значення мають бути невід'ємними.")
        names, rows = self.model.select(table, limit, offset)
        self.view.table(names, rows, self.model.count(table))

    def insert(self):
        table = self._choose_table()
        values = {}
        for col, kind in self.model.columns(table):
            values[col] = convert(self.view.ask(f"{col} ({kind})"), kind)
        self.model.insert(table, values)
        self.view.message("Запис додано.")

    def update(self):
        table = self._choose_table()
        key = self._ask_key(table)
        self.view.message("Нові значення (Enter = залишити без змін):")
        values = {}
        for col, kind in self.model.columns(table):
            if col in self.model.pk(table):
                continue
            raw = self.view.ask(f"{col} ({kind})")
            if raw != "":
                values[col] = convert(raw, kind)
        if not values:
            self.view.message("Змін немає.")
            return
        self.model.update(table, key, values)
        self.view.message("Запис оновлено.")

    def delete(self):
        table = self._choose_table()
        key = self._ask_key(table)
        self.model.delete(table, key)
        self.view.message("Запис вилучено.")

    def generate(self):
        table = self._choose_table()
        n = convert(self.view.ask("Кількість записів"), "int")
        if n is None or n <= 0:
            raise InputError("Кількість має бути додатним цілим числом.")
        rows, ms = self.model.generate(table, n)
        self.view.message(f"Згенеровано записів: {rows}. Час: {ms:.2f} мс.")

    def search(self):
        queries = self.model.search_list()
        numbers = list(queries)
        idx = convert(self.view.choose("Пошуковий запит:", [queries[k][0] for k in numbers]), "int")
        if idx is None or not 1 <= idx <= len(numbers):
            raise InputError("Немає запиту з таким номером.")
        number = numbers[idx - 1]
        params = {}
        for name, kind, prompt in queries[number][1]:
            value = convert(self.view.ask(prompt), kind)
            if value is None:
                raise InputError("Усі параметри пошуку обов'язкові.")
            params[name] = value
        names, rows, ms = self.model.search(number, params)
        self.view.table(names, rows)
        self.view.message(f"Час виконання запиту: {ms:.2f} мс.")
