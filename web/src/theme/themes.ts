/** The list of themes, and the one function that switches between them. */

export const THEMES = [
  { id: "minimalist", name: "Minimalist", hint: "Quiet, nothing extra" },
  { id: "pixel", name: "Pixel", hint: "Handheld console green" },
  { id: "winter", name: "Winter", hint: "Dusk with pixel snow" },
  { id: "spring", name: "Spring", hint: "Drifting blossom" },
  { id: "summer", name: "Summer", hint: "Bright midday" },
  { id: "autumn", name: "Autumn", hint: "Falling leaves" },
] as const;

export type ThemeId = (typeof THEMES)[number]["id"];

const STORAGE_KEY = "theme";
/** Fired on `window` after a change, so that canvases can re-read their colours. */
export const THEME_CHANGED = "theme-changed";

/** Returns the active theme. */
export function currentTheme(): ThemeId {
  return document.documentElement.dataset.theme as ThemeId;
}

/** Tells whether the visitor asked their device for less movement. */
export function prefersReducedMotion(): boolean {
  return matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/** Sets the theme on the page and remembers it. */
function applyTheme(id: ThemeId): void {
  document.documentElement.dataset.theme = id;
  localStorage.setItem(STORAGE_KEY, id);
  window.dispatchEvent(new Event(THEME_CHANGED));
}

/** Switches theme, revealing the new one in a circle that grows from (x, y). */
export function switchTheme(id: ThemeId, x: number, y: number): void {
  if (!document.startViewTransition || prefersReducedMotion()) {
    applyTheme(id);
    return;
  }
  const { style } = document.documentElement;
  style.setProperty("--reveal-x", `${x}px`);
  style.setProperty("--reveal-y", `${y}px`);
  document.startViewTransition(() => applyTheme(id));
}
