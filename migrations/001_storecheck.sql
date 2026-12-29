CREATE TABLE regions (
    id VARCHAR(8) PRIMARY KEY,
    name VARCHAR(60) NOT NULL
);

CREATE TABLE stores (
    id VARCHAR(8) PRIMARY KEY,
    region_id VARCHAR(8) NOT NULL REFERENCES regions(id),
    name VARCHAR(80) NOT NULL,
    address VARCHAR(160) NOT NULL
);
CREATE INDEX ix_stores_region_id ON stores (region_id);

CREATE TABLE categories (
    id VARCHAR(8) PRIMARY KEY,
    name VARCHAR(60) NOT NULL,
    asset VARCHAR(32) NOT NULL
);

CREATE TABLE inspections (
    id INTEGER PRIMARY KEY,
    code VARCHAR(16) NOT NULL UNIQUE,
    store_id VARCHAR(8) NOT NULL REFERENCES stores(id),
    category_id VARCHAR(8) NOT NULL REFERENCES categories(id),
    title VARCHAR(140) NOT NULL,
    status VARCHAR(16) NOT NULL,
    priority VARCHAR(16) NOT NULL,
    assignee VARCHAR(40) NOT NULL,
    scheduled_at TIMESTAMPTZ NOT NULL,
    score INTEGER NOT NULL DEFAULT 0,
    notes TEXT NOT NULL DEFAULT '',
    CONSTRAINT ck_inspections_status CHECK (status IN ('pending', 'in_progress', 'done')),
    CONSTRAINT ck_inspections_priority CHECK (priority IN ('high', 'normal', 'low'))
);
CREATE INDEX ix_inspections_store_scheduled ON inspections (store_id, scheduled_at);
CREATE INDEX ix_inspections_status_scheduled ON inspections (status, scheduled_at);
