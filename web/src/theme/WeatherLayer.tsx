/** Seasonal weather behind the whole page. Draws nothing in calm themes. */

import { useEffect, useRef } from "react";

import { fitCanvas, startLoop, themeValue } from "./pixelCanvas";
import { THEME_CHANGED } from "./themes";
import { createParticles, drawParticle, isWeather, moveParticle } from "./weather";

/** Runs the weather of the active theme on a canvas. Returns a stop function. */
function runWeather(canvas: HTMLCanvasElement): () => void {
  const context = canvas.getContext("2d")!;
  const kind = themeValue("--weather");
  fitCanvas(canvas);
  context.clearRect(0, 0, canvas.width, canvas.height);
  if (!isWeather(kind)) return () => {};

  const color = themeValue("--weather-color");
  let particles = createParticles(kind, canvas.width, canvas.height);
  return startLoop((frame) => {
    if (fitCanvas(canvas)) particles = createParticles(kind, canvas.width, canvas.height);
    context.clearRect(0, 0, canvas.width, canvas.height);
    context.fillStyle = color;
    for (const particle of particles) {
      moveParticle(particle, kind, frame, canvas.width, canvas.height);
      drawParticle(context, particle, kind, frame);
    }
  });
}

export function WeatherLayer() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    let stop = runWeather(canvasRef.current!);
    const restart = () => {
      stop();
      stop = runWeather(canvasRef.current!);
    };
    window.addEventListener(THEME_CHANGED, restart);
    return () => {
      stop();
      window.removeEventListener(THEME_CHANGED, restart);
    };
  }, []);

  return <canvas ref={canvasRef} className="weather" aria-hidden="true" />;
}
