-- Creation of HRMS2 Database and Setting it as Active
CREATE DATABASE HRMS3;
USE HRMS3;

-- Creation of Tables and their Relationships
-- Locations Table
CREATE TABLE locations (
    location_id INT AUTO_INCREMENT PRIMARY KEY,
    city VARCHAR(255) NOT NULL,
    address VARCHAR(255) NOT NULL
);
INSERT INTO locations (city, address) VALUES ('Cardiff', 'City Center');
INSERT INTO locations (city, address) VALUES ('Bristol', 'City Center');

-- Users Table with Foreign Key Reference to Locations
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    location_id INT,
    username VARCHAR(255) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role ENUM('Admin', 'Kitchen Staff', 'HR Director', 'Restaurant Manager') NOT NULL,
    FOREIGN KEY (location_id) REFERENCES locations(location_id) ON DELETE SET NULL
);

-- Reservations Table with Foreign Key References to  Locations
CREATE TABLE reservations (
    reservation_id INT AUTO_INCREMENT PRIMARY KEY,
    reservation_end_time DATETIME,
    reservation_start_time DATETIME,
    name VARCHAR(255),
    location_id INT,
    number_of_guests INT NOT NULL,
    status ENUM('Reserved', 'Cancelled') NOT NULL,
    table_number INT NOT NULL,
    email VARCHAR(255) NOT NULL,
    FOREIGN KEY (location_id) REFERENCES locations(location_id)
);

-- Ingredients Table
CREATE TABLE ingredients (
    ingredient_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    unit VARCHAR(50)
);

-- Branch Ingredients Table with Foreign Key References to Ingredients and Locations
CREATE TABLE branch_ingredients (
    ingredient_id INT,
    location_id INT,
    quantity_in_stock DECIMAL(10,2) NOT NULL,
    reorder_level DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (ingredient_id, location_id),
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id),
    FOREIGN KEY (location_id) REFERENCES locations(location_id) ON DELETE RESTRICT
);

-- Categories Table
CREATE TABLE categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) UNIQUE NOT NULL
);

-- Menu Items Table with Foreign Key Reference to Categories and Locations
CREATE TABLE menu_items (
    item_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    category_name VARCHAR(255) NOT NULL,
    image_path VARCHAR(255),
    price DECIMAL(10, 2),
    small_price DECIMAL(10, 2),
    medium_price DECIMAL(10, 2),
    large_price DECIMAL(10, 2),
    location_id INT,
    CONSTRAINT fk_category FOREIGN KEY (category_name) REFERENCES categories(name),
    CONSTRAINT fk_location FOREIGN KEY (location_id) REFERENCES locations(location_id)
);

-- Menu Item Ingredients Table with Foreign Key References to Menu Items and Ingredients
CREATE TABLE menu_item_ingredients (
    item_id INT,
    ingredient_id INT,
    small_quantity DECIMAL(10,2),
    medium_quantity DECIMAL(10,2),
    large_quantity DECIMAL(10,2),
    PRIMARY KEY (item_id, ingredient_id),
    FOREIGN KEY (item_id) REFERENCES menu_items(item_id),
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id)
);

-- Discounts Table
CREATE TABLE discounts (
    discount_id INT AUTO_INCREMENT PRIMARY KEY,
    discount_code VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    discount_percent DECIMAL(5, 2) NOT NULL,
    start_date DATETIME,
    end_date DATETIME,
    status ENUM('active', 'inactive') NOT NULL DEFAULT 'active'
);
CREATE TABLE customers (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_name VARCHAR(255),
    email VARCHAR(255) UNIQUE NOT NULL,
    points INT DEFAULT 0
);
-- Orders Table with Foreign Key Reference to Locations
CREATE TABLE orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_name VARCHAR(255) NOT NULL,
    customer_email VARCHAR(255) NOT NULL,
    order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    status ENUM('Placed', 'Pending', 'Preparing','Completed', 'Cancelled') NOT NULL,
    total_price DECIMAL(10, 2),
    payment_status ENUM('Paid', 'Pending', 'Failed') NOT NULL,
    payment_method VARCHAR(50),
    location_id INT,
    start_preparation_time DATETIME DEFAULT NULL,
    end_preparation_time DATETIME DEFAULT NULL,
    estimated_completion_time DATETIME DEFAULT NULL,
    FOREIGN KEY (location_id) REFERENCES locations(location_id),
    customer_id INT,
    CONSTRAINT fk_customer_id FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- Order Details Table with Foreign Key References to Orders and Menu Items
