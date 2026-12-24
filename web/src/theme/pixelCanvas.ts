/** Helpers for low-resolution canvases whose pixels are shown enlarged. */

import { prefersReducedMotion } from "./themes";

/** Screen pixels per drawn pixel. */
export const PIXEL = 4;
const FRAMES_PER_SECOND = 14;

/** Resizes a canvas to its element, in drawn pixels. Returns true if it changed. */
export function fitCanvas(canvas: HTMLCanvasElement): boolean {
  const width = Math.ceil(canvas.clientWidth / PIXEL);
  const height = Math.ceil(canvas.clientHeight / PIXEL);
  if (canvas.width === width && canvas.height === height) return false;
  canvas.width = width;
  canvas.height = height;
  return true;
}

/** Reads a colour or keyword from the active theme. */
export function themeValue(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

/**
 * Calls `draw` at a low frame rate, which suits pixel art and saves battery.
 * Stops while the tab is hidden. With reduced motion it draws a single frame.
 * Returns a function that ends the loop.
 */
export function startLoop(draw: (frame: number) => void): () => void {
  draw(0);
  if (prefersReducedMotion()) return () => {};
  let frame = 0;
  const timer = setInterval(() => {
    if (!document.hidden) draw(++frame);
  }, 1000 / FRAMES_PER_SECOND);
  return () => clearInterval(timer);
}
