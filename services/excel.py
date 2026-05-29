import pandas as pd


class ExcelService:
    @staticmethod
    def export_table(table_widget, file_path):
        # Метод для текущей таблицы на экране (остается как был)
        column_count = table_widget.columnCount()
        row_count = table_widget.rowCount()
        headers = [
            table_widget.horizontalHeaderItem(i).text() for i in range(column_count)
        ]
        data = [
            [
                (
                    table_widget.item(row, col).text()
                    if table_widget.item(row, col)
                    else ""
                )
                for col in range(column_count)
            ]
            for row in range(row_count)
        ]
        pd.DataFrame(data, columns=headers).to_excel(file_path, index=False)

    @staticmethod
    def export_full_database(db_instance, file_path):
        # Метод для выгрузки ВСЕЙ базы в один файл
        tables = [
            "employees",
            "customers",
            "categories",
            "menu_items",
            "ingredients",
            "supplies",
            "orders",
            "recipe",
            "recipe_details",
            "order_details",
        ]

        with pd.ExcelWriter(file_path) as writer:
            for table in tables:
                data, cols = db_instance.fetch_query(f"SELECT * FROM {table}")
                df = pd.DataFrame(data, columns=cols)
                df.to_excel(writer, sheet_name=table, index=False)
