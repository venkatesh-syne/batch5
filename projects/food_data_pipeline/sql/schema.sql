CREATE DATABASE IF NOT EXISTS food_orders;
USE food_orders;

-- Dimension tables: one row per customer, restaurant, or menu item.
CREATE TABLE IF NOT EXISTS customers (
    customer_id BIGINT PRIMARY KEY,
    customer_name VARCHAR(120) NOT NULL,
    email VARCHAR(180),
    city VARCHAR(80),
    signup_date DATE
);

CREATE TABLE IF NOT EXISTS restaurants (
    restaurant_id BIGINT PRIMARY KEY,
    restaurant_name VARCHAR(120) NOT NULL,
    city VARCHAR(80),
    cuisine VARCHAR(80)
);

CREATE TABLE IF NOT EXISTS menu_items (
    menu_item_id BIGINT PRIMARY KEY,
    restaurant_id BIGINT NOT NULL,
    item_name VARCHAR(120) NOT NULL,
    category VARCHAR(80) NOT NULL,
    list_price DECIMAL(10, 2) NOT NULL,
    is_vegetarian BOOLEAN NOT NULL,
    FOREIGN KEY (restaurant_id) REFERENCES restaurants(restaurant_id)
);

-- Fact table: each row represents one purchased menu item.
CREATE TABLE IF NOT EXISTS orders (
    order_id BIGINT PRIMARY KEY,
    customer_id BIGINT NOT NULL,
    restaurant_id BIGINT NOT NULL,
    menu_item_id BIGINT NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    order_date DATE NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (restaurant_id) REFERENCES restaurants(restaurant_id),
    FOREIGN KEY (menu_item_id) REFERENCES menu_items(menu_item_id)
);

-- Denormalized destination populated by the pipeline after its joins.
CREATE TABLE IF NOT EXISTS order_analytics (
    order_id BIGINT PRIMARY KEY,
    customer_id BIGINT NOT NULL,
    customer_name VARCHAR(120) NOT NULL,
    customer_email VARCHAR(180),
    customer_city VARCHAR(80),
    restaurant_id BIGINT NOT NULL,
    restaurant VARCHAR(120) NOT NULL,
    restaurant_city VARCHAR(80),
    cuisine VARCHAR(80),
    menu_item_id BIGINT NOT NULL,
    item VARCHAR(120) NOT NULL,
    category VARCHAR(80) NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    order_date DATE NOT NULL,
    total_amount DECIMAL(12, 2) NOT NULL
);
