import { describe, expect, test } from "bun:test";
import { createAudioCoordinator } from "../src/lib/audio-coordinator";

describe("Interview audio coordinator", () => {
  test("starts idle", () => {
    expect(createAudioCoordinator().current()).toBeNull();
  });

  test("playback blocks microphone", () => {
    const audio = createAudioCoordinator();

    expect(audio.acquire("playback")).not.toBeNull();
    expect(audio.acquire("recording")).toBeNull();
  });

  test("microphone blocks playback", () => {
    const audio = createAudioCoordinator();

    audio.acquire("recording");

    expect(audio.acquire("playback")).toBeNull();
  });

  test("transcription blocks playback", () => {
    const audio = createAudioCoordinator();

    audio.acquire("transcription");

    expect(audio.acquire("playback")).toBeNull();
  });

  test("duplicate recording blocked", () => {
    const audio = createAudioCoordinator();

    audio.acquire("recording");

    expect(audio.acquire("recording")).toBeNull();
  });

  test("duplicate transcription blocked", () => {
    const audio = createAudioCoordinator();

    audio.acquire("transcription");

    expect(audio.acquire("transcription")).toBeNull();
  });

  test("release restores idle state", () => {
    const audio = createAudioCoordinator();

    audio.acquire("playback")?.();

    expect(audio.current()).toBeNull();
  });

  test("recording allowed after playback", () => {
    const audio = createAudioCoordinator();

    audio.acquire("playback")?.();

    expect(audio.acquire("recording")).not.toBeNull();
  });

  test("transcription allowed after recording", () => {
    const audio = createAudioCoordinator();

    audio.acquire("recording")?.();

    expect(audio.acquire("transcription")).not.toBeNull();
  });

  test("stale release cannot unlock new operation", () => {
    const audio = createAudioCoordinator();

    const release = audio.acquire("playback");

    release?.();

    audio.acquire("recording");

    release?.();

    expect(audio.current()).toBe("recording");
  });

  test("independent coordinators remain isolated", () => {
    const first = createAudioCoordinator();
    const second = createAudioCoordinator();

    first.acquire("recording");

    expect(second.current()).toBeNull();
  });

  test("repeated release is safe", () => {
    const audio = createAudioCoordinator();

    const release = audio.acquire("recording");

    release?.();
    release?.();

    expect(audio.current()).toBeNull();
  });
});
