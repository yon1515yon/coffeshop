from datetime import datetime


class ReportService:
    def __init__(self, db_instance):
        self.db = db_instance

    # Задача 1: Отчет по выручке
    def get_revenue_report(self, start_date, end_date):
        sql = """
            SELECT 
                DATE(o.order_date) AS "Дата", 
                COUNT(DISTINCT o.order_id) AS "Кол-во чеков", 
                SUM(od.quantity * od.sell_price) AS "Выручка"
            FROM orders o
            JOIN order_details od ON o.order_id = od.order_id
            WHERE o.order_date::date BETWEEN %s AND %s
            GROUP BY DATE(o.order_date)
            ORDER BY 1
        """
        return self.db.fetch_query(sql, (start_date, end_date))

    # Задача 2: Контроль сроков годности
    def get_expiry_report(self):
        sql = """
            SELECT 
                i.name AS "Ингредиент", 
                sd.prod_date AS "Дата пр-ва",
                i.shelf_life_days AS "Срок (дн)",
                (sd.prod_date + i.shelf_life_days * interval '1 day')::date AS "Годен до",
                -- Считаем разницу в днях между сегодня и датой просрочки
                (sd.prod_date + i.shelf_life_days * interval '1 day')::date - CURRENT_DATE AS "Дней осталось"
            FROM supply_details sd
            JOIN ingredients i ON sd.ingredient_id = i.ingredient_id
            ORDER BY 4 ASC
        """
        return self.db.fetch_query(sql)

    # Задача 3: Эффективность сотрудников
    def get_staff_report(self, start_date, end_date):
        sql = """
            SELECT 
                e.full_name AS "Сотрудник", 
                COUNT(DISTINCT o.order_id) AS "Обслужено чеков", 
                COALESCE(SUM(od.quantity * od.sell_price), 0) AS "Выручка (руб.)"
            FROM employees e
            LEFT JOIN orders o ON e.employee_id = o.employee_id 
                AND o.order_date::date BETWEEN %s AND %s
            LEFT JOIN order_details od ON o.order_id = od.order_id
            GROUP BY e.employee_id, e.full_name
            ORDER BY 3 DESC
        """
        # Сортировка DESC (по убыванию) делает таблицу "рейтинговой"
        return self.db.fetch_query(sql, (start_date, end_date))

    # Задача 4: Популярность меню (Топ продаж)
    def get_top_items_report(self, start_date, end_date):
        sql = """
            WITH sales AS (
                SELECT 
                    mi.title AS item_name, 
                    SUM(od.quantity)::float AS total_qty
                FROM menu_items mi
                JOIN order_details od ON mi.item_id = od.item_id
                JOIN orders o ON od.order_id = o.order_id
                WHERE o.order_date::date BETWEEN %s AND %s
                GROUP BY mi.item_id, mi.title
            ),
            ranked_sales AS (
                SELECT 
                    item_name, 
                    total_qty,
                    -- Используем CAST и 100.0 для точности при больших суммах (900+)
                    SUM(total_qty) OVER (ORDER BY total_qty DESC, item_name) * 100.0 / 
                    NULLIF(SUM(total_qty) OVER (), 0) as cum_pct
                FROM sales
            )
            SELECT 
                item_name AS "Название позиции",
                CASE 
                    WHEN cum_pct <= 70 THEN 'A (Хит)'
                    WHEN cum_pct <= 98 THEN 'B (Средне)'
                    ELSE 'C (Неликвид)'
                END AS "Категория",
                total_qty AS "Продано порций"
            FROM ranked_sales
            ORDER BY total_qty DESC
        """
        return self.db.fetch_query(sql, (start_date, end_date))

    # Задача 5. Анализ эффективности программы лояльности
    def get_loyalty_report(self, start_date, end_date):
        sql = """
            SELECT 
                c.name AS "Клиент",
                c.discount_pct AS "% Скидки",
                COUNT(DISTINCT o.order_id) AS "Всего заказов",
                SUM(od.quantity * mi.price) AS "Сумма без скидки",
                -- Факт выручка берется напрямую из таблицы деталей заказа
                SUM(od.quantity * od.sell_price) AS "Факт. выручка",
                -- Считаем реальную экономию клиента
                ROUND(SUM(od.quantity * mi.price) - SUM(od.quantity * od.sell_price), 2) AS "Предост. скидка"
            FROM customers c
            JOIN orders o ON c.customer_id = o.customer_id
            JOIN order_details od ON o.order_id = od.order_id
            JOIN menu_items mi ON od.item_id = mi.item_id
            WHERE o.order_date::date BETWEEN %s AND %s
            GROUP BY c.customer_id, c.name, c.discount_pct
            ORDER BY 5 DESC
        """
        return self.db.fetch_query(sql, (start_date, end_date))

    # Задача 6. Прогнозирование расхода ингредиентов
    def get_ingredient_consumption_report(self, start_date, end_date):
        sql = """
            SELECT 
                i.name AS "Ингредиент",
                i.unit AS "Ед. изм.",
                -- Считаем: (Кол-во блюд в заказах) * (Кол-во ингредиента в рецепте этого блюда)
                SUM(od.quantity * rd.amount) AS "Теор. расход"
            FROM orders o
            JOIN order_details od ON o.order_id = od.order_id
            JOIN menu_items mi ON od.item_id = mi.item_id
            JOIN recipe r ON mi.item_id = r.item_id
            JOIN recipe_details rd ON r.recipe_id = rd.recipe_id
            JOIN ingredients i ON rd.ingredient_id = i.ingredient_id
            WHERE o.order_date::date BETWEEN %s AND %s
            GROUP BY i.ingredient_id, i.name, i.unit
            ORDER BY 3 DESC
        """
        return self.db.fetch_query(sql, (start_date, end_date))
