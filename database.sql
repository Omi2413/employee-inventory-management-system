CREATE DATABASE IF NOT EXISTS employee_inventory;
USE employee_inventory;
CREATE TABLE IF NOT EXISTS employees (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    department VARCHAR(100) NOT NULL,
    role VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS inventory (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_name VARCHAR(150) NOT NULL,
    category VARCHAR(100) NOT NULL,
    quantity INT NOT NULL DEFAULT 0,
    unit_price DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
INSERT IGNORE INTO employees (name, email, department, role, phone) VALUES
('Tony Stark', 'tony@example.com', 'Engineering', 'Mechanic', '0000000000'),
('Victor Doom', 'doom@example.com', 'Operations', 'Operations Executive', '0000000000');
INSERT INTO inventory (product_name, category, quantity, unit_price) VALUES
('Wireless Keyboard', 'IT Accessories', 25, 1299.00),
('USB-C Hub', 'IT Accessories', 18, 1799.00);