/**
 * ResponsiveTable — minimal table primitive that collapses into a vertical
 * card list below `md` (platform-v2 #6).
 *
 * Generic over the row type so callers stay type-safe. PR 6.2 will adopt
 * this for the `clients` list as the first consumer; richer features
 * (sortable column dropdown on mobile, sticky header) follow in PRs 6.3+.
 */
import type { ReactNode } from 'react'

export interface ResponsiveTableColumn<Row> {
  /** Stable column id, used as React key and for the mobile label. */
  id: string
  /** Column header / mobile field label. */
  header: ReactNode
  /** Cell renderer; receives the full row. */
  cell: (row: Row) => ReactNode
  /** Optional class applied to the desktop `<td>`. */
  className?: string
}

export interface ResponsiveTableProps<Row> {
  rows: ReadonlyArray<Row>
  columns: ReadonlyArray<ResponsiveTableColumn<Row>>
  /** Required: stable id for each row (React key + a11y). */
  rowKey: (row: Row) => string
  empty?: ReactNode
  caption?: ReactNode
}

export function ResponsiveTable<Row>({
  rows,
  columns,
  rowKey,
  empty,
  caption,
}: ResponsiveTableProps<Row>) {
  if (rows.length === 0 && empty) {
    return <div className="rounded-md border border-border bg-surface p-4 text-fg-muted">{empty}</div>
  }

  return (
    <>
      {/* Desktop / tablet: real table */}
      <div className="hidden overflow-x-auto md:block">
        <table className="w-full border-collapse text-sm">
          {caption ? <caption className="sr-only">{caption}</caption> : null}
          <thead>
            <tr className="border-b border-border text-left text-fg-muted">
              {columns.map((col) => (
                <th key={col.id} scope="col" className="px-3 py-2 font-medium">
                  {col.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={rowKey(row)} className="border-b border-border last:border-b-0">
                {columns.map((col) => (
                  <td key={col.id} className={`px-3 py-2 align-top text-fg ${col.className ?? ''}`}>
                    {col.cell(row)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Mobile: card list */}
      <ul className="flex flex-col gap-2 md:hidden">
        {rows.map((row) => (
          <li
            key={rowKey(row)}
            className="rounded-lg border border-border bg-surface p-3 text-sm text-fg"
          >
            <dl className="grid grid-cols-[max-content_1fr] gap-x-3 gap-y-1">
              {columns.map((col) => (
                <div key={col.id} className="contents">
                  <dt className="text-fg-muted">{col.header}</dt>
                  <dd>{col.cell(row)}</dd>
                </div>
              ))}
            </dl>
          </li>
        ))}
      </ul>
    </>
  )
}
