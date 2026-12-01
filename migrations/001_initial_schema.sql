-- Initial schema for lab data pipeline
-- Run with: psql -U lab_user -d lab_data -f migrations/001_initial_schema.sql

-- Enable UUID extension if needed
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Main lab results table
CREATE TABLE IF NOT EXISTS lab_results (
    sample_id VARCHAR(50) PRIMARY KEY,
    animal_id VARCHAR(50) NOT NULL,
    animal_type VARCHAR(30) NOT NULL,
    breed VARCHAR(100) NOT NULL,
    test_type VARCHAR(20) NOT NULL,
    result_value NUMERIC(12, 4) NOT NULL,
    unit VARCHAR(20) NOT NULL,
    collected_date DATE NOT NULL,
    clinic VARCHAR(100) NOT NULL,
    loaded_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_lab_results_animal_id ON lab_results(animal_id);
CREATE INDEX IF NOT EXISTS idx_lab_results_test_type ON lab_results(test_type);
CREATE INDEX IF NOT EXISTS idx_lab_results_collected_date ON lab_results(collected_date);
CREATE INDEX IF NOT EXISTS idx_lab_results_clinic ON lab_results(clinic);
CREATE INDEX IF NOT EXISTS idx_lab_results_animal_type ON lab_results(animal_type);

-- Validation report table (for tracking bad rows)
CREATE TABLE IF NOT EXISTS validation_reports (
    id BIGSERIAL PRIMARY KEY,
    sample_id VARCHAR(50),
    animal_id VARCHAR(50),
    animal_type VARCHAR(30),
    breed VARCHAR(100),
    test_type VARCHAR(20),
    result_value NUMERIC(12, 4),
    unit VARCHAR(20),
    collected_date VARCHAR(50),
    clinic VARCHAR(100),
    errors TEXT NOT NULL,
    row_index INTEGER,
    validated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index for validation reports
CREATE INDEX IF NOT EXISTS idx_validation_reports_validated_at ON validation_reports(validated_at);

-- View for quick data quality overview
CREATE OR REPLACE VIEW data_quality_summary AS
SELECT
    COUNT(*) AS total_rows,
    COUNT(*) FILTER (WHERE test_type IN (
        'CBC','WBC','RBC','HGB','HCT','PLT','GLU','CREA','BUN',
        'ALT','AST','ALP','TBIL','CHOL','TRIG','HDL','LDL','TSH','FT4','VITD'
    )) AS valid_test_types,
    COUNT(*) FILTER (WHERE test_type NOT IN (
        'CBC','WBC','RBC','HGB','HCT','PLT','GLU','CREA','BUN',
        'ALT','AST','ALP','TBIL','CHOL','TRIG','HDL','LDL','TSH','FT4','VITD'
    )) AS invalid_test_types,
    COUNT(DISTINCT animal_id) AS unique_animals,
    COUNT(DISTINCT sample_id) AS unique_samples,
    COUNT(DISTINCT clinic) AS unique_clinics,
    MIN(collected_date) AS earliest_date,
    MAX(collected_date) AS latest_date
FROM lab_results;