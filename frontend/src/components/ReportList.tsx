'use client';

import React from 'react';
import { X } from 'lucide-react';
import { LabReport } from '../types';
import { formatDay } from '../lib/consent';
import { Arrow } from './marketing/marks';
import { TrustBadge } from './TrustBadge';

const CATEGORY_LABEL: Record<string, string> = {
  lab_report: 'Lab report',
  prescription: 'Prescription',
  medicine_receipt: 'Medicine receipt',
};

interface ReportListProps {
  reports: LabReport[];
  /** Number of reports stored; differs from `reports.length` while a search filters the list. */
  total?: number;
  query?: string;
  onClearSearch?: () => void;
  /** A report added this session; it expands into the list once (Design Plan 06, M7). */
  freshId?: string | null;
  onSelectReport: (report: LabReport) => void;
  onDeleteReport?: (report: LabReport) => void;
}

/** The ledger: one ruled row per report, newest first. */
export function ReportList({ reports, total = reports.length, query = '', onClearSearch, freshId, onSelectReport, onDeleteReport }: ReportListProps) {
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
            const categoryLabel = report.category ? CATEGORY_LABEL[report.category] ?? report.category : null;
            return (
              <li key={report.id} className={report.id === freshId ? 'mc-insert' : undefined}>
                <div className={`flex items-center gap-1 border-b border-ink-950/10 transition-colors duration-quick hover:bg-surface/80 ${report.id === freshId ? 'mc-insert-tint' : ''}`}>
                  <button
                    type="button"
                    onClick={() => onSelectReport(report)}
                    aria-label={`Open report: ${report.title}, from ${report.labName}, issued ${report.displayDate}${report.verifiedAuthentic ? ', sealed' : ', not yet verified'}`}
                    className="group grid min-w-0 flex-1 grid-cols-[1fr_auto] items-center gap-x-5 gap-y-1 px-2 py-5 text-left sm:grid-cols-[7rem_1fr_auto_auto]"
                  >
                    <span className="mk-caption mk-num hidden font-code text-muted sm:block">{formatDay(report.date)}</span>
                    <span className="min-w-0">
                      <span className="mk-display block break-words text-[1.1875rem] leading-snug">{report.title}</span>
                      <span className="mk-caption mt-0.5 block text-muted">
                        <span className="mk-num font-code sm:hidden">{formatDay(report.date)} · </span>
                        {categoryLabel ? `${categoryLabel} · ` : ''}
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
                      <TrustBadge trustState={report.trustState} verifiedAuthentic={report.verifiedAuthentic} compact />
                      <Arrow size={16} className="text-muted transition-transform duration-quick ease-enter group-hover:translate-x-[3px] group-hover:text-ink" />
                    </span>
                  </button>
                  {onDeleteReport && (
                    <button
                      type="button"
                      onClick={() => onDeleteReport(report)}
                      aria-label={`Remove ${report.title}`}
                      title={`Remove ${report.title}`}
                      className="mr-1 flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-[3px] text-muted transition hover:bg-ink-950/5 hover:text-vermilion active:scale-[0.97]"
                    >
                      <X className="h-4 w-4" aria-hidden="true" />
                    </button>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
