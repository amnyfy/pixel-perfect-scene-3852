import {
  useEffect,
  useState,
  useRef,
} from "react";

import type { RefObject } from "react";

import { Button } from "@/components/ui/button";
import { passkeyService } from "@/services/passkey-service";
import { usePassiveCamera } from "@/hooks/use-passive-camera";

interface Props {
  interviewId: string;
  videoRef: RefObject<HTMLVideoElement | null>;
  cameraReady: boolean;
  onPassed: (passed: boolean) => void;
}

const issueMessages: Record<string, string> = {
  no_face: "Position your face in the camera.",
  multiple_faces: "Only one person should be visible.",
  too_dark: "Increase the lighting.",
  too_bright: "Reduce direct lighting.",
  too_blurry: "Keep the camera steady.",
  too_far: "Move slightly closer.",
  too_close: "Move slightly farther away.",
  face_size_unavailable: "Adjust your camera position.",
};

export function PassiveVerification({
  interviewId,
  videoRef,
  cameraReady,
  onPassed,
}: Props) {
  const [consented, setConsented] = useState(false);
  const [policyVersion, setPolicyVersion] = useState("");
  const [registered, setRegistered] = useState(false);
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const [revision, setRevision] = useState(0);

  const lock = useRef(false);

  useEffect(() => {
    let cancelled = false;

    setLoaded(false);
    setConsented(false);
    setRegistered(false);

    Promise.all([
      passkeyService.enrollmentStatus(),
      passkeyService.status(),
    ]).then(([enrollment, passkeys]) => {
      if (cancelled) return;

      setPolicyVersion(enrollment.policy_version);
      setConsented(
        enrollment.status === "consent_recorded"
      );
      setRegistered(passkeys.registered);
      setLoaded(true);
      setError("");

    }).catch(error => {
      if (!cancelled) {
        setError(
          error instanceof Error
            ? error.message
            : "Verification unavailable."
        );
      }
    });

    return () => {
      cancelled = true;
    };
  }, [interviewId, revision]);

  const camera = usePassiveCamera(
    interviewId,
    videoRef,
    loaded && consented && cameraReady,
  );

  const passed = Boolean(
    loaded &&
    consented &&
    cameraReady &&
    camera.readiness?.readiness_checks_passed
  );

  useEffect(() => {
    onPassed(passed);
  }, [passed, onPassed]);

  useEffect(() => {
    return () => onPassed(false);
  }, [onPassed]);

  async function run(action: () => Promise<void>) {
    if (lock.current) return;

    lock.current = true;
    setBusy(true);
    setError("");

    try {
      await action();
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "Verification failed."
      );
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }

  const supported =
    typeof window !== "undefined" &&
    window.isSecureContext &&
    typeof PublicKeyCredential !== "undefined";

  return (
    <section
      className="space-y-4 rounded-xl border bg-card p-5"
      aria-label="Candidate verification"
    >
      <div>
        <h2 className="text-lg font-semibold">
          Candidate verification
        </h2>

        <p className="text-sm text-muted-foreground">
          Authenticate your account and prepare your camera.
        </p>
      </div>

      {!loaded && (
        <Button
          variant="outline"
          onClick={() => setRevision(n => n + 1)}
        >
          Retry loading verification
        </Button>
      )}

      {loaded && !consented && (
        <div className="space-y-3">
          <p className="text-sm">
            Periodic camera frames are processed by
            the InterviewAI server to assess face
            count and image quality.
          </p>

          <Button
            disabled={busy || !policyVersion}
            onClick={() => void run(async () => {
              await passkeyService.consent(policyVersion);
              setConsented(true);
            })}
          >
            Accept camera processing
          </Button>
        </div>
      )}

      {loaded && consented && !registered && (
        <div className="space-y-3">
          <label
            htmlFor="passkey-password"
            className="text-sm font-medium"
          >
            Confirm account password
          </label>

          <input
            id="passkey-password"
            type="password"
            autoComplete="current-password"
            className="w-full rounded-md border bg-background p-2"
            value={password}
            disabled={busy}
            onChange={event =>
              setPassword(event.target.value)
            }
          />

          <Button
            disabled={busy || !password || !supported}
            onClick={() => void run(async () => {
              try {
                await passkeyService.register(password);
                setRegistered(true);
              } finally {
                setPassword("");
              }
            })}
          >
            Register passkey
          </Button>
        </div>
      )}

      {loaded && consented && registered && (
        <Button
          disabled={busy || !supported}
          onClick={() => void run(async () => {
            await passkeyService.authenticate(interviewId);
          })}
        >
          {camera.readiness?.passkey_authenticated
            ? "Refresh passkey authentication"
            : "Authenticate with passkey"}
        </Button>
      )}

      {consented && (
        <div className="space-y-2 rounded-lg border p-3 text-sm">
          <p>
            Passkey: {
              camera.readiness?.passkey_authenticated
                ? "Authenticated"
                : "Pending"
            }
          </p>

          <p>
            Camera: {
              camera.readiness?.camera_ready
                ? "Ready"
                : "Checking"
            }
          </p>

          {camera.observation?.issues.map(issue => (
            <p key={issue}>
              {issueMessages[issue] ?? issue}
            </p>
          ))}

          <p className="font-medium" aria-live="polite">
            {passed
              ? "Readiness checks passed."
              : "Sit naturally in front of the camera."}
          </p>
        </div>
      )}

      {!supported && (
        <p role="alert" className="text-sm">
          Passkeys require a compatible browser
          and secure origin.
        </p>
      )}

      {(error || camera.error) && (
        <p role="alert" className="text-sm text-destructive">
          {error || camera.error}
        </p>
      )}

      {consented && (
        <Button
          variant="ghost"
          disabled={busy}
          onClick={() => void run(async () => {
            await passkeyService.withdrawConsent();
            setConsented(false);
            onPassed(false);
          })}
        >
          Withdraw camera consent
        </Button>
      )}

      <p className="text-xs text-muted-foreground">
        These checks establish account authentication
        and camera readiness, not physical identity
        or validated liveness.
      </p>
    </section>
  );
}
