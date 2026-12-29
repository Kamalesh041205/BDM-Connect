PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS bdms (
    bdm_id TEXT PRIMARY KEY,
    bdm_name TEXT NOT NULL,
    territory TEXT NOT NULL,
    phone TEXT,
    joined_date TEXT
);

CREATE TABLE IF NOT EXISTS outlets (
    outlet_id TEXT PRIMARY KEY,
    outlet_name TEXT NOT NULL,
    outlet_type TEXT NOT NULL,
    town_raw TEXT,
    territory TEXT NOT NULL,
    bdm_id TEXT,
    owner_name TEXT,
    phone TEXT,
    onboarded_date TEXT,
    credit_days TEXT,
    latitude REAL,
    longitude REAL,
    source_status TEXT,
    FOREIGN KEY (bdm_id) REFERENCES bdms(bdm_id)
);

CREATE TABLE IF NOT EXISTS billing (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    outlet_id TEXT NOT NULL,
    billing_month TEXT NOT NULL,
    units INTEGER NOT NULL DEFAULT 0,
    billing_amount REAL NOT NULL DEFAULT 0.0,
    UNIQUE(outlet_id, billing_month),
    FOREIGN KEY (outlet_id) REFERENCES outlets(outlet_id)
);

CREATE TABLE IF NOT EXISTS imported_visits (
    visit_id TEXT PRIMARY KEY,
    bdm_id TEXT,
    bdm_name TEXT,
    outlet_id TEXT,
    outlet_name TEXT,
    visit_date TEXT,
    check_in TEXT,
    duration_mins INTEGER,
    purpose TEXT,
    remarks TEXT,
    FOREIGN KEY (bdm_id) REFERENCES bdms(bdm_id),
    FOREIGN KEY (outlet_id) REFERENCES outlets(outlet_id)
);

CREATE TABLE IF NOT EXISTS visit_plans (
    plan_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bdm_id TEXT NOT NULL,
    visit_date TEXT NOT NULL,
    outlet_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PLANNED' CHECK (status IN ('PLANNED', 'COMPLETED', 'REMOVED')),
    created_at TEXT NOT NULL,
    UNIQUE(bdm_id, visit_date, outlet_id),
    FOREIGN KEY (bdm_id) REFERENCES bdms(bdm_id),
    FOREIGN KEY (outlet_id) REFERENCES outlets(outlet_id)
);

CREATE TABLE IF NOT EXISTS visits (
    visit_id TEXT PRIMARY KEY,
    outlet_id TEXT NOT NULL,
    bdm_id TEXT NOT NULL,
    visit_date TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT,
    latitude REAL,
    longitude REAL,
    location_accuracy REAL,
    location_captured_at TEXT,
    location_status TEXT NOT NULL DEFAULT 'UNAVAILABLE',
    distance_meters REAL,
    qr_confirmed INTEGER NOT NULL DEFAULT 0,
    verification_status TEXT NOT NULL DEFAULT 'MANUAL_FALLBACK',
    visit_status TEXT NOT NULL DEFAULT 'IN_PROGRESS' CHECK (visit_status IN ('IN_PROGRESS', 'COMPLETED')),
    duration_seconds INTEGER,
    FOREIGN KEY (outlet_id) REFERENCES outlets(outlet_id),
    FOREIGN KEY (bdm_id) REFERENCES bdms(bdm_id)
);

CREATE TABLE IF NOT EXISTS visit_checklist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id TEXT NOT NULL,
    question TEXT NOT NULL,
    answer INTEGER NOT NULL DEFAULT 0,
    notes TEXT,
    is_required INTEGER NOT NULL DEFAULT 1,
    display_order INTEGER NOT NULL DEFAULT 1,
    UNIQUE(visit_id, display_order),
    FOREIGN KEY (visit_id) REFERENCES visits(visit_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS visit_outcomes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id TEXT UNIQUE NOT NULL,
    issue_category TEXT,
    issue_description TEXT,
    agreed_action TEXT,
    order_received INTEGER NOT NULL DEFAULT 0,
    order_amount REAL NOT NULL DEFAULT 0.0,
    payment_collected INTEGER NOT NULL DEFAULT 0,
    payment_amount REAL NOT NULL DEFAULT 0.0,
    payment_method TEXT,
    outstanding_amount REAL,
    followup_required INTEGER NOT NULL DEFAULT 0,
    followup_date TEXT,
    followup_action TEXT,
    responsible_person TEXT,
    FOREIGN KEY (visit_id) REFERENCES visits(visit_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS outlet_checklist_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    outlet_type TEXT NOT NULL,
    question TEXT NOT NULL,
    is_required INTEGER NOT NULL DEFAULT 1,
    display_order INTEGER NOT NULL,
    UNIQUE(outlet_type, display_order)
);

CREATE TABLE IF NOT EXISTS import_warnings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_file TEXT NOT NULL,
    row_ref TEXT,
    warning_message TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_outlets_bdm ON outlets(bdm_id);
CREATE INDEX IF NOT EXISTS idx_outlets_territory ON outlets(territory);
CREATE INDEX IF NOT EXISTS idx_billing_outlet_month ON billing(outlet_id, billing_month);
CREATE INDEX IF NOT EXISTS idx_imported_visits_outlet ON imported_visits(outlet_id);
CREATE INDEX IF NOT EXISTS idx_imported_visits_bdm ON imported_visits(bdm_id);
CREATE INDEX IF NOT EXISTS idx_visits_bdm_date ON visits(bdm_id, visit_date);
CREATE INDEX IF NOT EXISTS idx_visits_outlet ON visits(outlet_id);
CREATE INDEX IF NOT EXISTS idx_visit_plans_bdm_date ON visit_plans(bdm_id, visit_date);
