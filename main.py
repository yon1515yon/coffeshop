import sys
from PyQt6 import QtWidgets, uic, QtCore, QtGui
from database import CoffeeDatabase
from services.reports import ReportService
from services.excel import ExcelService
from services.order_service import OrderService
import subprocess
import os
import pandas as pd


def resource_path(relative_path):
    try:
        # PyInstaller создает временную папку _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi(resource_path("ui/main_window.ui"), self)
        self.tabWidget.setCurrentIndex(0)

        self.db = CoffeeDatabase()
        self.report_service = ReportService(self.db)
        self.excel_service = ExcelService()
        self.order_service = OrderService(self.db)
        self.table_names_map = {
            "Сотрудники": "employees",
            "Клиенты": "customers",
            "Категории меню": "categories",
            "Позиции меню": "menu_items",
            "Ингредиенты": "ingredients",
            "Поставки": "supplies",
            "Детали поставок": "supply_details",
            "Заказы": "orders",
            "Детали заказов": "order_details",
            "Рецепты": "recipe",
            "Состав рецептов": "recipe_details",
        }

        # Настройка таблиц (запрет редактирования)
        for t in [self.table_dict, self.table_reports, self.table_cart]:
            t.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)

        for table in [
            self.table_cart,
            self.table_dict,
            self.table_supply_staged,
            self.table_reports,
        ]:
            table.setHorizontalScrollBarPolicy(
                QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded
            )
            table.setVerticalScrollBarPolicy(
                QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded
            )
        # Подготовка комбобоксов и календарей
        self.setup_ui_elements()

        self.btn_add_customer = QtWidgets.QPushButton("+ Добавить клиента")
        self.gridLayout_order_info.addWidget(self.btn_add_customer, 1, 2)
        self.btn_add_customer.clicked.connect(self.add_new_customer)

        # Привязка кнопок Аналитики
        self.btn_rep_revenue.clicked.connect(self.handle_revenue_report)
        self.btn_rep_expiry.clicked.connect(self.handle_expiry_report)
        self.btn_rep_staff.clicked.connect(self.handle_staff_report)
        self.btn_rep_items.clicked.connect(self.handle_items_report)
        self.btn_export_excel.clicked.connect(self.handle_export)
        self.btn_rep_loyalty.setText("Лояльность")
        self.btn_rep_loyalty.clicked.connect(self.handle_loyalty_report)
        self.btn_rep_consumption.setText("Расход")
        self.btn_rep_consumption.clicked.connect(self.handle_consumption_report)

        # Привязка кнопок Заказа
        self.btn_add_to_cart.clicked.connect(self.handle_add_to_cart)
        self.btn_save_order.clicked.connect(self.handle_save_order)
        self.btn_remove_from_cart.clicked.connect(self.handle_remove_from_cart)

        # Привязка Справочников
        self.combo_tables.currentTextChanged.connect(self.load_dictionary_data)
        self.btn_add_record.clicked.connect(self.handle_add_record)

        self.btn_export_all.clicked.connect(self.handle_export_full_db)
        self.btn_backup.clicked.connect(self.handle_backup)
        self.btn_delete_record.clicked.connect(self.handle_delete_record)
        self.btn_edit_record.clicked.connect(self.handle_edit_record)

        self.btn_import.clicked.connect(self.handle_import)

        # --- ПРИВЯЗКА ВКЛАДКИ ПОСТАВОК ---
        self.btn_add_to_supply.clicked.connect(self.handle_add_to_supply_list)
        self.btn_save_supply.clicked.connect(self.handle_save_supply)

        # Настройка дат по умолчанию
        self.date_supply.setDate(QtCore.QDate.currentDate())
        self.date_supply_prod.setDate(QtCore.QDate.currentDate())
        self.date_supply.setCalendarPopup(True)
        self.date_supply_prod.setCalendarPopup(True)

        # Настройка таблицы черновика поставки
        self.table_supply_staged.setColumnCount(3)
        self.table_supply_staged.setHorizontalHeaderLabels(
            ["Ингредиент", "Кол-во", "Дата пр-ва"]
        )
        self.table_supply_staged.setEditTriggers(
            QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.tabWidget.currentChanged.connect(self.handle_tab_changed)

        self.load_dictionary_data()
        self.setup_order_combos()

    def handle_backup(self):
        # 1. Проверяем, работает ли pg_dump
        pg_path = self.db.config.get("pg_dump_path", "pg_dump")

        try:
            subprocess.run([pg_path, "--version"], check=True, capture_output=True)
        except:
            # Если не работает, просим пользователя найти pg_dump.exe
            QtWidgets.QMessageBox.information(
                self,
                "Настройка",
                "Утилита pg_dump не найдена. Пожалуйста, укажите путь к ней (обычно в папке bin вашего PostgreSQL).",
            )
            file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
                self, "Найти pg_dump.exe", "C:/", "pg_dump (pg_dump.exe)"
            )
            if file_path:
                self.db.config["pg_dump_path"] = file_path
                with open("settings.json", "w") as f:
                    json.dump(self.db.config, f)
                pg_path = file_path
            else:
                return

        # 2. Делаем сам бэкап
        save_path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Сохранить бэкап", "backup.sql", "SQL Files (*.sql)"
        )
        if save_path:
            env = os.environ.copy()
            env["PGPASSWORD"] = self.db.config["db_pass"]
            try:
                subprocess.run(
                    [
                        pg_path,
                        "-h",
                        self.db.config["db_host"],
                        "-U",
                        self.db.config["db_user"],
                        "-d",
                        self.db.config["db_name"],
                        "-f",
                        save_path,
                    ],
                    env=env,
                    check=True,
                )
                QtWidgets.QMessageBox.information(
                    self, "Успех", "Бэкап успешно создан!"
                )
            except Exception as e:
                QtWidgets.QMessageBox.critical(
                    self, "Ошибка", f"Ошибка при создании бэкапа: {e}"
                )

    def setup_ui_elements(self):
        self.combo_tables.clear()
        self.combo_tables.addItems(self.table_names_map.keys())

        self.date_start.setDate(QtCore.QDate.currentDate().addMonths(-1))
        self.date_end.setDate(QtCore.QDate.currentDate())
        self.date_start.setCalendarPopup(True)
        self.date_end.setCalendarPopup(True)
        # Настройка колонок корзины
        self.table_cart.setColumnCount(3)
        self.table_cart.setHorizontalHeaderLabels(["Товар", "Кол-во", "Цена"])

    def setup_order_combos(self):
        self.combo_order_employee.clear()
        self.combo_order_customer.clear()
        self.combo_order_item.clear()
        for eid, name in self.order_service.get_employees():
            self.combo_order_employee.addItem(name, eid)
        for cid, name, discount in self.order_service.get_customers():
            self.combo_order_customer.addItem(f"{name} ({discount}%)", cid)
        for iid, title, price in self.order_service.get_menu_items():
            self.combo_order_item.addItem(f"{title} ({price} руб.)", (iid, price))
        self.combo_supply_ingredient.clear()
        ings, _ = self.db.fetch_query(
            "SELECT ingredient_id, name FROM ingredients ORDER BY name"
        )
        for iid, name in ings:
            self.combo_supply_ingredient.addItem(name, iid)

    def handle_delete_record(self):
        russian_name = self.combo_tables.currentText()
        table_db = self.table_names_map.get(russian_name)

        row = self.table_dict.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Внимание", "Выделите строку!")
            return

        id_val = self.table_dict.item(row, 0).text()
        id_col = self.table_dict.horizontalHeaderItem(0).text()

        confirm = QtWidgets.QMessageBox.question(
            self, "Удаление", f"Удалить запись {id_val} из таблицы {russian_name}?"
        )
        if confirm == QtWidgets.QMessageBox.StandardButton.Yes:
            if self.db.execute_query(
                f"DELETE FROM {table_db} WHERE {id_col} = %s", (id_val,)
            ):
                self.load_dictionary_data()
                self.setup_order_combos()

    def handle_add_record(self):
        russian_name = self.combo_tables.currentText()
        table_db = self.table_names_map.get(russian_name)
        cols_data, _ = self.db.get_table_columns(table_db)

        if not cols_data:
            QtWidgets.QMessageBox.warning(
                self, "Ошибка", "Не удалось получить структуру таблицы."
            )
            return

        values = []
        col_names = []

        for col_name, data_type, is_nullable in cols_data:
            label = f"Введите {col_name} ({data_type}):"

            # Исправленный выбор диалога ввода под тип данных
            if "integer" in data_type:
                # Ограничиваем диапазон скидки от 0 до 100%
                if col_name == "discount_pct":
                    val, ok = QtWidgets.QInputDialog.getInt(
                        self, f"Таблица {table_db}", label, 0, 0, 100
                    )
                else:
                    val, ok = QtWidgets.QInputDialog.getInt(
                        self, f"Таблица {table_db}", label, 0, -1000000, 1000000
                    )
            elif "numeric" in data_type:
                val, ok = QtWidgets.QInputDialog.getDouble(
                    self, f"Таблица {table_db}", label, 0.0, -1000000, 1000000, 2
                )
            else:
                val, ok = QtWidgets.QInputDialog.getText(
                    self, f"Таблица {table_db}", label
                )

            if not ok:
                return

            # ВАЛИДАЦИЯ: Проверка обязательных (NOT NULL) полей на пустоту
            if is_nullable == "NO" and (val is None or str(val).strip() == ""):
                QtWidgets.QMessageBox.warning(
                    self,
                    "Ошибка валидации",
                    f"Поле '{col_name}' является обязательным и не может быть пустым!",
                )
                return

            # ВАЛИДАЦИЯ: Проверка формата телефона
            if col_name == "phone" and val:
                phone_clean = str(val).strip()
                if phone_clean:
                    allowed_chars = set("0123456789+-() ")
                    if (
                        not set(phone_clean).issubset(allowed_chars)
                        or len(phone_clean) < 5
                    ):
                        QtWidgets.QMessageBox.warning(
                            self,
                            "Ошибка валидации",
                            "Некорректный формат телефона! Допускаются только цифры, +, -, пробелы и круглые скобки.",
                        )
                        return
            values.append(val)
            col_names.append(col_name)

        placeholders = ", ".join(["%s"] * len(values))
        columns_str = ", ".join(col_names)
        sql = f"INSERT INTO {table_db} ({columns_str}) VALUES ({placeholders})"

        if self.db.execute_query(sql, tuple(values)):
            QtWidgets.QMessageBox.information(
                self, "Успех", "Запись успешно добавлена!"
            )
            self.load_dictionary_data()
            self.setup_order_combos()

    # --- ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ---

    def add_new_customer(self):
        name, ok1 = QtWidgets.QInputDialog.getText(self, "Новый клиент", "Имя:")
        if not ok1:
            return
        if not name.strip():
            QtWidgets.QMessageBox.warning(
                self, "Ошибка валидации", "Имя клиента не может быть пустым!"
            )
            return

        phone, ok2 = QtWidgets.QInputDialog.getText(
            self, "Новый клиент", "Телефон (например, +79991234567):"
        )
        if not ok2:
            return

        phone_clean = phone.strip()
        if not phone_clean:
            QtWidgets.QMessageBox.warning(
                self, "Ошибка валидации", "Номер телефона не может быть пустым!"
            )
            return

        # Простая проверка на корректность символов телефона
        allowed_chars = set("0123456789+-() ")
        if not set(phone_clean).issubset(allowed_chars) or len(phone_clean) < 5:
            QtWidgets.QMessageBox.warning(
                self, "Ошибка валидации", "Некорректный формат телефона!"
            )
            return

        self.db.execute_query(
            "INSERT INTO customers (name, phone, discount_pct) VALUES (%s, %s, 0)",
            (name.strip(), phone_clean),
        )
        self.setup_order_combos()
        QtWidgets.QMessageBox.information(self, "Успех", "Клиент добавлен (скидка 0%)!")

    def get_dates(self):
        # Добавляем принудительное форматирование в строку ГГГГ-ММ-ДД
        start = self.date_start.date().toString("yyyy-MM-dd")
        end = self.date_end.date().toString("yyyy-MM-dd")
        return start, end

    def fill_table(
        self,
        widget,
        data,
        cols,
        highlight_expiry=False,
        highlight_abc=False,
        highlight_loyalty=False,
        highlight_blue=False,
    ):
        widget.setColumnCount(len(cols))
        widget.setRowCount(len(data))
        widget.setHorizontalHeaderLabels(cols)

        for i, row in enumerate(data):
            row_color = None
            text_color = None

            # 1. Цвет для Сроков годности (НОВАЯ ЛОГИКА)
            if highlight_expiry and len(row) > 4:
                try:
                    days_left = int(row[4])  # Берем колонку "Дней осталось"
                    if days_left < 0:
                        # Просрочено полностью
                        row_color = QtCore.Qt.GlobalColor.red
                        text_color = QtCore.Qt.GlobalColor.white
                    elif days_left <= 3:
                        # Осталось 3 дня или меньше - ЖЕЛТЫЙ (Внимание)
                        row_color = QtCore.Qt.GlobalColor.yellow
                        text_color = QtCore.Qt.GlobalColor.black
                except:
                    pass

            # 2. Цвет для ABC-анализа (Зеленый / Серый)
            elif highlight_abc and len(row) > 1:
                if "A (Хит)" in str(row[1]):
                    row_color = QtCore.Qt.GlobalColor.darkGreen
                    text_color = QtCore.Qt.GlobalColor.white
                elif "C (Неликвид)" in str(row[1]):
                    row_color = QtCore.Qt.GlobalColor.gray
                    text_color = QtCore.Qt.GlobalColor.white

            # 3. Цвет для Лояльности (Желтый для VIP)
            elif highlight_loyalty and len(row) > 4:
                try:
                    revenue = float(row[4])
                    if revenue > 1000000:
                        row_color = QtCore.Qt.GlobalColor.yellow
                        text_color = QtCore.Qt.GlobalColor.black
                except:
                    pass

            # 4. Цвет для Расхода (Бирюзовый)
            elif highlight_blue:
                row_color = QtCore.Qt.GlobalColor.cyan
                text_color = QtCore.Qt.GlobalColor.black

            # ОДИН цикл для отрисовки всей строки
            for j, val in enumerate(row):
                item = QtWidgets.QTableWidgetItem(str(val))

                # Сбрасываем цвета к настройкам вашей темы
                item.setBackground(QtGui.QBrush())
                item.setForeground(QtGui.QBrush())
                if row_color:
                    item.setBackground(row_color)
                if text_color:
                    item.setForeground(text_color)
                widget.setItem(i, j, item)

        widget.resizeColumnsToContents()

    # --- ЛОГИКА КАССЫ ---

    def handle_add_to_cart(self):
        qty = self.spin_order_qty.value()
        if qty <= 0:
            QtWidgets.QMessageBox.warning(
                self, "Ошибка", "Количество должно быть больше 0!"
            )
            return

        item_data = self.combo_order_item.currentData()
        if not item_data:
            return

        iid, price = item_data
        name = self.combo_order_item.currentText().split(" (")[0]

        row = self.table_cart.rowCount()
        self.table_cart.insertRow(row)
        self.table_cart.setItem(row, 0, QtWidgets.QTableWidgetItem(name))
        self.table_cart.setItem(row, 1, QtWidgets.QTableWidgetItem(str(qty)))
        self.table_cart.setItem(row, 2, QtWidgets.QTableWidgetItem(str(price)))
        self.table_cart.item(row, 0).setData(QtCore.Qt.ItemDataRole.UserRole, iid)

    def handle_export_full_db(self):
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Экспорт всей базы", "Full_Database.xlsx", "Excel (*.xlsx)"
        )
        if path:
            self.excel_service.export_full_database(self.db, path)
            QtWidgets.QMessageBox.information(
                self,
                "Успех",
                "Все таблицы базы данных выгружены в Excel (разные листы)!",
            )

    def handle_save_order(self):
        if self.table_cart.rowCount() == 0:
            return

        eid = self.combo_order_employee.currentData()
        cid = self.combo_order_customer.currentData()

        # УЗНАЕМ СКИДКУ КЛИЕНТА (чтобы расчет в Задаче 5 был верным)
        cust_data, _ = self.db.fetch_query(
            "SELECT discount_pct FROM customers WHERE customer_id = %s", (cid,)
        )
        discount = float(cust_data[0][0]) if cust_data else 0

        items = []
        for r in range(self.table_cart.rowCount()):
            iid = self.table_cart.item(r, 0).data(QtCore.Qt.ItemDataRole.UserRole)
            qty = int(self.table_cart.item(r, 1).text())
            base_price = float(self.table_cart.item(r, 2).text())

            # ВЫЧИСЛЯЕМ ЦЕНУ СО СКИДКОЙ
            sell_price = round(base_price * (1 - discount / 100), 2)
            items.append((iid, qty, sell_price))

        order_id = self.order_service.save_order(eid, cid, items)
        if order_id:
            QtWidgets.QMessageBox.information(
                self, "Успех", f"Заказ №{order_id} оформлен со скидкой {discount}%!"
            )
            self.table_cart.setRowCount(0)
            self.load_dictionary_data()

    # --- ЛОГИКА ОТЧЕТОВ ---
    def handle_consumption_report(self):
        start, end = self.get_dates()
        data, cols = self.report_service.get_ingredient_consumption_report(start, end)
        self.fill_table(self.table_reports, data, cols, highlight_blue=True)

    def handle_revenue_report(self):
        start, end = self.get_dates()
        data, cols = self.report_service.get_revenue_report(start, end)
        self.fill_table(self.table_reports, data, cols)

    def handle_expiry_report(self):
        data, cols = self.report_service.get_expiry_report()
        self.fill_table(self.table_reports, data, cols, highlight_expiry=True)

    def handle_staff_report(self):
        start, end = self.get_dates()
        data, cols = self.report_service.get_staff_report(start, end)
        self.fill_table(self.table_reports, data, cols, highlight_expiry=False)

    def handle_items_report(self):
        start, end = self.get_dates()
        data, cols = self.report_service.get_top_items_report(start, end)
        # Включаем highlight_abc=True
        self.fill_table(self.table_reports, data, cols, highlight_abc=True)

    def handle_loyalty_report(self):
        start, end = self.get_dates()
        data, cols = self.report_service.get_loyalty_report(start, end)
        # Включаем highlight_loyalty=True
        self.fill_table(self.table_reports, data, cols, highlight_loyalty=True)

    def handle_export(self):
        if self.table_reports.rowCount() == 0:
            return
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Сохранить", "report.xlsx", "Excel (*.xlsx)"
        )
        if path:
            self.excel_service.export_table(self.table_reports, path)
            QtWidgets.QMessageBox.information(self, "Успех", "Отчет выгружен!")

    def load_dictionary_data(self):
        russian_name = self.combo_tables.currentText()
        if not russian_name:
            return
        table_name_db = self.table_names_map.get(russian_name)

        data, columns = self.db.fetch_query(f"SELECT * FROM {table_name_db}")
        self.fill_table(self.table_dict, data, columns)

    # --- ЛОГИКА ВКЛАДКИ ПОСТАВОК ---

    def handle_add_to_supply_list(self):
        """Добавляет ингредиент в промежуточную таблицу (черновик поставки)"""
        ing_id = self.combo_supply_ingredient.currentData()
        if not ing_id:
            QtWidgets.QMessageBox.warning(
                self, "Ошибка", "Выберите ингредиент! Список пуст."
            )
            return

        name = self.combo_supply_ingredient.currentText()
        qty = self.spin_supply_qty.value()
        prod_date = self.date_supply_prod.date().toPyDate()

        # Вставляем строку в таблицу на экране
        row = self.table_supply_staged.rowCount()
        self.table_supply_staged.insertRow(row)
        self.table_supply_staged.setItem(row, 0, QtWidgets.QTableWidgetItem(name))
        self.table_supply_staged.setItem(row, 1, QtWidgets.QTableWidgetItem(str(qty)))
        self.table_supply_staged.setItem(
            row, 2, QtWidgets.QTableWidgetItem(str(prod_date))
        )

        # Скрыто сохраняем ID ингредиента в первую ячейку
        self.table_supply_staged.item(row, 0).setData(
            QtCore.Qt.ItemDataRole.UserRole, ing_id
        )

    def handle_save_supply(self):
        """Сохраняет всю накопленную таблицу в базу данных"""
        if self.table_supply_staged.rowCount() == 0:
            QtWidgets.QMessageBox.warning(
                self, "Внимание", "Сначала добавьте ингредиенты в список!"
            )
            return

        supply_date = self.date_supply.date().toPyDate()

        # Собираем данные из таблицы
        items = []
        for r in range(self.table_supply_staged.rowCount()):
            ing_id = self.table_supply_staged.item(r, 0).data(
                QtCore.Qt.ItemDataRole.UserRole
            )
            qty = int(self.table_supply_staged.item(r, 1).text())
            prod_date = self.table_supply_staged.item(r, 2).text()
            items.append((ing_id, qty, prod_date))

        # Вызываем сервис для сохранения
        sid = self.order_service.save_supply(supply_date, items)

        if sid:
            QtWidgets.QMessageBox.information(
                self, "Успех", f"Поставка №{sid} успешно зарегистрирована в системе!"
            )
            self.table_supply_staged.setRowCount(0)  # Очищаем черновик
            self.load_dictionary_data()  # Обновляем справочники, если открыты supplies

    def handle_remove_from_cart(self):
        # Получаем номер текущей выделенной строки
        current_row = self.table_cart.currentRow()

        if current_row < 0:
            QtWidgets.QMessageBox.warning(
                self,
                "Внимание",
                "Выберите в таблице чека позицию, которую нужно удалить!",
            )
            return

        # Удаляем строку из визуальной таблицы
        self.table_cart.removeRow(current_row)

    # --- УНИВЕРСАЛЬНОЕ ИЗМЕНЕНИЕ (Update) ---
    def handle_edit_record(self):
        russian_name = self.combo_tables.currentText()
        table_db = self.table_names_map.get(russian_name)
        row = self.table_dict.currentRow()

        if row < 0:
            QtWidgets.QMessageBox.warning(
                self, "Внимание", "Сначала выделите строку для изменения!"
            )
            return

        id_val = self.table_dict.item(row, 0).text()
        id_col = self.table_dict.horizontalHeaderItem(0).text()

        cols_data, _ = self.db.get_table_columns(table_db)

        update_values = []
        set_clauses = []

        # Исправлено: добавлена переменная is_nullable для распаковки
        for i, (col_name, data_type, is_nullable) in enumerate(cols_data):
            col_idx = -1
            for j in range(self.table_dict.columnCount()):
                if self.table_dict.horizontalHeaderItem(j).text() == col_name:
                    col_idx = j
                    break

            current_val = (
                self.table_dict.item(row, col_idx).text() if col_idx != -1 else ""
            )

            label = f"Измените {col_name} ({data_type}):"

            if "integer" in data_type:
                # Ограничиваем диапазон скидки от 0 до 100%
                if col_name == "discount_pct":
                    val, ok = QtWidgets.QInputDialog.getInt(
                        self,
                        "Редактирование",
                        label,
                        int(float(current_val)) if current_val else 0,
                        0,
                        100,
                    )
                else:
                    val, ok = QtWidgets.QInputDialog.getInt(
                        self,
                        "Редактирование",
                        label,
                        int(float(current_val)) if current_val else 0,
                        -1000000,
                        1000000,
                    )
            elif "numeric" in data_type:
                val, ok = QtWidgets.QInputDialog.getDouble(
                    self,
                    "Редактирование",
                    label,
                    float(current_val) if current_val else 0.0,
                    -1000000,
                    1000000,
                    2,
                )
            else:
                val, ok = QtWidgets.QInputDialog.getText(
                    self, "Редактирование", label, text=str(current_val)
                )

            if not ok:
                return

            # ВАЛИДАЦИЯ: Проверка обязательных (NOT NULL) полей на пустоту
            if is_nullable == "NO" and (val is None or str(val).strip() == ""):
                QtWidgets.QMessageBox.warning(
                    self,
                    "Ошибка валидации",
                    f"Поле '{col_name}' является обязательным и не может быть пустым!",
                )
                return

            # ВАЛИДАЦИЯ: Проверка формата телефона при изменении
            if col_name == "phone" and val:
                phone_clean = str(val).strip()
                if phone_clean:
                    allowed_chars = set("0123456789+-() ")
                    if (
                        not set(phone_clean).issubset(allowed_chars)
                        or len(phone_clean) < 5
                    ):
                        QtWidgets.QMessageBox.warning(
                            self,
                            "Ошибка валидации",
                            "Некорректный формат телефона! Допускаются только цифры, +, -, пробелы и круглые скобки.",
                        )
                        return

            set_clauses.append(f"{col_name} = %s")
            update_values.append(val)

        sql = f"UPDATE {table_db} SET {', '.join(set_clauses)} WHERE {id_col} = %s"
        update_values.append(id_val)

        if self.db.execute_query(sql, tuple(update_values)):
            QtWidgets.QMessageBox.information(
                self, "Успех", "Запись успешно обновлена!"
            )
            self.load_dictionary_data()
            self.setup_order_combos()

    # --- ИМПОРТ ИЗ EXCEL (Import) ---
    def handle_import(self):
        # 1. Спрашиваем пользователя, в какую таблицу импортировать
        russian_tables = list(self.table_names_map.keys())
        table_rus, ok = QtWidgets.QInputDialog.getItem(
            self,
            "Выбор таблицы",
            "В какую таблицу загрузить данные?",
            russian_tables,
            0,
            False,
        )

        if not ok or not table_rus:
            return

        # Получаем английское имя для БД
        table_db = self.table_names_map.get(table_rus)

        # 2. Просим выбрать файл
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, f"Импорт в {table_rus}", "", "Excel Files (*.xlsx *.xls)"
        )
        if not path:
            return

        try:
            # Читаем Excel
            df = pd.read_excel(path)

            # Очистка от пустых строк/столбцов
            df = df.dropna(how="all").dropna(axis=1, how="all")

            # Заменяем NaN на пустые строки для корректного SQL
            df = df.fillna("")

            success_count = 0
            fail_count = 0
            error_details = []

            for index, row in df.iterrows():
                data_dict = row.to_dict()

                # Убираем поля, которые не заполнены (чтобы сработали DEFAULT в базе)
                data_dict = {k: v for k, v in data_dict.items() if v != ""}

                if not data_dict:
                    continue

                cols = ", ".join(data_dict.keys())
                placeholders = ", ".join(["%s"] * len(data_dict))
                values = tuple(data_dict.values())

                sql = f"INSERT INTO {table_db} ({cols}) VALUES ({placeholders})"

                if self.db.execute_query(sql, values):
                    success_count += 1
                else:
                    fail_count += 1
                    error_details.append(
                        f"Строка {index+2}"
                    )  # +2 т.к. заголовок и индекс 0

            # 3. Итоговое сообщение
            if success_count > 0:
                QtWidgets.QMessageBox.information(
                    self,
                    "Импорт завершен",
                    f"Результат импорта в '{table_rus}':\n"
                    f"✅ Успешно: {success_count}\n"
                    f"❌ Ошибок: {fail_count}",
                )
                self.setup_order_combos()
                # Если мы сейчас смотрим на эту же таблицу, обновляем её визуально
                if self.combo_tables.currentText() == table_rus:
                    self.load_dictionary_data()
            else:
                QtWidgets.QMessageBox.warning(
                    self,
                    "Ошибка импорта",
                    f"Данные не загружены. Убедитесь, что заголовки в Excel "
                    f"совпадают с полями таблицы '{table_db}'",
                )

        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self, "Критическая ошибка", f"Ошибка чтения файла:\n{e}"
            )

    def handle_tab_changed(self, index):
        # Если переключились на вкладку "Касса" (0) или "Поставки" (2), обновляем выпадающие списки из БД
        if index in [0, 2]:
            self.setup_order_combos()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
