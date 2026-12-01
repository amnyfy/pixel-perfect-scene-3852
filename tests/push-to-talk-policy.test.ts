import { describe, expect, test } from "bun:test";

import {
  isPushToTalkKey,
} from "../src/lib/push-to-talk-policy";

const space = {
  code: "Space",
  repeat: false,
  altKey: false,
  ctrlKey: false,
  metaKey: false,
  shiftKey: false,
  isComposing: false,
};

describe("Push-to-Talk keyboard policy", () => {
  test("space activates shortcut", () => {
    expect(isPushToTalkKey(space)).toBe(true);
  });

  test("other keys are ignored", () => {
    expect(isPushToTalkKey({
      ...space, code: "KeyA",
    })).toBe(false);
  });

  test("held key repeats are ignored", () => {
    expect(isPushToTalkKey({
      ...space, repeat: true,
    })).toBe(false);
  });

  test("control shortcut is ignored", () => {
    expect(isPushToTalkKey({
      ...space, ctrlKey: true,
    })).toBe(false);
  });

  test("command shortcut is ignored", () => {
    expect(isPushToTalkKey({
      ...space, metaKey: true,
    })).toBe(false);
  });

  test("alt shortcut is ignored", () => {
    expect(isPushToTalkKey({
      ...space, altKey: true,
    })).toBe(false);
  });

  test("shift shortcut is ignored", () => {
    expect(isPushToTalkKey({
      ...space, shiftKey: true,
    })).toBe(false);
  });

  test("text composition is ignored", () => {
    expect(isPushToTalkKey({
      ...space, isComposing: true,
    })).toBe(false);
  });
});
