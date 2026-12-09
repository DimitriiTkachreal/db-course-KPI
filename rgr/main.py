"""Точка входу: створення Model, View, Controller і запуск меню."""

import os
import sys

from dotenv import load_dotenv
from psycopg.conninfo import make_conninfo

from app.controller.controller import Controller
from app.model.model import Model, ModelError
from app.view.view import View


def conninfo():
    load_dotenv()
    return make_conninfo(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "postgres"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )


def main():
    view = View()
    try:
        model = Model(conninfo())
    except ModelError as e:
        view.error(str(e))
        sys.exit(1)
    try:
        Controller(model, view).run()
    finally:
        model.close()


if __name__ == "__main__":
    main()
