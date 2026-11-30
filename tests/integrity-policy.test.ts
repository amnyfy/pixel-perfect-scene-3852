import {
  describe,
  expect,
  test,
} from "bun:test";

import {
  observationSource,
  integrityEventLabel,
  summarizeIntegrity,
  sourceLabels,
} from "../src/lib/integrity-policy";

describe("Integrity reporting policy", () => {
  test("browser tab observation", () => {
    expect(
      observationSource("browser_tab_hidden")
    ).toBe("browser");
  });

  test("browser focus observation", () => {
    expect(
      observationSource("browser_window_blur")
    ).toBe("browser");
  });

  test("browser fullscreen observation", () => {
    expect(
      observationSource("browser_fullscreen_exit")
    ).toBe("browser");
  });

  test("heartbeat transition", () => {
    expect(
      observationSource("fullscreen_exit")
    ).toBe("heartbeat");
  });

  test("camera interruption source", () => {
    expect(
      observationSource("camera_not_ready")
    ).toBe("heartbeat");
  });

  test("server timing observation", () => {
    expect(
      observationSource("heartbeat_interrupted")
    ).toBe("server_timing");
  });

  test("unknown observation", () => {
    expect(
      observationSource("new_event")
    ).toBe("unknown");
  });

  test("browser event readable label", () => {
    expect(
      integrityEventLabel("browser_tab_hidden")
    ).toBe("Interview tab hidden");
  });

  test("heartbeat interruption label", () => {
    expect(
      integrityEventLabel("heartbeat_interrupted")
    ).toBe("Heartbeat interruption detected");
  });

  test("unknown event readable label", () => {
    expect(
      integrityEventLabel("new_event")
    ).toBe("new event");
  });

  test("empty observations", () => {
    expect(
      summarizeIntegrity({}).totalObservations
    ).toBe(0);
  });

  test("browser and heartbeat remain separate", () => {
    const result = summarizeIntegrity({
      browser_tab_hidden: 2,
      tab_hidden: 2,
    });

    expect(result.browserObservations).toBe(2);
    expect(result.heartbeatTransitions).toBe(2);
    expect(result.totalObservations).toBe(4);
  });

  test("connection interruptions included", () => {
    expect(
      summarizeIntegrity({
        heartbeat_interrupted: 3,
      }).connectionInterruptions
    ).toBe(3);
  });

  test("restoration is not an interruption", () => {
    const result = summarizeIntegrity({
      security_restored: 4,
    });

    expect(result.securityRestorations).toBe(4);
    expect(result.heartbeatTransitions).toBe(0);
    expect(result.totalObservations).toBe(4);
  });

  test("unknown events preserved", () => {
    expect(
      summarizeIntegrity({
        future_event: 2,
      }).otherObservations
    ).toBe(2);
  });

  test("invalid counts ignored", () => {
    expect(
      summarizeIntegrity({
        tab_hidden: -1,
        window_blur: 1.5,
        fullscreen_exit: NaN,
      }).totalObservations
    ).toBe(0);
  });

  test("complete summary", () => {
    expect(
      summarizeIntegrity({
        browser_tab_hidden: 2,
        browser_window_blur: 1,
        tab_hidden: 2,
        camera_not_ready: 2,
        heartbeat_interrupted: 1,
        security_restored: 2,
      })
    ).toEqual({
      browserObservations: 3,
      heartbeatTransitions: 4,
      connectionInterruptions: 1,
      securityRestorations: 2,
      otherObservations: 0,
      totalObservations: 10,
    });
  });

  test("all sources have readable labels", () => {
    expect(Object.keys(sourceLabels).length).toBe(4);

    for (const label of Object.values(sourceLabels)) {
      expect(label.length).toBeGreaterThan(0);
    }
  });
});
