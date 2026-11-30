export interface RecoverySnapshot {
  active: boolean;
  online: boolean;
  fullscreen: boolean;
  visible: boolean;
  focused: boolean;
  cameraReady: boolean;
  connected: boolean;
  serverReady: boolean;
}

export type RecoveryReason =
  | "offline"
  | "tab_hidden"
  | "window_blur"
  | "fullscreen_exit"
  | "camera_unavailable"
  | "server_disconnected"
  | "security_pending";

export interface RecoveryState {
  paused: boolean;
  reasons: RecoveryReason[];
}

export function getRecoveryState(
  snapshot: RecoverySnapshot
): RecoveryState {
  if (!snapshot.active) {
    return {
      paused: false,
      reasons: [],
    };
  }

  const reasons: RecoveryReason[] = [];

  if (!snapshot.online)
    reasons.push("offline");

  if (!snapshot.visible)
    reasons.push("tab_hidden");

  if (!snapshot.focused)
    reasons.push("window_blur");

  if (!snapshot.fullscreen)
    reasons.push("fullscreen_exit");

  if (!snapshot.cameraReady)
    reasons.push("camera_unavailable");

  if (!snapshot.connected)
    reasons.push("server_disconnected");

  if (snapshot.connected && !snapshot.serverReady)
    reasons.push("security_pending");

  return {
    paused: reasons.length > 0,
    reasons,
  };
}

export const recoveryMessages:
  Record<RecoveryReason, string> = {
    offline:
      "Restore your network connection.",

    tab_hidden:
      "Return to the interview tab.",

    window_blur:
      "Return focus to the interview window.",

    fullscreen_exit:
      "Restore fullscreen mode.",

    camera_unavailable:
      "Ensure your camera is active and one face is visible.",

    server_disconnected:
      "Waiting for the security server to reconnect.",

    security_pending:
      "Waiting for security requirements to be accepted.",
  };
