import pg8000
import os

# Настройки (те же, что в database.py)
DB_CONF = {"user": "postgres", "password": "1234", "host": "localhost", "port": 5432}
DB_NAME = "coffee_shop_db"


def init():
    try:
        # 1. Создание БД (если нет)
        conn = pg8000.connect(**DB_CONF)
        conn.autocommit = True
        cursor = conn.cursor()

        cursor.execute(f"SELECT 1 FROM pg_database WHERE datname = '{DB_NAME}'")
        if not cursor.fetchone():
            cursor.execute(f"CREATE DATABASE {DB_NAME}")
            print(f"База {DB_NAME} создана.")

        cursor.close()
        conn.close()

        # 2. Создание таблиц и данных
        conn = pg8000.connect(**DB_CONF, database=DB_NAME)
        cursor = conn.cursor()

        for sql_file in ["sql/create_tables.sql", "sql/insert_data.sql"]:
            if os.path.exists(sql_file):
                with open(sql_file, "r", encoding="utf-8") as f:
                    cursor.execute(f.read())
                print(f"Выполнен {sql_file}")

        conn.commit()
        print("База готова!")
    except Exception as e:
        print(f"Ошибка: {e}")


if __name__ == "__main__":
    init()
