ALTER TABLE conversations
 ADD COLUMN state jsonb NOT NULL DEFAULT '{}',
 ADD COLUMN revision bigint NOT NULL DEFAULT 0,
 ADD COLUMN busy_until timestamptz,
 ADD COLUMN updated timestamptz NOT NULL DEFAULT now();
ALTER TABLE messages ADD COLUMN payload jsonb NOT NULL DEFAULT '{}';
CREATE INDEX recent_threads ON conversations(uid,updated DESC);

