'use client';

import React, { useEffect, useRef } from 'react';
import { X } from 'lucide-react';
import type { SheetSource } from '../../lib/api';
import { OriginalFile, closeOnBackdropClick, type LoadFile } from '../ReportDetailModal';

/** The cited report, opened at the cited page. Opening it is a logged download for the patient. */
export function SourceDialog({ source, load, onClose }: { source: SheetSource | null; load: LoadFile; onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (source && !dialog.open) dialog.showModal();
    else if (!source && dialog.open) dialog.close();
  }, [source]);

  return (
    <dialog
      ref={ref}
      aria-labelledby="source-title"
      onClose={onClose}
      onClick={closeOnBackdropClick}
      className="mc-dialog w-[calc(100%-2rem)] max-w-3xl max-h-[calc(100dvh-2rem)] overflow-y-auto rounded-[3px] border-0 bg-paper p-6 text-left text-ink shadow-[0_50px_90px_-40px_rgb(var(--color-ink-950-rgb)/0.6)] sm:p-10"
    >
      {source && (
        <>
          <div className="flex items-start justify-between gap-4 border-b border-ink-950/80 pb-4">
            <div>
              <h2 id="source-title" className="mk-display text-[1.625rem] leading-tight tracking-[-0.015em]">
                {source.title}
              </h2>
              <p className="mk-caption mk-num text-muted">
                Page {source.page}
                {source.bbox && source.bbox.length === 4 ? ' · Highlighted source region' : ''}
              </p>
            </div>
            <button
              type="button"
              onClick={() => ref.current?.close()}
              aria-label="Close the report"
              className="-mr-2 flex h-11 w-11 items-center justify-center rounded-[3px] text-muted transition duration-quick ease-standard hover:text-ink active:scale-[0.97]"
            >
              <X className="h-5 w-5" aria-hidden="true" />
            </button>
          </div>
          <OriginalFile
            key={`${source.documentId}-${source.page}`}
            documentId={source.documentId}
            title={source.title}
            page={source.page}
            bbox={source.bbox}
            load={load}
          />
        </>
      )}
    </dialog>
  );
}
