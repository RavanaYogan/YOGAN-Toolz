"use client";

/**
 * Session-only password memory.
 *
 * Holds a password in a module-level variable so you can run several files
 * without retyping. It lives in the tab's JavaScript heap and nowhere else.
 *
 * Deliberately NOT localStorage or sessionStorage: both write to disk, which
 * would leave a PDF password sitting in the browser profile long after you
 * closed the tab — next to the encrypted files it opens. In memory, the
 * password dies with the page.
 *
 * It is therefore lost on reload, on tab close, and on "Forget". That is the
 * point, not a limitation.
 */

let remembered: string | null = null;
const listeners = new Set<() => void>();

function notify() {
  listeners.forEach((listener) => listener());
}

export function rememberPassword(password: string): void {
  remembered = password;
  notify();
}

export function getRememberedPassword(): string | null {
  return remembered;
}

export function forgetPassword(): void {
  remembered = null;
  notify();
}

export function hasRememberedPassword(): boolean {
  return remembered !== null;
}

/** Subscribe to remember/forget so every open tool page stays in step. */
export function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

if (typeof window !== "undefined") {
  // Drop the password the moment the page goes away, rather than waiting for
  // the heap to be collected.
  window.addEventListener("pagehide", () => {
    remembered = null;
  });
}
