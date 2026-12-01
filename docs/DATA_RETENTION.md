# InterviewAI Candidate Data Retention

Status: Proposed development policy.
Requires project guide approval before enforcement.

## Stored information

- Candidate account name and email.
- Hashed passwords.
- Interview scheduling information.
- Job descriptions and extracted competencies.
- Interview questions and candidate answers.
- Provisional assessment reports.
- Interview integrity observations.
- Legacy identity verification metadata, if used.

## Proposed retention periods

| Data | Proposed retention |
|---|---|
| Candidate account | Until account deletion |
| Interview history | 180 days after closure |
| Assessment reports | Same as associated interview |
| Security observations | 90 days after interview closure |
| Temporary audio files | Remove after processing |
| Camera frames | Process transiently; no intentional archive |
| Synthetic test records | Remove after verification |

## Deletion

Database foreign keys support cascading deletion
of candidate-owned records.

Permanent account deletion must require authenticated
ownership, recent credential confirmation and explicit
candidate consent.

Automatic deletion is not enabled.

Database backups, logs and in-memory caches require
separate retention and cleanup procedures.

## Assessment and integrity limitations

AI assessment results are provisional.

Browser integrity observations do not establish cheating,
legal identity or candidate impersonation.

No automatic assessment-score deductions are based solely
on browser integrity observations.

## Deployment

Retention enforcement, HTTPS, backup management and
production access controls must be reviewed before
deployment on college infrastructure.
