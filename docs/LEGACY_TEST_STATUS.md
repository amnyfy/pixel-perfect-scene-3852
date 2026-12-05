# Legacy Test Status

Six standalone test scripts were imported during
unrestricted unittest discovery.

They are not included in the automated unittest
regression runner and require separate validation.

## Outstanding issues

- Assessment accuracy: nullable score compatibility.
- Assessment resistance: unanswered-score assertion.
- Audio integration: live account authentication.
- Cross-account security: import-time SystemExit.
- Interview session: invalid test password length.
- TTS integration: active question prerequisite.

## Resolution policy

Do not weaken production validation or assessment
policies to satisfy outdated test assumptions.

Use isolated synthetic accounts and interviews for
future live integration tests.

Do not print passwords, JWTs or private credentials
in test output.

## Module 14

Automated regression and browser acceptance are
separate verification milestones.

Real-device WebAuthn acceptance remains pending.
