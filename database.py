import pg8000
import json
import os
import sys


class CoffeeDatabase:
    def __init__(self):
        if getattr(sys, "frozen", False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))

        self.config_file = os.path.join(base_dir, "settings.json")
        self.load_config()

    def load_config(self):
        if os.path.exists(self.config_file):
            with open(self.config_file, "r") as f:
                self.config = json.load(f)
        else:
            # Дефолтные настройки
            self.config = {
                "db_user": "postgres",
                "db_pass": "1234",
                "db_host": "localhost",
                "db_port": 5432,
                "db_name": "coffee_shop_db",
                "pg_dump_path": "pg_dump",
            }

    def get_connection(self):
        return pg8000.connect(
            user=self.config["db_user"],
            password=self.config["db_pass"],
            host=self.config["db_host"],
            port=int(self.config["db_port"]),
            database=self.config["db_name"],
        )

    def fetch_query(self, sql, params=None):
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            # Если параметров нет, передаем пустой кортеж, чтобы избежать ошибки NoneType
            if params is None:
                cursor.execute(sql)
            else:
                cursor.execute(sql, params)

            data = cursor.fetchall()
            columns = (
                [desc[0] for desc in cursor.description] if cursor.description else []
            )
            return data, columns
        except Exception as e:
            print(f"Ошибка базы данных (SELECT): {e}")
            return [], []
        finally:
            if conn:
                conn.close()

    def execute_query(self, sql, params=None):
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            if params is None:
                cursor.execute(sql)
            else:
                cursor.execute(sql, params)

            conn.commit()
            return True
        except Exception as e:
            print(f"Ошибка базы данных (EXECUTE): {e}")
            return False
        finally:
            if conn:
                conn.close()

    def get_table_columns(self, table_name):
        # Запрашиваем 3 поля: имя, тип данных и можно ли оставлять пустым (is_nullable)
        sql = """
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns 
            WHERE table_name = %s 
            AND column_default IS NULL 
            ORDER BY ordinal_position;
        """
        return self.fetch_query(sql, (table_name,))
