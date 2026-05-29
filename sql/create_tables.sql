-- Очистка старой структуры перед созданием новой
DROP TABLE IF EXISTS supply_details CASCADE;
DROP TABLE IF EXISTS order_details CASCADE;
DROP TABLE IF EXISTS recipe_details CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS recipe CASCADE;
DROP TABLE IF EXISTS menu_items CASCADE;
DROP TABLE IF EXISTS supplies CASCADE;
DROP TABLE IF EXISTS ingredients CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS employees CASCADE;
DROP TABLE IF EXISTS categories CASCADE;

-- ======================================================================
-- 1. СПРАВОЧНИКИ (Таблицы без внешних ключей)
-- ======================================================================

-- Категории меню
CREATE TABLE categories (
    category_id SERIAL PRIMARY KEY,
    category_name VARCHAR(50) NOT NULL
);

-- Сотрудники
CREATE TABLE employees (
    employee_id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    position VARCHAR(50) NOT NULL
);

-- Клиенты (гости)
CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY,
    phone VARCHAR(20),
    name VARCHAR(100) NOT NULL,
    discount_pct INTEGER DEFAULT 0
);

-- Ингредиенты на складе
CREATE TABLE ingredients (
    ingredient_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    unit VARCHAR(20) NOT NULL,
    shelf_life_days INTEGER NOT NULL
);

-- Таблица поставок (документ поступления)
CREATE TABLE supplies (
    supply_id SERIAL PRIMARY KEY,
    supply_date DATE NOT NULL
);


-- ======================================================================
-- 2. СВЯЗАННЫЕ СПРАВОЧНИКИ И ДОКУМЕНТЫ (Таблицы с 1-2 внешними ключами)
-- ======================================================================

-- Позиции меню (ссылается на категории)
CREATE TABLE menu_items (
    item_id SERIAL PRIMARY KEY,
    category_id INTEGER REFERENCES categories(category_id) ON DELETE SET NULL,
    title VARCHAR(100) NOT NULL,
    price NUMERIC(10, 2) NOT NULL
);

-- Рецепты (тех. карты для позиций меню)
CREATE TABLE recipe (
    recipe_id SERIAL PRIMARY KEY,
    item_id INTEGER REFERENCES menu_items(item_id) ON DELETE CASCADE,
    volume_ml INTEGER,
    description TEXT
);

-- Заказы (чеки)
CREATE TABLE orders (
    order_id SERIAL PRIMARY KEY,
    customer_id INTEGER REFERENCES customers(customer_id) ON DELETE SET NULL,
    employee_id INTEGER REFERENCES employees(employee_id) ON DELETE SET NULL,
    order_date TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);


-- ======================================================================
-- 3. ТАБЛИЦЫ ДЕТАЛИЗАЦИИ (Составы документов / связи Множества-ко-Множеству)
-- ======================================================================

-- Состав рецепта (какие ингредиенты нужны для конкретного рецепта)
CREATE TABLE recipe_details (
    record_id SERIAL PRIMARY KEY,
    recipe_id INTEGER REFERENCES recipe(recipe_id) ON DELETE CASCADE,
    ingredient_id INTEGER REFERENCES ingredients(ingredient_id) ON DELETE RESTRICT,
    amount NUMERIC(10, 2) NOT NULL
);

-- Состав заказа (какие блюда внутри чека)
CREATE TABLE order_details (
    detail_id SERIAL PRIMARY KEY,
    order_id INTEGER REFERENCES orders(order_id) ON DELETE CASCADE,
    item_id INTEGER REFERENCES menu_items(item_id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL,
    sell_price NUMERIC(10, 2) NOT NULL
);

-- Детали поставки (какие ингредиенты пришли и когда произведены)
CREATE TABLE supply_details (
    record_id SERIAL PRIMARY KEY,
    supply_id INTEGER REFERENCES supplies(supply_id) ON DELETE CASCADE,
    ingredient_id INTEGER REFERENCES ingredients(ingredient_id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL,
    prod_date DATE NOT NULL
);