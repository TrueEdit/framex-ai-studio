-- =============================================================================
-- FrameX AI Studio - Relational CRM & Media Production Schema
-- Designed for PostgreSQL 16 (Studio OS Stack)
-- Core Entities: Companies, Contacts, Opportunities, Services, Projects, Deliverables
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. COMPANIES (Clients, Brands, Production Partners)
CREATE TABLE IF NOT EXISTS companies (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    industry VARCHAR(100),
    website VARCHAR(255),
    phone VARCHAR(50),
    country VARCHAR(100) DEFAULT 'Tunisia',
    city VARCHAR(100) DEFAULT 'Tunis',
    address TEXT,
    tier VARCHAR(50) DEFAULT 'Standard' CHECK (tier IN ('Standard', 'Premium', 'Enterprise')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. CONTACTS (Decision Makers, Creative Directors, Talent)
CREATE TABLE IF NOT EXISTS contacts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(50),
    role VARCHAR(100),
    is_primary BOOLEAN DEFAULT FALSE,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 3. SERVICES (Studio Catalog: PodReels, Virtual Studio, Video Doctor, Retainers)
CREATE TABLE IF NOT EXISTS services (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    description TEXT,
    base_price NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    currency VARCHAR(10) DEFAULT 'TND',
    pricing_model VARCHAR(50) DEFAULT 'Fixed' CHECK (pricing_model IN ('Fixed', 'Hourly', 'Monthly Retainer', 'Per Reel')),
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 4. OPPORTUNITIES (Sales Pipeline & Deal Ingestion)
CREATE TABLE IF NOT EXISTS opportunities (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    primary_contact_id UUID REFERENCES contacts(id) ON DELETE SET NULL,
    title VARCHAR(255) NOT NULL,
    stage VARCHAR(50) NOT NULL DEFAULT 'Discovery' CHECK (
        stage IN ('Discovery', 'Scripting Audit', 'Proposal Sent', 'Contract Negotiation', 'Closed Won', 'Closed Lost')
    ),
    estimated_value NUMERIC(12, 2) DEFAULT 0.00,
    currency VARCHAR(10) DEFAULT 'TND',
    probability_pct INT DEFAULT 20 CHECK (probability_pct BETWEEN 0 AND 100),
    expected_close_date DATE,
    loss_reason TEXT,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 5. PROJECTS (Active Media Production Orders)
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    opportunity_id UUID REFERENCES opportunities(id) ON DELETE SET NULL,
    company_id UUID REFERENCES companies(id) ON DELETE RESTRICT,
    code VARCHAR(50) UNIQUE NOT NULL,
    title VARCHAR(255) NOT NULL,
    project_type VARCHAR(100) NOT NULL CHECK (
        project_type IN ('Podcast Production', 'Viral PodReels Batch', 'Retention Script Audit', 'Virtual GreenScreen Studio', 'Commercial Video')
    ),
    status VARCHAR(50) NOT NULL DEFAULT 'Planning' CHECK (
        status IN ('Planning', 'Scripting', 'Shooting', 'Post-Production', 'Client Review', 'Delivered', 'Archived')
    ),
    retention_target_score INT DEFAULT 85,
    budget NUMERIC(12, 2) DEFAULT 0.00,
    currency VARCHAR(10) DEFAULT 'TND',
    start_date DATE,
    target_delivery_date DATE,
    actual_delivery_date DATE,
    minio_bucket VARCHAR(100) DEFAULT 'framex-media',
    minio_project_prefix VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 6. PROJECT DELIVERABLES (Reels, Storyboards, Renders, Proxies)
CREATE TABLE IF NOT EXISTS project_deliverables (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    deliverable_type VARCHAR(50) NOT NULL CHECK (
        deliverable_type IN ('StoryBoard_PDF', 'PodReel_Clip', 'Virtual_Studio_Matte', 'Master_Video_4K', 'Audio_Stem')
    ),
    duration_s NUMERIC(8, 2),
    retention_score INT,
    minio_object_key VARCHAR(500),
    filesize_bytes BIGINT,
    review_status VARCHAR(50) DEFAULT 'Pending Review' CHECK (
        review_status IN ('Pending Review', 'Approved', 'Revisions Requested')
    ),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 7. STORYBOARD AUDIT CACHE
CREATE TABLE IF NOT EXISTS storyboard_audits (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    storyboard_title VARCHAR(255) NOT NULL,
    total_duration_s NUMERIC(8, 2) NOT NULL,
    overall_score INT NOT NULL,
    hook_score INT NOT NULL,
    pacing_score INT NOT NULL,
    shot_variety_score INT NOT NULL,
    cta_score INT NOT NULL,
    audit_verdict VARCHAR(255) NOT NULL,
    payload_json JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- INDEXES FOR PRODUCTION QUERY PERFORMANCE
CREATE INDEX IF NOT EXISTS idx_contacts_company_id ON contacts(company_id);
CREATE INDEX IF NOT EXISTS idx_opportunities_company_id ON opportunities(company_id);
CREATE INDEX IF NOT EXISTS idx_opportunities_stage ON opportunities(stage);
CREATE INDEX IF NOT EXISTS idx_projects_company_id ON projects(company_id);
CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);
CREATE INDEX IF NOT EXISTS idx_deliverables_project_id ON project_deliverables(project_id);

-- SEED CATALOG DATA
INSERT INTO services (code, name, category, description, base_price, pricing_model)
VALUES 
    ('SRV-PODREEL-10', 'Viral PodReels 10-Pack Batch', 'Short-Form Production', 'Low-VRAM transcription, Tunisian Derja hook extraction, 4-beat retention cut', 1200.00, 'Fixed'),
    ('SRV-SCRIPT-DOC', 'ScriptDoctor Retention Dossier', 'Consulting & Pre-Production', 'Deterministic storyboard retention audit, pacing optimization and shot list', 450.00, 'Fixed'),
    ('SRV-VIRTUAL-KEY', 'Virtual Studio Depth Keying', 'Post-Production', 'OpenCV / depth-map virtual backdrop compositing and progressive bokeh', 750.00, 'Fixed')
ON CONFLICT (code) DO NOTHING;
