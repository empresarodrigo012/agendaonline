PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS admins (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash   TEXT NOT NULL,
    is_active       INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS clients (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 2 AND 120),
    phone           TEXT NOT NULL,
    phone_normalized TEXT NOT NULL UNIQUE,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS services (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 2 AND 120),
    description     TEXT NOT NULL DEFAULT '',
    price_cents     INTEGER NOT NULL CHECK (price_cents >= 0),
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes BETWEEN 5 AND 1440),
    buffer_minutes  INTEGER NOT NULL DEFAULT 0 CHECK (buffer_minutes BETWEEN 0 AND 1440),
    is_active       INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    sort_order      INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS bookings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id       INTEGER NOT NULL,
    service_id      INTEGER NOT NULL,
    appointment_date TEXT NOT NULL, -- ISO: YYYY-MM-DD
    start_time      TEXT NOT NULL,  -- HH:MM
    end_time        TEXT NOT NULL,  -- HH:MM, calculado no servidor
    status          TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'confirmed', 'rejected', 'cancelled')),
    requested_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    expires_at      TEXT,           -- preenchido pelo servidor para reservas pending
    decided_at      TEXT,
    decided_by      INTEGER,
    admin_note      TEXT NOT NULL DEFAULT '',
    service_name_snapshot TEXT NOT NULL,
    price_cents_snapshot INTEGER NOT NULL CHECK (price_cents_snapshot >= 0),
    duration_minutes_snapshot INTEGER NOT NULL CHECK (duration_minutes_snapshot > 0),
    buffer_minutes_snapshot INTEGER NOT NULL DEFAULT 0 CHECK (buffer_minutes_snapshot >= 0),
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE RESTRICT,
    FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE RESTRICT,
    FOREIGN KEY (decided_by) REFERENCES admins(id) ON DELETE SET NULL,
    CHECK (appointment_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    CHECK (start_time GLOB '[0-2][0-9]:[0-5][0-9]'),
    CHECK (end_time GLOB '[0-2][0-9]:[0-5][0-9]')
);

CREATE INDEX IF NOT EXISTS idx_bookings_date_status
    ON bookings (appointment_date, status);
CREATE INDEX IF NOT EXISTS idx_bookings_client
    ON bookings (client_id);
CREATE INDEX IF NOT EXISTS idx_bookings_service
    ON bookings (service_id);
CREATE INDEX IF NOT EXISTS idx_bookings_expiration
    ON bookings (status, expires_at);

CREATE TABLE IF NOT EXISTS business_hours (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    weekday         INTEGER NOT NULL UNIQUE CHECK (weekday BETWEEN 0 AND 6),
    is_open         INTEGER NOT NULL DEFAULT 1 CHECK (is_open IN (0, 1)),
    opening_time    TEXT,
    closing_time    TEXT,
    break_start     TEXT,
    break_end       TEXT,
    slot_interval_minutes INTEGER NOT NULL DEFAULT 30 CHECK (slot_interval_minutes BETWEEN 5 AND 240),
    buffer_minutes  INTEGER NOT NULL DEFAULT 0 CHECK (buffer_minutes BETWEEN 0 AND 1440),
    CHECK (
        (is_open = 0) OR
        (opening_time IS NOT NULL AND closing_time IS NOT NULL AND opening_time < closing_time)
    ),
    CHECK (
        (break_start IS NULL AND break_end IS NULL) OR
        (break_start IS NOT NULL AND break_end IS NOT NULL AND break_start < break_end)
    )
);

CREATE TABLE IF NOT EXISTS date_blocks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    block_date      TEXT NOT NULL UNIQUE,
    reason          TEXT NOT NULL DEFAULT '',
    created_by      INTEGER,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (created_by) REFERENCES admins(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS time_blocks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    block_date      TEXT NOT NULL,
    start_time      TEXT NOT NULL,
    end_time        TEXT NOT NULL,
    reason          TEXT NOT NULL DEFAULT '',
    created_by      INTEGER,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (created_by) REFERENCES admins(id) ON DELETE SET NULL,
    CHECK (start_time < end_time),
    UNIQUE (block_date, start_time, end_time)
);

CREATE INDEX IF NOT EXISTS idx_time_blocks_date
    ON time_blocks (block_date, start_time, end_time);

CREATE TABLE IF NOT EXISTS calendar_settings (
    id              INTEGER PRIMARY KEY CHECK (id = 1),
    is_open         INTEGER NOT NULL DEFAULT 1 CHECK (is_open IN (0, 1)),
    closed_message  TEXT NOT NULL DEFAULT 'No momento, nossa agenda está fechada. Volte em breve!',
    pending_expiry_minutes INTEGER NOT NULL DEFAULT 20
                    CHECK (pending_expiry_minutes BETWEEN 1 AND 10080),
    timezone        TEXT NOT NULL DEFAULT 'America/Sao_Paulo',
    updated_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS whatsapp_notifications (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id      INTEGER,
    recipient_phone TEXT NOT NULL,
    message_type    TEXT NOT NULL CHECK (message_type IN ('new_request', 'confirmed', 'rejected', 'custom')),
    message_text    TEXT NOT NULL,
    link_url        TEXT NOT NULL,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_whatsapp_booking
    ON whatsapp_notifications (booking_id);
