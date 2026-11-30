export type AudioOperation =
  | "playback"
  | "recording"
  | "transcription";

export function createAudioCoordinator() {
  let active: {
    operation: AudioOperation;
    token: symbol;
  } | null = null;

  return {
    acquire(operation: AudioOperation): (() => void) | null {
      if (active) return null;

      const token = Symbol(operation);
      active = { operation, token };

      return () => {
        if (active?.token === token) {
          active = null;
        }
      };
    },

    current(): AudioOperation | null {
      return active?.operation ?? null;
    },
  };
}

export type AudioCoordinator =
  ReturnType<typeof createAudioCoordinator>;
