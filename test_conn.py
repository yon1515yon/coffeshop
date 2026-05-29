import pg8000

try:
    conn = pg8000.connect(
        user="postgres",
        password="1234",
        host="localhost",
        port=5432,
        database="coffee_shop_db",
    )
    cursor = conn.cursor()
    cursor.execute("SELECT current_database();")
    print(f"УСПЕХ! Вы подключены к: {cursor.fetchone()[0]}")
    conn.close()
except Exception as e:
    print(f"ОШИБКА ПОДКЛЮЧЕНИЯ: {e}")
    print(
        "Проверьте: 1. Запущен ли PostgreSQL. 2. Верен ли пароль (123 или 1234?). 3. Создана ли база coffee_shop_db."
    )
