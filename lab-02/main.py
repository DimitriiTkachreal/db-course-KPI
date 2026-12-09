"""Точка входу: створення Model (SQLAlchemy ORM), View, Controller і запуск меню."""

import os
import sys

from dotenv import load_dotenv
from sqlalchemy import URL

from app.controller.controller import Controller
from app.model.model import Model, ModelError
from app.view.view import View


def db_url():
    load_dotenv()
    return URL.create(
        "postgresql+psycopg",
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "postgres"),
        username=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )


def main():
    view = View()
    try:
        model = Model(db_url())
    except ModelError as e:
        view.error(str(e))
        sys.exit(1)
    try:
        Controller(model, view).run()
    finally:
        model.close()


if __name__ == "__main__":
    main()
