-- Initialize schema and sample data for Postgres MCP testing
CREATE SCHEMA IF NOT EXISTS demo;

CREATE TABLE IF NOT EXISTS demo.notes (
  id SERIAL PRIMARY KEY,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now()
);

INSERT INTO demo.notes (title, body)
VALUES
  ('Welcome', 'Hello from OpenMcpHub Postgres!'),
  ('Second', 'This is a sample row for MCP testing.')
ON CONFLICT DO NOTHING;
