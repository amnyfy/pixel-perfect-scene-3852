export function isPushToTalkKey(
  event: Pick<
    KeyboardEvent,
    "code" | "repeat" | "altKey" |
    "ctrlKey" | "metaKey" | "shiftKey" |
    "isComposing"
  >,
): boolean {
  return (
    event.code === "Space" &&
    !event.repeat &&
    !event.altKey &&
    !event.ctrlKey &&
    !event.metaKey &&
    !event.shiftKey &&
    !event.isComposing
  );
}

export function isInteractiveTarget(
  target: EventTarget | null,
): boolean {
  if (!(target instanceof Element)) return false;

  return Boolean(
    target.closest(
      "input, textarea, select, button, a, " +
      "[contenteditable]:not([contenteditable='false']), " +
      "[role='button'], [role='textbox'], [role='slider']"
    )
  );
}
