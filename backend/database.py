"""Подключение к SQLite и отдельная сессия для каждого запроса."""
import os
from pathlib import Path

from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import declarative_base, sessionmaker

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)
# В тестах через переменную окружения подключаем отдельный файл SQLite.
DATABASE_URL = os.getenv("PIZZA_DATABASE_URL", f"sqlite:///{DATA_DIR / 'pizza.db'}")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


@event.listens_for(engine, "connect")
def enable_foreign_keys(connection, record):
    # SQLite проверяет, существуют ли заказы и пиццы, на которые ссылаются позиции.
    connection.execute("PRAGMA foreign_keys=ON")


def upgrade_database():
    """Добавляем недостающие столбцы и заполняем старые цены."""
    with engine.begin() as connection:
        inspector = inspect(connection)
        order_columns = {column["name"] for column in inspector.get_columns("order_items")}
        if "second_pizza_id" not in order_columns:
            connection.exec_driver_sql(
                "ALTER TABLE order_items ADD COLUMN second_pizza_id INTEGER REFERENCES pizzas(id)"
            )
        pizza_columns = {column["name"] for column in inspector.get_columns("pizzas")}
        for name in ("price_30", "price_35"):
            if name not in pizza_columns:
                connection.exec_driver_sql(f"ALTER TABLE pizzas ADD COLUMN {name} INTEGER")
        # Заполняем только пропуски, чтобы сохранить цены, заданные в админке.
        connection.exec_driver_sql("UPDATE pizzas SET price_30 = price + 150 WHERE price_30 IS NULL")
        connection.exec_driver_sql("UPDATE pizzas SET price_35 = price + 300 WHERE price_35 IS NULL")


def get_db():
    # Depends получает сессию через yield. Блок with закроет её после запроса.
    with SessionLocal() as db:
        yield db
