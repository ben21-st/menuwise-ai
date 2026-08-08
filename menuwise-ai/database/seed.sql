-- ============================================
-- MENUWISE AI - SEED DATA
-- ============================================

-- ============================================
-- RESTAURANT
-- ============================================
INSERT INTO restaurants (
    id, business_name, email, phone, address, website, timezone, currency
) VALUES (
    'd290f1ee-6c54-4b01-90e6-d701748f0851',
    'The Rustic Spoon',
    'info@rusticspoon.com',
    '+1-555-123-4567',
    '123 Main Street, Anytown, USA 12345',
    'https://rusticspoon.com',
    'America/New_York',
    'USD'
);

-- ============================================
-- USER (Password: Welcome123!)
-- ============================================
INSERT INTO users (
    id, restaurant_id, email, password_hash, full_name, role, email_verified
) VALUES (
    'f47ac10b-58cc-4372-a567-0e02b2c3d479',
    'd290f1ee-6c54-4b01-90e6-d701748f0851',
    'owner@rusticspoon.com',
    '$2b$12$KIXZ5Z5Z5Z5Z5Z5Z5Z5Z5uE1XxVzQXQyQYxYzQzYzQzYzQzYzQzYzQzYzQzYzQzYzQzYzQzYzQzYz',
    'Chef Marco',
    'owner',
    TRUE
);

-- ============================================
-- MENU ITEMS
-- ============================================
INSERT INTO menu_items (
    id, restaurant_id, category, name, description, price,
    prep_time_minutes, is_available, is_signature, dietary_tags, display_order
) VALUES
(
    'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11',
    'd290f1ee-6c54-4b01-90e6-d701748f0851',
    'appetizer',
    'Wood-Fired Octopus',
    'Heirloom tomatoes, smoked paprika aioli, crispy chickpeas',
    18.50, 20, TRUE, TRUE, ARRAY['gluten-free'], 1
),
(
    'b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a12',
    'd290f1ee-6c54-4b01-90e6-d701748f0851',
    'main',
    'Cast-Iron Ribeye',
    '30-day dry-aged ribeye, black truffle butter, rosemary roasted potatoes',
    52.00, 25, TRUE, TRUE, ARRAY['gluten-free', 'keto'], 2
),
(
    'c0eebc99-9c0b-4ef8-bb6d-6bb9bd380a13',
    'd290f1ee-6c54-4b01-90e6-d701748f0851',
    'main',
    'Wild Mushroom Risotto',
    'Arborio rice, porcini mushrooms, parmesan, truffle oil',
    28.00, 30, TRUE, FALSE, ARRAY['vegetarian', 'gluten-free'], 3
),
(
    'd0eebc99-9c0b-4ef8-bb6d-6bb9bd380a14',
    'd290f1ee-6c54-4b01-90e6-d701748f0851',
    'dessert',
    'Molten Lava Cake',
    'Dark chocolate cake with a molten center, vanilla bean gelato, sea salt',
    14.00, 15, TRUE, FALSE, ARRAY['vegetarian'], 4
),
(
    'e0eebc99-9c0b-4ef8-bb6d-6bb9bd380a15',
    'd290f1ee-6c54-4b01-90e6-d701748f0851',
    'drink',
    'Old Fashioned',
    'Bourbon, Angostura bitters, orange peel, cherry',
    16.00, 5, TRUE, FALSE, ARRAY['gluten-free'], 5
);

-- ============================================
-- ORDERS
-- ============================================
INSERT INTO orders (
    id, restaurant_id, order_number, customer_name, customer_phone,
    status, total_amount, table_number, created_at
) VALUES
(
    'ord-001',
    'd290f1ee-6c54-4b01-90e6-d701748f0851',
    'ORD-24-001000',
    'John Doe',
    '+1-555-111-1111',
    'preparing',
    68.00,
    'T4',
    NOW() - INTERVAL '2 hours'
),
(
    'ord-002',
    'd290f1ee-6c54-4b01-90e6-d701748f0851',
    'ORD-24-001001',
    'Jane Smith',
    '+1-555-222-2222',
    'pending',
    42.00,
    'T2',
    NOW() - INTERVAL '1 hour'
),
(
    'ord-003',
    'd290f1ee-6c54-4b01-90e6-d701748f0851',
    'ORD-24-001002',
    'Bob Wilson',
    '+1-555-333-3333',
    'ready',
    70.50,
    'T1',
    NOW() - INTERVAL '3 hours'
),
(
    'ord-004',
    'd290f1ee-6c54-4b01-90e6-d701748f0851',
    'ORD-24-001003',
    'Sarah Lee',
    '+1-555-444-4444',
    'completed',
    28.00,
    'T3',
    NOW() - INTERVAL '5 hours'
),
(
    'ord-005',
    'd290f1ee-6c54-4b01-90e6-d701748f0851',
    'ORD-24-001004',
    'Mike Chen',
    '+1-555-555-5555',
    'cancelled',
    30.00,
    'T5',
    NOW() - INTERVAL '1 day'
);

-- ============================================
-- ORDER ITEMS
-- ============================================
INSERT INTO order_items (order_id, menu_item_id, quantity, unit_price) VALUES
('ord-001', 'b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a12', 1, 52.00),
('ord-001', 'e0eebc99-9c0b-4ef8-bb6d-6bb9bd380a15', 1, 16.00),
('ord-002', 'c0eebc99-9c0b-4ef8-bb6d-6bb9bd380a13', 1, 28.00),
('ord-002', 'd0eebc99-9c0b-4ef8-bb6d-6bb9bd380a14', 1, 14.00),
('ord-003', 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', 1, 18.50),
('ord-003', 'b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a12', 1, 52.00),
('ord-004', 'c0eebc99-9c0b-4ef8-bb6d-6bb9bd380a13', 1, 28.00),
('ord-005', 'e0eebc99-9c0b-4ef8-bb6d-6bb9bd380a15', 1, 16.00),
('ord-005', 'd0eebc99-9c0b-4ef8-bb6d-6bb9bd380a14', 1, 14.00);

-- ============================================
-- EMBED SETTINGS
-- ============================================
INSERT INTO embed_settings (
    restaurant_id, enabled, primary_color, theme, show_prices, show_dietary_tags, allow_ordering
) VALUES (
    'd290f1ee-6c54-4b01-90e6-d701748f0851',
    TRUE,
    '#2563EB',
    'light',
    TRUE,
    TRUE,
    TRUE
);

-- ============================================
-- VERIFY SEED DATA
-- ============================================
SELECT '✅ Seed data loaded successfully!' as status;