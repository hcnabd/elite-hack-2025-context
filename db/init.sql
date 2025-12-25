-- ===========================================
-- RIBIF - Script d'initialisation PostgreSQL
-- ===========================================

-- Extension pour UUID
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ===========================================
-- Tables principales
-- ===========================================

-- Projets
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Spécifications extraites (Module 1)
CREATE TABLE IF NOT EXISTS specifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id),
    filename VARCHAR(255),
    dimensions JSONB,
    materials JSONB,
    quantities JSONB,
    technical_specs JSONB,
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Calculs TCO (Module 6)
CREATE TABLE IF NOT EXISTS tco_calculations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id),
    project_name VARCHAR(255),
    total_tco DECIMAL(15, 2),
    annual_tco DECIMAL(15, 2),
    npv DECIMAL(15, 2),
    breakdown JSONB,
    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Fichiers générés (Modules 2, 3)
CREATE TABLE IF NOT EXISTS generated_files (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id),
    filename VARCHAR(255),
    file_type VARCHAR(50),
    file_path TEXT,
    size_bytes BIGINT,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Fournisseurs (Module 4)
CREATE TABLE IF NOT EXISTS suppliers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    website VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(50),
    location VARCHAR(255),
    rating DECIMAL(3, 2),
    products JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Résultats de sourcing (Module 4)
CREATE TABLE IF NOT EXISTS sourcing_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    request_id VARCHAR(100),
    product_name VARCHAR(255),
    category VARCHAR(100),
    suppliers JSONB,
    sources_checked JSONB,
    searched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Négociations (Module 5)
CREATE TABLE IF NOT EXISTS negotiations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    negotiation_id VARCHAR(100),
    supplier_id UUID REFERENCES suppliers(id),
    supplier_name VARCHAR(255),
    product_name VARCHAR(255),
    initial_price DECIMAL(15, 2),
    final_price DECIMAL(15, 2),
    discount_percent DECIMAL(5, 2),
    status VARCHAR(50),
    conversation JSONB,
    completed_at TIMESTAMP
);

-- Business Plans (Module 7)
CREATE TABLE IF NOT EXISTS business_plans (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id),
    project_name VARCHAR(255),
    company_name VARCHAR(255),
    investments JSONB,
    revenue_projections JSONB,
    operating_costs JSONB,
    financial_metrics JSONB,
    file_path TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Machines / Digital Twin (Module 8)
