/** The one table used for every list of findings. */

import type { ReactNode } from "react";

export interface Column<Row> {
  header: string;
  cell: (row: Row) => ReactNode;
  /** Right-aligned digits for easy comparison. */
  numeric?: boolean;
  /** Hidden on narrow screens. */
  minor?: boolean;
}

interface Props<Row> {
  caption: string;
  columns: Column<Row>[];
  rows: Row[];
}

export function Table<Row>({ caption, columns, rows }: Props<Row>) {
  const classOf = ({ numeric, minor }: Column<Row>) =>
    [numeric && "numeric", minor && "minor"].filter(Boolean).join(" ");
  return (
    <table className="data-table">
      <caption className="visually-hidden">{caption}</caption>
      <thead>
        <tr>
          {columns.map((column) => (
            <th key={column.header} scope="col" className={classOf(column)}>
              {column.header}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row, index) => (
          <tr key={index}>
            {columns.map((column) => (
              <td key={column.header} className={classOf(column)}>
                {column.cell(row)}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
