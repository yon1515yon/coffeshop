class OrderService:
    def __init__(self, db_instance):
        self.db = db_instance

    def get_employees(self):
        data, _ = self.db.fetch_query("SELECT employee_id, full_name FROM employees")
        return data

    def get_customers(self):
        data, _ = self.db.fetch_query(
            "SELECT customer_id, name, discount_pct FROM customers"
        )
        return data

    def get_ingredients(self):
        data, _ = self.db.fetch_query(
            "SELECT ingredient_id, name FROM ingredients ORDER BY name"
        )
        return data

    def get_menu_items(self):
        data, _ = self.db.fetch_query("SELECT item_id, title, price FROM menu_items")
        return data

    def save_order(self, employee_id, customer_id, cart_items):
        conn = None
        try:
            # Открываем ОДНО соединение для всей транзакции
            conn = self.db.get_connection()
            cursor = conn.cursor()

            # 1. Создаем запись в orders и получаем ID
            sql_order = "INSERT INTO orders (customer_id, employee_id) VALUES (%s, %s) RETURNING order_id"
            cursor.execute(sql_order, (customer_id, employee_id))
            order_id = cursor.fetchone()[0]

            # 2. Добавляем все товары из корзины, используя этот же курсор
            for item_id, qty, price in cart_items:
                sql_detail = "INSERT INTO order_details (order_id, item_id, quantity, sell_price) VALUES (%s, %s, %s, %s)"
                cursor.execute(sql_detail, (order_id, item_id, qty, price))

            # 3. Фиксируем всё сразу
            conn.commit()
            return order_id
        except Exception as e:
            if conn:
                conn.rollback()  # Если ошибка - отменяем всё
            print(f"Критическая ошибка сохранения заказа: {e}")
            return None
        finally:
            if conn:
                conn.close()

    def save_supply(self, supply_date, items):
        """
        items - список кортежей (ingredient_id, quantity, prod_date)
        """
        conn = None
        try:
            conn = self.db.get_connection()
            cursor = conn.cursor()

            # 1. Создаем заголовок поставки
            sql_supply = (
                "INSERT INTO supplies (supply_date) VALUES (%s) RETURNING supply_id"
            )
            cursor.execute(sql_supply, (supply_date,))
            supply_id = cursor.fetchone()[0]

            # 2. Добавляем детали (ингредиенты) в supply_details
            for ing_id, qty, prod_date in items:
                sql_detail = """
                    INSERT INTO supply_details (supply_id, ingredient_id, quantity, prod_date) 
                    VALUES (%s, %s, %s, %s)
                """
                cursor.execute(sql_detail, (supply_id, ing_id, qty, prod_date))

            conn.commit()
            return supply_id
        except Exception as e:
            if conn:
                conn.rollback()
            print(f"Ошибка сохранения поставки: {e}")
            return None
        finally:
            if conn:
                conn.close()
