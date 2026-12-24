/** A titled part of a page, with a sentence that says how to read it. */

import type { ReactNode } from "react";

interface Props {
  title: string;
  intro?: ReactNode;
  children: ReactNode;
}

export function Section({ title, intro, children }: Props) {
  return (
    <section className="section">
      <h2>{title}</h2>
      {intro && <p>{intro}</p>}
      {children}
    </section>
  );
}
