import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

interface Props {
  cameraReady: boolean;
  onPassed: (passed: boolean) => void;
}

export function PresenceChallenge({
  cameraReady,
  onPassed,
}: Props) {
  const [challenge, setChallenge] = useState("");
  const [response, setResponse] = useState("");
  const [passed, setPassed] = useState(false);
  const [error, setError] = useState("");

  function generateChallenge() {
    const values = new Uint32Array(1);
    crypto.getRandomValues(values);

    setChallenge(
      String(100000 + values[0]! % 900000)
    );

    setResponse("");
    setPassed(false);
    setError("");
    onPassed(false);
  }

  useEffect(() => {
    if (!cameraReady) {
      setPassed(false);
      setChallenge("");
      setResponse("");
      onPassed(false);
    }
  }, [cameraReady, onPassed]);

  useEffect(() => {
    return () => onPassed(false);
  }, [onPassed]);

  function verify() {
    if (!cameraReady || !challenge) return;

    if (response.trim() !== challenge) {
      setError("Incorrect code. Generate a new challenge.");
      setChallenge("");
      setResponse("");
      return;
    }

    setPassed(true);
    setError("");
    onPassed(true);
  }

  return (
    <section className="space-y-3 rounded-xl border p-5">
      <h3 className="font-semibold">
        Interactive presence check
      </h3>

      {!cameraReady ? (
        <p className="text-sm text-muted-foreground">
          Keep one face visible in the camera.
        </p>
      ) : passed ? (
        <p className="text-sm text-green-600">
          Presence challenge completed.
        </p>
      ) : (
        <>
          {!challenge ? (
            <Button
              type="button"
              onClick={generateChallenge}
            >
              Generate presence challenge
            </Button>
          ) : (
            <>
              <p className="text-sm">
                Enter the displayed code:
              </p>

              <p className="text-2xl font-bold tracking-widest">
                {challenge}
              </p>

              <Input
                aria-label="Presence challenge code"
                inputMode="numeric"
                maxLength={6}
                value={response}
                onChange={(e) =>
                  setResponse(e.target.value)
                }
              />

              <Button
                type="button"
                onClick={verify}
              >
                Confirm presence
              </Button>
            </>
          )}
        </>
      )}

      {error && (
        <p className="text-sm text-destructive">
          {error}
        </p>
      )}
    </section>
  );
}
