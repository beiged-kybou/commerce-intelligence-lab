/** The pixel grove: every month is a tree, as tall as its sales. */

import { useEffect, useRef } from "react";

import { fitCanvas, startLoop } from "../theme/pixelCanvas";
import { THEME_CHANGED } from "../theme/themes";
import { drawGrove, readPalette } from "./groveDrawing";

export function SalesGrove({ sales }: { sales: number[] }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current!;
    const context = canvas.getContext("2d")!;
    let stop = () => {};
    const restart = () => {
      stop();
      const palette = readPalette();
      stop = startLoop((frame) => {
        fitCanvas(canvas);
        drawGrove(context, palette, frame, sales);
      });
    };
    restart();
    window.addEventListener(THEME_CHANGED, restart);
    return () => {
      stop();
      window.removeEventListener(THEME_CHANGED, restart);
    };
  }, [sales]);

  return (
    <>
      <canvas ref={canvasRef} className="grove" role="img" aria-label="A row of trees, one for each month of sales" />
      <p className="fine-print scene-note">Every tree is a month. Its height is that month's sales.</p>
    </>
  );
}
