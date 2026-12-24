/** Wraps a row of choices and slides one marker to whichever is current. */

import { type ReactNode, useLayoutEffect, useRef } from "react";

const CURRENT = '[aria-current="page"], [aria-pressed="true"]';

interface Props {
  className: string;
  /** Changes whenever the current choice does. */
  current: string;
  children: ReactNode;
}

/** On narrow screens, scrolls the row sideways until the current choice is in view. */
function centreCurrent(row: HTMLElement): void {
  const choice = row.querySelector<HTMLElement>(CURRENT);
  const scroller = row.scrollWidth > row.clientWidth ? row : row.parentElement!;
  if (choice) scroller.scrollLeft = choice.offsetLeft - (scroller.clientWidth - choice.offsetWidth) / 2;
}

export function SlidingMarker({ className, current, children }: Props) {
  const rowRef = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    const row = rowRef.current!;
    /** Copies the position of the current choice into CSS variables. */
    const place = () => {
      const choice = row.querySelector<HTMLElement>(CURRENT);
      row.style.setProperty("--marker-x", `${choice?.offsetLeft ?? 0}px`);
      row.style.setProperty("--marker-width", `${choice?.offsetWidth ?? 0}px`);
    };
    place();
    centreCurrent(row);
    const observer = new ResizeObserver(place);
    observer.observe(row);
    for (const choice of row.children) observer.observe(choice);
    return () => observer.disconnect();
  }, [current]);

  return (
    <div ref={rowRef} className={`sliding ${className}`}>
      {children}
    </div>
  );
}
