'use client';

import React, { useId, useRef, useState } from 'react';
import { AlertCircle } from 'lucide-react';
import { LabReport } from '../types';
import { Arrow } from './marketing/marks';

interface ReportDropzoneProps {
  onReportAdded: (newReport: LabReport) => void;
}

const ACCEPTED_TYPES = ['application/pdf', 'image/png', 'image/jpeg'];
const ACCEPTED_EXT = /\.(pdf|png|jpe?g)$/i;
const MAX_BYTES = 20 * 1024 * 1024; // [ASSUMPTION] 20 MB per report

/** Returns a reason the file can't be added, or null. `accept` only filters the picker, never a drop. */
export function checkReportFile(file: File): string | null {
  const typeOk = ACCEPTED_TYPES.includes(file.type) || (file.type === '' && ACCEPTED_EXT.test(file.name));
  if (!typeOk) return `“${file.name}” isn’t a PDF or image. Add a PDF, PNG or JPEG of the report.`;
  if (file.size > MAX_BYTES) return `“${file.name}” is larger than 20 MB. Add a smaller scan or the lab’s PDF.`;
  return null;
}

/**
 * Prototype: the report is added to the vault immediately and marked unverified. There is no
 * simulated encryption or anchoring step; real pipeline stages arrive with the backend
 * (Design Plan 03 §5.2 "Upload stages", driven by server events).
 */
function toUnverifiedReport(file: File): LabReport {
  return {
    id: `rep-${Date.now()}`,
    title: file.name.replace(/\.[^/.]+$/, '') || 'Lab report',
    date: new Date().toISOString().split('T')[0],
    displayDate: 'Today',
    labName: 'Lab not identified yet',
    summary: 'Values have not been read yet, and the lab’s signature has not been checked.',
    verifiedAuthentic: false,
    keyBiomarkers: [],
  };
}

/** A dashed slip: the screen's one primary action. Drop anywhere on it, or choose a file. */
export function ReportDropzone({ onReportAdded }: ReportDropzoneProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastAdded, setLastAdded] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const hintId = useId();

  const addFile = (file: File) => {
    const problem = checkReportFile(file);
    setError(problem);
    if (problem) return;
    setLastAdded(file.name);
    onReportAdded(toUnverifiedReport(file));
  };

  return (
    <section
      aria-labelledby="add-title"
      onDragOver={(e) => {
        e.preventDefault();
        setIsDragging(true);
      }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setIsDragging(false);
        const file = e.dataTransfer.files?.[0];
        if (file) addFile(file);
      }}
      className={`rounded-[3px] border border-dashed p-6 transition-colors duration-quick ease-standard sm:p-8 ${
        isDragging ? 'border-verdigris bg-sage/40' : 'border-rule-strong/60 bg-surface'
      }`}
    >
      <h2 id="add-title" className="mk-display text-[1.625rem] font-[400] leading-tight tracking-[-0.015em]">
        Add a report
      </h2>
      <p id={hintId} className="mt-2 text-[0.9375rem] leading-relaxed text-ink-950/75 [text-wrap:pretty]">
        PDF, PNG or JPEG up to 20 MB. A new report stays unverified until the lab’s signature is checked.
      </p>

      <input
        type="file"
        ref={fileInputRef}
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) addFile(file);
          e.target.value = ''; // allow choosing the same file again
        }}
        accept=".pdf,.png,.jpg,.jpeg"
        className="hidden"
        tabIndex={-1}
        aria-hidden="true"
      />

      <div className="mt-6 flex flex-wrap items-center gap-x-5 gap-y-3">
        <button type="button" onClick={() => fileInputRef.current?.click()} aria-describedby={hintId} className="mk-btn mk-btn--dark">
          Choose a file
          <Arrow size={16} />
        </button>
        <span className="mk-caption text-muted">or drop it on this panel</span>
      </div>

      {error && (
        <p role="alert" className="mc-swap mt-5 flex items-start gap-2 text-[0.9375rem] text-vermilion">
          <AlertCircle className="mt-0.5 h-4 w-4 flex-shrink-0" aria-hidden="true" />
          {error}
        </p>
      )}
      {!error && lastAdded && (
        <p key={lastAdded} className="mc-swap mt-5 text-[0.9375rem] text-ink">
          <strong className="font-medium">{lastAdded}</strong> is in your vault, not verified yet.
        </p>
      )}
    </section>
  );
}
