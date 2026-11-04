CREATE TABLE clock (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    now TEXT NOT NULL
);

CREATE TABLE extractions (
    email_id TEXT PRIMARY KEY REFERENCES supplier_emails (email_id),
    ai_status TEXT NOT NULL,
    fields TEXT NOT NULL,
    checks TEXT NOT NULL
);

CREATE TABLE reviews (
    email_id TEXT PRIMARY KEY REFERENCES supplier_emails (email_id),
    decision TEXT NOT NULL,
    purchase_order_id TEXT,
    delivery_date TEXT,
    quantity INTEGER,
    reviewed_by TEXT NOT NULL,
    reviewed_at TEXT NOT NULL
);

CREATE TABLE plans (
    plan_id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES orders (order_id),
    content TEXT NOT NULL,
    confirmed_by TEXT NOT NULL,
    confirmed_at TEXT NOT NULL
);

CREATE TABLE messages (
    message_id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES orders (order_id),
    plan_id TEXT NOT NULL REFERENCES plans (plan_id),
    recipient TEXT NOT NULL,
    body TEXT NOT NULL,
    template TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);
