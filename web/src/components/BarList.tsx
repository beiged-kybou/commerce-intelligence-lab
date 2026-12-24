/** Ranked horizontal bars with the value written at the end of each. */

export interface Bar {
  name: string;
  value: number;
  /** Extra words shown after the name, such as a count. */
  note?: string;
}

interface Props {
  title: string;
  bars: Bar[];
  formatValue: (value: number) => string;
}

export function BarList({ title, bars, formatValue }: Props) {
  const largest = Math.max(...bars.map((bar) => bar.value), 1);
  return (
    <figure className="chart">
      <figcaption>
        <h2>{title}</h2>
      </figcaption>
      <ul className="bars">
        {bars.map(({ name, value, note }) => (
          <li key={name}>
            <span className="bar-name">
              {name} {note && <small>{note}</small>}
            </span>
            <span className="bar-track">
              <span className="bar" style={{ width: `${(value / largest) * 100}%` }} />
              <strong>{formatValue(value)}</strong>
            </span>
          </li>
        ))}
      </ul>
    </figure>
  );
}
