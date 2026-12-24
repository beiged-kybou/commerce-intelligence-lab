/** Draws a row of pixel trees, one per month. One function per thing in the picture. */

import { themeValue } from "../theme/pixelCanvas";

type Context = CanvasRenderingContext2D;
const COLORS = ["hill", "leaf", "trunk", "light", "dark", "ground", "cap"] as const;
type Palette = Record<(typeof COLORS)[number], string>;

const GROUND_HEIGHT = 3;
const SLOT = { smallest: 7, largest: 14 };
const TREE_HEIGHT = { smallest: 9, largest: 40 };
const TRUNK_HEIGHT = 3;
const LAYER_HEIGHT = 7;
const BIRD = { height: 5, speed: 0.6, flapFrames: 4, returnGap: 60 };

/** Reads the scene colours of the active theme. */
export function readPalette(): Palette {
  return Object.fromEntries(COLORS.map((name) => [name, themeValue(`--scene-${name}`)])) as Palette;
}

export interface Tree {
  x: number;
  crown: number;
  height: number;
}

/** Places one tree per month. When space is short, only the latest months fit. */
export function plantTrees(sales: number[], width: number): Tree[] {
  const shown = sales.slice(-Math.floor(width / SLOT.smallest));
  const slot = Math.min(SLOT.largest, Math.floor(width / Math.max(1, shown.length)));
  const start = Math.floor((width - slot * shown.length) / 2);
  const best = Math.max(...shown, 1);
  return shown.map((value, index) => ({
    x: start + index * slot,
    crown: slot - 2,
    // Heights start at zero sales, so that twice the sales gives twice the tree.
    height: Math.max(TREE_HEIGHT.smallest, Math.round((TREE_HEIGHT.largest * value) / best)),
  }));
}

/** Fills a rectangle; all shapes in the scene are made of these. */
function box(context: Context, color: string, x: number, y: number, w: number, h: number): void {
  context.fillStyle = color;
  context.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h));
}

/** Draws distant hills as columns that follow two slow waves. */
function drawHills(context: Context, palette: Palette, ground: number): void {
  for (let x = 0; x < context.canvas.width; x += 2) {
    const height = 9 + Math.round(4 * Math.sin(x / 27) + 3 * Math.sin(x / 11 + 1));
    box(context, palette.hill, x, ground - height, 2, height);
  }
}

/** Draws a fir whose tip is exactly at its height: layers of branches that widen downwards. */
function drawTree(context: Context, palette: Palette, tree: Tree, ground: number): void {
  const { x, crown, height } = tree;
  const top = ground - height;
  const branches = height - TRUNK_HEIGHT;
  const layers = Math.max(2, Math.round(branches / LAYER_HEIGHT));
  box(context, palette.trunk, x + crown / 2 - 1, ground - TRUNK_HEIGHT, 2, TRUNK_HEIGHT);
  for (let row = 0; row < branches; row++) {
    const position = (row / branches) * layers;
    const layer = Math.floor(position);
    // Every layer starts narrow and ends wide; lower layers are wider altogether.
    const share = (layer + 1) / layers;
    const spread = 0.35 + 0.65 * (position - layer);
    const width = Math.max(2, 2 * Math.round((crown * (0.45 + 0.55 * share) * spread) / 2));
    const isEdge = Math.floor(((row + 1) / branches) * layers) > layer;
    box(context, palette.leaf, x + (crown - width) / 2, top + row, width, 1);
    // A short shadow under each layer sets it apart from the next.
    if (isEdge && row + 1 < branches) box(context, palette.trunk, x + crown / 2 - 2, top + row, 4, 1);
  }
  box(context, palette.cap, x + crown / 2 - 1, top, 2, 2);
}

/** Draws a bird that crosses the sky, then stays away for a while. */
function drawBird(context: Context, palette: Palette, frame: number): void {
  const x = (frame * BIRD.speed) % (context.canvas.width + BIRD.returnGap);
  const wing = frame % (BIRD.flapFrames * 2) < BIRD.flapFrames ? -1 : 1;
  box(context, palette.dark, x, BIRD.height, 2, 1);
  box(context, palette.dark, x - 1, BIRD.height + wing, 1, 1);
  box(context, palette.dark, x + 2, BIRD.height + wing, 1, 1);
}

/** Draws the whole picture. */
export function drawGrove(context: Context, palette: Palette, frame: number, sales: number[]): void {
  const { width, height } = context.canvas;
  const ground = height - GROUND_HEIGHT;
  context.clearRect(0, 0, width, height);
  drawHills(context, palette, ground);
  for (const tree of plantTrees(sales, width)) drawTree(context, palette, tree, ground);
  box(context, palette.ground, 0, ground, width, GROUND_HEIGHT);
  drawBird(context, palette, frame);
}
