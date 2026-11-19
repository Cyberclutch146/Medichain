'use client';

import React from 'react';
import { LabReport } from '../types';
import { formatDay } from '../lib/consent';
import { Arrow, SealMark } from './marketing/marks';

interface ReportListProps {
  reports: LabReport[];
  /** Number of reports stored; differs from `reports.length` while a search filters the list. */
  total?: number;
  query?: string;
  onClearSearch?: () => void;
  /** A report added this session; it expands into the list once (Design Plan 06, M7). */
  freshId?: string | null;
  onSelectReport: (report: LabReport) => void;
}

/** Dashed open ring: the unsealed counterpart of SealMark. */
function PendingMark() {
  return (
    <svg aria-hidden="true" width="22" height="22" viewBox="0 0 40 40" fill="none">
      <circle cx="20" cy="20" r="17" stroke="currentColor" strokeWidth="1.75" strokeDasharray="5 4" />
    </svg>
  );
}

/** The ledger: one ruled row per report, newest first. */
export function ReportList({ reports, total = reports.length, query = '', onClearSearch, freshId, onSelectReport }: ReportListProps) {
  const filtered = query.trim() !== '';
  return (
    <section aria-labelledby="reports-title">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 border-b border-ink pb-4">
        <h2 id="reports-title" className="mk-display text-[clamp(1.625rem,2.6vw,2.25rem)] font-[400] leading-tight tracking-[-0.015em]">
          Reports
        </h2>
        <span className="mk-caption mk-num text-muted" aria-live="polite">
          {filtered ? `${reports.length} of ${total} reports` : `${total} reports stored`}
        </span>
      </div>

      {reports.length === 0 ? (
        <div className="py-10">
          <p className="mk-body text-ink">No reports match “{query.trim()}”.</p>
          {onClearSearch && (
            <button type="button" onClick={onClearSearch} className="mk-link mt-2 text-[0.9375rem] text-ink">
              Clear search
            </button>
          )}
        </div>
      ) : (
        <ul>
          {reports.map((report) => {
            const key = report.keyBiomarkers.find((b) => b.name === 'HbA1c') ?? report.keyBiomarkers[0];
            return (
              <li key={report.id} className={report.id === freshId ? 'mc-insert' : undefined}>
                <div className={report.id === freshId ? 'mc-insert-tint' : undefined}>
                  <button
                    type="button"
                    onClick={() => onSelectReport(report)}
                    aria-label={`Open report: ${report.title}, from ${report.labName}, issued ${report.displayDate}${report.verifiedAuthentic ? ', sealed' : ', not yet verified'}`}
                    className="group grid w-full grid-cols-[1fr_auto] items-center gap-x-5 gap-y-1 border-b border-ink-950/10 px-2 py-5 text-left transition-colors duration-quick hover:bg-surface/80 sm:grid-cols-[7rem_1fr_auto_auto]"
                  >
                    <span className="mk-caption mk-num hidden font-code text-muted sm:block">{formatDay(report.date)}</span>
                    <span className="min-w-0">
                      <span className="mk-display block text-[1.1875rem] leading-snug">{report.title}</span>
                      <span className="mk-caption mt-0.5 block text-muted">
                        <span className="mk-num font-code sm:hidden">{formatDay(report.date)} · </span>
                        {report.labName}
                        <span className="sm:hidden"> · {report.verifiedAuthentic ? 'Sealed' : 'Not yet verified'}</span>
                      </span>
                    </span>
                    {key ? (
                      <span className="mk-num hidden whitespace-nowrap text-right sm:block">
                        <span className="mk-caption block text-muted">{key.name}</span>
                        <span className="mk-display text-[1.125rem]">
                          {key.value} <span className="text-[0.8125rem] text-muted">{key.unit}</span>
                        </span>
                      </span>
                    ) : (
                      <span className="hidden sm:block" />
                    )}
                    <span className="col-start-2 row-span-2 row-start-1 flex items-center gap-3 sm:col-start-auto sm:row-span-1">
                      <span className={`flex items-center gap-1.5 text-[0.8125rem] font-medium ${report.verifiedAuthentic ? 'text-verdigris-deep' : 'text-muted'}`}>
                        {report.verifiedAuthentic ? <SealMark size={22} animate={false} /> : <PendingMark />}
                        <span className="hidden sm:inline">{report.verifiedAuthentic ? 'Sealed' : 'Not yet verified'}</span>
                      </span>
                      <Arrow size={16} className="text-muted transition-transform duration-quick ease-enter group-hover:translate-x-[3px] group-hover:text-ink" />
                    </span>
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
