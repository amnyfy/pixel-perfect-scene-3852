# InterviewAI Training Data Policy

Policy version: 1.0
Status: Development prototype

## Consent

- Participation is optional and disabled by default.
- Consent is independent of interview access.
- Consent is account-specific and versioned.
- Candidates can withdraw consent.
- Policy changes require renewed consent.

## Eligibility

- No retrospective collection of interviews completed
  before the applicable consent grant.
- Consent must be checked before collection, export
  and training.
- Only eligible, completed interview examples may
  enter the future dataset pipeline.

## Excluded data

- Passwords and password hashes.
- Authentication tokens and secrets.
- Account names and email addresses.
- Camera frames and biometric observations.
- Audio recordings.
- Proctoring and security event records.
- Raw resumes and job description documents.

Free-text questions and answers require privacy
screening because they may contain personal data.

## Training quality

Existing automated assessments are provisional.
They must not be treated as verified ground truth.

Training examples require independent quality
validation before admission.

## Withdrawal and deletion

Future collection and training use must stop
following withdrawal.

Future dataset infrastructure must support removal
of withdrawn or deleted accounts' unused examples
and invalidation of affected pending exports.

Deleting source data does not automatically remove
its influence from previously trained model weights.

## Deployment

No automatic deployment of newly trained models.
Evaluation, versioning and rollback are required.

## Current implementation boundary

Module 12.1 implements consent storage and APIs.
Dataset collection, export, deletion propagation,
fine-tuning and model deployment are not implemented
by this module.

## Module 12.2 implementation

A separate training_examples table stores
quarantined question-and-answer examples.

Collection requires:
- Current and active account-specific consent.
- Interview start after the current consent grant.
- A completed interview and saved report.
- A complete and correctly ordered transcript.
- Preliminary privacy and instruction screening.

The collector does not copy automated assessment
labels, raw job descriptions, account profile fields,
audio, camera frames or security observations.

Internal account and interview references are retained
for withdrawal and deletion propagation. Therefore,
the quarantine database is not anonymous.

Privacy screening is heuristic and incomplete.
All examples require independent review before
any future training export.

Consent withdrawal removes stored unused examples
in the same database transaction.

Account and interview deletion cascade to examples.

Automatic collection and real candidate collection
are not enabled by this development batch.
No training export or model update is performed.

## Module 12.3 quality screening

The dataset quality engine performs deterministic
privacy, repetition, manipulation and duplicate checks.

Batch-level controls limit contributions from
individual accounts and interviews.

The read-only database audit revalidates consent
and verifies stored examples against source messages.

Passing these checks does not establish factual
correctness, fairness or training suitability.

All screened examples remain quarantined.

No candidate answer becomes a trusted training label
without independent correctness validation.

Contribution limits apply within each screened batch,
not across all historical datasets.

Privacy and poisoning detection remain heuristic.
False positives and false negatives are possible.

No training export, model update or automatic
approval is enabled by this module.

## Module 12.5 model evaluation

A separate development benchmark evaluates
question generation across Technical, HR and
Behavioral interview categories.

Reports record the model digest, benchmark hash,
generation settings, output text and latency.

Automated metrics measure structural validity,
keyword-based topic relevance, approximate
duplicate detection and inference reliability.

These metrics do not establish factual accuracy,
difficulty alignment, fairness or overall
interview quality.

The benchmark must not be included in training data.
A separate held-out evaluation dataset and
independent review are required before deployment.

Latency comparisons require equivalent hardware
and runtime conditions.

Passing automated comparison gates does not
authorize model deployment.

Assessment-model accuracy requires a separate
independently labeled benchmark.

## Module 12.6 model registry

Question-generation model versions are tracked
in a local registry using unique version identifiers
and model digests.

Candidate models progress through registered,
evaluated, approved or rejected states.

Evaluation and approval do not automatically
activate a model.

Explicit confirmation is required for registry
activation and rollback.

The existing baseline is registered as the
operational reference, not as a certified model.

Registry state is excluded from Git and updated
using file locking and atomic file replacement.

The registry is currently a development prototype.
It is not connected to live inference routing.

Evaluation and reviewer metadata are not
cryptographic proof of independent approval.
Trusted evidence verification, operator
authorization and runtime model digest checks
are required before live deployment.

Rollback currently restores registry selection,
not the running inference service.

Assessment models require a separate registry
and independently validated evaluation criteria.

## Module 12.7 training orchestration

Training jobs have unique identifiers, persistent
state, input file fingerprints and lifecycle history.

Training and validation datasets must pass
structural eligibility and split validation.

An exclusive local worker lock prevents concurrent
execution through the orchestration controller.

Training requires explicit operator confirmation
and both training and GPU environment flags.

Failed or interrupted jobs are not automatically
retried. Recovery marks abandoned active jobs
as interrupted.

Training completion does not authorize deployment.

Candidate answer collection is not equivalent
to a verified question-generation training dataset.

The current orchestration prototype does not
automatically export candidate answers or start
training when interviews are completed.

Dataset fingerprints detect file changes at
verification boundaries. Immutable input snapshots
and stronger provenance controls are required
before production training.

Worker recovery requires confirmation that no
orphaned GPU training subprocess remains active.

The GPU execution path, actual adapter validation,
Ollama conversion, independent evaluation and live
deployment integration remain pending.

Local environment flags are operator safeguards,
not authenticated authorization mechanisms.
