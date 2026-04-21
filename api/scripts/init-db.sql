-- IronLog API — PostgreSQL initialization script
-- Runs automatically on first container start

-- Create database (if not exists)
SELECT 'CREATE DATABASE ironlog'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'ironlog')\gexec

SELECT 'CREATE DATABASE ironlog_test'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'ironlog_test')\gexec

-- Enable pgvector extension for future AI features
CREATE EXTENSION IF NOT EXISTS pgvector;

-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE ironlog TO postgres;
GRANT ALL PRIVILEGES ON DATABASE ironlog_test TO postgres;
