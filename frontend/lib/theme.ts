/** Where the visitor's light or dark choice is kept. No entry means "follow the OS". */
export const THEME_STORAGE_KEY = "dokumentz-theme";

/**
 * Runs in <head> before the page paints, so a dark visitor never sees a white flash.
 * Kept tiny and dependency-free: it is inlined as a string.
 */
export const THEME_BOOT_SCRIPT = `try{var s=localStorage.getItem("${THEME_STORAGE_KEY}");var d=s?s==="dark":matchMedia("(prefers-color-scheme: dark)").matches;var r=document.documentElement;r.classList.toggle("dark",d);r.style.colorScheme=d?"dark":"light"}catch(e){}`;

export type Theme = "light" | "dark";

/** The theme currently on the page. */
export function currentTheme(): Theme {
  return document.documentElement.classList.contains("dark") ? "dark" : "light";
}

/** Switch the page to `theme`, fading colours, and remember the choice when asked. */
export function applyTheme(theme: Theme, remember: boolean): void {
  const root = document.documentElement;
  root.classList.add("theme-fade");
  root.classList.toggle("dark", theme === "dark");
  root.style.colorScheme = theme;
  if (remember) {
    try {
      localStorage.setItem(THEME_STORAGE_KEY, theme);
    } catch {
      // Private mode or storage disabled: the switch still works for this visit.
    }
  }
  window.setTimeout(() => root.classList.remove("theme-fade"), 350);
}

function savedTheme(): string | null {
  try {
    return localStorage.getItem(THEME_STORAGE_KEY);
  } catch {
    return null;
  }
}

/** Calls `onChange` whenever the page theme flips, from this tab or from the OS. */
export function subscribeToTheme(onChange: () => void): () => void {
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });

  // With no saved choice, follow the OS when it switches between light and dark.
  const media = window.matchMedia("(prefers-color-scheme: dark)");
  function followSystem(event: MediaQueryListEvent) {
    if (!savedTheme()) applyTheme(event.matches ? "dark" : "light", false);
  }
  media.addEventListener("change", followSystem);

  return () => {
    observer.disconnect();
    media.removeEventListener("change", followSystem);
  };
}
