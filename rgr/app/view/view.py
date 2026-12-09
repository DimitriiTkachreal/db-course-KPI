"""View: консольне введення і виведення. Не звертається до БД."""

MAIN_MENU = [
    ("1", "Перегляд таблиці"),
    ("2", "Внесення запису"),
    ("3", "Редагування запису"),
    ("4", "Вилучення запису"),
    ("5", "Генерація псевдовипадкових даних"),
    ("6", "Пошук"),
    ("0", "Вихід"),
]

MAX_ROWS_SHOWN = 20


class View:
    @staticmethod
    def main_menu():
        print("\n===== Онлайн-магазин електроніки =====")
        for key, title in MAIN_MENU:
            print(f"{key}. {title}")
        return input("Оберіть пункт: ").strip()

    @staticmethod
    def choose(title, options):
        print(f"\n{title}")
        for i, opt in enumerate(options, 1):
            print(f"{i}. {opt}")
        return input("Номер: ").strip()

    @staticmethod
    def ask(prompt):
        return input(f"{prompt}: ").strip()

    @staticmethod
    def pause():
        input("Натисніть Enter для повернення в меню...")

    @staticmethod
    def message(text):
        print(text)

    @staticmethod
    def error(text):
        print(f"Помилка: {text}")

    @staticmethod
    def table(names, rows, total=None):
        if not rows:
            print("Записів не знайдено.")
            return
        shown = rows[:MAX_ROWS_SHOWN]
        cells = [[str(v) for v in r] for r in shown]
        widths = [max(len(n), *(len(r[i]) for r in cells)) for i, n in enumerate(names)]
        line = "+".join("-" * (w + 2) for w in widths)
        print(line)
        print("|".join(f" {n:<{w}} " for n, w in zip(names, widths)))
        print(line)
        for r in cells:
            print("|".join(f" {v:<{w}} " for v, w in zip(r, widths)))
        print(line)
        count = total if total is not None else len(rows)
        print(f"Показано {len(shown)} з {count} рядків.")