CREATE TABLE order_details (
    detail_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    item_id INT NOT NULL,
    quantity INT NOT NULL,
    item_price DECIMAL(10, 2) NOT NULL,
    size ENUM('small', 'medium', 'large') NULL,
    CONSTRAINT fk_order FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    CONSTRAINT fk_item FOREIGN KEY (item_id) REFERENCES menu_items(item_id)
)


CREATE TABLE feedback (
    feedback_number INT AUTO_INCREMENT PRIMARY KEY,
    feedback TEXT NOT NULL,
    email VARCHAR(255) NOT NULL,
    customer_id INT,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

INSERT INTO categories (name)
VALUES
    ('Pizza'),
    ('sides'),
    ('drinks'),
    ('starters'),
    ('desserts');


INSERT INTO ingredients (name, unit) VALUES 
('Dough', 'g'),
('Tomato Sauce', 'ml'),
('Mozzarella Cheese', 'g'),
('Pepperoni', 'g'),
('Chicken Breast', 'g'),
('Green Peppers', 'g'),
('Red Onions', 'g'),
('Mushrooms', 'g'),
('Bell Peppers', 'g'),
('Tomatoes', 'g'),
('Olives', 'g'),
('BBQ Sauce', 'ml'),
('Spicy Ground Beef', 'g'),
('Jalapeños', 'g'),
('Hot Sauce', 'ml'),
('Chicken Tikka', 'g'),
('Cheddar Cheese', 'g'),
('Aromatic Spices', 'g'),
('Buffalo Sauce', 'ml'),                
('BBQ Sauce', 'ml'),                    
('Marinara Sauce', 'ml'),               
('Cabbage', 'g'),                       
('Carrots', 'g'),                       
('Cream', 'ml'),                        
('Potatoes', 'g'),                     
('Batter', 'g'),                        
('Chocolate', 'g'),                     
('Ice Cream', 'ml'),                    
('Cream Cheese', 'g'),                  
('Ladyfingers', 'g'),                   
('Espresso', 'ml'),                    
('Mascarpone', 'g'),                    
('Lemon', 'g'),                         
('Tea Leaves', 'g');                 

INSERT INTO branch_ingredients (ingredient_id, location_id, quantity_in_stock, reorder_level) VALUES 
(1, 1, 1500.00, 750.00),
(2, 1, 800.00, 400.00),
(3, 1, 1200.00, 600.00),
(4, 1, 700.00, 350.00),
(5, 1, 900.00, 450.00),
(6, 1, 300.00, 150.00),
(7, 1, 300.00, 150.00),
(8, 1, 300.00, 150.00),
(9, 1, 300.00, 150.00),
(10, 1, 500.00, 250.00),
(11, 1, 300.00, 150.00),
(12, 1, 600.00, 300.00),
(13, 1, 800.00, 400.00),
(14, 1, 200.00, 100.00),
(15, 1, 300.00, 150.00),
(16, 1, 900.00, 450.00),
(17, 1, 1100.00, 550.00),
(19, 1, 500.00, 250.00), 
(20, 1, 500.00, 250.00), 
(21, 1, 500.00, 250.00), 
(22, 1, 500.00, 250.00), 
(23, 1, 500.00, 250.00),  
(24, 1, 500.00, 250.00),  
(25, 1, 300.00, 150.00),  
(26, 1, 200.00, 100.00),  
(27, 1, 200.00, 100.00),  
(28, 1, 1000.00, 500.00), 
(29, 1, 300.00, 150.00),  
(30, 1, 200.00, 100.00),  
(31, 1, 300.00, 150.00),  
(32, 1, 200.00, 100.00),  
(33, 1, 150.00, 75.00),   
(34, 1, 100.00, 50.00),
(18, 1, 100.00, 50.00),
(1, 2, 1500.00, 750.00),
(2, 2, 800.00, 400.00),
(3, 2, 1200.00, 600.00),
(4, 2, 700.00, 350.00),
(5, 2, 900.00, 450.00),
(6, 2, 300.00, 150.00),
(7, 2, 300.00, 150.00),
(8, 2, 300.00, 150.00),
(9, 2, 300.00, 150.00),
(10, 2, 500.00, 250.00),
(11, 2, 300.00, 150.00),
(12, 2, 600.00, 300.00),
(13, 2, 800.00, 400.00),
(14, 2, 200.00, 100.00),
(15, 2, 300.00, 150.00),
(16, 2, 900.00, 450.00),
(17, 2, 1100.00, 550.00),
(18, 2, 100.00, 50.00),  
(19, 2, 500.00, 250.00), 
(20, 2, 500.00, 250.00), 
(21, 2, 500.00, 250.00), 
(22, 2, 500.00, 250.00), 
(23, 2, 500.00, 250.00),  
(24, 2, 500.00, 250.00),  
(25, 2, 300.00, 150.00),  
(26, 2, 200.00, 100.00),  
(27, 2, 200.00, 100.00),  
(28, 2, 1000.00, 500.00), 
(29, 2, 300.00, 150.00),  
(30, 2, 200.00, 100.00),  
(31, 2, 300.00, 150.00),  
(32, 2, 200.00, 100.00),  
(33, 2, 150.00, 75.00),   
(34, 2, 100.00, 50.00);

INSERT INTO menu_items (name, description, category_name, small_price, medium_price, large_price, image_path)
VALUES
('Margherita Pizza', 'Classic Margherita with homemade tomato sauce and mozzarella cheese.', 'Pizza', 6.49, 8.99, 10.99, '/SDGP1/static/Margherita Pizza.jpeg'),
('Pepperoni Pizza', 'Beef pepperoni with homemade tomato sauce and mozzarella cheese.', 'Pizza', 7.99, 9.99, 11.99, '/SDGP1/static/Pepperoni Pizza.jpg'),
('Chicken Supreme Pizza', 'A delicious mix of chicken, green peppers, Red onions, mushrooms, and a blend of mozzarella and cheddar cheese on a tomato base.', 'Pizza', 8.49, 10.49, 12.49, '/SDGP1/static/Chicken Supreme Pizza.jpg'),
('Veggie Pizza', 'Bell peppers, onions, mushrooms, tomatoes, and olives with homemade tomato sauce and mozzarella.', 'Pizza', 7.49, 9.49, 11.49, '/SDGP1/static/Veggie Pizza.jpg'),
('BBQ Chicken Pizza', 'Tender pieces of chicken breast smothered in a smoky BBQ sauce, topped with red onions, and mozzarella cheese.', 'Pizza', 8.49, 10.49, 12.49, '/SDGP1/static/BBQ Chicken Pizza.jpg'),
('Spicy Beef Pizza', 'Spicy ground beef, jalapeños, red onions, and mozzarella cheese, drizzled with hot sauce on a traditional tomato base.', 'Pizza', 7.99, 9.99, 12.49, '/SDGP1/static/Spicy Beef Pizza.jpg'),
('Chicken Tikka Pizza', 'Spicy chicken tikka pieces with red onions, green peppers, and mozzarella cheese, seasoned with a blend of aromatic spices.', 'Pizza', 8.49, 10.49, 12.99, '/SDGP1/static/Chicken Tikka Pizza.jpg'),
('Garlic Bread', 'Freshly baked bread with a rich garlic butter spread.', 'starters', 3.99, 5.99, null, '/SDGP1/static/Garlic Bread.jpg'),
('Chicken Wings', 'Crispy wings tossed in your choice of sauce: Buffalo or BBQ.', 'starters', 6.99, 8.99, null, '/SDGP1/static/Chicken Wings.jpg'),
('Mozzarella Sticks', 'Golden fried mozzarella cheese sticks served with marinara dipping sauce.', 'starters', 5.49, 7.49, null, '/SDGP1/static/Mozzarella Sticks.jpg'),
('Coleslaw', 'Classic creamy coleslaw with a blend of fresh cabbage and carrots.', 'sides', 2.49, 3.49, null, '/SDGP1/static/Coleslaw.jpg'),
('French Fries', 'Crispy golden fries, served with your choice of dipping sauce.', 'sides', 2.99, 3.99, null, '/SDGP1/static/French Fries.jpg'),
('Onion Rings', 'Crispy battered onion rings, served with a smoky BBQ dip.', 'sides', 3.49, 4.49, null, '/SDGP1/static/Onion Rings.jpg'),
('Chocolate Brownie', 'Rich and fudgy chocolate brownie, served warm with ice cream.', 'desserts', 4.49, 5.99, null, '/SDGP1/static/Chocolate Brownie.jpg'),
('Cheesecake', 'Creamy New York style cheesecake on a graham cracker crust.', 'desserts', 4.99, 6.49, null, '/SDGP1/static/Cheesecake.jpg'),
('Tiramisu', 'Classic Italian dessert with layers of mascarpone and espresso-soaked ladyfingers.', 'desserts', 5.49, 6.99, null, '/SDGP1/static/Tiramisu.jpg'),
('Coca-Cola', 'Classic Coca-Cola served chilled.', 'drinks', 1.99, 2.99, null, '/SDGP1/static/Coca-Cola.jpg'),
('Iced Tea', 'Freshly brewed iced tea with a hint of lemon.', 'drinks', 1.99, 2.99, null, '/SDGP1/static/Iced Tea.jpg'),
('Mineral Water', 'Bottled mineral water.', 'drinks', 0.99, 1.49, null, '/SDGP1/static/Mineral Water.jpg');


INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity, large_quantity) VALUES 
(1, 1, 150, 200, 250), -- Dough
(1, 2, 100, 150, 200), -- Tomato Sauce
(1, 3, 100, 150, 200); -- Mozzarella Cheese

