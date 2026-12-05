import {
  startRegistration,
  startAuthentication,
} from "@simplewebauthn/browser";

import type {
  PublicKeyCredentialCreationOptionsJSON,
  PublicKeyCredentialRequestOptionsJSON,
} from "@simplewebauthn/browser";

import {
  authenticatedRequest,
} from "./authenticated-api";

export interface EnrollmentStatus {
  status: string;
  policy_version: string;
  identity_verified: false;
  biometric_enrolled: false;
}

export interface PasskeyStatus {
  registered: boolean;
  credential_count: number;
}

export interface VerificationReadiness {
  passkey_authenticated: boolean;
  camera_ready: boolean;
  readiness_checks_passed: boolean;
  identity_verified: false;
  liveness_verified: false;
}

export interface CameraObservation {
  face_count: number;
  face_size: string;
  brightness: number;
  sharpness: number;
  camera_ready: boolean;
  issues: string[];
  identity_verified: false;
  liveness_verified: false;
}

export const passkeyService = {
  enrollmentStatus() {
    return authenticatedRequest<EnrollmentStatus>(
      "/candidate-enrollment/status"
    );
  },

  consent(policyVersion: string) {
    return authenticatedRequest(
      "/candidate-enrollment/consent",
      {
        method: "POST",
        body: JSON.stringify({
          consent: true,
          policy_version: policyVersion,
        }),
      }
    );
  },

  withdrawConsent() {
    return authenticatedRequest(
      "/candidate-enrollment/consent",
      { method: "DELETE" }
    );
  },

  status() {
    return authenticatedRequest<PasskeyStatus>(
      "/passkeys/status"
    );
  },

  async register(password: string) {
    const optionsJSON =
      await authenticatedRequest<
        PublicKeyCredentialCreationOptionsJSON
      >(
        "/passkeys/register/options",
        {
          method: "POST",
          body: JSON.stringify({ password }),
        }
      );

    const credential = await startRegistration({
      optionsJSON,
    });

    return authenticatedRequest<{
      registered: boolean;
    }>(
      "/passkeys/register/verify",
      {
        method: "POST",
        body: JSON.stringify({ credential }),
      }
    );
  },

  async authenticate(interviewId: string) {
    const path =
      `/interviews/${interviewId}/passkey`;

    const optionsJSON =
      await authenticatedRequest<
        PublicKeyCredentialRequestOptionsJSON
      >(
        `${path}/options`,
        { method: "POST" }
      );

    const credential = await startAuthentication({
      optionsJSON,
    });

    return authenticatedRequest<{
      passkey_authenticated: boolean;
      valid_for_seconds: number;
      identity_verified: false;
    }>(
      `${path}/verify`,
      {
        method: "POST",
        body: JSON.stringify({ credential }),
      }
    );
  },

  observe(
    interviewId: string,
    image: Blob,
    signal?: AbortSignal,
  ) {
    const body = new FormData();

    body.append("file", image, "frame.jpg");

    return authenticatedRequest<CameraObservation>(
      `/interviews/${interviewId}/verification/passive/observe`,
      {
        method: "POST",
        body,
        signal: signal ?? null,
      }
    );
  },

  readiness(
    interviewId: string,
    signal?: AbortSignal,
  ) {
    return authenticatedRequest<VerificationReadiness>(
      `/interviews/${interviewId}/verification/readiness`,
      { signal: signal ?? null }
    );
  },
};
