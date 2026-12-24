/** Particles for each season: how they start, move and look. */

export type WeatherKind = "snow" | "petals" | "leaves" | "motes";

export interface Particle {
  x: number;
  y: number;
  /** Rows moved per frame; negative rises. */
  fall: number;
  /** Personal offset that keeps particles from swaying in step. */
  phase: number;
  size: number;
}

interface WeatherStyle {
  /** Particles per 10,000 drawn pixels. */
  density: number;
  fall: [min: number, max: number];
  sway: number;
  drift: number;
  sizes: number[];
}

export const WEATHER: Record<WeatherKind, WeatherStyle> = {
  snow: { density: 16, fall: [0.25, 0.8], sway: 0.25, drift: 0.05, sizes: [1, 1, 1, 2] },
  petals: { density: 5, fall: [0.2, 0.45], sway: 0.5, drift: 0.25, sizes: [1, 2] },
  leaves: { density: 4, fall: [0.3, 0.6], sway: 0.8, drift: 0.15, sizes: [2, 2, 3] },
  motes: { density: 4, fall: [-0.18, -0.05], sway: 0.2, drift: 0.02, sizes: [1] },
};

/** Tells whether a theme value names a kind of weather. */
export function isWeather(value: string): value is WeatherKind {
  return value in WEATHER;
}

/** Creates one particle at a random place. */
function createParticle(style: WeatherStyle, width: number, height: number): Particle {
  const [min, max] = style.fall;
  return {
    x: Math.random() * width,
    y: Math.random() * height,
    fall: min + Math.random() * (max - min),
    phase: Math.random() * Math.PI * 2,
    size: style.sizes[Math.floor(Math.random() * style.sizes.length)] ?? 1,
  };
}

/** Creates enough particles for an area of the given size. */
export function createParticles(kind: WeatherKind, width: number, height: number): Particle[] {
  const style = WEATHER[kind];
  const count = Math.round((width * height * style.density) / 10_000);
  return Array.from({ length: count }, () => createParticle(style, width, height));
}

/** Keeps a position inside 0..size by re-entering from the other side. */
export function wrap(value: number, size: number): number {
  return ((value % size) + size) % size;
}

/** Moves a particle by one frame. */
export function moveParticle(
  particle: Particle,
  kind: WeatherKind,
  frame: number,
  width: number,
  height: number,
): void {
  const { sway, drift } = WEATHER[kind];
  particle.x = wrap(particle.x + Math.sin(frame / 12 + particle.phase) * sway + drift, width);
  particle.y = wrap(particle.y + particle.fall, height);
}

/** Draws a particle. Petals and leaves turn over by swapping width and height. */
export function drawParticle(
  context: CanvasRenderingContext2D,
  particle: Particle,
  kind: WeatherKind,
  frame: number,
): void {
  const turned = Math.sin(frame / 7 + particle.phase) > 0;
  const flat = kind === "petals" || kind === "leaves" ? Math.max(1, particle.size - 1) : particle.size;
  const [width, height] = turned ? [particle.size, flat] : [flat, particle.size];
  context.fillRect(Math.floor(particle.x), Math.floor(particle.y), width, height);
}