-- Pepperoni Pizza
INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity, large_quantity) VALUES 
(2, 1, 150, 200, 250),
(2, 2, 100, 150, 200),
(2, 3, 100, 150, 200),
(2, 4, 50, 75, 100); -- Pepperoni

-- Chicken Supreme Pizza
INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity, large_quantity) VALUES 
(3, 1, 150, 200, 250),
(3, 2, 100, 150, 200),
(3, 3, 100, 150, 200),
(3, 5, 50, 75, 100), -- Chicken Breast
(3, 6, 20, 30, 40), -- Green Peppers
(3, 7, 20, 30, 40), -- Red Onions
(3, 8, 20, 30, 40); -- Mushrooms

-- Veggie Pizza
INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity, large_quantity) VALUES 
(4, 1, 150, 200, 250),
(4, 2, 100, 150, 200),
(4, 3, 100, 150, 200),
(4, 8, 20, 30, 40),
(4, 9, 20, 30, 40),
(4, 10, 20, 30, 40),
(4, 11, 20, 30, 40); -- Olives

-- Garlic Bread
INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity) VALUES 
(8, 1, 100, 150); -- Assumes usage of Dough

-- Chicken Wings
INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity) VALUES 
(9, 5, 100, 150), -- Chicken Breast
(9, 19, 30, 45); -- Buffalo Sauce

-- Mozzarella Sticks
INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity) VALUES 
(10, 3, 50, 75); -- Mozzarella Cheese

-- Coleslaw
INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity) VALUES 
(11, 22, 30, 45), -- Cabbage
(11, 23, 10, 15), -- Carrots
(11, 24, 10, 15); -- Cream

-- French Fries
INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity) VALUES 
(12, 25, 50, 100); -- Potatoes

-- Onion Rings
INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity) VALUES 
(13, 26, 50, 75); -- Batter

-- Chocolate Brownie
INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity) VALUES 
(14, 27, 50, 75); -- Chocolate

-- Tiramisu
INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity) VALUES 
(16, 30, 25, 50), -- Ladyfingers
(16, 31, 10, 15), -- Espresso
(16, 32, 25, 50); -- Mascarpone

-- Coca-Cola
INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity) VALUES 
(17, 34, 200, 300); -- Assumes usage of Tea Leaves as proxy

-- Iced Tea
INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity) VALUES 
(18, 33, 5, 10), -- Lemon
(18, 34, 10, 20); -- Tea Leaves










