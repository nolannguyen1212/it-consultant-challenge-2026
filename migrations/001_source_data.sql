CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    customer_type TEXT NOT NULL,
    phone TEXT NOT NULL
);

CREATE TABLE orders (
    order_id TEXT PRIMARY KEY,
    country TEXT NOT NULL,
    store_id TEXT NOT NULL,
    customer_id TEXT NOT NULL REFERENCES customers (customer_id),
    created_at TEXT NOT NULL,
    promised_date TEXT NOT NULL,
    window_start TEXT NOT NULL,
    window_end TEXT NOT NULL,
    address TEXT NOT NULL
);

CREATE TABLE order_lines (
    line_id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES orders (order_id),
    line_no INTEGER NOT NULL,
    sku TEXT NOT NULL,
    description TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    unit TEXT NOT NULL,
    source TEXT NOT NULL,
    supplier_id TEXT,
    purchase_order_id TEXT UNIQUE
);

CREATE TABLE shipments (
    shipment_id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL UNIQUE REFERENCES orders (order_id),
    carrier TEXT NOT NULL,
    planned_departure TEXT NOT NULL,
    dispatch_cutoff TEXT NOT NULL
);

CREATE TABLE events (
    event_id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES orders (order_id),
    type TEXT NOT NULL,
    at TEXT NOT NULL,
    source TEXT NOT NULL,
    line_id TEXT,
    shipment_id TEXT,
    confirmed_date TEXT,
    reason TEXT
);

CREATE INDEX events_by_order ON events (order_id, at);

CREATE TABLE source_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    country TEXT NOT NULL,
    source TEXT NOT NULL,
    at TEXT NOT NULL,
    accepted INTEGER NOT NULL
);

CREATE TABLE quarantine (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    country TEXT NOT NULL,
    source TEXT NOT NULL,
    record_key TEXT NOT NULL,
    reason TEXT NOT NULL,
    raw TEXT NOT NULL,
    at TEXT NOT NULL,
    UNIQUE (country, source, raw)
);

CREATE TABLE supplier_emails (
    email_id TEXT PRIMARY KEY,
    sender TEXT NOT NULL,
    subject TEXT NOT NULL,
    received_at TEXT NOT NULL,
    body TEXT NOT NULL
);

CREATE TABLE data_freshness (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    synced_to TEXT NOT NULL
);
