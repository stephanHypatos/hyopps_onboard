-- AP Onboarding Automation Database Schema
-- SQLite Database

-- Main submissions table
CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    submission_uuid TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Company/Project basics
    customer_name TEXT NOT NULL,
    project_name TEXT NOT NULL,
    project_type TEXT NOT NULL CHECK(project_type IN ('Custom Demo', 'PoC', 'Pilot')),
    industry TEXT,
    go_live_date DATE,
    project_duration_months INTEGER,

    -- Stakeholders - Client
    client_sponsor_name TEXT,
    client_sponsor_email TEXT,
    technical_lead_name TEXT,
    technical_lead_email TEXT,
    business_lead_name TEXT,
    business_lead_email TEXT,

    -- Stakeholders - Our Team
    ae_name TEXT NOT NULL,
    ae_email TEXT NOT NULL,
    sa_name TEXT NOT NULL,
    sa_email TEXT NOT NULL,
    pm_name TEXT,
    pm_email TEXT,
    csm_name TEXT,
    csm_email TEXT,

    -- Technical scope
    estimated_document_volume_monthly INTEGER,
    primary_erp_system TEXT,
    compliance_requirements TEXT,  -- JSON array
    users_work_in_studio BOOLEAN,  -- Whether users validate in Studio UI or ERP

    -- Success metrics
    overall_accuracy_target REAL,
    processing_speed_target TEXT,

    -- Additional context
    special_requirements TEXT,
    notes TEXT,
    extended_data TEXT,  -- JSON for additional form fields

    -- Metadata
    status TEXT DEFAULT 'draft' CHECK(status IN ('draft', 'completed', 'archived')),
    generated_by TEXT,

    CONSTRAINT check_accuracy CHECK (overall_accuracy_target IS NULL OR (overall_accuracy_target >= 0 AND overall_accuracy_target <= 100))
);

-- Document types and their accuracy targets
CREATE TABLE IF NOT EXISTS submission_document_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    submission_id INTEGER NOT NULL,
    document_type TEXT NOT NULL,
    accuracy_target REAL NOT NULL,
    estimated_volume_monthly INTEGER,
    notes TEXT,

    FOREIGN KEY (submission_id) REFERENCES submissions(id) ON DELETE CASCADE,
    CONSTRAINT check_accuracy CHECK (accuracy_target >= 0 AND accuracy_target <= 100)
);

-- Core capabilities features
CREATE TABLE IF NOT EXISTS submission_core_features (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    submission_id INTEGER NOT NULL,
    feature_code TEXT NOT NULL,
    enabled BOOLEAN DEFAULT 1,
    configuration TEXT,  -- JSON for feature-specific config

    FOREIGN KEY (submission_id) REFERENCES submissions(id) ON DELETE CASCADE
);

-- Validation features
CREATE TABLE IF NOT EXISTS submission_validation_features (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    submission_id INTEGER NOT NULL,
    feature_code TEXT NOT NULL,
    enabled BOOLEAN DEFAULT 1,
    configuration TEXT,  -- JSON

    FOREIGN KEY (submission_id) REFERENCES submissions(id) ON DELETE CASCADE
);

-- System integrations
CREATE TABLE IF NOT EXISTS submission_integrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    submission_id INTEGER NOT NULL,
    integration_type TEXT NOT NULL,
    integration_name TEXT,
    configuration TEXT,  -- JSON for integration details

    FOREIGN KEY (submission_id) REFERENCES submissions(id) ON DELETE CASCADE
);

-- Governance features
CREATE TABLE IF NOT EXISTS submission_governance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    submission_id INTEGER NOT NULL,
    feature_code TEXT NOT NULL,
    enabled BOOLEAN DEFAULT 1,
    configuration TEXT,  -- JSON

    FOREIGN KEY (submission_id) REFERENCES submissions(id) ON DELETE CASCADE
);

-- Generated documents tracking
CREATE TABLE IF NOT EXISTS generated_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    submission_id INTEGER NOT NULL,
    document_type TEXT NOT NULL CHECK(document_type IN ('success_contract', 'sow', 'sow_docx', 'solution_design', 'solution_design_docx', 'success_contract_docx')),
    file_path TEXT NOT NULL,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    version INTEGER DEFAULT 1,
    file_size_bytes INTEGER,
    checksum TEXT,

    FOREIGN KEY (submission_id) REFERENCES submissions(id) ON DELETE CASCADE
);

-- Feature definitions (master data for UI and logic)
CREATE TABLE IF NOT EXISTS feature_definitions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    feature_code TEXT UNIQUE NOT NULL,
    feature_category TEXT NOT NULL,
    feature_name TEXT NOT NULL,
    description TEXT,
    default_enabled BOOLEAN DEFAULT 0,
    default_use_cases TEXT,  -- JSON array of use case names for auto-selection
    template_placeholder TEXT,
    affects_documents TEXT,  -- JSON array
    display_order INTEGER DEFAULT 0,
    active BOOLEAN DEFAULT 1,

    -- Effort estimation (internal use only, not shown in customer documents)
    internal_effort_days REAL,           -- Person days (Hypatos internal)
    internal_effort_multiplier REAL,     -- Multiplier applied to internal effort

    -- Customer effort estimation (may be shown in customer documents)
    external_effort_days REAL,           -- Person days (customer side)
    external_effort_multiplier REAL      -- Multiplier applied to external effort
);

-- Feature requirement-solution mappings (used in Solution Design Document)
CREATE TABLE IF NOT EXISTS feature_requirements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    feature_code TEXT NOT NULL,
    requirement TEXT NOT NULL,
    description TEXT,
    solution TEXT,
    display_order INTEGER DEFAULT 0,

    FOREIGN KEY (feature_code) REFERENCES feature_definitions(feature_code) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_feature_requirements_code ON feature_requirements(feature_code, display_order);

-- Template variable mappings (for documentation and validation)
CREATE TABLE IF NOT EXISTS template_variables (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    variable_name TEXT UNIQUE NOT NULL,
    description TEXT,
    data_type TEXT CHECK(data_type IN ('text', 'date', 'number', 'boolean', 'list', 'table')),
    source_field TEXT,
    required BOOLEAN DEFAULT 0,
    default_value TEXT,
    format_pattern TEXT
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_submissions_uuid ON submissions(submission_uuid);
CREATE INDEX IF NOT EXISTS idx_submissions_customer ON submissions(customer_name);
CREATE INDEX IF NOT EXISTS idx_submissions_created ON submissions(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_submissions_status ON submissions(status);
CREATE INDEX IF NOT EXISTS idx_doc_types_submission ON submission_document_types(submission_id);
CREATE INDEX IF NOT EXISTS idx_core_features_submission ON submission_core_features(submission_id);
CREATE INDEX IF NOT EXISTS idx_validation_features_submission ON submission_validation_features(submission_id);
CREATE INDEX IF NOT EXISTS idx_integrations_submission ON submission_integrations(submission_id);
CREATE INDEX IF NOT EXISTS idx_governance_submission ON submission_governance(submission_id);
CREATE INDEX IF NOT EXISTS idx_generated_docs_submission ON generated_documents(submission_id);
CREATE INDEX IF NOT EXISTS idx_feature_defs_category ON feature_definitions(feature_category, display_order);
