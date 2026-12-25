-- The laboratory notebook. Bad readings are kept and flagged, never deleted.

CREATE TABLE instruments (
    id             text PRIMARY KEY,
    name           text NOT NULL,
    gateway        text NOT NULL,
    address        text NOT NULL,
    serial         bigint NOT NULL,
    unit           text NOT NULL,
    range_min      double precision NOT NULL,
    range_max      double precision NOT NULL,
    accuracy       double precision NOT NULL,
    location       text NOT NULL,
    calibrated_on  date NOT NULL,      -- simulated date
    calibration_due date NOT NULL,     -- simulated date
    in_service     boolean NOT NULL DEFAULT true
);

CREATE TABLE equipment_log (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    instrument_id text NOT NULL REFERENCES instruments (id),
    written_at    timestamptz NOT NULL DEFAULT now(),
    written_by    text NOT NULL,
    kind          text NOT NULL,
    note          text NOT NULL
);

CREATE TABLE readings (
    instrument_id text NOT NULL REFERENCES instruments (id),
    measured_at   timestamptz NOT NULL,   -- gateway clock
    received_at   timestamptz NOT NULL,   -- server clock
    value         double precision,       -- empty when the instrument gave no value
    flag          text NOT NULL,          -- only 'good' may be used in a result
    buffered      boolean NOT NULL DEFAULT false,
    PRIMARY KEY (instrument_id, measured_at)
);
CREATE INDEX readings_by_time ON readings (measured_at);

CREATE TABLE gateways (
    name           text PRIMARY KEY,
    online         boolean NOT NULL,
    last_heartbeat timestamptz,
    clock_error_s  double precision NOT NULL DEFAULT 0
);

CREATE TABLE incidents (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code        text NOT NULL,
    subject     text NOT NULL,
    severity    text NOT NULL,
    evidence    text NOT NULL,
    affected    text NOT NULL DEFAULT '',
    opened_at   timestamptz NOT NULL DEFAULT now(),
    cleared_at  timestamptz,    -- the monitor no longer sees the problem
    closed_at   timestamptz,    -- a person wrote down cause and action
    closed_by   text,
    cause       text,
    action      text
);
-- The same problem can only be active once.
CREATE UNIQUE INDEX one_active_incident ON incidents (code, subject) WHERE cleared_at IS NULL;

CREATE TABLE monitor_heartbeat (
    only_row boolean PRIMARY KEY DEFAULT true CHECK (only_row),
    seen_at  timestamptz NOT NULL
);
