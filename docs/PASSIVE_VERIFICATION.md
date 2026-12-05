# InterviewAI Passive Verification

## Objective

Replace mandatory instructed head movements with
a more convenient account authentication and
automatic camera readiness workflow.

## Architecture

- Existing JWT account authentication.
- Explicit camera processing consent.
- WebAuthn passkey registration.
- Password confirmation before registration.
- PostgreSQL public-key credential storage.
- Interview-specific authentication challenges.
- Short-lived authentication grants.
- Login-token binding.
- Local MediaPipe camera analysis.
- Consecutive camera readiness observations.
- Exact duplicate-frame detection.
- Consent and interview-state invalidation.

## Privacy

The passive camera workflow is designed not to
persist camera frames or biometric templates.

Passkey private keys remain with the authenticator.

Camera processing consent can be withdrawn.

## Security limitations

Passkeys authenticate control of an enrolled
credential, not legal or physical identity.

Camera readiness is not validated liveness.

Exact duplicate-frame detection does not prevent
all replay attacks or synthetic video attacks.

Process-local authorization state requires further
design before multi-worker production deployment.

## Development configuration

Relying party: localhost
Frontend origin: http://localhost:8081

Production deployment requires an appropriate
HTTPS origin and relying-party configuration.

## Acceptance status

Automated tests and real-browser acceptance
must be evaluated separately.

Real-device passkey registration and authentication
remain pending browser acceptance testing.

The existing interview security gate remains
the active fallback until the replacement
workflow is validated and integrated.
