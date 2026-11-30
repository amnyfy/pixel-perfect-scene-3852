CREATE TABLE IF NOT EXISTS candidate_verifications (
    user_id character varying(36) PRIMARY KEY
        REFERENCES users(id) ON DELETE CASCADE,

    declared_name VARCHAR(150) NOT NULL,

    status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending', 'verified', 'rejected'
        )),

    consent_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    requested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    reviewed_at TIMESTAMPTZ,

    reviewer VARCHAR(150),

    review_note VARCHAR(500)
);
