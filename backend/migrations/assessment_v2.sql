BEGIN;

ALTER TABLE assessment_reports
    ALTER COLUMN score DROP NOT NULL;

ALTER TABLE assessment_reports
    ADD COLUMN IF NOT EXISTS assessment_details JSONB;

COMMIT;
