'use client';

import React from 'react';
import { PenLine } from 'lucide-react';
import type { SheetRow, SheetSource, SheetValue } from '../../lib/api';
import { STATUS } from '../ReportDetailModal';
import { Arrow } from '../marketing/marks';

interface TrendSheetProps {
  rows: SheetRow[];
  onOpenSource: (source: SheetSource) => void;
}

/** A value's citation: opens the report it was read from, at its page (AI rule R2). */
function SourceLink({ row, value, onOpen }: { row: SheetRow; value: SheetValue; onOpen: TrendSheetProps['onOpenSource'] }) {
  const { title, page, labName } = value.source;
  return (
    <button type="button" onClick={() => onOpen(value.source)} className="mk-link min-h-[44px] text-[0.875rem] font-normal text-ink-950/80">
      <span className="sr-only">
        {row.name} {value.value} {row.unit}
        {labName ? `, ${labName}` : ''}: open
      </span>{' '}
      {title}, page {page}
      <Arrow size={14} />
    </button>
  );
}

/** The patient changed this value, so the cited page shows a different number. */
function Corrected() {
  return (
    <p className="mk-caption mt-1 flex items-center gap-1 text-amber-deep sm:justify-end">
      <PenLine className="h-3.5 w-3.5" aria-hidden="true" />
      Corrected by the patient
    </p>
  );
}

/**
 * The doctor's one-page sheet (Implementation Plans slice 7): each test's latest confirmed value,
 * the lab's flag, and the change since the result before, every value linked to its source.
 */
export function TrendSheet({ rows, onOpenSource }: TrendSheetProps) {
  if (rows.length === 0) {
    return <p className="text-[0.9375rem] text-ink-950/80">No confirmed values yet. They appear here once the patient confirms a shared report.</p>;
  }
  const markNew = rows.some((r) => r.sinceLastVisit) && !rows.every((r) => r.sinceLastVisit); // all new says nothing
  return (
    <ul className="border-t border-rule-warm">
      {rows.map((row) => {
        const { text, Icon } = STATUS[row.latest.status];
        return (
          <li key={row.code} className="grid grid-cols-12 gap-x-6 gap-y-1 border-b border-rule-warm py-5">
            <div className="col-span-12 sm:col-span-5">
              <p className="text-[1rem] text-ink">{row.name}</p>
              <p className="mk-caption mk-num text-muted">
                {row.latest.referenceRange ? `Lab range ${row.latest.referenceRange} ${row.unit}` : 'No range printed'}
              </p>
              {markNew && row.sinceLastVisit && (
                <p className="mk-caption mt-1 font-medium text-verdigris-deep">New since last visit</p>
              )}
            </div>
            <div className="col-span-12 sm:col-span-7 sm:text-right">
              <p className="mk-display mk-num whitespace-nowrap text-[1.5rem] leading-none">
                {row.latest.value} <span className="text-[0.875rem] text-muted">{row.unit}</span>
              </p>
              <p className="mk-caption mt-1.5 flex flex-wrap items-center gap-x-2 sm:justify-end">
                <span className={`inline-flex items-center gap-1 font-medium ${text}`}>
                  <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                  {row.latest.status}
                </span>
                <span className="mk-num text-muted">{row.latest.date}</span>
              </p>
              {row.latest.corrected && <Corrected />}
              <SourceLink row={row} value={row.latest} onOpen={onOpenSource} />
              {row.previous ? (
                <div className="mt-1 border-t border-dashed border-rule-warm pt-2">
                  <p className="mk-num text-[0.875rem] text-ink-950/80">
                    {row.change} since {row.previous.date}, from {row.previous.value} {row.unit}
                  </p>
                  {(row.significanceText || row.significance) && (
                    <p className="mk-caption mt-0.5 text-ink-950/75">
                      {row.significance?.text ?? row.significanceText}
                      {row.significance?.comparability.same_lab === false ? ' Different labs — compare with care.' : ''}
                    </p>
                  )}
                  {row.previous.corrected && <Corrected />}
                  <SourceLink row={row} value={row.previous} onOpen={onOpenSource} />
                </div>
              ) : (
                <p className="mk-caption mt-1 text-muted">One result so far.</p>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
}
