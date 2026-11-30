import {
  useEffect,
  useState,
} from "react";

import {
  getRecoveryState,
  type RecoverySnapshot,
} from "@/lib/interview-recovery";

export function useInterviewRecovery(
  snapshot: Omit<RecoverySnapshot, "online">
) {
  const [online, setOnline] = useState(
    () => typeof navigator === "undefined"
      ? true
      : navigator.onLine
  );

  useEffect(() => {
    const synchronize = () => {
      setOnline(navigator.onLine);
    };

    synchronize();

    window.addEventListener(
      "online", synchronize
    );

    window.addEventListener(
      "offline", synchronize
    );

    return () => {
      window.removeEventListener(
        "online", synchronize
      );

      window.removeEventListener(
        "offline", synchronize
      );
    };
  }, []);

  return getRecoveryState({
    ...snapshot,
    online,
  });
}
