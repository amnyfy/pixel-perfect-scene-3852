# Candidate Self-Enrollment

Policy version: candidate-enrollment-v1

## Purpose

Account-linked enrollment for InterviewAI.

## Current implementation

- Explicit enrollment consent.
- Authenticated account ownership.
- Consent timestamp and policy version.
- Consent withdrawal.
- Account-linked database records.

## Data minimization

This implementation does not collect photographs,
video recordings, government identification,
college records or biometric templates.

## Limitations

Consent is not proof of identity.

Self-declared identity is not independently verified.

Face presence is not identity matching or validated
presentation-attack detection.

No new verification mechanism is authorized to
replace existing interview security until validated.

## Withdrawal

Candidates may withdraw enrollment consent.

The minimal consent record retains withdrawal
status and timestamp.

Account deletion cascades to the enrollment record.

Any future biometric processing requires a separate
policy, explicit consent, deletion controls and
independent security and accuracy evaluation.
