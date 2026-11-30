BEGIN;

ALTER TABLE interview_security_events
ADD COLUMN IF NOT EXISTS client_event_id UUID;

CREATE UNIQUE INDEX IF NOT EXISTS
    uq_interview_security_client_event
ON interview_security_events (
    interview_id,
    client_event_id
)
WHERE client_event_id IS NOT NULL;

COMMIT;
