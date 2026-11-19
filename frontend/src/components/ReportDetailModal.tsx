'use client';

import React, { useEffect, useRef, useState } from 'react';
import { LabReport, LabResultItem } from '../types';
import { AlertTriangle, Check, Stethoscope, X } from 'lucide-react';
import { formatDay } from '../lib/consent';
import { parseRange, rangeBar } from '../lib/range';
import { Arrow, SealMark } from './marketing/marks';

interface ReportDetailModalProps {
  report: LabReport | null;
  isOpen: boolean;
  onClose: () => void;
  onOpenReceipt: (report: LabReport) => void;
  onShareWithDoctor: (report: LabReport) => void;
  /** Why the last action was refused (e.g. sharing while consent is paused). */
  notice?: string | null;
  onManageConsent?: () => void;
}

const STATUS: Record<LabResultItem['status'], { text: string; marker: string; Icon: typeof Check }> = {
  Normal: { text: 'text-verdigris-deep', marker: 'bg-verdigris', Icon: Check },
  High: { text: 'text-vermilion', marker: 'bg-vermilion', Icon: AlertTriangle },
  'Doctor Review': { text: 'text-amber-deep', marker: 'bg-amber', Icon: Stethoscope },
};

/** Closes a native <dialog> when a pointer click lands on its backdrop (outside the panel). */
export function closeOnBackdropClick(e: React.MouseEvent<HTMLDialogElement>) {
  const dialog = e.currentTarget;
  if (e.target !== dialog) return;
  const r = dialog.getBoundingClientRect();
  if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dialog.close();
}

/** The lab's reference band, with the value's marker gliding into place when the report opens. */
function RangeBar({ item }: { item: LabResultItem }) {
  const range = parseRange(item.referenceRange);
  const value = parseFloat(item.value);
  if (!range || Number.isNaN(value)) return null;
  const bar = rangeBar(value, range);
  return (
    <div aria-hidden="true" className="relative mt-3 h-1.5 rounded-full bg-ink-950/[0.08]">
      <span className="absolute inset-y-0 rounded-full bg-verdigris/30" style={{ left: `${bar.start}%`, width: `${bar.end - bar.start}%` }} />
      {/* translateX(%) on a full-width layer moves by a share of the bar's width. */}
      <span className="mc-marker absolute inset-0" style={{ transform: `translateX(${bar.marker}%)` }}>
        <span className={`absolute -top-[3px] -ml-[6px] h-3 w-3 rounded-full ring-2 ring-paper ${STATUS[item.status].marker}`} />
      </span>
    </div>
  );
}

/**
 * The report as a document on paper. Native modal <dialog>: the browser traps focus, makes the
 * page inert, restores focus, and Escape closes only the top-most layer.
 */
