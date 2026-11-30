import {
  describe,
  expect,
  test,
} from "bun:test";

import {
  getRecoveryState,
  recoveryMessages,
  type RecoverySnapshot,
} from "../src/lib/interview-recovery";

const healthy: RecoverySnapshot = {
  active: true,
  online: true,
  fullscreen: true,
  visible: true,
  focused: true,
  cameraReady: true,
  connected: true,
  serverReady: true,
};

describe("Interview recovery policy", () => {
  test("healthy interview continues", () => {
    expect(getRecoveryState(healthy)).toEqual({
      paused: false,
      reasons: [],
    });
  });

  test("inactive interview is not paused", () => {
    expect(getRecoveryState({
      ...healthy,
      active: false,
      online: false,
    }).paused).toBe(false);
  });

  const cases = [
    ["online", "offline"],
    ["fullscreen", "fullscreen_exit"],
    ["visible", "tab_hidden"],
    ["focused", "window_blur"],
    ["cameraReady", "camera_unavailable"],
    ["connected", "server_disconnected"],
    ["serverReady", "security_pending"],
  ] as const;

  for (const [field, reason] of cases) {
    test(`pauses when ${field} is false`, () => {
      const result = getRecoveryState({
        ...healthy,
        [field]: false,
      });

      expect(result.paused).toBe(true);
      expect(result.reasons).toContain(reason);
    });
  }

  test("multiple interruptions are preserved", () => {
    const result = getRecoveryState({
      ...healthy,
      fullscreen: false,
      cameraReady: false,
    });

    expect(result.reasons).toEqual([
      "fullscreen_exit",
      "camera_unavailable",
    ]);
  });

  test("recovery restores controls", () => {
    expect(getRecoveryState({
      ...healthy,
      cameraReady: false,
    }).paused).toBe(true);

    expect(
      getRecoveryState(healthy).paused
    ).toBe(false);
  });

  test("disconnected state avoids duplicate pending reason", () => {
    const result = getRecoveryState({
      ...healthy,
      connected: false,
      serverReady: false,
    });

    expect(result.reasons).toEqual([
      "server_disconnected",
    ]);
  });

  test("all recovery reasons have instructions", () => {
    for (const [, reason] of cases) {
      expect(
        recoveryMessages[reason].length
      ).toBeGreaterThan(0);
    }
  });
});
