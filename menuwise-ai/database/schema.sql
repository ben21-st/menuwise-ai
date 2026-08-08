-- ============================================
-- MENUWISE AI - PRODUCTION DATABASE SCHEMA
-- Multi-Tenant Architecture with RLS
-- ============================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================
-- RESTAURANTS TABLE (Tenants)
-- ============================================
CREATE TABLE restaurants (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    business_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    address TEXT,
    website VARCHAR(255),
    logo_url VARCHAR(500),
    timezone VARCHAR(50) DEFAULT 'Africa/Addis_Ababa',
    currency VARCHAR(10) DEFAULT 'ETB',
    subscription_plan VARCHAR(20) DEFAULT 'free',
    subscription_expires_at TIMESTAMP WITH TIME ZONE,
    settings JSONB DEFAULT '{
        "theme": "light",
        "primary_color": "#2563EB",
        "business_hours": {
            "monday": "09:00-22:00",
            "tuesday": "09:00-22:00",
            "wednesday": "09:00-22:00",
            "thursday": "09:00-22:00",
            "friday": "09:00-23:00",
            "saturday": "10:00-23:00",
            "sunday": "10:00-21:00"
        }
    }'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- ============================================
-- USERS TABLE
-- ============================================
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    restaurant_id UUID NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    role VARCHAR(20) DEFAULT 'staff',
    refresh_token_hash VARCHAR(255),
    last_login_at TIMESTAMP WITH TIME ZONE,
    email_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE,
    UNIQUE(email, restaurant_id)
);

-- ============================================
-- MENU ITEMS
-- ============================================
CREATE TABLE menu_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    restaurant_id UUID NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    category VARCHAR(50) NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    price DECIMAL(10,2) NOT NULL CHECK (price >= 0),
    prep_time_minutes INTEGER DEFAULT 15,
    is_available BOOLEAN DEFAULT TRUE,
    is_signature BOOLEAN DEFAULT FALSE,
    dietary_tags TEXT[] DEFAULT '{}',
    ingredients TEXT[] DEFAULT '{}',
    image_url VARCHAR(500),
    display_order INTEGER DEFAULT 0,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- ============================================
-- ORDERS
-- ============================================
CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    restaurant_id UUID NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    order_number VARCHAR(20) UNIQUE NOT NULL,
    table_number VARCHAR(10),
    customer_name VARCHAR(100),
    customer_email VARCHAR(255),
    customer_phone VARCHAR(20),
    status VARCHAR(20) DEFAULT 'pending',
    total_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
    payment_method VARCHAR(20),
    payment_status VARCHAR(20) DEFAULT 'pending',
    payment_intent_id VARCHAR(255),
    special_instructions TEXT,
    source VARCHAR(50) DEFAULT 'qr',
    source_url VARCHAR(500),
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================
-- ORDER ITEMS
-- ============================================
CREATE TABLE order_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    menu_item_id UUID NOT NULL REFERENCES menu_items(id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price DECIMAL(10,2) NOT NULL,
    special_instructions TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================
-- SUBSCRIPTIONS
-- ============================================
CREATE TABLE subscriptions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    restaurant_id UUID NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    plan VARCHAR(20) NOT NULL,
    status VARCHAR(20) DEFAULT 'active',
    start_date TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    end_date TIMESTAMP WITH TIME ZONE,
    payment_provider VARCHAR(20) DEFAULT 'chapa',
    payment_reference VARCHAR(255),
    amount DECIMAL(10,2),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================
-- AI SUGGESTIONS LOG
-- ============================================
CREATE TABLE ai_suggestions_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    restaurant_id UUID NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    session_id UUID,
    customer_mood VARCHAR(20),
    selected_item_id UUID REFERENCES menu_items(id) ON DELETE SET NULL,
    suggested_upsell_id UUID REFERENCES menu_items(id) ON DELETE SET NULL,
    ai_response JSONB,
    request_ip INET,
    user_agent TEXT,
    response_time_ms INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================
-- INVENTORY AUDIT LOG
-- ============================================
CREATE TABLE inventory_audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    restaurant_id UUID NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    menu_item_id UUID REFERENCES menu_items(id) ON DELETE SET NULL,
    previous_stock INTEGER,
    new_stock INTEGER,
    action VARCHAR(20),
    ip_address INET,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================
-- API KEYS (For Restaurant Websites)
-- ============================================
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    restaurant_id UUID NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    key_hash VARCHAR(255) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    permissions JSONB DEFAULT '{"menu": true, "orders": true}'::jsonb,
    last_used_at TIMESTAMP WITH TIME ZONE,
    expires_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    revoked_at TIMESTAMP WITH TIME ZONE
);

