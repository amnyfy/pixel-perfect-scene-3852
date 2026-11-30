import {
  useCallback,
  useEffect,
  useState,
} from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import {
  identityService,
  type IdentityRecord,
} from "@/services/identity-service";

interface Props {
  onVerified: (verified: boolean) => void;
}

export function IdentityVerification({
  onVerified,
}: Props) {
  const [record, setRecord] =
    useState<IdentityRecord | null>(null);

  const [name, setName] = useState("");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    setBusy(true);
    setError("");

    try {
      const result = await identityService.getStatus();
      setRecord(result);
    } catch {
      setRecord(null);
      setError("Unable to check verification status.");
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    onVerified(record?.status === "verified");

    return () => onVerified(false);
  }, [record, onVerified]);

  async function enroll() {
    if (busy || !consent || name.trim().length < 2) {
      return;
    }

    setBusy(true);
    setError("");

    try {
      const result = await identityService.enroll(
        name.trim(),
        consent
      );

      setRecord(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Enrollment failed."
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-4 rounded-xl border p-5">
      <div>
        <h3 className="font-semibold">
          Candidate identity verification
        </h3>

        <p className="text-sm text-muted-foreground">
          Verify your identity before beginning the interview.
        </p>
      </div>

      {record?.status === "verified" && (
        <p className="rounded-md bg-green-500/10 p-3 text-sm text-green-600">
          Identity approved by an authorized reviewer.
        </p>
      )}

      {record?.status === "pending" && (
        <p className="rounded-md bg-amber-500/10 p-3 text-sm text-amber-600">
          Verification is awaiting reviewer approval.
        </p>
      )}

      {record?.status === "rejected" && (
        <p className="text-sm text-destructive">
          Verification was not approved. You may reapply.
        </p>
      )}

      {(record?.status === "not_enrolled" ||
        record?.status === "rejected") && (
        <div className="space-y-3">
          <Input
            aria-label="Full name"
            placeholder="Full name"
            maxLength={150}
            value={name}
            onChange={(e) => setName(e.target.value)}
          />

          <label className="flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) =>
                setConsent(e.target.checked)
              }
            />

            <span>
              I consent to account-linked identity review.
              My name and verification status will be stored.
            </span>
          </label>

          <Button
            type="button"
            disabled={
              busy ||
              !consent ||
              name.trim().length < 2
            }
            onClick={() => void enroll()}
          >
            Request verification
          </Button>
        </div>
      )}

      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}

      <Button
        type="button"
        variant="outline"
        disabled={busy}
        onClick={() => void refresh()}
      >
        {busy ? "Checking..." : "Refresh verification"}
      </Button>
    </section>
  );
}