CREATE TABLE IF NOT EXISTS machines (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    machine_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(255),
    capacity DECIMAL(10, 2),
    status VARCHAR(50),
    health_score DECIMAL(5, 2),
    last_maintenance TIMESTAMP,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Données capteurs (Module 8)
CREATE TABLE IF NOT EXISTS sensor_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    machine_id UUID REFERENCES machines(id),
    temperature DECIMAL(6, 2),
    vibration DECIMAL(6, 3),
    energy_consumption DECIMAL(10, 2),
    pressure DECIMAL(10, 2),
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Alertes (Module 8)
CREATE TABLE IF NOT EXISTS alerts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    machine_id UUID REFERENCES machines(id),
    alert_type VARCHAR(50),
    severity VARCHAR(20),
    message TEXT,
    acknowledged BOOLEAN DEFAULT FALSE,
    acknowledged_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Ordres de production (Module 8)
CREATE TABLE IF NOT EXISTS production_orders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id VARCHAR(100) UNIQUE,
    product VARCHAR(255),
    quantity INTEGER,
    priority INTEGER DEFAULT 1,
    due_date TIMESTAMP,
    status VARCHAR(50) DEFAULT 'pending',
    assigned_machine UUID REFERENCES machines(id),
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Prédictions maintenance (Module 8)
CREATE TABLE IF NOT EXISTS maintenance_predictions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    machine_id UUID REFERENCES machines(id),
    risk_score DECIMAL(5, 2),
    risk_level VARCHAR(20),
    estimated_mtbf VARCHAR(50),
    recommended_action TEXT,
    factors JSONB,
    predicted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Catalogue produits (Module 9)
CREATE TABLE IF NOT EXISTS catalog_products (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    sku VARCHAR(100) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    description TEXT,
    price DECIMAL(15, 2),
    unit VARCHAR(50) DEFAULT 'pièce',
    lead_time_days INTEGER DEFAULT 7,
    min_order_qty INTEGER DEFAULT 1,
    specifications JSONB,
    image_url TEXT,
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===========================================
-- Index pour performance
-- ===========================================

CREATE INDEX IF NOT EXISTS idx_specifications_project ON specifications(project_id);
CREATE INDEX IF NOT EXISTS idx_sensor_data_machine ON sensor_data(machine_id);
CREATE INDEX IF NOT EXISTS idx_sensor_data_time ON sensor_data(recorded_at);
CREATE INDEX IF NOT EXISTS idx_alerts_machine ON alerts(machine_id);
CREATE INDEX IF NOT EXISTS idx_alerts_severity ON alerts(severity);
CREATE INDEX IF NOT EXISTS idx_production_orders_status ON production_orders(status);
CREATE INDEX IF NOT EXISTS idx_catalog_products_category ON catalog_products(category);
CREATE INDEX IF NOT EXISTS idx_catalog_products_sku ON catalog_products(sku);

-- ===========================================
-- Données initiales
-- ===========================================

-- Machines de démonstration
INSERT INTO machines (machine_id, name, capacity, status, health_score, last_maintenance) VALUES
    ('M001', 'CNC Fraisage #1', 80, 'running', 92.5, CURRENT_TIMESTAMP - INTERVAL '15 days'),
    ('M002', 'CNC Fraisage #2', 75, 'running', 88.0, CURRENT_TIMESTAMP - INTERVAL '20 days'),
    ('M003', 'Tour CNC #1', 60, 'idle', 95.0, CURRENT_TIMESTAMP - INTERVAL '5 days'),
    ('M004', 'Robot Soudure', 100, 'running', 78.5, CURRENT_TIMESTAMP - INTERVAL '30 days'),
    ('M005', 'Presse Hydraulique', 50, 'maintenance', 65.0, CURRENT_TIMESTAMP),
    ('M006', 'Centre Usinage', 90, 'running', 91.0, CURRENT_TIMESTAMP - INTERVAL '10 days')
ON CONFLICT (machine_id) DO NOTHING;

-- Produits catalogue de démonstration
INSERT INTO catalog_products (sku, name, category, description, price, unit, lead_time_days) VALUES
    ('PIECE-A001', 'Pièce usinée A', 'Usinage', 'Pièce en aluminium usinée CNC', 45.00, 'pièce', 5),
    ('PIECE-B002', 'Pièce usinée B', 'Usinage', 'Pièce en acier usinée CNC', 65.00, 'pièce', 7),
    ('ASS-C001', 'Assemblage C', 'Assemblage', 'Sous-ensemble mécanique complet', 150.00, 'unité', 10),
    ('COMP-D001', 'Composant D', 'Composants', 'Composant standard', 12.50, 'pièce', 3),
    ('SOUD-E001', 'Ensemble soudé E', 'Soudure', 'Structure soudée certifiée', 280.00, 'unité', 14)
ON CONFLICT (sku) DO NOTHING;

-- Projet de démonstration
INSERT INTO projects (name, description, status) VALUES
    ('Projet Démo RIBIF', 'Projet de démonstration du système RIBIF', 'active')
ON CONFLICT DO NOTHING;

-- ===========================================
-- Fonctions utilitaires
-- ===========================================

-- Fonction pour mettre à jour updated_at automatiquement
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers pour updated_at
CREATE TRIGGER update_projects_updated_at
    BEFORE UPDATE ON projects
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_suppliers_updated_at
    BEFORE UPDATE ON suppliers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_machines_updated_at
    BEFORE UPDATE ON machines
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_catalog_products_updated_at
    BEFORE UPDATE ON catalog_products
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ===========================================
-- Vue pour dashboard KPI
-- ===========================================

CREATE OR REPLACE VIEW v_production_kpis AS
SELECT 
    COUNT(DISTINCT m.id) as total_machines,
    COUNT(DISTINCT CASE WHEN m.status = 'running' THEN m.id END) as running_machines,
    AVG(m.health_score) as avg_health_score,
    COUNT(DISTINCT CASE WHEN a.severity = 'critical' AND NOT a.acknowledged THEN a.id END) as critical_alerts,
    COUNT(DISTINCT po.id) as pending_orders
FROM machines m
LEFT JOIN alerts a ON m.id = a.machine_id
LEFT JOIN production_orders po ON po.status = 'pending';

COMMENT ON VIEW v_production_kpis IS 'Vue agrégée des KPIs de production pour le dashboard';

-- ===========================================
-- Fin de l'initialisation
-- ===========================================
SELECT 'RIBIF Database initialized successfully!' as status;
