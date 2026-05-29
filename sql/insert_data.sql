-- Очистка таблиц
TRUNCATE TABLE categories, employees, customers, ingredients, supplies, menu_items, recipe, orders, recipe_details, order_details, supply_details CASCADE;

-- 1. Заполняем справочники
INSERT INTO categories (category_name) VALUES 
('Кофе классика'), ('Авторские напитки'), ('Выпечка');

INSERT INTO employees (full_name, position) VALUES 
('Иванов Иван', 'Старший бариста'), 
('Петрова Анна', 'Бариста-кассир');

INSERT INTO customers (phone, name, discount_pct) VALUES 
(NULL, 'Гость без карты', 0),
('+79991234567', 'Алексей', 10), 
('+79009876543', 'Мария', 5);

INSERT INTO ingredients (name, unit, shelf_life_days) VALUES 
('Зерно Эфиопия', 'кг', 180),
('Зерно Бразилия', 'кг', 180),
('Молоко 3.2%', 'л', 7),
('Кокосовое молоко', 'л', 180),
('Сироп Карамель', 'л', 365),
('Сахар', 'кг', 730),
('Стакан 300мл', 'шт', 9999),
('Стакан 400мл', 'шт', 9999),
('Крышка', 'шт', 9999),
('Круассан зам.', 'шт', 30);

-- 2. Заполняем меню
INSERT INTO menu_items (category_id, title, price) VALUES 
(1, 'Капучино 300мл', 180.00), -- ID 1
(1, 'Эспрессо', 120.00),        -- ID 2
(2, 'Карамельный Раф', 250.00),-- ID 3
(3, 'Круассан классический', 150.00); -- ID 4

-- 3. ЗАПОЛНЯЕМ РЕЦЕПТЫ (Без этого не работает отчет "Расход")
-- Привязываем рецепты к товарам из меню
INSERT INTO recipe (item_id, volume_ml, description) VALUES 
(1, 300, 'Классика с молоком'),
(2, 30, 'Крепкий черный кофе'),
(3, 400, 'Сладкий кофейный напиток'),
(4, NULL, 'Разморозка и выпекание');

-- Заполняем состав рецептов (количество ингредиентов на 1 порцию)
-- Допустим: Капучино (ID 1) требует 0.02кг зерна и 0.2л молока
INSERT INTO recipe_details (recipe_id, ingredient_id, amount) VALUES 
(1, 1, 0.02), (1, 2, 0.2),  -- Для Капучино
(2, 1, 0.01),               -- Для Эспрессо
(3, 1, 0.02), (3, 2, 0.25), (3, 3, 0.03), -- Для Рафа
(4, 4, 1.0);                -- Для Круассана

-- 4. ПОСТАВКИ (С разбросом дат для проверки цветов: Красный/Желтый/Зеленый)
INSERT INTO supplies (supply_date) VALUES (CURRENT_DATE);

INSERT INTO supply_details (supply_id, ingredient_id, quantity, prod_date) VALUES 
-- Просрочено (КРАСНЫЙ): произведено 10 дней назад + 7 дней срок < сегодня
(1, 2, 5, CURRENT_DATE - INTERVAL '10 days'), 
-- Почти просрочено (ЖЕЛТЫЙ): срок выйдет через 2 дня
(1, 2, 10, CURRENT_DATE - INTERVAL '5 days'), 
-- Свежее (ЗЕЛЕНЫЙ)
(1, 1, 10, CURRENT_DATE - INTERVAL '1 day'),
(1, 3, 2, CURRENT_DATE - INTERVAL '5 days');

-- 5. ИМИТИРУЕМ ЗАКАЗЫ (С учетом скидок для отчета "Лояльность")
-- Заказ 1: Алексей (Скидка 10%). 180 -> 162 руб, 150 -> 135 руб.
INSERT INTO order_details (order_id, item_id, quantity, sell_price) VALUES 
(1, 1, 1, 162.00), 
(1, 4, 1, 135.00);

-- Заказ 2: Гость (Скидка 0%). Цена как в меню.
INSERT INTO orders (customer_id, employee_id, order_date) VALUES (3, 2, CURRENT_TIMESTAMP - INTERVAL '1 hour');
INSERT INTO order_details (order_id, item_id, quantity, sell_price) VALUES 
(2, 2, 2, 120.00);

-- Заказ 3: Мария (Скидка 5%). 250 -> 237.50 руб.
INSERT INTO orders (customer_id, employee_id, order_date) VALUES (2, 1, CURRENT_TIMESTAMP);
INSERT INTO order_details (order_id, item_id, quantity, sell_price) VALUES 
(3, 3, 1, 237.50);