-- ============================================
-- WEBSITE EMBED SETTINGS
-- ============================================
CREATE TABLE embed_settings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    restaurant_id UUID NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE UNIQUE,
    enabled BOOLEAN DEFAULT TRUE,
    allowed_domains TEXT[] DEFAULT '{}',
    primary_color VARCHAR(7) DEFAULT '#2563EB',
    theme VARCHAR(10) DEFAULT 'light',
    show_prices BOOLEAN DEFAULT TRUE,
    show_dietary_tags BOOLEAN DEFAULT TRUE,
    allow_ordering BOOLEAN DEFAULT TRUE,
    custom_css TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================
-- INDEXES (Performance)
-- ============================================
CREATE INDEX idx_menu_items_restaurant_id ON menu_items(restaurant_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_menu_items_available ON menu_items(restaurant_id, is_available) WHERE deleted_at IS NULL;
CREATE INDEX idx_orders_restaurant_created ON orders(restaurant_id, created_at DESC);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_payment_status ON orders(payment_status);
CREATE INDEX idx_orders_source ON orders(source);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_api_keys_restaurant ON api_keys(restaurant_id) WHERE revoked_at IS NULL;
CREATE INDEX idx_orders_restaurant_source ON orders(restaurant_id, source);

-- ============================================
-- ROW LEVEL SECURITY (RLS) - Multi-Tenant Isolation
-- ============================================
ALTER TABLE restaurants ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE menu_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE order_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE subscriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_suggestions_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE inventory_audit_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE embed_settings ENABLE ROW LEVEL SECURITY;

-- ============================================
-- RLS POLICIES - Tenant Isolation
-- ============================================

-- Menu Items: Restaurants can only see their own items
CREATE POLICY tenant_isolation_menu ON menu_items
    USING (restaurant_id = current_setting('app.current_restaurant_id', TRUE)::UUID);

-- Menu Items: Restaurants can only modify their own items
CREATE POLICY tenant_write_menu ON menu_items
    WITH CHECK (restaurant_id = current_setting('app.current_restaurant_id', TRUE)::UUID);

-- Orders: Restaurants can only see their own orders
CREATE POLICY tenant_isolation_orders ON orders
    USING (restaurant_id = current_setting('app.current_restaurant_id', TRUE)::UUID);

-- Orders: Restaurants can only modify their own orders
CREATE POLICY tenant_write_orders ON orders
    WITH CHECK (restaurant_id = current_setting('app.current_restaurant_id', TRUE)::UUID);

-- Users: Restaurants can only see their own users
CREATE POLICY tenant_isolation_users ON users
    USING (restaurant_id = current_setting('app.current_restaurant_id', TRUE)::UUID);

-- API Keys: Restaurants can only see their own API keys
CREATE POLICY tenant_isolation_api_keys ON api_keys
    USING (restaurant_id = current_setting('app.current_restaurant_id', TRUE)::UUID);

-- API Keys: Restaurants can only modify their own API keys
CREATE POLICY tenant_write_api_keys ON api_keys
    WITH CHECK (restaurant_id = current_setting('app.current_restaurant_id', TRUE)::UUID);

-- Embed Settings: Restaurants can only see their own settings
CREATE POLICY tenant_isolation_embed_settings ON embed_settings
    USING (restaurant_id = current_setting('app.current_restaurant_id', TRUE)::UUID);

-- Embed Settings: Restaurants can only modify their own settings
CREATE POLICY tenant_write_embed_settings ON embed_settings
    WITH CHECK (restaurant_id = current_setting('app.current_restaurant_id', TRUE)::UUID);

-- ============================================
-- TRIGGERS - Auto-update timestamps
-- ============================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply triggers to all tables with updated_at
CREATE TRIGGER update_menu_items_updated_at BEFORE UPDATE ON menu_items
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_orders_updated_at BEFORE UPDATE ON orders
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_restaurants_updated_at BEFORE UPDATE ON restaurants
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_subscriptions_updated_at BEFORE UPDATE ON subscriptions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_embed_settings_updated_at BEFORE UPDATE ON embed_settings
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- ORDER NUMBER GENERATOR
-- ============================================
CREATE SEQUENCE IF NOT EXISTS order_number_seq START 1000;

CREATE OR REPLACE FUNCTION generate_order_number()
RETURNS TRIGGER AS $$
DECLARE
    seq_num INTEGER;
    year_prefix TEXT;
BEGIN
    year_prefix := to_char(NOW(), 'YY');
    seq_num := nextval('order_number_seq');
    NEW.order_number := 'ORD-' || year_prefix || '-' || LPAD(seq_num::TEXT, 6, '0');
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER generate_order_number_trigger BEFORE INSERT ON orders
    FOR EACH ROW EXECUTE FUNCTION generate_order_number();