export function ReportDetailModal({
  report,
  isOpen,
  onClose,
  onOpenReceipt,
  onShareWithDoctor,
  notice,
  onManageConsent,
}: ReportDetailModalProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const lastReport = useRef<LabReport | null>(null);
  const [showOriginal, setShowOriginal] = useState(false);
  if (report) lastReport.current = report;
  const shown = report ?? lastReport.current; // keep content during the exit transition

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (isOpen && report && !dialog.open) dialog.showModal();
    else if (!isOpen && dialog.open) dialog.close();
  }, [isOpen, report]);

  return (
    <dialog
      ref={ref}
      aria-labelledby="report-modal-title"
      onCancel={(e) => {
        if (showOriginal) {
          e.preventDefault(); // first Escape leaves the original, the next closes the dialog
          setShowOriginal(false);
        }
      }}
      onClose={() => {
        setShowOriginal(false);
        onClose();
      }}
      onClick={closeOnBackdropClick}
      className="mc-dialog w-[calc(100%-2rem)] max-w-2xl max-h-[calc(100dvh-2rem)] overflow-y-auto rounded-[3px] border-0 bg-paper p-6 text-left text-ink shadow-[0_50px_90px_-40px_rgb(var(--color-ink-950-rgb)/0.6)] sm:p-10"
    >
      {shown && (
        <>
          <div className="flex items-start justify-between gap-4 border-b border-ink-950/80 pb-4">
            <div className="min-w-0">
              <h2 id="report-modal-title" className="mk-display text-[clamp(1.375rem,3vw,1.75rem)] leading-tight tracking-[-0.015em]">
                {shown.title}
              </h2>
              <p className="mk-caption mt-1 text-muted">
                {shown.labName} · <span className="mk-num font-code">{formatDay(shown.date)}</span>
              </p>
            </div>
            <button
              type="button"
              onClick={() => ref.current?.close()}
              className="-mr-2 -mt-1 flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-[3px] text-muted transition hover:bg-ink-950/5 hover:text-ink active:scale-[0.97]"
              aria-label="Close report"
            >
              <X className="h-5 w-5" aria-hidden="true" />
            </button>
          </div>

          {showOriginal ? (
            <div className="mc-swap mt-6 rounded-[3px] bg-white p-5 tabular-nums">
              <p className="mk-caption text-muted">Original document</p>
              <p className="mk-display mt-2 text-[1.125rem]">{shown.labName}</p>
              <p className="mt-1 text-[0.9375rem] text-ink-950/80">Patient: Asha Sharma (synthetic), 44, female</p>
              <p className="text-[0.9375rem] text-ink-950/80">Collected: {formatDay(shown.date)}</p>
            </div>
          ) : (
            <div className="mc-swap">
              <div className="mt-6">
                <h3 className="mk-caption font-medium text-muted">Summary</h3>
                <p className="mt-2 text-[1rem] leading-relaxed text-ink-950/90">{shown.summary}</p>
              </div>

              <div className="mt-8">
                <h3 className="mk-caption font-medium text-muted">Results</h3>
                {shown.keyBiomarkers.length === 0 ? (
                  <p className="mt-2 text-[0.9375rem] text-ink-950/80">
                    No values yet. Each value is read from the report and saved only after you confirm it.
                  </p>
                ) : (
                  <ul className="mt-2 border-t border-rule-warm">
                    {shown.keyBiomarkers.map((item) => {
                      const { text, Icon } = STATUS[item.status];
                      return (
                        <li key={item.name} className="border-b border-rule-warm py-4">
                          <div className="flex items-baseline justify-between gap-4">
                            <div>
                              <p className="text-[0.9375rem] text-ink">{item.name}</p>
                              <p className="mk-caption mk-num text-muted">
                                Lab range {item.referenceRange} {item.unit}
                              </p>
                            </div>
                            <div className="text-right">
                              <p className="mk-display mk-num whitespace-nowrap text-[1.375rem] leading-none">
                                {item.value} <span className="text-[0.875rem] text-muted">{item.unit}</span>
                              </p>
                              <p className={`mk-caption mt-1 inline-flex items-center gap-1 font-medium ${text}`}>
                                <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                                {item.status === 'Doctor Review' ? 'Doctor review' : item.status}
                              </p>
                            </div>
                          </div>
                          <RangeBar item={item} />
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            </div>
          )}

          <div className="mt-6 flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
            {shown.verifiedAuthentic && shown.receipt ? (
              <p className="mk-caption flex items-center gap-2 font-medium text-verdigris-deep">
                <SealMark size={22} animate={false} />
                Sealed on Polygon Amoy, block <span className="mk-num font-code">{shown.receipt.blockNumber.toLocaleString('en-IN')}</span>
              </p>
            ) : (
              <p className="mk-caption flex items-center gap-2 font-medium text-muted">
                <svg aria-hidden="true" width="22" height="22" viewBox="0 0 40 40" fill="none">
                  <circle cx="20" cy="20" r="17" stroke="currentColor" strokeWidth="1.75" strokeDasharray="5 4" />
                </svg>
                Not yet verified
              </p>
            )}
            {shown.receipt && (
              <button type="button" onClick={() => onOpenReceipt(shown)} className="mk-link text-[0.9375rem] text-ink">
                See the receipt
                <Arrow size={16} />
              </button>
            )}
          </div>

          {notice && (
            <div role="alert" className="mc-swap mt-5 flex flex-wrap items-center justify-between gap-x-3 gap-y-1 text-[0.9375rem] text-amber-deep">
              <span className="flex items-start gap-2">
                <AlertTriangle className="mt-0.5 h-4 w-4 flex-shrink-0" aria-hidden="true" />
                {notice}
              </span>
              {onManageConsent && (
                <button type="button" onClick={onManageConsent} className="mk-link text-ink">
                  Manage access
                </button>
              )}
            </div>
          )}

          <div className="mt-6 flex flex-col-reverse gap-3 border-t border-rule-warm pt-6 sm:flex-row sm:justify-end">
            <button type="button" onClick={() => setShowOriginal(!showOriginal)} className="mk-btn mk-btn--ghost-light">
              {showOriginal ? 'Back to the summary' : 'See the original'}
            </button>
            <button type="button" onClick={() => onShareWithDoctor(shown)} className="mk-btn mk-btn--dark">
              Share with Dr. Rao
              <Arrow size={16} />
            </button>
          </div>
        </>
      )}
    </dialog>
  );
}
